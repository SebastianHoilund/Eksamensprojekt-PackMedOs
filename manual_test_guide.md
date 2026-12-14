# Pack Med Os – Docker Seed & Manuel Testguide (US-01 til US-12)

> **Tjenester i Docker Compose:**
>
> - **Frontend UI (Stream & Lager):** `http://localhost:8080`
> - **Swagger UI (API-test for backend-only stories & edge cases):** `http://localhost:8081`
> - **Backend REST API:** `http://localhost:8000`
> - **Shopify Mock (inkl. outage-toggle):** `http://localhost:8001`

---

## Del 1: Docker Seed-kommando (1 linje)

Seed-scriptet ligger fast i [seed_demo.py](file:///c:/Users/Hunte/Documents/EK/3%20Semester/Eksamensprojekt-PackMedOs/backend/src/vault/persistence/seed_demo.py) og er konfigureret som en dedikeret `seed`-service (`profiles: ["tools"]`) i [docker-compose.yml](file:///c:/Users/Hunte/Documents/EK/3%20Semester/Eksamensprojekt-PackMedOs/docker-compose.yml). Den starter aldrig automatisk ved `docker compose up`, men kan køres når som helst med én linje:

```powershell
docker compose run --rm seed
```

> [!NOTE]
> Kommandoen nulstiller `orders`, `inventory_bags`, `card_items`, `ownership_logs`, `shipments`, `shipment_items` og `CUSTOMER`-brugere, opbygger et forudsigeligt demodsæt (`Pose #1`–`#5`, `Forsendelse #1`–`#2`), og **bevarer din `ADMIN`-bruger og systemkonti**, så dit aktive browser-login forbliver gyldigt (tryk blot **F5** bagefter).
>
> *(Hvis du senere ændrer i `seed_demo.py`, så kør `docker compose run --rm --build seed` én gang for at genbygge imaget.)*

### Hvad der nu ligger klar i systemet

| Pose | Ordre | Status | Indhold & formål i testen |
| :--- | :--- | :--- | :--- |
| **Pose `#1`** | `#1042` (Mads K., `sv3pt5`) | `ACTIVE` | **Delt ejerskab** (Mads: 2 `IN_VAULT` + 1 `LOCKED_IN_TRADE`, Anna: 1 `IN_VAULT`, `SYSTEM_DONATION`: 1 `IN_VAULT`) + kort med **75, 70 og 45 dages liggetid** |
| **Pose `#2`** | `#1042` (Mads K., `sv3pt5`) | `ACTIVE` | Klar til **Live Stream** (auto-sætlås `sv3pt5`) + 1 `Pikachu` til inline `FR-010`-rettelse |
| **Pose `#3`** | `#1044` (Anne Marie N., mix) | `ACTIVE` | 2/2 kort i åben **Forsendelse `#1`** → plukliste siger **`"Tag hele pose #3"`** og bliver **`EMPTY`** ved afsendelse |
| **Pose `#4`** | `#1044` (Anne Marie N., mix) | `ACTIVE` | 1/2 kort i åben **Forsendelse `#1`** → plukliste viser **enkeltkort** og forbliver **`ACTIVE`** ved afsendelse |
| **Pose `#5`** | `#1043` (Anna J., `sv7`) | `EMPTY` | Allerede **afsendt (`SHIPPED`)** i **Forsendelse `#2`** → tester `EMPTY`-filter og Annas `SHIPPED`-historik i `US-10` |
| *(usynkroniseret)* | `#1046` (Mads K., `sv7`) | – | Ligger klar i `shopify-mock`, så du kan teste live-import og idempotens i **US-01** |
| *(usynkroniseret)* | `#1047` (Anna J., `sv8` ×2 + `sv6` + `sv4pt5`) | – | **Fler-sæts ordre** (Phase 13): tre ordrelinjer, én pose pr. pakke med hvert sit sæt |
| *(usynkroniseret)* | `#1048` (Søren Ø., `sv3pt5` ×2 + `sv8` + Mystery) | – | Blandet ordre inkl. **Mystery-pakke** (pose uden sæt → sætlås `ALL`) |

> **Phase 13:** Hver ordre gemmer nu sine ordrelinjer (`order_items`), og hver pose har sit eget sæt (`set_code`). Poserne `#1`–`#5` er knyttet til den ordrelinje, de er åbnet fra. Kortkataloget indeholder 20 kort fra `sv3pt5`, `sv7`, `sv8`, `sv6` og `sv4pt5` samt de 9 basis-energikort (`ENERGY`).

---

## Del 2: Manuel gennemgangsguide (US-01 til US-12)

> [!TIP]
> **Hurtig tip til Swagger UI (`http://localhost:8081`):**
> Til backend-only stories (`US-08` `TRADE`/`BUYBACK`, `US-10`, `US-11` og `US-12` RBAC):
>
> 1. Kald `POST /api/v1/auth/tokens` med din `ADMIN`-mail/kode (fra `.env`) eller kundelogin (`mads@example.dk` / `anna@example.dk` med kode `Customer123!`).
> 2. Kopiér `access_token` og tryk **Authorize** øverst til højre i Swagger UI (indsæt blot selve tokenet).

---

### US-01: Automatisk ordrehentning fra simuleret Shopify-API

- **Design:** Port/Adapter-mønster (`OrderSourcePort` → `ShopifyHttpAdapter` mod containeren `shopify-mock:8001` med `3.0s` timeout). Idempotent upsert på `shopify_order_id UNIQUE`. Kundenavne GDPR-dataminimeres automatisk til `Fornavn X.` i persistence-laget, og `set_code` udledes deterministisk fra ordrelinjerne (`sv3pt5`, `sv7`, eller `null` ved blandede/ukendte sæt). Bevidst **ingen manuel ordreoprettelse** ved nedetid.
- **Hvor den testes:** Frontend `Stream` → `Ordrer & Poser` (`http://localhost:8080`).

**Happy Path:**

1. Tryk **F5** i frontend efter seed → du ser ordrer `#1042`–`#1045` med dataminimerede navne (`Mads K.`, `Anna J.`, `Anne Marie N.`, `Søren Ø.`) og udledte sæt (`sv3pt5`, `sv7`, `-`).
2. Tryk **"Synkronisér ordrer"** → ordre `#1046` (Mads K., `5` pakker, `sv7`) importeres (`synced_orders: 1`, `skipped_existing: 4`).
3. Tryk **"Synkronisér ordrer"** én gang til → `synced_orders: 0`, `skipped_existing: 5` (0 dubletter).

**Edge Case (Shopify-nedetid → `502 Bad Gateway`):**

1. Slå fejl til på `shopify-mock` fra PowerShell:

   ```powershell
   Invoke-RestMethod -Method Post -Uri http://localhost:8001/__admin/fault -ContentType "application/json" -Body '{"enabled": true}'
   ```

2. Tryk **"Synkronisér ordrer"** i frontend → rødt fejlbanner vises (`502`), og eksisterende ordrer er helt urørte.
3. Slå fejlen fra igen:

   ```powershell
   Invoke-RestMethod -Method Post -Uri http://localhost:8001/__admin/fault -ContentType "application/json" -Body '{"enabled": false}'
   ```

---

### US-02: Opret pose med fortløbende Inventar ID og label

- **Design:** `inventory_bags.inventar_id` bruger PostgreSQL `GENERATED ALWAYS AS IDENTITY` med startstatus `ACTIVE`. Flere poser kan oprettes på samme ordre. Label genereres som ren Python `segno` inline SVG til **Zebra 50,8 × 38,1 mm** med `@page` / `@media print`-regler og viser QR-kode (`inventar_id`), læsbart `InventarID` og `OriginalOrderID`.
- **Hvor den testes:** Frontend `Stream` → `Ordrer & Poser`.

**Happy Path:**

1. Find ordre `#1045` (Søren Ø.) eller `#1046` (Mads K.) og tryk **"Opret pose"** → ny pose **`#6`** oprettes straks med status `ACTIVE`.
2. Tryk **"Opret pose"** på samme ordre én gang til → pose **`#7`** oprettes (flere poser pr. ordre + strengt fortløbende ID).
3. Klik på en pose-knap/label-knap (fx **Label**) → modal åbnes med QR-kode, `#6` og ordrenummer. Tryk **"Print label"** for at inspicere print-preview i `50.8 × 38.1 mm`.

**Edge Case (ukendt `order_id` → `404`):**

- I Swagger UI (`:8081`): kald `POST /api/v1/bags` med `{"order_id": 999999}` → returnerer `404 Not Found`.

---

### US-03: Vælg aktiv pose og registrér kort automatisk

- **Design:** Kun **én aktiv pose ad gangen**, gemt server-side i singleton-tabellen `system_settings` (`active_bag_id`, `active_set_code`), så valg overlever reload/enhedsskift. Aktivering af pose forudvælger automatisk ordrens `set_code` som sætlås (eller `"ALL"` ved blandet/ukendt sæt). Registrering af kort skriver `card_items` (`IN_VAULT`) + `ownership_logs` (`INIT`) i én ACID-transaktion og klassificerer `is_hit` med eksakt `Decimal`-sammenligning mod `bulk_threshold_dkk` (standard `10.00` kr.). Fejlregistrerede `IN_VAULT`-kort kan rettes inline uden sletning og uden ekstra `OwnershipLog` (`FR-010`).
- **Hvor den testes:** Frontend `Stream` → fanen **`Live Stream`** (prøv også smal skærmbredde `<760px` ved siden af OBS!).

**Happy Path:**

1. Under **Aktiv pose**, vælg **Pose `#2`** (`Ordre #1042`, `sv3pt5`) og tryk **"Aktivér pose"**:
   - Sætlåsen skifter automatisk til **`sv3pt5`**.
   - Live-feed viser allerede `Pikachu (sv3pt5-025)` (`BULK`).
2. Under **Kortopslag & hurtig registrering**, søg i kataloget (bemærk filter-badge `Filter: sv3pt5`) eller tast `sv3pt5-199` (`Charizard ex`, 850 kr.) og tryk **"Registrér"**:
   - Kortet dukker straks op i Live-feed med **`HIT`**-badge.
3. Registrér `sv3pt5-001` (`Bulbasaur`, 1.50 kr.) → dukker op med **`BULK`**-badge.
4. **Test inline fejlrettelse og sletning af fejlscanning (`FR-010`)**:
   - Tryk **"Ret"** på `Pikachu (sv3pt5-025)` i Live-feed → ændr katalog-ID til `sv3pt5-151` (`Mew ex`) eller flyt til Pose `#1`, og tryk **"Gem rettelse"** → kortet opdateres in-place uden sletning og uden ny `OwnershipLog`.
   - Mens posen stadig er aktiv på streamen: tryk **"Ret"** på et netop tilføjet dublet-/fejlkort → tryk **"Slet kort"** og bekræft → kortet og dets `INIT`-log slettes helt (`204 No Content`). Når posen lukkes (**"Luk pose"**), afvises sletning med `409 Conflict` (og blokeres permanent af PostgreSQL-trigger).

**Edge Cases:**

1. **Kun 1 aktiv pose (`409 Conflict`):** Mens Pose `#2` er aktiv, forsøg at aktivere en anden pose via `PUT /api/v1/stream/active-bag` i Swagger (`{"inventar_id": 1}`) → `409 Conflict`.
2. **Sætlås afviser kryds-sæt (`409 Conflict`):** Mens sætlås = `sv3pt5`, skriv `sv7-001` i hurtig registrering og tryk **"Registrér"** → rød `409`-fejl (`sv7` matcher ikke aktiv sætlås `sv3pt5`).
3. **Skift til `"All Sets / Auto"`:** Skift sætlås-dropdown til `All Sets / Auto (ALL)` → nu kan `sv7-001` registreres.
4. **Luk pose + manglende aktiv pose (`409`):** Tryk **"Luk pose"** → aktiv pose bliver `Inaktiv`, sætlås nulstilles til `ALL`, mens Pose `#2` forbliver `ACTIVE` på lageret. Prøv nu **"Registrér"** uden aktiv pose → `409 Conflict`.

---

### US-04: Lokalt open source-scannerværktøj og pris-cache

- **Design:** `scanner_adapter/` er isoleret som en **selvstændig proces** uden imports i `backend/` (overholder AGPL-3.0-licensgrænsen for `HanClinto/CollectorVision`). 4-trins pipelinen i [pipeline.py](file:///c:/Users/Hunte/Documents/EK/3%20Semester/Eksamensprojekt-PackMedOs/scanner_adapter/pipeline.py) filtrerer blur, parser samlernummer (`X/Y`), slår kun op inden for `active_set_code` og kræver `N=3` ens frames før `POST /api/v1/stream/cards`. Priser hentes fra PokémonTCG.io (`2.5s` timeout, `Decimal(str(...))`), caches i `card_catalog` i 30 min (`price_updated_at`), og ved netværks-/API-nedetid bevares eksisterende `cached_price`, mens manuel fallback altid virker.
- **Hvor den testes:** Terminal (PowerShell) + Frontend `Stream` → `Manuel fallback`.

**Happy Path (simuleret live-scanning ind i din åbne UI):**

1. Aktivér **Pose `#2`** i frontend (sætlås = `sv3pt5`) og behold browseren synlig.
2. Kør scanner-CLI'en fra PowerShell (indsæt din `ADMIN_EMAIL` / `ADMIN_PASSWORD` fra `.env`, eller lad den læse fra miljøet):

   ```powershell
   python scanner_adapter/collectorvision_adapter.py --simulate sv3pt5-199 --frames 3
   ```

   *(Hvis den beder om login, tilføj `--email <ADMIN_EMAIL> --password <ADMIN_PASSWORD>`.)*
3. Hold øje med frontend Live-feed: inden for ~3 sekunder (auto-polling) dukker `Charizard ex` (`HIT`) op automatisk!

**Edge Cases (0 falske registreringer + manuel fallback):**

1. **Uskarp frame (`--blur`) og enkelt frame (`--frames 1`):**

   ```powershell
   python scanner_adapter/collectorvision_adapter.py --simulate sv3pt5-199 --blur --frames 3
   python scanner_adapter/collectorvision_adapter.py --simulate sv3pt5-199 --frames 1
   ```

   → Begge afvises lokalt i pipelinen med **0 registreringer**.
2. **Kryds-sæt genoptryk (`sv7-001` mod `sv3pt5`-lås):**

   ```powershell
   python scanner_adapter/collectorvision_adapter.py --simulate sv7-001 --frames 3
   ```

   → Afvises (0 falske registreringer / `409`).
3. **Manuel fallback for helt ukendt kort (`FR-008`):**
   - Fold **"Manuel fallback (ukendt kort / offline scanner el. priskilde)"** ud i frontend.
   - Slå **"Angiv manuelle kortstamdata"** til, vælg Mål-pose `#2`, indtast fx `sv3pt5-205` / `Mew ex Gold` / `sv3pt5` / `205` / `HYPER`, evt. `Tving HIT`, og tryk **"Registrér manuelt"** → kortet oprettes i både `card_catalog` og `card_items` selv helt uden ekstern priskilde!

---

### US-05: Implicit fysisk placering efter fortløbende Inventar ID

- **Design:** `inventory_bags` har bevidst **nul** `placering`- eller `box_id`-kolonner. Fysiske kasser på reolen mærkes med intervaller (fx `1–50`), så komprimering af halvtomme kasser aldrig kræver IT-opdatering.
- **Hvor den testes:** Frontend (`Ordrer & Poser` / `Label`) + DB-skemakontrol.

**Verifikation:**

1. Tjek i UI og QR-label at poserne kun identificeres med fortløbende `InventarID` (`#1`, `#2`, `#3`…) — intet kasse-/hyldefelt noget sted.
2. Bekræft direkte i PostgreSQL:

   ```powershell
   docker compose exec db psql -U $env:POSTGRES_USER -d $env:POSTGRES_DB -c "\d inventory_bags"
   ```

   *(Eller aflæs bruger/db fra `.env`.)* Tabellens kolonner er udelukkende `inventar_id`, `original_order_id`, `status`, `created_at`.

---

### US-06: Søg pose/kort frem via Inventar ID (QR) eller kunde

- **Design:** To komplementære opslag under fanen **`Lager`** → **"Søg pose eller kunde"**:
  - **Pose-søgning (`GET /api/v1/bags/{inventar_id}`):** Viser posestatus (`ACTIVE`/`EMPTY`), oprindeligt ordrenummer og alle kort med **individuel ejer** (håndterer delt ejerskab). Understøtter kortstatus- og donationsfilter.
  - **Kunde-søgning (`GET /api/v1/cards?customer=...`):** Matcher både `name` og `twitch_name` case-insensitivt og viser kun kundens egne kort sammen med hvilket `InventarID` hvert kort ligger i.
- **Hvor den testes:** Frontend → fanen **`Lager`**.

**Happy Path:**

1. Under **Pose (InventarID / QR-scan)**, indtast **`1`** og tryk **"Find pose"**:
   - Du ser `Pose #1` (`ACTIVE`, Ordre `#1042`) med **delt ejerskab**: kort ejet af `Mads K.`, `Anna J.` og `Pack Med Os (Donation)` i samme pose!
   - Prøv filteret `Donation = Kun doneret` → kun det donerede `Charmander`-kort vises.
2. Under **Kunde (navn / Twitch-navn)**, søg på **`Anna`** eller **`AnnaDraws`** og tryk **"Søg kort"**:
   - Viser **kun Annas egne kort** på tværs af poser: `Mew ex` i `Pose #1` (`ACTIVE`, `IN_VAULT`) og `Bulbasaur` i `Pose #5` (`EMPTY`, `SHIPPED`).
   - Test filtrene `Posestatus = EMPTY` og `Kortstatus = IN_VAULT`.

**Edge Case (ukendt pose / ukendt kunde):**

1. Søg på Pose **`9999`** → tydelig `404`-besked.
2. Søg på Kunde **`FindesIkke`** → rent tomt resultat (`Ingen kort fundet.`) uden crash.

---

### US-07: Enkelt lageroverblik over kort på lager og liggetid

- **Design:** Bevidst **graf-frit overblik** (`GET /api/v1/vault/overview`) med 3 nøgletal (`Kort på lager`, `Aktive poser`, `Berørte kunder`), listen over `IN_VAULT`-kort over liggetidsgrænsen (`EMPTY`-poser og `SHIPPED`-kort udelades altid), samt **globalt persisterede indstillinger** (`GET/PATCH /api/v1/settings`: `bulk_threshold_dkk` og `vault_aging_days`) med ad-hoc dags-override pr. visning.
- **Hvor den testes:** Frontend → fanen **`Lager`** → sektionen **Lageroverblik** og **Indstillinger**.

**Happy Path:**

1. Se standardvisningen (**60 dage**): du ser nøgletal samt de 2 gamle kort i Pose `#1` (**75 dage** og **70 dage** gamle). Annas 90 dage gamle `SHIPPED`-kort i Pose `#5` (`EMPTY`) er **ikke** med!
2. Indtast **`30`** i liggetidsfilteret og tryk **"Anvend"** → nu dukker også Mads' 45 dage gamle `Bulbasaur` op (ad-hoc override ændrer ikke standardindstillingen).
3. Indtast **`90`** og tryk **"Anvend"** → `0` resultater uden fejl. Tryk **"Standard"** for at vende tilbage.
4. Under **Indstillinger**, ændr fx `Bulk-værdigrænse` til `20` og `Standard liggetid` til `40`, tryk **"Gem indstillinger"**, og genstart backenden:

   ```powershell
   docker compose restart backend
   ```

   Tryk **F5** i browseren → `20` og `40` er bevaret fra PostgreSQL! *(Sæt evt. tilbage til `10` og `60` bagefter.)*

**Edge Case (negative værdier → `422`):**

- I Swagger UI: `PATCH /api/v1/settings` med `{"vault_aging_days": -5}` → afvises med `422 Validation Error`.

---

### US-08: Registrér anmodning på pose eller udvalgte kort

- **Design:** Samlet `POST /api/v1/requests` med typerne `SHIPMENT`, `DONATION`, `TRADE`, `BUYBACK` (hele posen via `inventar_id` eller enkeltkort via `unik_kort_ids`) + `POST /api/v1/requests/cancel` (`FR-014`) til annullering af uafsendte forsendelser og `LOCKED_IN_TRADE`-kort tilbage til `IN_VAULT`. Låser kort i `SELECT ... FOR UPDATE` så dobbelt-anmodning altid afvises med `409 Conflict`.
- **Hvor den testes:** Frontend **`Lager`** → **"Forsendelser og donationer"** (for `SHIPMENT`, `DONATION` og frigivelse) + Swagger UI `:8081` (for `TRADE` og `BUYBACK`).

**Happy Path:**

1. **Annullér/frigiv et `LOCKED_IN_TRADE`-kort (fra seed):**
   - Kopiér `Mads LOCKED_IN_TRADE (Hit, Pose #1)` UUID'en fra seed-outputtet.
   - Indsæt den i **"Frigiv låste kort (bytte/forsendelse) tilbage til lager"** i `Lager`-fanen og tryk **"Frigiv"** → kortet skifter tilbage til `IN_VAULT`!
2. **Opret en `DONATION`-anmodning på et udvalgt kort i UI:**
   - Vælg Type = **`Donation`**, indtast `Kunde-ID` = Mads' `user_id` (fra seed-outputtet), indsæt `Mads IN_VAULT (45d, Bulk, Pose #1)` UUID'en i kort-feltet, og tryk **"Registrér anmodning"**.
   - Tjek derefter Pose `#1` i søgningen → ejeren er nu **`Pack Med Os (Donation)`** og status er stadig **`IN_VAULT`**!
3. **Opret en `TRADE`-lås via Swagger UI:**
   - `POST /api/v1/requests` med `{"type": "TRADE", "user_id": <mads_id>, "unik_kort_ids": ["<c_mads_hit_old>"]}` → `201 Created`, `new_card_status: "LOCKED_IN_TRADE"`.

**Edge Case (dobbelt-anmodning på låst/sendt kort → `409 Conflict`):**

- Kald samme `POST /api/v1/requests` én gang til med samme `LOCKED_IN_TRADE`-kort (eller Annas `SHIPPED`-kort) → afvises rent med **`409 Conflict`**. *(Frigiv kortet igen via `/api/v1/requests/cancel` eller UI'ets "Frigiv"-felt hvis du vil bruge det videre.)*

---

### US-09: Forsendelse, donation og plukliste med automatisk EMPTY

- **Design:** Pluklisten (`GET /api/v1/shipments/{id}/picklist`) grupperer kortene efter `InventarID`. Hvis **samtlige** tilbageværende ikke-afsendte kort i en pose indgår i forsendelsen, får gruppen `take_whole_bag: true` og instruktionen **`"Tag hele pose #<ID>"`**; ellers vises de specifikke enkeltkort med billede og metadata (delpluk). Ved bekræftelse af `SHIPPED` (`PATCH /api/v1/shipments/{id}`) sættes kortene til `SHIPPED`, `OwnershipLog` (`SHIPMENT`) skrives, og **kun** poser uden tilbageværende ikke-afsendte kort skifter automatisk til `EMPTY` i én ACID-transaktion.
- **Hvor den testes:** Frontend → fanen **`Lager`** → tabellen **Forsendelser**.

**Happy Path (hel tømning vs. delvis tømning i ét hug!):**

1. I tabellen **Forsendelser**, find **Forsendelse `#1`** (`REQUESTED`, Anne Marie N., 3 kort) og åbn dens **Plukliste**:
   - **Pose `#3`** viser **`"Tag hele pose #3"`** (begge kort skal med).
   - **Pose `#4`** viser **delpluk** (kun `Terapagos ex SIR`, fordi `Terapagos ex NORMAL` bliver i posen).
2. Bekræft afsendelse (**`SHIPPED`**) på Forsendelse `#1` (indsæt evt. et trackingnummer, fx `DK-TEST-1001`).
3. Verificér resultatet i **Søg pose** under `Lager`:
   - Søg Pose **`3`** → posestatus er automatisk skiftet til **`EMPTY`**!
   - Søg Pose **`4`** → posestatus er **stadig `ACTIVE`** (1 kort tilbage i `IN_VAULT`)!
   - Alle afsendte kort har status `SHIPPED` (intet er slettet).

**Edge Case (annullering af uafsendt forsendelse):**

1. Opret en ny `SHIPMENT`-anmodning i UI på Anne Maries tilbageværende kort i Pose `#4` (eller Mads' kort i Pose `#2`).
2. Annullér den nye forsendelse før afsendelse (via knap i UI eller `POST /api/v1/requests/cancel` med `{"shipment_id": 3}`) → kortet returnerer til `IN_VAULT`, og forsendelsen bliver `CANCELLED`.
3. Forsøg derefter at annullere allerede afsendt Forsendelse `#1` → afvises med `409 Conflict`.

---

### US-10: Backend-endpoint til kundens kort på lager og historik

- **Design:** Kun backend REST-API i MVP (`GET /api/v1/users/{user_id}/cards`), beskyttet af `require_self_or_admin`. Returnerer brugerinfo inkl. `store_credit`, `in_vault`-kort og `history` (`SHIPPED`-kort), begge beriget med `CardCatalog`-stamdata inkl. `cached_price`.
- **Hvor den testes:** Swagger UI (`http://localhost:8081`).

**Happy Path (som kunden selv):**

1. Kald `POST /api/v1/auth/tokens` med `{"email": "anna@example.dk", "password": "Customer123!"}`.
2. Klik **Authorize** øverst i Swagger UI og indsæt Annas `access_token`.
3. Kald `GET /api/v1/users/{anna_id}/cards` → **`200 OK`**:
   - `in_vault` indeholder Annas `Mew ex` i Pose `#1` med `card.cached_price: "25.00"`.
   - `history` indeholder Annas tidligere afsendte `Bulbasaur` fra Pose `#5` (`SHIPPED`) med `card.cached_price: "1.50"`.

**Edge Cases (RBAC isolation):**

1. Mens du stadig er logget ind som **Anna**, kald `GET /api/v1/users/{mads_id}/cards` → **`403 Forbidden`** (fremmed kundedata må aldrig eksponeres).
2. Log ud (**Authorize → Logout**) og kald uden token → **`401 Unauthorized`**.
3. Log ind som **`ADMIN`** og kald `GET /api/v1/users/{anna_id}/cards` → **`200 OK`** (admin har adgang til alle kunder).

---

### US-11: Ejerskabsoverdragelse (bytte) og salg til store credit

- **Design:** Kun backend-logik i MVP (`POST /api/v1/trades` samt `type="BUYBACK"` på `POST /api/v1/requests`). I én ACID-transaktion opdateres `current_owner_id`, kortstatus returnerer til `IN_VAULT`, `OwnershipLog` (`TRADE`/`BUYBACK`) tilføjes append-only, og ved `BUYBACK` overføres ejerskab til `SYSTEM_COMPANY` mens kundens `store_credit` stiger med **`+1` pr. kort**. `inventar_id` ændres aldrig (nul fysisk håndtering).
- **Hvor den testes:** Swagger UI (`http://localhost:8081`, logget ind som `ADMIN`).

**Happy Path — Digitalt bytte (`TRADE`):**

1. Kald `POST /api/v1/trades` for at overdrage Mads' `Charizard ex` (`c_mads_hit_old`, i Pose `#1`) til Anna (`anna_id`):

   ```json
   {
     "type": "TRADE",
     "transfers": [
       { "unik_kort_id": "<c_mads_hit_old>", "to_user_id": <anna_id> }
     ]
   }
   ```

2. Verificér: `200 OK`, kortet ligger stadig i **Pose `#1`**, men tilhører nu `Anna J.` i `IN_VAULT` (tjek evt. via `GET /api/v1/users/{anna_id}/cards` eller Pose `#1` i UI).

**Happy Path — Opkøb til Store Credit (`BUYBACK` → `+1 store_credit`):**

1. Kald `POST /api/v1/trades` (eller `POST /api/v1/requests` med `"type": "BUYBACK"`) mod `SYSTEM_COMPANY` (`company_id` fra seed-outputtet) for Annas kort:

   ```json
   {
     "type": "BUYBACK",
     "transfers": [
       { "unik_kort_id": "<c_anna_traded>", "to_user_id": <company_id> }
     ]
   }
   ```

2. Verificér response: `credit_deltas` viser `{"<anna_id>": 1}`. Kald `GET /api/v1/users/{anna_id}/cards` → Annas `store_credit` er steget fra `0` til **`1`**, og ejeren i Pose `#1` er nu **`Pack Med Os (Firma)`**.

**Edge Case (`SHIPPED`-kort afvises → `409 Conflict`):**

- Forsøg `POST /api/v1/trades` med et allerede `SHIPPED`-kort (fx fra Pose `#5` eller Pose `#3`) → afvises med **`409 Conflict`** og fuldt rollback.

---

### US-12: Rollebaseret adgangskontrol (JWT), 3-lags Python & tests

- **Design:** Stateless `HS256` JWT (`480` min levetid) med `bcrypt` password-hash og fail-closed RBAC (`401`/`403`). Systemkonti (`SYSTEM_COMPANY`, `SYSTEM_DONATION`) har `password_hash = NULL` og afvises altid ved login. PostgreSQL-triggere forbyder `DELETE` på `card_items` og `UPDATE`/`DELETE` på `ownership_logs`. Streng 3-lags arkitektur (`presentation` → `application` → `domain` (ren stdlib) ← `persistence`), secrets i `.env` (gitignored), persistent Docker volume `postgres_data`.
- **Hvor den testes:** Swagger UI (`:8081`) + PowerShell.

**Hurtig tjekliste:**

1. **401 uden token:** Kald `GET http://localhost:8000/api/v1/orders` uden `Authorization`-header → `401 Unauthorized`.
2. **403 med `CUSTOMER`-token på admin-rute:** Log ind som `anna@example.dk` (`Customer123!`) i Swagger UI og kald `POST /api/v1/bags` eller `GET /api/v1/vault/overview` → `403 Forbidden`.
3. **Systemkonti kan ikke logge ind:** `POST /api/v1/auth/tokens` med `system-company@packmedos.invalid` → `401 Unauthorized`.
4. **DB-uforanderlighed (audit trail):** Forsøg på `DELETE FROM card_items` eller `UPDATE ownership_logs` blokeres af PostgreSQL-trigger (`restrict_violation`).
5. **Persistens ved genstart:** Kør `docker compose restart` og verificér at alle ændringer stadig er i databasen.
6. **Automatiseret fuld testsuite + 3-lags AST- og OpenAPI-kontrakttjek:**

   ```powershell
   docker compose exec backend pytest -v
   ```

---

## Del 3: Lokal webcam-scanning med live preview (Windows-vært, Phase 13)

Kameraet kan ikke sendes ind i Docker Desktop-containere. Derfor kører scanneren (`scanner_adapter/`) **direkte på værten** i sit eget Python-miljø og taler med kortlageret i Docker over HTTP (`http://localhost:8000`). Samme proces viser kamerabilledet i Streamer-UI'et via `http://localhost:8090/stream.mjpg`. `backend/` får stadig **0** scanner- og CV-imports (AGPL-3.0-grænsen).

**Forudsætninger:** Docker Compose-stakken kører (`docker compose up --build -d`), Python **3.12** er installeret på værten (`py -3.12 --version`), og et USB- eller indbygget webcam er tilsluttet.

1. **Opret et separat virtuelt miljø** (PowerShell, i repo-roden):

   ```powershell
   py -3.12 -m venv $HOME\.venvs\pmo-scanner
   & $HOME\.venvs\pmo-scanner\Scripts\Activate.ps1
   ```

   *(Afviser PowerShell scriptet, så kør først `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.)*
2. **Installér kamera-, OCR- og CollectorVision-pakkerne** (kun i dette miljø, aldrig i `backend/`):

   ```powershell
   pip install opencv-python numpy pillow rapidocr-onnxruntime onnxruntime
   pip install "collectorvision @ git+https://github.com/HanClinto/CollectorVision.git"
   ```

   *(Mangler `collector_vision`, falder adapteren tilbage til OpenCV-konturdetektion og skriver en `[WARN]`.)*
3. **Login:** Adapteren læser `ADMIN_EMAIL`/`ADMIN_PASSWORD` fra miljøet eller fra `.env` (`--env-file .env`). Du kan også angive `--email`/`--password`.
4. **Start systemet & scanneren (nemmeste måde — 1-kliks GUI):**
   - Dobbeltklik på **[start_packmedos.bat](start_packmedos.bat)** i projektroden (kan også lægges som genvej på skrivebordet).
   - Klik **Find kameraer** for at vælge mellem tilsluttede kameraer (`0`, `1`, ...), og klik **▶ Start alt** (starter Docker + venter på backend + starter scanner med live preview på `:8090`) eller brug de separate **Start Docker** / **Start scanner**-knapper. Skifter du kamera i dropdown'en mens scanneren kører, genstarter den automatisk på det nye kamera.
   - *(Manuel PowerShell-kommando hvis du foretrækker terminalen):*

     ```powershell
     python scanner_adapter/collectorvision_adapter.py --camera 0 --preview-port 8090 --base-url http://localhost:8000 --env-file .env
     ```

   Forventet output (vises også under **▸ Live log** i GUI'en): `[LIVE] CollectorVision host process started on camera #0` og `[PREVIEW] Live preview on http://localhost:8090/stream.mjpg`.
5. **Tjek preview'et:** Åbn `http://localhost:8090/status` i browseren. Du skal se JSON med `"status": "PAUSED_NO_ACTIVE_BAG"`, indtil en pose er aktiv.
6. **Brug det i UI'et:** Gå til `http://localhost:8080` → **Stream** → **▶ Start kø** → vælg ordre og pakke. Kamerapanelet viser billedet med kortramme (grøn/gul/rød) og streak. Kort, der bekræftes over skarpe frames, dukker op i posen automatisk.

**Fejlfinding:**

| Symptom | Løsning |
| --- | --- |
| `Could not open webcam index 0` | Prøv `--camera 1`. Tjek **Indstillinger → Beskyttelse af personlige oplysninger → Kamera** (Windows), og luk andre apps, der bruger kameraet (OBS, Teams). |
| Kamerapanelet viser *"Kamera offline"* | Scanneren kører ikke, eller den kører uden `--preview-port`. Start den igen som i trin 4, og tryk **Prøv igen** i panelet. |
| `[ERROR] [Errno 10048] ...` (porten er optaget) | Brug fx `--preview-port 8091`, og ret preview-URL'en i kamerapanelet til `http://localhost:8091`. |
| `[REJECTED 409]` ved scanning | Kortet hører til et andet sæt end posens sætlås. Basis-energikort (`ENERGY`) afvises aldrig. |
| Ingen registrering trods skarpt kort | Se status i `http://localhost:8090/status`. `PENDING_CONFIRMATION` kræver 3 ens frames i træk. `MANUAL_REQUIRED` betyder, at kortet ikke kunne genkendes: klik kortet i kort-gridet i stedet. |

*(På macOS/Linux er trinene de samme, men brug `python3 -m venv ~/.venvs/pmo-scanner` og `source ~/.venvs/pmo-scanner/bin/activate`. På macOS skal Terminal have kameraadgang under **Systemindstillinger → Anonymitet og sikkerhed → Kamera**.)*

---

## Del 4: Phase 13 – Produktgennemgangens forbedringer (UI-gennemgang)

Kør først `docker compose run --rm --build seed`, og log ind som `ADMIN` på `http://localhost:8080`.

1. **Ordrekø med pakkefremdrift + automatisk Ordrehistorik (US1/US2):** Fanen **Ordrekø** viser uåbnede ordrer med `åbnet/pakker`, fremdriftsbjælke og sættene pr. ordrelinje (fx `2× sv8`, `1× sv6`). Færdigåbnede ordrer flyttes automatisk ned i sektionen **Ordrehistorik**, sorteret nyeste først og grupperet efter den stream-dato pakkerne blev åbnet. Tryk **Synkronisér ordrer** → `#1046`–`#1048` importeres med deres ordrelinjer.
2. **Blød custom-pose-advarsel (D1):** Tryk **+ Pose** på `#1042`. Første gang oprettes pose 3/3 direkte (og ordren flyttes automatisk ned under dagens dato i **Ordrehistorik**). Tryk **+ Pose** på `#1042` i **Ordrehistorik** én gang til → bekræftelsesdialog (*"har allerede 3 af 3 poser"*). **Annullér** opretter intet, mens **Opret custom-pose** opretter posen alligevel.
3. **"Start kø"-flow & 1-sides Zebra-print (US3):** Tryk **▶ Start kø** → vælg `#1047` → klik **Pakke 1** under *Surging Sparks* → posen oprettes, aktiveres, og sætlåsen bliver `sv8` (*"Auto fra pose"*). Tryk **🏷 Print label** for at printe Zebra-labelen med QR-kode på præcis **1 side** (`50,8 × 38,1 mm`).
4. **Kort-grid og energikort (D2):** Klik et kort i gridet → kortet registreres i posen (`×1`-badge og live-feed). Klik et **energikort**: det registreres også under `sv8`-låsen. Klik **Luk pose** → næste uåbnede pakke kan åbnes. Når alle pakker er åbnet, vises **Næste ordre ›**.
5. **Kamera (D3):** Uden lokal scanner viser panelet *"Kamera offline"*. Med scanneren fra Del 3 vises billedet ved 30–60 FPS uafhængigt af OCR-hastigheden.
6. **Lager – kundedropdown, oversigt, original ejer og historik (US4):** Under **Søg pose eller kunde → Kunde** kan kunden søges og vælges direkte fra den samme søgbare dropdown som under **Forsendelser og donationer**. **Oversigt** viser straks *Alle poser*. Skift til *Alle kort*, og klik et kortnavn → popup med **ejerskabshistorikken** (`Registreret på lager` → `Bytte` …). Søg pose `#1` → headeren viser **"Original ejer: Mads K. (MadsTCG)"**.
7. **"Håndtér kundekort" (US6/D4):** Vælg **Forsendelse**, søg *"anna"* i kundefeltet og vælg **Anna J.** → hendes kort på lager vises pr. pose. Vælg kort (eller *"Pose #… "* for hele posen) → **Opret forsendelse**. Skift til **Frigiv låst kort** → de netop låste kort vises → **Frigiv valgte kort**. Du skal ikke indtaste en eneste UUID.
8. **Plukliste som popup (US6):** Tryk **Plukliste** på forsendelse `#1` → en centreret popup viser *"Tag hele pose #3"* og enkeltkort med billeder for pose `#4`, track & trace og **Bekræft afsendt**. Den lukkes med `Esc`.
