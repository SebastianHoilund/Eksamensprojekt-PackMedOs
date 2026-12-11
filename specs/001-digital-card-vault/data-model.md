# Datamodel: Pack Med Os – Digitalt Kortlager (MVP)

**Feature**: `001-digital-card-vault` | **Dato**: 2026-12-01  
**Database**: PostgreSQL 16 (`postgres:16-alpine`) med rå parametriseret SQL (`psycopg 3`, ingen ORM)  
**Grundlag**: [spec.md](./spec.md), [constitution.md](../../.specify/memory/constitution.md) og [Database_Inventory_Concept.md](../../eksamensarbejde/team/softwarearkitektur/metoder/Database_Inventory_Concept.md)

---

## 1. Overblik og Designprincipper

1. **Single Source of Truth på `card_items` (Vaulting-mønster)**: Ejerskab (`current_owner_id`) og livscyklusstatus (`status`) ligger på hvert enkelt fysiske kort (`card_items`), ikke på posen (`inventory_bags`). Én pose kan derfor have delt ejerskab mellem flere brugere efter bytte eller delvis donation.
2. **Implicit fysisk placering**: `inventory_bags` har bevidst **intet** `placering`- eller `box_id`-felt (`FR-005`). Det strengt fortløbende `inventar_id` (`GENERATED ALWAYS AS IDENTITY`) fastlægger posens placering i kasserne deterministisk.
3. **Global server-tilstand i `system_settings`**: Den ene aktive stream-pose (`active_bag_id`), den aktive sætlås (`active_set_code`), bulk-værdigrænsen (`bulk_threshold_dkk`) og standard-liggetidsgrænsen (`vault_aging_days`) persisteres globalt i singleton-tabellen `system_settings` på tværs af genstarter (`FR-006`, `FR-013`). Posens egen `status` (`ACTIVE`/`EMPTY`) forbliver rent lagerfysisk.
4. **Priser isoleret i `card_catalog`**: Markedspriser gemmes udelukkende i `card_catalog` (`cached_price` i DKK som `NUMERIC(10,2)` / `Decimal` med `price_updated_at` TTL) — aldrig på `card_items` (`FR-009`).
5. **Uforanderligt revisionsspor, kortrettelse & sletning kun i aktiv stream-pose**: Enhver oprettelse eller ændring af ejerskab (`INIT`, `TRADE`, `BUYBACK`, `DONATION`, `SHIPMENT`) logges atomisk i den append-only tabel `ownership_logs` (beskyttet mod `UPDATE`/`DELETE` via trigger). Ved fejlscanning kan en `ADMIN` rette `univ_kort_id` eller flytte `inventar_id` (til anden `ACTIVE` pose) på et `IN_VAULT`-kort uden sletning og uden ekstra post i `ownership_logs`, eller slette et fejl-/dobbeltscannet kort helt *udelukkende* mens posen stadig er åben som `system_settings.active_bag_id` og kortet kun har sin `INIT`-log (`FR-010`). Så snart posen lukkes på streamen, blokerer PostgreSQL-triggerne permanent enhver sletning.

---

## 2. Entity-Relationship Diagram

```mermaid
erDiagram
    users ||--o{ orders : "places"
    users ||--o{ card_items : "owns (current_owner_id)"
    users ||--o{ shipments : "requests"
    users ||--o{ ownership_logs : "from_user / to_user"
    users ||--o{ trade_proposals : "from_user / to_user"

    orders ||--|{ order_items : "contains pack lines (1..*)"
    orders ||--o{ inventory_bags : "produces (0..*)"
    order_items ||--o{ inventory_bags : "opened into (0..*)"
    inventory_bags ||--o{ card_items : "contains"
    card_sets ||--o{ card_catalog : "groups (logical set_code)"
    card_catalog ||--o{ card_items : "describes"

    card_items ||--o{ ownership_logs : "audited in"
    shipments ||--|{ shipment_items : "includes"
    card_items ||--o| shipment_items : "fulfilled via (0..1)"

    trade_proposals ||--o{ trade_proposal_offers : "offers (0..*)"
    card_items ||--o{ trade_proposals : "wanted_card_id"
    card_items ||--o{ trade_proposal_offers : "offered card"

    system_settings }o--o| inventory_bags : "points to active_bag_id"
```

---

## 3. Tabel- og Kolonnespecifikation (PostgreSQL 16)

### `users`
Repræsenterer dataminimerede kunder (`CUSTOMER`), interne medarbejdere (`ADMIN` = Streamer + Lageransvarlig i MVP'en) samt systemkonti (`SYSTEM_COMPANY`, `SYSTEM_DONATION`).

| Kolonne | Type & Constraints | Beskrivelse & Valideringsregel |
|---|---|---|
| `user_id` | `BIGSERIAL PRIMARY KEY` | Intern bruger-identifikator |
| `name` | `VARCHAR(120) NOT NULL` | For `CUSTOMER`: GDPR-minimeret til `Fornavn + " " + EfternavnsForbogstav + "."` (fx `Mads K.`, `FR-002`) |
| `twitch_name` | `VARCHAR(80) NULL UNIQUE` | Twitch-brugernavn fra Shopify `note_attributes` |
| `email` | `VARCHAR(255) NOT NULL UNIQUE` | E-mailadresse (unik nøgle ved kundeoprettelse og login) |
| `password_hash` | `VARCHAR(255) NULL` | Bcrypt-hash; kun sat for interne brugere (`ADMIN`). `NULL` for systemkonti og MVP-kunder |
| `store_credit` | `INTEGER NOT NULL DEFAULT 0 CHECK (store_credit >= 0)` | Store credit-saldo; øges med `+1` pr. opkøbt kort (`BUYBACK`, `FR-018`) |
| `role` | `VARCHAR(20) NOT NULL CHECK (role IN ('CUSTOMER', 'ADMIN', 'SYSTEM_COMPANY', 'SYSTEM_DONATION'))` | RBAC-rolle (`FR-020`) |
| `created_at` | `TIMESTAMPTZ NOT NULL DEFAULT NOW()` | Oprettelsestidspunkt |

### `orders`
Webshopordrer importeret idempotent fra den simulerede Shopify-ordrekilde inkl. evt. udledt Pokémon TCG-udvidelse (`set_code`).

| Kolonne | Type & Constraints | Beskrivelse & Valideringsregel |
|---|---|---|
| `order_id` | `BIGSERIAL PRIMARY KEY` | Intern ordre-ID |
| `shopify_order_id` | `BIGINT NOT NULL UNIQUE` | Ekstern Shopify-ID (idempotensnøgle ved sync, `FR-001`) |
| `shopify_order_number` | `INTEGER NOT NULL UNIQUE` | Menneskelæsbar ordrenummer vist på pose-label (fx `1042`) |
| `user_id` | `BIGINT NOT NULL REFERENCES users(user_id)` | Ordrens ejer (kunde) |
| `pack_count` | `INTEGER NOT NULL CHECK (pack_count > 0)` | Samlet antal bestilte pakker |
| `line_summary` | `TEXT NOT NULL` | Kort oversigt over bestilte produkter |
| `set_code` | `VARCHAR(32) NULL` | Udledt Pokémon TCG-udvidelse fra ordrelinjerne (fx `sv3pt5`), bruges til automatisk forudvalg af sætlås (`FR-001`, `FR-006`) |
| `created_at` | `TIMESTAMPTZ NOT NULL DEFAULT NOW()` | Ordretidspunkt |

### `order_items` *(tilføjet 2026-12-03)*
Individuelle pakkelinjer fra Shopifys `line_items`, så en ordre kan indeholde flere forskellige Pokémon TCG-sæt med hvert sit antal pakker.

| Kolonne | Type & Constraints | Beskrivelse & Valideringsregel |
|---|---|---|
| `order_item_id` | `BIGSERIAL PRIMARY KEY` | Intern ordrelinje-ID |
| `order_id` | `BIGINT NOT NULL REFERENCES orders(order_id) ON DELETE CASCADE` | Tilhørende ordre |
| `product_title` | `VARCHAR(200) NOT NULL` | Produkttitel fra Shopify `line_items` (fx `Pokémon 151 Booster Pack`) |
| `set_code` | `VARCHAR(32) NULL` | Udledt Pokémon TCG-sæt for netop denne linje (fx `sv3pt5`, `sv7`, eller `NULL` ved Mystery Pack) |
| `pack_count` | `INTEGER NOT NULL CHECK (pack_count > 0)` | Antal pakker bestilt på denne linje |

### `inventory_bags`
Den fysiske ziplock-pose. Indeholder bevidst **intet** `placering`- eller `box_id`-felt (`FR-005`). En ordre kan være blandet, men hver pose har sit eget `set_code` (én udvidelse pr. pose).

| Kolonne | Type & Constraints | Beskrivelse & Valideringsregel |
|---|---|---|
| `inventar_id` | `BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY` | Strengt fortløbende, unikt `InventarID` (`FR-003`) |
| `original_order_id` | `BIGINT NOT NULL REFERENCES orders(order_id)` | Oprindelig ordre (`1..*` poser pr. ordre) |
| `order_item_id` | `BIGINT NULL REFERENCES order_items(order_item_id)` | Valgfri reference til den specifikke ordrelinje/pakketype posen blev åbnet fra |
| `set_code` | `VARCHAR(32) NULL` | Posens låste Pokémon TCG-sæt (fx `sv3pt5`, `sv7`, eller `NULL` ved mystery/custom pose) |
| `status` | `VARCHAR(16) NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE', 'EMPTY'))` | `ACTIVE` så længe mindst ét kort ikke er `SHIPPED`; skifter automatisk til `EMPTY` når sidste kort forlader posen (`FR-015`) |
| `created_at` | `TIMESTAMPTZ NOT NULL DEFAULT NOW()` | Oprettelsestidspunkt |

### `card_sets` *(tilføjet Phase 13 / T088)*
Persisterede Pokémon TCG-udvidelser synkroniseret fra `PokemonTCG/pokemon-tcg-data` (`sets/en.json`). Driver både `GET /api/v1/catalog/sets` og ordre-sæt-udledning ved import (`OrderSyncService`).

| Kolonne | Type & Constraints | Beskrivelse & Valideringsregel |
|---|---|---|
| `set_code` | `VARCHAR(32) PRIMARY KEY` | Officiel sætkode fra `sets/en.json` (`id`, fx `sv3pt5`, `sv7`, `sv8`, `sv6`, `sv4pt5`) |
| `name` | `VARCHAR(160) NOT NULL` | Udvidelsens officielle navn (fx `151`, `Stellar Crown`) |
| `series` | `VARCHAR(120) NOT NULL` | Serie (fx `Scarlet & Violet`) |
| `printed_total` | `INTEGER NOT NULL CHECK (printed_total >= 0)` | Officielt trykt kortantal i sættet (`printedTotal`, fx `165`) |
| `is_active` | `BOOLEAN NOT NULL DEFAULT TRUE` | Styrer om sættet indgår i det aktive PackMedOs-sortiment (`shop.html` og Streamer sætlås); deaktivering sletter aldrig kort i `card_catalog` (`T092`) |

### `card_catalog`
Normaliserede kortstamdata og kortlevet markedspris-cache (30 min. TTL). Understøtter hurtigt sæt-filtreret OCR-opslag på `(set_code, card_number)` (`FR-007b`).

| Kolonne | Type & Constraints | Beskrivelse & Valideringsregel |
|---|---|---|
| `univ_kort_id` | `VARCHAR(64) PRIMARY KEY` | Universel kortidentifikator (fx `sv3pt5-199`, evt. suffikseret for variant) |
| `cardmarket_product_id` | `BIGINT NULL` | Valgfrit eksternt Cardmarket produkt-ID |
| `name` | `VARCHAR(160) NOT NULL` | Kortets navn (fx `Charizard ex`) |
| `set_code` | `VARCHAR(32) NOT NULL` | Sætkode (fx `sv3pt5`, `sv7`, `sv8`, `sv6`, `sv4pt5`, eller `'ENERGY'` for basis-energikort som altid tillades under enhver sætlås) |
| `card_number` | `VARCHAR(32) NOT NULL` | Kortnummer / samlernummer i sættet (fx `199`) |
| `variant` | `VARCHAR(32) NOT NULL DEFAULT 'NORMAL'` | Variant (fx `NORMAL`, `REVERSE_HOLO`, `SIR`) |
| `image_url` | `TEXT NULL` | Billede-URL til UI og plukliste |
| `cached_price` | `NUMERIC(10,2) NULL CHECK (cached_price IS NULL OR cached_price >= 0)` | Senest cachede markedspris i DKK (`Decimal`) |
| `price_updated_at` | `TIMESTAMPTZ NULL` | Tidsstempel for TTL-beregning (30 min.) |

### `card_items`
Det enkelte fysiske kort på lager. Indeholder **aldrig** markedspris eller kortstand (`condition`).

| Kolonne | Type & Constraints | Beskrivelse & Valideringsregel |
|---|---|---|
| `unik_kort_id` | `UUID PRIMARY KEY DEFAULT gen_random_uuid()` | Unik identifikator for det konkrete fysiske eksemplar |
| `univ_kort_id` | `VARCHAR(64) NOT NULL REFERENCES card_catalog(univ_kort_id)` | Reference til korttype i kataloget (kan rettes af `ADMIN` mens `status = 'IN_VAULT'`) |
| `inventar_id` | `BIGINT NOT NULL REFERENCES inventory_bags(inventar_id)` | Fysisk pose kortet ligger i (kan flyttes til anden `ACTIVE` pose af `ADMIN` mens `status = 'IN_VAULT'`) |
| `current_owner_id` | `BIGINT NOT NULL REFERENCES users(user_id)` | Aktuel logisk ejer (kunde, `SYSTEM_COMPANY` eller `SYSTEM_DONATION`) |
| `status` | `VARCHAR(24) NOT NULL DEFAULT 'IN_VAULT' CHECK (status IN ('IN_VAULT', 'LOCKED_IN_TRADE', 'PENDING_SHIPMENT', 'SHIPPED'))` | Operationel livscyklusstatus |
| `is_hit` | `BOOLEAN NOT NULL` | Klassificering mod `bulk_threshold_dkk` ved registrering (eller manuel rettelse) |
| `created_at` | `TIMESTAMPTZ NOT NULL DEFAULT NOW()` | Registreringstidspunkt (bruges til liggetidsfilter i `FR-013`) |

- **Sletningsbeskyttelse**: Database-trigger `prevent_card_item_delete` (`BEFORE DELETE ON card_items`) forhindrer enhver sletning af kort på lager (`FR-010`, `FR-015`), med den ene undtagelse at et fejlscannet `IN_VAULT`-kort uden efterfølgende ejerskabshistorik kan fjernes, så længe dets pose stadig er aktiv på streamen (`inventar_id = system_settings.active_bag_id`).

### `ownership_logs`
Uforanderligt (append-only) revisionsspor over enhver oprettelse og ændring af ejerskab eller afsendelse. Kortrettelser under `FR-010` (`univ_kort_id` / `inventar_id` uden ejerskift) opretter **ikke** rækker her.

| Kolonne | Type & Constraints | Beskrivelse & Valideringsregel |
|---|---|---|
| `log_id` | `BIGSERIAL PRIMARY KEY` | Sekventiel log-ID |
| `unik_kort_id` | `UUID NOT NULL REFERENCES card_items(unik_kort_id)` | Berørt fysisk kort |
| `from_user_id` | `BIGINT NULL REFERENCES users(user_id)` | Tidligere ejer (`NULL` kun når `type = 'INIT'`) |
| `to_user_id` | `BIGINT NOT NULL REFERENCES users(user_id)` | Ny ejer (eller modtager ved `SHIPMENT`) |
| `type` | `VARCHAR(20) NOT NULL CHECK (type IN ('INIT', 'TRADE', 'BUYBACK', 'DONATION', 'SHIPMENT'))` | Hændelsestype (`FR-019`) |
| `reference_id` | `VARCHAR(64) NULL` | Fx `order:1`, `shipment:12`, `trade:<uuid>` |
| `actor_user_id` | `BIGINT NULL REFERENCES users(user_id)` | Hvem udløste handlingen (`ADMIN`-bruger-ID) |
| `created_at` | `TIMESTAMPTZ NOT NULL DEFAULT NOW()` | Hændelsestidspunkt |

- **Integritets-constraints**:
  - `CHECK ((type = 'INIT' AND from_user_id IS NULL) OR (type <> 'INIT' AND from_user_id IS NOT NULL))`
  - Trigger `prevent_ownership_log_mutation` (`BEFORE UPDATE OR DELETE ON ownership_logs`) afviser altid `UPDATE` og afviser `DELETE` på alle færdigregistrerede kort; kun den oprindelige `INIT`-log for et `IN_VAULT`-kort i den aktuelt åbne stream-pose (`system_settings.active_bag_id`, uden øvrige loghændelser) kan rulles tilbage ved fejlscanning (`Princip III`, `FR-010`).

### `shipments` & `shipment_items`
Styrer forsendelser (både til kunder og af donerede kort) og kobling til plukkelinjer.

| Tabel | Kolonne | Type & Constraints | Beskrivelse |
|---|---|---|---|
| `shipments` | `shipment_id` | `BIGSERIAL PRIMARY KEY` | Forsendelses-ID |
| `shipments` | `user_id` | `BIGINT NOT NULL REFERENCES users(user_id)` | Modtager (kunde eller `SYSTEM_DONATION`) |
| `shipments` | `status` | `VARCHAR(20) NOT NULL DEFAULT 'REQUESTED' CHECK (status IN ('REQUESTED', 'PICKING', 'SHIPPED', 'CANCELLED'))` | Forsendelsesstatus (`CANCELLED` ved `ADMIN`-annullering før afsendelse, `FR-014`) |
| `shipments` | `tracking_nr` | `VARCHAR(100) NULL` | Sporingsnummer |
| `shipments` | `created_at` | `TIMESTAMPTZ NOT NULL DEFAULT NOW()` | Oprettelsestidspunkt |
| `shipments` | `shipped_at` | `TIMESTAMPTZ NULL` | Tidspunkt for endelig afsendelse |
| `shipment_items` | `shipment_id` | `BIGINT NOT NULL REFERENCES shipments(shipment_id)` | Del af sammensat PK |
| `shipment_items` | `unik_kort_id` | `UUID NOT NULL UNIQUE REFERENCES card_items(unik_kort_id)` | Del af sammensat PK + `UNIQUE` (`0..1`-regel for aktive/afsendte forsendelser; fjernes kun atomisk hvis en ikke-afsendt forsendelse annulleres i `FR-014`) |
| `shipment_items` | `picked_at` | `TIMESTAMPTZ NULL` | Plukketidspunkt |

### `trade_proposals` & `trade_proposal_offers` *(tilføjet Phase 13 / T091)*
Persisterer afventende og afsluttede kundeforslag til digitalt bytte i PostgreSQL (erstatter browser-`localStorage`). Oprettelse låser samtlige involverede kort i `LOCKED_IN_TRADE` atomisk; accept overdrager ejerskab med `TRADE`-poster i `ownership_logs`; annullering frigiver kortene tilbage til `IN_VAULT`.

| Tabel | Kolonne | Type & Constraints | Beskrivelse |
|---|---|---|---|
| `trade_proposals` | `proposal_id` | `BIGSERIAL PRIMARY KEY` | Bytteforslags-ID |
| `trade_proposals` | `from_user_id` | `BIGINT NOT NULL REFERENCES users(user_id)` | Afsender (`CUSTOMER`) |
| `trade_proposals` | `to_user_id` | `BIGINT NOT NULL REFERENCES users(user_id)` | Modtager (`CUSTOMER`, `from_user_id <> to_user_id`) |
| `trade_proposals` | `wanted_card_id` | `UUID NOT NULL REFERENCES card_items(unik_kort_id)` | Ønsket kort tilhørende `to_user_id` |
| `trade_proposals` | `status` | `VARCHAR(16) NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'ACCEPTED', 'CANCELLED'))` | Livscyklusstatus |
| `trade_proposals` | `created_at` | `TIMESTAMPTZ NOT NULL DEFAULT NOW()` | Oprettelsestidspunkt |
| `trade_proposals` | `resolved_at` | `TIMESTAMPTZ NULL` | Tidspunkt for accept eller annullering |
| `trade_proposal_offers` | `proposal_id` | `BIGINT NOT NULL REFERENCES trade_proposals(proposal_id) ON DELETE CASCADE` | Del af sammensat PK |
| `trade_proposal_offers` | `unik_kort_id` | `UUID NOT NULL REFERENCES card_items(unik_kort_id)` | Tilbudt modkort tilhørende `from_user_id` (0..*) |

### `system_settings`
Singleton-række (`config_id = 1`) som persisterer konfiguration og live stream-tilstand på tværs af genstarter (`Clarifications` Q3 & Q4, `FR-006`, `FR-013`).

| Kolonne | Type & Constraints | Standardværdi & Formål |
|---|---|---|
| `config_id` | `INTEGER PRIMARY KEY DEFAULT 1 CHECK (config_id = 1)` | Sikrer præcis én global række |
| `bulk_threshold_dkk` | `NUMERIC(10,2) NOT NULL DEFAULT 10.00 CHECK (bulk_threshold_dkk >= 0)` | Grænse mellem bulk og hits i DKK (`FR-010`) |
| `vault_aging_days` | `INTEGER NOT NULL DEFAULT 60 CHECK (vault_aging_days >= 0)` | Standard antal dage i lageroverblik (`FR-013`) |
| `active_bag_id` | `BIGINT NULL REFERENCES inventory_bags(inventar_id)` | Den ene aktuelt aktive stream-pose (`NULL` når ingen er valgt, `FR-006`) |
| `active_set_code` | `VARCHAR(32) NOT NULL DEFAULT 'ALL'` | Aktiv sætlås (fx `sv3pt5` eller `'ALL'` for `"All Sets / Auto"`, `FR-006`) |
| `updated_at` | `TIMESTAMPTZ NOT NULL DEFAULT NOW()` | Seneste opdatering |

---

## 4. Indekser (understøtter svartid < 2 sek., `NFR-07` & `FR-007b`)

- `idx_card_catalog_set_number ON card_catalog (set_code, card_number)` — hurtigt sæt-låst OCR-opslag (`FR-007b`).
- `idx_card_items_owner_status ON card_items (current_owner_id, status)` — hurtigt opslag til kundeportefølje (`US-10`) og kundesøgning (`US-06`).
- `idx_card_items_inventar_id ON card_items (inventar_id)` — hurtig posevisning (`US-06`) og tømningstjek (`US-09`).
- `idx_card_items_status_created_at ON card_items (status, created_at)` — hurtigt lageroverblik og liggetidsfilter (`US-07`).
- `idx_ownership_logs_card_created ON ownership_logs (unik_kort_id, created_at)` — fuld historik pr. kort.
- `idx_users_name_lower ON users (LOWER(name))` og `idx_users_twitch_lower ON users (LOWER(twitch_name))` — hurtig kundesøgning.
- `idx_order_items_order ON order_items (order_id, order_item_id)` og `idx_inventory_bags_order_item ON inventory_bags (order_item_id)` — hurtig kobling mellem fler-sæts ordrelinjer og poser.
- `idx_trade_proposals_status_users ON trade_proposals (status, from_user_id, to_user_id)`, `idx_trade_proposals_wanted_card ON trade_proposals (wanted_card_id)` og `idx_trade_proposal_offers_card ON trade_proposal_offers (unik_kort_id)` — hurtigt opslag og konfliktkontrol på persisterede bytteforslag.

---

## 5. Tilstandsmaskiner (State Transitions)

### `CardItem.status`, Rettelse & Annullering

```mermaid
stateDiagram-v2
    [*] --> IN_VAULT : "Registrering (INIT i OwnershipLog)"
    IN_VAULT --> IN_VAULT : "ADMIN-rettelse (FR-010: ingen log) / DONATION (SYSTEM_DONATION) / BUYBACK (SYSTEM_COMPANY, +1 store_credit)"
    IN_VAULT --> LOCKED_IN_TRADE : "Anmodning TRADE"
    LOCKED_IN_TRADE --> IN_VAULT : "Gennemført TRADE (ny ejer + log) / BUYBACK (+1 credit) / ADMIN-annullering (FR-014)"
    IN_VAULT --> PENDING_SHIPMENT : "Anmodning SHIPMENT (Shipment + ShipmentItem)"
    PENDING_SHIPMENT --> IN_VAULT : "ADMIN-annullering før afsendelse (FR-014: Shipment=CANCELLED)"
    PENDING_SHIPMENT --> SHIPPED : "Afsendelse bekræftet (OwnershipLog: SHIPMENT)"
    SHIPPED --> [*] : "Terminal (slettes aldrig)"
```

### `InventoryBag.status` og `system_settings` (`active_bag_id` / `active_set_code`)
1. **Oprettelse (`POST /api/v1/bags`)**: `inventory_bags.status = 'ACTIVE'`.
2. **Valg som aktiv stream-pose (`PUT /api/v1/stream/active-bag`)**: Tilladt hvis `system_settings.active_bag_id IS NULL` og posen er `ACTIVE` (ellers `409 Conflict`). Sætter `active_bag_id = inventar_id` og forudvælger `active_set_code = COALESCE(inventory_bags.set_code, orders.set_code, 'ALL')`.
3. **Lukning på stream (`DELETE /api/v1/stream/active-bag`)**: Sætter `active_bag_id = NULL` og `active_set_code = 'ALL'`. Posens lagerstatus forbliver `ACTIVE`.
4. **Automatisk tømning (`PATCH /api/v1/shipments/{id}` med `status = 'SHIPPED'`)**: Når sidste kort i posen skifter til `SHIPPED` (`COUNT(*) FILTER (WHERE status <> 'SHIPPED') = 0`), opdateres `inventory_bags.status` til `'EMPTY'` (og hvis posen mod forventning stod i `active_bag_id`, nulstilles den) i samme ACID-transaktion.

### `Shipment.status`
- `REQUESTED` → `PICKING` → `SHIPPED` (terminal)
- `REQUESTED` / `PICKING` → `CANCELLED` (via `POST /api/v1/requests/cancel` eller `PATCH /api/v1/shipments/{id}` med `status = 'CANCELLED'`; sletter `shipment_items` og returnerer kort til `IN_VAULT`).

---

## 6. Mapping mellem Domænemodel (`domain/`) og Database (`persistence/`)

- **Ren Python-domænemodel (`backend/src/vault/domain/models.py`)**: Definerer `@dataclass(frozen=True)`-klasser (`User`, `Order`, `OrderItem`, `InventoryBag`, `CardSet`, `CardCatalogEntry`, `CardItem`, `OwnershipLogEntry`, `OwnershipLogDetail`, `Shipment`, `PicklistGroup`, `TradeProposal`, `SystemSettings`) samt `StrEnum`-typer (`UserRole`, `BagStatus`, `CardStatus`, `OwnershipEventType`, `ShipmentStatus`, `TradeProposalStatus`) og `Decimal` til priser/grænser — uden Pydantic-, FastAPI- eller `psycopg`-imports.
- **Repository-mapping (`backend/src/vault/persistence/repositories/`)**: Oversætter SQL-rækker til domæne-dataclasses ved læsning og håndterer eksplicitte `with conn.transaction():`-blokke med `SELECT ... FOR UPDATE` ved ejerskabs-, rettelses-, annullerings- og forsendelsesændringer.
