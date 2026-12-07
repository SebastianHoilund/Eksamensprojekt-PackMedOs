# Class Diagram & ER-Diagram: Pack Med Os – Digitalt Kortlager

> **Modeltype:** Designmodeller (UML Class Diagram + Entity-Relationship Diagram) — jf. *ITA Systemudvikling, Lektion 12 ("From model to production")*  
> **Fokus:** Hvordan bygger vi systemet i **software og database**? Klasser med datatyper, synlighed (`+`/`-`), metoder, navigation, tekniske lag-klasser samt fuldt PostgreSQL 16-skema.  
> **Grundlag:** [data-model.md](../../../../specs/001-digital-card-vault/data-model.md), [plan.md](../../../../specs/001-digital-card-vault/plan.md), [models.py](../../../../backend/src/vault/domain/models.py) og [schema.sql](../../../../backend/src/vault/persistence/schema.sql)

---

## 1. UML Class Diagram – Domænelag (`vault.domain`)

Viser de uforanderlige Python `@dataclass(frozen=True)`-entiteter, `StrEnum`-typer og rene forretningsregler i [models.py](../../../../backend/src/vault/domain/models.py) og [rules.py](../../../../backend/src/vault/domain/rules.py). Domænelaget har **nul** afhængigheder til FastAPI, Pydantic eller `psycopg`.

```mermaid
classDiagram
    direction TB

    class UserRole {
        <<enumeration>>
        CUSTOMER
        ADMIN
        SYSTEM_COMPANY
        SYSTEM_DONATION
    }

    class BagStatus {
        <<enumeration>>
        ACTIVE
        EMPTY
    }

    class CardStatus {
        <<enumeration>>
        IN_VAULT
        LOCKED_IN_TRADE
        PENDING_SHIPMENT
        SHIPPED
    }

    class OwnershipEventType {
        <<enumeration>>
        INIT
        TRADE
        BUYBACK
        DONATION
        SHIPMENT
    }

    class ShipmentStatus {
        <<enumeration>>
        REQUESTED
        PICKING
        SHIPPED
        CANCELLED
    }

    class TradeProposalStatus {
        <<enumeration>>
        PENDING
        ACCEPTED
        CANCELLED
    }

    class User {
        +int user_id
        +str name
        +str email
        +UserRole role
        +str? twitch_name
        +str? password_hash
        +int store_credit
        +datetime? created_at
        +is_system_account() bool
    }

    class Order {
        +int order_id
        +int shopify_order_id
        +int shopify_order_number
        +int user_id
        +int pack_count
        +str line_summary
        +str? set_code
        +datetime? created_at
    }

    class OrderItem {
        +int order_item_id
        +int order_id
        +str product_title
        +int pack_count
        +str? set_code
    }

    class InventoryBag {
        +int inventar_id
        +int original_order_id
        +BagStatus status
        +int? order_item_id
        +str? set_code
        +datetime? created_at
    }

    class CardSet {
        +str set_code
        +str name
        +str series
        +int printed_total
        +bool is_active
    }

    class CardCatalogEntry {
        +str univ_kort_id
        +str name
        +str set_code
        +str card_number
        +str variant
        +int? cardmarket_product_id
        +str? image_url
        +Decimal? cached_price
        +datetime? price_updated_at
    }

    class CardItem {
        +UUID unik_kort_id
        +str univ_kort_id
        +int inventar_id
        +int current_owner_id
        +bool is_hit
        +CardStatus status
        +datetime? created_at
    }

    class OwnershipLogEntry {
        +int log_id
        +UUID unik_kort_id
        +int? from_user_id
        +int to_user_id
        +OwnershipEventType type
        +str? reference_id
        +int? actor_user_id
        +datetime? created_at
    }

    class Shipment {
        +int shipment_id
        +int user_id
        +ShipmentStatus status
        +str? tracking_nr
        +datetime? created_at
        +datetime? shipped_at
    }

    class TradeProposal {
        +int proposal_id
        +int from_user_id
        +int to_user_id
        +UUID wanted_card_id
        +tuple~UUID~ offered_card_ids
        +TradeProposalStatus status
        +datetime? created_at
        +datetime? resolved_at
    }

    class PicklistGroup {
        <<read model>>
        +int inventar_id
        +bool take_whole_bag
        +str instruction
        +tuple~CardItem~ cards
    }

    class SystemSettings {
        <<singleton>>
        +Decimal bulk_threshold_dkk
        +int vault_aging_days
        +int? active_bag_id
        +str active_set_code
        +datetime? updated_at
    }

    %% Navigation og relationer (hvem refererer til hvem via ID / objekter)
    Order "0..*" --> "1" User : user_id
    OrderItem "0..*" --> "1" Order : order_id
    InventoryBag "1..*" --> "1" Order : original_order_id
    InventoryBag "0..*" --> "0..1" OrderItem : order_item_id
    CardCatalogEntry "0..*" ..> "0..1" CardSet : set_code
    CardItem "0..*" --> "1" InventoryBag : inventar_id
    CardItem "0..*" --> "1" CardCatalogEntry : univ_kort_id
    CardItem "0..*" --> "1" User : current_owner_id
    OwnershipLogEntry "1..*" --> "1" CardItem : unik_kort_id
    OwnershipLogEntry "0..*" --> "0..1" User : from_user_id
    OwnershipLogEntry "0..*" --> "1" User : to_user_id
    OwnershipLogEntry "0..*" --> "0..1" User : actor_user_id
    Shipment "0..*" --> "1" User : user_id
    TradeProposal "0..*" --> "1" User : from_user_id / to_user_id
    TradeProposal "0..*" --> "1" CardItem : wanted_card_id
    TradeProposal "0..*" o-- "1..*" CardItem : offered_card_ids
    PicklistGroup "1" o-- "1..*" CardItem : cards
    SystemSettings "1" --> "0..1" InventoryBag : active_bag_id

    %% Enum-brug
    User ..> UserRole : uses
    InventoryBag ..> BagStatus : uses
    CardItem ..> CardStatus : uses
    OwnershipLogEntry ..> OwnershipEventType : uses
    Shipment ..> ShipmentStatus : uses
    TradeProposal ..> TradeProposalStatus : uses
```

---

## 2. UML Class Diagram – Tekniske lag, Services & Ports/Adapters

Viser hvordan 3-lags arkitekturen + Ports & Adapters (`presentation` → `application` → `domain` ← `persistence`) hænger sammen i koden i `backend/src/vault/` (alle services, repositories og adapters er implementeret).

```mermaid
classDiagram
    direction LR

    class FastAPIRouters {
        <<presentation>>
        +auth_router
        +orders_router
        +bags_router
        +stream_router
        +cards_router
        +requests_trades_router
        +shipments_router
        +users_router
        +vault_settings_router
    }

    class AuthService {
        <<application>>
        -UserLookup _users
        -str _secret
        -timedelta _lifetime
        +authenticate(email, password) IssuedToken
        +issue_token(user) str
        +verify_token(token) Principal
    }

    class OrderSyncService {
        <<application>>
        -OrderSourcePort _source
        -OrderStore _orders
        -OrderItemStore _items
        -CardSetStore _sets
        -CustomerStore _users
        +sync_orders() SyncResult
        +ingest_webhook_order(order) OrderDetails
        +list_orders() list~OrderDetails~
        +get_order(order_id) OrderDetails
    }

    class BagStreamService {
        <<application>>
        -BagStore _bags
        -ConfigStore _config
        -CatalogCardStore _catalog
        -CardPricingPort _pricing
        -CatalogSourcePort _catalog_source
        +create_bag(order_id, order_item_id, set_code) BagWithOrder
        +list_bags(status) list~BagWithOrder~
        +get_label(inventar_id) BagLabel
        +activate_bag(inventar_id, set_code) StreamStateInfo
        +register_in_active_bag(...) RegisteredCard
        +list_catalog_sets(active_only) list~CardSet~
        +set_catalog_set_active(set_code, is_active) CardSet
        +list_upstream_catalog_sets() list~CardSet~
        +import_upstream_catalog_sets(...) list~ImportedSetResult~
    }

    class SearchOverviewService {
        <<application>>
        +search_cards(...) list~CardWithDetails~
        +get_card_history(unik_kort_id) CardHistory
        +list_users(q, role) list~User~
        +get_vault_overview(aging_days) VaultOverview
    }

    class FulfillmentTradeService {
        <<application>>
        +create_request(type, card_ids) RequestOutcome
        +cancel_pending_request(...) CancelOutcome
        +execute_trade_or_buyback(...) TradeOutcome
        +list_trade_proposals(status, user_id) list~TradeProposal~
        +create_trade_proposal(...) TradeProposal
        +accept_trade_proposal(proposal_id) TradeProposal
        +cancel_trade_proposal(proposal_id) TradeProposal
        +confirm_shipment(shipment_id, tracking_nr) Shipment
    }

    class DomainRules {
        <<domain module>>
        +sanitize_text(value) str
        +anonymize_customer_name(full_name) str
        +infer_order_set_code(line_items, known_sets) str?
        +parse_order_line_items(line_items, known_sets) list
        +enforce_set_lock(card_set, active_set)
        +assert_trade_proposal_transition(current, target)
    }

    class OrderSourcePort {
        <<interface>>
        +fetch_orders() list~IncomingOrder~
    }

    class CardPricingPort {
        <<interface>>
        +fetch_price_dkk(univ_kort_id, variant) Decimal?
    }

    class CatalogSourcePort {
        <<interface>>
        +fetch_sets_index() list~CardSet~
        +fetch_set_cards(set_code) list~CardCatalogEntry~
    }

    class ShopifyAdapter {
        <<persistence adapter>>
        +fetch_orders() list~IncomingOrder~
    }

    class PokemonTcgPricingAdapter {
        <<persistence adapter>>
        +fetch_price_dkk(univ_kort_id, variant) Decimal?
    }

    class PokemonTcgCatalogAdapter {
        <<persistence adapter>>
        +fetch_sets_index() list~CardSet~
        +fetch_set_cards(set_code) list~CardCatalogEntry~
    }

    class PostgresRepositories {
        <<persistence>>
        +UserRepository
        +OrderRepository
        +CatalogCardRepository
        +ShipmentRepository
        +SystemConfigRepository
    }

    %% Afhængigheder (streng 3-lags retning)
    FastAPIRouters --> AuthService
    FastAPIRouters --> OrderSyncService
    FastAPIRouters --> BagStreamService
    FastAPIRouters --> SearchOverviewService
    FastAPIRouters --> FulfillmentTradeService

    OrderSyncService --> OrderSourcePort
    OrderSyncService ..> DomainRules : calls
    OrderSyncService --> PostgresRepositories
    AuthService --> PostgresRepositories
    BagStreamService --> PostgresRepositories
    BagStreamService --> CardPricingPort
    BagStreamService --> CatalogSourcePort
    BagStreamService ..> DomainRules : calls
    SearchOverviewService --> PostgresRepositories
    FulfillmentTradeService --> PostgresRepositories
    FulfillmentTradeService ..> DomainRules : calls

    %% Ports & Adapters (Dependency Inversion)
    ShopifyAdapter ..|> OrderSourcePort : implements
    PokemonTcgPricingAdapter ..|> CardPricingPort : implements
    PokemonTcgCatalogAdapter ..|> CatalogSourcePort : implements
```

---

## 3. Entity-Relationship Diagram (ER-Diagram – PostgreSQL 16)

Fysisk databaseskema direkte afspejlet fra [schema.sql](../../../../backend/src/vault/persistence/schema.sql) (13 tabeller inkl. Phase 13-udvidelser: `order_items`, `card_sets` med `is_active`, `trade_proposals` + `trade_proposal_offers` og per-pose `set_code`/`order_item_id`, sammensat PK på `shipment_items` og `trade_proposal_offers`, singleton-constraint på `system_settings` samt DB-triggere mod sletning/mutation).

```mermaid
erDiagram
    users {
        bigserial user_id PK
        varchar name "NOT NULL (GDPR-minimeret for CUSTOMER)"
        varchar twitch_name UK "NULL"
        varchar email UK "NOT NULL"
        varchar password_hash "NULL (kun ADMIN)"
        integer store_credit "DEFAULT 0, >= 0"
        varchar role "CUSTOMER | ADMIN | SYSTEM_COMPANY | SYSTEM_DONATION"
        timestamptz created_at "DEFAULT NOW()"
    }

    orders {
        bigserial order_id PK
        bigint shopify_order_id UK "NOT NULL (idempotensnøgle)"
        integer shopify_order_number UK "NOT NULL"
        bigint user_id FK "NOT NULL -> users"
        integer pack_count "NOT NULL, > 0"
        text line_summary "NOT NULL"
        varchar set_code "NULL (udledt TCG-sæt)"
        timestamptz created_at "DEFAULT NOW()"
    }

    order_items {
        bigserial order_item_id PK
        bigint order_id FK "NOT NULL -> orders (ON DELETE CASCADE)"
        varchar product_title "NOT NULL"
        varchar set_code "NULL (udledt pr. linje fra card_sets)"
        integer pack_count "NOT NULL, > 0"
    }

    inventory_bags {
        bigint inventar_id PK "GENERATED ALWAYS AS IDENTITY"
        bigint original_order_id FK "NOT NULL -> orders"
        bigint order_item_id FK "NULL -> order_items"
        varchar set_code "NULL (pose-specifik sætlås; ikke placering)"
        varchar status "ACTIVE | EMPTY"
        timestamptz created_at "DEFAULT NOW()"
    }

    card_sets {
        varchar set_code PK "fx sv3pt5, me6"
        varchar name "NOT NULL"
        varchar series "NOT NULL"
        integer printed_total "NOT NULL, >= 0"
        boolean is_active "NOT NULL DEFAULT TRUE (sortimentsstyring)"
    }

    card_catalog {
        varchar univ_kort_id PK "fx sv3pt5-199"
        bigint cardmarket_product_id "NULL"
        varchar name "NOT NULL"
        varchar set_code "NOT NULL (incl. ENERGY)"
        varchar card_number "NOT NULL"
        varchar variant "DEFAULT NORMAL"
        text image_url "NULL"
        numeric cached_price "NULL, >= 0 (DKK)"
        timestamptz price_updated_at "NULL (30 min TTL)"
    }

    card_items {
        uuid unik_kort_id PK "DEFAULT gen_random_uuid()"
        varchar univ_kort_id FK "NOT NULL -> card_catalog"
        bigint inventar_id FK "NOT NULL -> inventory_bags"
        bigint current_owner_id FK "NOT NULL -> users"
        varchar status "IN_VAULT | LOCKED_IN_TRADE | PENDING_SHIPMENT | SHIPPED"
        boolean is_hit "NOT NULL"
        timestamptz created_at "DEFAULT NOW()"
    }

    ownership_logs {
        bigserial log_id PK
        uuid unik_kort_id FK "NOT NULL -> card_items"
        bigint from_user_id FK "NULL kun ved INIT -> users"
        bigint to_user_id FK "NOT NULL -> users"
        varchar type "INIT | TRADE | BUYBACK | DONATION | SHIPMENT"
        varchar reference_id "NULL"
        bigint actor_user_id FK "NULL -> users"
        timestamptz created_at "DEFAULT NOW()"
    }

    shipments {
        bigserial shipment_id PK
        bigint user_id FK "NOT NULL -> users"
        varchar status "REQUESTED | PICKING | SHIPPED | CANCELLED"
        varchar tracking_nr "NULL"
        timestamptz created_at "DEFAULT NOW()"
        timestamptz shipped_at "NULL"
    }

    shipment_items {
        bigint shipment_id PK, FK "-> shipments"
        uuid unik_kort_id PK, FK, UK "-> card_items (0..1 regel)"
        timestamptz picked_at "NULL"
    }

    trade_proposals {
        bigserial proposal_id PK
        bigint from_user_id FK "NOT NULL -> users"
        bigint to_user_id FK "NOT NULL -> users (<> from_user_id)"
        uuid wanted_card_id FK "NOT NULL -> card_items"
        varchar status "PENDING | ACCEPTED | CANCELLED"
        timestamptz created_at "DEFAULT NOW()"
        timestamptz resolved_at "NULL"
    }

    trade_proposal_offers {
        bigint proposal_id PK, FK "-> trade_proposals (ON DELETE CASCADE)"
        uuid unik_kort_id PK, FK "-> card_items"
    }

    system_settings {
        integer config_id PK "CHECK (config_id = 1)"
        numeric bulk_threshold_dkk "DEFAULT 10.00"
        integer vault_aging_days "DEFAULT 60"
        bigint active_bag_id FK "NULL -> inventory_bags"
        varchar active_set_code "DEFAULT ALL"
        timestamptz updated_at "DEFAULT NOW()"
    }

    users ||--o{ orders : "places"
    users ||--o{ card_items : "owns (current_owner_id)"
    users ||--o{ shipments : "receives"
    users ||--o{ ownership_logs : "from_user / to_user / actor"
    users ||--o{ trade_proposals : "proposes / receives"

    orders ||--o{ order_items : "contains"
    orders ||--|{ inventory_bags : "produces (1..*)"
    order_items |o--o{ inventory_bags : "opens (0..*)"
    inventory_bags ||--o{ card_items : "contains"
    card_sets |o--o{ card_catalog : "metadata for (excl. ENERGY)"
    card_catalog ||--o{ card_items : "describes"

    card_items ||--o{ ownership_logs : "audited in (append-only)"
    shipments ||--|{ shipment_items : "includes"
    card_items ||--o| shipment_items : "fulfilled via (0..1)"

    card_items ||--o{ trade_proposals : "wanted in"
    trade_proposals ||--|{ trade_proposal_offers : "offers (1..*)"
    card_items ||--o{ trade_proposal_offers : "offered in"

    system_settings }o--o| inventory_bags : "active_bag_id"
```

---

## 4. Mapping: Class Diagram → PostgreSQL Database

Direkte kobling til principperne i *Lektion 12 ("Class diagram → database")*:

| UML-begreb i Class/Domænemodel | Realisering i PostgreSQL (`schema.sql`) | Begrundelse |
| :--- | :--- | :--- |
| **Klasse** (fx `CardItem`, `Order`) | Tabel (`card_items`, `orders`) | 1:1-oversættelse for kerneentiteter. |
| **1 til \* association** (fx `Order` → `InventoryBag`) | Foreign Key på `*`-siden (`inventory_bags.original_order_id`) | Standard relationel normalisering (3NF). |
| **Associationsklasse** (`Plukkelinje` mellem `Shipment` og `CardItem`) | Egen tabel `shipment_items` med 2 FK'er (`shipment_id`, `unik_kort_id`) + `picked_at` | `UNIQUE(unik_kort_id)` håndhæver `0..1`-reglen i databasen. |
| **Generalisering** (`Bruger` → `Kunde` / `Medarbejder` / `Systemkonto`) | **Single Table Inheritance** i `users` med `role`-kolonne (`CHECK`-constraint) | Simpelt og hurtigt ved få rolle-specifikke kolonner (`twitch_name`, `password_hash`, `store_credit`). |
| **Uforanderlighed / Ingen sletning** | DB-triggere: `prevent_card_item_delete` & `prevent_ownership_log_mutation` | Databasen håndhæver revisionssporet selv ved fejl i applikationskoden. |
| **Global konfiguration** (`SystemSettings`) | Singleton-tabel `system_settings` (`CHECK (config_id = 1)`) | Bevarer aktiv stream-pose, sætlås og grænseværdier på tværs af container-genstarter. |
| **Fler-sæts ordrelinjer & pose-sætlås** (`OrderItem`, `InventoryBag.set_code`) | `order_items` (FK til `orders`) + `inventory_bags.{order_item_id, set_code}` | Hver pakke-pose låses automatisk til sit eget TCG-sæt (`set_code` er en sætmarkør, ikke en fysisk placering). |
| **Sortimentsstyring** (`CardSet.is_active`) | `card_sets` (bevidst uden hård FK fra `card_catalog`) | Styrer aktive sæt i webshop og sætlås, mens `ENERGY`-kort, manuelle kort og eksisterende kort fra deaktiverede sæt bevares i PostgreSQL. |
| **Persisterede bytteforslag** (`TradeProposal`) | `trade_proposals` + koblingstabel `trade_proposal_offers` (`PK (proposal_id, unik_kort_id)`) | Understøtter 1-mod-N bytteforslag med atomisk låsning i `LOCKED_IN_TRADE` og `ACCEPTED`/`CANCELLED`-overgange. |
