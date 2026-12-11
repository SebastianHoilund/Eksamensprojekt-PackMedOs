# Tasks: Pack Med Os – Digitalt Kortlager (MVP)

**Input**: Design documents from `/specs/001-digital-card-vault/`
**Prerequisites**: [plan.md](./plan.md) (required), [spec.md](./spec.md) (required), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/swagger.json](./contracts/swagger.json), [contracts/external-integrations.md](./contracts/external-integrations.md), [quickstart.md](./quickstart.md), [constitution.md](../../.specify/memory/constitution.md) (`v1.1.0`)

**Tests**: Automatiserede `pytest`-tests (unit + API/DB-integration + OpenAPI-kontrakt) er eksplicit påkrævet af [constitution.md](../../.specify/memory/constitution.md) (Princip IX) og `NFR-06`. Skriv tests ud fra acceptkriterierne i [spec.md](./spec.md) FØR implementering, og ændr aldrig en tests forventede resultat uden menneskelig godkendelse.

**Organization**: Opgaverne er grupperet i lodrette skiver efter User Stories fra [spec.md](./spec.md), så hver historie kan implementeres og testes uafhængigt.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Kan køres parallelt (forskellige filer, ingen afhængighed af ufærdige opgaver)
- **[US1]–[US9]**: Mapper opgaven til den konkrete User Story i [spec.md](./spec.md)
- Alle stier er projekt-relative jf. strukturen i [plan.md](./plan.md)

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Projektstruktur, Python 3.12-afhængigheder, miljøskabelon, OpenAPI-kontraktkopi og Docker Compose-topologi.

- [X] T001 Create project directory structure (`backend/src/vault/{presentation/routes,application,domain,persistence/{repositories,adapters}}`, `backend/tests/{unit,integration,contract}`, `frontend/public`, `services/shopify_mock`, `scanner_adapter`, `spec`) per `specs/001-digital-card-vault/plan.md`
- [X] T002 Initialize Python 3.12 project metadata and dependencies (`fastapi`, `uvicorn[standard]`, `pydantic[email]`, `psycopg[binary]`, `psycopg-pool`, `PyJWT`, `bcrypt`, `httpx`, `segno`, `pytest`) in `backend/pyproject.toml` and `backend/Dockerfile`
- [X] T003 [P] Create empty documented environment template (`POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `JWT_SECRET`, `JWT_EXPIRE_MINUTES`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `ADMIN_NAME`, `SHOPIFY_BASE_URL`, `POKEMON_TCG_API_KEY`, `EUR_TO_DKK_RATE`) in `.env.example` and ensure `.env` is ignored in `.gitignore`
- [X] T004 [P] Copy validated OpenAPI 3.0.3 specification from `specs/001-digital-card-vault/contracts/swagger.json` to `spec/swagger.json`
- [X] T005 [P] Create static frontend server configuration and base HTML/CSS/JS scaffolding in `frontend/Dockerfile`, `frontend/nginx.conf`, `frontend/public/index.html`, `frontend/public/styles.css`, and `frontend/public/app.js`
- [X] T006 Create multi-container orchestration (`db` using `postgres:16-alpine` with `pg_isready` healthcheck, named volume `postgres_data`, and internal-only port `5432`; `shopify-mock` on `:8001`; `backend` on `:8000`; `frontend` on `:8080`; `swagger-ui` on `:8081`) in `docker-compose.yml`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Kerneinfrastruktur, PostgreSQL-skema med uforanderligheds-triggere, ren stdlib-domænekerne og FastAPI Composition Root.

**⚠️ CRITICAL**: Ingen User Story-fase må starte før denne fase er gennemført.

- [X] T007 Write idempotent PostgreSQL 16 DDL in `backend/src/vault/persistence/schema.sql` enforcing exact constraints from `data-model.md`: `users` (`user_id BIGSERIAL PRIMARY KEY`, `name VARCHAR(120) NOT NULL`, `twitch_name VARCHAR(80) NULL UNIQUE`, `email VARCHAR(255) NOT NULL UNIQUE`, `password_hash VARCHAR(255) NULL`, `store_credit INTEGER NOT NULL DEFAULT 0 CHECK (store_credit >= 0)`, `role VARCHAR(20) NOT NULL CHECK (role IN ('CUSTOMER', 'ADMIN', 'SYSTEM_COMPANY', 'SYSTEM_DONATION'))`, `created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()`), `orders` (`order_id BIGSERIAL PRIMARY KEY`, `shopify_order_id BIGINT NOT NULL UNIQUE`, `shopify_order_number INTEGER NOT NULL UNIQUE`, `user_id BIGINT NOT NULL REFERENCES users(user_id)`, `pack_count INTEGER NOT NULL CHECK (pack_count > 0)`, `line_summary TEXT NOT NULL`, `set_code VARCHAR(32) NULL`, `created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()`), `inventory_bags` (`inventar_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY`, `original_order_id BIGINT NOT NULL REFERENCES orders(order_id)`, `status VARCHAR(16) NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE', 'EMPTY'))`, `created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()` with zero `placering`/`box_id` columns), `card_catalog` (`univ_kort_id VARCHAR(64) PRIMARY KEY`, `cardmarket_product_id BIGINT NULL`, `name VARCHAR(160) NOT NULL`, `set_code VARCHAR(32) NOT NULL`, `card_number VARCHAR(32) NOT NULL`, `variant VARCHAR(32) NOT NULL DEFAULT 'NORMAL'`, `image_url TEXT NULL`, `cached_price NUMERIC(10,2) NULL CHECK (cached_price IS NULL OR cached_price >= 0)`, `price_updated_at TIMESTAMPTZ NULL`), `card_items` (`unik_kort_id UUID PRIMARY KEY DEFAULT gen_random_uuid()`, `univ_kort_id VARCHAR(64) NOT NULL REFERENCES card_catalog(univ_kort_id)`, `inventar_id BIGINT NOT NULL REFERENCES inventory_bags(inventar_id)`, `current_owner_id BIGINT NOT NULL REFERENCES users(user_id)`, `status VARCHAR(24) NOT NULL DEFAULT 'IN_VAULT' CHECK (status IN ('IN_VAULT', 'LOCKED_IN_TRADE', 'PENDING_SHIPMENT', 'SHIPPED'))`, `is_hit BOOLEAN NOT NULL`, `created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()` + `BEFORE DELETE` trigger `prevent_card_item_delete`), `ownership_logs` (`log_id BIGSERIAL PRIMARY KEY`, `unik_kort_id UUID NOT NULL REFERENCES card_items(unik_kort_id)`, `from_user_id BIGINT NULL REFERENCES users(user_id)`, `to_user_id BIGINT NOT NULL REFERENCES users(user_id)`, `type VARCHAR(20) NOT NULL CHECK (type IN ('INIT', 'TRADE', 'BUYBACK', 'DONATION', 'SHIPMENT'))`, `reference_id VARCHAR(64) NULL`, `actor_user_id BIGINT NULL REFERENCES users(user_id)`, `created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()`, `CHECK ((type = 'INIT' AND from_user_id IS NULL) OR (type <> 'INIT' AND from_user_id IS NOT NULL))` + `BEFORE UPDATE OR DELETE` trigger `prevent_ownership_log_mutation`), `shipments` (`shipment_id BIGSERIAL PRIMARY KEY`, `user_id BIGINT NOT NULL REFERENCES users(user_id)`, `status VARCHAR(20) NOT NULL DEFAULT 'REQUESTED' CHECK (status IN ('REQUESTED', 'PICKING', 'SHIPPED', 'CANCELLED'))`, `tracking_nr VARCHAR(100) NULL`, `created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()`, `shipped_at TIMESTAMPTZ NULL`), `shipment_items` (`shipment_id BIGINT NOT NULL REFERENCES shipments(shipment_id)`, `unik_kort_id UUID NOT NULL UNIQUE REFERENCES card_items(unik_kort_id)`, `picked_at TIMESTAMPTZ NULL`, `PRIMARY KEY (shipment_id, unik_kort_id)`), `system_settings` (`config_id INTEGER PRIMARY KEY DEFAULT 1 CHECK (config_id = 1)`, `bulk_threshold_dkk NUMERIC(10,2) NOT NULL DEFAULT 10.00 CHECK (bulk_threshold_dkk >= 0)`, `vault_aging_days INTEGER NOT NULL DEFAULT 60 CHECK (vault_aging_days >= 0)`, `active_bag_id BIGINT NULL REFERENCES inventory_bags(inventar_id)`, `active_set_code VARCHAR(32) NOT NULL DEFAULT 'ALL'`, `updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()`), 6 performance indexes, system accounts (`SYSTEM_COMPANY`, `SYSTEM_DONATION`), and seed `card_catalog` entries
- [X] T008 [P] Implement fail-closed environment configuration loader (validating required DB, JWT, and admin bootstrap env vars) in `backend/src/vault/config.py`
- [X] T009 [P] Implement pure Python-stdlib domain enums (`UserRole`, `BagStatus`, `CardStatus`, `OwnershipEventType`, `ShipmentStatus`, `RequestType`), frozen dataclasses (`User`, `Order`, `InventoryBag`, `CardCatalogEntry`, `CardItem`, `OwnershipLogEntry`, `Shipment`, `PicklistGroup`, `SystemSettings`), domain exceptions (`DomainError`, `NotFoundError`, `ConflictError`, `UnauthorizedError`, `ForbiddenError`, `ValidationError`, `UpstreamUnavailableError`), and `Protocol` ports (`OrderSourcePort`, `CardPricingPort`) in `backend/src/vault/domain/models.py`, `backend/src/vault/domain/errors.py`, and `backend/src/vault/domain/ports.py`
- [X] T010 Implement `psycopg_pool.ConnectionPool`, container startup connection retry, `schema.sql` runner + `.env` `ADMIN` bootstrap, and ACID transaction helper in `backend/src/vault/persistence/db.py`
- [X] T011 [P] Define shared Pydantic v2 HTTP wire DTOs (`ErrorResponse`, `UserSummary`, `OrderResponse`, `BagSummary`, `CardCatalogItem`, `SystemSettings`) matching `contracts/swagger.json` in `backend/src/vault/presentation/schemas.py`
- [X] T012 Create FastAPI Composition Root (wiring pool, repositories, adapters, services, global domain-exception handlers, CORS middleware, and `GET /api/v1/health`) in `backend/src/vault/main.py`
- [X] T013 [P] Configure shared `pytest` fixtures (PostgreSQL test database reset, FastAPI `TestClient`, `ADMIN`/`CUSTOMER` JWT helpers, and stub ports) in `backend/tests/conftest.py`

**Checkpoint**: Foundation ready — user story vertical slices can now begin.

---

## Phase 3: User Story 9 - Rollebaseret adgangskontrol, dataminimering og revisionsspor (Priority: P1)

**Goal**: Sikre fail-closed stateless JWT-autentificering (`401`), RBAC (`ADMIN` vs `CUSTOMER`, `403`), GDPR-dataminimering (`Fornavn X.`) og uforanderligt revisionsspor på database-niveau før øvrige feature-endpoints eksponeres.

**Independent Test**: Afprøv kald uden token (`401`), `CUSTOMER`-kald mod interne/fremmede ressourcer (`403`), login med `ADMIN` vs. systemkonti (afvises), import af fuldt efternavn (minimeres til forbogstav) og forsøg på `UPDATE`/`DELETE` mod `ownership_logs` og `card_items` (afvises af DB-trigger).

### Tests for User Story 9

> **NOTE: Skriv disse tests ud fra spec.md FØRST og bekræft, at de fejler før implementering**

- [X] T014 [P] [US9] Write unit tests for `anonymize_customer_name` (`"Mads Kristensen"` → `"Mads K."`, compound first names, hyphenated surnames, single-name inputs) and AST/regex check verifying strict downward layer imports + pure stdlib in `domain/` in `backend/tests/unit/test_security_gdpr_and_layers.py`
- [X] T015 [P] [US9] Write integration tests for `POST /api/v1/auth/tokens`, fail-closed `401`/`403` enforcement, non-loginable `SYSTEM_COMPANY`/`SYSTEM_DONATION` accounts, and PostgreSQL trigger rejection of `UPDATE`/`DELETE` on `ownership_logs` and `DELETE` on `card_items` in `backend/tests/integration/test_us9_auth_rbac_audit.py`

### Implementation for User Story 9

- [X] T016 [P] [US9] Implement pure-stdlib `anonymize_customer_name` (`Fornavn + " " + EfternavnsForbogstav + "."`) and input sanitization helpers in `backend/src/vault/domain/rules.py`
- [X] T017 [P] [US9] Implement `UserRepository` (lookup by email/id, upsert GDPR-minimized customer, lookup system account ids) using raw parameterized SQL in `backend/src/vault/persistence/repositories/user_repo.py`
- [X] T018 [US9] Implement `AuthService` (`HS256` `PyJWT` issue/verify with `JWT_EXPIRE_MINUTES=480` + `bcrypt` password verification, rejecting system accounts and `NULL` password hashes) in `backend/src/vault/application/auth_service.py`
- [X] T019 [US9] Implement fail-closed FastAPI JWT/RBAC dependencies (`get_current_principal`, `require_admin`, `require_self_or_admin`) returning `401` and `403` in `backend/src/vault/presentation/dependencies.py`
- [X] T020 [US9] Implement `POST /api/v1/auth/tokens` matching `contracts/swagger.json` in `backend/src/vault/presentation/routes/auth.py` and mount router in `backend/src/vault/main.py`
- [X] T021 [P] [US9] Implement internal login view and `sessionStorage` Bearer JWT HTTP client in `frontend/public/index.html` and `frontend/public/app.js`

**Checkpoint**: Auth, RBAC, GDPR name minimization, and DB immutability are independently verified and enforced across all subsequent stories.

---

## Phase 4: User Story 1 - Automatisk ordrehentning fra webshop (Priority: P1) 🎯 First Functional Slice

**Goal**: Hente kundeordrer idempotent fra simuleret Shopify (`shopify-mock`), dataminimere kundenavne til `Fornavn X.`, udlede `orders.set_code` fra ordrelinjer til automatisk sætlås, og håndtere nedetid rent (`502` uden manuel fallback).

**Independent Test**: Synkronisér ordrer fra `shopify-mock` (2× i træk) og bekræft 0 dubletter, korrekt GDPR-navn og `set_code`, samt verificér `502 Bad Gateway` og intakt database når `shopify-mock` sættes i fejltilstand.

### Tests for User Story 1

- [X] T022 [P] [US1] Write unit tests for deterministic `infer_order_set_code` (single-set pack line items, mixed-set orders returning `None`, unknown titles) and `OrderSyncService` idempotency in `backend/tests/unit/test_us1_order_sync.py`
- [X] T023 [P] [US1] Write integration tests for `POST /api/v1/orders/sync`, `POST /api/v1/webhooks/shopify/orders`, `GET /api/v1/orders`, and `GET /api/v1/orders/{order_id}` covering idempotent re-sync, GDPR name truncation, `set_code` persistence, and `502` upstream outage in `backend/tests/integration/test_us1_orders_api.py`

### Implementation for User Story 1

- [X] T024 [P] [US1] Implement simulated Shopify REST Admin service (`GET /admin/api/2024-10/orders.json` with synthetic multi-set orders and `POST /__admin/fault` outage toggle) in `services/shopify_mock/app.py` and `services/shopify_mock/Dockerfile`
- [X] T025 [P] [US1] Add deterministic `infer_order_set_code` mapping rule (`line_items` → `set_code` or `None`) in `backend/src/vault/domain/rules.py`
- [X] T026 [P] [US1] Implement `ShopifyHttpAdapter` (`OrderSourcePort` against `SHOPIFY_BASE_URL`, `3.0s` timeout raising `UpstreamUnavailableError`) in `backend/src/vault/persistence/adapters/shopify_adapter.py`
- [X] T027 [US1] Implement order SQL queries (idempotent upsert on `shopify_order_id UNIQUE`, `shopify_order_number UNIQUE`, `pack_count > 0`, `set_code`, list/get with bag IDs) in `backend/src/vault/persistence/repositories/order_bag_repo.py`
- [X] T028 [US1] Implement `OrderSyncService` (`sync_orders`, `ingest_webhook_order`, `list_orders`, `get_order` applying GDPR minimization and `set_code` inference inside ACID transactions) in `backend/src/vault/application/order_sync_service.py`
- [X] T029 [US1] Implement `POST /api/v1/orders/sync`, `POST /api/v1/webhooks/shopify/orders`, `GET /api/v1/orders`, and `GET /api/v1/orders/{order_id}` in `backend/src/vault/presentation/routes/orders.py` and mount in `backend/src/vault/main.py`
- [X] T030 [P] [US1] Add "Synkronisér ordrer" action button, imported orders table (displaying `shopify_order_number`, customer, `pack_count`, `set_code`), and `502` error banner in `frontend/public/index.html` and `frontend/public/app.js`

**Checkpoint**: User Story 1 works end-to-end as a standalone MVP slice with `shopify-mock`.

---

## Phase 5: User Story 2 - Oprettelse af inventarpose med fortløbende Inventar ID, label og implicit placering (Priority: P1)

**Goal**: Oprette én eller flere poser på en eksisterende ordre med strengt fortløbende `InventarID` (`ACTIVE`), generere Zebra 50,8 × 38,1 mm QR-label (med `InventarID` og `OriginalOrderID`) og bevare implicit kasseplacering uden `box_id`/`placering`-felt.

**Independent Test**: Opret 2 poser på en ordre og 1 på en anden, verificér strengt fortløbende `inventar_id`, afvisning (`404`) på ukendt ordre, gyldig inline SVG QR-label (`50,8 × 38,1 mm`) og fravær af placeringsfelter i DB/API.

### Tests for User Story 2

- [X] T031 [P] [US2] Write integration tests for `POST /api/v1/bags`, `GET /api/v1/bags` (`status` filter `ACTIVE`/`EMPTY`), and `GET /api/v1/bags/{inventar_id}/label` (sequential `inventar_id`, multiple bags per order, `404` on invalid `order_id`, `50.8 × 38.1 mm` SVG QR payload, and zero `placering`/`box_id` columns) in `backend/tests/integration/test_us2_bags_labels.py`

### Implementation for User Story 2

- [X] T032 [US2] Add `InventoryBag` SQL queries (`create_bag`, `list_bags`, `get_bag_summary`) in `backend/src/vault/persistence/repositories/order_bag_repo.py`
- [X] T033 [US2] Implement `BagStreamService` bag creation and pure-Python `segno` inline SVG QR label builder (`50.8 × 38.1 mm` metadata + `inventar_id` + `shopify_order_number`) in `backend/src/vault/application/bag_stream_service.py`
- [X] T034 [US2] Implement `POST /api/v1/bags`, `GET /api/v1/bags`, and `GET /api/v1/bags/{inventar_id}/label` in `backend/src/vault/presentation/routes/bags.py` and mount in `backend/src/vault/main.py`
- [X] T035 [P] [US2] Add bag creation controls and printable `50.8mm × 38.1mm` `@media print` / `@page` Zebra QR-label modal in `frontend/public/index.html`, `frontend/public/styles.css`, and `frontend/public/app.js`

**Checkpoint**: Bags and printable Zebra QR labels work independently on top of synced orders.

---

## Phase 6: User Story 3 - Live-registrering af kort i aktiv pose med sæt-låst genkendelsespipeline og manuel fallback (Priority: P1)

**Goal**: Server-persisteret valg/lukning af én aktiv pose ad gangen med automatisk forudvalgt sætlås fra ordren (samt manuelt skift / `"All Sets / Auto"`), 4-trins sæt-låst kortgenkendelsespipeline (`FR-007a`–`FR-007c`), 30-minutters pris-cache i `card_catalog`, bulk/hit-klassificering (`10.00` kr.), fejlrettelse uden `OwnershipLog`-støj (`FR-010`) og fuld manuel fallback (`FR-008`).

**Independent Test**: Aktivér en pose fra en `sv3pt5`-ordre, bekræft auto-sætlås og `409` ved forsøg på anden aktiv pose, kør `scanner_adapter` (blur-afvisning, sæt-låst OCR, 3-frame-bekræftelse, `0 %` kryds-sæt genoptryk), test manuel fallback ved offline priskilde, og ret et `IN_VAULT`-kort (`univ_kort_id` + flyt `inventar_id`) uden sletning eller ekstra `OwnershipLog`.

### Tests for User Story 3

- [X] T036 [P] [US3] Write unit tests for `Decimal` bulk/hit boundary (`9.99`, `10.00`, `10.01`), 30-min price cache TTL check, EUR→DKK conversion, and 4-step scanner pipeline (`blur` rejection, collector-number OCR parsing, strict `active_set_code` filter, `N=3` multi-frame confirmation, set-restricted visual fallback) in `backend/tests/unit/test_us3_stream_and_pipeline.py`
- [X] T037 [P] [US3] Write integration tests for `GET /api/v1/stream/state`, `PUT/DELETE /api/v1/stream/active-bag`, `PUT /api/v1/stream/active-set`, `POST /api/v1/stream/cards` (cross-set `409` rejection & missing active bag `409`), `POST /api/v1/bags/{inventar_id}/cards` (manual fallback & pricing outage resilience), `GET /api/v1/catalog/cards`, and `PATCH /api/v1/cards/{unik_kort_id}` (`FR-010` update without `OwnershipLog` row and `409` on non-`IN_VAULT` / `EMPTY` target bag) in `backend/tests/integration/test_us3_stream_registration.py`

### Implementation for User Story 3

- [X] T038 [P] [US3] Add `classify_is_hit` (`Decimal`), `is_price_cache_fresh` (30 min TTL), `convert_eur_to_dkk` (`ROUND_HALF_UP`), and set-lock enforcement rules in `backend/src/vault/domain/rules.py`
- [X] T039 [P] [US3] Implement `SystemConfigRepository` on singleton `system_settings` (`config_id = 1`, `bulk_threshold_dkk`, `vault_aging_days`, `active_bag_id`, `active_set_code`) in `backend/src/vault/persistence/repositories/config_repo.py`
- [X] T040 [P] [US3] Implement `PokemonTcgPricingAdapter` (`CardPricingPort` calling `https://api.pokemontcg.io/v2/cards/{id}` with `X-Api-Key`, `2.5s` timeout, and graceful `None` fallback on network/rate-limit failure) in `backend/src/vault/persistence/adapters/pricing_adapter.py`
- [X] T041 [US3] Implement `CatalogCardRepository` (sæt/nummer catalog lookup, manual catalog upsert, 30-min price cache update, atomic `CardItem` `IN_VAULT` + `OwnershipLog` `INIT` insert, and `FR-010` `IN_VAULT` card correction on `univ_kort_id`/`inventar_id`/`is_hit` without `OwnershipLog`) in `backend/src/vault/persistence/repositories/catalog_card_repo.py`
- [X] T042 [US3] Extend `BagStreamService` with `get_stream_state`, `activate_stream_bag` (409 guard + auto-prefill `active_set_code` from order), `close_stream_bag`, `set_active_set`, `register_in_active_stream_bag`, `register_in_bag`, `search_catalog`, and `correct_card` in `backend/src/vault/application/bag_stream_service.py`
- [X] T043 [US3] Implement stream endpoints (`GET /api/v1/stream/state`, `PUT/DELETE /api/v1/stream/active-bag`, `PUT /api/v1/stream/active-set`, `POST /api/v1/stream/cards`) in `backend/src/vault/presentation/routes/stream.py` and card/catalog endpoints (`POST /api/v1/bags/{inventar_id}/cards`, `PATCH /api/v1/cards/{unik_kort_id}`, `GET /api/v1/catalog/cards`) in `backend/src/vault/presentation/routes/cards.py`, mounted in `backend/src/vault/main.py`
- [X] T044 [P] [US3] Implement standalone 4-step set-locked scanner pipeline (`pipeline.py`: blur rejection, collector-number OCR parsing, `GET /api/v1/catalog/cards?set_code=...&card_number=...`, `N=3` multi-frame buffer, set-restricted visual fallback) and `HanClinto/CollectorVision` (AGPL-3.0) + `--simulate` HTTP client (`POST /api/v1/stream/cards`) in `scanner_adapter/pipeline.py`, `scanner_adapter/collectorvision_adapter.py`, and `scanner_adapter/README.md`
- [X] T045 [P] [US3] Implement OBS-friendly Stream view (active bag selector/closer, auto-prefilled set-lock dropdown with `"All Sets / Auto"`, live scanned card feed with Hit/Bulk badges, inline `IN_VAULT` correction form, and set-filtered manual fallback registration) in `frontend/public/index.html`, `frontend/public/styles.css`, and `frontend/public/app.js`

**Checkpoint**: Live stream bag selection, set-locked 4-step recognition pipeline, manual fallback, and card correction work end-to-end.

---

## Phase 7: User Story 4 - Søgning efter pose eller kunde med fuldt indholds- og ejerskabsoverblik (Priority: P1)

**Goal**: Søg via `InventarID` (indtastet eller QR-scan) for at se posestatus, oprindeligt ordrenummer og alle kort med individuel ejer (delt ejerskab), samt søg via kundenavn/Twitch-navn med filtre på posestatus, kortstatus og donation.

**Independent Test**: Søg på pose med delt ejerskab og se alle kort + ejere; søg på kunde og bekræft at kun kundens egne kort vises med `inventar_id`; test statusfiltre og tom/ukendt søgning (`404`/tom liste).

### Tests for User Story 4

- [X] T046 [P] [US4] Write integration tests for `GET /api/v1/bags/{inventar_id}` (shared ownership across multiple owners, `card_status`/`donated` filters, `404` unknown bag) and `GET /api/v1/cards` (`customer` name/Twitch query, `inventar_id`, `bag_status`, `card_status`, `donated` filters) in `backend/tests/integration/test_us4_search.py`

### Implementation for User Story 4

- [X] T047 [US4] Add `get_bag_detail` (joining `orders`, `card_items`, `card_catalog`, `users`) and multi-filter `search_cards` SQL queries in `backend/src/vault/persistence/repositories/order_bag_repo.py` and `backend/src/vault/persistence/repositories/catalog_card_repo.py`
- [X] T048 [US4] Implement `SearchOverviewService` (`get_bag_detail`, `search_cards`) in `backend/src/vault/application/search_overview_service.py`
- [X] T049 [US4] Wire `GET /api/v1/bags/{inventar_id}` in `backend/src/vault/presentation/routes/bags.py` and `GET /api/v1/cards` in `backend/src/vault/presentation/routes/cards.py`
- [X] T050 [P] [US4] Add Warehouse Search view (`InventarID` / QR-wedge input, customer/Twitch search input, and `ACTIVE`/`EMPTY`/`IN_VAULT`/`SHIPPED`/donated filters) in `frontend/public/index.html` and `frontend/public/app.js`

**Checkpoint**: Bag lookup (including shared ownership) and customer search work cleanly without opening physical bags.

---

## Phase 8: User Story 5 - Enkelt lageroverblik over kort på lager og liggetid (Priority: P1)

**Goal**: Vise et graf-frit overblik over `IN_VAULT`-kort, aktive poser og berørte kunder (uden `EMPTY`-poser) samt persisteret bulk-/liggetidsgrænse (60 dage standard) med ad-hoc dags-override pr. visning.

**Independent Test**: Opret kort ældre/yngre end grænsen samt `SHIPPED`/`EMPTY` poser, verificér nøgletal, bekræft ad-hoc `older_than_days` override og at opdaterede `settings` overlever restart (`422` ved negative værdier).

### Tests for User Story 5

- [X] T051 [P] [US5] Write integration tests for `GET /api/v1/vault/overview` (excluding `EMPTY` bags and `SHIPPED` cards, 60-day default + ad-hoc `older_than_days` override, `0` matches) and `GET/PATCH /api/v1/settings` (persistent `bulk_threshold_dkk` & `vault_aging_days` across restarts, `422` on negative inputs) in `backend/tests/integration/test_us5_vault_overview_settings.py`

### Implementation for User Story 5

- [X] T052 [US5] Add `get_vault_overview_metrics` (`total_in_vault_cards`, `active_bags_count`, `affected_customers_count`, aged `IN_VAULT` cards list excluding `EMPTY` bags) SQL query in `backend/src/vault/persistence/repositories/catalog_card_repo.py`
- [X] T053 [US5] Extend `SearchOverviewService` with `get_vault_overview` (applying global default or ad-hoc `older_than_days`) and `get_settings` / `update_settings` (validating non-negative values) in `backend/src/vault/application/search_overview_service.py`
- [X] T054 [US5] Implement `GET /api/v1/vault/overview`, `GET /api/v1/settings`, and `PATCH /api/v1/settings` in `backend/src/vault/presentation/routes/vault_settings.py` and mount in `backend/src/vault/main.py`
- [X] T055 [P] [US5] Add graph-free Warehouse Overview panel (counts, ad-hoc aging days filter, aged cards table) and persistent Settings panel (`bulk_threshold_dkk`, `vault_aging_days`) in `frontend/public/index.html` and `frontend/public/app.js`

**Checkpoint**: Graph-free warehouse overview and globally persisted thresholds work independently.

---

## Phase 9: User Story 6 - Anmodninger, forsendelse, donation og plukliste med automatisk tømning (Priority: P1)

**Goal**: Registrere anmodninger (`SHIPMENT`, `TRADE`, `DONATION`, `BUYBACK`) med `409`-konfliktværn, annullere uafsendte/ulåste anmodninger tilbage til `IN_VAULT` (`FR-014`), overføre donationer til `SYSTEM_DONATION` i én ACID-transaktion, generere grupperet plukliste (*"Tag hele pose #ID"* vs. enkeltkort) og automatisk markere tomme poser som `EMPTY` ved `SHIPPED`.

**Independent Test**: Test konflikt-afvisning (`409`), annullering af `PENDING_SHIPMENT` og `LOCKED_IN_TRADE` tilbage til `IN_VAULT`, 1-trins `DONATION` til `SYSTEM_DONATION` (`IN_VAULT` bevares), plukliste grupperet efter `InventarID` og delvis vs. hel tømning af pose ved `SHIPPED`.

### Tests for User Story 6

- [X] T056 [P] [US6] Write unit tests for `build_picklist_groups` (`"Tag hele pose #<ID>"` when all remaining non-`SHIPPED` cards in bag are included vs. itemized card metadata) and request cancellation state guards in `backend/tests/unit/test_us6_picklist_and_requests.py`
- [X] T057 [P] [US6] Write integration tests for `POST /api/v1/requests` (`SHIPMENT`, `TRADE`, `DONATION`, `409` on already locked/shipped cards), `POST /api/v1/requests/cancel` (`FR-014` releasing `PENDING_SHIPMENT`/`LOCKED_IN_TRADE` to `IN_VAULT`, `409` if already `SHIPPED`), `GET /api/v1/shipments`, `GET /api/v1/shipments/{shipment_id}`, `GET /api/v1/shipments/{shipment_id}/picklist`, and `PATCH /api/v1/shipments/{shipment_id}` (`SHIPPED` + `OwnershipLog` + automatic `EMPTY` vs. remaining `ACTIVE` bags) in `backend/tests/integration/test_us6_requests_shipments_donations.py`

### Implementation for User Story 6

- [X] T058 [P] [US6] Add `build_picklist_groups` and request/shipment transition validation rules in `backend/src/vault/domain/rules.py`
- [X] T059 [US6] Implement `ShipmentRepository` using ACID `with conn.transaction():` + `SELECT ... FOR UPDATE` (`create_shipment_or_lock_trade`, `execute_donation`, `cancel_pending_request`, `list_shipments`, `get_shipment`, `get_picklist_rows`, `confirm_shipment_shipped` updating `card_items`, `ownership_logs`, `shipments`, and auto-marking emptied `inventory_bags` as `EMPTY`) in `backend/src/vault/persistence/repositories/shipment_repo.py`
- [X] T060 [US6] Implement `FulfillmentTradeService` (`create_request`, `cancel_request`, `list_shipments`, `get_shipment`, `get_picklist`, `update_shipment_status`) in `backend/src/vault/application/fulfillment_trade_service.py`
- [X] T061 [US6] Implement `POST /api/v1/requests` and `POST /api/v1/requests/cancel` in `backend/src/vault/presentation/routes/requests_trades.py` and `GET /api/v1/shipments`, `GET /api/v1/shipments/{shipment_id}`, `GET /api/v1/shipments/{shipment_id}/picklist`, and `PATCH /api/v1/shipments/{shipment_id}` in `backend/src/vault/presentation/routes/shipments.py`, mounted in `backend/src/vault/main.py`
- [X] T062 [P] [US6] Add Warehouse fulfillment UI (create shipment/donation requests, cancel pending requests, grouped picklist display showing `"Tag hele pose #ID"` or card images/details, and confirm `SHIPPED` button) in `frontend/public/index.html`, `frontend/public/styles.css`, and `frontend/public/app.js`

**Checkpoint**: Full physical & logical P1 fulfillment lifecycle (request, cancel, donation, picklist, shipment, auto-`EMPTY`) is complete.

---

## Phase 10: User Story 7 - Kundeportefølje-data og historik (Priority: P2)

**Goal**: Levere kundens aktuelle lagerkort (`IN_VAULT`) og historik over tidligere trukne og afsendte kort (`SHIPPED`) beriget med `CardCatalog`-stamdata og `cached_price`, strengt afgrænset via RBAC (`ADMIN` eller egen `CUSTOMER`).

**Independent Test**: Kald `GET /api/v1/users/{user_id}/cards` med `ADMIN` og kundens eget token (`in_vault` + `history` + `cached_price` + `store_credit`), og bekræft `401` uden token samt `403` når anden kunde forespørger fremmed `user_id`.

### Tests for User Story 7

- [X] T063 [P] [US7] Write integration tests for `GET /api/v1/users/{user_id}/cards` (`in_vault` + `SHIPPED` history joined with `card_catalog` including `cached_price`, `store_credit`, `401` unauthenticated, `403` cross-customer access, `404` unknown user) in `backend/tests/integration/test_us7_portfolio.py`

### Implementation for User Story 7

- [X] T064 [US7] Add `get_user_portfolio_cards` SQL queries (fetching user summary + `IN_VAULT` cards + historical pulled/`SHIPPED` cards joined with `card_catalog`) in `backend/src/vault/persistence/repositories/catalog_card_repo.py`
- [X] T065 [US7] Extend `SearchOverviewService` with `get_user_portfolio` in `backend/src/vault/application/search_overview_service.py`
- [X] T066 [US7] Implement `GET /api/v1/users/{user_id}/cards` guarded by `require_self_or_admin` in `backend/src/vault/presentation/routes/users.py` and mount in `backend/src/vault/main.py`

**Checkpoint**: Customer portfolio API (`US-10`) is ready for future customer-facing frontend consumption.

---

## Phase 11: User Story 8 - Digital ejerskabsoverdragelse (bytte) og opkøb til store credit (Priority: P2)

**Goal**: Gennemføre digitalt bytte (`TRADE`) mellem kunder (hvor kortet returnerer til `IN_VAULT` under den nye ejer) og opkøb til virksomheden (`BUYBACK` → `SYSTEM_COMPANY` med `+1 store_credit` pr. kort i MVP) i én samlet ACID-transaktion uden fysisk håndtering.

**Independent Test**: Gennemfør 1-vejs og 2-vejs `TRADE` mellem to kunder samt `BUYBACK` til `SYSTEM_COMPANY`, verificér `+1 store_credit`, returnering til `IN_VAULT`, uændret `inventar_id`, `OwnershipLog`-poster, afvisning på `SHIPPED`-kort og komplet rollback ved simuleret midtvejsfejl.

### Tests for User Story 8

- [X] T067 [P] [US8] Write integration tests for `POST /api/v1/trades` and `POST /api/v1/requests` (`type="BUYBACK"`): atomic `TRADE` returning cards from `IN_VAULT`/`LOCKED_IN_TRADE` to `IN_VAULT` under new owner + `OwnershipLog`, atomic `BUYBACK` to `SYSTEM_COMPANY` + `+1 store_credit` per card, unchanged `inventar_id`, `409` on `SHIPPED` cards, and full ACID rollback on injected mid-transaction error in `backend/tests/integration/test_us8_trades_and_buyback.py`

### Implementation for User Story 8

- [X] T068 [US8] Add atomic `execute_trade_or_buyback` method (`SELECT ... FOR UPDATE` on all target cards and users, update `current_owner_id`, set `status = 'IN_VAULT'`, increment `store_credit` by `+1` per card for `BUYBACK`, append `OwnershipLog` `TRADE`/`BUYBACK`) in `backend/src/vault/persistence/repositories/shipment_repo.py`
- [X] T069 [US8] Extend `FulfillmentTradeService` with `execute_trade_or_buyback` and `BUYBACK` request routing in `backend/src/vault/application/fulfillment_trade_service.py`
- [X] T070 [US8] Implement `POST /api/v1/trades` in `backend/src/vault/presentation/routes/requests_trades.py`

**Checkpoint**: Digital trading and store-credit buyback work atomically without physical bag movement.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Kontraktverifikation mellem FastAPI og Swagger UI, dokumentation til drift/backup og samlet end-to-end quickstart-validering.

- [X] T071 [P] Implement OpenAPI contract parity test verifying all routes, HTTP methods, and status codes in `spec/swagger.json` match FastAPI's generated OpenAPI schema in `backend/tests/contract/test_openapi_sync.py`
- [X] T072 [P] Write operational documentation covering 3-layer architecture, `.env` setup, `docker compose up --build`, PostgreSQL `pg_dump` backup & restore commands, and `scanner_adapter` usage in `README.md`
- [X] T073 Run full validation per `specs/001-digital-card-vault/quickstart.md` (`docker compose up --build -d`, `docker compose exec backend pytest -v`, 3-layer `grep` import check, secret scan, and `docker compose restart` persistence check)

---

## Phase 13: Product Walkthrough Refinements (`US1`–`US9` UX, Multi-Set Orders, Energy Cards & Live Preview)

**Purpose**: Implementere samtlige forbedringer og afklaringer (`D1`–`D4`) fra den manuelle produktgennemgang (2026-12-03): fler-sæts ordrelinjer (`order_items`) og sæt pr. pose, basis-energikort og udvidet billedkatalog, forenklet *"Start stream"*-workflow med kort-grid og MJPEG live kamera-preview, blød custom-pose-advarsel, default pose-/kortoversigt + original ejer + korthistorik-modal, redesignet anmodnings-UI med søgbar kundevælger og `"Frigiv låst kort"` samt plukliste som popup-modal.

### Tests for Phase 13 (Spec-First — skriv FØR implementering, ændr aldrig eksisterende tests)

- [X] T074 [P] [US3] Write unit tests for `ENERGY` set-lock exemption (`enforce_set_lock("ENERGY", "sv3pt5")` allowed), per-line set inference (`parse_order_line_items`), and per-bag `resolve_active_set_code` precedence (`bag.set_code` → `order.set_code` → `ALL`) in `backend/tests/unit/test_phase13_walkthrough_rules.py`
- [X] T075 [P] [US1][US2][US4][US6] Write integration tests for `order_items` persistence on mixed-set orders, `POST /api/v1/bags` with `order_item_id`/`set_code` (and custom extra bag support), `ENERGY` card registration under active set lock, `original_owner` in `GET /api/v1/bags/{inventar_id}`, `GET /api/v1/cards/{unik_kort_id}/history` (ordered `OwnershipLog` + `401`/`403`/`404`), and `GET /api/v1/users` (`ADMIN`-only searchable customer list + `403` for `CUSTOMER`) in `backend/tests/integration/test_phase13_walkthrough_api.py`

### Backend & Data Model Implementation

- [X] T076 [US1][US2][US3] Add idempotent `order_items` table and `inventory_bags.{order_item_id, set_code}` columns (`ALTER TABLE ... ADD COLUMN IF NOT EXISTS`) plus expanded multi-set `card_catalog` seed (15–30 cards with `images.pokemontcg.io` URLs across `sv3pt5`, `sv7`, `sv8`, `sv6`, `sv4pt5` + 9 basic `ENERGY` cards) in `backend/src/vault/persistence/schema.sql`, and mirror rich multi-set orders/packs in `services/shopify_mock/app.py` and `backend/src/vault/persistence/seed_demo.py`
- [X] T077 [P] [US1][US3] Extend pure-stdlib domain models (`OrderItem`, `OwnershipLogDetail`, `InventoryBag.{order_item_id, set_code}`, `BagDetail.original_owner`) and rules (`ENERGY` exemption in `enforce_set_lock`, per-line `infer_line_set_code`) in `backend/src/vault/domain/models.py` and `backend/src/vault/domain/rules.py`
- [X] T078 [US1][US2][US4][US6] Update persistence repositories (`order_bag_repo.py` for `order_items` insert/read, per-bag `order_item_id`/`set_code`, and `original_owner` join on `get_bag_detail`; `catalog_card_repo.py` for `get_card_history`; `user_repo.py` for `list_users` with search/role filter) in `backend/src/vault/persistence/repositories/`
- [X] T079 [US1][US2][US3][US4][US6] Wire new use-cases in application services (`order_sync_service.py` storing `order_items`, `bag_stream_service.py` supporting `order_item_id`/`set_code` and `bag.set_code` auto-lock + `ENERGY` pass-through, `search_overview_service.py` exposing `get_card_history` and `list_users`) in `backend/src/vault/application/`
- [X] T080 [US1][US2][US4][US6] Update Pydantic DTOs (`OrderItemSummary`, `OrderResponse.items`, `BagCreateRequest.{order_item_id, set_code}`, `BagDetailResponse.original_owner`, `OwnershipLogItem`, `CardHistoryResponse`) and mount `GET /api/v1/cards/{unik_kort_id}/history` + `GET /api/v1/users` in `backend/src/vault/presentation/schemas.py` and `backend/src/vault/presentation/routes/{orders,bags,cards,users}.py`, then sync `specs/001-digital-card-vault/contracts/swagger.json` and `spec/swagger.json`

### Local Scanner Live Preview & Host Guide (`US4` / D3)

- [X] T081 [P] [US3] Add optional local MJPEG preview HTTP server (`--preview-port 8090` serving `/stream.mjpg` with card-box/streak status overlay and `/status` JSON with localhost CORS) in `scanner_adapter/collectorvision_adapter.py` (maintaining 0 scanner imports in `backend/` and AGPL-3.0 isolation) + unit tests for preview framing/state in `backend/tests/unit/test_phase13_walkthrough_rules.py`
- [X] T082 [P] [US3] Add step-by-step local Windows/host webcam setup guide (Python venv, `opencv-python`, `collectorvision`, `rapidocr-onnxruntime`, `--camera 0 --preview-port 8090` against Docker PackMedOs) in `manual_test_guide.md` and `scanner_adapter/README.md`

### Frontend UX Rework (`US2`, `US3`, `US4`, `US6`, `US8`, `US9`)

- [X] T083 [US2] Add soft custom-bag warning modal/confirmation when creating a bag on an order that already has `bags >= pack_count` in `frontend/public/index.html` and `frontend/public/app.js`
- [X] T084 [US3] Rework Streamer UI into the simplified **"Start stream"** workflow: order queue with pack progress → dedicated Live Stream view → select order → view sets/packs → click pack to auto-create & activate bag (with 1-click Zebra label) → visual card grid with card images for the active set + dedicated Energy cards bar + live MJPEG camera preview panel (with offline fallback) → **"Luk pose"** → remaining packs → next order in `frontend/public/index.html`, `frontend/public/styles.css`, and `frontend/public/app.js`
- [X] T085 [US4] Upgrade Warehouse Search view (`Lager`): auto-load browsable **"Alle poser"** / **"Alle kort"** overview tabs on entry, display `original_owner` alongside `OriginalOrderID` in the bag header, and open an **Ownership History popup modal** (`GET /api/v1/cards/{unik_kort_id}/history`) when clicking any unique card in `frontend/public/index.html`, `frontend/public/styles.css`, and `frontend/public/app.js`
- [X] T086 [US6] Redesign Warehouse Request UI under a single clear header (`"Håndtér kundekort"`) with unified type selector (`Forsendelse`, `Donation`, `Frigiv låst kort`), searchable customer dropdown (`GET /api/v1/users`), and dynamic bag/card picker populated from the selected customer's eligible bags/cards (zero manual UUID input) in `frontend/public/index.html`, `frontend/public/styles.css`, and `frontend/public/app.js`
- [X] T087 [US6] Convert the Shipment Picklist from an inline bottom block into a centered **popup modal** (matching the Zebra label modal pattern, with `"Tag hele pose #ID"` / itemized card images, tracking input, and confirm `SHIPPED` action) in `frontend/public/index.html`, `frontend/public/styles.css`, and `frontend/public/app.js`
- [X] T088 [US1][US3] Add persistent `card_sets` table (`set_code PRIMARY KEY, name, series, printed_total`) in `backend/src/vault/persistence/schema.sql`, populate it from `PokemonTCG/pokemon-tcg-data` (`sets/en.json`) in `backend/src/vault/persistence/catalog_sync.py`, expose `GET /api/v1/catalog/sets` (and update `swagger.json`), and drive order set-inference in `backend/src/vault/domain/rules.py` / `order_sync_service.py` from persisted sets instead of hardcoded maps
- [X] T089 [US3] Remove hardcoded Pokémon sets/cards (`KNOWN_SETS` in `frontend/public/app.js`, pack list in `frontend/public/shop.js`, and any other hardcoded set/card lists in `frontend/public/`) so all available sets and cards are fetched dynamically from `GET /api/v1/catalog/sets` and `GET /api/v1/catalog`
- [X] T090 [US1][US3] Add **Mega Evolution — Delta Reign (`me6`)** to the Pokémon catalog (`SUPPORTED_SETS` and `SET_PAD_WIDTH` in `backend/src/vault/persistence/catalog_sync.py` and refresh `backend/src/vault/persistence/data/catalog_sets.json` via `--fetch`)
- [X] T091 [US8] Persist pending trade proposals in PostgreSQL (add `trade_proposals` table in `backend/src/vault/persistence/schema.sql`, repository/service/routes for creating, listing, accepting, and cancelling proposals, sync `swagger.json`, and migrate `frontend/public/shop.js` off `localStorage` `packmedos_pending_trades_v2`)
- [X] T092 [US3][US5] Seed the **29 active PackMedOs booster-pack sets** (from `https://www.packmedos.dk/booster-packs`: *151, Crown Zenith, Black Bolt, Ascended Heroes, Brilliant Stars, White Flare, Prismatic Evolutions, Pokémon GO, Chilling Reign, Silver Tempest, 30th Celebration, Phantasmal Flames, Paldea Evolved, Darkness Ablaze, Destined Rivals, Twilight Masquerade, Surging Sparks, Stellar Crown, Shrouded Fable, Paradox Rift, Obsidian Flames, Mega Evolution, Pitch Black, Delta Reign, Scarlet & Violet Base, Journey Together, Chaos Rising, Perfect Order, Temporal Forces*) via `PokemonTCG/pokemon-tcg-data` (`sets/en.json` lookup) with `is_active = TRUE` on `card_sets`; keep any already-seeded non-PackMedOs sets (e.g. `sv4pt5` Paldean Fates) in PostgreSQL with `is_active = FALSE`, and do **not** pre-fetch other upstream sets (leave them for `T093`); add `PATCH /api/v1/catalog/sets/{set_code}` + `?active_only=true` filter (sync `swagger.json`), ensure `frontend/public/app.js` queries cards per set/search, and add a **"Kort-sortiment"** section in **"Lager"** with a popup modal to toggle active sets (reflected in Streamer set-lock and `shop.html`, while cards from inactive sets remain in PostgreSQL)
- [X] T093 [US3][US5] Add **"Søg efter nye sæt"** upstream set discovery & import inside **"Kort-sortiment"**: add `ADMIN`-only `GET /api/v1/catalog/sets/upstream` (lists sets from `PokemonTCG/pokemon-tcg-data` not yet in `card_sets`) and `POST /api/v1/catalog/sets/import` (fetches and inserts one or all selected sets into PostgreSQL; sync `swagger.json`), plus a popup UI with a Search button, per-row **Tilføj** and **Tilføj alle** buttons, and a post-import prompt per row asking whether to activate the set in the assortment (shop/set-lock)
- [X] T094 [P] Update class, domain, and ER diagrams in `eksamensarbejde/team/systemudvikling` (where applicable) to reflect the new Phase 13 schema and domain logic (`card_sets` incl. `is_active`, `trade_proposals`, `order_items`, and per-bag `set_code`)

### Phase 13 Verification

- [X] T095 Run full regression & contract verification (`docker compose up --build -d`, `docker compose exec backend pytest -v`, `test_openapi_sync.py`, 3-layer AST import check, AGPL boundary check, `node --check frontend/public/app.js`, and `docker compose run --rm --build seed` walkthrough check)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup)**: Ingen afhængigheder — starter straks.
- **Phase 2 (Foundational)**: Afhænger af Phase 1 — **BLOKERER** alle User Stories.
- **Phase 3 (`US9` — Auth/RBAC/GDPR/Audit)**: Afhænger af Phase 2 — anbefales først blandt P1-historier, så alle efterfølgende API-routes sikres med JWT/RBAC fra start.
- **Phase 4 (`US1` — Ordresynkronisering)**: Afhænger af Phase 2 & Phase 3.
- **Phase 5 (`US2` — Pose & Zebra Label)**: Afhænger af Phase 4 (`orders`).
- **Phase 6 (`US3` — Live-registrering & Sæt-låst Pipeline)**: Afhænger af Phase 5 (`inventory_bags`) og Phase 2 (`system_settings`, `card_catalog`).
- **Phases 7, 8, 9 (`US4`, `US5`, `US6`)**: Afhænger af Phase 6 (`card_items` i poser); kan køres parallelt af forskellige teammedlemmer efter Phase 6.
- **Phases 10 & 11 (`US7`, `US8`)**: Prioritet P2; afhænger af Phase 6 (`card_items`) og Phase 9 (`SHIPPED`/`LOCKED_IN_TRADE`-tilstande); kan køres parallelt indbyrdes.
- **Phase 12 (Polish)**: Afhænger af alle ønskede User Stories.

```mermaid
flowchart TD
    P1["Phase 1: Setup"] --> P2["Phase 2: Foundational"]
    P2 --> US9["Phase 3: US9 (Auth, RBAC, GDPR, Audit)"]
    US9 --> US1["Phase 4: US1 (Shopify Order Sync)"]
    US1 --> US2["Phase 5: US2 (InventoryBag & QR Label)"]
    US2 --> US3["Phase 6: US3 (Set-Locked Live Scanning)"]
    US3 --> US4["Phase 7: US4 (Bag & Customer Search)"]
    US3 --> US5["Phase 8: US5 (Vault Overview & Settings)"]
    US3 --> US6["Phase 9: US6 (Requests, Picklist, Shipments, Donations)"]
    US6 --> US7["Phase 10: US7 (Customer Portfolio API)"]
    US6 --> US8["Phase 11: US8 (Trades & Store Credit)"]
    US4 --> P12["Phase 12: Polish & Quickstart Validation"]
    US5 --> P12
    US7 --> P12
    US8 --> P12
```

### Parallel Opportunities

- **Setup & Foundational**: `T003`, `T004`, `T005` parallelt; `T008`, `T009`, `T011`, `T013` parallelt.
- **Inden for hver User Story**: Alle test-opgaver (`[P]`) og uafhængige lag-opgaver (fx `domain/rules.py`, `persistence/adapters/`, `scanner_adapter/`, `frontend/`) kan køres parallelt, før service/route-wiring samles.
- **Efter Phase 6 (`US3`)**: `US4` (Søgning), `US5` (Lageroverblik) og `US6` (Forsendelse/Donation/Plukliste) kan udvikles parallelt i separate filer/services.

---

## Parallel Example: User Story 3 (`US3`)

```bash
# Kør spec-first tests og uafhængige adapter/config-moduler parallelt:
Task: "T036 [P] [US3] Unit tests for Decimal threshold, cache TTL, and 4-step pipeline in backend/tests/unit/test_us3_stream_and_pipeline.py"
Task: "T037 [P] [US3] Integration tests for stream state, set lock, manual fallback, and FR-010 correction in backend/tests/integration/test_us3_stream_registration.py"
Task: "T038 [P] [US3] Add classify_is_hit, cache TTL, EUR->DKK, and set-lock rules in backend/src/vault/domain/rules.py"
Task: "T039 [P] [US3] Implement SystemConfigRepository in backend/src/vault/persistence/repositories/config_repo.py"
Task: "T040 [P] [US3] Implement PokemonTcgPricingAdapter in backend/src/vault/persistence/adapters/pricing_adapter.py"
Task: "T044 [P] [US3] Implement standalone 4-step scanner pipeline in scanner_adapter/pipeline.py and scanner_adapter/collectorvision_adapter.py"
```

---

## Implementation Strategy

### MVP First (Vertical Core Slice: Phases 1–6)
1. Gennemfør **Phase 1–2** (Docker, PostgreSQL-skema, ren stdlib-domænekerne, Composition Root).
2. Gennemfør **Phase 3 (`US9`)** → fail-closed JWT/RBAC og DB-revisionsspor er aktivt fra første endpoint.
3. Gennemfør **Phase 4 (`US1`) → Phase 5 (`US2`) → Phase 6 (`US3`)** → komplet end-to-end live-stream-flow: ordreimport fra `shopify-mock` → pose med fortløbende `InventarID` & QR-label → sæt-låst 4-trins kortscanning + manuel fallback.
4. **STOP & VALIDÉR**: Kør `pytest` og afprøv stream-flowet i browser-UI ved siden af OBS.

### Incremental Delivery (P1 Lagerdrift + P2 Portefølje & Bytte)
5. Tilføj **Phase 7 (`US4`)**, **Phase 8 (`US5`)** og **Phase 9 (`US6`)** (kan fordeles mellem gruppens medlemmer) for fuld P1-lagerdrift (søgning, 60-dages overblik, anmodninger/annullering, donation, plukliste, automatisk `EMPTY`).
6. Tilføj **Phase 10 (`US7`)** og **Phase 11 (`US8`)** (P2: kundeportefølje-API + digitalt bytte & `+1` store credit).
7. Afslut med **Phase 12** (OpenAPI-kontraktparitet, `README.md` og fuld `quickstart.md`-verifikation).

---

## Notes

- `[P]` = paralleliserbar opgave (forskellige filer, ingen blokerende afhængighed).
- `[US#]` = sporing til User Story i [spec.md](./spec.md).
- Kør `/speckit-analyze` efter opgavelisten er genereret for at verificere 100 % konsistens mellem `spec.md`, `plan.md`, `data-model.md`, `contracts/swagger.json` og `tasks.md`, før `/speckit-implement` startes.


---

## Phase 14: Convergence

- [X] T096 Update `eksamensarbejde/team/prompt_log.md` with AI prompt and architectural decision entries covering Phase 13–15 (`T074`–`T095`), `constitution.md` `v1.2.0` Princip III clarification, and convergence per Constitution Workflow Gate (CRITICAL) (partial)
- [X] T097 Update the demo seed console summary in `backend/src/vault/persistence/seed_demo.py` to report the actual loaded `SUPPORTED_SETS` / active set count instead of the hardcoded `"5 saet"` message per T092 / plan: Phase 15 (partial)
