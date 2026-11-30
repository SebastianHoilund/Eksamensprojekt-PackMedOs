# Quickstart & Valideringsguide: Pack Med Os – Digitalt Kortlager (MVP)

**Feature**: `001-digital-card-vault` | **Dato**: 2026-11-30  
**Referencer**: [plan.md](./plan.md) · [data-model.md](./data-model.md) · [contracts/swagger.json](./contracts/swagger.json) · [contracts/external-integrations.md](./contracts/external-integrations.md)

Denne guide beskriver, hvordan hele systemet startes lokalt med Docker Compose, og hvordan samtlige MVP-krav (`US-01`–`US-12` / `SC-001`–`SC-008`) valideres end-to-end efter implementering.

---

## 1. Forudsætninger og Miljøopsætning

- **Docker Desktop** (Docker Engine + `docker compose` v2)
- **Git** og HTTP-klient (`curl` eller **Insomnia**)
- *(Valgfri)* **Python 3.12** på host-maskinen, hvis den lokale scanner-adapter (`scanner_adapter/collectorvision_adapter.py`) køres fra terminalen

1. Opret din lokale `.env` fra skabelonen i projektroden (commit aldrig `.env`):
   ```bash
   cp .env.example .env
   ```
2. Udfyld stærke lokale værdier i `.env` for:
   - `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`
   - `JWT_SECRET` (fx `openssl rand -hex 32`) og `JWT_EXPIRE_MINUTES=480`
   - `ADMIN_EMAIL` og `ADMIN_PASSWORD` (seedet intern `ADMIN`-bruger til Jonas & Lars)
   - *(Valgfri)* `POKEMON_TCG_API_KEY` (hæver rate limit hos PokémonTCG.io til 20.000 kald/dag; uden nøgle virker lokal cache + seed stadig offline)
3. Verificér, at `.env` ikke er tracket af Git:
   ```bash
   git status
   ```

---

## 2. Opstart af Alle Services (`docker compose up --build`)

Start hele stakken med én kommando fra repository-roden:

```bash
docker compose up --build -d
```

Verificér at alle containere er `healthy` / `running`:

```bash
docker compose ps
```

| Service | Host-port | Formål |
|---|---|---|
| `frontend` | `http://localhost:8080` | Intern browser-UI til Stream og Lager (egnet ved siden af OBS) |
| `backend` | `http://localhost:8000` | FastAPI REST API (`/api/v1/health`) |
| `swagger-ui` | `http://localhost:8081` | Interaktiv OpenAPI-dokumentation (`spec/swagger.json`) |
| `shopify-mock` | `http://localhost:8001` | Simuleret Shopify-ordrekilde med syntetiske testordrer |
| `db` | *(kun internt Docker-netværk)* | PostgreSQL 16 med navngivet volume `postgres_data` |

---

## 3. Automatiserede Tests og Arkitekturverifikation

1. **Kør samlet `pytest`-suite (unit + PostgreSQL/API-integration + OpenAPI-kontrakt)**:
   ```bash
   docker compose exec backend pytest -v
   ```
   *Forventet resultat*: Alle unit-tests (ækvivalensklasser og grænseværdier), integrationstests (ACID-rollback, RBAC `401`/`403`, automatisk `EMPTY`-pose) og kontrakttests mod `spec/swagger.json` består uden advarsler eller skippede assertions.

2. **Verificér 3-lags afhængighedsreglen (kun nedadgående imports)**:
   ```bash
   grep -rn "presentation\|application\|persistence\|fastapi\|pydantic\|psycopg" backend/src/vault/domain/ || echo "OK: domain er rent Python stdlib"
   grep -rn "persistence" backend/src/vault/presentation/ || echo "OK: ingen shortcut fra presentation til persistence"
   grep -rn "presentation\|application" backend/src/vault/persistence/ || echo "OK: ingen opadgående imports fra persistence"
   ```

---

## 4. End-to-End Valideringsscenarier (US-01 til US-12)

### Scenarie 1: Autentificering & RBAC (`US-12` / `SC-007`)
1. Kald `GET http://localhost:8000/api/v1/orders` uden `Authorization`-header → **Forventet**: `401 Unauthorized`.
2. Log ind via `POST /api/v1/auth/tokens` med `ADMIN`-credentials fra `.env` → **Forventet**: `201 Created` med `access_token`.
3. Kald `POST /api/v1/bags` med et gyldigt `CUSTOMER`-token → **Forventet**: `403 Forbidden`.

### Scenarie 2: Idempotent Shopify-ordresynkronisering & GDPR (`US-01` / `SC-006`)
1. Udløs `POST /api/v1/orders/sync` med `ADMIN`-token → **Forventet**: `200 OK` med `synced_orders > 0`.
2. Kør `POST /api/v1/orders/sync` én gang til → **Forventet**: `synced_orders = 0` og `skipped_existing > 0` (ingen dubletter).
3. Kontrollér at kundens navn i svaret er dataminimeret til fornavn + efternavns forbogstav (fx `"Mads K."`, aldrig fuldt efternavn).
4. Aktivér fejltilstand på `shopify-mock` (`POST http://localhost:8001/__admin/fault` med `{"enabled": true}`) og kald `POST /api/v1/orders/sync` → **Forventet**: `502 Bad Gateway` med tydelig fejlbesked og uændret database. Slå fejltilstand fra igen bagefter.

### Scenarie 3: Poseoprettelse, Zebra QR-label & Aktiv Stream-pose (`US-02`, `US-05` / `NFR-01`)
1. Opret en pose via `POST /api/v1/bags` for en synkroniseret ordre → **Forventet**: `201 Created` med strengt fortløbende `inventar_id` og `status: "ACTIVE"`.
2. Åbn `GET /api/v1/bags/{inventar_id}/label` (eller klik *Print Label* i UI `:8080`) → **Forventet**: Inline SVG QR-kode + læsbart `InventarID` og `OriginalOrderID` formateret til `50,8 × 38,1 mm` uden `box_id`/`placering`-felt.
3. Vælg posen som aktiv via `PUT /api/v1/stream/active-bag` → **Forventet**: `200 OK`. Forsøg at vælge en anden pose uden at lukke den første → **Forventet**: `409 Conflict`.

### Scenarie 4: Live-kortregistrering & Manuel Fallback (`US-03`, `US-04` / `SC-001`, `SC-005`)
1. Kør den lokale scanner-adapter i simuleringstilstand mod den aktive pose:
   ```bash
   python3 scanner_adapter/collectorvision_adapter.py --bag-id <INVENTAR_ID> --simulate sv3pt5-199
   ```
   *Forventet*: `201 Created`, `is_hit: true` (over 10 kr.-grænsen), `status: "IN_VAULT"`, `OwnershipLog`-post af typen `INIT`, og svartid under 2 sekunder.
2. Test registrering af ukendt/offline kort via UI'ets manuelle fallback (`manual_card` payload til `POST /api/v1/bags/{inventar_id}/cards`) → **Forventet**: `201 Created` uden blokering af streamen.
3. Luk stream-posen via `DELETE /api/v1/stream/active-bag` → **Forventet**: `200 OK` (posen forbliver `ACTIVE` på lageret).

### Scenarie 5: Søgning (delt ejerskab) & Enkelt Lageroverblik (`US-06`, `US-07` / `SC-002`)
1. Søg via `GET /api/v1/bags/{inventar_id}` → **Forventet**: Viser `status`, `shopify_order_number` samt alle kort og deres individuelle ejere.
2. Søg via `GET /api/v1/cards?customer=Mads` → **Forventet**: Viser udelukkende kundens egne kort og tilhørende `inventar_id`.
3. Kald `GET /api/v1/vault/overview?older_than_days=60` → **Forventet**: Enkle tal og liste uden grafer og uden `EMPTY`-poser.

### Scenarie 6: Digitale Ejerskift i ACID-transaktioner (`US-08`, `US-11` / `SC-003`)
1. Gennemfør `DONATION` via `POST /api/v1/requests` → **Forventet**: `201 Created`, ejer bliver `SYSTEM_DONATION`, kortstatus forbliver `IN_VAULT`, og `OwnershipLog` får posten `DONATION`.
2. Gennemfør `BUYBACK` via `POST /api/v1/requests` (eller `POST /api/v1/trades`) → **Forventet**: Ejer bliver `SYSTEM_COMPANY`, kundens `store_credit` stiger med `+1`, og posen røres ikke.
3. Gennemfør `TRADE` mellem to kunder → **Forventet**: Opdateret ejer + `OwnershipLog` (`TRADE`) i én ACID-transaktion; forsøg på at bytte et låst/afsendt kort afvises med `409 Conflict`.

### Scenarie 7: Forsendelse, Plukliste & Automatisk `EMPTY` (`US-09` / `SC-004`)
1. Registrér `SHIPMENT` via `POST /api/v1/requests` på alle resterende kort i en pose → **Forventet**: Kortene får status `PENDING_SHIPMENT` og der oprettes en `Shipment`.
2. Hent `GET /api/v1/shipments/{shipment_id}/picklist` → **Forventet**: Grupperet efter `inventar_id` med `"Tag hele pose #<ID>"` ved hel pose (eller kortdetaljer + billede ved delpluk).
3. Bekræft afsendelse via `PATCH /api/v1/shipments/{shipment_id}` med `{"status": "SHIPPED"}` → **Forventet**: Kortene skifter til `SHIPPED`, og hvis sidste kort forlod posen, returneres posen i `emptied_bag_ids` med `status: "EMPTY"`.

### Scenarie 8: Kundeportefølje & Persistens ved Genstart (`US-10`, `US-12` / `SC-008`)
1. Kald `GET /api/v1/users/{user_id}/cards` med `ADMIN`-token (eller kundens eget token) → **Forventet**: Returnerer både `in_vault`-kort og `history` (`SHIPPED`) beriget med `CardCatalog` inkl. `cached_price`. Kald med en anden kundes token → **Forventet**: `403 Forbidden`.
2. Genstart alle containere og verificér at alle ordrer, poser, kort og `OwnershipLog`-rækker er bevaret:
   ```bash
   docker compose restart
   ```
