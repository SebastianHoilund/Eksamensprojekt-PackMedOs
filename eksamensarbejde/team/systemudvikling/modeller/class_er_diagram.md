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

    class InventoryBag {
        +int inventar_id
        +int original_order_id
        +BagStatus status
        +datetime? created_at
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
    InventoryBag "1..*" --> "1" Order : original_order_id
    CardItem "0..*" --> "1" InventoryBag : inventar_id
    CardItem "0..*" --> "1" CardCatalogEntry : univ_kort_id
    CardItem "0..*" --> "1" User : current_owner_id
    OwnershipLogEntry "1..*" --> "1" CardItem : unik_kort_id
    OwnershipLogEntry "0..*" --> "0..1" User : from_user_id
    OwnershipLogEntry "0..*" --> "1" User : to_user_id
    OwnershipLogEntry "0..*" --> "0..1" User : actor_user_id
    Shipment "0..*" --> "1" User : user_id
    PicklistGroup "1" o-- "1..*" CardItem : cards
    SystemSettings "1" --> "0..1" InventoryBag : active_bag_id

    %% Enum-brug
    User ..> UserRole : uses
    InventoryBag ..> BagStatus : uses
    CardItem ..> CardStatus : uses
    OwnershipLogEntry ..> OwnershipEventType : uses
    Shipment ..> ShipmentStatus : uses
```

---

## 2. UML Class Diagram – Tekniske lag, Services & Ports/Adapters

Viser hvordan 3-lags arkitekturen + Ports & Adapters (`presentation` → `application` → `domain` ← `persistence`) hænger sammen i koden.  
*(Bemærk: `SearchOverviewService` og `FulfillmentTradeService` er planlagt i [plan.md](../../../../specs/001-digital-card-vault/plan.md) og mærket `<<planned>>`, mens øvrige klasser allerede er implementeret i `backend/src/vault/`.)*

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
        +shipments_router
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
        -CustomerStore _users
        +sync_orders() SyncResult
        +ingest_webhook_order(order) OrderDetails
        +list_orders() list~OrderDetails~
        +get_order(order_id) OrderDetails
    }

    class BagStreamService {
        <<application>>
        -BagStore _bags
        +create_bag(order_id) BagWithOrder
        +list_bags(status) list~BagWithOrder~
        +get_label(inventar_id) BagLabel
    }

    class SearchOverviewService {
        <<application, planned>>
        +search_by_bag(inventar_id)
        +search_by_customer(query)
        +get_vault_overview(aging_days)
    }

    class FulfillmentTradeService {
        <<application, planned>>
        +create_request(type, card_ids)
        +cancel_request(request_id)
        +execute_trade_or_buyback()
        +confirm_shipment(shipment_id)
    }

    class DomainRules {
        <<domain module>>
        +sanitize_text(value) str
        +anonymize_customer_name(full_name) str
        +infer_order_set_code(line_items) str?
    }

    class OrderSourcePort {
        <<interface>>
        +fetch_orders() list~IncomingOrder~
    }

    class CardPricingPort {
        <<interface>>
        +fetch_price_dkk(univ_kort_id, variant) Decimal?
    }

    class ShopifyAdapter {
        <<persistence adapter>>
        +fetch_orders() list~IncomingOrder~
    }

    class PokemonTcgPricingAdapter {
        <<persistence adapter>>
        +fetch_price_dkk(univ_kort_id, variant) Decimal?
    }

    class PostgresRepositories {
        <<persistence>>
        +UserRepository
        +OrderBagRepository
        +CatalogCardRepository
        +ShipmentRepository
        +ConfigRepository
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
    SearchOverviewService --> PostgresRepositories
    FulfillmentTradeService --> PostgresRepositories
    BagStreamService ..> CardPricingPort : planned

    %% Ports & Adapters (Dependency Inversion)
    ShopifyAdapter ..|> OrderSourcePort : implements
    PokemonTcgPricingAdapter ..|> CardPricingPort : implements
```

---

## 3. Entity-Relationship Diagram (ER-Diagram – PostgreSQL 16)

Fysisk databaseskema direkte afspejlet fra [schema.sql](../../../../backend/src/vault/persistence/schema.sql) (8 tabeller, sammensat PK på `shipment_items`, singleton-constraint på `system_settings` samt DB-triggere mod sletning/mutation).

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

    inventory_bags {
        bigint inventar_id PK "GENERATED ALWAYS AS IDENTITY"
        bigint original_order_id FK "NOT NULL -> orders"
        varchar status "ACTIVE | EMPTY"
        timestamptz created_at "DEFAULT NOW()"
    }

    card_catalog {
        varchar univ_kort_id PK "fx sv3pt5-199"
        bigint cardmarket_product_id "NULL"
        varchar name "NOT NULL"
        varchar set_code "NOT NULL"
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

    orders ||--|{ inventory_bags : "produces (1..*)"
    inventory_bags ||--o{ card_items : "contains"
    card_catalog ||--o{ card_items : "describes"

    card_items ||--o{ ownership_logs : "audited in (append-only)"
    shipments ||--|{ shipment_items : "includes"
    card_items ||--o| shipment_items : "fulfilled via (0..1)"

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
