# ModelsForTasks: Faseopdelt Model-, Thinking Effort- & Implementeringsplan til `/speckit.implement`

**Feature**: `001-digital-card-vault` (Pack Med Os – Digitalt Kortlager MVP)  
**Grundlag**: [tasks.md](./tasks.md) · [plan.md](./plan.md) · [spec.md](./spec.md) · [data-model.md](./data-model.md) · [contracts/swagger.json](./contracts/swagger.json) · [constitution.md](../../.specify/memory/constitution.md) (`v1.1.0`)

## Styringsprincipper for allokeringen

1. **Gemini 4 som standard**: Samtlige 73 tasks anvender direkte Gemini 4-modeller (`Hydrogen`, `Neon`, `Carbon`) eller `Orchestrator → Gemini 4 Carbon` som primær anbefaling. `Orchestrator → Claude Opus 5.5` anvendes udelukkende som fallback på den afsluttende multi-container end-to-end-validering (`T073`), hvis fejlfinding udvikler sig til et langt autonomt 20+ trins terminal-loop på tværs af containere.
2. **Claude-only kolonne til gruppemedlemmer uden Gemini**: Både overblikstabellerne (Del 1) og prompt-køreplanen (Del 2) har en dedikeret **`Claude-alternativ (Model + Effort)`**-kolonne (`Claude Sonnet 5.5` / `Claude Opus 5.5` i `Low`, `Medium`, `High`), så gruppemedlemmer med kun Claude kan implementere fra Phase 1 og frem uden kompromis på arkitektur eller kvalitet.
3. **Konservativ sikkerhedsmargin**: Ved tvivl om skjulte tvær-komponent-afhængigheder, rå PostgreSQL-låsning (`SELECT ... FOR UPDATE`), sikkerhedsgrænser (`401`/`403`), `Decimal`-præcision eller **Princip IX** (*AI må aldrig ændre forventede resultater i en spec-first test uden menneskelig godkendelse*) er modellen eller Thinking Effort opgraderet et trin for at undgå dyre rette-runder.
4. **Kvote- og tidsfordeling (73 tasks → 54 prompts på tværs af 12 faser)**:
   - **Gemini 4-sporet (standard):**
     - `Gemini 4 Hydrogen` (`Low`): **3 tasks** (~4 %) — ren filkopiering, mappestruktur og miljøskabelon uden forretningslogik.
     - `Gemini 4 Neon` (`Low`: **1**, `Medium`: **22**, `High`: **22**): **45 tasks** (~62 %) — standard 3-lags kode, velafgrænsede SQL-opslag, HTTP-adaptere, OpenAPI-DTO'er, standard spec-first tests og vanilla HTML/CSS/JS UI.
     - `Gemini 4 Carbon` (`Medium`: **4**, `High`: **20**): **24 tasks** (~33 %) — blokerende fundament, PL/pgSQL uforanderligheds-triggere, JWT/RBAC-kerne, komplekse ACID-transaktioner, 4-trins sæt-låst CV/OCR-pipeline og kritiske tilstandsmaskine-tests *(bemærk: `Carbon` sættes aldrig over `High`)*.
     - `Orchestrator → Gemini 4 Carbon` (`High`): **1 task** (~1 %) — fuld 5-container opbygning, testsuite, arkitektur-audit og E2E-validering (`T073`).
   - **Claude-only-sporet (til gruppemedlem med kun Claude):**
     - `Claude Sonnet 5.5` (`Low`: **4**, `Medium`: **22**, `High`: **22**): **48 tasks** (~66 %) — setup, standard 3-lags kode, velafgrænsede SQL-opslag, HTTP-adaptere, OpenAPI-DTO'er, standard spec-first tests og UI.
     - `Claude Opus 5.5` (`Medium`: **4**, `High`: **20**): **24 tasks** (~33 %) — blokerende fundament, PL/pgSQL-triggere, JWT/RBAC-kerne, ACID-transaktioner, 4-trins CV/OCR-pipeline og kritiske spec-first tests.
     - `Orchestrator → Claude Opus 5.5` (`High`): **1 task** (~1 %) — fuld 5-container E2E-validering (`T073`).
5. **Phase 13-tillæg (`T074`–`T095` · 22 tasks → 19 prompts)**: Produktgennemgangens forbedringer (`D1`–`D4`) samt dynamisk sæt-/katalog-, sortiment- og bytteforslags-persistens er allokeret efter samme principper og ligger *uden for* fordelingen i punkt 4:
   - **Gemini 4-sporet:** `Carbon` (`High`: **9** · `Medium`: **1**), `Neon` (`High`: **6** · `Medium`: **5**), `Orchestrator → Gemini 4 Carbon` (`High`): **1** (`T095`).
   - **Claude-only-sporet:** `Claude Opus 5.5` (`High`: **9** · `Medium`: **1**), `Claude Sonnet 5.5` (`High`: **6** · `Medium`: **5**), `Orchestrator → Claude Opus 5.5` (`High`): **1** (`T095`).

---

## 1. Faseopdelt overblikstabel (`Phase 1`–`Phase 13` · `T001`–`T095`)

### Phase 1: Setup (Shared Infrastructure) — `T001`–`T006`
*Formål: Projektstruktur, Python 3.12-afhængigheder, `.env.example`, OpenAPI-kontraktkopi og Docker Compose-topologi.*

| Task ID | Kort beskrivelse | Kompleksitet / Risiko | Anbefalet Model | Thinking Effort | Claude-alternativ (Model + Effort) | Fallback (Model + Effort) | Begrundelse (1 linje) |
|---|---|---|---|---|---|---|---|
| `T001` | Opret projekt- og mappestruktur for backend, tests, frontend, mock og scanner | Lav / Lav | `Gemini 4 Hydrogen` | `Low` | `Claude Sonnet 5.5 (Low)` | `Gemini 4 Hydrogen (Medium)` | Rent mekanisk oprettelse af mapper og `__init__.py`-pakker direkte efter træet i `plan.md`. |
| `T002` | Initialisér Python 3.12 `pyproject.toml` og `backend/Dockerfile` | Lav–Middel / Middel | `Gemini 4 Neon` | `Medium` | `Claude Sonnet 5.5 (Medium)` | `Gemini 4 Neon (High)` | Korrekt `src/vault`-pakkeopsætning og `pytest`-`pythonpath` i Docker forebygger importfejl i alle senere tasks. |
| `T003` | `[P]` Opret dokumenteret tom `.env.example` og opdatér `.gitignore` | Lav / Lav | `Gemini 4 Hydrogen` | `Low` | `Claude Sonnet 5.5 (Low)` | `Gemini 4 Neon (Low)` | Eksakt liste af miljøvariabler er givet; kræver kun tom skabelon uden secrets (Princip V) og `.env`-ignorering. |
| `T004` | `[P]` Kopiér `contracts/swagger.json` 1:1 til `spec/swagger.json` | Lav / Lav | `Gemini 4 Hydrogen` | `Low` | `Claude Sonnet 5.5 (Low)` | `Gemini 4 Neon (Low)` | Ren 1:1 filkopiering uden kodeændringer eller skematransformation. |
| `T005` | `[P]` Opret `frontend/Dockerfile`, `nginx.conf` og basis HTML/CSS/JS-skelet | Lav–Middel / Lav | `Gemini 4 Neon` | `Medium` | `Claude Sonnet 5.5 (Medium)` | `Gemini 4 Neon (High)` | Etablerer Nginx-konfiguration og det kompakte 2-faners UI-skelet (Stream/Lager), som 6 senere UI-tasks udvider. |
| `T006` | Opret 5-container `docker-compose.yml` med healthchecks, volume og intern DB-port | Middel / Høj | `Gemini 4 Carbon` | `Medium` | `Claude Opus 5.5 (Medium)` | `Gemini 4 Carbon (High)` | Håndhæver netværksisolering (kun intern `:5432`), Docker DNS-navne, `pg_isready` og secret-fri konfiguration (Princip V & VII). |

---

### Phase 2: Foundational (Blocking Prerequisites) — `T007`–`T013`
*Formål: PostgreSQL-skema med uforanderligheds-triggere, ren stdlib-domænekerne, `psycopg_pool` og FastAPI Composition Root. **Blokerer alle User Stories.***

| Task ID | Kort beskrivelse | Kompleksitet / Risiko | Anbefalet Model | Thinking Effort | Claude-alternativ (Model + Effort) | Fallback (Model + Effort) | Begrundelse (1 linje) |
|---|---|---|---|---|---|---|---|
| `T007` | Skriv idempotent PostgreSQL 16 DDL, triggere, indekser og seed i `schema.sql` | Høj / Kritisk | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | `Orchestrator → Gemini 4 Carbon (High)` | Blokerende kerne-DDL med PL/pgSQL uforanderligheds-triggere (`BEFORE UPDATE/DELETE`), `CHECK`-krav og genstarts-idempotens. |
| `T008` | `[P]` Implementér fail-closed miljøloader og `Decimal`-kurs i `config.py` | Lav–Middel / Middel | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | `Gemini 4 Carbon (Medium)` | Sikkerhedsfølsom opstartsvalidering (afvis tomme secrets) og `Decimal`-parsing uden `float` i det blokerende fundament. |
| `T009` | `[P]` Implementér ren stdlib `domain/models.py`, `errors.py` og `ports.py` | Middel–Høj / Høj | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | `Orchestrator → Gemini 4 Carbon (High)` | Fastlægger samtlige frozen dataclasses, enums, domænefejl og `Protocol`-ports i 100 % stdlib for alle øvrige lag. |
| `T010` | Implementér `ConnectionPool`, retry, DDL-runner, admin-bootstrap og ACID-helper i `db.py` | Middel–Høj / Høj | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | `Orchestrator → Gemini 4 Carbon (High)` | Styrer pool-livscyklus, opstarts-retry, multi-statement `schema.sql`, idempotent `bcrypt`-bootstrap og transaktionsgrænser. |
| `T011` | `[P]` Definér delte Pydantic v2 HTTP wire-DTO'er i `presentation/schemas.py` | Middel / Middel–Høj | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | `Gemini 4 Carbon (High)` | Kræver nøjagtig 1:1-afstemning af felter, nullability og `Decimal`-typer mod den 1.207 linjer lange `swagger.json`. |
| `T012` | Opret FastAPI Composition Root, globale fejlhandlere, CORS og `/health` i `main.py` | Middel–Høj / Høj | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | `Orchestrator → Gemini 4 Carbon (High)` | Samler hele DI-grafen og sikrer, at alle domæne- og `422`-valideringsfejl mappes ensartet til OpenAPI `ErrorResponse`. |
| `T013` | `[P]` Konfigurér `pytest`-fixtures, DB-reset, JWT-hjælpere og stub-ports i `conftest.py` | Middel–Høj / Høj | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | `Orchestrator → Gemini 4 Carbon (High)` | DB-reset skal bruge `TRUNCATE ... RESTART IDENTITY CASCADE` for ikke at blive blokeret af `BEFORE DELETE`-triggere fra `T007`. |

---

### Phase 3: User Story 9 — Rollebaseret adgangskontrol, dataminimering og revisionsspor (P1) — `T014`–`T021`
*Formål: Fail-closed stateless JWT (`401`), RBAC (`403`), GDPR-dataminimering (`Fornavn X.`) og uforanderligt revisionsspor før øvrige endpoints.*

| Task ID | Kort beskrivelse | Kompleksitet / Risiko | Anbefalet Model | Thinking Effort | Claude-alternativ (Model + Effort) | Fallback (Model + Effort) | Begrundelse (1 linje) |
|---|---|---|---|---|---|---|---|
| `T014` | `[P] [US9]` Unit-tests for `anonymize_customer_name` og AST-tjek af 3-lags imports | Middel / Middel–Høj | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | `Gemini 4 Carbon (High)` | Spec-first test (låses jf. Princip IX) inkl. AST-verifikation af nedadgående lag-imports og GDPR-navne-grænsetilfælde. |
| `T015` | `[P] [US9]` Integrationstests for JWT-login, fail-closed `401`/`403`, systemkonti og DB-triggere | Middel–Høj / Høj | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | `Orchestrator → Gemini 4 Carbon (High)` | Sikkerhedskritisk spec-first test af autentificering, RBAC og PostgreSQL-uforanderlighed, hvor fejl-assertions er dyre (Princip IX). |
| `T016` | `[P] [US9]` Implementér ren stdlib `anonymize_customer_name` og input-sanitering i `domain/rules.py` | Lav–Middel / Middel | `Gemini 4 Neon` | `Medium` | `Claude Sonnet 5.5 (Medium)` | `Gemini 4 Neon (High)` | Afgrænset stdlib-tekstregel for GDPR (`Fornavn X.`) dækket direkte af enhedstestene fra `T014`. |
| `T017` | `[P] [US9]` Implementér `UserRepository` i rå parametriseret SQL i `user_repo.py` | Middel / Middel | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | `Gemini 4 Carbon (Medium)` | Skal håndtere idempotent kunde-upsert på `email UNIQUE` samt nullable men `UNIQUE` `twitch_name` uden SQL-konflikter. |
| `T018` | `[US9]` Implementér `AuthService` (`HS256` `PyJWT` + `bcrypt` + spærring af systemkonti) | Middel–Høj / Høj | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | `Orchestrator → Gemini 4 Carbon (High)` | Sikkerhedskritisk token- og password-verifikation med striks afvisning af `SYSTEM_*`-konti og `NULL`-passwordhashes. |
| `T019` | `[US9]` Implementér fail-closed JWT/RBAC FastAPI-dependencies i `dependencies.py` | Middel–Høj / Høj | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | `Orchestrator → Gemini 4 Carbon (High)` | Adgangsgate for hele API'et; skal undgå FastAPI `HTTPBearer`-fælden, så manglende token altid giver `401` frem for `403`. |
| `T020` | `[US9]` Implementér `POST /api/v1/auth/tokens` i `routes/auth.py` og montér i `main.py` | Lav–Middel / Lav–Middel | `Gemini 4 Neon` | `Medium` | `Claude Sonnet 5.5 (Medium)` | `Gemini 4 Neon (High)` | Tynd FastAPI-route oven på `AuthService` med præcis afstemning af `201 Created` og `expires_in` mod `swagger.json`. |
| `T021` | `[P] [US9]` Implementér login-visning og `sessionStorage` Bearer HTTP-klient i `frontend/` | Lav–Middel / Lav–Middel | `Gemini 4 Neon` | `Medium` | `Claude Sonnet 5.5 (Medium)` | `Gemini 4 Neon (High)` | Overskuelig vanilla JS `fetch`-wrapper med `sessionStorage` JWT (aldrig `localStorage`) og central `401`-håndtering. |

---

### Phase 4: User Story 1 — Automatisk ordrehentning fra webshop (P1) — `T022`–`T030`
*Formål: Idempotent ordreimport fra `shopify-mock`, GDPR-navneminimering, deterministisk `set_code`-udledning og ren `502`-fejlhåndtering.*

| Task ID | Kort beskrivelse | Kompleksitet / Risiko | Anbefalet Model | Thinking Effort | Claude-alternativ (Model + Effort) | Fallback (Model + Effort) | Begrundelse (1 linje) |
|---|---|---|---|---|---|---|---|
| `T022` | `[P] [US1]` Unit-tests for `infer_order_set_code` og `OrderSyncService`-idempotens | Middel / Middel | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | `Gemini 4 Carbon (Medium)` | Spec-first unit-tests med ækvivalensklasser for enkelt-sæt, blandede sæt (`None`), ukendte titler og gentagen sync. |
| `T023` | `[P] [US1]` Integrationstests for `/orders/sync`, webhook, `/orders`, GDPR og `502` nedetid | Middel / Middel–Høj | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | `Gemini 4 Carbon (High)` | Spec-first API/DB-integrationstest af 4 endpoints inkl. dobbeltsync-idempotens og intakt database ved `502 Bad Gateway`. |
| `T024` | `[P] [US1]` Implementér simuleret `shopify-mock`-service med multi-sæt ordrer og `/__admin/fault` | Lav–Middel / Lav | `Gemini 4 Neon` | `Medium` | `Claude Sonnet 5.5 (Medium)` | `Gemini 4 Neon (High)` | Lille isoleret mock-service, som følger JSON-kontrakten i `external-integrations.md` med 100 % syntetiske testkunder. |
| `T025` | `[P] [US1]` Tilføj deterministisk `infer_order_set_code` i `domain/rules.py` | Lav–Middel / Lav–Middel | `Gemini 4 Neon` | `Medium` | `Claude Sonnet 5.5 (Medium)` | `Gemini 4 Neon (High)` | Ren stdlib-mapping fra ordrelinjer til sætkode (`None` ved blandede udvidelser), afstemt mod seed-kataloget i `schema.sql`. |
| `T026` | `[P] [US1]` Implementér `ShopifyHttpAdapter` (`OrderSourcePort`, `3.0s` timeout) i `shopify_adapter.py` | Lav–Middel / Middel | `Gemini 4 Neon` | `Medium` | `Claude Sonnet 5.5 (Medium)` | `Gemini 4 Neon (High)` | Velafgrænset `httpx`-adapter, der oversætter netværksfejl, timeouts og `5xx` rent til `UpstreamUnavailableError`. |
| `T027` | `[US1]` Implementér idempotente ordre-SQL-queries og list/get med pose-ID'er i `order_bag_repo.py` | Middel / Middel | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | `Gemini 4 Carbon (Medium)` | Rå SQL med præcis optælling af `synced_orders` vs. `skipped_existing` (`ON CONFLICT`) og aggregering af `inventar_id`. |
| `T028` | `[US1]` Implementér `OrderSyncService` med GDPR-minimering og `set_code` i ACID-transaktion | Middel / Middel–Høj | `Gemini 4 Carbon` | `Medium` | `Claude Opus 5.5 (Medium)` | `Gemini 4 Carbon (High)` | Holder eksternt HTTP-kald ude af DB-lås og sikrer atomisk kunde-upsert + ordreoprettelse uden halve poster ved fejl. |
| `T029` | `[US1]` Implementér 4 ordre-/webhook-endpoints i `routes/orders.py` og montér i `main.py` | Lav–Middel / Middel | `Gemini 4 Neon` | `Medium` | `Claude Sonnet 5.5 (Medium)` | `Gemini 4 Neon (High)` | Standard FastAPI-routing mod `OrderSyncService` med `require_admin` og eksakt `200`/`502`-mapping mod `swagger.json`. |
| `T030` | `[P] [US1]` Tilføj "Synkronisér ordrer"-knap, ordretabel og `502`-fejlbanner i `frontend/` | Lav / Lav | `Gemini 4 Neon` | `Low` | `Claude Sonnet 5.5 (Low)` | `Gemini 4 Neon (Medium)` | Simpel DOM-tabel og knaphandler i en endnu lille `app.js` uden kompleks klienttilstand. |

---

### Phase 5: User Story 2 — Oprettelse af inventarpose, label og implicit placering (P1) — `T031`–`T035`
*Formål: Strengt fortløbende `InventarID` (`ACTIVE`), Zebra `50,8 × 38,1 mm` inline SVG QR-label og nul placeringsfelter.*

| Task ID | Kort beskrivelse | Kompleksitet / Risiko | Anbefalet Model | Thinking Effort | Claude-alternativ (Model + Effort) | Fallback (Model + Effort) | Begrundelse (1 linje) |
|---|---|---|---|---|---|---|---|
| `T031` | `[P] [US2]` Integrationstests for `POST/GET /bags`, `/label` (`50.8×38.1 mm` SVG) og 0 placeringsfelter | Middel / Middel | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | `Gemini 4 Carbon (Medium)` | Spec-first test af strengt fortløbende `inventar_id`, SVG QR-labeldata og skematjek mod forbudte `placering`/`box_id`-kolonner. |
| `T032` | `[US2]` Tilføj `InventoryBag` SQL-queries (`create_bag`, `list_bags`, `get_bag_summary`) i `order_bag_repo.py` | Lav–Middel / Lav–Middel | `Gemini 4 Neon` | `Medium` | `Claude Sonnet 5.5 (Medium)` | `Gemini 4 Neon (High)` | Enkle parametriserede forespørgsler med `ACTIVE`/`EMPTY`-filter og join af `shopify_order_number` samt kortantal. |
| `T033` | `[US2]` Implementér poseoprettelse og `segno` inline SVG QR-builder (`50.8×38.1 mm`) i `bag_stream_service.py` | Middel / Middel | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | `Gemini 4 Carbon (Medium)` | Korrekt in-memory brug af `segno` (uden midlertidige filer) og præcise label-metadata mod OpenAPI-skemaet. |
| `T034` | `[US2]` Implementér `POST /bags`, `GET /bags` og `GET /bags/{id}/label` i `routes/bags.py` | Lav–Middel / Lav–Middel | `Gemini 4 Neon` | `Medium` | `Claude Sonnet 5.5 (Medium)` | `Gemini 4 Neon (High)` | Tre ligefremme endpoints, hvor især label-svarets struktur og statuskoder (`201`/`200`/`404`) skal matche `swagger.json`. |
| `T035` | `[P] [US2]` Tilføj pose-oprettelse og `@media print` (`50.8mm × 38.1mm`) Zebra label-modal i `frontend/` | Middel / Middel | `Gemini 4 Neon` | `Medium` | `Claude Sonnet 5.5 (Medium)` | `Gemini 4 Neon (High)` | Kræver nøjagtig `@page`- og `@media print`-isolering, så kun den ene termiske label udskrives uden sideskift. |

---

### Phase 6: User Story 3 — Live-registrering med sæt-låst 4-trins pipeline og manuel fallback (P1) — `T036`–`T045`
*Formål: Server-persisteret aktiv pose + automatisk sætlås, 4-trins `scanner_adapter`, 30-min. pris-cache, bulk/hit (`Decimal`), `FR-010`-rettelse og fuld manuel fallback. **Afslutter MVP Core Slice.***

| Task ID | Kort beskrivelse | Kompleksitet / Risiko | Anbefalet Model | Thinking Effort | Claude-alternativ (Model + Effort) | Fallback (Model + Effort) | Begrundelse (1 linje) |
|---|---|---|---|---|---|---|---|
| `T036` | `[P] [US3]` Unit-tests for `Decimal`-grænseværdier (`9.99`/`10.00`/`10.01`), TTL og 4-trins scanner-pipeline | Middel–Høj / Høj | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | `Orchestrator → Gemini 4 Carbon (High)` | Låser både `Decimal`-grænser og hele modul-interfacet for den 4-trins `scanner_adapter/pipeline.py` før kode skrives (Princip IX). |
| `T037` | `[P] [US3]` Integrationstests for stream-state, sætlås (`409`), manuel fallback og `FR-010`-kortrettelse | Høj / Høj | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | `Orchestrator → Gemini 4 Carbon (High)` | Omfattende spec-first test af 8 endpoints, kryds-sæt `409`-afvisning (`SC-009`), pris-nedetid og log-fri `FR-010`-rettelse. |
| `T038` | `[P] [US3]` Tilføj `classify_is_hit` (`Decimal`), TTL-tjek, EUR→DKK (`ROUND_HALF_UP`) og sætlås i `rules.py` | Middel / Middel | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | `Gemini 4 Carbon (Medium)` | Eksakt stdlib `Decimal`-aritmetik (`>= 10.00` som hit), UTC-baseret 1800s TTL og striks sætlås-validering. |
| `T039` | `[P] [US3]` Implementér `SystemConfigRepository` på singleton `system_settings` (`config_id = 1`) | Middel / Middel | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | `Gemini 4 Carbon (Medium)` | Singleton-opslag og rækkelåst opdatering (`SELECT ... FOR UPDATE`) ved aktivering/lukning af den ene aktive stream-pose. |
| `T040` | `[P] [US3]` Implementér `PokemonTcgPricingAdapter` (`2.5s` timeout og `None`-fallback) i `pricing_adapter.py` | Middel / Middel | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | `Gemini 4 Carbon (Medium)` | Sikker tekst-til-`Decimal`-konvertering af Cardmarket EUR-priser pr. variant og kontrolleret `None`-degradering inden `2.5s`. |
| `T041` | `[US3]` Implementér `CatalogCardRepository` (opslag, pris-cache, atomisk `INIT` og `FR-010`-rettelse) | Høj / Høj | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | `Orchestrator → Gemini 4 Carbon (High)` | Kritisk SQL for atomisk `CardItem` + `OwnershipLog: INIT` samt `FR-010`-opdatering uden log-støj og kun på `IN_VAULT`/`ACTIVE`. |
| `T042` | `[US3]` Udvid `BagStreamService` med aktiv pose-mutex, auto-sætlås, pris-cache, fallback og `correct_card` | Høj / Høj | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | `Orchestrator → Gemini 4 Carbon (High)` | Kompleks koordinering af 1-aktiv-pose-invariant, auto-sætlås fra ordre, prisopslag uden for DB-lås og `FR-010`-omregning. |
| `T043` | `[US3]` Implementér 8 stream-, kort- og katalog-endpoints i `routes/stream.py` og `routes/cards.py` | Middel / Middel | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | `Gemini 4 Carbon (High)` | Otte endpoints på tværs af to routere med mange query-/body-kombinationer og `409`-fejltilstande mod `swagger.json`. |
| `T044` | `[P] [US3]` Implementér selvstændig 4-trins sæt-låst pipeline og CollectorVision + `--simulate` i `scanner_adapter/` | Høj / Høj | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | `Orchestrator → Gemini 4 Carbon (High)` | Skal opfylde AGPL-3.0-procesisolation, blur-gate, OCR, `N=3` frame-buffer, sæt-begrænset fallback, `T036`-tests og CLI-flags. |
| `T045` | `[P] [US3]` Implementér kompakt OBS-venlig Stream-visning med sætlås, live-feed, fallback og rettelse i `frontend/` | Middel–Høj / Middel | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | `Gemini 4 Carbon (High)` | Appens rigeste UI-visning med synkroniseret aktiv pose/sætlås, Hit/Bulk-badges, manuel fallback og inline `FR-010`-formular. |

---

### Phase 7: User Story 4 — Søgning efter pose eller kunde med fuldt indholds- og ejerskabsoverblik (P1) — `T046`–`T050`
*Formål: Poseopslag (`InventarID` / QR-wedge) med delt ejerskab samt kundesøgning med kombinerede statusfiltre. Kan køre parallelt med Phase 8 og Phase 9.*

| Task ID | Kort beskrivelse | Kompleksitet / Risiko | Anbefalet Model | Thinking Effort | Claude-alternativ (Model + Effort) | Fallback (Model + Effort) | Begrundelse (1 linje) |
|---|---|---|---|---|---|---|---|
| `T046` | `[P] [US4]` Integrationstests for `GET /bags/{id}` (delt ejerskab) og `GET /cards` (kunde- og statusfiltre) | Middel / Middel | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | `Gemini 4 Carbon (Medium)` | Spec-first test af delt ejerskab i samme pose og garantien for, at kundesøgning kun returnerer kundens egne kort (`SC-002`). |
| `T047` | `[US4]` Tilføj `get_bag_detail` og multi-filter `search_cards` SQL i `order_bag_repo.py` og `catalog_card_repo.py` | Middel / Middel | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | `Gemini 4 Carbon (Medium)` | Multi-join SQL med dynamiske parametriserede filtre, `LOWER(...)`-indeksudnyttelse og `donated`-filtrering mod `SYSTEM_DONATION`. |
| `T048` | `[US4]` Implementér `SearchOverviewService` (`get_bag_detail`, `search_cards`) i `search_overview_service.py` | Lav–Middel / Lav | `Gemini 4 Neon` | `Medium` | `Claude Sonnet 5.5 (Medium)` | `Gemini 4 Neon (High)` | Overskuelig applikationsservice med input-/filtervalidering og `NotFoundError` ved ukendt `inventar_id`. |
| `T049` | `[US4]` Kobl `GET /api/v1/bags/{inventar_id}` og `GET /api/v1/cards` på `bags.py` og `cards.py` | Lav–Middel / Lav | `Gemini 4 Neon` | `Medium` | `Claude Sonnet 5.5 (Medium)` | `Gemini 4 Neon (High)` | To læse-endpoints i eksisterende routere med ligefrem mapping af query-filtre til `SearchOverviewService`. |
| `T050` | `[P] [US4]` Tilføj Lagersøgnings-UI (`InventarID` QR-wedge, kunde/Twitch-felt og statusfiltre) i `frontend/` | Lav–Middel / Lav | `Gemini 4 Neon` | `Medium` | `Claude Sonnet 5.5 (Medium)` | `Gemini 4 Neon (High)` | Ren søgevisning med hurtig `Enter`-afsendelse fra håndscanner og tydelig tabel for delt ejerskab pr. pose. |

---

### Phase 8: User Story 5 — Enkelt lageroverblik over kort på lager og liggetid (P1) — `T051`–`T055`
*Formål: Graf-frit lageroverblik (ekskl. `EMPTY`), persisteret 60-dages og 10 kr.-grænse samt ad-hoc dags-override. Kan køre parallelt med Phase 7 og Phase 9.*

| Task ID | Kort beskrivelse | Kompleksitet / Risiko | Anbefalet Model | Thinking Effort | Claude-alternativ (Model + Effort) | Fallback (Model + Effort) | Begrundelse (1 linje) |
|---|---|---|---|---|---|---|---|
| `T051` | `[P] [US5]` Integrationstests for `GET /vault/overview` (liggetid, ekskl. `EMPTY`) og `GET/PATCH /settings` | Middel / Middel | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | `Gemini 4 Carbon (Medium)` | Spec-first test af 60-dages grænse, ad-hoc `older_than_days`-override uden mutation af global tilstand samt `422` på negative tal. |
| `T052` | `[US5]` Tilføj `get_vault_overview_metrics` SQL-query i `catalog_card_repo.py` | Middel / Middel | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | `Gemini 4 Carbon (Medium)` | SQL-optælling af `IN_VAULT`-kort, aktive poser og berørte kunder samt tidsfiltrering med ekskludering af `EMPTY`-poser. |
| `T053` | `[US5]` Udvid `SearchOverviewService` med `get_vault_overview` og `get_settings`/`update_settings` | Lav–Middel / Lav–Middel | `Gemini 4 Neon` | `Medium` | `Claude Sonnet 5.5 (Medium)` | `Gemini 4 Neon (High)` | Enkel servicelogik for ad-hoc liggetids-override og validering af ikke-negative `Decimal`-/heltalsgrænser. |
| `T054` | `[US5]` Implementér `/vault/overview` og `GET/PATCH /settings` i `routes/vault_settings.py` og montér | Lav–Middel / Lav | `Gemini 4 Neon` | `Medium` | `Claude Sonnet 5.5 (Medium)` | `Gemini 4 Neon (High)` | Tre enkle `ADMIN`-beskyttede endpoints med skema- og `422`-paritet mod `swagger.json`. |
| `T055` | `[P] [US5]` Tilføj graf-frit Lageroverblik-panel og Indstillings-panel i `frontend/` | Lav–Middel / Lav | `Gemini 4 Neon` | `Medium` | `Claude Sonnet 5.5 (Medium)` | `Gemini 4 Neon (High)` | Simpelt nøgletalspanel og formular, men integreres i en efterhånden større `app.js`, hvor `Medium` sikrer ren DOM-kobling. |

---

### Phase 9: User Story 6 — Anmodninger, forsendelse, donation og plukliste med automatisk tømning (P1) — `T056`–`T062`
*Formål: Anmodninger med `409`-værn, annullering (`FR-014`), 1-trins `DONATION`, grupperet plukliste (*"Tag hele pose #ID"* vs. enkeltkort) og automatisk `EMPTY`-skift ved `SHIPPED`.*

| Task ID | Kort beskrivelse | Kompleksitet / Risiko | Anbefalet Model | Thinking Effort | Claude-alternativ (Model + Effort) | Fallback (Model + Effort) | Begrundelse (1 linje) |
|---|---|---|---|---|---|---|---|
| `T056` | `[P] [US6]` Unit-tests for `build_picklist_groups` (*"Tag hele pose #ID"* vs. delpluk) og cancel-guards | Middel–Høj / Høj | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | `Orchestrator → Gemini 4 Carbon (High)` | Spec-first test af kritisk fysisk plukkeregel ved delt ejerskab og tidligere del-afsendte poser (Princip IX). |
| `T057` | `[P] [US6]` Integrationstests for `/requests`, `/requests/cancel` (`FR-014`), `/shipments`, plukliste og auto-`EMPTY` | Høj / Kritisk | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | `Orchestrator → Gemini 4 Carbon (High)` | Låser hele livscyklus-tilstandsmaskinen for anmodning, annullering, donation, afsendelse og automatisk `EMPTY`-skift. |
| `T058` | `[P] [US6]` Tilføj `build_picklist_groups` og status-transition-guards i `domain/rules.py` | Middel / Middel–Høj | `Gemini 4 Carbon` | `Medium` | `Claude Opus 5.5 (Medium)` | `Gemini 4 Carbon (High)` | Deterministiske tilstands-guards og fejlfri gruppering efter `inventar_id`, så andre ejeres kort aldrig ryger med i hel-pose-pluk. |
| `T059` | `[US6]` Implementér `ShipmentRepository` med ACID + `SELECT ... FOR UPDATE`, cancel og auto-`EMPTY` | Høj / Kritisk | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | `Orchestrator → Gemini 4 Carbon (High)` | Projektets tungeste ACID-SQL: deadlock-sikker rækkelåsning, oprydning af `shipment_items` ved cancel (`FR-014`), `OwnershipLog` og `EMPTY`. |
| `T060` | `[US6]` Implementér `FulfillmentTradeService` for anmodninger, annullering, forsendelser og plukliste | Middel–Høj / Høj | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | `Orchestrator → Gemini 4 Carbon (High)` | Orkestrerer 1-trins (`DONATION`) vs. 2-trins (`SHIPMENT`/`TRADE`) anmodninger på både enkeltkort og poser samt `FR-014`-annullering. |
| `T061` | `[US6]` Implementér 6 endpoints i `routes/requests_trades.py` og `routes/shipments.py` og montér | Middel / Middel | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | `Gemini 4 Carbon (High)` | Seks endpoints inkl. polymorf respons på `POST /api/v1/requests`, som skal matche alle skemavarianter i `swagger.json`. |
| `T062` | `[P] [US6]` Tilføj Lager-fulfillment UI (anmodninger, annullering, grupperet plukliste og `SHIPPED`-bekræftelse) | Middel / Middel | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | `Gemini 4 Carbon (Medium)` | Omfattende lager-UI med multi-kort/pose-valg, visning af *"Tag hele pose #ID"* vs. kortbilleder og tværgående state-refresh. |

---

### Phase 10: User Story 7 — Kundeportefølje-data og historik (P2) — `T063`–`T066`
*Formål: Kundeportefølje-API (`IN_VAULT` + `SHIPPED`-historik + `cached_price`) afgrænset med `require_self_or_admin`. Kan køre parallelt med Phase 11.*

| Task ID | Kort beskrivelse | Kompleksitet / Risiko | Anbefalet Model | Thinking Effort | Claude-alternativ (Model + Effort) | Fallback (Model + Effort) | Begrundelse (1 linje) |
|---|---|---|---|---|---|---|---|
| `T063` | `[P] [US7]` Integrationstests for `GET /users/{user_id}/cards` (`in_vault`, `SHIPPED`-historik og `401`/`403`) | Middel / Middel–Høj | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | `Gemini 4 Carbon (High)` | Spec-first test af RBAC-grænsen mellem kunder (`403` på fremmed `user_id`) samt korrekt historik- og prisberigelse. |
| `T064` | `[US7]` Tilføj `get_user_portfolio_cards` SQL-queries i `catalog_card_repo.py` | Middel / Middel | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | `Gemini 4 Carbon (Medium)` | Join af `card_items`, `card_catalog` og `ownership_logs` uden dubletter og uden eksponering af andre kunders ejerskab. |
| `T065` | `[US7]` Udvid `SearchOverviewService` med `get_user_portfolio` i `search_overview_service.py` | Lav–Middel / Lav | `Gemini 4 Neon` | `Medium` | `Claude Sonnet 5.5 (Medium)` | `Gemini 4 Neon (High)` | Enkel samling af brugerresumé, aktuelle `IN_VAULT`-kort og historik med `NotFoundError` på ukendt bruger. |
| `T066` | `[US7]` Implementér `GET /api/v1/users/{user_id}/cards` med `require_self_or_admin` i `routes/users.py` | Lav–Middel / Middel | `Gemini 4 Neon` | `Medium` | `Claude Sonnet 5.5 (Medium)` | `Gemini 4 Carbon (Medium)` | Enkelt endpoint, hvor `require_self_or_admin` sikrer `403` før `404`-opslag mod uautoriseret kunde-enumerering. |

---

### Phase 11: User Story 8 — Digital ejerskabsoverdragelse (bytte) og opkøb til store credit (P2) — `T067`–`T070`
*Formål: Atomisk 1-/2-vejs `TRADE` (retur til `IN_VAULT`) og `BUYBACK` til `SYSTEM_COMPANY` (`+1 store_credit`) uden fysisk posehåndtering. Kan køre parallelt med Phase 10.*

| Task ID | Kort beskrivelse | Kompleksitet / Risiko | Anbefalet Model | Thinking Effort | Claude-alternativ (Model + Effort) | Fallback (Model + Effort) | Begrundelse (1 linje) |
|---|---|---|---|---|---|---|---|
| `T067` | `[P] [US8]` Integrationstests for `POST /trades` og `BUYBACK` (`+1` store credit og injiceret ACID-rollback) | Høj / Høj | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | `Orchestrator → Gemini 4 Carbon (High)` | Spec-first test af 1- og 2-vejs atomisk bytte, `+1 store_credit` samt fejl-injiceret bevis for 100 % ACID-rollback (`SC-003`). |
| `T068` | `[US8]` Tilføj atomisk `execute_trade_or_buyback` med `SELECT ... FOR UPDATE` i `shipment_repo.py` | Høj / Kritisk | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | `Orchestrator → Gemini 4 Carbon (High)` | Kræver deterministisk låserækkefølge på brugere og kort mod deadlocks ved 2-vejs bytte samt atomisk `store_credit` + `OwnershipLog`. |
| `T069` | `[US8]` Udvid `FulfillmentTradeService` med `execute_trade_or_buyback` og `BUYBACK`-routing | Middel–Høj / Høj | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | `Orchestrator → Gemini 4 Carbon (High)` | Skal håndtere både kortlister og pose-`BUYBACK` sikkert ved delt ejerskab samt forhindre selv-bytte og systemkonto-fejl. |
| `T070` | `[US8]` Implementér `POST /api/v1/trades` i `routes/requests_trades.py` | Lav–Middel / Middel | `Gemini 4 Neon` | `Medium` | `Claude Sonnet 5.5 (Medium)` | `Gemini 4 Neon (High)` | Enkelt REST-endpoint oven på `FulfillmentTradeService` med direkte DTO-mapping mod `swagger.json`. |

---

### Phase 12: Polish & Cross-Cutting Concerns — `T071`–`T073`
*Formål: OpenAPI-kontraktparitet mellem FastAPI og `spec/swagger.json`, drifts-/backupdokumentation og fuld `quickstart.md`-validering.*

| Task ID | Kort beskrivelse | Kompleksitet / Risiko | Anbefalet Model | Thinking Effort | Claude-alternativ (Model + Effort) | Fallback (Model + Effort) | Begrundelse (1 linje) |
|---|---|---|---|---|---|---|---|
| `T071` | `[P]` Implementér OpenAPI-kontraktparitetstest mod `spec/swagger.json` i `test_openapi_sync.py` | Middel / Middel–Høj | `Gemini 4 Carbon` | `Medium` | `Claude Opus 5.5 (Medium)` | `Gemini 4 Carbon (High)` | Verificerer 1:1 paritet på stier, HTTP-metoder og statuskoder mellem `spec/swagger.json` og FastAPIs runtime-skema. |
| `T072` | `[P]` Skriv drifts-, arkitektur-, backup- (`pg_dump`) og scanner-dokumentation i `README.md` | Lav–Middel / Lav | `Gemini 4 Neon` | `Medium` | `Claude Sonnet 5.5 (Medium)` | `Gemini 4 Neon (High)` | Samler eksisterende design- og quickstart-artefakter med korrekte `docker compose` backup/restore-kommandoer. |
| `T073` | Kør fuld `quickstart.md`-validering (`docker compose`, `pytest`, `grep`-lag, secrets, genstart) | Høj / Kritisk | `Orchestrator → Gemini 4 Carbon` | `High` | `Orchestrator → Claude Opus 5.5 (High)` | `Orchestrator → Claude Opus 5.5 (High)` | Tværgående 5-container build, testsuite, arkitektur-/secret-audit og 8 E2E-scenarier; fallback til Opus 5.5 ved lange terminal-loops. |

---

### Phase 13: Product Walkthrough Refinements (`US1`–`US9` UX, Multi-Set Orders, Energy Cards & Live Preview) — `T074`–`T095`
*Formål: Fler-sæts ordrelinjer (`order_items`) og sæt pr. pose, basis-energikort (`ENERGY`) og udvidet billedkatalog, forenklet **"Start stream"**-workflow med kort-grid og MJPEG live-preview, blød custom-pose-advarsel, pose-/kortoversigt med original ejer og korthistorik-modal, redesignet anmodnings-UI og plukliste som popup-modal. Afhænger af Phase 12 (`T071`–`T073` grønne).*

| Task ID | Kort beskrivelse | Kompleksitet / Risiko | Anbefalet Model | Thinking Effort | Claude-alternativ (Model + Effort) | Fallback (Model + Effort) | Begrundelse (1 linje) |
|---|---|---|---|---|---|---|---|
| `T074` | `[P] [US3]` Unit-tests for `ENERGY`-undtagelse i sætlås, `parse_order_line_items` og `resolve_active_set_code`-præcedens | Middel–Høj / Høj | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | `Orchestrator → Gemini 4 Carbon (High)` | Spec-first låsning (Princip IX) af en ny undtagelse i den kritiske sætlås (`SC-009`) og præcedens `bag.set_code → order.set_code → ALL`. |
| `T075` | `[P] [US1][US2][US4][US6]` Integrationstests for `order_items`, pose med `order_item_id`/`set_code`, `ENERGY`, `original_owner`, korthistorik og `GET /users` | Høj / Høj | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | `Orchestrator → Gemini 4 Carbon (High)` | Bred spec-first suite på tværs af 4 historier inkl. `401`/`403`/`404`-grænser; forkerte JSON-nøgler her låser hele fasen fast. |
| `T076` | `[US1][US2][US3]` Idempotent `order_items` + `inventory_bags.{order_item_id, set_code}`, multi-sæt katalog-seed (15–30 kort + 9 `ENERGY`), shopify-mock og `seed_demo.py` | Høj / Kritisk | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | `Orchestrator → Gemini 4 Carbon (High)` | Blokerende DDL-ændring på en kørende database med uforanderligheds-triggere; skal være genkørbar (`IF NOT EXISTS`) og må ikke tilføje placering (`FR-005`). |
| `T077` | `[P] [US1][US3]` Udvid stdlib-domænemodeller (`OrderItem`, `OwnershipLogDetail`, `BagDetail.original_owner`) og regler (`ENERGY`, `infer_line_set_code`) | Middel / Høj | `Gemini 4 Carbon` | `Medium` | `Claude Opus 5.5 (Medium)` | `Gemini 4 Carbon (High)` | Lille kodemængde, men `enforce_set_lock`-undtagelsen må ikke åbne en generel bypass af sætlåsen; kun stdlib i `domain/`. |
| `T078` | `[US1][US2][US4][US6]` Repositories: `order_items` insert/read, per-pose `order_item_id`/`set_code`, `original_owner`-join, `get_card_history`, `list_users` | Høj / Høj | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | `Orchestrator → Gemini 4 Carbon (High)` | Rå parametriseret SQL i 3 repositories; `original_owner` afledes af `orders.user_id` (jf. `plan.md`), og søgning skal være injection-sikker. |
| `T079` | `[US1][US2][US3][US4][US6]` Services: `order_items` i sync, pose-auto-sætlås + `ENERGY`-pass-through, `get_card_history` og `list_users` | Høj / Høj | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | `Orchestrator → Gemini 4 Carbon (High)` | Ændrer den aktive pose-mutex og auto-sætlås fra Phase 6 (`T042`); regressionsrisiko på kerne-streamflowet. |
| `T080` | `[US1][US2][US4][US6]` Pydantic-DTO'er, `GET /cards/{id}/history` + `GET /users` og sync af begge `swagger.json` | Middel / Middel–Høj | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | `Gemini 4 Carbon (Medium)` | Velafgrænset DTO-/route-arbejde, men `test_openapi_sync.py` (`T071`) kræver 1:1-paritet i både `contracts/` og `spec/`. |
| `T081` | `[P] [US3]` Valgfri lokal MJPEG preview-server (`--preview-port 8090`, `/stream.mjpg`, `/status`) + unit-tests | Middel / Middel–Høj | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | `Gemini 4 Carbon (Medium)` | Isoleret til `scanner_adapter/` (AGPL-3.0-grænse); kræver tråd-sikker frame-deling, localhost-binding og stram CORS. |
| `T082` | `[P] [US3]` Trin-for-trin Windows/host-webcam guide i `manual_test_guide.md` og `scanner_adapter/README.md` | Lav / Lav | `Gemini 4 Neon` | `Medium` | `Claude Sonnet 5.5 (Medium)` | `Gemini 4 Neon (High)` | Ren dokumentation af venv, `opencv-python`, `collectorvision`, `rapidocr-onnxruntime` og CLI-flag mod Docker-stakken. |
| `T083` | `[US2]` Blød custom-pose-advarsel ved `bags >= pack_count` | Lav / Lav | `Gemini 4 Neon` | `Medium` | `Claude Sonnet 5.5 (Medium)` | `Gemini 4 Neon (High)` | Lille modal/bekræftelse i eksisterende UI uden nye endpoints; må ikke blokere ekstra poser hårdt. |
| `T084` | `[US3]` Omlæg Streamer-UI til **"Start stream"**-workflow med ordrekø, pakker, auto-pose, kort-grid, Energy-bar, MJPEG-panel og **"Luk pose"** | Høj / Høj | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | `Orchestrator → Gemini 4 Carbon (High)` | Største UI-ændring i projektet: stateful flertrins-flow i vanilla JS oven på de nye endpoints, med offline-fallback for kamera. |
| `T085` | `[US4]` Lager-søgning: auto-load **"Alle poser"**/**"Alle kort"**, `original_owner` i posehoved og ejerskabshistorik-modal | Middel / Middel | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | `Gemini 4 Carbon (Medium)` | Standard UI mod nye endpoints; kræver korrekt `401`/`403`-håndtering og genbrug af eksisterende modal-mønster. |
| `T086` | `[US6]` Redesign **"Håndtér kundekort"** med typevælger (`Forsendelse`/`Donation`/`Frigiv låst kort`), søgbar kundevælger og dynamisk pose/kort-vælger | Middel–Høj / Middel–Høj | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | `Gemini 4 Carbon (Medium)` | Fjerner al manuel UUID-indtastning; skal kun tilbyde kort/poser kunden reelt ejer og som er berettigede til handlingen. |
| `T087` | `[US6]` Plukliste som centreret popup-modal (Zebra-modal-mønster) med tracking og bekræft `SHIPPED` | Lav–Middel / Middel | `Gemini 4 Neon` | `Medium` | `Claude Sonnet 5.5 (Medium)` | `Gemini 4 Neon (High)` | Primært flytning af eksisterende plukliste-markup; reglen om delt ejerskab (*"Tag hele pose #ID"*) skal bevares uændret. |
| `T088` | `[US1][US3]` Persisteret `card_sets`-tabel (`schema.sql`), `sets/en.json`-sync i `catalog_sync.py`, `GET /api/v1/catalog/sets` + DB-drevet sæt-udledning | Høj / Høj | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | `Orchestrator → Gemini 4 Carbon (High)` | Tilføjer ny idempotent tabel, opdaterer alle 3 lag + `swagger.json` og erstatter hardkodet sæt-udledning uden regression på `US1`/`US3`. |
| `T089` | `[US3]` Fjern hardkodede sæt/kort (`KNOWN_SETS` i `app.js`, `PRODUCTS` i `shop.js`) og hent dynamisk fra `GET /catalog/sets` og `GET /catalog` | Middel / Middel | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | `Gemini 4 Carbon (Medium)` | Berører både streamer-UI (`app.js`) og shop-simulator (`shop.js`); kræver ren async bootstrap og fallback for Mystery Pack. |
| `T090` | `[US1][US3]` Tilføj **Mega Evolution — Delta Reign (`me6`)** til `catalog_sync.py` og opdatér `catalog_sets.json` via `--fetch` | Lav / Lav | `Gemini 4 Neon` | `Medium` | `Claude Sonnet 5.5 (Medium)` | `Gemini 4 Neon (High)` | Enkel udvidelse af `SUPPORTED_SETS`/`SET_PAD_WIDTH` og genkørsel af eksisterende snapshot-pipeline mod `PokemonTCG/pokemon-tcg-data`. |
| `T091` | `[US8]` Persister afventende bytteforslag i PostgreSQL (`trade_proposals`-tabel, repo/service/routes, `swagger.json` og migrering af `shop.js` fra `localStorage`) | Høj / Høj | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | `Orchestrator → Gemini 4 Carbon (High)` | Ny tabel + 3-lags livscyklus (opret/list/acceptér/annullér) med ejerskabstjek, kontrakt-sync og omlægning af `shop.js`. |
| `T092` | `[US3][US5]` Hent de **29 aktive PackMedOs-sæt** (`packmedos.dk/booster-packs`, `is_active = TRUE`), hold øvrige eksisterende sæt (`sv4pt5`) inaktive, `PATCH /catalog/sets/{set_code}` + **"Kort-sortiment"**-popup i Lager | Høj / Høj | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | `Orchestrator → Gemini 4 Carbon (High)` | Matcher de 29 PackMedOs-sæt mod `sets/en.json`, tilføjer `is_active`-styring på tværs af Lager, Streamer og `shop.html`, og sikrer per-sæt frontend-opslag. |
| `T093` | `[US3][US5]` **"Søg efter nye sæt"** i Kort-sortiment: `GET /catalog/sets/upstream` + `POST /catalog/sets/import` + popup med Søg, pr.-række **Tilføj**, **Tilføj alle** og aktiveringsprompt | Middel–Høj / Middel | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | `Gemini 4 Carbon (Medium)` | Velafgrænset GitHub-fetch + batch-import i backend (`ADMIN`-only) kombineret med interaktiv popup-rækkevisning i Lager-UI. |
| `T094` | `[P]` Opdatér klasse-, domæne- og ER-diagrammer i `eksamensarbejde/team/systemudvikling` med Phase 13-udvidelserne (`card_sets` inkl. `is_active`, `trade_proposals`, `order_items`) | Lav–Middel / Lav | `Gemini 4 Neon` | `Medium` | `Claude Sonnet 5.5 (Medium)` | `Gemini 4 Neon (High)` | Ren dokumentations-/diagramopdatering afstemt 1:1 mod den faktiske DDL og domænemodel. |
| `T095` | Fuld regression & kontraktverifikation (`docker compose`, `pytest -v`, `test_openapi_sync.py`, AST-lag, AGPL, `node --check`, seed-walkthrough) | Høj / Kritisk | `Orchestrator → Gemini 4 Carbon` | `High` | `Orchestrator → Claude Opus 5.5 (High)` | `Orchestrator → Claude Opus 5.5 (High)` | Tværgående 5-container-validering efter schema-migrering og stor UI-omlægning; fallback til Opus 5.5 ved lange terminal-loops. |

---

## 2. Implementeringsplan pr. Phase (Prompt-for-Prompt Køreplan uden kompromis)

Nedenstående plan viser den anbefalede rækkefølge af prompts under `/speckit.implement`, så **73 tasks komprimeres til 54 fokuserede prompts** (Phase 13 tilføjer `T074`–`T095` → **19 prompts**, i alt **95 tasks → 73 prompts**) (ca. 23 % færre sessioner og markant lavere gentagen kontekstindlæsning) **uden at gå på kompromis med**:
- **Princip IX (Red-Green TDD)**: Spec-first tests køres **altid** i egne prompts og bekræftes fejlende (rød `pytest`) + reviewes, *før* implementerings-prompten startes.
- **Tunge `Carbon · High` / `Opus 5.5 · High`-kerneopgaver**: Kritiske DDL-, ACID- og CV/OCR-tasks køres enkeltvis med fuldt kontekstfokus (start ny chat eller kør `/compact` før tunge faser).

### Phase 1 — Setup (`3 prompts` i stedet for 6)

| Prompt | Tasks i samme prompt | Model | Thinking Effort | Claude-alternativ (Model + Effort) | Type / Formål | Hvorfor det er sikkert & Gate før næste prompt |
|---|---|---|---|---|---|---|
| `P1.1` | `T001`, `T003`, `T004` | `Gemini 4 Hydrogen` | `Low` | `Claude Sonnet 5.5 (Low)` | Setup-batch | `T003` og `T004` er `[P]` uden afhængighed af `T002`; ren mappe-, skabelon- og filkopiering i ét hug. |
| `P1.2` | `T002`, `T005` | `Gemini 4 Neon` | `Medium` | `Claude Sonnet 5.5 (Medium)` | Setup-batch | To små, helt adskilte skeletter (`backend/pyproject.toml` + `frontend/` Nginx/HTML/CSS/JS, ~150 linjer i alt). |
| `P1.3` | `T006` | `Gemini 4 Carbon` | `Medium` | `Claude Opus 5.5 (Medium)` | Enkeltvis | `docker-compose.yml` tjekker port-match mod `nginx.conf` (`P1.2`), intern `:5432`-isolation og `pg_isready`. |

---

### Phase 2 — Foundational (`6 prompts` i stedet for 7 · Blokerende fase)

| Prompt | Tasks i samme prompt | Model | Thinking Effort | Claude-alternativ (Model + Effort) | Type / Formål | Hvorfor det er sikkert & Gate før næste prompt |
|---|---|---|---|---|---|---|
| `P2.1` | `T007` | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | Kerne-DDL (Enkeltvis) | 8 tabeller, PL/pgSQL-triggere og seeds kræver udelt fokus. **Review-gate:** Tjek `schema.sql` for 0 `placering`/`box_id` og begge triggere. |
| `P2.2` | `T008` | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | Enkeltvis | Fail-closed `config.py` + `Decimal`-kurs; holdes separat fra `T009` pga. andet modelniveau. |
| `P2.3` | `T009` | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | Domænekerne (Enkeltvis) | Låser alle frozen dataclasses, enums, domænefejl og `Protocol`-ports i 100 % ren stdlib. |
| `P2.4` | `T010` | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | DB-kerne (Enkeltvis) | `ConnectionPool`, opstarts-retry, multi-statement `schema.sql`-runner og idempotent `bcrypt` admin-bootstrap. |
| `P2.5` | `T011` | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | OpenAPI DTO'er (Enkeltvis) | Læser 1.207-linjers `contracts/swagger.json` og bygger alle Pydantic v2 wire-DTO'er med fuld opmærksomhed. |
| `P2.6` | `T012`, `T013` | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | Wiring + Test-fundament | `main.py` og `conftest.py` deler direkte lifespan, DB-pool og `ErrorResponse`-handlere (~200 linjer). **Gate:** Kør `docker compose up -d db` + sanity-tjek af `/api/v1/health`. |

---

### Phase 3 — US9: Auth, RBAC, GDPR & Audit (`6 prompts` i stedet for 8)

| Prompt | Tasks i samme prompt | Model | Thinking Effort | Claude-alternativ (Model + Effort) | Type / Formål | Hvorfor det er sikkert & Gate før næste prompt |
|---|---|---|---|---|---|---|
| `P3.1` | `T014` | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | Spec-first Unit Test | GDPR-navnetests + AST-kontrol af 3-lags imports. |
| `P3.2` | `T015` | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | Spec-first Integration Test | JWT/RBAC/systemkonto/DB-trigger-tests. **Red-gate:** Kør `pytest` (bekræft rød) + menneskeligt review af assertions (Princip IX). |
| `P3.3` | `T016` | `Gemini 4 Neon` | `Medium` | `Claude Sonnet 5.5 (Medium)` | Domæneregel | `anonymize_customer_name` i `domain/rules.py` direkte mod `T014`. |
| `P3.4` | `T017` | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | Repository | `UserRepository` i rå SQL med `email`/`twitch_name` upsert-edge-cases. |
| `P3.5` | `T018`, `T019` | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | Sikkerhedskerne-batch | `AuthService` og `dependencies.py` er tæt koblede om `HS256`-claims og fail-closed `401`/`403`-fejl (~180 linjer). |
| `P3.6` | `T020`, `T021` | `Gemini 4 Neon` | `Medium` | `Claude Sonnet 5.5 (Medium)` | Route + UI-batch | `POST /api/v1/auth/tokens` og `frontend/` login/`sessionStorage`-klient deler samme DTO. **Green-gate:** Alle US9-tests grønne. |

---

### Phase 4 — US1: Automatisk ordrehentning fra webshop (`5 prompts` i stedet for 9)

| Prompt | Tasks i samme prompt | Model | Thinking Effort | Claude-alternativ (Model + Effort) | Type / Formål | Hvorfor det er sikkert & Gate før næste prompt |
|---|---|---|---|---|---|---|
| `P4.1` | `T022`, `T023` | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | Spec-first Test-batch | Begge er US1-tests med samme model+effort; deler ordre-/GDPR-fixtures. **Red-gate:** Kør `pytest` (bekræft rød) + review. |
| `P4.2` | `T024`, `T025`, `T026` | `Gemini 4 Neon` | `Medium` | `Claude Sonnet 5.5 (Medium)` | Shopify-kontrakt-batch | 3 konsekutive `[P]`-tasks omkring samme JSON-kontrakt — samkørsel sikrer 100 % match mellem `shopify-mock` og `infer_order_set_code`. |
| `P4.3` | `T027` | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | Repository | Idempotente ordre-SQL-queries (`ON CONFLICT`) og pose-ID-aggregering i `order_bag_repo.py`. |
| `P4.4` | `T028` | `Gemini 4 Carbon` | `Medium` | `Claude Opus 5.5 (Medium)` | Service (ACID) | `OrderSyncService`: holder eksternt HTTP-kald uden for DB-lås og pakker kunde+ordre i én transaktion. |
| `P4.5` | `T029`, `T030` | `Gemini 4 Neon` | `Medium` | `Claude Sonnet 5.5 (Medium)` | Route + UI-batch | `T030` løftes fra `Low` til `Medium` (ingen ekstra risiko, sparer 1 hel prompt) og kobles direkte på de 4 ordre-routes i `T029`. **Green-gate:** Alle US1-tests grønne. |

---

### Phase 5 — US2: Inventarpose & Zebra QR-label (`4 prompts` i stedet for 5)

| Prompt | Tasks i samme prompt | Model | Thinking Effort | Claude-alternativ (Model + Effort) | Type / Formål | Hvorfor det er sikkert & Gate før næste prompt |
|---|---|---|---|---|---|---|
| `P5.1` | `T031` | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | Spec-first Test | Integrationstests for fortløbende `inventar_id`, SVG QR og 0 placeringsfelter. **Red-gate:** Bekræft rød `pytest`. |
| `P5.2` | `T032` | `Gemini 4 Neon` | `Medium` | `Claude Sonnet 5.5 (Medium)` | Repository | `InventoryBag` SQL-queries i `order_bag_repo.py`. |
| `P5.3` | `T033` | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | Service + QR | `BagStreamService` poseoprettelse + in-memory `segno` inline SVG (`50.8 × 38.1 mm`). |
| `P5.4` | `T034`, `T035` | `Gemini 4 Neon` | `Medium` | `Claude Sonnet 5.5 (Medium)` | Route + UI-batch | `routes/bags.py` + Zebra `@media print`-modal deler samme label-payload. **Green-gate:** Alle US2-tests grønne + print-preview tjek. |

---

### Phase 6 — US3: Live-registrering, sæt-låst 4-trins pipeline & manuel fallback (`8 prompts` i stedet for 10)
*Tip: Kør `/compact` eller start en frisk chat-session før denne tunge kernefase.*

| Prompt | Tasks i samme prompt | Model | Thinking Effort | Claude-alternativ (Model + Effort) | Type / Formål | Hvorfor det er sikkert & Gate før næste prompt |
|---|---|---|---|---|---|---|
| `P6.1` | `T036` | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | Spec-first Unit Test | Låser `Decimal`-grænser og hele modul-API'et for `scanner_adapter/pipeline.py` (køres separat for maksimal præcision). |
| `P6.2` | `T037` | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | Spec-first Integration Test | Dækker 8 endpoints, kryds-sæt `409`, fallback og `FR-010`. **Red-gate:** Bekræft rød `pytest` + menneskeligt review af assertions. |
| `P6.3` | `T038`, `T039`, `T040` | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | Byggeklods-batch (`[P]`) | 3 uafhængige `[P]`-tasks med identisk model+effort: `rules.py`, `SystemConfigRepository` og `PokemonTcgPricingAdapter`. |
| `P6.4` | `T041` | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | Kerne-SQL (Enkeltvis) | `CatalogCardRepository`: atomisk `INIT`, 30-min. pris-cache og log-fri `FR-010`-rettelse. |
| `P6.5` | `T042` | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | Kerne-Service (Enkeltvis) | `BagStreamService`: aktiv pose-mutex, auto-sætlås, prisopslag uden for DB-lås og manuel fallback. |
| `P6.6` | `T043` | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | Routes (8 endpoints) | `routes/stream.py` + `routes/cards.py` med fuld 1:1 `swagger.json`-paritet. |
| `P6.7` | `T044` | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | Scanner-pipeline (Enkeltvis) | Selvstændig 4-trins `scanner_adapter/` med AGPL-3.0-procesgrænse, `N=3` buffer og `--simulate` CLI. |
| `P6.8` | `T045` | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | Stream-UI (Enkeltvis) | Kompakt OBS-venlig Stream-visning med sætlås, live-feed, fallback og inline `FR-010`-formular. **MVP Checkpoint:** Alle US1–US3 & US9 tests grønne! |

---

### Phase 7 — US4: Søgning efter pose eller kunde (`3 prompts` i stedet for 5)
*Kan køres parallelt med Phase 8 og Phase 9 efter Phase 6.*

| Prompt | Tasks i samme prompt | Model | Thinking Effort | Claude-alternativ (Model + Effort) | Type / Formål | Hvorfor det er sikkert & Gate før næste prompt |
|---|---|---|---|---|---|---|
| `P7.1` | `T046` | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | Spec-first Test | Integrationstests for delt ejerskab og kombinerede søgefiltre. **Red-gate:** Bekræft rød `pytest`. |
| `P7.2` | `T047` | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | Repository | Multi-join SQL (`get_bag_detail` + dynamisk `search_cards`). |
| `P7.3` | `T048`, `T049`, `T050` | `Gemini 4 Neon` | `Medium` | `Claude Sonnet 5.5 (Medium)` | Vertikal færdiggørelse | 3 konsekutive simple lag-tasks (service → 2 GET-routes → Warehouse Search UI) direkte oven på `T047`. **Green-gate:** US4-tests grønne. |

---

### Phase 8 — US5: Enkelt lageroverblik & persisterede grænser (`3 prompts` i stedet for 5)
*Kan køres parallelt med Phase 7 og Phase 9 efter Phase 6.*

| Prompt | Tasks i samme prompt | Model | Thinking Effort | Claude-alternativ (Model + Effort) | Type / Formål | Hvorfor det er sikkert & Gate før næste prompt |
|---|---|---|---|---|---|---|
| `P8.1` | `T051` | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | Spec-first Test | Integrationstests for 60-dages overblik, ekskl. `EMPTY`, ad-hoc override og `PATCH /settings`. **Red-gate:** Bekræft rød `pytest`. |
| `P8.2` | `T052` | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | Repository | `get_vault_overview_metrics` aggregerings- og tidsfilter-SQL. |
| `P8.3` | `T053`, `T054`, `T055` | `Gemini 4 Neon` | `Medium` | `Claude Sonnet 5.5 (Medium)` | Vertikal færdiggørelse | 3 konsekutive simple lag-tasks (service → 3 routes → graf-frit Overview/Settings UI) oven på `T052`. **Green-gate:** US5-tests grønne. |

---

### Phase 9 — US6: Anmodninger, forsendelse, donation, plukliste & automatisk `EMPTY` (`6 prompts` i stedet for 7)
*Tip: Kør `/compact` eller start en frisk chat-session før denne ACID-kritiske fase.*

| Prompt | Tasks i samme prompt | Model | Thinking Effort | Claude-alternativ (Model + Effort) | Type / Formål | Hvorfor det er sikkert & Gate før næste prompt |
|---|---|---|---|---|---|---|
| `P9.1` | `T056` | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | Spec-first Unit Test | Låser den fysiske plukkeregel (*"Tag hele pose #ID"* vs. delt ejerskab) og cancel-guards. |
| `P9.2` | `T057` | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | Spec-first Integration Test | Låser hele anmodnings-, annullerings- (`FR-014`), donations- og auto-`EMPTY`-livscyklussen. **Red-gate:** Bekræft rød `pytest` + review. |
| `P9.3` | `T058` | `Gemini 4 Carbon` | `Medium` | `Claude Opus 5.5 (Medium)` | Domæneregler | `build_picklist_groups` og tilstands-guards i `domain/rules.py`. |
| `P9.4` | `T059` | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | Kerne-ACID (Enkeltvis) | `ShipmentRepository`: deadlock-fri `SELECT ... FOR UPDATE`, `shipment_items`-oprydning ved cancel, `OwnershipLog` og auto-`EMPTY`. |
| `P9.5` | `T060` | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | Kerne-Service (Enkeltvis) | `FulfillmentTradeService`: 1-trins vs. 2-trins anmodninger på enkeltkort og hele poser. |
| `P9.6` | `T061`, `T062` | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | Routes + UI-batch | 6 endpoints + Warehouse fulfillment/plukliste-UI koblet 1:1 på polymorfe DTO'er. **Green-gate:** Alle P1-tests grønne! |

---

### Phase 10 — US7: Kundeportefølje-data og historik (`3 prompts` i stedet for 4)
*Kan køres parallelt med Phase 11 efter Phase 9.*

| Prompt | Tasks i samme prompt | Model | Thinking Effort | Claude-alternativ (Model + Effort) | Type / Formål | Hvorfor det er sikkert & Gate før næste prompt |
|---|---|---|---|---|---|---|
| `P10.1` | `T063` | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | Spec-first Test | Integrationstests for `in_vault`, `SHIPPED`-historik og `401`/`403` RBAC. **Red-gate:** Bekræft rød `pytest`. |
| `P10.2` | `T064` | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | Repository | `get_user_portfolio_cards` SQL uden dubletter eller datalækage. |
| `P10.3` | `T065`, `T066` | `Gemini 4 Neon` | `Medium` | `Claude Sonnet 5.5 (Medium)` | Service + Route-batch | `get_user_portfolio` + `GET /api/v1/users/{user_id}/cards` med `require_self_or_admin` før `404`. **Green-gate:** US7-tests grønne. |

---

### Phase 11 — US8: Digitalt bytte (`TRADE`) & opkøb til store credit (`BUYBACK`) (`4 prompts` · 100 % enkeltvis)
*Kan køres parallelt med Phase 10 efter Phase 9. Ingen samkørsel mellem kerneopgaver pga. 2-vejs deadlock- og ACID-krav.*

| Prompt | Tasks i samme prompt | Model | Thinking Effort | Claude-alternativ (Model + Effort) | Type / Formål | Hvorfor det er sikkert & Gate før næste prompt |
|---|---|---|---|---|---|---|
| `P11.1` | `T067` | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | Spec-first Test | Inkl. 2-vejs bytte, `+1 store_credit` og fejl-injiceret ACID-rollback-bevis. **Red-gate:** Bekræft rød `pytest` + review. |
| `P11.2` | `T068` | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | Kerne-ACID (Enkeltvis) | `execute_trade_or_buyback` med ordnet `SELECT ... FOR UPDATE` på `users` og `card_items`. |
| `P11.3` | `T069` | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | Kerne-Service (Enkeltvis) | Samler `TRADE` og `BUYBACK` inkl. sikker håndtering af delt ejerskab ved pose-anmodninger. |
| `P11.4` | `T070` | `Gemini 4 Neon` | `Medium` | `Claude Sonnet 5.5 (Medium)` | Route | `POST /api/v1/trades` i `routes/requests_trades.py`. **Green-gate:** Alle US8-tests grønne. |

---

### Phase 12 — Polish & Cross-Cutting Concerns (`3 prompts`)

| Prompt | Tasks i samme prompt | Model | Thinking Effort | Claude-alternativ (Model + Effort) | Type / Formål | Hvorfor det er sikkert & Gate før næste prompt |
|---|---|---|---|---|---|---|
| `P12.1` | `T071` | `Gemini 4 Carbon` | `Medium` | `Claude Opus 5.5 (Medium)` | Kontrakttest | `test_openapi_sync.py` verificerer 1:1 paritet mellem `spec/swagger.json` og FastAPIs runtime-skema. |
| `P12.2` | `T072` | `Gemini 4 Neon` | `Medium` | `Claude Sonnet 5.5 (Medium)` | Dokumentation | `README.md` med 3-lags arkitektur, `.env`, `docker compose`, `pg_dump` backup/restore og `scanner_adapter`. |
| `P12.3` | `T073` | `Orchestrator → Gemini 4 Carbon` | `High` | `Orchestrator → Claude Opus 5.5 (High)` | E2E-validering | Fuld `quickstart.md`-kørsel (`docker compose up --build -d`, `pytest -v`, 3-lags `grep`, secret-scan, genstart + opdatering af `eksamensarbejde/team/prompt_log.md`). |

---

### Phase 13 — Product Walkthrough Refinements (`19 prompts` i stedet for 22)
*Tip: Start en frisk chat-session (eller kør `/compact`) før `P13.3`, og igen før `P13.10`. Frontend-prompts (`P13.9`–`P13.12`) rører alle `index.html`, `styles.css` og `app.js` og skal derfor køres **sekventielt**.*

| Prompt | Tasks i samme prompt | Model | Thinking Effort | Claude-alternativ (Model + Effort) | Type / Formål | Hvorfor det er sikkert & Gate før næste prompt |
|---|---|---|---|---|---|---|
| `P13.1` | `T074` | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | Spec-first Unit Test | Låser `ENERGY`-undtagelsen, `parse_order_line_items` og præcedensen `bag.set_code → order.set_code → ALL`. **Red-gate:** Bekræft rød `pytest` + review. |
| `P13.2` | `T075` | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | Spec-first Integration Test | Dækker `order_items`, pose med `order_item_id`/`set_code`, `ENERGY` under sætlås, `original_owner`, korthistorik og `GET /users` (`401`/`403`/`404`). **Red-gate:** Rød `pytest` + review af JSON-nøgler mod den planlagte kontraktudvidelse. |
| `P13.3` | `T076` | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | Kerne-DDL & Seed (Enkeltvis) | Idempotent `order_items` + nye posekolonner, multi-sæt katalog og 9 `ENERGY`-kort, spejlet i `shopify_mock` og `seed_demo.py`. **Gate:** `docker compose up --build -d` 2× i træk uden fejl + alle eksisterende tests grønne. |
| `P13.4` | `T077` | `Gemini 4 Carbon` | `Medium` | `Claude Opus 5.5 (Medium)` | Domæne (stdlib) | `OrderItem`, `OwnershipLogDetail`, `BagDetail.original_owner`, `ENERGY` i `enforce_set_lock` og `infer_line_set_code`. **Gate:** `T074` grøn + AST-lagtest grøn. |
| `P13.5` | `T078` | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | Kerne-SQL (Enkeltvis) | `order_bag_repo.py`, `catalog_card_repo.py` og `user_repo.py` i rå parametriseret SQL. |
| `P13.6` | `T079` | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | Kerne-Service (Enkeltvis) | Pose-auto-sætlås + `ENERGY`-pass-through i `bag_stream_service.py` uden regression på pose-mutex (`T042`). **Gate:** Alle Phase 6-tests (`T036`/`T037`) fortsat grønne. |
| `P13.7` | `T080` | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | DTO'er, Routes & Kontrakt | Nye DTO'er + `GET /cards/{id}/history` og `GET /users`, sync af `contracts/swagger.json` **og** `spec/swagger.json`. **Green-gate:** `T074`, `T075` og `test_openapi_sync.py` grønne. |
| `P13.8` | `T081`, `T082` | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | Scanner-preview + Guide (`[P]`) | Samme mappe/emne (`scanner_adapter/`): MJPEG-server og host-guiden beskriver samme CLI-flag. Kan køres parallelt med `P13.3`–`P13.7`. **Gate:** `grep` viser 0 `scanner_adapter`-imports i `backend/`. |
| `P13.9` | `T083`, `T087` | `Gemini 4 Neon` | `Medium` | `Claude Sonnet 5.5 (Medium)` | Små UI-modaler | To isolerede modaler uden nye endpoints. **Gate:** `node --check frontend/public/app.js` + manuel test af plukliste med delt ejerskab. |
| `P13.10` | `T084` | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | Stream-UI (Enkeltvis) | **"Start stream"**-flow: ordrekø → pakker → auto-pose + Zebra-label → kort-grid + Energy-bar + MJPEG-panel (offline-fallback) → **"Luk pose"** → næste ordre. Kræver `P13.7` + `P13.8`. |
| `P13.11` | `T085` | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | Lager-UI | **"Alle poser"**/**"Alle kort"**, `original_owner` og ejerskabshistorik-modal. |
| `P13.12` | `T086` | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | Anmodnings-UI | **"Håndtér kundekort"** med søgbar kundevælger (`GET /users`) og dynamisk pose/kort-vælger — 0 manuel UUID-indtastning. |
| `P13.13` | `T088` | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | `card_sets`-tabel & API (Enkeltvis) | Ny `card_sets`-tabel, `sets/en.json`-sync, `GET /api/v1/catalog/sets`, `swagger.json`-sync og DB-drevet sæt-udledning. **Gate:** `pytest` + `test_openapi_sync.py` grønne. |
| `P13.14` | `T089`, `T090` | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | Dynamisk katalog-UI + `me6` | Fjerner `KNOWN_SETS` (`app.js`) og `PRODUCTS` (`shop.js`) til fordel for `GET /catalog/sets`, og henter **Delta Reign (`me6`)** ind i `catalog_sets.json`. |
| `P13.15` | `T091` | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | `trade_proposals` (Enkeltvis) | Persisterer afventende bytteforslag i PostgreSQL (`trade_proposals`), tilføjer endpoints + `swagger.json` og migrerer `shop.js` væk fra `localStorage`. |
| `P13.16` | `T092` | `Gemini 4 Carbon` | `High` | `Claude Opus 5.5 (High)` | 29 PackMedOs-sæt + Kort-sortiment (Enkeltvis) | Henter de 29 PackMedOs-sæt som `is_active = TRUE` (øvrige eksisterende som `sv4pt5` forbliver inaktive; øvrige upstream-sæt hentes først via `T093`), `PATCH /catalog/sets/{set_code}`, per-sæt frontend-opslag og **"Kort-sortiment"**-popup i Lager. |
| `P13.17` | `T093` | `Gemini 4 Neon` | `High` | `Claude Sonnet 5.5 (High)` | Søg & importér nye sæt | `GET /catalog/sets/upstream` + `POST /catalog/sets/import` + **"Søg efter nye sæt"**-popup med pr.-række **Tilføj**, **Tilføj alle** og efterfølgende aktiveringsprompt. |
| `P13.18` | `T094` | `Gemini 4 Neon` | `Medium` | `Claude Sonnet 5.5 (Medium)` | Diagrammer (`[P]`) | Opdaterer klasse-, domæne- og ER-diagrammer i `eksamensarbejde/team/systemudvikling` til at matche `card_sets` (inkl. `is_active`), `trade_proposals`, `order_items` og per-pose `set_code`. |
| `P13.19` | `T095` | `Orchestrator → Gemini 4 Carbon` | `High` | `Orchestrator → Claude Opus 5.5 (High)` | E2E-validering | Fuld regression, kontrakt-, AST-, AGPL- og `node --check`-tjek + `docker compose run --rm --build seed`-walkthrough og opdatering af `eksamensarbejde/team/prompt_log.md`. |

### Regler for hvad der IKKE bør samkøres i samme prompt

1. **Bland aldrig spec-first tests og implementering i ét prompt:** Jf. `constitution.md` Princip IX og `tasks.md` skal test-prompts (`P3.1`–`P3.2`, `P4.1`, `P5.1`, `P6.1`–`P6.2`, `P7.1`, `P8.1`, `P9.1`–`P9.2`, `P10.1`, `P11.1`, `P13.1`–`P13.2`) køres og bekræftes røde, *før* implementerings-prompten køres.
2. **Samkør ikke tunge `Carbon · High` / `Opus 5.5 · High`-kerneopgaver:** `T007`, `T041`, `T042`, `T044`, `T059`, `T068`, `T069`, `T076`, `T078`, `T079` og `T084` bør alle køres enkeltvis med friskt kontekstvindue (brug evt. `/compact` før start), så ingen rækkelåsning, trigger eller grænsetilfælde overses.
3. **Kør aldrig frontend-tasks parallelt i Phase 13:** `T083`–`T087` ændrer alle de samme tre filer (`index.html`, `styles.css`, `app.js`); parallelle agenter vil give merge-konflikter i den samme JavaScript-tilstand.

---

## 3. Særlige advarsler (Menneskelig review & ekstra testfokus)

Nedenstående punkter udpeger de tasks, hvor projektgruppen bør foretage aktivt kode-review eller ekstra verifikation under `/speckit.implement`:

1. **Spec-first `pytest`-suiter og Princip IX-låsning (`T014`–`T015`, `T022`–`T023`, `T031`, `T036`–`T037`, `T046`, `T051`, `T056`–`T057`, `T063`, `T067`)**
   - **Risiko:** Ifølge Princip IX må en AI-agent *aldrig* ændre et forventet resultat i en eksisterende test uden forudgående menneskelig godkendelse. Hvis en spec-first test ved en fejl antager et forkert JSON-feltnavn eller HTTP-statuskode i forhold til `contracts/swagger.json`, låser implementeringen sig fast.
   - **Review-fokus:** Gennemgå testenes forventede statuskoder og JSON-nøgler mod `contracts/swagger.json` og `spec.md` umiddelbart efter hver test-prompt — især på `T015`, `T036`–`T037`, `T056`–`T057` og `T067`.

2. **PostgreSQL-uforanderlighed, Vaulting-invariant og test-reset (`T007`, `T013`, `T015`)**
   - **Risiko:** Manglende trigger-dækning, utilsigtet placeringskolonne eller fejlende testoprydning.
   - **Review-fokus:** Bekræft i `schema.sql` (`T007`), at `inventory_bags` bruger `GENERATED ALWAYS AS IDENTITY` uden `placering`/`box_id` (`FR-005`), at `card_items` ikke har priskolonner (`FR-009`), og at `prevent_card_item_delete` samt `prevent_ownership_log_mutation` afviser sletning/ændring. Kontrollér i `conftest.py` (`T013`), at test-reset bruger `TRUNCATE ... RESTART IDENTITY CASCADE` (da `DELETE FROM` afvises af `BEFORE DELETE`-triggeren) og genopretter `SYSTEM_COMPANY`, `SYSTEM_DONATION` og `system_settings`.

3. **Fail-closed JWT/RBAC, kunde-isolation og netværks-/secret-grænser (`T003`, `T006`, `T008`, `T018`, `T019`, `T066`)**
   - **Risiko:** Forkert statuskode (`403` i stedet for `401`), login på systemkonti, kunde-enumerering eller eksponerede porte/secrets.
   - **Review-fokus:** Verificér at `docker-compose.yml` (`T006`) ikke eksponerer port `5432` til hosten, at `.env.example` (`T003`) er fri for reelle nøgler, at `HTTPBearer(auto_error=False)` i `dependencies.py` (`T019`) konsekvent returnerer `401` ved manglende header, at `SYSTEM_COMPANY`/`SYSTEM_DONATION` aldrig kan udstede tokens (`T018`), og at `require_self_or_admin` på `GET /api/v1/users/{user_id}/cards` (`T066`) afviser fremmede `CUSTOMER`-kald med `403` *før* brugeropslag (`404`).

4. **GDPR-dataminimering ved importgrænsen (`T016`, `T024`, `T028`)**
   - **Risiko:** Lagring eller logning af fulde efternavne (`SC-006` kræver `0 %`).
   - **Review-fokus:** Kontrollér at `OrderSyncService` (`T028`) kalder `anonymize_customer_name` (`T016`) *før* ethvert kald til `UserRepository` og uden debug-logging af det rå `customer`-objekt fra Shopify, samt at `shopify-mock` (`T024`) og `schema.sql` udelukkende bruger syntetiske data (Princip VI).

5. **Sæt-låst 4-trins pipeline, AGPL-3.0-licensgrænse, `Decimal`-priser og `FR-010`-rettelse (`T038`, `T040`, `T041`, `T042`, `T044`)**
   - **Risiko:** AGPL-3.0 copyleft-smitte til backend, kryds-sæt genoptryksfejl (`SC-009`), binær `float`-afrunding eller utilsigtede `OwnershipLog`-rækker ved fejlrettelse.
   - **Review-fokus:**
     - `backend/` må have **0** imports fra `scanner_adapter/` eller `HanClinto/CollectorVision` (`T044`); al udveksling skal ske over HTTP REST.
     - Både klient-pipelinen (`T044`) og `POST /api/v1/stream/cards` (`T042`) skal håndhæve aktiv sætlås strengt (`409 Conflict` ved sæt-mismatch når `active_set_code != "ALL"`).
     - `PokemonTcgPricingAdapter` (`T040`) skal parse JSON-tal via `Decimal(str(...))` (aldrig `float`) og kaldes *uden for* åbne DB-transaktioner med `2.5s` timeout.
     - `PATCH /api/v1/cards/{unik_kort_id}` (`T041`, `T042`) må kun opdatere kort med `status = 'IN_VAULT'` til en `ACTIVE` pose og må **ikke** oprette en `OwnershipLog`-post (`FR-010`).

6. **ACID-transaktioner, deadlock-sikker låsning, delt ejerskab på plukliste og automatisk `EMPTY` (`T056`, `T059`, `T060`, `T068`, `T069`)**
   - **Risiko:** Deadlocks ved 2-vejs bytte, fysisk fejlpluk af en anden kundes kort ved delt ejerskab, blokerede genbestillinger efter annullering eller for tidlig `EMPTY`-markering.
   - **Review-fokus:**
     - **Deterministisk låserækkefølge:** I `T059` og `T068` skal `SELECT ... FOR UPDATE` altid låse `users`, `card_items` og `inventory_bags` i fast sorteret PK-rækkefølge (`ORDER BY ...`).
     - **Delt ejerskab på plukliste (`T056`, `T058`):** *"Tag hele pose #ID"* må kun vises, hvis **alle** tilbageværende ikke-`SHIPPED` kort i posen indgår i den aktuelle forsendelse — ligger der fortsat ét eneste kort tilhørende en anden kunde eller `SYSTEM_DONATION`, skal pluklisten vise enkeltkort med billede/detaljer.
     - **Annullering (`FR-014`, `T059`):** Ved annullering af en ikke-afsendt forsendelse skal rækkerne i `shipment_items` slettes i samme transaktion som `shipments.status = 'CANCELLED'` og `card_items.status = 'IN_VAULT'`, så `UNIQUE (unik_kort_id)` på `shipment_items` ikke blokerer en senere ny forsendelse af kortet.
     - **Automatisk `EMPTY` (`SC-004`, `T059`):** Posens status skifter først til `EMPTY`, når `COUNT(*) FILTER (WHERE status <> 'SHIPPED') = 0` på posen.

7. **3-lags arkitektur-audit, fysisk Zebra-print og `prompt_log.md`-dokumentation (`T009`, `T035`, `T071`, `T073`)**
   - **Review-fokus:**
     - Verificér med både `T014` og `grep`-kommandoerne i `T073`, at `domain/` kun bruger Python stdlib, og at `presentation/` aldrig importerer `persistence/` direkte.
     - Afprøv browserens print-preview på Zebra-modalen (`T035`) for at sikre, at `50.8mm × 38.1mm` `@page`-layoutet holder sig på én label og ikke skubber OBS-vinduet.
     - Husk ved afslutningen af `/speckit.implement` (`T073`) at opdatere `eksamensarbejde/team/prompt_log.md` jf. `constitution.md` (`v1.1.0`) med nøgleprompts, kritisk verificerede AI-forslag og metodekobling til rapporten.

8. **Phase 13: Idempotent migrering, `ENERGY`-undtagelse, nye læse-endpoints og lokal preview-server (`T074`–`T095`)**
   - **Risiko:** En ikke-genkørbar migrering der fejler på eksisterende databaser, en sætlås-undtagelse der i praksis åbner for kryds-sæt-fejl, eksponering af kundedata via den nye brugerliste, eller en preview-server der er tilgængelig uden for maskinen.
   - **Review-fokus:**
     - **Migrering (`T076`):** Kun `CREATE TABLE IF NOT EXISTS` / `ADD COLUMN IF NOT EXISTS`; ingen ændring af eksisterende triggere eller kolonner. `inventory_bags.set_code` er en sætmarkør — **ikke** en placering (`FR-005`). Bekræft at test-reset i `conftest.py` også tømmer `order_items` (`TRUNCATE ... RESTART IDENTITY CASCADE`), og at seed-data fortsat er syntetiske (Princip VI).
     - **Sætlås (`T074`, `T077`, `T079`):** Undtagelsen skal kun gælde kort fra sættet `ENERGY`; alle andre kryds-sæt-registreringer skal fortsat give `409 Conflict` (`SC-009`). Præcedensen `bag.set_code → order.set_code → ALL` skal være identisk i backend og `scanner_adapter/`.
     - **`original_owner` (`T078`):** Skal udledes af den oprindelige ordre (`orders.user_id`, jf. `plan.md`) og ikke gemmes som en ny, muterbar kolonne.
     - **Nye endpoints (`T075`, `T080`):** `GET /api/v1/users` er `ADMIN`-only (`403` for `CUSTOMER`) og returnerer kun anonymiserede navne (`SC-006`). `GET /api/v1/cards/{unik_kort_id}/history` skal evaluere adgang (`401`/`403`) *før* `404`, som i `T066`.
     - **MJPEG-preview (`T081`):** Bind til `127.0.0.1`, begræns CORS til localhost, og hold al kode i `scanner_adapter/` (0 imports i `backend/`, AGPL-3.0-grænse). `T081` *tilføjer* tests i `test_phase13_walkthrough_rules.py` — de eksisterende `T074`-assertions må ikke ændres (Princip IX).
     - **UI (`T084`, `T086`, `T087`):** *"Frigiv låst kort"* skal bruge et endpoint der allerede findes i `contracts/swagger.json` — tilføj ikke uspecificerede endpoints uden at opdatere spec og kontrakt. Pluklistens regel om delt ejerskab (advarsel 6) skal virke uændret i den nye modal.


---

## 4. Implementering med `/swarm` (fra Phase 6 til Phase 13)

*Status: **Phase 1–5 (`T001`–`T035`) er allerede implementeret.** Nedenstående oversigt viser, hvordan resten af MVP'en (`T036`–`T073`) effektivt kan afvikles med 4 målrettede `/swarm`-kørsler — inkl. præcis hvilke tasks der **skal** være færdige og bekræftet røde (jf. Princip IX), før hver swarm startes.*

### A. Oversigt: Forudsætninger før hver `/swarm` og worker-fordeling

| Swarm | Faser / Scope | Skal være implementeret FØR swarm (Forudsætning + Red-gate) | Parallelle Workers (Tasks, Workspace & Model) | Fælles filer ved merge & Gate efter swarm |
|---|---|---|---|---|
| **Swarm 1** | **Phase 6 (`US3`)**<br/>Live-registrering & 4-trins scanner-pipeline (`T038`–`T045`) | • **Phase 1–5** (`T001`–`T035`) grønne<br/>• **`T036`** (`Carbon · High` / `Opus 5.5 High`)<br/>• **`T037`** (`Carbon · High` / `Opus 5.5 High`)<br/>• *Gate:* Rød `pytest` + review af pipeline- og stream-assertions | 1. `backend-stream` (`workspace="share"` · `Gemini 4 Carbon` / `Opus 5.5`): `T038`–`T043` (`backend/src/vault/`)<br/>2. `scanner-pipeline` (`workspace="share"` · `Gemini 4 Carbon` / `Opus 5.5`): `T044` (`scanner_adapter/`)<br/>3. `frontend-stream` (`workspace="share"` · `Gemini 4 Neon` / `Sonnet 5.5`): `T045` (`frontend/public/`) | **0 overlappende filer** (3 adskilte mapper).<br/>**Gate:** Fuld `pytest` + AST lag-importtest grøn (**MVP Core Slice færdig**). |
| **Swarm 2** | **Phase 7 (`US4`) + Phase 8 (`US5`) + Phase 9 (`US6`)**<br/>Søgning, overblik & forsendelse/plukliste (`T047`–`T050`, `T052`–`T055`, `T058`–`T062`) | • **Swarm 1** (Phase 6) grøn<br/>• **`T046`** + **`T051`** (`Neon · High` / `Sonnet 5.5 High`)<br/>• **`T056`** (`Carbon · High` / `Opus 5.5 High`)<br/>• **`T057`** (`Carbon · High` / `Opus 5.5 High`)<br/>• *Gate:* Rød `pytest` + review af plukliste- og `EMPTY`-assertions | 1. `us4-us5-search-overview` (`workspace="share"` · `Gemini 4 Neon` / `Sonnet 5.5`): `T047`–`T050` + `T052`–`T055` *(samlet i én worker så `catalog_card_repo.py` og `search_overview_service.py` ikke konflikter)*<br/>2. `us6-fulfillment` (`workspace="share"` · `Gemini 4 Carbon` / `Opus 5.5`): `T058`–`T062` (`rules.py`, `shipment_repo.py`, `fulfillment_trade_service.py`, `routes/requests_trades.py`, `routes/shipments.py`, `frontend/`) | Koordinator fletter **`main.py`** (router-mounts) og **`frontend/public/`** (`index.html`, `styles.css`, `app.js`).<br/>**Gate:** Alle P1-tests (`US1`–`US6` + `US9`) grønne. |
| **Swarm 3** | **Phase 10 (`US7`) + Phase 11 (`US8`)**<br/>Kundeportefølje & digitalt bytte/buyback (`T064`–`T066`, `T068`–`T070`) | • **Swarm 2** (Phase 9 / `SHIPPED` & `LOCKED_IN_TRADE`) grøn<br/>• **`T063`** (`Neon · High` / `Sonnet 5.5 High`)<br/>• **`T067`** (`Carbon · High` / `Opus 5.5 High`)<br/>• *Gate:* Rød `pytest` + review af ACID-rollback-test (`T067`) | 1. `us7-portfolio` (`workspace="share"` · `Gemini 4 Neon` / `Sonnet 5.5`): `T064`–`T066` (`catalog_card_repo.py`, `search_overview_service.py`, `routes/users.py`)<br/>2. `us8-trades` (`workspace="share"` · `Gemini 4 Carbon` / `Opus 5.5`): `T068`–`T070` (`shipment_repo.py`, `fulfillment_trade_service.py`, `routes/requests_trades.py`) | Kun 1 linje i **`main.py`** (mount af `users.py`).<br/>**Gate:** Alle P2-tests (`US7` + `US8`) grønne. |
| **Swarm 4** | **Phase 12 (`T071`, `T072` + Audit)**<br/>OpenAPI-kontrakt, driftsdocs & uafhængig review før `T073` | • **Swarm 3** (Phase 10–11) grøn | 1. `contract-test` (`workspace="share"` · `Gemini 4 Carbon` / `Opus 5.5`): `T071` (`backend/tests/contract/test_openapi_sync.py`)<br/>2. `docs` (`workspace="share"` · `Gemini 4 Neon` / `Sonnet 5.5`): `T072` (`README.md` + `pg_dump` backup/restore)<br/>3. `security-acid-auditor` (`workspace="inherit"` · read-only · `Gemini 4 Carbon` / `Opus 5.5`): Auditerer de 7 advarselspunkter i Del 3 | **0 overlappende filer**.<br/>**Gate:** Land `T071` + `T072`, ret evt. audit-fund, og kør derefter **`T073`** enkeltvis. |
| **Swarm 5** | **Phase 13 (Backend, Scanner & små UI-modaler)**<br/>`T077`–`T083`, `T087` | • **Phase 12** (`T071`–`T073`) grøn<br/>• **`T074`** + **`T075`** (`Carbon · High` / `Opus 5.5 High`)<br/>• **`T076`** kørt enkeltvis (blokerende DDL)<br/>• *Gate:* Rød `pytest` på `T074`/`T075` + review | 1. `backend-walkthrough` (`workspace="share"` · `Gemini 4 Carbon` / `Opus 5.5`): `T077`–`T080` sekventielt (`domain/`, `persistence/repositories/`, `application/`, `presentation/`, begge `swagger.json`)<br/>2. `scanner-preview` (`workspace="share"` · `Gemini 4 Neon` / `Sonnet 5.5`): `T081`–`T082` (`scanner_adapter/`, `manual_test_guide.md`)<br/>3. `frontend-modals` (`workspace="share"` · `Gemini 4 Neon` / `Sonnet 5.5`): `T083` + `T087` (`frontend/public/`, ingen nye endpoints) | **1 delt fil:** `test_phase13_walkthrough_rules.py` (`T074` + `T081` tilføjer tests — koordinator fletter, ændrer ikke assertions).<br/>**Gate:** `T074`, `T075`, `test_openapi_sync.py` og AST-lagtest grønne. Kør derefter `T084` → `T085` → `T086` **sekventielt** og til sidst `T088`. |

### B. Klar-til-brug `/swarm`-prompts (Phase 6–13)

1. **Swarm 1 (Phase 6 / US3 — efter `T036` og `T037` er bekræftet røde):**
   ```text
   /swarm Implementér T038–T045 (Phase 6 / US3) fra specs/001-digital-card-vault/tasks.md i 3 parallelle spor med workspace="share":
   1. Worker "backend-stream" (Gemini 4 Carbon): Implementér T038–T043 i backend/src/vault/ (Decimal(str(...)) i pricing_adapter.py med 2.5s timeout, atomisk INIT og log-fri FR-010 i catalog_card_repo.py, aktiv pose-mutex + auto-sætlås i bag_stream_service.py, routes/stream.py og routes/cards.py).
   2. Worker "scanner-pipeline" (Gemini 4 Carbon): Implementér T044 i scanner_adapter/ (pipeline.py, collectorvision_adapter.py, README.md) så den opfylder T036, AGPL-3.0-procesgrænsen (0 imports i backend/) og --simulate CLI-flags fra quickstart.md.
   3. Worker "frontend-stream" (Gemini 4 Neon): Implementér T045 i frontend/public/ (kompakt OBS-venlig Stream-visning med aktiv pose, auto-sætlås, live-feed, manuel fallback og inline FR-010-rettelse) mod contracts/swagger.json.
   Regler: Ændr aldrig eksisterende tests (Princip IX). Land alle 3 branches i hoved-workspacet og kør fuld pytest + AST lag-importtest.
   ```

2. **Swarm 2 (Phase 7 + 8 + 9 / US4–US6 — efter `T046`, `T051`, `T056` og `T057` er bekræftet røde):**
   ```text
   /swarm Implementér Phase 7 (US4), Phase 8 (US5) og Phase 9 (US6) parallelt med workspace="share":
   1. Worker "us4-us5-search-overview" (Gemini 4 Neon): Implementér T047–T050 (US4) og T052–T055 (US5) i order_bag_repo.py, catalog_card_repo.py, search_overview_service.py, routes/bags.py, routes/cards.py, routes/vault_settings.py og frontend/.
   2. Worker "us6-fulfillment" (Gemini 4 Carbon): Implementér T058–T062 (US6) med deadlock-sikker SELECT ... FOR UPDATE i sorteret PK-rækkefølge, FR-014-annullering med shipment_items-oprydning, delt-ejerskab plukliste og automatisk EMPTY i domain/rules.py, shipment_repo.py, fulfillment_trade_service.py, routes/requests_trades.py, routes/shipments.py og frontend/.
   Regler: Ændr aldrig eksisterende tests (Princip IX). Koordinator fletter main.py og frontend/public/ rent efter begge workers og kører fuld pytest.
   ```

3. **Swarm 3 (Phase 10 + 11 / US7–US8 — efter `T063` og `T067` er bekræftet røde):**
   ```text
   /swarm Implementér Phase 10 (US7) og Phase 11 (US8) parallelt med workspace="share":
   1. Worker "us7-portfolio" (Gemini 4 Neon): Implementér T064–T066 (catalog_card_repo.py, SearchOverviewService, routes/users.py med require_self_or_admin evalueret før 404).
   2. Worker "us8-trades" (Gemini 4 Carbon): Implementér T068–T070 (execute_trade_or_buyback i shipment_repo.py med ordnet SELECT ... FOR UPDATE på brugere og kort, FulfillmentTradeService og POST /api/v1/trades i routes/requests_trades.py).
   Regler: Ændr aldrig eksisterende tests (Princip IX). Koordinator fletter router-mount i main.py og kører fuld pytest.
   ```

4. **Swarm 4 (Phase 12 forberedelse — efter Swarm 3 er grøn, før afsluttende `T073`):**
   ```text
   /swarm Afslut Phase 12 forberedelse parallelt:
   1. Worker "contract-test" (Gemini 4 Carbon, workspace="share"): Implementér T071 (backend/tests/contract/test_openapi_sync.py) med 1:1 paritet mod spec/swagger.json.
   2. Worker "docs" (Gemini 4 Neon, workspace="share"): Implementér T072 (README.md med 3-lags arkitektur, .env, docker compose, pg_dump backup/restore og scanner_adapter).
   3. Worker "security-acid-auditor" (Gemini 4 Carbon, workspace="inherit"): Read-only gennemgang af de 7 advarselspunkter i specs/001-digital-card-vault/ModelsForTasks.md (triggere, 401/403, secrets, GDPR, AGPL-3.0, deadlock-sikker låsning, delt ejerskab og 3-lags imports). Rapportér konkrete fund på boardet.
   Koordinator lander T071 + T072 og samler eventuelle audit-fund før T073.
   ```

5. **Afslutning efter Swarm 4 (`T073` — enkeltvis, ikke swarm):**
   - Kør `T073` på `Orchestrator → Gemini 4 Carbon (High)` *(Claude: `Orchestrator → Claude Opus 5.5 High`)* for fuld `quickstart.md`-validering (`docker compose up --build -d`, `pytest -v`, 3-lags `grep`, secret-scan, genstart-persistens) samt opdatering af `eksamensarbejde/team/prompt_log.md`.

6. **Swarm 5 (Phase 13 — efter `T074` og `T075` er bekræftet røde og `T076` er kørt enkeltvis):**
   ```text
   /swarm Implementér Phase 13 backend, scanner og små UI-modaler fra specs/001-digital-card-vault/tasks.md parallelt med workspace="share":
   1. Worker "backend-walkthrough" (Gemini 4 Carbon): Implementér T077–T080 sekventielt (OrderItem/OwnershipLogDetail/original_owner og ENERGY-undtagelse i domain/, order_items + original_owner-join fra orders.user_id + get_card_history + list_users i repositories, bag.set_code → order.set_code → ALL i bag_stream_service.py, DTO'er og GET /api/v1/cards/{unik_kort_id}/history + ADMIN-only GET /api/v1/users, og sync af både contracts/swagger.json og spec/swagger.json).
   2. Worker "scanner-preview" (Gemini 4 Neon): Implementér T081–T082 i scanner_adapter/ (MJPEG-server på 127.0.0.1 med --preview-port 8090, /stream.mjpg og /status med localhost-CORS, 0 imports i backend/) samt host-webcam guiden i manual_test_guide.md og scanner_adapter/README.md.
   3. Worker "frontend-modals" (Gemini 4 Neon): Implementér T083 (blød custom-pose-advarsel) og T087 (plukliste som popup-modal med uændret delt-ejerskabsregel) i frontend/public/.
   Regler: Ændr aldrig eksisterende tests eller assertions (Princip IX). Koordinator fletter tilføjede tests i test_phase13_walkthrough_rules.py, kører fuld pytest, test_openapi_sync.py, AST lag-importtest og node --check frontend/public/app.js.
   ```

7. **Afslutning efter Swarm 5 (`T084` → `T085` → `T086` → `T088`–`T095` — sekventielt, ikke swarm):**
   - Kør `T084` på `Gemini 4 Carbon (High)` *(Claude: `Opus 5.5 High`)* i en frisk session — den største UI-ændring og afhængig af både `T080` og `T081`.
   - Kør `T085` og `T086` hver for sig på `Gemini 4 Neon (High)` *(Claude: `Sonnet 5.5 High`)*; de rører de samme tre frontend-filer som `T084`.
   - Kør `T088` (`card_sets`), `T091` (`trade_proposals`) og `T092` (fuld katalog + Kort-sortiment) enkeltvis på `Gemini 4 Carbon (High)` *(Claude: `Opus 5.5 High`)*, `T089` + `T090` (dynamisk UI + `me6`) og `T093` (søg & importér nye sæt) på `Gemini 4 Neon (High)` *(Claude: `Sonnet 5.5 High`)* og `T094` (diagrammer) på `Gemini 4 Neon (Medium)` *(Claude: `Sonnet 5.5 Medium`)*.
   - Kør `T095` på `Orchestrator → Gemini 4 Carbon (High)` *(Claude: `Orchestrator → Claude Opus 5.5 High`)* for fuld regression, kontrakt-, AST-, AGPL- og seed-walkthrough-verifikation samt opdatering af `eksamensarbejde/team/prompt_log.md`.
