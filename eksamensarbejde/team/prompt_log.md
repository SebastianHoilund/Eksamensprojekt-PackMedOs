# Prompt- og Beslutningslog — Pack Med Os (Spec Kit & Eksamen)

> **Formål:** Løbende dokumentation af væsentlige prompts, arkitekturbeslutninger og kritisk verifikation af AI-forslag på tværs af Spec Kit-faserne (`constitution → specify → clarify → plan → tasks → implement → converge`).  
> **Krav:** Styres af [constitution.md](../../.specify/memory/constitution.md) (*Udviklingsworkflow og Kvalitets-Gates*) og bruges direkte i eksamensrapportens **metodeafsnit** samt **SWA Fokusområde 10 (AI, prompts og ejerskab)**.

---

## Skabelon til nye indlæg

```markdown
## [Dato] — Fase: `<constitution | specify | clarify | plan | tasks | implement | converge>`

### 1. Udvalgt nøgleprompt / brugerintention
> *(Indsæt den centrale prompt eller instruktion)*

**Kort forklaring på valg:** *(Hvorfor er denne prompt vigtig at have med i rapporten, og hvilken intention viser den?)*

### 2. AI-forslag vs. gruppens beslutning og verifikation
- **Hvad AI'en foreslog:** *(Beskriv forslaget)*
- **Hvad gruppen besluttede (ændret / afvist / godkendt):** *(Beskriv valget og begrundelsen)*
- **Hvordan vi tjekkede, at agenten havde ret:** *(Fx mod `kravliste.md`, kursusmateriale, faktiske imports, tests eller Insomnia)*

### 3. Rød tråd og metodebidrag
- **Kobling til Spec Kit & arkitektur:** *(Hvordan hænger denne fase sammen med næste fase og de overordnede arkitekturbeslutninger?)*
```

---

## 2026-11-30 — Fase: `constitution`

### 1. Udvalgt nøgleprompt / brugerintention
> *"Please read though all material for the project. The assignment is found in the `@[eksamensarbejde/Teacher]`. All the groups prep-work is located in `@[eksamensarbejde/team]` and context to all our subjects is in `@[eksamensarbejde/fag]`. Look at the `@[eksamensarbejde/team/systemudvikling/kravliste.md]` for specifications. Don't make any decisions without consulting us."*

**Kort forklaring på valg:**  
Denne prompt viser gruppens bevidste arbejdsmetode med Spec-Driven Development: I stedet for at lade AI'en gætte eller "vibe-code" ud fra en kort beskrivelse, får agenten først samlet kontekst fra alle tre fagområder, eksamenskravene og gruppens eget forarbejde — kombineret med en eksplicit bremse (*"Don't make any decisions without consulting us"*), så gruppen bevarer ejerskabet over alle arkitektoniske valg.

### 2. AI-forslag vs. gruppens beslutning og verifikation
- **Hvad AI'en foreslog:**  
  1. At udskyde valg af konkret database-motor (PostgreSQL vs. MySQL) til `/speckit-plan` (som foreslået i `project_init.md`).  
  2. At fastlægge de eksakte RBAC-rollenavne (`STREAMER` vs. `LAGERANSVARLIG`/`ADMIN`) og om alle kort registreres individuelt som `CardItem` direkte i `constitution.md`, for at løse uoverensstemmelser mellem `kravliste.md`, `user_stories.md` og BPMN `TO-BE`.  
  3. At låse **FastAPI + Uvicorn + Pydantic (kun i `presentation/`)** samt **PostgreSQL + rå parametriseret SQL (`psycopg`, ingen ORM)** som teknisk ramme.
- **Hvad gruppen besluttede (ændret / afvist / godkendt):**  
  - **Ændret (Database):** Gruppen valgte at **låse PostgreSQL + rå parametriseret SQL (`psycopg`, ingen ORM)** allerede i `constitution.md` frem for at vente til `/speckit-plan`, så transaktionsgrænser og SWA-kursets 3-lags Python-mønster er fastlagt fra start.  
  - **Ændret (Web-framework):** Gruppen låste **FastAPI + Uvicorn + Pydantic (kun som wire-DTO'er)** samt **`pytest`** ud fra beslutningerne i `user_stories.md` (`US-12`).  
  - **Afvist i constitution / udskudt:** Gruppen afviste at fastlåse RBAC-rollenavne og bulk-vs.-enkeltkort-granularitet i `constitution.md`, så disse domænedetaljer i stedet afklares i `/speckit-specify` og `/speckit-clarify`.  
  - **Tilføjet som styringskrav (`v1.1.0`):** Gruppen tilføjede et bindende krav om, at AI'en løbende vedligeholder nærværende `prompt_log.md` ved afslutning af hver Spec Kit-fase.
- **Hvordan vi tjekkede, at agenten havde ret:**  
  AI'ens påstande om SWA-konventioner (FastAPI, ren stdlib-domænemodel uden `@Serializable`/ORM-kobling, `psycopg_pool`, `.env`, OpenAPI i `spec/swagger.json`) og Systemudviklings QA-krav (deterministisk kode, spec-first `pytest`, "AI må ikke rette egne testresultater") blev krydstjekket mod `EK_ITA_SWA_2026_fall_context.md` (Session 8, 12 og 20), `kravliste.md`, `user_stories.md` og `Database_Inventory_Concept.md`.

### 3. Rød tråd og metodebidrag
- **Kobling til Spec Kit & arkitektur:**  
  `constitution.md` (`v1.1.0`) omsætter gruppens forretningsdesign (vaulting-mønster fra `gap_analyse.md`, live-stream først fra `intern_brugerrejse.md`) og fagenes tekniske krav til 9 testbare principper og fastlåste rammer (3-lags Python, FastAPI, PostgreSQL/raw SQL, Ports & Adapters, JWT, lokal Docker). Alle efterfølgende Spec Kit-trin (`/speckit-specify` → `/speckit-converge`) valideres automatisk op mod disse regler.


---

## 2026-11-30 — Fase: `specify`

### 1. Udvalgt nøgleprompt / brugerintention
> *"/speckit-specify the system descriped in `@[eksamensarbejde/team/systemudvikling/kravliste.md]` and user stories `@[eksamensarbejde/team/systemudvikling/user_stories.md]`"*  
> Efterfulgt af gruppens afklaring på 3 domænespørgsmål: *"Q1: A, Q2: A, Q3: 'Streamer er også en \"ADMIN\" rolle i MVP, så slet STREAMER og gør det til ADMIN'"*

**Kort forklaring på valg:**  
Prompten omsætter gruppens kravliste (`FR-02`–`FR-13`, `NFR-01`–`NFR-08`) og samtlige 12 brugerhistorier (`US-01`–`US-12`) til en teknologi-uafhængig, testbar funktionsspecifikation (`specs/001-digital-card-vault/spec.md`). Opfølgningssvaret dokumenterer, hvordan gruppen aktivt løste de åbne domænespørgsmål, der var markeret til afklaring fra `constitution.md`.

### 2. AI-forslag vs. gruppens beslutning og verifikation
- **Hvad AI'en foreslog:**  
  1. **Bulk vs. enkeltkort (Q1):** At registrere alle scannede kort individuelt som `CardItem` med automatisk `bulk`/`hit`-klassificering mod 10 kr.-grænsen (Option A).  
  2. **Tilstandsflow for anmodninger (Q2):** At lade `SHIPMENT` (`PENDING_SHIPMENT`) og `TRADE` (`LOCKED_IN_TRADE`) køre i 2 trin, mens `DONATION` og `BUYBACK` gennemføres direkte i én atomisk handling uden nye mellemliggende låsestatusser (Option A).  
  3. **RBAC-roller (Q3):** At tilføje en særskilt `STREAMER`-rolle ved siden af `ADMIN` (Lageransvarlig) for at afspejle rettighedstabellen i `kravliste.md`.
- **Hvad gruppen besluttede (ændret / afvist / godkendt):**  
  - **Godkendt (Q1 & Q2):** Gruppen valgte Option A for begge, så alle scannede kort får ensartet `CardItem`- og `OwnershipLog`-sporbarhed, og kortets 4 livscyklusstatusser (`IN_VAULT`, `LOCKED_IN_TRADE`, `PENDING_SHIPMENT`, `SHIPPED`) bevares uden unødvendig kompleksitet.  
  - **Afvist/forenklet (Q3):** Gruppen **afviste** AI'ens forslag om en separat `STREAMER`-rolle og besluttede, at både Streamer (Jonas) og Lageransvarlig (Lars) deler rollen `ADMIN` i MVP'en (`CUSTOMER`, `ADMIN`, `SYSTEM_COMPANY`, `SYSTEM_DONATION`). Begrundelsen er, at det matcher datamodellen i `kravliste.md` og undgår kunstig rolleopdeling i en to-mands hobbyvirksomhed, mens RBAC fortsat håndhæves skarpt mellem `ADMIN` og `CUSTOMER`/uautoriserede kald.
- **Hvordan vi tjekkede, at agenten havde ret:**  
  Specifikationen (`specs/001-digital-card-vault/spec.md`) blev gennemgået mod `specs/001-digital-card-vault/checklists/requirements.md` (alle 16 tjekpunkter bestået uden implementeringslækage eller uafklarede `[NEEDS CLARIFICATION]`-markører) samt krydstjekket mod de 9 principper i `constitution.md` (`v1.1.0`) og beslutningerne i `user_stories.md` (bl.a. fravalg af manuel ordreoprettelse og ekstra pose-scan).

### 3. Rød tråd og metodebidrag
- **Kobling til Spec Kit & arkitektur:**  
  `spec.md` adskiller skarpt **HVAD** virksomheden har brug for (brugerrejser, forretningsregler, dataminimering, atomiske ejerskift og målbare succeskriterier) fra **HVORDAN** det bygges (som allerede er rammesat i `constitution.md` og udmøntes i teknisk arkitektur, PostgreSQL-skema og OpenAPI-kontrakter i næste fase, `/speckit-plan`).


---

## 2026-11-30 — Fase: `clarify`

### 1. Udvalgt nøgleprompt / brugerintention
> *"/speckit-clarify"*  
> Efterfulgt af gruppens 4 præciserende svar på domæne- og tilstandsspørgsmål: `C`, `A`, `A`, `A`.

**Kort forklaring på valg:**  
`/speckit-clarify` afdækkede 4 konkrete edge cases og tilstandsregler, som ikke stod eksplicit i `kravliste.md` eller `user_stories.md`, men som ville have skabt tvivl eller dobbeltarbejde i datamodellen og API-designet under `/speckit-plan`.

### 2. AI-forslag vs. gruppens beslutning og verifikation
- **Hvad AI'en foreslog:**  
  1. **Rettelse af fejlscanninger (Q1):** At logge en ny hændelsestype `CORRECTION` i `OwnershipLog`, når en `ADMIN` retter et fejlscannet `IN_VAULT`-kort (Option A).  
  2. **Tilstandsskift ved afslutning/annullering (Q2):** At et gennemført `TRADE` returnerer kortet til `IN_VAULT` under ny ejer, og at en `ADMIN` kan annullere uafsendte `PENDING_SHIPMENT` / uafsluttede `LOCKED_IN_TRADE` tilbage til `IN_VAULT` (Option A).  
  3. **Persisterede tærskelværdier (Q3):** At persistere både bulk-grænsen (10 kr.) og liggetidsgrænsen (60 dage) globalt i systemet (Option A).  
  4. **Aktiv stream-pose på serveren (Q4):** At spore den ene aktive stream-pose centralt på serveren, så ekstern kortscanner automatisk rammer den aktive pose (Option A).
- **Hvad gruppen besluttede (ændret / afvist / godkendt):**  
  - **Afvist/ændret (Q1):** Gruppen valgte **Option C** i stedet for AI'ens anbefalede Option A: En `ADMIN` må rette `univ_kort_id` eller flytte et `IN_VAULT`-kort til en anden `ACTIVE` pose uden at slette kortet og **uden** at tilføje en ny `CORRECTION`-type i `OwnershipLog`. Dermed forbliver `OwnershipLog` skarpt afgrænset til de 5 ejerskabshændelser (`INIT`, `TRADE`, `BUYBACK`, `DONATION`, `SHIPMENT`) fra `kravliste.md`.  
  - **Godkendt (Q2, Q3, Q4):** Gruppen godkendte Option A på de øvrige tre punkter, hvilket fuldender tilstandsmaskinen for anmodninger, sikrer persistente tærskler via `SystemSetting` og muliggør problemfri integration med det lokale scannerværktøj.
- **Hvordan vi tjekkede, at agenten havde ret:**  
  Hver afklaring blev integreret direkte i `specs/001-digital-card-vault/spec.md` under `## Clarifications` samt i `FR-006`, `FR-010`, `FR-013`, `FR-014`, `FR-018` og `Key Entities`, og kvalitetstjeklisten (`checklists/requirements.md`) blev genvalideret (16/16 bestået uden regressioner).

### 3. Rød tråd og metodebidrag
- **Kobling til Spec Kit & arkitektur:**  
  Klarlægningsfasen lukkede de sidste domænehuller mellem forretningskravene og det kommende tekniske design (særligt tilstandsmaskinen for `CardItem`, `SystemSetting`-entiteten og server-side sporing af aktiv pose), så `/speckit-plan` kan udarbejde database-DDL, 3-lags arkitektur og OpenAPI-kontrakter uden gætterier.


---

## 2026-11-30 — Fase: `specify` (Opdatering: Sæt-låst genkendelsespipeline)

### 1. Udvalgt nøgleprompt / brugerintention
> *"Update the existing `spec.md` on this branch (do not run `create-new-feature`) to replace unrestricted whole-catalog visual matching with a set-locked identification pipeline: 1. Active Set Lock (ideally pre-filled from order on streamer web UI, with All Sets/Auto fallback), 2. Card Isolation & Dewarping + blur rejection, 3. Collector-Number OCR + Set-Filtered Lookup, 4. Multi-Frame Confirmation & Fallback."*

**Kort forklaring på valg:**  
Prompten illustrerer en konkret domænedrevet forbedring af kortgenkendelsen: Ved live-pakkeåbning kender man allerede Pokémon TCG-udvidelsen fra kundens ordre. Ved at låse genkendelsen til det aktive sæt og kombinere samlernummer-OCR med multi-frame-bekræftelse elimineres den største fejlkilde ved visuel kortmatching (genoptryk og delte illustrationer på tværs af sæt).

### 2. AI-forslag vs. gruppens beslutning og verifikation
- **Hvad AI'en oprindeligt havde specificeret:**  
  I første udkast af `spec.md` (`FR-007`) modtog kortlageret blot et `univ_kort_id` fra et eksternt scannerværktøj uden domænekrav om sætlås, skarphedsfiltrering eller multi-frame-bekræftelse.
- **Hvad gruppen besluttede (ændret / præciseret):**  
  Gruppen opdaterede `spec.md` (`User Story 1`, `User Story 3`, `Edge Cases`, `FR-001`, `FR-006`, `FR-007a`–`FR-007c`, `Order`, `SystemSetting` og `SC-009`) på samme feature-branch uden at oprette en ny feature, så ubegrænset visuel katalogmatching erstattes af en 4-trins sæt-låst pipeline med automatisk forudvalgt sætlås fra ordren, `"All Sets / Auto"`-fallback til løskort, og sæt-begrænset visuel/manuel fallback ved OCR-fejl.
- **Hvordan vi tjekkede, at agenten havde ret:**  
  Ændringerne blev kontrolleret for at forblive teknologi-uafhængige (ingen framework-/bibliotekslækage i `spec.md`), konsistente med eksisterende `requirements.md` (16/16 bestået) og i overensstemmelse med `constitution.md` princip II (streamen først + manuel fallback) og princip IX (isoleret genkendelse + deterministisk validering).

### 3. Rød tråd og metodebidrag
- **Kobling til Spec Kit & arkitektur:**  
  Opdateringen demonstrerer iterativ Spec-Driven Development: Når en domænerisiko (genoptryk/falske matches) opdages før `/speckit-plan`, opdateres `spec.md` først som Single Source of Truth, så både datamodel (`Order` + `SystemSetting.active_set_code`), scanner-adapter og testscenarier planlægges ud fra den opdaterede specifikation.


---

## 2026-12-01 — Fase: `plan`

### 1. Udvalgt nøgleprompt / brugerintention
> *"/speckit-plan - Plan the system described in the `@[eksamensarbejde/team/systemudvikling/kravliste.md]` and `@[eksamensarbejde/team/systemudvikling/user_stories.md]` files."*

**Kort forklaring på valg:**  
Denne prompt omsætter den klarlagte funktionsspecifikation (`spec.md` efter `/speckit-clarify` og tilføjelsen af den sæt-låste genkendelsespipeline) og `constitution.md` (`v1.1.0`) til konkret teknisk arkitektur, PostgreSQL-skema, OpenAPI 3.0.3-kontrakter og kørsels-/valideringsguide før `/speckit-tasks` og kodeimplementering.

### 2. AI-forslag vs. gruppens beslutning og verifikation
- **Hvad AI'en foreslog og planlagde:**  
  1. **4-trins sæt-låst genkendelsespipeline i separat klientproces (`scanner_adapter/`):** Isolering af `HanClinto/CollectorVision` (**AGPL-3.0**), skarphedsfiltrering (blur gate), samlernummer-OCR med sæt-filtreret opslag (`GET /api/v1/catalog/cards?set_code=...&card_number=...`), `N=3` multi-frame-bekræftelse samt sæt-begrænset visuel/manuel fallback uden for `backend/`, kombineret med server-side sætlås-validering ved `POST /api/v1/stream/cards`.  
  2. **Cardmarket-prisintegration via PokémonTCG.io v2 + 30-min. DB-cache og seed-fallback:** Brug af `CardPricingPort` med `Decimal` EUR→DKK-konvertering (`7.46`), `2.5s` timeout og fallback til cachet pris eller manuel `is_hit_override`.  
  3. **Global server-tilstand og komplet tilstandsmaskine i PostgreSQL:** Singleton-tabellen `system_settings` persisterer `bulk_threshold_dkk`, `vault_aging_days`, `active_bag_id` og `active_set_code` på tværs af genstarter (`Clarifications` Q3–Q4), mens `PATCH /api/v1/cards/{id}` retter fejlscanninger uden `OwnershipLog`-støj (`FR-010`) og `POST /api/v1/requests/cancel` frigiver uafsendte/ulåste anmodninger tilbage til `IN_VAULT` (`FR-014`).
- **Hvad gruppen besluttede og verificerede:**  
  - **Godkendt (AGPL-3.0 & sæt-låst pipeline):** At holde `CollectorVision`, webcam og OCR helt ude af FastAPI-backenden bevarer ren AGPL-3.0-licensafgrænsning, undgår Docker-USB-problemer og lukker genoptryksrisikoen (`SC-009`).  
  - **Godkendt (Pris-adapter & 30 min. cache):** Da direkte Cardmarket-appregistrering er begrænset for nye konti, leveres europæiske Cardmarket-priser via PokémonTCG.io v2 bag `CardPricingPort` med lokal seed-fallback.  
  - **Godkendt (PostgreSQL-invarianter):** Append-only trigger på `ownership_logs`, sletningsbeskyttelse på `card_items`, intet `box_id`/`placering`-felt på `inventory_bags`, og deterministisk `set_code`-udledning på `orders`.
- **Hvordan vi tjekkede, at agenten havde ret:**  
  Alle designartefakter (`research.md`, `data-model.md`, `contracts/swagger.json`, `contracts/external-integrations.md`, `quickstart.md` og `plan.md`) blev krydstjekket mod alle 4 punkter i `spec.md`'s `## Clarifications`, `FR-007a`–`FR-007c`, `SC-009`, alle 9 principper i `constitution.md` (`v1.1.0`), `Database_Inventory_Concept.md` samt SWA-kursets 10 fokusområder, og `contracts/swagger.json` blev syntax-valideret med `python3 -m json.tool`.

### 3. Rød tråd og metodebidrag
- **Kobling til Spec Kit & arkitektur:**  
  Phase 0 (`research.md`) og Phase 1 (`data-model.md`, `contracts/swagger.json`, `contracts/external-integrations.md`, `quickstart.md`, `plan.md`) binder **Systemudvikling** (klarlagt domænemodel → relationelt skema, tilstandsmaskiner og V-model testscenarier) direkte sammen med **Softwarearkitektur & IT-infrastruktur** (Claus' 10 fokusområder: 6-felts QA-scenarier, 3-lags Python + Ports & Adapters, OpenAPI-kontrakt, Docker Compose, RBAC/JWT og `.env`) og danner det direkte grundlag for `/speckit-checklist` og `/speckit-tasks`.


---

## 2026-12-01 — Fase: `tasks`

### 1. Udvalgt nøgleprompt / brugerintention
> *"/speckit-tasks"*

**Kort forklaring på valg:**  
Prompten nedbryder de godkendte designartefakter (`spec.md`, `plan.md`, `data-model.md`, `contracts/swagger.json` og `contracts/external-integrations.md`) til 73 afhængighedsordnede, eksekverbare opgaver i lodrette User Story-skiver (`T001`–`T073`), så hvert lag og hvert acceptkriterium kan implementeres og testes uafhængigt.

### 2. AI-forslag vs. gruppens beslutning og verifikation
- **Hvad AI'en foreslog i opgaveopdelingen:**  
  1. **Sikkerhed før forretningsfeatures (`Phase 3: US9` før `US1`–`US8`):** At lægge JWT/RBAC (`401`/`403`), GDPR-navneminimering og database-triggere (`ownership_logs`/`card_items`) som den første User Story-fase lige efter `Foundational`, så alle efterfølgende endpoints fra første færd bygges *fail-closed*.  
  2. **Spec-first `pytest` og ordrette DB-constraints:** At placere automatiserede unit- og integrationstests forud for implementeringsopgaver i samtlige faser (`constitution.md` Princip IX) og citere alle PostgreSQL-kolonneconstraints og triggers ordret fra `data-model.md` i `T007`.  
  3. **Sæt-låst 4-trins pipeline i `US3`:** At samle server-sætlås (`system_settings.active_bag_id` / `active_set_code`), kortrettelse (`FR-010`) og `scanner_adapter/` i den lodrette skive for `US3` (`T036`–`T045`).
- **Hvordan vi tjekkede, at agenten havde ret:**  
  `specs/001-digital-card-vault/tasks.md` blev valideret maskinelt med regex-tjek over alle 73 `- [ ]`-linjer (`T001`–`T073`), så alle Setup/Foundational/Polish-opgaver mangler `[US#]`-tag, alle User Story-opgaver bærer korrekt `[US#]`-tag og eksakt filsti, og ingen krav fra `spec.md` eller `contracts/swagger.json` er udeladt.

### 3. Rød tråd og metodebidrag
- **Kobling til Spec Kit & arkitektur:**  
  `tasks.md` omsætter V-modellens testniveauer (unit-tests af grænseværdier, API/DB-integrationstests, OpenAPI-kontraktparitet og `quickstart.md`-validering) og den 3-lagdelte arkitektur til konkrete arbejdspakker, der først krydstjekkes med `/speckit-analyze` og derefter afvikles i `/speckit-implement`.


---

## 2026-12-03 — Fase: `implement` (`T071` — OpenAPI-kontraktparitet)

### 1. Udvalgt nøgleprompt / brugerintention
> *"/speckit-implement T071"*

**Kort forklaring på valg:**  
`T071` omsætter `constitution.md` Princip IV, V og IX direkte til en automatiseret kvalitets-gate (`backend/tests/contract/test_openapi_sync.py`), der verificerer 1:1 paritet mellem den publicerede OpenAPI-kontrakt i Swagger UI (`spec/swagger.json`) og FastAPI's faktisk genererede OpenAPI-skema (`create_app().openapi()`).

### 2. AI-forslag vs. gruppens beslutning og verifikation
- **Hvad kontrakttesten afslørede (TDD Red-state):**  
  Da `test_openapi_sync.py` blev kørt uændret mod kodebasen før rettelser, fangede testen tre konkrete afvigelser mellem kontrakt og kode:  
  1. `GET /api/v1/health` returnerede både `200` (`{"status", "database"}`) og `503` (`ErrorResponse`) i koden (`main.py`), men manglede `response_model=HealthResponse` og `responses={503: {"model": ErrorResponse}}` på FastAPI-routen.  
  2. 14 endpoints med path-/query-parametre eller JSON-requestBodies returnerede i praksis HTTP `422` (`ErrorResponse` via `request_validation_handler`, allerede testet i `test_us1`–`test_us8`), men manglede `"422"` i `contracts/swagger.json` / `spec/swagger.json` — og 13 af dem manglede `422: {"model": ErrorResponse}` på route-dekorationen, så FastAPI lækkede standard-skemaet `HTTPValidationError` (`{"detail": [...]}`) i stedet for det ensartede `ErrorResponse`.  
  3. `docker-compose.yml` mountede `./spec:/spec:ro` ind i `swagger-ui`, men ikke ind i `backend`, hvilket ville forhindre `docker compose exec backend pytest -v` (`T073`) i at læse `/spec/swagger.json`.
- **Hvad der blev besluttet (afvisning af test-svækkelse til fordel for 1:1 synkronisering):**  
  I tråd med `constitution.md` Princip IX (*"AI må ikke rette egne lektier"* ved at slække på testkrav eller filtrere `422`/`503` væk i testen) blev testen fastholdt 100 % striks, mens `main.py`, de berørte route-moduler, `docker-compose.yml` samt `contracts/swagger.json` + `spec/swagger.json` (additivt efter *"tilføj, fjern aldrig"*) blev synkroniseret 1:1.
- **Hvordan vi tjekkede, at agenten havde ret:**  
  Verificeret med `pytest backend/tests/contract/test_openapi_sync.py backend/tests/unit -v` (`230 passed`), herunder eksakt match på samtlige 22 `/api/v1/`-stier, 30 HTTP-operationer, statuskoder, path-/query-parametre, Bearer-sikkerhedskrav, JSON-felter samt fravær af `HTTPValidationError` i FastAPI's genererede skema.

### 3. Rød tråd og metodebidrag
- **Kobling til Spec Kit & arkitektur:**  
  `T071` lukker kløften mellem **SWA Fokusområde 5 (REST API & OpenAPI)**, **Fokusområde 9 (Sikkerhed & ensartede fejlbeskeder)** og **Systemudvikling (kontrakttest i V-modellen)**: Enhver fremtidig ændring af en FastAPI-route eller DTO i `presentation/` fejler nu øjeblikkeligt i `pytest`, hvis `spec/swagger.json` og `contracts/swagger.json` ikke opdateres synkront.


---

## 2026-12-03 — Fase: `implement` (`T073` — Fuld Quickstart- & End-to-End-validering)

### 1. Udvalgt nøgleprompt / brugerintention
> *"/speckit-implement T073"*

**Kort forklaring på valg:**  
`T073` er den afsluttende produktions- og eksamens-gate for hele MVP'en. Prompten dokumenterer, hvordan hele den containeriserede 5-servicedrift (`docker compose up --build -d`), den komplette `pytest`-suite inde i `backend`-containeren, 3-lags arkitektur- og secret-audits samt samtlige 8 end-to-end scenarier fra `quickstart.md` §4 (inkl. `docker compose restart`-persistens) blev verificeret samlet mod kørende infrastruktur.

### 2. AI-forslag vs. gruppens beslutning og verifikation
- **Hvad der blev afdækket og rettet under container-verifikation:**  
  I `docker-compose.yml` mountede `backend` oprindeligt `./spec:/spec:ro`, men manglede et read-only mount af `./scanner_adapter:/scanner_adapter:ro`, som `backend/tests/unit/test_us3_stream_and_pipeline.py` og `test_us3_scanner_live_adapter.py` benytter til at teste 4-trins pipelinen og AST-verificere AGPL-3.0-procesgrænsen inde fra `/app` i containeren.
- **Arkitektonisk afvejning (godkendt):**  
  Ved at mounte `./scanner_adapter:/scanner_adapter:ro` på `backend` (uden at tilføje `/scanner_adapter` til `uvicorn`s `PYTHONPATH` eller `backend/pyproject.toml`) kan `docker compose exec -T backend pytest -v` afvikle samtlige scanner-unit-tests og AST-grænsechecks i containeren, samtidig med at `backend/src/vault/` bevarer **0** runtime- og import-afhængigheder til `scanner_adapter` eller `collectorvision`.
- **Hvordan vi tjekkede, at alt bestod:**  
  1. **Container-topologi (`docker compose up --build -d` & `docker compose ps`):** Alle 5 containere (`db` healthy uden host-eksponeret `:5432`, `shopify-mock` `:8001`, `backend` `:8000`, `frontend` `:8080`, `swagger-ui` `:8081`) kørte og svarede `200 OK`.  
  2. **Komplet testsuite (`docker compose exec -T backend pytest -v`):** **583 passed**, `0 failed`, `1 skipped` (det valgfrie `test_live_dewarp_uses_detection_result_with_real_opencv`-tjek, fordi `backend`-imaget bevidst er frit for OpenCV/AGPL-afhængigheder).  
  3. **3-lags import- & secret-audit:** `grep`-kontrol af `import`/`from`-linjer i `domain/`, `application/`, `presentation/` og `persistence/` gav `0` overtrædelser (`LAYER_IMPORTS_OK`), og secret-scan bekræftede at `.env` er untracked/ignoreret i `.gitignore`, `.env.example` er tom, og `0` secrets findes i kildekode, `Dockerfile`s eller browser-JS.  
  4. **Alle 8 Quickstart E2E-scenarier & `docker compose restart`-persistens:** Verificeret end-to-end fra `401`/`403` RBAC, idempotent Shopify-sync (`5 -> 0`), GDPR (`"Mads K."`) og `502`-fejløvelse over sequential `InventarID` + `50.8 × 38.1 mm` SVG QR-label, `scanner_adapter/collectorvision_adapter.py --simulate` (`--frames 3`, `--blur`, `--frames 1`, kryds-sæt afvisning), `FR-010`-rettelse (`1` `OwnershipLog`-række), `PATCH /settings` + `restart backend`, `DONATION`/`BUYBACK`/`TRADE` med delt ejerskab, `FR-014`-annullering, `REQUESTED -> PICKING -> SHIPPED` + auto-`EMPTY` samt 100 % uændret DB-tilstand efter fuld `docker compose restart`.

### 3. Rød tråd og metodebidrag
- **Kobling til Spec Kit & arkitektur:**  
  Med `T073` bestået er hele Spec Kit-kæden (`constitution.md` `v1.1.0` → `spec.md` → `plan.md` → `tasks.md` `T001`–`T073`) lukket og verificeret i kørende Docker-drift — med direkte dokumentation af V-modellens testniveauer (unit, API/DB-integration, OpenAPI-kontrakt og system-E2E) samt alle SWA-fokusområder.


---

## 2026-12-03–11 — Fase: `implement` (Phase 13–15: `T074`–`T095` — Produktgennemgang, Live-scanning, Kort-sortiment & Persisterede Bytteforslag)

### 1. Udvalgte nøgleprompts / brugerintention
> *"Implementér forbedringer fra manuel produktgennemgang (fler-sæts ordrelinjer, energikort, forenklet stream-flow, MJPEG-preview, korthistorik, søgbar kundedropdown), tilføj dynamisk `card_sets`-katalog med PackMedOs' 29 aktive sæt og upstream-import, persister bytteforslag i PostgreSQL, og forbedr full-art/ex OCR-præcision."*

**Kort forklaring på valg:**  
Efter den første fulde MVP-verifikation (`T073`) afdækkede gruppens manuelle gennemgang konkrete driftsbehov i både stream- og lagerarbejdsgangen. Denne udvidelsesrunde (`T074`–`T095`) viser, hvordan systemet videreudvikles styret og arkitekturkonsistent uden at bryde 3-lags grænser, AGPL-3.0-isolation eller eksisterende tests.

### 2. AI-forslag vs. gruppens beslutning og verifikation
- **Hvad der blev drøftet og besluttet af gruppen:**  
  1. **Sletning af fejlscannede kort under aktiv stream-pose vs. Princip III (`constitution.md` `v1.1.0` → `v1.2.0`):** Under live-test viste der sig behov for at kunne slette et fejl- eller dobbeltscannet kort, mens posen stadig er åben på streamen. I stedet for at svække den generelle sletningsbeskyttelse på lagerkort besluttede gruppen en præcis database-håndhævet grænse: `DELETE /api/v1/cards/{unik_kort_id}` samt PostgreSQL-triggerne `prevent_card_item_delete` og `prevent_ownership_log_mutation` tillader *udelukkende* sletning af et `IN_VAULT`-kort (og dets `INIT`-log), mens posen stadig er aktiv i `system_settings.active_bag_id` og kortet ingen efterfølgende ejerskabshændelser har. Så snart posen lukkes post-scanning, er kort og ejerskabslog permanent uforanderlige. Præciseringen blev eksplicit godkendt af gruppen og indskrevet i `constitution.md` (`v1.2.0`).
  2. **Dynamisk kortkatalog og ny `CatalogSourcePort` (`T088`, `T092`, `T093`):** I stedet for hardkodede sæt-lister i frontend blev udvidelser flyttet til `card_sets` (med `is_active` sortimentsstyring for PackMedOs' 29 aktive booster-sæt) og en ny udskiftelig domæneport `CatalogSourcePort` (`PokemonTcgCatalogAdapter` mod `PokemonTCG/pokemon-tcg-data`), mens bundlet offline-data (`card_sets.json`/`catalog_sets.json`) sikrer offline Docker-drift.
  3. **Persisterede bytteforslag (`T091`) & lokal dev/demo-testharness (`shop.html`):** Afventende bytteforslag blev flyttet fra browser-`localStorage` til ACID-sikrede PostgreSQL-tabeller (`trade_proposals` & `trade_proposal_offers`), og `frontend/public/shop.html` blev afgrænset som et lokalt dev/demo-testværktøj (på `ADMIN`-JWT) til afprøvning af `US7`/`US8`-endpoints uden at ændre MVP'ens produktionsscope.
- **Hvordan vi tjekkede, at implementeringen holdt:**  
  Verificeret gennem `T095`: `docker compose up --build -d`, `docker compose exec -T backend pytest -v` (**732 passed, 1 skipped, 0 failed** inkl. 6/6 OpenAPI-paritetstests i `test_openapi_sync.py`), AST-verifikation af 3-lags imports og AGPL-3.0-grænsen (`0` overtrædelser), `node --check` på `frontend/public/app.js` og `shop.js`, samt fuld `docker compose run --rm --build seed`-kørsel.

### 3. Rød tråd og metodebidrag
- **Kobling til Spec Kit & arkitektur:**  
  Udvidelserne demonstrerer, hvordan Ports & Adapters (`CatalogSourcePort`) og en eksplicit OpenAPI-kontrakt (`contracts/swagger.json` ↔ `spec/swagger.json`) gør det muligt at tilføje nye tabeller, endpoints og UI-flows (Kort-sortiment, upstream import, bytteforslag, full-art OCR) uden arkitekturskred og med fuld automatisk regressionsdækning.


---

## 2026-12-11 — Fase: `converge` (Før-aflevering synkronisering & konvergenskontrol)

### 1. Udvalgte nøgleprompts / brugerintention
> *"Before converging check if any of the changes to the system (see phase 13, etc) requires changes to plan.md, spec.md or other speckit documents."* → *"/speckit-converge"*

**Kort forklaring på valg:**  
Inden endelig konvergenskontrol bad gruppen om en fuld afvigelseskontrol mellem den opdaterede kodebase og samtlige Spec Kit-dokumenter, så dokumentation og kode er 100 % synkroniserede før eksamensaflevering.

### 2. AI-forslag vs. gruppens beslutning og verifikation
- **Afvigelser opdaget og løst før/under `converge`:**  
  1. **Spec Kit-synkronisering:** `spec.md`, `plan.md`, `data-model.md`, `contracts/external-integrations.md`, `quickstart.md` og `constitution.md` (`v1.2.0`) blev opdateret konsistent for `card_sets`/`FR-023`, `CatalogSourcePort`, `trade_proposals`, `shop.html` som dev-testharness, full-art/ex OCR og Princip III's præcisering for åben vs. lukket stream-pose.
  2. **Konvergensfund (`Phase 14: Convergence`, `T096`–`T097`):** `/speckit-converge` kontrollerede alle 23 `FR`-krav, 9 User Stories, 9 succeskriterier og alle 9 kerneprincipper i `constitution.md` (100 % bestået i kode og tests) og fangede to konkrete resterende punkter: manglende `prompt_log.md`-indlæg for Phase 13–15/converge (`T096`, Constitution Workflow Gate) samt en forældet konsoltekst (`"5 saet"`) i `seed_demo.py` (`T097`).
- **Hvordan vi tjekkede, at alt stemte:**  
  Begge konvergensopgaver (`T096`–`T097`) blev implementeret og verificeret mod kørende Docker-seed (`docker compose run --rm --build seed`), hvorefter alle opgaver i `tasks.md` (`T001`–`T097`) er afkrydset og kodebasen konvergeret 100 % mod specifikation, plan og constitution.

### 3. Rød tråd og metodebidrag
- **Kobling til Spec Kit & arkitektur:**  
  `/speckit-converge` lukker hele Spec Kit-livscyklussen (`constitution` → `specify` → `clarify` → `plan` → `checklist` → `tasks` → `analyze` → `implement` ↔ `converge`) og dokumenterer konkret, hvordan en uafhængig konvergenskontrol fanger selv mindre governance- og dokumentationsafvigelser, som ellers let overses ved manuel gennemgang.
