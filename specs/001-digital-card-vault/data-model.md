# Datamodel: Pack Med Os – Digitalt Kortlager (MVP)

**Feature**: `001-digital-card-vault` | **Dato**: 2026-11-30  
**Kilder**: [spec.md](spec.md), [kravliste.md](../../eksamensarbejde/team/systemudvikling/kravliste.md), [Database_Inventory_Concept.md](../../eksamensarbejde/team/softwarearkitektur/metoder/Database_Inventory_Concept.md), [constitution.md](../../.specify/memory/constitution.md) (`v1.1.0`)

---

## 1. Overblik og Arkitektoniske Designprincipper

1. **Vaulting-mønster (Single Source of Truth)**: Logisk ejerskab og livscyklusstatus bor udelukkende på det enkelte fysiske korteksemplar (`card_items`) — aldrig på posen (`inventory_bags`). Én pose kan derfor rumme kort fra flere forskellige ejere efter bytte eller delvis donation (`US-06`, `US-11`).
2. **Implicit fysisk placering (`FR-005`)**: `inventory_bags` må **aldrig** have et `placering`- eller `box_id`-felt. Fysisk placering på lagerreolen udledes deterministisk af det strengt fortløbende `inventar_id` (`BIGSERIAL` / `auto-increment`).
3. **Adskilt priscache (`FR-009`)**: `card_items` indeholder ingen prisfelter. Markedspriser gemmes udelukkende i opslagstabellen `card_catalog` (`cached_price` i DKK som `NUMERIC(10,2)` + `price_updated_at`) med en kort TTL (standard 30 minutter).
4. **Uforanderligt revisionsspor (`FR-019`)**: Alle oprettelser og ejerskift logges append-only i `ownership_log` i samme PostgreSQL ACID-transaktion som selve status-/ejerskiftet. Database-triggere blokerer `UPDATE` og `DELETE` på `ownership_log` samt `DELETE` på `card_items`.
5. **Dedikerede systemkonti (`FR-016`, `FR-018`)**: Opkøbte kort (`BUYBACK`) ejes af en systembruger med `role = 'SYSTEM_COMPANY'`, og donerede kort (`DONATION`) ejes af en systembruger med `role = 'SYSTEM_DONATION'`. Ingen af systemkontiene kan logge ind (`password_hash IS NULL`).

---

## 2. Entitets-Relationsdiagram (ER-diagram)

```mermaid
erDiagram
    users ||--o{ orders : "afgiver (user_id)"
    users ||--o{ card_items : "ejer (current_owner_id)"
    users ||--o{ ownership_log : "from_user_id (0..*)"
    users ||--o{ ownership_log : "to_user_id (1..*)"
    users ||--o{ shipments : "modtager (user_id)"

    orders ||--|{ inventory_bags : "producerer (1..*)"
    inventory_bags ||--o{ card_items : "indeholder (inventar_id)"
    card_catalog ||--o{ card_items : "beskriver (univ_kort_id)"

    card_items ||--o{ ownership_log : "logges i (unik_kort_id)"
    shipments ||--|{ shipment_items : "omfatter (shipment_id)"
    card_items ||--o| shipment_items : "plukkes i (0..1)"

    system_settings {
        smallint id PK
        numeric bulk_threshold_dkk
        int retention_days_threshold
        timestamptz updated_at
    }
```

---

## 3. PostgreSQL 16 Tabeldesign, Felter og Valideringsregler

### 3.1 `users` (Kunder, interne administratorer og systemkonti)

| Kolonne | PostgreSQL-type | Constraints | Beskrivelse & Validering |
| :--- | :--- | :--- | :--- |
| `user_id` | `BIGSERIAL` | `PRIMARY KEY` | Unik brugeridentifikator |
| `name` | `VARCHAR(120)` | `NOT NULL` | For `CUSTOMER`: GDPR-dataminimeret til `<Fornavn> <Forbogstav>.` (fx `Mads K.`) |
| `twitch_name` | `VARCHAR(80)` | `NULL UNIQUE` | Kundens Twitch-brugernavn (hvis oplyst i ordrenote) |
| `email` | `VARCHAR(255)` | `NOT NULL UNIQUE` | Kontakt-/login-e-mail (normaliseres lowercase) |
| `password_hash` | `VARCHAR(255)` | `NULL` | Bcrypt-hash; **kun** sat for `ADMIN` (`NULL` for `CUSTOMER`, `SYSTEM_COMPANY`, `SYSTEM_DONATION`) |
| `store_credit` | `INTEGER` | `NOT NULL DEFAULT 0 CHECK (store_credit >= 0)` | Antal MVP store-credit-enheder (`+1` pr. `BUYBACK`-kort, `FR-018`) |
| `role` | `VARCHAR(20)` | `NOT NULL CHECK (role IN ('CUSTOMER', 'ADMIN', 'SYSTEM_COMPANY', 'SYSTEM_DONATION'))` | Brugerrolle; Streamer og Lageransvarlig deler `ADMIN` i MVP (`FR-020`) |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Oprettelsestidspunkt |

### 3.2 `orders` (Importerede webshop-ordrer)

| Kolonne | PostgreSQL-type | Constraints | Beskrivelse & Validering |
| :--- | :--- | :--- | :--- |
| `order_id` | `BIGSERIAL` | `PRIMARY KEY` | Intern ordre-ID |
| `external_order_id` | `VARCHAR(64)` | `NOT NULL UNIQUE` | Ekstern Shopify-ID (idempotensnøgle mod dubletter ved `sync`, `FR-001`) |
| `shopify_order_number` | `INTEGER` | `NOT NULL UNIQUE` | Læsbart ordrenummer (`OriginalOrderID` på QR-label, fx `1042`) |
| `user_id` | `BIGINT` | `NOT NULL REFERENCES users(user_id)` | Ordrens oprindelige kunde |
| `pack_quantity` | `INTEGER` | `NOT NULL CHECK (pack_quantity > 0)` | Samlet antal bestilte pakker (`sum(line_items.quantity)`) |
| `line_items_summary` | `TEXT` | `NOT NULL` | Læsbart sammendrag af bestilte pakker (fx `3x Pokémon 151 Booster Pack`) |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Ordretidspunkt (bevares fra Shopify-payload) |

### 3.3 `inventory_bags` (Fysiske ziplock-poser)

| Kolonne | PostgreSQL-type | Constraints | Beskrivelse & Validering |
| :--- | :--- | :--- | :--- |
| `inventar_id` | `BIGSERIAL` | `PRIMARY KEY` | Strengt fortløbende ID til implicit placering i nyeste åbne kasse (`FR-003`, `FR-005`) |
| `original_order_id` | `BIGINT` | `NOT NULL REFERENCES orders(order_id)` | Reference til ordren, posen blev oprettet på |
| `status` | `VARCHAR(16)` | `NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE', 'EMPTY'))` | Lagerstatus: `ACTIVE` så længe ikke-afsendte kort findes, ellers `EMPTY` |
| `is_stream_open` | `BOOLEAN` | `NOT NULL DEFAULT FALSE` | Styrer hvilken *ene* pose der aktuelt åbnes under stream (`FR-006`) |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Oprettelsestidspunkt |

- **Eksplicit forbud (`FR-005` / Princip I)**: Tabellen har **intet** `placering`- eller `box_id`-felt.
- **Unik stream-pose-constraint**: `CREATE UNIQUE INDEX idx_single_open_stream_bag ON inventory_bags (is_stream_open) WHERE is_stream_open = TRUE;` garanterer på databaseniveau, at højst én pose kan være valgt til live-scanning ad gangen.

### 3.4 `card_catalog` (Normaliserede kortstamdata og TTL-priscache)

| Kolonne | PostgreSQL-type | Constraints | Beskrivelse & Validering |
| :--- | :--- | :--- | :--- |
| `univ_kort_id` | `VARCHAR(64)` | `PRIMARY KEY` | Universelt kort-ID (fx `sv3pt5-199` eller `sv3pt5-004-revholo`) |
| `cardmarket_product_id` | `VARCHAR(64)` | `NULL` | Valgfri Cardmarket produktreference |
| `name` | `VARCHAR(160)` | `NOT NULL` | Kortnavn (fx `Charizard ex`) |
| `set_code` | `VARCHAR(32)` | `NOT NULL` | Sætkode (fx `sv3pt5`) |
| `card_number` | `VARCHAR(32)` | `NOT NULL` | Kortnummer i sættet (fx `199`) |
| `variant` | `VARCHAR(32)` | `NOT NULL DEFAULT 'NORMAL'` | Variant (`NORMAL`, `REVERSE_HOLO`, `HOLO`, `SIR`, `IR`, m.fl.) |
| `image_url` | `TEXT` | `NULL` | Billede-URL til visning på plukliste og portefølje |
| `cached_price` | `NUMERIC(10,2)` | `NULL CHECK (cached_price IS NULL OR cached_price >= 0)` | Senest cachede markedspris i DKK (`Decimal`) |
| `price_updated_at` | `TIMESTAMPTZ` | `NULL` | Tidsstempel for seneste prisopslag (TTL = 30 min. = 1800 sek.) |

### 3.5 `card_items` (Konkrete fysiske korteksemplarer)

| Kolonne | PostgreSQL-type | Constraints | Beskrivelse & Validering |
| :--- | :--- | :--- | :--- |
| `unik_kort_id` | `UUID` | `PRIMARY KEY DEFAULT gen_random_uuid()` | Globalt unikt eksemplar-ID |
| `univ_kort_id` | `VARCHAR(64)` | `NOT NULL REFERENCES card_catalog(univ_kort_id)` | Reference til korttype i kataloget |
| `inventar_id` | `BIGINT` | `NOT NULL REFERENCES inventory_bags(inventar_id)` | Fysisk pose, hvor kortet ligger |
| `current_owner_id` | `BIGINT` | `NOT NULL REFERENCES users(user_id)` | Nuværende logisk ejer (`CUSTOMER`, `SYSTEM_COMPANY` eller `SYSTEM_DONATION`) |
| `status` | `VARCHAR(24)` | `NOT NULL DEFAULT 'IN_VAULT' CHECK (status IN ('IN_VAULT', 'LOCKED_IN_TRADE', 'PENDING_SHIPMENT', 'SHIPPED'))` | Operationel/fysisk livscyklusstatus |
| `is_hit` | `BOOLEAN` | `NOT NULL` | `TRUE` hvis `hit` (`>= bulk_threshold_dkk` eller manuel markering), `FALSE` hvis `bulk` |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Registreringstidspunkt (bruges til liggetidsfilter i `FR-013`) |

- **Eksplicit forbud (`FR-009` / Princip III)**: Tabellen må ikke indeholde priskolonner, og rækker må aldrig slettes (håndhæves af `BEFORE DELETE`-trigger).

### 3.6 `ownership_log` (Uforanderligt append-only revisionsspor)

| Kolonne | PostgreSQL-type | Constraints | Beskrivelse & Validering |
| :--- | :--- | :--- | :--- |
| `log_id` | `BIGSERIAL` | `PRIMARY KEY` | Kronologisk log-ID |
| `unik_kort_id` | `UUID` | `NOT NULL REFERENCES card_items(unik_kort_id)` | Berørt korteksemplar |
| `from_user_id` | `BIGINT` | `NULL REFERENCES users(user_id)` | Tidligere ejer (`NULL` **kun** når `type = 'INIT'`) |
| `to_user_id` | `BIGINT` | `NOT NULL REFERENCES users(user_id)` | Ny ejer (eller modtager ved `SHIPMENT`) |
| `actor_user_id` | `BIGINT` | `NULL REFERENCES users(user_id)` | Den autentificerede `ADMIN`, der udførte handlingen |
| `type` | `VARCHAR(20)` | `NOT NULL CHECK (type IN ('INIT', 'TRADE', 'BUYBACK', 'DONATION', 'SHIPMENT'))` | Hændelsestype |
| `reference_id` | `VARCHAR(100)` | `NULL` | Sporingsreference (fx `bag:734`, `req:uuid`, `shipment:12`, `trade:uuid`) |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Hændelsestidspunkt |

- **Integritetsregler**:
  - `CHECK ((type = 'INIT' AND from_user_id IS NULL) OR (type <> 'INIT' AND from_user_id IS NOT NULL))`
  - Database-trigger blokerer enhver `UPDATE` og `DELETE` på `ownership_log` (`RAISE EXCEPTION`).

### 3.7 `shipments` og `shipment_items` (Forsendelser og pluklinjer)

| Tabel / Kolonne | PostgreSQL-type | Constraints | Beskrivelse & Validering |
| :--- | :--- | :--- | :--- |
| `shipments.shipment_id` | `BIGSERIAL` | `PRIMARY KEY` | Forsendelses-ID |
| `shipments.user_id` | `BIGINT` | `NOT NULL REFERENCES users(user_id)` | Modtager (`CUSTOMER` eller `SYSTEM_DONATION`) |
| `shipments.status` | `VARCHAR(20)` | `NOT NULL DEFAULT 'REQUESTED' CHECK (status IN ('REQUESTED', 'PICKING', 'SHIPPED'))` | Forsendelsens status |
| `shipments.tracking_nr` | `VARCHAR(100)` | `NULL` | Valgfrit sporingsnummer ved afsendelse |
| `shipments.created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Oprettelsestidspunkt |
| `shipments.shipped_at` | `TIMESTAMPTZ` | `NULL` | Tidspunkt for markering som `SHIPPED` |
| `shipment_items.shipment_id` | `BIGINT` | `NOT NULL REFERENCES shipments(shipment_id)` | Del af sammensat `PRIMARY KEY (shipment_id, unik_kort_id)` |
| `shipment_items.unik_kort_id` | `UUID` | `NOT NULL UNIQUE REFERENCES card_items(unik_kort_id)` | `UNIQUE` håndhæver `0..1` forsendelse pr. fysisk kort |
| `shipment_items.picked_at` | `TIMESTAMPTZ` | `NULL` | Sættes ved plukning/afsendelse |

### 3.8 `system_settings` (Konfigurerbare lagergrænser)

| Kolonne | PostgreSQL-type | Constraints | Beskrivelse & Validering |
| :--- | :--- | :--- | :--- |
| `id` | `SMALLINT` | `PRIMARY KEY DEFAULT 1 CHECK (id = 1)` | Enkeltkonfigurationsrække |
| `bulk_threshold_dkk` | `NUMERIC(10,2)` | `NOT NULL DEFAULT 10.00 CHECK (bulk_threshold_dkk >= 0)` | Værdigrænse mellem `bulk` (`<`) og `hit` (`>=`), standard `10.00` kr. (`FR-010`) |
| `retention_days_threshold` | `INTEGER` | `NOT NULL DEFAULT 60 CHECK (retention_days_threshold >= 0)` | Standard liggetidsgrænse i dage, standard `60` (`FR-013`) |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Seneste ændringstidspunkt |

---

## 4. Indeksering for hurtig søgning (`NFR-07`, `< 2 sek.`)

```sql
CREATE INDEX idx_card_items_owner_status ON card_items (current_owner_id, status);
CREATE INDEX idx_card_items_inventar_status ON card_items (inventar_id, status);
CREATE INDEX idx_card_items_in_vault_created_at ON card_items (created_at) WHERE status = 'IN_VAULT';
CREATE INDEX idx_ownership_log_card_created ON ownership_log (unik_kort_id, created_at);
CREATE INDEX idx_users_name_lower ON users (LOWER(name));
CREATE INDEX idx_users_twitch_lower ON users (LOWER(twitch_name));
```

---

## 5. Tilstandsmaskiner (State Transitions)

### 5.1 `CardItem.status` og Ejerskabsovergange

```mermaid
stateDiagram-v2
    [*] --> IN_VAULT : "Registrer kort (OwnershipLog: INIT)"
    IN_VAULT --> IN_VAULT : "DONATION -> SYSTEM_DONATION / BUYBACK -> SYSTEM_COMPANY (+1 credit) / Direkte TRADE"
    IN_VAULT --> LOCKED_IN_TRADE : "POST /api/v1/requests (type=TRADE)"
    LOCKED_IN_TRADE --> IN_VAULT : "POST /api/v1/trades (OwnershipLog: TRADE)"
    IN_VAULT --> PENDING_SHIPMENT : "POST /api/v1/requests (type=SHIPMENT)"
    PENDING_SHIPMENT --> SHIPPED : "PATCH /api/v1/shipments/{id} status=SHIPPED (OwnershipLog: SHIPMENT)"
    SHIPPED --> [*] : "Terminal tilstand (slettes aldrig)"
```

### 5.2 `InventoryBag.status` vs. `is_stream_open`

- **Oprettelse (`POST /api/v1/orders/{order_id}/bags`)**: `status = 'ACTIVE'`, `is_stream_open = FALSE`.
- **Stream-åbning (`PATCH /api/v1/bags/{inventar_id}` med `{"is_stream_open": true}`)**: Tilladt kun hvis `status = 'ACTIVE'` og ingen anden pose har `is_stream_open = TRUE` (ellers `409 Conflict`).
- **Stream-lukning (`PATCH /api/v1/bags/{inventar_id}` med `{"is_stream_open": false}`)**: Sætter `is_stream_open = FALSE`; `status` forbliver `ACTIVE`, så posen vises i lageroverblik og søgning.
- **Automatisk tømning (`PATCH /api/v1/shipments/{id}` med `status = 'SHIPPED'`)**: Efter opdatering af berørte `card_items` til `SHIPPED` markeres alle tømte poser atomisk som `EMPTY` og `is_stream_open = FALSE` i samme transaktion, når ingen kort i posen længere har `status <> 'SHIPPED'`.

### 5.3 `Shipment.status`

`REQUESTED` → `PICKING` → `SHIPPED` (tillader også direkte `REQUESTED` → `SHIPPED`, når lageransvarlig bekræfter afsendelsen fra pluklisten; allerede `SHIPPED` forsendelser kan ikke sendes igen → `409 Conflict`).

---

## 6. Mapping mellem Ren Python Domænemodel (`domain/`) og PostgreSQL

Alle entiteter i `backend/app/domain/models.py` implementeres som ren Python-stdlib (`@dataclass(frozen=True)`, `StrEnum`, `Decimal`, `UUID`, `datetime`) uden Pydantic, FastAPI eller `psycopg`-imports:

| Domæneklasse (`domain/models.py`) | Nøglefelter og Python-typer | PostgreSQL-tabel |
| :--- | :--- | :--- |
| `User` | `user_id: int`, `name: str`, `twitch_name: str \| None`, `email: str`, `store_credit: int`, `role: UserRole` | `users` |
| `Order` | `order_id: int`, `external_order_id: str`, `shopify_order_number: int`, `user_id: int`, `pack_quantity: int`, `line_items_summary: str`, `created_at: datetime` | `orders` |
| `InventoryBag` | `inventar_id: int`, `original_order_id: int`, `status: BagStatus`, `is_stream_open: bool`, `created_at: datetime` | `inventory_bags` |
| `CardCatalogEntry` | `univ_kort_id: str`, `cardmarket_product_id: str \| None`, `name: str`, `set_code: str`, `card_number: str`, `variant: str`, `image_url: str \| None`, `cached_price: Decimal \| None`, `price_updated_at: datetime \| None` | `card_catalog` |
| `CardItem` | `unik_kort_id: UUID`, `univ_kort_id: str`, `inventar_id: int`, `current_owner_id: int`, `status: CardStatus`, `is_hit: bool`, `created_at: datetime` | `card_items` |
| `OwnershipLogEntry` | `log_id: int`, `unik_kort_id: UUID`, `from_user_id: int \| None`, `to_user_id: int`, `actor_user_id: int \| None`, `event_type: OwnershipEventType`, `reference_id: str \| None`, `created_at: datetime` | `ownership_log` |
| `Shipment` & `ShipmentItem` | `shipment_id: int`, `user_id: int`, `status: ShipmentStatus`, `tracking_nr: str \| None`, `created_at: datetime`, `shipped_at: datetime \| None` | `shipments` + `shipment_items` |
| `SystemSettings` | `bulk_threshold_dkk: Decimal`, `retention_days_threshold: int`, `updated_at: datetime` | `system_settings` |
