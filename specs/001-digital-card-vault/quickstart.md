# Quickstart & Valideringsguide: Pack Med Os – Digitalt Kortlager (MVP)

**Feature**: `001-digital-card-vault` | **Dato**: 2026-12-01  
**Referencer**: [plan.md](./plan.md) · [data-model.md](./data-model.md) · [contracts/swagger.json](./contracts/swagger.json) · [contracts/external-integrations.md](./contracts/external-integrations.md)

Denne guide beskriver, hvordan hele systemet startes lokalt med Docker Compose, og hvordan samtlige MVP-krav (`US-01`–`US-12` / `SC-001`–`SC-009`) valideres end-to-end efter implementering.

---

## 1. Forudsætninger og Miljøopsætning

- **Docker Desktop** (Docker Engine + `docker compose` v2)
- **Git** og HTTP-klient (`curl` eller **Insomnia**)
- *(Valgfri)* **Python 3.12** på host-maskinen, hvis den lokale scanner-pipeline (`scanner_adapter/`) køres fra terminalen

1. Opret din lokale `.env` fra skabelonen i projektroden (commit aldrig `.env`):
   ```bash
   cp .env.example .env
   ```
2. Udfyld lokale værdier i `.env` for:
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

Start hele stakken med én kommando fra repository-roden (eller på Windows: dobbeltklik på **`start_packmedos.bat`** i projektroden for at styre både Docker og lokal kamera-scanner via TkInter-kontrolpanelet `scanner_adapter/launcher.py`):

```bash
docker compose up --build -d
```

Verificér at alle containere er `healthy` / `running`:

```bash
docker compose ps
```

| Service | Host-port | Formål |
|---|---|---|
| `frontend` | `http://localhost:8080` | Intern browser-UI til Stream og Lager (egnet ved siden af OBS) + valgfri dev/demo-testharness på `/shop.html` |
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
   *Forventet resultat*: Alle unit-tests (ækvivalensklasser og grænseværdier inkl. sæt-låst pipeline, blur-afvisning og multi-frame-bekræftelse), integrationstests (ACID-rollback, RBAC `401`/`403`, kortrettelse, annullering, automatisk `EMPTY`-pose) og kontrakttests mod `spec/swagger.json` består uden advarsler.

2. **Verificér 3-lags afhængighedsreglen (kun nedadgående imports)**:
   ```bash
   grep -rn "presentation\|application\|persistence\|fastapi\|pydantic\|psycopg" backend/src/vault/domain/ || echo "OK: domain er rent Python stdlib"
   grep -rn "persistence" backend/src/vault/presentation/ || echo "OK: ingen shortcut fra presentation til persistence"
   grep -rn "presentation\|application" backend/src/vault/persistence/ || echo "OK: ingen opadgående imports fra persistence"
   ```

---

## 4. End-to-End Valideringsscenarier (US-01 til US-12 & SC-001 til SC-009)

### Scenarie 1: Autentificering & RBAC (`US-12` / `SC-007`)
1. Kald `GET http://localhost:8000/api/v1/orders` uden `Authorization`-header → **Forventet**: `401 Unauthorized`.
2. Log ind via `POST /api/v1/auth/tokens` med `ADMIN`-credentials fra `.env` → **Forventet**: `201 Created` med `access_token`.
3. Kald `POST /api/v1/bags` med et gyldigt `CUSTOMER`-token → **Forventet**: `403 Forbidden`.

### Scenarie 2: Idempotent Shopify-ordresynkronisering, Sæt-udledning & GDPR (`US-01` / `SC-006`)
1. Udløs `POST /api/v1/orders/sync` med `ADMIN`-token → **Forventet**: `200 OK`, `synced_orders > 0`, og ordrer med kendt udvidelse har udfyldt `set_code` (fx `"sv3pt5"`).
2. Kør `POST /api/v1/orders/sync` én gang til → **Forventet**: `synced_orders = 0`, `skipped_existing > 0` (ingen dubletter).
3. Kontrollér at kundens navn er dataminimeret til `fornavn + efternavns forbogstav` (fx `"Mads K."`).
4. Aktivér fejltilstand på `shopify-mock` (`POST http://localhost:8001/__admin/fault` med `{"enabled": true}`) og kald `POST /api/v1/orders/sync` → **Forventet**: `502 Bad Gateway` og uændret database. Slå fejltilstand fra igen bagefter.

### Scenarie 3: Poseoprettelse, Zebra QR-label, Aktiv Stream-pose & Automatisk Sætlås (`US-02`, `US-03`, `US-05`)
1. Opret en pose via `POST /api/v1/bags` for ordren → **Forventet**: `201 Created` med strengt fortløbende `inventar_id` og `status: "ACTIVE"`.
2. Åbn `GET /api/v1/bags/{inventar_id}/label` (eller *Print Label* i UI `:8080`) → **Forventet**: Inline SVG QR-kode + læsbart `InventarID` og `OriginalOrderID` formateret til `50,8 × 38,1 mm` uden `box_id`/`placering`-felt.
3. Aktivér posen via `PUT /api/v1/stream/active-bag` → **Forventet**: `200 OK`, serverens `system_settings.active_bag_id` peger på posen, og `active_set_code` forudvælges automatisk til ordrens `set_code` (fx `"sv3pt5"`). Forsøg at vælge en anden pose før denne lukkes → **Forventet**: `409 Conflict`.

### Scenarie 4: Sæt-låst Genkendelsespipeline, Kortrettelse & Manuel Fallback (`US-03`, `US-04` / `SC-001`, `SC-005`, `SC-009`)
1. Kør `scanner_adapter` i simuleringstilstand med gyldigt kort fra det låste sæt (`sv3pt5-199`, `N=3` frames):
   ```bash
   python3 scanner_adapter/collectorvision_adapter.py --simulate sv3pt5-199 --frames 3
   ```
   *Forventet*: Pipelinen henter `active_set_code="sv3pt5"` via `GET /api/v1/stream/state`, slår op via `GET /api/v1/catalog/cards?set_code=sv3pt5&card_number=199` og registrerer automatisk mod serverens aktive pose via `POST /api/v1/stream/cards` (`201 Created`, `is_hit: true`, `IN_VAULT`, `OwnershipLog: INIT`).
2. Test afvisning af **kryds-sæt genoptryk** (fx kort fra andet sæt `sv7-001` mod `active_set_code="sv3pt5"`) samt **uskarp/enkeltstående frame** (`--blur` / `--frames 1`) → **Forventet**: `0` falske registreringer (`409 Conflict` på serveren ved sætlås-mismatch).
3. Test skift til `"All Sets / Auto"` via `PUT /api/v1/stream/active-set` (`{"set_code": "ALL"}`) samt manuel fallback-registrering i UI'et (`POST /api/v1/bags/{inventar_id}/cards`).
4. Ret et fejlregistreret `IN_VAULT`-kort via `PATCH /api/v1/cards/{unik_kort_id}` (opdatér `univ_kort_id` eller flyt `inventar_id` til en anden `ACTIVE` pose) → **Forventet**: `200 OK`, ingen sletning og ingen ekstra `OwnershipLog`-række (`FR-010`). Test også `DELETE /api/v1/cards/{unik_kort_id}` mens posen er åben som `active_bag_id` → **Forventet**: `204 No Content`.
5. Luk stream-posen via `DELETE /api/v1/stream/active-bag` → **Forventet**: `200 OK` (`active_bag_id = null`, `active_set_code = "ALL"`, mens posen forbliver `ACTIVE` på lageret). Forsøg derefter `DELETE /api/v1/cards/{unik_kort_id}` på et kort i den lukkede pose → **Forventet**: `409 Conflict` (permanent sletningsbeskyttet efter lukning).

### Scenarie 5: Søgning (delt ejerskab) & Lageroverblik med Persisterede Grænser (`US-06`, `US-07` / `SC-002`)
1. Søg via `GET /api/v1/bags/{inventar_id}` → **Forventet**: Viser `status`, `shopify_order_number`, `original_owner` samt alle kort og deres individuelle ejere. Klik på et kort (eller kald `GET /api/v1/cards/{unik_kort_id}/history`) → **Forventet**: Returnerer kortets fulde append-only `OwnershipLog`.
2. Søg via `GET /api/v1/cards?customer=Mads` (eller via den søgbare kundedropdown `GET /api/v1/users?role=CUSTOMER&q=Mads`) → **Forventet**: Viser udelukkende kundens egne kort og tilhørende `inventar_id`.
3. Opdatér `vault_aging_days` globalt via `PATCH /api/v1/settings`, genstart backend (`docker compose restart backend`) og tjek `GET /api/v1/settings` → **Forventet**: Den opdaterede grænse overlever genstart. Kald derefter `GET /api/v1/vault/overview?older_than_days=30` → **Forventet**: Ad-hoc override virker uden at ændre den globale standard, og `EMPTY`-poser udelades altid.
4. Test **Kort-sortiment** (`GET /api/v1/catalog/sets`, `PATCH /api/v1/catalog/sets/{set_code}`) samt upstream sæt-opdagelse/import (`GET /api/v1/catalog/sets/upstream`, `POST /api/v1/catalog/sets/import`) → **Forventet**: Deaktivering skjuler sættet fra `?active_only=true` uden at slette kort i `card_catalog`.

### Scenarie 6: Digitale Ejerskift, Annullering & ACID (`US-08`, `US-11` / `SC-003`)
1. Gennemfør `DONATION` via `POST /api/v1/requests` → **Forventet**: Ejer bliver `SYSTEM_DONATION`, kortstatus forbliver `IN_VAULT`, og `OwnershipLog` logger `DONATION`.
2. Gennemfør `BUYBACK` via `POST /api/v1/requests` (eller `POST /api/v1/trades`) → **Forventet**: Ejer bliver `SYSTEM_COMPANY`, kundens `store_credit` stiger med `+1`, og posen røres ikke.
3. Registrér en `TRADE`-anmodning (`LOCKED_IN_TRADE`), afprøv annullering via `POST /api/v1/requests/cancel` → **Forventet**: Kortet returnerer til `IN_VAULT`. Gennemfør derefter et `TRADE` via `POST /api/v1/trades` (eller test det persisterede bytteforslagsflow via `POST /api/v1/trade-proposals` → `POST /api/v1/trade-proposals/{id}/accept` eller `/cancel`) → **Forventet**: Ny ejer sat, kortstatus returnerer til `IN_VAULT` og `OwnershipLog` (`TRADE`) skrevet i én ACID-transaktion.

### Scenarie 7: Forsendelse, Plukliste, Annullering & Automatisk `EMPTY` (`US-09` / `SC-004`)
1. Registrér `SHIPMENT` via `POST /api/v1/requests` → Kortene får status `PENDING_SHIPMENT`. Test at en ikke-afsendt forsendelse kan annulleres tilbage til `IN_VAULT` via `POST /api/v1/requests/cancel`.
2. Opret ny forsendelse, hent `GET /api/v1/shipments/{shipment_id}/picklist` → **Forventet**: Grupperet efter `inventar_id` med `"Tag hele pose #<ID>"` ved hel pose (eller kortdetaljer + billede ved delpluk).
3. Bekræft afsendelse via `PATCH /api/v1/shipments/{shipment_id}` med `{"status": "SHIPPED"}` → **Forventet**: Kortene skifter til `SHIPPED`, og tømte poser skifter automatisk til `EMPTY` (`emptied_bag_ids`).

### Scenarie 8: Kundeportefølje & Persistens ved Genstart (`US-10`, `US-12` / `SC-008`)
1. Kald `GET /api/v1/users/{user_id}/cards` med `ADMIN`-token (eller kundens eget token) → **Forventet**: Returnerer `in_vault` + `history` (`SHIPPED`) beriget med `CardCatalog` inkl. `cached_price`. Kald med anden kundes token → **Forventet**: `403 Forbidden`.
2. Genstart alle containere (`docker compose restart`) og verificér, at alle ordrer, poser, kort, `system_settings` og `ownership_logs` er bevaret uden datatab.
