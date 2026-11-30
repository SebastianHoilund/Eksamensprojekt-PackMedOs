# Implementation Plan: Pack Med Os – Digitalt Kortlager (MVP)

**Branch**: `001-digital-card-vault` | **Date**: 2026-11-30 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-digital-card-vault/spec.md` (udledt af `eksamensarbejde/team/systemudvikling/kravliste.md` og `eksamensarbejde/team/systemudvikling/user_stories.md`)

## Summary

Byg Pack Med Os' interne digitale kortlager (MVP) efter **Vaulting-mønsteret**, hvor fysisk placering på lagerreolen er implicit ud fra et strengt fortløbende `inventar_id` på `inventory_bags` (uden `placering`- eller `box_id`-felt), mens ejerskab og livscyklusstatus lagres som **Single Source of Truth** på det enkelte fysiske kort (`card_items`) med uforanderlig append-only historik i `ownership_logs`.

Løsningen bygges som en lokalt kørende Docker Compose-applikation med en **Python 3.12+ 3-lags arkitektur + Ports & Adapters** (`presentation` → `application` → `domain` ← `persistence`), **FastAPI** med stateless JWT/RBAC (`ADMIN` og `CUSTOMER`) og synkroniseret OpenAPI 3.0.3-kontrakt (`contracts/swagger.json` / `spec/swagger.json` + Swagger UI), **PostgreSQL 16** med rå parametriseret SQL (`psycopg 3` / `psycopg_pool`, ingen ORM), et kompakt OBS-venligt internt browser-UI med 50,8 × 38,1 mm Zebra-labeludskrift (`segno` SVG QR), en simuleret `shopify-mock`-container, kortlevet pris-cache i `card_catalog` (30 min. TTL via PokémonTCG.io v2 Cardmarket-priser) samt en selvstændig lokal `CollectorVision`-adapter (`scanner_adapter/collectorvision_adapter.py`) med fuld manuel fallback.

## Technical Context

**Language/Version**: Python 3.12 (`python:3.12-slim`) for backend, `shopify-mock` og `scanner_adapter`; Vanilla ES2022 HTML/CSS/JS til den interne browser-UI (uden frontend build-step)

**Primary Dependencies**: FastAPI, Uvicorn, Pydantic v2 (udelukkende som HTTP wire-DTO'er i `presentation/`), `psycopg[binary]` + `psycopg_pool` (rå parametriseret SQL, ingen ORM), `PyJWT`, `bcrypt`, `httpx`, `segno` (SVG QR-labels)

**Storage**: PostgreSQL 16 (`postgres:16-alpine`) med navngivet Docker-volume (`postgres_data`), eksplicitte `with conn.transaction():` ACID-blokke, `SELECT ... FOR UPDATE`, partial unique index for maks. 1 aktiv stream-pose og append-only trigger på `ownership_logs`

**Testing**: `pytest` + `httpx` (`FastAPI TestClient`) — pure unit-tests (`domain/` og `application/` med ækvivalensklasser og grænseværdier), DB-støttede API-integrationstests, import-verifikation af 3-lags afhængigheder samt OpenAPI-kontrakttest mod `spec/swagger.json`

**Target Platform**: Lokal Docker Engine / Docker Compose (`docker compose up --build`) på macOS, Windows og Linux ved siden af OBS (`frontend :8080`, `backend :8000`, `swagger-ui :8081`, `shopify-mock :8001`, intern `db :5432`); ingen cloud-PaaS

**Project Type**: Containeriseret 3-lags webapplikation (`backend` REST API + statisk intern `frontend` + `db` + `swagger-ui` + `shopify-mock`) suppleret af en selvstændig lokal `scanner_adapter` på streamerens maskine

**Performance Goals**: Målsætning om `< 2s` svartid ved live-kortregistrering samt pose- og kundesøgning (`NFR-07`, `SC-001`, `SC-002`); `< 500ms p95` lokal API-svartid ved varm 30-min. `card_catalog`-pris-cache (`QA-1`); `2.5s` HTTP-timeout mod ekstern priskilde med øjeblikkelig cache-/manuel fallback

**Constraints**: Nul cloud-afhængighed; alle secrets strengt i `.env` (ignoreret i `.gitignore`); GDPR-dataminimering (`fornavn + efternavns forbogstav`, `twitch_name`, `email`); deterministisk `Decimal`/heltals-forretningslogik (aldrig `float`); manuel fallback ved scanner-/pris-nedetid; `HanClinto/CollectorVision` (AGPL-3.0) isoleret på den anden side af en HTTP-procesgrænse; intet `box_id`/`placering`-felt på poser og ingen prisfelter på `card_items`

**Scale/Scope**: Lav-volumen hobbyvirksomhed (~17 pakker / ~170 kort på en travl stream-dag, 2 interne `ADMIN`-operatører Jonas & Lars, få hundrede kunder); dækker 9 prioriterede User Stories (`US-01`–`US-12` konsolideret i [spec.md](./spec.md)), 22 funktionelle krav (`FR-001`–`FR-022`) og 19 API-endpoints under `/api/v1/`; kundevendte UI'er, OBS-overlay og KPI-dashboards er uden for MVP-scope

## Constitution Check

*GATE: Evalueret før Phase 0 research og gen-evalueret efter Phase 1 design (`research.md`, `data-model.md`, `contracts/`, `quickstart.md`).*

| Princip / Gate | Krav i `constitution.md` (`v1.1.0`) | Hvordan designet opfylder gaten (Pre-Research & Post-Design) | Status |
|---|---|---|---|
| **I. Vaulting-mønster** | Logisk ejerskab på `CardItem`; strengt fortløbende `InventarID`; intet `placering`/`box_id`-felt på `InventoryBag` | `inventory_bags.inventar_id GENERATED ALWAYS AS IDENTITY`, ingen placeringskolonner; `current_owner_id` og `status` ligger på `card_items` | **PASS** |
| **II. Streamen kommer først** | Browser-UI ved siden af OBS; graceful degradation + manuel fallback hvis scanner/pris-API fejler | Kompakt 2-faners UI (`:8080`), `2.5s` timeout + cache/manuel fallback (`manual_card` / `is_hit_override`) på `POST /api/v1/bags/{inventar_id}/cards`, partielt indeks for 1 aktiv stream-pose | **PASS** |
| **III. Uforanderlig sporbarhed & ACID** | Append-only `OwnershipLog` i samme PostgreSQL ACID-transaktion; ingen sletning; systemkonti | `with conn.transaction():` + `SELECT ... FOR UPDATE`, DB-triggere blokerer `UPDATE`/`DELETE` på `ownership_logs` og `DELETE` på `card_items`, faste konti `SYSTEM_COMPANY` & `SYSTEM_DONATION` | **PASS** |
| **IV. 3-lags Python, Ports & Adapters & REST** | `presentation` → `application`/`domain` → `persistence`; stdlib-`domain`; OpenAPI (`/api/v1/...`) | Streng mappeopdeling under `backend/src/vault/`, `Protocol`-ports i `domain/ports.py`, `grep`-verificerede imports, OpenAPI 3.0.3 i `contracts/swagger.json` → `spec/swagger.json` | **PASS** |
| **V. Sikkerhed & Secrets** | Fail-closed JWT (`401`/`403`), inputvalidering, alle secrets i `.env` + `.env.example` | `PyJWT` (`HS256`) + `bcrypt`, `ADMIN` vs `CUSTOMER` RBAC, Pydantic-validering med ensartet `ErrorResponse`, `.env` i `.gitignore` | **PASS** |
| **VI. Dataminimering (GDPR)** | Kun `fornavn + efternavns forbogstav`, Twitch-navn, e-mail; kun syntetiske data | Domæneregel trunkerer efternavn før persistens (`Mads Kristensen` → `Mads K.`); `shopify-mock`, seed og tests bruger kun syntetiske data | **PASS** |
| **VII. Lokal Docker & Persistens** | `docker compose up --build`, Docker DNS mellem containere, `healthcheck` + retry, volume | 5 containere (`frontend`, `backend`, `db`, `shopify-mock`, `swagger-ui`), `pg_isready` healthcheck + startup-retry, volume `postgres_data`, ingen eksponeret DB-port | **PASS** |
| **VIII. Integration frem for ændring** | Rør ikke Shopify/`e-conomic`/`shaft`; klare Source of Truth-grænser | `shopify-mock` spejler Shopify read-only bag `OrderSourcePort`; kortlageret ejer udelukkende åbnede poser, kort, logisk ejerskab og forsendelsesstatus | **PASS** |
| **IX. Spec-drevet QA & Determinisme** | `Decimal`/heltal (aldrig `float`); 100 % deterministisk logik; alle AC'er dækket i `pytest` | `NUMERIC(10,2)` / `Decimal` til priser og bulk-grænse, heltal til `store_credit`, `CollectorVision` isoleret i `scanner_adapter/`; `pytest`-suite dækker alle `SC-001`–`SC-008` | **PASS** |
| **Workflow & Prompt-log Gate** | Synkroniseret `spec/swagger.json`, verificerede imports og opdatering af `eksamensarbejde/team/prompt_log.md` | Kontrakt-test mod `spec/swagger.json`, `grep`-importtjek og fase-indlæg i `prompt_log.md` indgår i planen | **PASS** |

## Quality Attribute Scenarios (SWA Fokusområde 2)

1. **QA-1 — Performance og Brugbarhed under Live-stream**:
   - *Source*: Streamer (`ADMIN`) eller lokal `scanner_adapter` → *Stimulus*: Sender `POST /api/v1/bags/{inventar_id}/cards` ved kortscanning → *Environment*: Aktiv stream i lokal Docker Compose med varm 30-min. `card_catalog`-cache → *Artefact*: Backend API (`presentation` → `application` → `persistence`/PostgreSQL) → *Response*: Opretter `CardItem` (`IN_VAULT`), skriver `INIT` i `ownership_logs` og beregner `is_hit` → *Response Measure*: HTTP `201 Created` på `< 500 ms` p95 (godt under målsætningen på `< 2,0 s` i `SC-001`).
2. **QA-2 — Fejltolerance og Graceful Degradation**:
   - *Source*: Ekstern priskilde eller kamera-scanner → *Stimulus*: Timeouts (`> 2,5 s`), HTTP `429`/`5xx` eller offline kamera under aktiv stream → *Environment*: Lokal Docker Compose under live-åbning → *Artefact*: `PokemonTcgPricingAdapter` + `StreamService` + browser-UI → *Response*: Systemet falder tilbage til senest cachede pris eller tillader manuel registrering (`manual_card` / `is_hit_override`) uden at kaste uhåndterede fejl → *Response Measure*: Svar inden for `< 2,5 s` og `100 %` af pakkens kort kan registreres uden datatab (`SC-005`).
3. **QA-3 — Dataintegritet, ACID-rollback og RBAC-sikkerhed**:
   - *Source*: Lageransvarlig (`ADMIN`), `CUSTOMER`-klient eller uautoriseret forespørger → *Stimulus*: Samtidig/modstridende anmodning på samme kort eller kald uden gyldig `ADMIN`-JWT → *Environment*: Normal drift i lokal Docker Compose → *Artefact*: `dependencies.py` + `FulfillmentTradeService` + PostgreSQL (`SELECT ... FOR UPDATE`) → *Response*: Manglende/ugyldig JWT afvises med `401`, forkert rolle/fremmed kunde-ID med `403`, modstridende kortstatus med `409 Conflict`, og midlertidige DB-fejl ruller hele transaktionen tilbage → *Response Measure*: `100 %` overensstemmelse mellem `card_items.current_owner_id`, `store_credit` og `ownership_logs` (`0` halve opdateringer eller lækkede fremmede kort, `SC-003`, `SC-007`).

## Architecture & Request Walkthrough (SWA Fokusområde 3 & 4)

```mermaid
flowchart LR
    Scanner["Lokal Scanner-klient<br/>(CollectorVision AGPL-3.0<br/>scanner_adapter/)"]
    Browser["Intern Browser-UI<br/>(frontend :8080<br/>ved siden af OBS)"]
    Swagger["Swagger UI<br/>(:8081 / spec/swagger.json)"]

    subgraph Backend["backend :8000 (Python 3.12 + FastAPI)"]
        direction TB
        Pres["presentation/<br/>Routers, Pydantic DTOs, JWT/RBAC"]
        App["application/<br/>Use-Case Services & ACID-orkestrering"]
        Dom["domain/<br/>Ren stdlib: Modeller, Regler & Ports"]
        Pers["persistence/<br/>psycopg3 rå SQL-repos & HTTP-adaptere"]
        Pres --> App
        App --> Dom
        Pres -.->|"kun domænefejl/-typer"| Dom
        Pers -->|"implementerer Ports"| Dom
    end

    DB[("PostgreSQL 16<br/>(db:5432 + volume postgres_data)")]
    Shopify["shopify-mock<br/>(:8001 / Admin REST JSON)"]
    TCG["PokémonTCG.io API v2<br/>(Cardmarket EUR-priser)"]

    Scanner -- "HTTP POST /api/v1/bags/{id}/cards<br/>(Bearer JWT)" --> Pres
    Browser -- "HTTP /api/v1/...<br/>(Bearer JWT)" --> Pres
    Browser -. "API-docs" .-> Swagger
    Pers -- "TCP / rå SQL" --> DB
    Pers -- "HTTP GET orders.json" --> Shopify
    Pers -- "HTTPS GET /v2/cards/{id}" --> TCG
```

**Request-spor fra ende til anden (`Streamer registrerer scannet kort`):**
1. **Klient (`scanner_adapter` eller `frontend`)**: Sender `POST http://localhost:8000/api/v1/bags/734/cards` med `Authorization: Bearer <admin-jwt>` og `{"univ_kort_id": "sv3pt5-199"}`.
2. **`presentation/` (`dependencies.py` + `routes/cards.py`)**: Validerer Bearer JWT (`401` hvis ugyldig/manglende) og `role == "ADMIN"` (`403` hvis `CUSTOMER`), validerer request-body via Pydantic (`422` ved fejl) og kalder `BagStreamService.register_card(...)`.
3. **`application/` (`bag_stream_service.py`)**: Slår `sv3pt5-199` op i `catalog_card_repo`; hvis `price_updated_at` mangler eller er ældre end 30 min., kaldes `CardPricingPort` (`PokemonTcgPricingAdapter` med `2.5s` timeout og fallback til eksisterende cache ved netværksfejl). Derefter kaldes domænereglen med aktuell `bulk_threshold_dkk`.
4. **`domain/` (`rules.py`)**: Pure-Python-funktionen `classify_is_hit(cached_price, threshold)` beregner `True`/`False` deterministisk med `Decimal`.
5. **`persistence/` (`order_bag_repo.py` + `catalog_card_repo.py`)**: Inde i én PostgreSQL-transaktion (`with conn.transaction():`) låses pose `#734` (`SELECT ... FOR UPDATE`) for at verificere `status = 'ACTIVE'` og `is_stream_active = TRUE` (ellers `409 Conflict`), indsætter den nye `card_items`-række (`IN_VAULT`) med ordrens kunde som `current_owner_id`, og skriver samtidig `INIT`-rækken i `ownership_logs`.
6. **Svar op gennem lagene (`presentation/`)**: `BagStreamService` returnerer domæneresultatet opad; `routes/cards.py` mapper til `RegisteredCardResponse` og returnerer `201 Created` (`unik_kort_id`, `is_hit`, `cached_price`, `card`).

## Project Structure

### Documentation (this feature)

```text
specs/001-digital-card-vault/
├── plan.md                              # Denne implementeringsplan (/speckit-plan)
├── research.md                          # Phase 0: Arkitektur-, licens-, pris-API- og QA-beslutninger
├── data-model.md                        # Phase 1: PostgreSQL-skema, indekser, triggere og tilstandsmaskiner
├── quickstart.md                        # Phase 1: Docker-opstart, testkørsel og E2E-valideringsscenarier
├── contracts/
│   ├── swagger.json                     # Phase 1: Fuld OpenAPI 3.0.3 REST-kontrakt (/api/v1/...)
│   └── external-integrations.md         # Phase 1: Kontrakter for shopify-mock, PokémonTCG.io og CollectorVision
├── checklists/
│   └── requirements.md                  # Spec-valideringstjekliste
└── tasks.md                             # Phase 2 output (/speckit-tasks — IKKE oprettet af /speckit-plan)
```

### Source Code (repository root)

```text
backend/
├── Dockerfile
├── pyproject.toml
├── src/
│   └── vault/
│       ├── main.py                      # Composition Root (wires pool, schema/seed, repos, adapters, services, routers)
│       ├── config.py                    # Fail-closed indlæsning af miljøvariabler fra .env
│       ├── presentation/                # Lag 1: FastAPI-routere, Pydantic wire-DTO'er og JWT/RBAC dependencies
│       │   ├── dependencies.py
│       │   ├── schemas.py
│       │   └── routes/
│       │       ├── auth.py
│       │       ├── orders.py
│       │       ├── bags.py
│       │       ├── stream.py
│       │       ├── cards.py
│       │       ├── requests_trades.py
│       │       ├── shipments.py
│       │       ├── users.py
│       │       └── vault_settings.py
│       ├── application/                 # Lag 2a: Use-case-orkestrering & transaktionsgrænser
│       │   ├── auth_service.py
│       │   ├── order_sync_service.py
│       │   ├── bag_stream_service.py
│       │   ├── search_overview_service.py
│       │   └── fulfillment_trade_service.py
│       ├── domain/                      # Lag 2b: Ren Python stdlib — entiteter, enums, ports & regler
│       │   ├── models.py
│       │   ├── rules.py
│       │   ├── errors.py
│       │   └── ports.py
│       └── persistence/                 # Lag 3: Rå parametriseret SQL (psycopg) & eksterne HTTP-adaptere
│           ├── db.py                    # ConnectionPool, retry ved container-opstart & transaktions-helper
│           ├── schema.sql               # Idempotent DDL, indekser, append-only triggere & seed-data
│           ├── repositories/
│           │   ├── user_repo.py
│           │   ├── order_bag_repo.py
│           │   ├── catalog_card_repo.py
│           │   ├── shipment_repo.py
│           │   └── config_repo.py
│           └── adapters/
│               ├── shopify_adapter.py
│               └── pricing_adapter.py
└── tests/
    ├── conftest.py
    ├── unit/                            # Pure domain & service unit-tests (ækvivalensklasser & grænseværdier)
    ├── integration/                     # End-to-end FastAPI + PostgreSQL ACID/RBAC/state-tests
    └── contract/                        # Verificerer at spec/swagger.json matcher FastAPI-routes

frontend/
├── Dockerfile                           # nginx:alpine statisk server (:8080)
├── nginx.conf
└── public/
    ├── index.html                       # Kompakt 2-faners UI (Stream + Lager, OBS-venlig)
    ├── styles.css                       # Inkl. @media print / @page { size: 50.8mm 38.1mm; margin: 2mm; }
    └── app.js                           # Kalder http://localhost:8000/api/v1/... med sessionStorage JWT

services/
└── shopify_mock/
    ├── Dockerfile
    └── app.py                           # Simuleret Shopify Admin REST API + /__admin/fault-toggle

scanner_adapter/
├── README.md                            # CollectorVision (AGPL-3.0) setup & procesgrænse-dokumentation
└── collectorvision_adapter.py           # Selvstændig HTTP-bro + --simulate CLI-mode

spec/
└── swagger.json                         # 1:1 synkroniseret kopi af contracts/swagger.json til Swagger UI

docker-compose.yml                       # Services: frontend (:8080), backend (:8000), swagger-ui (:8081), shopify-mock (:8001), db
.env.example                             # Dokumenterede tomme miljøvariabler (secrets ude af Git)
```

**Structure Decision**: Valgt **containeriseret 3-lags webapplikation** (`backend/` + `frontend/` + `services/shopify_mock/` + `db` + `swagger-ui`) suppleret med et selvstændigt klientmellemled (`scanner_adapter/`). Strukturen afspejler SWA-kursets referencearkitektur (`08._layered_architecture/example-python` samt `12._openapi` og `20._security_architecture`) og opfylder alle 9 principper i `constitution.md`.

**Layer Import Verification Rules** (verificeres med `grep` og automatiseret test):
- `backend/src/vault/domain/` MÅ IKKE importere `presentation`, `application`, `persistence`, `fastapi`, `pydantic` eller `psycopg`.
- `backend/src/vault/presentation/` MÅ IKKE importere `persistence` (ingen genveje uden om `application`).
- `backend/src/vault/persistence/` MÅ IKKE importere `presentation` eller `application` (ingen opadgående afhængigheder).

## Complexity Tracking

Ingen overtrædelser af `constitution.md` (`v1.1.0`) kræver begrundelse. De to hjælpekomponenter uden for `backend/` (`services/shopify_mock/` og `scanner_adapter/`) er direkte begrundet i funktionelle krav (`FR-001`, `FR-007`), isolering af eksterne systemer (`Princip IV` & `VII`) samt AGPL-3.0-licensgrænsen for `HanClinto/CollectorVision`.
