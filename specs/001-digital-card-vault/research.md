# Research & Arkitekturbeslutninger: Pack Med Os – Digitalt Kortlager (MVP)

**Feature**: `001-digital-card-vault` | **Dato**: 2026-12-01  
**Formål**: Løse alle tekniske valg og integrationsgrænser efter `/speckit-clarify` og opdateringen til sæt-låst genkendelsespipeline før Phase 1-design (`data-model.md`, `contracts/`, `quickstart.md` og `plan.md`) i overensstemmelse med [constitution.md](../../.specify/memory/constitution.md) (`v1.1.0`) og [spec.md](./spec.md).

---

## R1 — Backend-stack og 3-lags Python-arkitektur + Ports & Adapters

- **Decision**: Backend implementeres i **Python 3.12** (`python:3.12-slim`) med **FastAPI** og **Uvicorn** i en streng 3-lags arkitektur (`presentation` → `application` → `domain` ← `persistence`), samlet via en eksplicit Composition Root i `backend/src/vault/main.py`. **Pydantic v2** anvendes udelukkende i `presentation/` som HTTP wire-DTO'er, mens `domain/` skrives i 100 % ren Python-standardbibliotekskode (`dataclasses`, `Decimal`, `StrEnum`, `UUID`, `datetime`, `typing.Protocol`) uden afhængigheder til web-framework eller databasedriver. `application/` orkestrerer use cases og ACID-transaktioner, og `persistence/` rummer rå SQL-repositories og eksterne HTTP-adaptere.
- **Rationale**: Opfylder [constitution.md](../../.specify/memory/constitution.md) Princip IV og IX samt SWA Session 8 (`example-python`), hvor lag-retningen kan verificeres automatisk via faktiske Python-imports (`grep` / AST-test). Adskillelsen gør forretningslogikken deterministisk og unit-testbar uden database eller HTTP-server og forhindrer "shortcut"-genveje fra `presentation` direkte til `persistence`.
- **Alternatives considered**:
  - *Django / DRF*: For tungt og kobler domæneentiteter tæt til ORM-livscyklus.
  - *SQLAlchemy ORM*: Eksplicit fravalgt i `constitution.md` for at bevare gennemskuelige `SELECT ... FOR UPDATE`-grænser og rå parametriseret SQL.
  - *Eksponering af domæneklasser direkte over HTTP*: Kobler domænet til serialiseringsframeworket.

---

## R2 — Database og Transaktionsmodel (`PostgreSQL 16` + `psycopg` v3)

- **Decision**: **PostgreSQL 16** (`postgres:16-alpine`) anvendes som Single Source of Truth med **`psycopg[binary]` v3** og **`psycopg_pool.ConnectionPool`** samt rå parametriseret SQL (`%s`-placeholders, ingen ORM). Alle muterende ejerskabs- og forsendelsesoperationer (`INIT`, `TRADE`, `BUYBACK`, `DONATION`, `SHIPMENT`, samt anmodningsannullering og kortrettelse) afvikles i eksplicitte `with conn.transaction():`-blokke med rækkelåsning (`SELECT ... FOR UPDATE`). Data persisteres i navngivet Docker-volume (`postgres_data`), `ownership_logs` beskyttes med en `BEFORE UPDATE OR DELETE`-trigger (`prevent_ownership_log_mutation`), `card_items` beskyttes med en `BEFORE DELETE`-trigger (`prevent_card_item_delete`), og PostgreSQL eksponeres kun på det interne Docker-netværk (`5432` uden host-portbinding i standard `docker-compose.yml`).
- **Rationale**: Vaulting-mønsteret kræver stærk konsistens (ACID) på tværs af `card_items`, `ownership_logs`, `users.store_credit`, `shipments`, `shipment_items`, `inventory_bags` og `system_settings` (Princip I, III, VII og `NFR-05`). PostgreSQL giver desuden native `GENERATED ALWAYS AS IDENTITY` til strengt fortløbende `inventar_id` og `gen_random_uuid()` til `unik_kort_id`. Ved ~17 pakker pr. travl stream-dag er én PostgreSQL-container rigelig og uden unødig driftskompleksitet.
- **Alternatives considered**:
  - *MongoDB*: Svagere relationelle foreign keys og fler-række transaktioner til revisionsspor + `store_credit`.
  - *SQLite*: Mangler fuld row-level låsning og realistisk multi-container netværksadskillelse.
  - *MySQL 8*: Mindre ergonomisk `RETURNING` og trigger/DDL-semantik sammenlignet med PostgreSQL 16.

---

## R3 — 4-trins Sæt-låst Kortgenkendelsespipeline (`FR-007a`–`FR-007c`, `SC-009`) & `HanClinto/CollectorVision` (AGPL-3.0)

- **Decision**: Kortgenkendelsen afvikles som en **selvstændig lokal klientproces** (`scanner_adapter/`) på streamerens maskine bag kortlagerets dokumenterede REST-grænseflade (`GET /api/v1/stream/state`, `GET /api/v1/catalog/cards?set_code=...&card_number=...`, `POST /api/v1/stream/cards` samt `POST /api/v1/bags/{inventar_id}/cards`). Den erstatter ubegrænset visuel katalogmatching med en **4-trins sæt-låst pipeline**:
  1. **Trin 1 — Active Set Lock**: Adapteren poller `GET /api/v1/stream/state` og modtager serverens persisterede `active_bag_id` og `active_set_code` (`"ALL"` = `"All Sets / Auto"`).
  2. **Trin 2 — Card Isolation, Dewarping & Blur Rejection (`FR-007a`)**: `HanClinto/CollectorVision` `NeuralCornerDetector` (med OpenCV-konturfallback) finder kortets 4 hjørnekoordinater, perspektivudretter kortet til `252×352 px` og beregner skarphed (Laplacian-varians / sharpness score). Uskarpe eller delvist dækkede billeder kasseres øjeblikkeligt før genkendelse.
  3. **Trin 3 — Collector-Number OCR & Set-Filtered Lookup (`FR-007b`)**: Beskærer samlernummer-zonen (fx `045/165`) og navnefeltet, kører lokal OCR (`rapidocr-onnxruntime` eller `tesseract` i adapter-processen) og slår kortet op mod `GET /api/v1/catalog/cards?set_code={active_set_code}&card_number=...` (udeladt `set_code` kun når `active_set_code == "ALL"`). Backenden håndhæver desuden ved `POST /api/v1/stream/cards`, at kort fra en anden udvidelse end den låste afvises (`409 Conflict`), så genoptryk/delte illustrationer fra andre sæt aldrig kan registreres (`0 %` kryds-sæt fejl, `SC-009`).
  4. **Trin 4 — Multi-Frame Confirmation & Set-Restricted Visual/Manual Fallback (`FR-007c`)**: Kræver ensartet identifikation på tværs af `N` (standard `3`) på hinanden følgende skarpe billeder, før kortet sendes til registrering. Hvis OCR fejler på et gyldigt, udrettet billede, falder pipelinen tilbage til `CollectorVision` `NeuralEmbedder` (128-dim vektor cosine-similarity) **strengt begrænset til kandidater i `active_set_code`** — og hvis confidence fortsat er under tærsklen, markeres kortet til hurtigt manuelt valg fra det aktive sæt i browser-UI'et (`FR-008`). Adapteren inkluderer desuden et deterministisk `--simulate`-CLI-mode til test uden fysisk kamera.
- **Rationale**:
  1. **Licens- og procesgrænse (`kravliste.md`)**: `HanClinto/CollectorVision` er licenseret under **GNU AGPL-3.0**. Ved at isolere computer vision, webcam-adgang og OCR i en lokal klientproces over HTTP REST holdes FastAPI-backenden fri for AGPL-3.0 netværks-copyleft, USB-passthrough-problemer i Docker Desktop (macOS/Windows) undgås, og Princip IX (*"Make the stochastic part small"*) overholdes.
  2. **Præcision & økonomi**: Erstatter abonnementsscanner (~400 kr./md.) og eliminerer genoptryksforvekslinger på tværs af Pokémon TCG-sæt.
- **Alternatives considered**:
  - *Ubegrænset visuel matching mod hele Pokémon-kataloget*: Giver falske matches på genoptryk og delte illustrationer (direkte fravalgt i `FR-007`).
  - *Indlejring af `CollectorVision` + OCR inde i backend-containeren*: Bryder AGPL-3.0-isolation, skaber tungt ML-image og ødelægger USB-kameraadgang i Docker.
  - *Betalt SaaS-scanner (~400 kr./md.)*: Fravalgt af ejerne i ekspertinterviewet.

---

## R4 — Prisopslag (Cardmarket via PokémonTCG.io v2 + 30 min. DB-cache & Seed-fallback)

- **Decision**: `CardPricingPort` i `domain/ports.py` implementeres af `PokemonTcgPricingAdapter` i `persistence/adapters/pricing_adapter.py` mod `https://api.pokemontcg.io/v2/cards/{univ_kort_id}` (med valgfri `X-Api-Key: ${POKEMON_TCG_API_KEY}` fra `.env` og `2.5s` HTTP-timeout). Cardmarkets europæiske priser (`cardmarket.prices.trendPrice` eller `reverseHoloTrend` i EUR) omregnes deterministisk til DKK via `Decimal` (`EUR_TO_DKK_RATE`, standard `7.46`) og caches udelukkende i `card_catalog` (`cached_price`, `price_updated_at`) med en TTL på **30 minutter** (`1800` sekunder) — aldrig på `card_items` (`FR-009`). Ved opstart seedes `card_catalog` med et repræsentativt sæt kort fra flere udvidelser (bl.a. `sv3pt5-199`), så offline Docker-afvikling fungerer deterministisk, og ved timeout/rate-limit falder systemet tilbage til senest cachede pris eller `None` med manuel bulk/hit-markering (`FR-008`, `NFR-08`).
- **Rationale**: Cardmarkets direkte API v2 har lukket/begrænset oprettelse af nye dedicated app-nøgler for almindelige konti. PokémonTCG.io v2 udstiller opdaterede Cardmarket-priser gratis (1.000 kald/dag uden nøgle, 20.000 kald/dag med gratis nøgle i `.env`) og matcher `<set_code>-<card_number>`-formatet fra `user_stories.md` (`sv3pt5-199`).
- **Alternatives considered**:
  - *Direkte Cardmarket OAuth1 API*: Ikke tilgængeligt uden særskilt erhvervsgodkendelse.
  - *Live prisopslag uden DB-cache*: Skaber høj latenstid og rammer rate limits.
  - *Priser på `card_items`*: Forbudt jf. Princip IV og `FR-009`.

---

## R5 — Simuleret Shopify-ordrekilde (`shopify-mock`) med Sæt-udledning & GDPR-minimering

- **Decision**: En selvstændig letvægtsservice `shopify-mock` (`services/shopify_mock/app.py`) i `docker-compose.yml` eksponerer `GET /admin/api/2024-10/orders.json` med Shopify-kompatibel JSON-struktur (`id`, `order_number`, `created_at`, `customer.{first_name,last_name,email}`, `note_attributes` med `twitch_name`, `line_items`) samt `POST /__admin/fault` til simulering af nedetid (`503`). Backenden henter ordrer gennem `OrderSourcePort` (`ShopifyHttpAdapter` → `http://shopify-mock:8001` via Docker DNS) udløst af `POST /api/v1/orders/sync` (samt valgfrit webhook `POST /api/v1/webhooks/shopify/orders`). Ved import:
  - Minimeres kundenavn straks i domænereglen til `fornavn + " " + efternavns forbogstav + "."` (fx `"Mads K."`, `FR-002`).
  - Udledes `orders.set_code` deterministisk ud fra `line_items` (fx `"Pokémon 151 Booster Pack"` → `"sv3pt5"`, `"Stellar Crown"` → `"sv7"`; hvis ordren blander flere udvidelser eller er ukendt, gemmes `NULL`).
  - Indsættes ordrer idempotent via `shopify_order_id UNIQUE` (`FR-001`).
- **Rationale**: Opfylder `FR-001`, `FR-002`, `FR-006`, `US-01` samt Princip VI, VII og VIII. Skift til produktions-Shopify kræver kun opdatering af `SHOPIFY_BASE_URL` og `SHOPIFY_ACCESS_TOKEN` i `.env`.
- **Alternatives considered**:
  - *Manuel ordreoprettelse i UI*: Eksplicit fravalgt af gruppen i `kravliste.md` og `spec.md`.
  - *In-memory mock i backend-processen*: Tester ikke ægte container-til-container DNS eller HTTP-nedetidsfejl (`502`).

---

## R6 — Stateless JWT-autentificering & RBAC (`ADMIN` vs `CUSTOMER`)

- **Decision**: Stateless **HS256 JWT** (`PyJWT` + `bcrypt`) udstedt af `POST /api/v1/auth/tokens` med claims `sub` (`user_id`), `role` (`ADMIN` | `CUSTOMER`), `iat` og `exp` (`JWT_EXPIRE_MINUTES=480` fra `.env`, så streameren ikke logges ud under en lang stream). Validering i `presentation/dependencies.py` er **fail-closed**: manglende/ugyldig/udløbet JWT eller manglende `JWT_SECRET` giver `401 Unauthorized`; `CUSTOMER`-token mod interne endpoints eller fremmed kundes `GET /api/v1/users/{user_id}/cards` giver `403 Forbidden`. Systemkonti (`SYSTEM_COMPANY`, `SYSTEM_DONATION`) har `password_hash = NULL` og kan aldrig logge ind.
- **Rationale**: Opfylder `FR-020`, `NFR-02`, Princip V og SWA Session 20 samt gruppens afklaring i `spec.md` om fælles `ADMIN`-rolle for Streamer og Lageransvarlig i MVP'en.
- **Alternatives considered**:
  - *Server-side sessions/cookies*: Bryder REST-statelessness og besværliggør kald fra `scanner_adapter/` og Insomnia.
  - *Særskilt `STREAMER`-rolle*: Afvist af gruppen i `/speckit-specify` Q3.

---

## R7 — Intern Browser-UI ved siden af OBS & Zebra QR-label (`50,8 × 38,1 mm`)

- **Decision**: En separat `frontend`-container (`nginx:alpine` på `:8080`) serverer et kompakt, graf-frit vanilla HTML/CSS/JS-UI (JWT kun i `sessionStorage`), som kalder `http://localhost:8000/api/v1/...`:
  1. **Stream-visning** (smal bredde ved siden af OBS, `NFR-01`): Synkronisér ordrer, opret pose, print Zebra-label (`50,8 × 38,1 mm` med inline SVG QR fra `segno` og `@media print { @page { size: 50.8mm 38.1mm; margin: 2mm; } }`), vælg/luk aktiv pose, automatisk forudvalgt **sætlås-vælger** (med manuelt skift / `"All Sets / Auto"`), live-liste over scannede kort (inkl. Hit/Bulk-markering) og hurtig manuel registrering filtreret på det aktive sæt.
  2. **Lager-visning**: Søg på `InventarID`/QR eller kunde med statusfiltre, graf-frit lageroverblik (`> 60 dage` + ad-hoc override), konfiguration af globale grænser, kortrettelse (`univ_kort_id` eller flytning til anden `ACTIVE` pose), anmodninger/annullering (`PENDING_SHIPMENT`/`LOCKED_IN_TRADE`), donation, bytte/buyback og grupperet plukliste.
- **Rationale**: Matcher SWA Session 8/19/20's container-adskillelse, minimerer CPU/RAM ved siden af OBS og giver præcis 50,8 × 38,1 mm browser-print uden proprietære printercontainere.
- **Alternatives considered**:
  - *React/Vite SPA med Node build-pipeline*: Unødig kompleksitet til et internt 2-mandsværktøj.
  - *Rå ZPL-socket-print*: Kræver fysisk Zebra-printer på netværket for visuel test.

---

## R8 — Global Server-tilstand i `system_settings` (Aktiv pose, Sætlås og Persisterede Grænser)

- **Decision**: En singleton-tabel `system_settings (config_id = 1)` i PostgreSQL persisterer globalt på tværs af genstarter (`Clarifications` Q3 & Q4, `FR-006`, `FR-013`):
  - `bulk_threshold_dkk` (`NUMERIC(10,2)`, standard `10.00`)
  - `vault_aging_days` (`INTEGER`, standard `60`)
  - `active_bag_id` (`BIGINT NULL REFERENCES inventory_bags(inventar_id)` — `NULL` når ingen pose er aktiv på streamen)
  - `active_set_code` (`VARCHAR(32) NOT NULL DEFAULT 'ALL'` — sættes automatisk fra ordrens `set_code` ved poseaktivering og kan overstyres manuelt til andet sæt eller `'ALL'`)
- **Rationale**: Opfylder både gruppens klarlægning af global persistens og sikrer, at `inventory_bags.status` (`ACTIVE`/`EMPTY`) udelukkende afspejler posens fysiske lagerstatus (så lukning af en stream-pose sætter `active_bag_id = NULL`, mens posen fortsat er `ACTIVE` på reolen). Fordi `active_bag_id` er én kolonne på en singleton-række (`config_id = 1`), er det databasemæssigt umuligt at have mere end én aktiv stream-pose ad gangen.
- **Alternatives considered**:
  - *In-memory state i FastAPI*: Går tabt ved container-genstart og fejler ved flere worker-processer.
  - *Tredje posestatus `STREAMING`*: Bryder `kravliste.md`/`spec.md`, som kun definerer `ACTIVE` og `EMPTY`.

---

## R9 — OpenAPI-kontrakt (`contracts/swagger.json` → `spec/swagger.json`) & Kontraktverifikation

- **Decision**: Den autoritative maskinlæsbare API-kontrakt ligger i [contracts/swagger.json](./contracts/swagger.json) (OpenAPI 3.0.3) og synkroniseres 1:1 til `spec/swagger.json` i repository-roden, hvorfra den serveres af `swaggerapi/swagger-ui` på `http://localhost:8081` i `docker-compose.yml`. En automatiseret `pytest`-kontrakttest i `backend/tests/contract/` verificerer, at alle stier og HTTP-metoder i `spec/swagger.json` matcher de implementerede FastAPI-routes.
- **Rationale**: Opfylder [constitution.md](../../.specify/memory/constitution.md) (*Tekniske og Arkitektoniske Rammer*) og SWA Session 12 (forhindrer *spec-vs-implementation drift*).
- **Alternatives considered**:
  - *Kun FastAPIs autogenererede `/openapi.json`*: Opfylder ikke kravet om dedikeret `spec/swagger.json` + `swagger-ui`-service.
