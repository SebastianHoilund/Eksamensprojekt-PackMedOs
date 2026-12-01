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
