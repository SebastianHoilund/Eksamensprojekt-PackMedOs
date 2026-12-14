# Pack Med Os – Digitalt Kortlager (MVP)

Internt digitalt kortlager til **Pack Med Os** bygget efter **Vaulting-mønsteret**:

- **Logisk ejerskab adskilt fra fysisk placering:** Hver fysisk pose (`inventory_bags`) har et strengt fortløbende `inventar_id` og **intet** `placering`- eller `box_id`-felt. Ejerskab (`current_owner_id`) og livscyklusstatus (`IN_VAULT`, `LOCKED_IN_TRADE`, `PENDING_SHIPMENT`, `SHIPPED`) ligger som Single Source of Truth på det enkelte kort (`card_items`).
- **Uforanderligt revisionsspor & ACID:** Alle ejerskabshændelser (`INIT`, `TRADE`, `BUYBACK`, `DONATION`, `SHIPMENT`) skrives append-only i `ownership_logs` i samme PostgreSQL-transaktion (`with conn.transaction():`). Database-triggere blokerer `UPDATE`/`DELETE` på `ownership_logs` og `DELETE` på `card_items` for alle færdigregistrerede kort (kun et fejl-/dobbeltscannet `IN_VAULT`-kort uden ejerskabsændringer i den aktuelt åbne stream-pose `active_bag_id` kan slettes før posen lukkes via `DELETE /api/v1/cards/{unik_kort_id}`).
- **Streamen først:** Kompakt browser-UI (`:8080`) egnet ved siden af OBS med server-persisteret aktiv stream-pose, automatisk sætlås fra kundens ordre, 4-trins lokal kortscanning (`scanner_adapter/`) og fuld manuel fallback ved scanner- eller pris-API-nedetid.
- **Sikkerhed & GDPR:** Fail-closed stateless JWT (`401`/`403`), rollebaseret adgangskontrol (`ADMIN`, `CUSTOMER`, samt ikke-loginbare systemkonti `SYSTEM_COMPANY` og `SYSTEM_DONATION`) og automatisk navneminimering til `Fornavn X.` ved ordreimport.

---

## 1. 3-lags Python-arkitektur og Ports & Adapters

Backenden (`backend/src/vault/`) er opbygget i en streng **3-lags arkitektur + Ports & Adapters**, hvor alle imports peger nedad mod domænekernen, og hvor `main.py` fungerer som eneste Composition Root:

```mermaid
flowchart LR
    Scanner["Lokal 4-trins Scanner<br/>(scanner_adapter/ · AGPL-3.0 isoleret)"]
    Browser["Intern Browser-UI<br/>(frontend :8080 ved siden af OBS)"]
    Swagger["Swagger UI<br/>(:8081 · spec/swagger.json)"]

    subgraph Backend["backend :8000 (Python 3.12 + FastAPI)"]
        direction TB
        Pres["presentation/<br/>FastAPI-routere, Pydantic DTO'er, JWT/RBAC"]
        App["application/<br/>Use-Case Services & transaktionsorkestrering"]
        Dom["domain/<br/>Ren Python stdlib: modeller, regler, fejl & Protocol-ports"]
        Pers["persistence/<br/>psycopg3 rå SQL-repos & eksterne HTTP-adaptere"]
        Pres --> App
        App --> Dom
        Pres -.->|"kun domænetyper/-fejl"| Dom
        Pers -->|"implementerer Ports"| Dom
    end

    DB[("PostgreSQL 16<br/>(intern db:5432 + volume postgres_data)")]
    Shopify["shopify-mock<br/>(:8001 Admin REST JSON)"]
    TCG["PokémonTCG.io API v2<br/>(Cardmarket EUR-priser)"]

    Scanner -- "HTTP /api/v1/..." --> Pres
    Browser -- "HTTP /api/v1/... (Bearer JWT)" --> Pres
    Browser -.-> Swagger
    Pers -- "TCP / rå SQL" --> DB
    Pers -- "HTTP GET orders.json" --> Shopify
    Pers -- "HTTPS GET /v2/cards/{id}" --> TCG
```

### Lag- og afhængighedsregler

| Lag | Placering | Ansvar | Forbudte imports |
|---|---|---|---|
| **Presentation** | `backend/src/vault/presentation/` | FastAPI-routere (`/api/v1/...`), Pydantic v2 HTTP wire-DTO'er (`schemas.py`), fail-closed JWT/RBAC (`dependencies.py`) | `persistence` (ingen genveje uden om `application`) |
| **Application** | `backend/src/vault/application/` | Use-case-orkestrering (`auth`, `order_sync`, `bag_stream`, `search_overview`, `fulfillment_trade`) og ACID-transaktionsgrænser | `presentation`, `persistence` (bruger `Protocol`-ports) |
| **Domain** | `backend/src/vault/domain/` | Entiteter, enums, deterministiske regler (`Decimal`/heltal — aldrig `float`), domænefejl og `Protocol`-ports (`OrderSourcePort`, `CardPricingPort`) | `presentation`, `application`, `persistence`, `fastapi`, `pydantic`, `psycopg` (**100 % ren Python stdlib**) |
| **Persistence** | `backend/src/vault/persistence/` | Rå parametriseret SQL via `psycopg` / `psycopg_pool` (ingen ORM), idempotent `schema.sql`, samt `ShopifyHttpAdapter` og `PokemonTcgPricingAdapter` | `presentation`, `application` |
| **Composition Root** | `backend/src/vault/main.py` | Indlæser `Config`, initialiserer DB-pool + skema + admin-bootstrap og kobler repos, adaptere, services og routere | — |

### Projektstruktur

```text
.
├── backend/                     # FastAPI REST API + pytest-suite (unit, integration, contract)
│   └── src/vault/               # presentation/, application/, domain/, persistence/, main.py, config.py
├── frontend/                    # Statisk OBS-venlig intern browser-UI (nginx:alpine, :8080)
├── services/shopify_mock/       # Simuleret Shopify Admin REST API + /__admin/fault (:8001)
├── scanner_adapter/             # Selvstændig lokal 4-trins kortscanner + TkInter GUI-launcher (AGPL-3.0 isoleret)
├── start_packmedos.bat          # Windows 1-kliks genvej til TkInter-kontrolpanelet (Docker + kamera-scanner)
├── spec/swagger.json            # OpenAPI 3.0.3-kontrakt serveret i Swagger UI (:8081)
├── specs/001-digital-card-vault/# Spec Kit designartefakter (spec, plan, data-model, contracts, quickstart)
├── docker-compose.yml           # Samlet lokal container-topologi
└── .env.example                 # Dokumenteret skabelon til miljøvariabler (uden secrets)
```

---

## 2. Forudsætninger og `.env`-opsætning

### Forudsætninger

- **Docker Desktop** (Docker Engine + `docker compose` v2)
- **Git** og evt. `curl` / **Insomnia** til manuel API-test
- *(Valgfri)* **Python 3.12+** på værtsmaskinen, hvis den lokale `scanner_adapter/` afvikles

### Opret lokal `.env`

Alle secrets indlæses udelukkende fra miljøvariabler i `.env` (ignoreret i `.gitignore`). Commit **aldrig** `.env`.

```bash
# macOS / Linux / Git Bash
cp .env.example .env
```

```powershell
# Windows PowerShell
Copy-Item .env.example .env
```

Udfyld variablerne i `.env` (backenden er **fail-closed** via `backend/src/vault/config.py` og nægter opstart, hvis en påkrævet variabel mangler eller er tom):

| Variabel | Påkrævet | Standard / Eksempel | Formål |
|---|---|---|---|
| `POSTGRES_USER` | Ja | `vault_user` | PostgreSQL-brugernavn |
| `POSTGRES_PASSWORD` | Ja | *(stærk lokal adgangskode)* | PostgreSQL-adgangskode |
| `POSTGRES_DB` | Ja | `packmedos_vault` | Databasenavn (integrationstests bruger automatisk `<POSTGRES_DB>_test`) |
| `JWT_SECRET` | Ja | *(fx `openssl rand -hex 32`)* | Hemmelig signeringsnøgle til HS256 JWT |
| `JWT_EXPIRE_MINUTES` | Nej | `480` | Token-levetid i minutter (8 timer svarende til en stream) |
| `ADMIN_EMAIL` | Ja | `admin@packmedos.example` | E-mail til bootstrappet intern `ADMIN`-konto |
| `ADMIN_PASSWORD` | Ja | *(stærk lokal adgangskode)* | Adgangskode til bootstrappet `ADMIN`-konto (hashes med `bcrypt`) |
| `ADMIN_NAME` | Ja | `Jonas L.` | Visningsnavn for bootstrappet `ADMIN`-konto |
| `SHOPIFY_BASE_URL` | Ja | `http://shopify-mock:8001` | Base-URL til ordrekilden (overskrives automatisk til Docker DNS `http://shopify-mock:8001` i `docker-compose.yml`) |
| `POKEMON_TCG_API_KEY` | Nej | *(tom)* | Valgfri nøgle til PokémonTCG.io v2 (øger rate limit; uden nøgle virker lokal cache + seed og manuel fallback stadig) |
| `EUR_TO_DKK_RATE` | Nej | `7.46` | Deterministisk `Decimal`-valutakurs fra Cardmarket EUR til DKK |

---

## 3. Opstart og drift med `docker compose up --build` (eller 1-kliks GUI på Windows)

### Hurtig opstart på Windows (`start_packmedos.bat`)

Dobbeltklik på **[start_packmedos.bat](start_packmedos.bat)** i projektroden for at åbne det lokale TkInter-kontrolpanel (`scanner_adapter/launcher.py`):

- **▶ Start alt:** Starter hele Docker-stakken (`docker compose up -d`), venter på at backenden svarer `200 OK`, og starter derefter den lokale kortscanner på det valgte kamera.
- **Separate Docker- & Scanner-kontroller:** Start/stop Docker og kortscanner uafhængigt, find tilsluttede kameraer (**Find kameraer**) og skift kamera live uden at genstarte GUI eller Docker.
- **Hurtiglinks & foldbare paneler:** Åbn Frontend (`:8080`), Swagger UI (`:8081`) og Demo-shop (`:8080/shop.html`) med ét klik, samt foldbare paneler til **Avancerede indstillinger** (preview-port, opløsning, `required-frames`, `min-sharpness`, Python-sti) og **Live log**.
- **Smart nedlukning:** Når vinduet lukkes, spørger en dialog hvilke kørende dele (kortscanner og/eller Docker) der skal stoppes.

### Manuel opstart via terminal (macOS / Linux / Windows)

Start hele løsningen lokalt med én kommando fra repository-roden:

```bash
docker compose up --build -d
```

Verificér at alle 5 services er oppe (`healthy` / `running`):

```bash
docker compose ps
```

| Service | Host-port | Formål |
|---|---|---|
| `frontend` | `http://localhost:8080` | Intern browser-UI til Stream, Lager, Plukliste og Zebra QR-labels (`50,8 × 38,1 mm`) |
| `backend` | `http://localhost:8000` | FastAPI REST API (`/api/v1/...`, healthcheck på `/api/v1/health`) |
| `swagger-ui` | `http://localhost:8081` | Interaktiv OpenAPI 3.0.3-dokumentation baseret på `spec/swagger.json` |
| `shopify-mock` | `http://localhost:8001` | Simuleret Shopify Admin REST API + fejltilstand på `POST /__admin/fault` |
| `db` | *(kun internt Docker-netværk `:5432`)* | PostgreSQL 16 (`postgres:16-alpine`) med `pg_isready`-healthcheck og navngivet volume `postgres_data` |

### Nyttige driftskommandoer

```bash
# Kontrollér API- og database-healthcheck
curl http://localhost:8000/api/v1/health

# Se logs fra backend og database
docker compose logs -f backend db

# Genstart containere uden datatab (data bevares i volume postgres_data)
docker compose restart

# Stop containere uden at slette databasen (brug IKKE -v hvis data skal bevares!)
docker compose down
```

---

## 4. PostgreSQL Backup & Restore (`pg_dump`)

PostgreSQL-containeren (`db`) eksponerer ikke port `5432` mod værtsmaskinen. Backup og restore udføres derfor direkte via `docker compose exec -T db`, hvor containerens egne miljøvariabler (`$POSTGRES_USER` og `$POSTGRES_DB`) genbruges uden at eksponere adgangskoder på kommandolinjen.

### Opret backup (Plain SQL)

**macOS / Linux / Git Bash:**
```bash
docker compose exec -T db sh -c \
  'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists' \
  > "backup_$(date +%Y%m%d_%H%M%S).sql"
```

**Windows PowerShell:**
```powershell
$ts = Get-Date -Format "yyyyMMdd_HHmmss"
docker compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists' |
  Out-File -Encoding utf8 "backup_$ts.sql"
```

### Opret komprimeret backup (Custom Format `.dump`)

Anbefales til løbende arkivering (understøtter selektiv gendannelse med `pg_restore`):

```bash
docker compose exec -T db sh -c \
  'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc' \
  > backup.dump
```

### Gendan fra backup (Restore)

Stop `backend` midlertidigt under gendannelse, så ingen åbne `psycopg_pool`-forbindelser blokerer `DROP`/`RESTORE` på tabeller og triggers (`ownership_logs` og `card_items` har append-only/no-delete triggers):

**Fra Plain SQL (`backup.sql`):**
```bash
docker compose stop backend
docker compose exec -T db sh -c \
  'psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"' \
  < backup.sql
docker compose start backend
```

**Windows PowerShell (fra Plain SQL `backup.sql`):**
```powershell
docker compose stop backend
Get-Content -Raw backup.sql |
  docker compose exec -T db sh -c 'psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
docker compose start backend
```

**Fra Custom Format (`backup.dump`):**
```bash
docker compose stop backend
docker compose exec -T db sh -c \
  'pg_restore --clean --if-exists --no-owner -U "$POSTGRES_USER" -d "$POSTGRES_DB"' \
  < backup.dump
docker compose start backend
```

Verificér efter gendannelse, at backenden svarer `200 OK` på `GET http://localhost:8000/api/v1/health`.

---

## 5. Lokal Kortscanner (`scanner_adapter/`)

Kortgenkendelsespipelinen kører som en **selvstændig lokal HTTP-klientproces** på streamerens maskine. Det giver direkte adgang til USB-webcam uden Docker-passthrough og holder `HanClinto/CollectorVision` (**GNU AGPL-3.0**) strengt adskilt fra FastAPI-backenden på den anden side af REST-grænsen.

### 4-trins sæt-låst pipeline

1. **Aktiv pose & sætlås (`GET /api/v1/stream/state`):** Henter serverens aktive `inventar_id` og `active_set_code` (forudvalgt fra ordren, eller `"ALL"` for løskort).
2. **Kortisolering & blur-gate (`FR-007a`):** Udretter kortet til `252×352` og kasserer uskarpe billeder (`Laplacian-varians < 100.0`).
3. **Samlernummer-OCR & sæt-filtreret opslag (`FR-007b`):** Udtrækker kortnummer (`4/165` → `004`, `199/165` → `199`) og slår udelukkende op i aktivt sæt via `GET /api/v1/catalog/cards?set_code=...&card_number=...` (`0 %` kryds-sæt genoptryksfejl).
4. **Multi-frame bekræftelse (`N = 3`, `FR-007c`):** Registrerer først via `POST /api/v1/stream/cards` efter 3 ensartede skarpe frames. Ved OCR-fejl bruges sæt-begrænset visuel fallback (`cosine_similarity >= 0.85`) eller manuel fallback i browser-UI'et (`:8080`).

### Deterministisk simulering uden kamera (`--simulate`)

Kræver kun Python 3.12+ på værten, en kørende stack (`docker compose up -d`) og en valgt aktiv stream-pose (adapteren læser automatisk `ADMIN_EMAIL` og `ADMIN_PASSWORD` fra `.env` og logger ind):

```bash
# Gyldigt kort i aktivt sæt over 3 skarpe frames -> 201 Created
python3 scanner_adapter/collectorvision_adapter.py --simulate sv3pt5-199 --frames 3

# Samlernummer-OCR format med automatisk nul-padding ("4/165" -> "004")
python3 scanner_adapter/collectorvision_adapter.py --simulate 4/165 --frames 3

# Kryds-sæt afvisning (sv7-001 mod aktiv sætlås sv3pt5) -> 0 falske registreringer
python3 scanner_adapter/collectorvision_adapter.py --simulate sv7-001 --frames 3

# Blur-afvisning og enkeltstående frame (< 3 frames) -> 0 registreringer
python3 scanner_adapter/collectorvision_adapter.py --simulate sv3pt5-199 --blur
python3 scanner_adapter/collectorvision_adapter.py --simulate sv3pt5-199 --frames 1
```

### Live webcam-tilstand (`start_packmedos.bat` eller `--camera`)

Installer valgfrie CV/OCR-pakker i et separat lokalt virtuelt miljø på værten (aldrig i `backend/`-containeren):

```bash
python3 -m venv ~/.venvs/pmo-scanner
source ~/.venvs/pmo-scanner/bin/activate
pip install opencv-python numpy pillow rapidocr-onnxruntime onnxruntime
pip install "collectorvision @ git+https://github.com/HanClinto/CollectorVision.git"
```

**Anbefalet til daglig brug (Windows):** Dobbeltklik på `start_packmedos.bat` i projektroden (eller kør `python scanner_adapter/launcher.py`), vælg kamera og klik **Start scanner** (eller **▶ Start alt**).

**Alternativt via CLI:**

```bash
python3 scanner_adapter/collectorvision_adapter.py \
  --camera 0 \
  --preview-port 8090 \
  --base-url http://localhost:8000 \
  --required-frames 3 \
  --min-sharpness 100.0 \
  --min-visual-confidence 0.85
```

Se [scanner_adapter/README.md](scanner_adapter/README.md) for fuld dokumentation af CLI-flags, fejl-retry og licensgrænse.

---

## 6. Tests og kvalitetsverifikation

### Kør samlet `pytest`-suite (unit, integration og OpenAPI-kontrakt)

```bash
docker compose exec backend pytest -v
```

Testsuiten dækker:
- **Unit-tests (`backend/tests/unit/`):** GDPR-navneminimering, AST-verifikation af 3-lags imports og ren stdlib-`domain/`, deterministisk `Decimal` bulk/hit-grænse, 30-min. priscache-TTL, plukliste-gruppering og 4-trins `scanner_adapter`-pipeline.
- **API/DB-integrationstests (`backend/tests/integration/`):** Alle 9 User Stories (`US1`–`US9`) inkl. fail-closed `401`/`403`, PostgreSQL append-only/no-delete triggers, idempotent Shopify-sync + `502`-fejlhåndtering, sæt-låst live-registrering, `FR-010`-kortrettelse, `FR-014`-annullering, automatisk `EMPTY`-pose samt ACID-rollback ved midtvejsfejl.
- **OpenAPI-kontrakttest (`backend/tests/contract/test_openapi_sync.py`):** Verificerer 1:1 paritet mellem `spec/swagger.json` og FastAPI's genererede OpenAPI-skema (ruter, HTTP-metoder, statuskoder, parametre, Bearer-sikkerhed og `ErrorResponse`-skemaer).

### Manuel 3-lags import-verifikation

```bash
grep -rn "presentation\|application\|persistence\|fastapi\|pydantic\|psycopg" backend/src/vault/domain/ || echo "OK: domain er rent Python stdlib"
grep -rn "persistence" backend/src/vault/presentation/ || echo "OK: ingen genvej fra presentation til persistence"
grep -rn "presentation\|application" backend/src/vault/persistence/ || echo "OK: ingen opadgående imports fra persistence"
```

### Yderligere dokumentation

- **End-to-end valideringsguide:** [specs/001-digital-card-vault/quickstart.md](specs/001-digital-card-vault/quickstart.md)
- **Arkitekturplan & datamodel:** [specs/001-digital-card-vault/plan.md](specs/001-digital-card-vault/plan.md) · [specs/001-digital-card-vault/data-model.md](specs/001-digital-card-vault/data-model.md)
- **OpenAPI-kontrakt:** [spec/swagger.json](spec/swagger.json) (live Swagger UI på `http://localhost:8081`)
