# Research & Arkitekturbeslutninger: Pack Med Os – Digitalt Kortlager (MVP)

**Feature**: `001-digital-card-vault` | **Dato**: 2026-11-30  
**Formål**: Løse alle tekniske valg og integrationsgrænser før Phase 1-design (`data-model.md`, `contracts/`, `quickstart.md` og `plan.md`) i overensstemmelse med [constitution.md](../../.specify/memory/constitution.md) (`v1.1.0`) og [spec.md](./spec.md).

---

## R1 — Backend-stack og 3-lags Python-arkitektur

- **Decision**: Backend implementeres i **Python 3.12** (`python:3.12-slim`) med **FastAPI** og **Uvicorn** i en streng 3-lags arkitektur (`presentation` → `application`/`domain` → `persistence`), samlet via en eksplicit Composition Root i `backend/app/main.py`. **Pydantic v2** anvendes udelukkende i `presentation/` som HTTP wire-DTO'er, mens `domain/` skrives i ren Python-standardbibliotekskode (`dataclasses`, `Decimal`, `StrEnum`, `UUID`, `datetime`, `typing.Protocol`) uden afhængigheder til web-framework eller databasedriver. `application/` orkestrerer use cases og transaktioner, og `persistence/` indeholder både PostgreSQL-repositories og eksterne HTTP-adaptere.
- **Rationale**: Opfylder [constitution.md](../../.specify/memory/constitution.md) Princip IV og IX samt SWA Session 8 (`example-python`), hvor lag-retningen (`presentation` → `application` → `domain` ← `persistence` / `application` → `persistence`) kan verificeres deterministisk via faktiske Python-imports (`grep`). Adskillelsen gør domænelogikken unit-testbar uden database eller HTTP-server og forhindrer "shortcut"-fejl (genveje direkte fra `presentation` til `persistence`).
- **Alternatives considered**:
  - *Django / Django REST Framework*: For tungt, kobler domænemodeller tæt til ORM-aktivitetsmønsteret og gør eksplicit transaktions- og SQL-styring mindre gennemskuelig.
  - *SQLAlchemy ORM*: Eksplicit fravalgt i `constitution.md` for at bevare fuld kontrol over `SELECT ... FOR UPDATE`, ACID-transaktionsgrænser og rå parametriseret SQL.
  - *Eksponering af domæneklasser direkte over HTTP*: Kobler domænelaget til serialiseringsframeworket (som demonstreret i SWA Session 8 Kotlin vs. Python-sammenligningen).

---

## R2 — Database og Transaktionsmodel (PostgreSQL 16 + `psycopg` v3)

- **Decision**: **PostgreSQL 16** (`postgres:16-alpine`) anvendes som Single Source of Truth med **`psycopg[binary]` v3** og **`psycopg_pool.ConnectionPool`** samt rå parametriseret SQL (`%s`-placeholders, ingen ORM). Alle muterende ejerskabs- og forsendelsesoperationer (`INIT`, `TRADE`, `BUYBACK`, `DONATION`, `SHIPMENT`) afvikles i eksplicitte `with conn.transaction():`-blokke med række-låsning (`SELECT ... FOR UPDATE`) på berørte rækker i `card_items`. Data persisteres i navngivet Docker-volume (`pgdata`), og `ownership_log` beskyttes på databaseniveau med en `BEFORE UPDATE OR DELETE`-trigger (`prevent_ownership_log_mutation`), der afviser enhver ændring eller sletning. I standard `docker-compose.yml` eksponeres PostgreSQL kun på det interne Docker-netværk (`5432` uden host port-binding).
- **Rationale**: Vaulting-mønsteret kræver stærk relationel integritet og ACID-garantier på tværs af `card_items`, `ownership_log`, `users.store_credit`, `shipments`, `shipment_items` og `inventory_bags` (Princip I, III, VII og `NFR-05`). PostgreSQL giver desuden native `BIGSERIAL`/`auto-increment` til strengt fortløbende `inventar_id`, `gen_random_uuid()` til `unik_kort_id` og partial unique indexes (`WHERE is_stream_open = TRUE`), hvilket garanterer én enkelt aktiv stream-pose selv ved samtidige kald. Med lav volumen (~17 pakker pr. travl dag) er én PostgreSQL-container fuldt tilstrækkelig og uden skaleringskompleksitet.
- **Alternatives considered**:
  - *MongoDB / dokumentdatabase*: Mangler tværgående relationelle foreign keys og stærke multi-dokument ACID-transaktionsmønstre til append-only revisionsspor + `store_credit` + lagerstatus.
  - *SQLite*: Mangler realistisk container-netværksadskillelse i Docker Compose og fuld row-level concurrency (`SELECT ... FOR UPDATE`).
  - *MySQL 8*: Understøtter ikke partial unique indexes (`WHERE ...`) eller native `RETURNING` på samme enkle måde som PostgreSQL 16.

---

## R3 — Lokalt Kortscannerværktøj (`HanClinto/CollectorVision`) & AGPL-3.0 Licensgrænse

- **Decision**: `HanClinto/CollectorVision` anvendes som lokalt open source computer-vision-værktøj til kamera-kortgenkendelse, isoleret i en **selvstændig lokal adapter-proces** (`tools/scanner_adapter.py`) på streamerens host-maskine. Adapteren oversætter `CollectorVision`s genkendelsesoutput (`NeuralCornerDetector` → `.dewarp()` 252×352 px → `NeuralEmbedder` 128-dim embedding → `Catalog` match) til et rent REST-kald mod kortlageret: `POST /api/v1/bags/{inventar_id}/cards` med `{"univ_kort_id": "<set_code>-<card_number>"}` og Bearer JWT. Adapteren indeholder desuden et deterministisk CLI-/simuleringsmode (`--card`) til automatiseret/lokal test uden webcam samt suppleres af manuel registrering i UI (`FR-008` / `NFR-08`).
- **Rationale**:
  1. **Licensverifikation (`kravliste.md`)**: `HanClinto/CollectorVision` er udgivet under **GNU Affero General Public License v3.0 (AGPL-3.0)** og er et Python computer-vision-bibliotek, ikke en færdig HTTP-klient mod vores API. Hvis `CollectorVision` importeres direkte ind i FastAPI-backenden, vil AGPL-3.0's stærke netværks-copyleft omfatte hele backend-applikationen, og tunge ML/kamera-biblioteker samt USB-webcam-adgang gennem Docker Desktop (macOS/Windows) vil belaste og koble sig direkte til kernen. At køre `CollectorVision` som en adskilt lokal proces over en dokumenteret REST-grænseflade bevarer både ren **AGPL-3.0-isolation**, **3-lags afkobling** (Anti-Corruption Layer) og Princip IX (*"Make the stochastic part small"*).
  2. **Økonomi**: Erstatter den kommercielle abonnementsapp til ca. 400 kr./md., som ejerne aktivt fravalgte i ekspertinterviewet.
- **Alternatives considered**:
  - *Betalt SaaS-scanner (~400 kr./md.)*: Afvist af ejerne pga. løbende driftsomkostninger i en hobbyvirksomhed.
  - *Byg-selv computer-vision fra bunden*: Afvist jf. `project_init.md` pga. 3-ugers tidsramme og risiko for lav produktionskvalitet.
  - *Direkte import af `CollectorVision` inde i FastAPI-containeren*: Skaber AGPL-3.0 copyleft-smitte på backenden, USB-webcam-problemer i Docker på macOS/Windows og sammenblanding af stokastisk ML med deterministisk domænelogik.

---

## R4 — Prisopslag (Cardmarket via PokémonTCG.io v2 + Lokal Seed/Cache Fallback)

- **Decision**: Der defineres en `CardPricingPort` i `domain/ports.py` med en konkret `PokemonTcgPricingAdapter` i `persistence/adapters/pricing_adapter.py`, som slår kort op mod `https://api.pokemontcg.io/v2/cards/{univ_kort_id}` (med valgfri `X-Api-Key: ${POKEMON_TCG_API_KEY}` fra `.env` og kort HTTP-timeout på `2.5s`). API'et returnerer Cardmarkets europæiske markedspriser (`cardmarket.prices.trendPrice` eller `reverseHoloTrend` i EUR), som omregnes deterministisk til DKK via `Decimal` (`EUR_TO_DKK_RATE`, standard `7.46`) og caches i `card_catalog` (`cached_price`, `price_updated_at`) med en TTL på **30 minutter** (`1800` sekunder). Ved opstart seedes `card_catalog` med et repræsentativt sæt syntetiske/almindelige Pokémon-kort (bl.a. `sv3pt5-199`), så offline Docker-afvikling altid fungerer. Hvis pris-API'et er langsomt, rate-limited eller utilgængeligt, degraderer systemet kontrolleret til senest cachede pris eller `None` med manuel bulk/hit-registrering (`FR-008`, `FR-009`, `NFR-08`).
- **Rationale**: Direkte oprettelse af nye dedicated app-nøgler hos Cardmarkets API er begrænset/suspenderet for almindelige konti, mens PokémonTCG.io v2 udstiller opdaterede **Cardmarket-priser** gratis (1.000 kald/dag uden nøgle, 20.000 kald/dag med gratis nøgle i `.env`) og anvender netop `<set_code>-<card_number>`-formatet fra `user_stories.md` (`sv3pt5-199`). 30-minutters cache i `card_catalog` reducerer eksterne kald markant og sikrer svartid under 2 sekunder (`NFR-07`, `SC-001`).
- **Alternatives considered**:
  - *Direkte Cardmarket OAuth1 API*: Ikke tilgængeligt uden forhåndsgodkendt erhvervs-/partneraftale.
  - *Live prisopslag ved hvert portefølje-kald uden DB-cache*: Skaber høj latenstid og risiko for rate-limit-fejl under stream eller porteføljevisning.
  - *Gemme markedspris på `card_items`*: Forbudt jf. Princip IV og `FR-009` (skaber redundans og forældede priser på fysiske kort).

---

## R5 — Simuleret Shopify-ordrekilde (`mock-shopify` i Docker Compose)

- **Decision**: Der bygges en selvstændig letvægts-service `mock-shopify` (`mock-shopify/app.py`) i `docker-compose.yml` på intern port `8090` (kun på det interne Docker-netværk), som eksponerer `GET /admin/api/2024-10/orders.json` med Shopify-kompatibel JSON-struktur (`id`, `order_number`, `created_at`, `customer.{first_name,last_name,email}`, `note_attributes` med `twitch_name`, `line_items`). Backenden kommunikerer gennem `OrderSourcePort` (`ShopifyHttpAdapter` rettet mod `http://mock-shopify:8090` via Docker DNS), udløst via `POST /api/v1/orders/sync`. Ved import udføres øjeblikkelig GDPR-dataminimering (`first_name + " " + last_name[0] + "."`, fx `"Mads K."`, `FR-002`) og idempotent indsættelse via `external_order_id`.
- **Rationale**: Opfylder `FR-001`, `FR-002`, `US-01` samt Princip VI, VII og VIII. Fordi grænsefladen er isoleret bag `OrderSourcePort`, kræver skift til rigtig Shopify kun opdatering af `SHOPIFY_BASE_URL` og `SHOPIFY_ACCESS_TOKEN` i `.env`.
- **Alternatives considered**:
  - *Manuel ordreoprettelse i UI*: Eksplicit fravalgt af gruppen i `kravliste.md`, `user_stories.md` og `spec.md`.
  - *Hardcoded mock inde i backend-processen*: Tester ikke ægte container-til-container HTTP-kald, Docker DNS eller netværksnedbrud (`502`/`503`).

---

## R6 — Autentificering og Rollebaseret Adgangskontrol (Stateless JWT + RBAC)

- **Decision**: Stateless **HS256 JWT** (`PyJWT` + `bcrypt`) udstedt via `POST /api/v1/auth/tokens` ved login med e-mail og password. Token-payload indeholder `sub` (`user_id`), `role` (`ADMIN` eller `CUSTOMER`), `iat` og `exp` (konfigurerbar `JWT_EXPIRE_MINUTES`, standard `480` minutter, så streameren ikke logges ud midt i en 4-timers stream). Validering i `presentation/dependencies.py` er **fail-closed**: manglende, ugyldig eller udløbet JWT (eller manglende `JWT_SECRET`) giver `401 Unauthorized`; `CUSTOMER`-token mod interne endpoints eller fremmed kundes `GET /api/v1/users/{user_id}/cards` giver `403 Forbidden`. Systemkonti (`SYSTEM_COMPANY`, `SYSTEM_DONATION`) har `password_hash = NULL` og kan aldrig autentificeres.
- **Rationale**: Opfylder `FR-020`, `NFR-02`, Princip V og SWA Session 20 (klar skelnen mellem `401` og `403`, fail-closed design og ingen secrets i kode eller klient-JS). Dækker desuden gruppens afklaring i `spec.md` om fælles `ADMIN`-rolle for Streamer og Lageransvarlig i MVP'en.
- **Alternatives considered**:
  - *Server-side session/cookies*: Bryder REST-statelessness og gør integration med `scanner_adapter` og Insomnia mere besværlig.
  - *Særskilt `STREAMER`-rolle*: Afvist af gruppen under `/speckit-specify` (Q3).
  - *Statisk delt API-nøgle uden brugerclaims*: Kan ikke skelne `ADMIN` fra `CUSTOMER` og muliggør ikke kundespecifik autorisation på `/api/v1/users/{id}/cards`.

---

## R7 — Intern Browser-UI ved siden af OBS og QR-Label-udskrivning

- **Decision**: En selvstændig `frontend`-container (`nginx:alpine` på host-port `8080`) serverer en kompakt, responsiv vanilla HTML/CSS/JS-applikation, der kalder backend-API'et på `http://localhost:8000/api/v1/...` med JWT lagret udelukkende i browserens `sessionStorage`. UI'et har to arbejdsfaner uden grafer eller KPI-dashboards:
  1. **Stream-visning** (designet til et smalt vindue ved siden af OBS, `NFR-01`): synkronisér ordrer, opret pose på ordre, vis/print Zebra-label (`50,8 × 38,1 mm` via CSS `@media print { @page { size: 50.8mm 38.1mm; margin: 2mm; } }` med inline SVG QR-kode genereret i Python med `segno`), vælg/luk præcis én aktiv pose, se scannede kort i realtid og brug manuel registrering ved scanner-/pris-nedetid.
  2. **Lager-visning**: søg via `InventarID` (indtastet eller USB/webcam QR-scanner i tastatur-wedge-tilstand) eller kundenavn/Twitch-navn med statusfiltre, se enkelt graf-frit lageroverblik med `> 60 dage`-filter, justér bulk-grænse/liggetidsgrænse, ret fejlregistreringer, registrér donation/forsendelse og vis/bekræft grupperede pluklister.
- **Rationale**: Matcher SWA Session 8/19/20's adskillelse mellem `frontend` (`:8080`) og `backend` (`:8000`), undgår tunge frontend-build-kæder og tillader direkte browser-print til Zebra-termoruller (`50,8 × 38,1 mm`) uden OS-specifikke drivercontainere.
- **Alternatives considered**:
  - *React/Vite SPA med Node build-step*: Unødigt komplekst til et rent internt værktøj uden grafer.
  - *Rå ZPL-printer-integration over TCP/9100*: Umulig at verificere visuelt uden fysisk Zebra-hardware og bryder lokal testbarhed.

---

## R8 — Adskillelse af Posens Lagerstatus (`ACTIVE`/`EMPTY`) og Aktiv Stream-pose (`is_stream_active`)

- **Decision**: `inventory_bags.status` repræsenterer udelukkende posens fysiske lagerstatus (`ACTIVE` = indeholder mindst ét ikke-afsendt kort; `EMPTY` = alle kort i posen har status `SHIPPED`), mens et særskilt felt `inventory_bags.is_stream_active` (`BOOLEAN NOT NULL DEFAULT FALSE`, sikret af PostgreSQL partial unique index `WHERE is_stream_active = TRUE`) styrer, hvilken **ene** pose streameren lige nu har åben på stream-bordet (`FR-006`).
- **Rationale**: Afklarer en vigtig domænenuance mellem `FR-006` og `FR-013`/`FR-015`: Når streameren "lukker" den aktive pose for at vælge næste pose (`DELETE /api/v1/stream/active-bag`), er posen *ikke* tom (`EMPTY`) — den lægges på lager som `ACTIVE` med sine kort. Hvis man brugte `status` til begge dele, ville lukning efter stream kollidere med lageroverblikket (`FR-013`) og automatisk tømning (`FR-015`).
- **Alternatives considered**:
  - *Tredje posestatus `STREAMING`*: Bryder `kravliste.md` og `spec.md`, som eksplicit fastlægger kun `ACTIVE` og `EMPTY` som posestatusser.
  - *In-memory global variabel i FastAPI*: Går tabt ved container-genstart og fejler, hvis flere worker-processer kører samtidig.

---

## R9 — OpenAPI-kontrakt og Kontraktverifikation

- **Decision**: Den autoritative maskinlæsbare API-kontrakt ligger i [contracts/swagger.json](./contracts/swagger.json) (OpenAPI 3.0.3) og synkroniseres 1:1 til `spec/swagger.json` i repository-roden, hvorfra den serveres af `swaggerapi/swagger-ui` på `http://localhost:8081` i `docker-compose.yml`. En automatiseret `pytest`-kontrakttest i `backend/tests/contract/` verificerer, at alle stier og HTTP-metoder i `spec/swagger.json` matcher de implementerede FastAPI-routes.
- **Rationale**: Opfylder [constitution.md](../../.specify/memory/constitution.md) (*Tekniske og Arkitektoniske Rammer*) og SWA Session 12 (forebygger *spec-vs-implementation drift* mellem Swagger UI/Insomnia og den kørende backend).
- **Alternatives considered**:
  - *Kun FastAPIs autogenererede `/openapi.json` uden `spec/swagger.json` og `swagger-ui`-container*: Opfylder ikke det eksplicitte krav i `constitution.md` og SWA Session 12 om dedikeret `spec/swagger.json` + Swagger UI-service.
