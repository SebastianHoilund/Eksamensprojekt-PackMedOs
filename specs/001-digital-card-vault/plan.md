# Implementation Plan: Pack Med Os – Digitalt Kortlager (MVP)

**Branch**: `001-digital-card-vault` | **Date**: 2026-12-01 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-digital-card-vault/spec.md` (inkl. `## Clarifications` fra `/speckit-clarify` og sæt-låst genkendelsespipeline, udledt af `eksamensarbejde/team/systemudvikling/kravliste.md` og `eksamensarbejde/team/systemudvikling/user_stories.md`)

## Summary

Byg Pack Med Os' interne digitale kortlager (MVP) efter **Vaulting-mønsteret**, hvor fysisk placering på lagerreolen er implicit ud fra et strengt fortløbende `inventar_id` på `inventory_bags` (uden `placering`- eller `box_id`-felt), mens ejerskab og livscyklusstatus lagres som **Single Source of Truth** på det enkelte fysiske kort (`card_items`) med uforanderlig append-only historik i `ownership_logs`.

Løsningen bygges som en lokalt kørende Docker Compose-applikation med en **Python 3.12+ 3-lags arkitektur + Ports & Adapters** (`presentation` → `application` → `domain` ← `persistence`), **FastAPI** med stateless JWT/RBAC (`ADMIN` og `CUSTOMER`) og synkroniseret OpenAPI 3.0.3-kontrakt (`contracts/swagger.json` → `spec/swagger.json` + Swagger UI), **PostgreSQL 16** med rå parametriseret SQL (`psycopg 3` / `psycopg_pool`, ingen ORM) samt global `system_settings`-tilstand (persisterede tærskler, aktiv stream-pose og aktiv sætlås). Et kompakt OBS-venligt internt browser-UI med 50,8 × 38,1 mm Zebra-labeludskrift (`segno` SVG QR) spiller sammen med en simuleret `shopify-mock`-container (inkl. sæt-udledning), 30-minutters pris-cache i `card_catalog` (PokémonTCG.io v2 Cardmarket-priser) samt en selvstændig lokal 4-trins sæt-låst kortgenkendelsespipeline i `scanner_adapter/` (`HanClinto/CollectorVision` AGPL-3.0 + OCR + multi-frame-bekræftelse) med fuld manuel fallback.

## Technical Context

**Language/Version**: Python 3.12 (`python:3.12-slim`) for backend, `shopify-mock` og `scanner_adapter`; Vanilla ES2022 HTML/CSS/JS til den interne browser-UI (uden frontend build-step)

**Primary Dependencies**: FastAPI, Uvicorn, Pydantic v2 (udelukkende som HTTP wire-DTO'er i `presentation/`), `psycopg[binary]` + `psycopg_pool` (rå parametriseret SQL, ingen ORM), `PyJWT`, `bcrypt`, `httpx`, `segno` (SVG QR-labels); i selvstændig lokal `scanner_adapter/`: `CollectorVision` (AGPL-3.0) + lokal OCR (`rapidocr-onnxruntime` / OpenCV)

**Storage**: PostgreSQL 16 (`postgres:16-alpine`) med navngivet Docker-volume (`postgres_data`), eksplicitte `with conn.transaction():` ACID-blokke, `SELECT ... FOR UPDATE`, singleton `system_settings` til global tilstand/grænser samt DB-triggere mod ændring/sletning af `ownership_logs` og sletning af `card_items`

**Testing**: `pytest` + `httpx` (`FastAPI TestClient`) — pure unit-tests (`domain/` og `application/` samt `scanner_adapter/pipeline.py` med ækvivalensklasser og grænseværdier), DB-støttede API-integrationstests, import-verifikation af 3-lags afhængigheder samt OpenAPI-kontrakttest mod `spec/swagger.json`

**Target Platform**: Lokal Docker Engine / Docker Compose (`docker compose up --build`) på macOS, Windows og Linux ved siden af OBS (`frontend :8080`, `backend :8000`, `swagger-ui :8081`, `shopify-mock :8001`, intern `db :5432`); ingen cloud-PaaS

**Project Type**: Containeriseret 3-lags webapplikation (`backend` REST API + statisk intern `frontend` + `db` + `swagger-ui` + `shopify-mock`) suppleret af en selvstændig lokal 4-trins `scanner_adapter` på streamerens maskine

**Performance Goals**: Målsætning om `< 2s` svartid ved live-kortregistrering samt pose- og kundesøgning (`NFR-07`, `SC-001`, `SC-002`); `< 500ms p95` lokal API-svartid ved varm 30-min. `card_catalog`-pris-cache (`QA-1`); `2.5s` HTTP-timeout mod ekstern priskilde med øjeblikkelig cache-/manuel fallback; `0 %` kryds-sæt genoptryksfejl ved aktiv sætlås (`SC-009`)

**Constraints**: Nul cloud-afhængighed; alle secrets strengt i `.env` (ignoreret i `.gitignore`); GDPR-dataminimering (`fornavn + efternavns forbogstav`, `twitch_name`, `email`); fail-closed JWT (`401`/`403`); deterministisk `Decimal`/heltals-forretningslogik (aldrig `float`); manuel fallback ved scanner-/pris-nedetid; `HanClinto/CollectorVision` (AGPL-3.0) isoleret på den anden side af en HTTP-procesgrænse; intet `box_id`/`placering`-felt på poser og ingen prisfelter på `card_items`

**Scale/Scope**: Lav-volumen hobbyvirksomhed (~17 pakker / ~170 kort på en travl stream-dag, 2 interne `ADMIN`-operatører Jonas & Lars, få hundrede kunder); dækker alle 9 prioriterede User Stories, 22+ funktionelle krav (`FR-001`–`FR-022` inkl. `FR-007a`–`FR-007c`) og 9 succeskriterier (`SC-001`–`SC-009`) i [spec.md](./spec.md); kundevendte UI'er, OBS-overlay og KPI-dashboards er uden for MVP-scope

## Constitution Check

*GATE: Evalueret før Phase 0 research og gen-evalueret efter Phase 1 design (`research.md`, `data-model.md`, `contracts/`, `quickstart.md`).*

| Princip / Gate | Krav i `constitution.md` (`v1.2.0`) | Hvordan designet opfylder gaten (Pre-Research & Post-Design) | Status |
|---|---|---|---|
| **I. Vaulting-mønster** | Logisk ejerskab på `CardItem`; strengt fortløbende `InventarID`; intet `placering`/`box_id`-felt på `InventoryBag` | `inventory_bags.inventar_id GENERATED ALWAYS AS IDENTITY`, ingen placeringskolonner; `current_owner_id` og `status` ligger på `card_items` | **PASS** |
| **II. Streamen kommer først** | Browser-UI ved siden af OBS; graceful degradation + manuel fallback hvis scanner/pris-API fejler | Kompakt 2-faners UI (`:8080`) med auto-sætlås, `2.5s` timeout + cache/manuel fallback (`manual_card` / `is_hit_override`), server-persisteret 1 aktiv stream-pose i `system_settings` | **PASS** |
| **III. Uforanderlig sporbarhed & ACID** | Append-only `OwnershipLog` i samme PostgreSQL ACID-transaktion; permanent sletningsbeskyttelse efter lukning af stream-pose (kun fejlscannede `IN_VAULT`-kort i aktiv stream-pose uden øvrig historik må slettes); systemkonti | `with conn.transaction():` + `SELECT ... FOR UPDATE`, DB-triggere blokerer `UPDATE`/`DELETE` på `ownership_logs` og `DELETE` på `card_items` for alle lukkede poser (tillader kun oprydning af fejlscannet `IN_VAULT`-kort + dets `INIT`-log mens `inventar_id = system_settings.active_bag_id`), faste konti `SYSTEM_COMPANY` & `SYSTEM_DONATION`, `FR-010`-rettelser rører ikke `ownership_logs` | **PASS** |
| **IV. 3-lags Python, Ports & Adapters & REST** | `presentation` → `application`/`domain` → `persistence`; stdlib-`domain`; OpenAPI (`/api/v1/...`) | Streng mappeopdeling under `backend/src/vault/`, `Protocol`-ports i `domain/ports.py`, `grep`-verificerede imports, OpenAPI 3.0.3 i `contracts/swagger.json` → `spec/swagger.json` | **PASS** |
| **V. Sikkerhed & Secrets** | Fail-closed JWT (`401`/`403`), inputvalidering, alle secrets i `.env` + `.env.example` | `PyJWT` (`HS256`) + `bcrypt`, `ADMIN` vs `CUSTOMER` RBAC, Pydantic-validering med ensartet `ErrorResponse`, `.env` i `.gitignore` | **PASS** |
| **VI. Dataminimering (GDPR)** | Kun `fornavn + efternavns forbogstav`, Twitch-navn, e-mail; kun syntetiske data | Domæneregel trunkerer efternavn før persistens (`Mads Kristensen` → `Mads K.`); `shopify-mock`, seed og tests bruger kun syntetiske data | **PASS** |
| **VII. Lokal Docker & Persistens** | `docker compose up --build`, Docker DNS mellem containere, `healthcheck` + retry, volume | 5 containere (`frontend`, `backend`, `db`, `shopify-mock`, `swagger-ui`), `pg_isready` healthcheck + startup-retry, volume `postgres_data`, ingen eksponeret DB-port | **PASS** |
| **VIII. Integration frem for ændring** | Rør ikke Shopify/`e-conomic`/`shaft`; klare Source of Truth-grænser | `shopify-mock` spejler Shopify read-only bag `OrderSourcePort`; kortlageret ejer udelukkende åbnede poser, kort, logisk ejerskab og forsendelsesstatus | **PASS** |
| **IX. Spec-drevet QA & Determinisme** | `Decimal`/heltal (aldrig `float`); 100 % deterministisk logik; alle AC'er dækket i `pytest` | `NUMERIC(10,2)` / `Decimal` til priser og bulk-grænse, heltal til `store_credit`, stokastisk CV/OCR isoleret i `scanner_adapter/` med sæt-lås + blur-gate + 3-frame-bekræftelse og server-validering; `pytest` dækker `SC-001`–`SC-009` | **PASS** |
| **Workflow & Prompt-log Gate** | Synkroniseret `spec/swagger.json`, verificerede imports og opdatering af `eksamensarbejde/team/prompt_log.md` | Kontrakt-test mod `spec/swagger.json`, `grep`-importtjek og fase-indlæg i `prompt_log.md` indgår i planen | **PASS** |

## Quality Attribute Scenarios (SWA Fokusområde 2)

1. **QA-1 — Performance og Præcision under Live-stream (Sæt-låst Pipeline)**:
   - *Source*: Streamer (`ADMIN`) eller lokal `scanner_adapter` → *Stimulus*: Sender `POST /api/v1/stream/cards` efter `N=3` ensartede aflæsninger under aktiv sætlås (`active_set_code = "sv3pt5"`) → *Environment*: Aktiv stream i lokal Docker Compose med varm 30-min. `card_catalog`-cache → *Artefact*: `scanner_adapter` + Backend API (`presentation` → `application` → `persistence`/PostgreSQL) → *Response*: Verificerer aktiv pose + sætlås, opretter `CardItem` (`IN_VAULT`), skriver `INIT` i `ownership_logs` og beregner `is_hit` → *Response Measure*: HTTP `201 Created` på `< 500 ms` p95 (`< 2,0 s` mål i `SC-001`) og `0 %` kryds-sæt genoptryksfejl (`SC-009`).
2. **QA-2 — Fejltolerance og Graceful Degradation**:
   - *Source*: Ekstern priskilde, OCR-motor eller kamera-scanner → *Stimulus*: Timeouts (`> 2,5 s`), HTTP `429`/`5xx`, uklare/uskarpe billeder eller offline kamera under live-åbning → *Environment*: Lokal Docker Compose under stream → *Artefact*: `scanner_adapter/pipeline.py`, `PokemonTcgPricingAdapter`, `StreamService` og browser-UI → *Response*: Uskarpe/ustabile billeder kasseres uden registrering; OCR-fejl falder tilbage til sæt-begrænset visuel matching eller hurtigt manuelt valg fra aktivt sæt; priskilde-fejl falder tilbage til cached pris eller manuel `is_hit_override` → *Response Measure*: Svar inden for `< 2,5 s`, `0` falske registreringer fra uskarpe billeder (`SC-009`) og `100 %` af pakkens kort kan registreres manuelt (`SC-005`).
3. **QA-3 — Dataintegritet, ACID-rollback og RBAC-sikkerhed**:
   - *Source*: Lageransvarlig (`ADMIN`), `CUSTOMER`-klient eller uautoriseret forespørger → *Stimulus*: Samtidig/modstridende anmodning, annullering af afsendt forsendelse eller kald uden gyldig `ADMIN`-JWT → *Environment*: Normal drift i lokal Docker Compose → *Artefact*: `dependencies.py` + `FulfillmentTradeService` + PostgreSQL (`SELECT ... FOR UPDATE`) → *Response*: Manglende/ugyldig JWT afvises med `401`, forkert rolle/fremmed kunde-ID med `403`, modstridende kortstatus med `409 Conflict`, og midlertidige DB-fejl ruller hele transaktionen tilbage → *Response Measure*: `100 %` overensstemmelse mellem `card_items.current_owner_id`, `store_credit` og `ownership_logs` (`0` halve opdateringer eller lækkede fremmede kort, `SC-003`, `SC-007`).

## Architecture & Request Walkthrough (SWA Fokusområde 3 & 4)

```mermaid
flowchart LR
    Scanner["Lokal 4-trins Scanner-klient<br/>(CollectorVision AGPL-3.0 + OCR<br/>scanner_adapter/)"]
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
    TCGData["PokemonTCG/pokemon-tcg-data<br/>(Upstream sæt- & kortkatalog)"]

    Scanner -- "1. GET /api/v1/stream/state<br/>2. GET /api/v1/catalog/cards?set_code=...<br/>3. POST /api/v1/stream/cards" --> Pres
    Browser -- "HTTP /api/v1/...<br/>(Bearer JWT)" --> Pres
    Browser -. "API-docs" .-> Swagger
    Pers -- "TCP / rå SQL" --> DB
    Pers -- "HTTP GET orders.json" --> Shopify
    Pers -- "HTTPS GET /v2/cards/{id}" --> TCG
    Pers -- "HTTPS GET sets/en.json & cards/en/{set}.json" --> TCGData
```

**Request-spor fra ende til anden (`Sæt-låst scanning ind i aktiv pose`):**
1. **Klient (`scanner_adapter/`)**: Henter serverens aktive pose og sætlås via `GET /api/v1/stream/state` (`active_bag_id = 734`, `active_set_code = "sv3pt5"`). Isolerer og udretter kort, frasorterer uskarpe billeder (`FR-007a`), aflæser samlernummer via OCR (`199`), slår kandidater op strengt filtreret via `GET /api/v1/catalog/cards?set_code=sv3pt5&card_number=199` (`FR-007b`), bekræfter over `N=3` ensartede frames (`FR-007c`) og sender `POST http://localhost:8000/api/v1/stream/cards` med `Authorization: Bearer <admin-jwt>` og `{"univ_kort_id": "sv3pt5-199", "enforce_set_lock": true}`.
2. **`presentation/` (`dependencies.py` + `routes/stream.py`)**: Validerer Bearer JWT (`401` hvis ugyldig/manglende) og `role == "ADMIN"` (`403` hvis `CUSTOMER`), validerer request-body via Pydantic (`422` ved fejl) og kalder `BagStreamService.register_in_active_stream_bag(...)`.
3. **`application/` (`bag_stream_service.py`)**: Læser `system_settings` (`active_bag_id`, `active_set_code`, `bulk_threshold_dkk`). Hvis `active_bag_id` er `NULL`, afvises med `409 Conflict`. Slår `sv3pt5-199` op i `catalog_card_repo`; hvis `active_set_code != "ALL"` og kortets `set_code != active_set_code`, afvises med `409 Conflict` (`SC-009`). Hvis `price_updated_at` mangler eller er > 30 min., kaldes `CardPricingPort` (`2.5s` timeout + cache-fallback).
4. **`domain/` (`rules.py`)**: Pure-Python-funktionen `classify_is_hit(cached_price, threshold)` beregner `True`/`False` deterministisk med `Decimal`.
5. **`persistence/` (`order_bag_repo.py` + `catalog_card_repo.py`)**: Inde i én PostgreSQL-transaktion (`with conn.transaction():`) låses pose `#734` (`SELECT ... FOR UPDATE`) for at verificere `status = 'ACTIVE'`, indsætter `card_items` (`IN_VAULT`) med ordrens kunde som `current_owner_id`, og indsætter `INIT`-rækken i `ownership_logs`.
6. **Svar op gennem lagene (`presentation/`)**: `BagStreamService` returnerer domæneresultatet opad; `routes/stream.py` returnerer `201 Created` (`unik_kort_id`, `inventar_id`, `is_hit`, `cached_price`, `card`).

## Project Structure

### Documentation (this feature)

```text
specs/001-digital-card-vault/
├── plan.md                              # Denne implementeringsplan (/speckit-plan)
├── research.md                          # Phase 0: Arkitektur-, sæt-låst pipeline-, licens-, pris-API- og QA-beslutninger
├── data-model.md                        # Phase 1: PostgreSQL-skema, indekser, triggere, system_settings og tilstandsmaskiner
├── quickstart.md                        # Phase 1: Docker-opstart, testkørsel og E2E-valideringsscenarier
├── contracts/
│   ├── swagger.json                     # Phase 1: Fuld OpenAPI 3.0.3 REST-kontrakt (/api/v1/...)
│   └── external-integrations.md         # Phase 1: Kontrakter for shopify-mock, PokémonTCG.io og 4-trins scanner-pipeline
├── checklists/
│   └── requirements.md                  # Spec-valideringstjekliste (16/16 bestået)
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
│       ├── config.py                    # Env-var loader (.env validation, fail-closed)
│       ├── presentation/                # Lag 1: FastAPI-routere, Pydantic wire-DTO'er, JWT/RBAC dependencies
│       │   ├── dependencies.py
│       │   ├── schemas.py
│       │   └── routes/
│       │       ├── auth.py
│       │       ├── orders.py
│       │       ├── bags.py
│       │       ├── stream.py            # /stream/state, /stream/active-bag, /stream/active-set, /stream/cards
│       │       ├── cards.py             # /bags/{id}/cards, PATCH/DELETE /cards/{id} (FR-010), /cards/{id}/history, /catalog/sets*, /catalog/cards
│       │       ├── requests_trades.py   # /requests, /requests/cancel (FR-014), /trades, /trade-proposals*
│       │       ├── shipments.py
│       │       ├── users.py
│       │       └── vault_settings.py
│       ├── application/                 # Lag 2a: Use-case-orkestrering & transaktionskoordination
│       │   ├── auth_service.py
│       │   ├── order_sync_service.py
│       │   ├── bag_stream_service.py
│       │   ├── search_overview_service.py
│       │   └── fulfillment_trade_service.py
│       ├── domain/                      # Lag 2b: Ren Python stdlib — entiteter, enums, ports & regler
│       │   ├── models.py
│       │   ├── rules.py                 # Bl.a. GDPR-minimering, sæt-udledning, Decimal bulk/hit, status-guards
│       │   ├── errors.py
│       │   └── ports.py
│       └── persistence/                 # Lag 3: Rå parametriseret SQL (psycopg) & eksterne HTTP-adaptere
│           ├── db.py                    # ConnectionPool, retry & transaktions-helper
│           ├── schema.sql               # Idempotent DDL, indekser, append-only triggere & seed-data
│           ├── catalog_sync.py          # Pokémon TCG katalog-sync & upstream sæt-/korthentning (pokemon-tcg-data)
│           ├── seed_demo.py             # Syntetisk demo-seed & fuldt 29-sæts sortiment
│           ├── data/
│           │   ├── card_sets.json       # Bundlet sæt-metadata fra sets/en.json
│           │   └── catalog_sets.json    # Bundlet offline kortkatalog til de 29 aktive sæt
│           ├── repositories/
│           │   ├── user_repo.py
│           │   ├── order_bag_repo.py
│           │   ├── catalog_card_repo.py
│           │   ├── shipment_repo.py
│           │   └── config_repo.py
│           └── adapters/
│               ├── shopify_adapter.py
│               ├── pricing_adapter.py
│               └── pokemon_tcg_catalog_adapter.py  # Implementerer CatalogSourcePort (T093)
└── tests/
    ├── conftest.py
    ├── unit/                            # Pure domain, service & scanner_adapter pipeline unit-tests
    ├── integration/                     # End-to-end FastAPI + PostgreSQL ACID/RBAC/state/set-lock-tests
    └── contract/                        # Verificerer at spec/swagger.json matcher FastAPI-routes

frontend/
├── Dockerfile                           # nginx:alpine statisk server (:8080)
├── nginx.conf
└── public/
    ├── index.html                       # Kompakt Stream- & Lager-UI (auto-sætlås + manuel fallback + plukliste + Kort-sortiment)
    ├── styles.css                       # Inkl. @page 50.8mm x 38.1mm Zebra label print stylesheet
    ├── app.js                           # Kalder http://localhost:8000/api/v1/... med sessionStorage JWT
    ├── shop.html                        # Lokal dev/demo-testharness til US7/US8-endpoints og shopify-mock (ikke produktions-UI)
    ├── shop.css
    └── shop.js

services/
└── shopify_mock/
    ├── Dockerfile
    └── app.py                           # Simuleret Shopify Admin REST API + /__admin/fault + /__admin/orders

scanner_adapter/
├── README.md                            # CollectorVision (AGPL-3.0) setup, OCR & procesgrænse-dokumentation
├── pipeline.py                          # Ren 4-trins pipeline-logik (blur gate, OCR set-lookup, N-frame buffer, set-fallback)
├── preview_server.py                    # Ren Python stdlib lokal MJPEG-preview-server (--preview-port 8090)
└── collectorvision_adapter.py           # Selvstændig HTTP-klient + CollectorVision/webcam + --simulate CLI-mode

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

Ingen overtrædelser af `constitution.md` (`v1.2.0`) kræver begrundelse. De to hjælpekomponenter uden for `backend/` (`services/shopify_mock/` og `scanner_adapter/`) er direkte begrundet i funktionelle krav (`FR-001`, `FR-007a`–`FR-007c`), isolering af eksterne systemer (`Princip IV` & `VII`) samt AGPL-3.0-licensgrænsen for `HanClinto/CollectorVision`.

---

## Phase 13 Refinement Plan (Product Walkthrough 2026-12-03)

På baggrund af fuld manuel gennemgang af MVP'en tilføjes en målrettet **Phase 13** (uden at bryde eksisterende 3-lags arkitektur, AGPL-3.0-grænse eller eksisterende tests):

1. **Datamodel & Backend-udvidelser (`order_items`, pose-sæt, energikort & opslags-endpoints)**:
   - Idempotent DDL-udvidelse i `schema.sql`: ny tabel `order_items` (`order_item_id`, `order_id`, `product_title`, `set_code`, `pack_count`) samt `set_code` og `order_item_id` på `inventory_bags` (fortsat nul placeringsfelter).
   - Udvidet katalog-seed (`schema.sql` / `seed_demo.py`): 15–30 repræsentative kort med rigtige `images.pokemontcg.io`-billeder på tværs af flere sæt (`sv3pt5`, `sv7`, `sv8`, `sv6`, `sv4pt5`) samt de 9 basis-energikort (`set_code = 'ENERGY'`).
   - Domæneregel i `domain/rules.py`: `enforce_set_lock` tillader altid `ENERGY`-kort uanset aktiv sætlås; `activate_stream_bag` bruger `COALESCE(bag.set_code, order.set_code, 'ALL')`.
   - Nye/udvidede API-endpoints (spejlet 1:1 i `contracts/swagger.json` og `spec/swagger.json`):
     - `OrderResponse` inkluderer `items: list[OrderItemSummary]`; `BagCreateRequest` understøtter valgfri `order_item_id` og `set_code`; `BagSummary` inkluderer `set_code` og `order_item_id`.
     - `BagDetailResponse` (`GET /api/v1/bags/{inventar_id}`) inkluderer `original_owner: UserSummary` (fra `orders.user_id`).
     - `GET /api/v1/cards/{unik_kort_id}/history` (ADMIN): returnerer fuld append-only `OwnershipLog`-historik med bruger- og referenceoplysninger.
     - `GET /api/v1/users` (ADMIN, valgfri `?q=` og `?role=CUSTOMER`): søgbar kundeliste til det redesignede anmodnings-UI.
2. **Scanner Live Preview (`scanner_adapter/` — AGPL-3.0-bevaret)**:
   - Valgfri lokal MJPEG-preview-server i `scanner_adapter/collectorvision_adapter.py` (fx `--preview-port 8090` → `http://localhost:8090/stream.mjpg` + `/status` med CORS) som streamer kamerabillede + detektions-/streak-overlay direkte til browseren. `backend/` forbliver 100 % fri for scanner/CV-imports.
   - Trin-for-trin host-opsætningsguide i `manual_test_guide.md` til lokal webcam-kørsel mod Docker Compose-stakken.
3. **Frontend UX Rework (`frontend/public/`)**:
   - **US2 (blød pose-advarsel)**: Når en ordre allerede har `bags.length >= order.pack_count`, vises bekræftelsesadvarsel før oprettelse af en ekstra "custom" pose.
   - **US3 (forenklet "Start stream"-workflow)**: Ordrekø + **"Start stream"**-knap → dedikeret Stream-visning: vælg ordre → vælg uåbnet pakke/sæt → auto-opret & aktivér pose (med 1-kliks label) → visuelt kort-grid med billeder for sættet + fast Energikort-bjælke + live MJPEG kamera-preview (med pæn offline-tilstand) → **"Luk pose"** → næste pakke i ordren → næste ordre.
   - **US6 (fuld oversigt + original ejer + korthistorik)**: Default oversigtstabeller for **Alle poser** og **Alle kort** på `Lager`, `original_owner` i pose-headeren, og klikbar korthistorik-modal (`OwnershipLog`).
   - **US8 & US9 (redesign af anmodninger + plukliste-popup)**: Samlet header + type-dropdown (`Forsendelse`, `Donation`, `Frigiv låst kort`), søgbar kundedropdown, dynamisk valg af kundens poser/kort (nul manuel UUID-indtastning), samt plukliste konverteret til en tydelig popup-modal.

## Phase 14 Refinement Note (Live-Scanning & Zebra QR Label 2026-12-04)

1. **Hård sletning af fejl-/dobbeltscannede kort under aktiv stream-pose (`FR-010`, `DELETE /api/v1/cards/{unik_kort_id}`)**:
   - PostgreSQL-triggerne `prevent_card_item_delete` og `prevent_ownership_log_mutation` tillader nu kun permanent sletning af et `IN_VAULT`-kort og dets oprindelige `INIT`-log, mens kortets pose stadig er aktiv på streamen (`system_settings.active_bag_id`) og kortet ingen efterfølgende ejerskabshændelser har. Så snart posen lukkes (`DELETE /api/v1/stream/active-bag`), er både kort og historik permanent uforanderlige i databasen.
   - I frontendens live-feed (`Ret`-panelet) er tilføjet knappen **Slet kort** med bekræftelsesdialog.
2. **Zebra QR-label standalone SVG & 1-sides print (`US2`)**:
   - `build_qr_svg()` genererer nu SVG med eksplicit `xmlns="http://www.w3.org/2000/svg"`, faste grunddimensioner og `viewBox`, så `<img src="data:image/svg+xml,...">` altid viser QR-koden korrekt i både browser-modal og `50,8 × 38,1 mm` print-preview.
   - `@media print` skjuler resten af DOM'en med `display: none` (i stedet for `visibility: hidden` + `position: fixed`), så **Print label** altid kun udskriver præcis **1 side** uanset størrelsen på kort-gridet i baggrunden.
3. **Ordrekø vs. Ordrehistorik, `▶ Start kø` & søgbar kundedropdown (`US1`, `US3`, `US4`)**:
   - Knappen i ordrekøen er omdøbt til **▶ Start kø**.
   - Færdigåbnede ordrer (`remaining === 0`) flyttes automatisk ned i en separat **Ordrehistorik**-sektion, sorteret nyeste først og grupperet efter systemdatoen hvor pakkerne blev åbnet på stream (`bags.created_at`).
   - Under **Lager → Søg pose eller kunde** bruges nu samme søgbare kundedropdown (`GET /api/v1/users?role=CUSTOMER&q=...` med kunde-chip + tastaturnavigation) som under **Forsendelser og donationer**.
4. **Lav-latens webcam-preview (`scanner_adapter/`)**:
   - Kameracapture og MJPEG-preview (`preview_server.py`) kører i en separat baggrundstråd ved 30–60 FPS uafhængigt af OCR/CollectorVision-pipelinen, med `grace_frames`-tolerance over for kortvarige slørede frames under live-scanning.

## Phase 15 / Revisions 2 Note (Catalog Assortment, Persisted Trade Proposals, Dev Harness & Full-Art OCR 2026-12-07–08)

1. **Dynamisk `card_sets`-katalog, sortimentsstyring og upstream sæt-import (`T088`–`T090`, `T092`–`T093`, `FR-023`)**:
   - Ny tabel `card_sets` (`set_code`, `name`, `series`, `printed_total`, `is_active`) seedes med PackMedOs' 29 aktive booster-sæt (`is_active = TRUE`, inkl. `me6` Delta Reign) via `catalog_sync.py` og `data/card_sets.json`/`catalog_sets.json`, mens inaktive sæt (fx `sv4pt5`) bevares i PostgreSQL med `is_active = FALSE`.
   - Ny domæneport `CatalogSourcePort` (`domain/ports.py`) implementeret af `PokemonTcgCatalogAdapter` (`persistence/adapters/pokemon_tcg_catalog_adapter.py`) mod `PokemonTCG/pokemon-tcg-data`.
   - Nye `ADMIN`-endpoints (spejlet 1:1 i `contracts/swagger.json` og `spec/swagger.json`): `GET /api/v1/catalog/sets?active_only=...`, `PATCH /api/v1/catalog/sets/{set_code}`, `GET /api/v1/catalog/sets/upstream`, `POST /api/v1/catalog/sets/import`.
   - Alle hardkodede sæt- og kortlister er fjernet fra `frontend/public/`; **"Kort-sortiment"** i `Lager` giver modal til aktivering/deaktivering af sæt samt **"Søg efter nye sæt"** med import pr. sæt eller samlet.
2. **Persisterede bytteforslag i PostgreSQL (`T091`, `FR-018`)**:
   - Nye tabeller `trade_proposals` og `trade_proposal_offers` med `ADMIN`-endpoints `GET /api/v1/trade-proposals`, `POST /api/v1/trade-proposals`, `POST /api/v1/trade-proposals/{id}/accept` og `POST /api/v1/trade-proposals/{id}/cancel` (erstatter tidligere `localStorage`-tilstand).
3. **Lokal dev/demo-testharness (`frontend/public/shop.{html,css,js}` & `POST /__admin/orders`)**:
   - `frontend/public/shop.html` er tilføjet som et lokalt test- og demoværktøj (kører på `ADMIN`-JWT) til at afprøve kundeportefølje (`US7`), digitale bytteforslag/buyback (`US8`) og ny ordreoprettelse i `shopify-mock` (`POST /__admin/orders`). Produktionsklare kundevendte UI'er forbliver uden for MVP-scope.
4. **Forbedret OCR-præcision på full-art/ex-kort (`scanner_adapter/`, 2026-12-08)**:
   - Kameraet åbnes i `1920x1080` (`--camera-resolution`), og OCR kører på en højopløst udretning (op til 3× `252×352`) med flertrins-forbehandling (rå, max-kanal, sort tekst med hvid kontur til full-art/ex-kort, og lys tekst på mørk baggrund) samt valgfrit fejlfindingsflag `--ocr-debug-dir`.
