<!--
Sync Impact Report
- Version change: 1.1.0 -> 1.2.0
- Modified principles:
  - III. Uforanderlig Sporbarhed og ACID-transaktioner: clarified that permanent delete protection on CardItem and OwnershipLog applies to cards in closed/finalized bags once they enter the inventory (post-scanning), whereas mis- or double-scanned IN_VAULT cards may be deleted while their bag is still open as the active stream bag (system_settings.active_bag_id) and has no subsequent ownership events.
- Modified sections: None
- Added sections: None
- Removed sections: None
- Affected downstream artifacts: specs/001-digital-card-vault/spec.md (FR-010), plan.md (Constitution Check & Phase 14), data-model.md (prevent_card_item_delete & prevent_ownership_log_mutation triggers), backend/src/vault/persistence/schema.sql.
-->
# Pack Med Os – Digitalt Kortlager Constitution

## Core Principles

### I. Logisk Ejerskab Adskilt fra Fysisk Placering (Vaulting-mønster)

Ejerskab og livscyklusstatus SKAL registreres logisk i databasen (Single Source of Truth) og være
fuldstændig adskilt fra den fysiske placering på reolen. Hver fysisk pose (`InventoryBag`) SKAL have
et unikt, strengt fortløbende `InventarID` (`auto-increment`) og MÅ ALDRIG have et `placering`- eller
`box_id`-felt i databasen. Poser sorteres implicit i den nyeste åbne fysiske kasse ud fra
`InventarID`, og fysiske poser åbnes eller flyttes KUN ved indlægning eller når kort fysisk forlader
lageret.

*Rationale:* Eliminerer manuel sortering på kundenavn, tillader fysisk komprimering af halvtomme
nabokasser uden IT-synkronisering, og muliggør digitale ejerskift (bytte, opkøb til store credit og
donation) uden fysisk håndtering.

### II. Streamen Kommer Først (Brugbarhed og Fejltolerance under Live-stream)

Systemet SKAL kunne betjenes i et browservindue ved siden af OBS uden at blokere eller forstyrre
værternes live-interaktion med chatten på Twitch. Hvis eksterne systemer som kortscanneren eller
pris-API'et er langsomme eller utilgængelige, SKAL systemet degradere kontrolleret (graceful
degradation) med en deterministisk manuel fallback-registrering, så streamen kan fortsætte uafbrudt.

*Rationale:* Live-underholdningen og værtsparrets nærvær er virksomhedens primære differentiering,
og OBS-samspil uden afbrydelser er ejernes eneste ufravigelige driftskrav.

### III. Uforanderlig Sporbarhed og ACID-transaktioner (NON-NEGOTIABLE)

Ingen oprettelse eller ændring af ejerskab må gennemføres uden en samtidig append-only registrering
i `OwnershipLog` (hvem, hvad, hvornår og hændelsestype) udført i én samlet ACID-databasetransaktion
i PostgreSQL. Så snart en pose er lukket efter scanning, og kortene er endeligt indgået i lageret
(post-scanning), MÅ rækker i `OwnershipLog` samt registrerede kort i lageret ALDRIG slettes eller
overskrives historisk; afsendte kort bevares med afsendt status, og virksomhedens opkøbte samt
donerede kort ejes af dedikerede systemkonti. *Præcisering for live-registrering:* Mens en pose
stadig er åben som den aktuelt aktive stream-pose under indscanning (`active_bag_id`), må en `ADMIN`
slette et fejl- eller dobbeltscannet `IN_VAULT`-kort (samt dets oprindelige `INIT`-post), såfremt
kortet ikke har øvrige ejerskabshændelser — så snart posen lukkes, er både kort og ejerskabslog
permanent uforanderlige og sletningsbeskyttede på databaseniveau.

*Rationale:* Erstatter op til 10 manuelle dobbelttjek med dokumenterbar dataintegritet og
garanterer, at fejl midt i et ejerskifte eller store-credit-opkøb ruller hele transaktionen tilbage
uden datatab.

### IV. 3-lags Python-arkitektur, Ports & Adapters og Dokumenteret REST API

Applikationen SKAL opbygges i en 3-lags Python-arkitektur (`presentation` → `application`/`domain` →
`persistence`), hvor afhængigheder (imports) udelukkende peger nedad — uden opadgående imports eller
genvejs-imports fra `presentation` direkte til `persistence`. Domænemodeller og forretningsregler
SKAL skrives i ren Python-standardbibliotekskode uden afhængigheder til web-framework eller
databasedriver. Al kommunikation med eksterne systemer (simuleret Shopify, kortkatalog/pris-API og
lokalt kortscannerværktøj) SKAL isoleres bag udskiftelige Ports & Adapters. REST API'et SKAL følge
ressourcebaserede konventioner (substantiver i flertal, sti-versionering `/api/v1/...`, korrekte
HTTP-metoder og statuskoder) og dokumenteres i en synkroniseret OpenAPI-specifikation med Swagger UI.

*Rationale:* Sikrer vedligeholdbarhed, testbarhed pr. lag og fuld udskiftelighed af eksterne
integrationer uden ændringer i domæne- og applikationskernen.

### V. Produktionsklarhed, Sikkerhed og Secrets uden for Koden

Alle beskyttede endpoints SKAL håndhæve fail-closed, stateless JWT-autentificering
(`401 Unauthorized` uden gyldig Bearer-token) og rollebaseret autorisation (`403 Forbidden` ved
utilstrækkelige rettigheder mellem de interne brugerroller). Alt input SKAL valideres ved
API-grænsen med konsistente, forståelige JSON-fejlsvar. Alle secrets (database-passwords,
JWT-nøgler, eksterne API-nøgler) SKAL udelukkende indlæses via miljøvariabler fra `.env` (ignoreret
i `.gitignore`, dokumenteret tom i `.env.example`) og MÅ ALDRIG committes i kode, `Dockerfile`,
`docker-compose.yml`, klient-JavaScript eller Git-historik.

*Rationale:* Opfylder eksamenskravet om en produktionsklar løsning uden sikkerhedshuller og
forhindrer eksponering af adgangsoplysninger i et offentligt tilgængeligt GitHub-repository.

### VI. Dataminimering og GDPR-efterlevelse

Systemet MÅ KUN gemme fornavn + efternavns forbogstav, Twitch-brugernavn og e-mailadresse om kunder
(dataminimering ved import). Kildekode, automatiske tests, seed-data, dokumentation og
GitHub-repository MÅ UDELUKKENDE indeholde syntetiske eller anonymiserede persondata.

*Rationale:* Afspejler virksomhedens etablerede GDPR-konvention under live-streams og overholder
dataetiske og juridiske krav til delte kodebaser og eksamensbilag.

### VII. Reproducerbar Lokal Docker-drift og Datapersistens

Hele systemet (backend, frontend, PostgreSQL, Swagger UI og simulerede eksterne services) SKAL kunne
bygges og startes lokalt med én kommando (`docker compose up --build`) uden afhængighed af
cloud-PaaS. Container-til-container-kald SKAL benytte Docker Compose-servicenavne (aldrig
`localhost` eller hardkodede IP-adresser), opstartsrækkefølge SKAL håndteres med `healthcheck` og
forbindelses-retry, og PostgreSQL-data SKAL overleve container-genstart via navngivne
Docker-volumes.

*Rationale:* Undgår løbende cloud-driftsudgifter i en omkostningsfølsom hobbyvirksomhed og sikrer,
at både ejere, eksterne udviklere og bedømmere kan afvikle løsningen deterministisk.

### VIII. Integration frem for Ændring af Eksisterende Systemer

Løsningen MÅ IKKE ændre eller erstatte Pack Med Os' eksisterende systemer (`Shopify`, `IEX` /
`e-conomic`, `OBS` eller køsystemet `shaft`), og betalings-, checkout-, moms- og regnskabslogik
ligger uden for systemets grænse. Tydelige Source of Truth-grænser SKAL håndhæves: Shopify ejer
købsordrer og betaling, mens det digitale kortlager ejer åbnede kort, poser, logisk ejerskab og
forsendelsesstatus.

*Rationale:* Respekterer virksomhedens fungerende salgs- og regnskabsflow og gør MVP'en enkel at
koble sammen med virksomhedens øvrige setup.

### IX. Spec-drevet QA, Deterministisk Logik og AI-disciplin (NON-NEGOTIABLE)

Alle forretningsregler, tilstandsskift og beregninger (herunder værdigrænser og store credit) SKAL
være 100 % deterministisk kode med eksakte numeriske typer (`Decimal` eller heltal — aldrig binær
`float` eller generativ AI). Eventuel stokastisk billedgenkendelse SKAL holdes lille og isoleret
uden for kernen med deterministisk validering. Hvert acceptkriterium i specifikationen SKAL dækkes
af mindst én automatiseret `pytest`-test (unit- eller API-integrationstest) udledt fra
specifikationen. En AI-agent MÅ ALDRIG ændre en tests forventede resultat for at få en fejlende test
til at bestå uden forudgående menneskelig godkendelse og tilsvarende opdatering af specifikationen.

*Rationale:* Forhindrer "vibe-coding", stille AI-opfundne forretningsregler og falsk tryghed ("AI må
ikke rette sine egne lektier"), så kodekvaliteten kan dokumenteres til produktion.

## Tekniske og Arkitektoniske Rammer

- **Web-framework, sprog og tests:** Python 3.12+ backend bygget med **FastAPI** og **Uvicorn**, hvor
  **Pydantic**-modeller udelukkende anvendes som HTTP wire-DTO'er i `presentation`-laget (aldrig i
  `domain`). Automatiserede unit- og API-integrationstests SKAL skrives med **`pytest`** og
  **`httpx` / `TestClient`**.
- **Database og persistens:** **PostgreSQL** (`postgres:16-alpine`) som relationel ACID-database med
  **rå parametriseret SQL** via `psycopg` / `psycopg_pool` (**ingen ORM**), så transaktionsgrænser,
  låsning og SQL-forespørgsler er eksplicitte og gennemskuelige.
- **Priscache vs. inventardata:** Markedspriser MÅ IKKE gemmes på det enkelte fysiske kort, men kun
  som kortlevet cache med tidsstempel (TTL) i opslagstabellen `CardCatalog`.
- **API-kontrakt og kompatibilitet:** Breaking ændringer i `/api/v1/` er forbudt uden versionsløft
  (`/api/v2/`); udvidelser af eksisterende endpoints SKAL følge *tilføj, fjern aldrig*-princippet, og
  OpenAPI-specifikationen (`spec/swagger.json`) SKAL holdes 1:1 synkroniseret med implementeringen.
- **Netværksadskillelse i Docker:** Kun nødvendige HTTP-porte må eksponeres mod host-maskinen;
  PostgreSQL må ikke eksponeres unødigt i produktionskonfiguration, og browser-klienter kalder kun
  publicerede host-porte, mens containere kalder hinanden via Docker DNS-servicenavne.
- **Afgrænsning (uden for MVP-scope):** Kundevendte brugerflader (portefølje/bytte/store credit UI),
  KPI-/Tableau-dashboards, automatisk valg af aktiv ordre fra `shaft` samt live OBS-overlay bygges
  ikke i MVP'en.

## Udviklingsworkflow og Kvalitets-Gates

- **Spec Kit-livscyklus:** Al udvikling SKAL følge kæden `constitution` → `specify` → `clarify` →
  `plan` → `checklist` → `tasks` → `analyze` → `implement` ↔ `converge`.
- **Menneskeligt ejerskab og konsistens:** Gruppen gennemgår og godkender alle AI-genererede
  artefakter og Pull Requests. Ændres krav, datamodel, API eller kode undervejs, SKAL ændringen
  opdateres konsistent på tværs af `spec.md`, `plan.md`, `tasks.md`, OpenAPI-specifikation og kode
  (verificeret med `/speckit-analyze` og `/speckit-converge`).
- **Verifikation af lag-afhængigheder:** Lag-afhængigheder SKAL verificeres ved at inspicere faktiske
  imports i koden (ikke kun mappenavne), så opadgående imports og genveje fanges før godkendelse.
- **Løbende AI-dokumentation til eksamensrapport (`eksamensarbejde/team/prompt_log.md`):** Ved
  afslutning af hver Spec Kit-fase (`constitution`, `specify`, `clarify`, `plan`, `tasks`,
  `implement`, `converge`) samt ved væsentlige arkitekturbeslutninger SKAL AI-agenten automatisk
  opdatere `eksamensarbejde/team/prompt_log.md` med:
  1. **Udvalgte nøgleprompts og kort forklaring:** Den centrale prompt eller brugerintention samt en
     kort forklarende beskrivelse af, *hvorfor* netop denne prompt/beslutning er udvalgt til
     rapporten, og hvad den skulle opnå.
  2. **AI-forslag vs. gruppens beslutning og verifikation:** Mindst én arkitektur- eller
     designbeslutning pr. relevant fase, hvor AI'en kom med et forslag, som gruppen enten
     **ændrede/afviste** eller **verificerede kritisk** — inkl. gruppens begrundelse og hvordan
     agentens påstand blev tjekket (fx mod `kravliste.md`, kursusmateriale, kode eller tests).
  3. **Rød tråd og metodebidrag:** Kort kobling mellem den aktuelle Spec Kit-artefakt
     (`constitution`, `spec`, `plan`, `tasks`), arkitekturen og hvordan AI blev anvendt i fasen
     (til direkte genbrug i rapportens metodeafsnit og fokusområde 10).

## Governance

Denne constitution er projektets øverste styringsdokument og har forrang over øvrige konventioner,
skabeloner og ad hoc-beslutninger. Enhver tilføjelse eller fravigelse kræver:
1. Eksplicit drøftelse og godkendelse i projektgruppen før ændring af kode eller specifikationer.
2. Opdatering af `.specify/memory/constitution.md` med begrundelse og konsekvensvurdering for
   berørte Spec Kit-artefakter (`spec.md`, `plan.md`, `tasks.md`).
3. Semantisk versionsopdatering (`MAJOR.MINOR.PATCH`):
   - **MAJOR:** Fjernelse eller bagudinkompatibel omdefinering af et kerneprincip eller styringskrav.
   - **MINOR:** Tilføjelse af nyt princip/afsnit eller væsentlig udvidelse af eksisterende krav.
   - **PATCH:** Sproglige præciseringer, stavefejl og ikke-semantiske forbedringer.
4. Ved hvert review, `/speckit-analyze` og `/speckit-converge` kontrolleres overholdelse af samtlige
   9 kerneprincipper.

**Version**: 1.2.0 | **Ratified**: 2026-11-30 | **Last Amended**: 2026-12-11
