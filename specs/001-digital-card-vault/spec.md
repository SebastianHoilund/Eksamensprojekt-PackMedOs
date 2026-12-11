# Feature Specification: Pack Med Os – Digitalt Kortlager (MVP)

**Feature Branch**: `001-digital-card-vault`  
**Created**: 2026-11-30  
**Status**: Draft  
**Input**: User description: "the system descriped in eksamensarbejde/team/systemudvikling/kravliste.md and user stories eksamensarbejde/team/systemudvikling/user_stories.md"

## Clarifications

### Session 2026-11-30

- Q: How should an administrator correct a mis-scanned card without deleting cards or altering ownership history? → A: Allow an `ADMIN` to update `univ_kort_id` or `inventar_id` (to another `ACTIVE` bag) while the card has status `IN_VAULT`, without deleting the card or adding an `OwnershipLog` entry (`OwnershipLog` tracks ownership events only).
- Q: What should happen to a card's status when a locked trade completes or when a pending shipment or trade request is cancelled? → A: Completing a `TRADE` returns the card to `IN_VAULT` under the new owner; an `ADMIN` can also cancel an unshipped `PENDING_SHIPMENT` or uncompleted `LOCKED_IN_TRADE` request to return affected cards to `IN_VAULT`.
- Q: Should the configurable bulk value threshold (default 10 kr.) and aging threshold (default 60 days) be persisted globally across system restarts, or supplied only per request? → A: Persist both thresholds globally so `ADMIN` updates survive restarts, while still allowing ad-hoc day-count overrides when viewing the overview.
- Q: Should the single currently active streaming bag be persisted on the server so the external card scanner automatically registers cards into it, or only selected in the browser? → A: Track the single currently active streaming bag on the server (set/closed by `ADMIN` in the browser UI); incoming scanner detections automatically register into that active bag (and are rejected if none is active), while explicit `InventarID` registration also remains supported.

### Session 2026-12-03 (Product Walkthrough Refinements)

- Q: How should mixed-set orders and per-bag set locks be modeled? → A: Store each ordered pack line (`set_code`, `product_title`, `pack_count`) in `order_items` under `orders`, and store `set_code` (plus optional `order_item_id`) on `inventory_bags`. An order may contain multiple sets, whereas each bag belongs to a single set (or `NULL`/`ALL` for mystery/custom bags) and auto-sets the stream set lock when opened.
- Q: Should creating more bags than the order's `pack_count` be blocked (`409`) or allowed with a warning? (D1) → A: Soft warning in UI: inform the operator when bags for the order already match or exceed `pack_count`, and ask for explicit confirmation to create an extra "custom" bag. The backend still permits creating the bag.
- Q: How should basic Energy cards and the Streamer catalog grid be populated? (D2) → A: Seed representative multi-set cards plus the 9 basic Energy cards (`set_code = 'ENERGY'`, `BULK`), and persist Pokémon TCG expansions in `card_sets` (initially seeded with PackMedOs' 29 active booster-pack sets with `is_active = TRUE` from `PokemonTCG/pokemon-tcg-data`, plus inactive sets preserved in PostgreSQL) so all UIs load sets and cards dynamically from the API (`GET /api/v1/catalog/sets`, `GET /api/v1/catalog/cards`). Energy cards are always permitted regardless of active set lock and displayed in a dedicated Energy bar inside the Streamer grid view.
- Q: How should assortment management, new Pokémon TCG sets, and pending customer trade proposals be handled? (Revisions 2, 2026-12-07) → A: (1) Provide a **"Kort-sortiment"** management modal in Warehouse (`Lager`) where `ADMIN` can toggle `is_active` per set (`PATCH /api/v1/catalog/sets/{set_code}`) without deleting cards in PostgreSQL, and discover/import new sets on demand from `PokemonTCG/pokemon-tcg-data` (`GET /api/v1/catalog/sets/upstream`, `POST /api/v1/catalog/sets/import`); (2) Persist pending customer trade proposals in PostgreSQL (`trade_proposals` & `trade_proposal_offers` via `/api/v1/trade-proposals`) instead of browser `localStorage`, atomically locking/releasing cards in `LOCKED_IN_TRADE`.
- Q: Should the local scanner expose a live camera preview in the Streamer UI? (D3) → A: Yes — the host-local `scanner_adapter` process may serve an optional local MJPEG preview stream (e.g. `http://localhost:8090/stream.mjpg` with detection/frame-streak overlay) consumed directly by the browser UI `<img>` (with graceful offline fallback), keeping `backend/` 100% free of AGPL-3.0 / CV imports. Document host setup in `manual_test_guide.md`.
- Q: Should `LOCKED_IN_TRADE` remain in the domain model, and how should the Warehouse Request UI work? (D4) → A: Keep `LOCKED_IN_TRADE` as two-step double-spend protection for pending trades (while immediate admin `TRADE` from `IN_VAULT` remains supported). Redesign the Warehouse Request UI under one unified header with `Forsendelse`, `Donation`, and `Frigiv låst kort`, a searchable customer dropdown (`GET /api/v1/users`), and dynamic bag/card selection for the chosen customer (zero manual UUID entry).
- Q: What Warehouse Search & Picklist UX gaps were found? → A: (1) Default Warehouse view displays browsable tables for **All Bags** and **All Cards** immediately on load; (2) Bag lookup header shows the **original owner** alongside `OriginalOrderID`; (3) Clicking any unique card opens an **ownership history modal** (`GET /api/v1/cards/{unik_kort_id}/history`); (4) Picklist opens as a **modal/popup** instead of an inline block below the fold.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Automatisk ordrehentning fra webshop (Priority: P1)

Som lageransvarlig vil jeg have kundeordrer hentet automatisk fra webshoppens ordrekilde, så jeg slipper for manuel indtastning, og så kunder og ordrer straks er klar til live-åbning af pakker. *(Dækker US-01 / FR-02)*

**Why this priority**: Uden indlæste ordrer og kunder kan der ikke oprettes inventarposer eller registreres kort under stream. Manuel ordreoprettelse er bevidst fravalgt, da webshoppen alligevel er nede ved ordrekilde-nedetid.

**Independent Test**: Kan testes uafhængigt ved at synkronisere nye ordrer fra den simulerede ordrekilde og verificere, at både ordre og dataminimeret kundeprofil oprettes korrekt uden dubletter ved gentagen synkronisering.

**Acceptance Scenarios**:

1. **Given** den simulerede ordrekilde har nye kundeordrer med kundenavn, Twitch-brugernavn, e-mail og bestilte pakker (inkl. udvidelse/sæt når angivet på ordrelinjerne), **When** ordresynkronisering udløses (manuelt eller periodisk), **Then** oprettes ordren (inkl. eventuel sætinformation) og en tilknyttet kundeprofil (dataminimeret til fornavn + efternavns forbogstav, Twitch-brugernavn og e-mail) uden at skabe dubletter ved gentagne kørsler.
2. **Given** den simulerede ordrekilde er utilgængelig eller returnerer fejl, **When** systemet forsøger at hente ordrer, **Then** vises en tydelig fejlbesked til brugeren, eksisterende ordrer og kunder forbliver urørte, og der oprettes ingen halve eller duplikerede poster.

---

### User Story 2 - Oprettelse af inventarpose med fortløbende Inventar ID, label og implicit placering (Priority: P1)

Som lageransvarlig eller streamer vil jeg oprette én eller flere inventarposer på en eksisterende ordre, få tildelt et unikt, fortløbende Inventar ID og udskrive en label med QR-kode og tekst, så posen kan lægges direkte i den nyeste åbne fysiske kasse uden manuel placeringssporing. *(Dækker US-02, US-05 / FR-03, FR-06)*

**Why this priority**: Det fortløbende Inventar ID er selve kernen i vaulting-mønsteret, som adskiller logisk ejerskab fra fysisk placering og fjerner manuel sortering efter kundenavn.

**Independent Test**: Kan testes uafhængigt ved at oprette flere poser til en eksisterende ordre, verificere strengt fortløbende Inventar ID med aktiv status, generere en printbar label i det aftalte labelformat og bekræfte, at systemet ikke gemmer fysiske placeringsfelter.

**Acceptance Scenarios**:

1. **Given** en eksisterende ordre i systemet, **When** en godkendt medarbejder opretter en pose på ordren (før eller under stream), **Then** genereres et unikt, strengt fortløbende Inventar ID med posestatus `ACTIVE`, og en printbar label med Inventar ID (som både QR-kode og læsbar tekst) samt det oprindelige ordrenummer gøres klar i formatet 50,8 × 38,1 mm.
2. **Given** en ordre har behov for flere fysiske poser, **When** der oprettes endnu en pose på samme ordre, **Then** får den nye pose næste fortløbende Inventar ID og knyttes til samme ordre.
3. **Given** et ugyldigt eller ikke-eksisterende ordrenummer angives, **When** en bruger forsøger at oprette en pose, **Then** afvises oprettelsen med en tydelig fejlbesked, og der tildeles intet Inventar ID.
4. **Given** halvtomme fysiske kasser på lagerreolen komprimeres fysisk, mens rækkefølgen af Inventar ID bevares, **When** lageransvarlig fortsætter arbejdet i systemet, **Then** kræves ingen opdatering i systemet, fordi fysisk placering udelukkende udledes implicit af det fortløbende Inventar ID.

---

### User Story 3 - Live-registrering af kort i aktiv pose med sæt-låst genkendelsespipeline og manuel fallback (Priority: P1)

Som streamer vil jeg vælge én aktiv pose ad gangen i et browservindue ved siden af stream-opsætningen — med automatisk forudvalgt sætlås ud fra ordrens Pokémon TCG-udvidelse — og lade kort registreres automatisk via en sæt-låst genkendelsespipeline (med prisopslag og bulk/hit-klassificering), så genoptryk fra forkerte sæt undgås, registreringen ikke forstyrrer live-streamen, og der spares lagertid efterfølgende. *(Dækker US-03, US-04 / FR-04, FR-13)*

**Why this priority**: Hurtig, præcis og fejltolerant kortregistrering under live-stream er virksomhedens primære forretningskrav og lukker kernen af de manuelle flaskehalse.

**Independent Test**: Kan testes uafhængigt ved at vælge en aktiv pose fra en ordre med kendt udvidelse, bekræfte automatisk sætlås (samt manuelt skift til andet sæt eller `"All Sets / Auto"`), afprøve genkendelsespipelinen (kortisolering, perspektivudretning, frasortering af uskarpe billeder, samlernummer-OCR med sæt-filtreret opslag, multi-frame-bekræftelse samt visuel/manuel fallback inden for sættet) og verificere oprettelse af korteksemplar, klassificering som bulk eller hit samt logføring af oprindeligt ejerskab.

**Acceptance Scenarios**:

1. **Given** streameren vælger en aktiv pose knyttet til en ordre med en kendt Pokémon TCG-udvidelse, **When** posen aktiveres i streamerens web-UI, **Then** forudvælges og låses det aktive sæt automatisk ud fra ordrens sætinformation, mens streameren stadig kan overstyre sættet manuelt eller vælge `"All Sets / Auto"` til løse enkeltkort.
2. **Given** en aktiv pose og en aktiv sætlås er valgt, og et kort vises i live-kamerafeedet, **When** genkendelsespipelinen isolerer kortets kanter, perspektivudretter kortet, frasorterer uskarpe billeder, aflæser nederste samlernummer (fx `045/165`) samt kortnavn via OCR og opnår ensartet identifikation på tværs af flere på hinanden følgende billeder, **Then** slås kortet udelukkende op i det aktuelt låste sæts kortkatalog (så genoptryk eller delt illustration fra andre sæt aldrig kan returneres), kortet oprettes i posen med ordrens kunde som nuværende ejer og status `IN_VAULT`, ejerskabet logføres som `INIT`, og kortet markeres som `hit` eller `bulk` ud fra den aktuelle værdigrænse (standard 10 kr.).
3. **Given** et gyldigt, perspektivudrettet kort ikke kan læses sikkert med OCR, **When** genkendelsespipelinen håndterer kortet under aktiv sætlås, **Then** falder systemet tilbage til visuel lighedsmatching begrænset strengt til kandidater i det aktuelt låste sæt — og hvis match stadig er usikkert, markeres kortet til hurtigt manuelt valg fra det låste sæt.
4. **Given** en aktiv pose er valgt, **When** streameren vil skifte til næste pose, **Then** afsluttes/lukkes den nuværende aktive pose før næste pose vælges, uden behov for et ekstra QR-scan ved indlægning på lager.
5. **Given** ingen aktiv pose er valgt, eller kortidentifikatoren er ukendt, **When** en registrering forsøges, **Then** afvises registreringen med en tydelig fejlbesked, og der oprettes intet kort uden tilknyttet pose.
6. **Given** kortscanneren eller den eksterne priskilde er utilgængelig, **When** et kort skal registreres under stream, **Then** kan streameren registrere kortet manuelt (filtreret på det aktive sæt eller på tværs af sæt), så streamen fortsætter uden afbrydelse.
7. **Given** lageransvarlig ønsker at justere værdigrænsen for bulk/hits, rette en fejlregistrering på et kort med status `IN_VAULT`, eller fjerne et fejl-/dobbeltscannet kort mens posen stadig er åben på streamen, **When** værdigrænsen opdateres, kortets katalogreference (`univ_kort_id`) / pose (`inventar_id` til en anden `ACTIVE` pose) rettes, eller kortet slettes før posen lukkes, **Then** anvendes den nye grænse på efterfølgende klassificeringer, in-place rettelser opdateres uden ny post i ejerskabsloggen, og sletning fjerner kun kort i den aktuelt åbne stream-pose (`active_bag_id`) uden efterfølgende ejerskabshistorik (mens alle kort i lukkede poser er permanent sletningsbeskyttede).

---

### User Story 4 - Søgning efter pose eller kunde med fuldt indholds- og ejerskabsoverblik (Priority: P1)

Som lageransvarlig vil jeg kunne søge via Inventar ID (indtastet eller via QR-scan) eller via kunde (navn/Twitch-navn) samt filtrere på status, så jeg hurtigt kan se indhold og aktuelt ejerskab uden at åbne den fysiske pose. *(Dækker US-06 / FR-07)*

**Why this priority**: Eliminerer fysisk gennemgang af poser og kasser og er forudsætningen for både kundeservice og plukning, særligt når en pose indeholder kort med flere forskellige ejere efter bytte eller donation.

**Independent Test**: Kan testes uafhængigt ved at søge på et eksisterende Inventar ID med delt ejerskab og på en specifik kunde samt anvende statusfiltre, og verificere korrekte, adskilte visninger.

**Acceptance Scenarios**:

1. **Given** en pose med et kendt Inventar ID indeholder kort, hvor ejerskabet er delt mellem flere ejere, **When** lageransvarlig søger på Inventar ID (eller scanner posens QR-kode), **Then** vises posens status (`ACTIVE` eller `EMPTY`), det oprindelige ordrenummer samt alle kort i posen med kortdetaljer (navn, sæt, nummer, variant) og hvert korts aktuelle ejer og status.
2. **Given** en kunde ejer kort fordelt på én eller flere poser (herunder poser med delt ejerskab), **When** lageransvarlig søger på kundens navn eller Twitch-navn, **Then** vises udelukkende kundens egne kort sammen med hvilket Inventar ID hvert kort ligger i og kortets status.
3. **Given** der findes poser og kort i forskellige livscyklusstatusser, **When** lageransvarlig filtrerer søgningen på posestatus (`ACTIVE`/`EMPTY`) eller kortstatus (på lager, afsendt, doneret), **Then** indsnævres resultatet tilsvarende.
4. **Given** lageransvarlig søger på et ikke-eksisterende Inventar ID eller en ukendt kunde, **When** søgningen udføres, **Then** returneres et tomt resultat eller en tydelig "ikke fundet"-besked uden fejl.

---

### User Story 5 - Enkelt lageroverblik over kort på lager og liggetid (Priority: P1)

Som lageransvarlig vil jeg se et enkelt, graf-frit overblik over kort på lager (`IN_VAULT`), aktive poser, berørte kunder og kort der har ligget længere end en konfigurerbar grænse (standard 60 dage), så vi kan følge op med kunder om forsendelse. *(Dækker US-07 / FR-08)*

**Why this priority**: Giver lageransvarlig operationelt overblik over glemte eller længe opbevarede kort uden at introducere uønskede KPI-dashboards.

**Independent Test**: Kan testes uafhængigt ved at oprette kort med forskellige oprettelsesdatoer og statusser (`IN_VAULT`, `SHIPPED`, `ACTIVE`/`EMPTY` poser) og verificere optællinger samt filtrering på liggetid.

**Acceptance Scenarios**:

1. **Given** der findes både kort på lager (`IN_VAULT`) i `ACTIVE` poser, afsendte kort (`SHIPPED`) og tomme poser (`EMPTY`), **When** lageransvarlig åbner lageroverblikket, **Then** vises en enkel liste og nøgletal (uden grafer) for kort med status `IN_VAULT`, antal aktive poser og berørte kunder — mens `EMPTY`-poser udelades.
2. **Given** lageroverblikket er åbent med standardfilteret på 60 dages liggetid (eller en brugerjusteret grænse på X dage), **When** filteret anvendes, **Then** vises kun kort med status `IN_VAULT`, der har ligget på lager i mere end X dage, sammen med ejer og Inventar ID.
3. **Given** ingen kort på lager overstiger den valgte liggetidsgrænse, **When** filteret anvendes, **Then** vises 0 resultater pænt uden fejl.

---

### User Story 6 - Anmodninger, forsendelse, donation og plukliste med automatisk tømning (Priority: P1)

Som lageransvarlig vil jeg registrere anmodninger (forsendelse, donation, bytte eller store credit) på en hel pose eller udvalgte kort, danne en plukliste grupperet efter Inventar ID og markere kort som afsendt eller doneret, så fysisk udtagning og ejerskab altid er sporbare, og tømte poser automatisk markeres `EMPTY`. *(Dækker US-08, US-09 / FR-09, FR-11)*

**Why this priority**: Fuldender kortets fysiske livscyklus fra lager til kunde eller donation og forhindrer dobbeltbehandling af det samme kort.

**Independent Test**: Kan testes uafhængigt ved at oprette en forsendelses- eller donationsanmodning på udvalgte kort og på en hel pose, generere en plukliste i UI, bekræfte afsendelse/donation og verificere kortstatus, ejerskabslog og posestatus (`ACTIVE` vs. `EMPTY`).

**Acceptance Scenarios**:

1. **Given** en pose eller udvalgte kort har status `IN_VAULT`, **When** der registreres en forsendelses- eller bytteanmodning, **Then** låses de berørte kort i henholdsvis `PENDING_SHIPMENT` eller `LOCKED_IN_TRADE`, så de ikke kan indgå i en ny modstridende anmodning.
2. **Given** et kort allerede har status `LOCKED_IN_TRADE`, `PENDING_SHIPMENT` eller `SHIPPED`, **When** en ny anmodning forsøges registreret på kortet, **Then** afvises anmodningen med en tydelig konfliktbesked, og kortets tilstand forbliver uændret.
3. **Given** en eller flere forsendelser er klar til plukning, **When** lageransvarlig åbner pluklisten i brugerfladen, **Then** grupperes pluklisten efter Inventar ID og viser enten *"Tag hele pose #ID"* (hvis alle tilbageværende kort i posen skal ud) eller de specifikke kort med navn, sæt, nummer, variant og billede.
4. **Given** en forsendelse bekræftes afsendt, **When** afsendelsen gennemføres, **Then** skifter de valgte kort status til `SHIPPED` (uden nogensinde at blive slettet), hændelsen logføres i ejerskabsloggen, og hvis det sidste tilbageværende kort i en pose forlader posen, skifter posen automatisk status til `EMPTY`; hvis der stadig er kort tilbage i posen, forbliver posen `ACTIVE`.
5. **Given** et eller flere kort med status `IN_VAULT` doneres, **When** donationen gennemføres, **Then** overføres ejerskabet atomisk til donationskontoen (`SYSTEM_DONATION`) med samtidig logføring (`DONATION`), mens kortene forbliver med status `IN_VAULT`, indtil de eventuelt plukkes og afsendes samlet.

---

### User Story 7 - Kundeportefølje-data og historik (Priority: P2)

Som kunde (via en fremtidig kundeportefølje) vil jeg have adgang til mine aktuelle kort på lager samt historik over tidligere trukne og afsendte kort inklusiv kortdetaljer og senest indhentede markedsværdi. *(Dækker US-10 / FR-10 — kun forretningslogik/datalevering i MVP, ingen kundevendt brugerflade)*

**Why this priority**: Gør det muligt senere at tilkoble en kundevendt portefølje uden at ændre kernesystemet, men kan vente efter det interne lager- og streamflow fungerer.

**Independent Test**: Kan testes uafhængigt ved at forespørge en kundes porteføljedata og verificere, at både aktive lagerkort (`IN_VAULT`) og historiske afsendte kort (`SHIPPED`) returneres med kortdetaljer og cachet værdi, samt at fremmede kunders kort ikke udleveres uautoriseret.

**Acceptance Scenarios**:

1. **Given** en kunde har både kort på lager (`IN_VAULT`) og tidligere afsendte kort (`SHIPPED`), **When** kundens porteføljedata forespørges med gyldig adgang, **Then** returneres både kundens aktuelle lagerkort og historik over tidligere trukne/afsendte kort beriget med kortnavn, sæt, nummer, variant, billede og senest cachede markedsværdi.
2. **Given** en uautoriseret bruger eller en bruger uden ret til at tilgå en anden kundes data forespørger kundens kort, **When** forespørgslen modtages, **Then** afvises adgangen uden at udlevere kundedata.

---

### User Story 8 - Digital ejerskabsoverdragelse (bytte) og opkøb til store credit (Priority: P2)

Som lageransvarlig vil jeg kunne gennemføre ejerskabsoverdragelse mellem to kunder (bytte) eller markere et kort som solgt til virksomheden for store credit uden fysisk håndtering af posen, så ejerskab, historik og store credit altid stemmer. *(Dækker US-11 / FR-12 — kun forretningslogik i MVP)*

**Why this priority**: Realiserer den strategiske værdi af logisk ejerskab uden fysisk flytning, men bygger oven på kernefunktionerne for poser, kort og ejerskabslog.

**Independent Test**: Kan testes uafhængigt ved at gennemføre en bytteoverdragelse mellem to kunder samt et opkøb til virksomhedskontoen (`SYSTEM_COMPANY`) og verificere opdateret ejer, `+1` store credit til kunden, uændret poseplacering samt atomisk rollback ved fejl.

**Acceptance Scenarios**:

1. **Given** et kort har status `IN_VAULT` eller `LOCKED_IN_TRADE`, **When** ejerskabet overdrages til en anden kunde (`TRADE`), **Then** opdateres kortets nuværende ejer, og hændelsen logføres i ejerskabsloggen i én samlet atomisk handling uden nogen fysisk ændring af posen.
2. **Given** et kort har status `IN_VAULT` eller `LOCKED_IN_TRADE`, **When** kortet sælges til virksomheden for store credit (`BUYBACK`), **Then** overføres ejerskabet til virksomhedens systemkonto (`SYSTEM_COMPANY`), kundens `store_credit`-saldo øges med `1`, og hændelsen logføres i ejerskabsloggen i én samlet atomisk handling.
3. **Given** et kort allerede er `SHIPPED`, eller der opstår en fejl midt under ejerskiftet, **When** overdragelsen forsøges, **Then** afvises handlingen og samtlige ændringer rulles tilbage, så ejer, saldo og ejerskabslog forbliver fuldstændig konsistente.

---

### User Story 9 - Rollebaseret adgangskontrol, dataminimering og revisionsspor (Priority: P1)

Som systemejer vil jeg sikre, at kun godkendte interne brugere med `ADMIN`-rolle kan udføre lager- og streamhandlinger i systemet, at ikke-administratorer (fx `CUSTOMER`) ikke kan tilgå interne funktioner eller fremmede kunders data, at kundedata minimeres efter gældende konvention, og at al ejerskabshistorik bevares uforanderligt på tværs af genstarter. *(Dækker US-12 / NFR-02, NFR-03, NFR-04, NFR-05)*

**Why this priority**: Sikkerhed, GDPR-dataminimering og sporbarhed er grundlæggende drifts- og godkendelseskrav for hele MVP'en.

**Independent Test**: Kan testes uafhængigt ved at afprøve uautoriserede kald, kald med en ikke-`ADMIN`-rolle mod beskyttede interne funktioner, import af fuldt kundenavn (verificere dataminimering) samt kontrol af at ejerskabslog aldrig kan slettes eller overskrives.

**Acceptance Scenarios**:

1. **Given** en bruger ikke er logget ind eller har en ugyldig/udløbet adgangsgodkendelse, **When** brugeren forsøger at tilgå en beskyttet funktion, **Then** afvises handlingen øjeblikkeligt.
2. **Given** en bruger er logget ind uden `ADMIN`-rolle (fx med rollen `CUSTOMER`), **When** brugeren forsøger at udføre en intern lager- eller streamhandling (fx poseoprettelse, kortregistrering, forsendelse, donation, ændring af grænser eller opslag i en anden kundes kort), **Then** afvises handlingen med besked om manglende rettigheder.
3. **Given** en ordre fra ordrekilden indeholder kundens fulde efternavn, **When** kunden oprettes i kortlageret, **Then** gemmes udelukkende fornavn + efternavns forbogstav, Twitch-brugernavn og e-mailadresse.

---

### Edge Cases

- **Dobbelt-import af samme ordre**: Hvis den samme webshop-ordre synkroniseres mere end én gang, oprettes ingen dublet af hverken ordre eller kunde.
- **Kortscanner eller priskilde er langsom/utilgængelig under live-stream**: Streameren kan registrere kortet manuelt med kortidentifikator/detaljer (gerne filtreret på det aktive sæt), så live-streamen ikke blokeres; hvis priskilden er nede, registreres kortet uden opdateret pris (senest cachede pris anvendes hvis den findes, ellers ukendt pris med mulighed for manuel bulk/hit-markering).
- **Uskarpe billeder eller bevægelse foran kameraet**: Uskarpe billeder kasseres før kortgenkendelse, og enkeltstående ustabile genkendelser låses ikke — et kort registreres først ved ensartet identifikation over flere på hinanden følgende billeder.
- **Genoptryk eller delt illustration på tværs af udvidelser**: Når en aktiv sætlås er valgt, udelukkes kort fra andre udvidelser både ved samlernummer-OCR-opslag og ved visuel ligheds-fallback, så forkerte genoptryk aldrig kan returneres.
- **Ordre uden entydig udvidelse eller løse enkeltkort**: Hvis en ordre ikke angiver et entydigt sæt (eller indeholder blandede pakker/løskort), kan streameren manuelt vælge aktivt sæt eller skifte til `"All Sets / Auto"` i streamerens web-UI.
- **OCR-fejl på gyldigt udrettet kort**: Hvis samlernummer/kortnavn ikke kan aflæses via OCR på et gyldigt, perspektivudrettet kort, falder pipelinen tilbage til sæt-begrænset visuel lighedsmatching eller markerer kortet til hurtigt manuelt valg fra det aktive sæt.
- **Delt ejerskab i samme pose**: En pose oprindeligt oprettet på én ordre kan efter bytte eller donation indeholde kort ejet af flere forskellige brugere; kundesøgning må kun vise den pågældende kundes egne kort, og plukning af én kundes kort må ikke markere posen som `EMPTY`, så længe andre ejeres kort stadig ligger i posen.
- **Sidste kort forlader en pose**: Når det sidste tilbageværende kort i en pose skifter til `SHIPPED`, markeres posen automatisk som `EMPTY`, også selvom udtagningen skete over flere separate forsendelser.
- **Samtidig eller modstridende anmodning**: Et kort der allerede er `LOCKED_IN_TRADE`, `PENDING_SHIPMENT` eller `SHIPPED` må aldrig kunne anmodes, byttes, doneres eller opkøbes igen.
- **Ugyldigt input på konfigurerbare grænser**: Negative værdier for bulk-værdigrænse eller liggetidsfilter (dage) afvises med en forståelig valideringsfejl.
- **Skift af aktiv pose under stream**: Der må kun være én aktiv pose valgt ad gangen; forsøg på at scanne et kort uden en valgt aktiv pose afvises uden at oprette forældreløse kort.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001 (Ordrehentning)**: Systemet SKAL automatisk kunne hente kundeordrer fra en simuleret webshop-ordrekilde med samme datastruktur som den eksisterende webshop, oprette ordrer inkl. individuelle pakkelinjer (`order_items` med `set_code` og antal pakker pr. sæt til blandede ordrer) og kunder idempotent (uden dubletter) samt vise en tydelig fejl ved utilgængelighed uden manuel ordre-fallback.
- **FR-002 (Dataminimering ved import)**: Systemet SKAL ved import og lagring af kundedata udelukkende gemme fornavn + efternavns forbogstav, Twitch-brugernavn og e-mailadresse.
- **FR-003 (Poseoprettelse og Inventar ID)**: Systemet SKAL lade godkendte medarbejdere oprette én eller flere inventarposer knyttet til en eksisterende ordre (med posens eget `set_code` og valgfri `order_item_id`), hvor hver pose tildeles et unikt, strengt fortløbende `InventarID` med startstatus `ACTIVE`. Hvis ordren allerede har poser svarende til antallet af bestilte pakker, SKAL brugerfladen vise en blød advarsel og bede om bekræftelse før en ekstra "custom" pose oprettes.
- **FR-004 (Label-generering)**: Systemet SKAL kunne vise og forberede udskrivning af en label for hver pose i formatet 50,8 × 38,1 mm indeholdende `InventarID` (som både QR-kode og læsbar tekst) samt det oprindelige ordrenummer.
- **FR-005 (Implicit fysisk placering)**: Systemet MÅ IKKE gemme eller kræve fysisk placerings- eller kasseinformation på inventarposer, da fysisk placering udelukkende udledes deterministisk af det fortløbende `InventarID`.
- **FR-006 (Aktiv pose-styring, forenklet Streamer-flow, ordrehistorik og aktiv sætlås)**: Systemet SKAL spore den ene aktuelt aktive stream-pose og den aktuelt låste Pokémon TCG-udvidelse centralt på serveren og kræve, at den aktive pose lukkes før en ny vælges. Streamer-brugerfladen SKAL tilbyde en overskuelig ordrekø med en **"▶ Start kø"**-knap ind til et forenklet Live Stream-UI (mens færdigåbnede ordrer uden resterende pakker flyttes til en separat **Ordrehistorik** sorteret nyeste først og grupperet efter åbningsdato): vælg ordre → se ordrens pakker opdelt pr. sæt → vælg en pakke (hvor posen automatisk oprettes og aktiveres med pakkens `set_code`, hvis den ikke allerede findes) → vis alle tilgængelige kort i det valgte sæt (hentet dynamisk fra katalog-API'et) som et visuelt billed-grid + fast Energikort-række + valgfrit lokalt live kamera-preview (`MJPEG` fra `scanner_adapter`) → luk pose og vælg næste pakke i samme ordre før næste ordre vælges. Basis-energikort (`set_code = 'ENERGY'`) SKAL altid være tilladt uanset aktiv sætlås. Indgående kortscanninger fra genkendelsespipelinen SKAL automatisk registreres i den aktuelt aktive pose (og afvises hvis ingen pose er aktiv), mens direkte registrering mod et eksplicit `InventarID` fortsat understøttes.
- **FR-007 (Sæt-låst kortgenkendelsespipeline og registrering)**: Systemet SKAL erstatte ubegrænset visuel matching mod hele kataloget med en sæt-låst genkendelsespipeline, der leverer et bekræftet korts universelle identifikator (`univ_kort_id`) til kortlageret (via et afkoblet integrationsled), slår kortets stamdata og senest cachede pris op i kortkataloget, opretter kortet i den valgte aktive pose med ordrens kunde som ejer og status `IN_VAULT`, samt logfører ejerskabet som `INIT`:
  - **FR-007a (Kortisolering, perspektivudretning og skarphedsfiltrering)**: Genkendelsespipelinen SKAL detektere kortets kanter i live-kamerafeedet, perspektivudrette det isolerede kort og kassere uskarpe billeder, før genkendelse forsøges.
  - **FR-007b (Samlernummer-OCR og sæt-filtreret opslag)**: Genkendelsespipelinen SKAL udtrække det nederste samlernummer (fx `045/165`) og kortnavn via OCR og opslå kortet strengt mod det aktuelt låste sæts kortkatalog (medmindre `"All Sets / Auto"` er valgt), så genoptryk eller delte illustrationer fra andre udvidelser aldrig kan returneres.
  - **FR-007c (Multi-frame-bekræftelse og sæt-begrænset fallback)**: Genkendelsespipelinen SKAL kræve ensartet identifikation på tværs af flere på hinanden følgende billeder, før et scanresultat låses og registreres. Hvis OCR fejler på et gyldigt, perspektivudrettet kort, SKAL pipelinen falde tilbage til visuel lighedsmatching begrænset strengt til kandidater i det aktuelt låste sæt, eller markere kortet til hurtigt manuelt valg fra det aktive sæt.
- **FR-008 (Manuel fallback ved ekstern nedetid)**: Systemet SKAL tilbyde manuel kortregistrering, hvis den eksterne kortscanner eller priskilde er utilgængelig, så live-streamen kan fortsætte uden afbrydelse.
- **FR-009 (Pris-cache i kortkatalog)**: Systemet SKAL udelukkende gemme markedspriser som en kortlevet cache med tidsstempel (fx 30 minutter) på kortkataloget og MÅ ALDRIG gemme priser på det enkelte fysiske korteksemplar.
- **FR-010 (Bulk vs. hit-klassificering, rettelse og sletning under åben stream-pose)**: Systemet SKAL registrere alle scannede kort individuelt som separate korteksemplarer (`CardItem`), automatisk klassificere hvert kort som `bulk` (under værdigrænsen) eller `hit` (på eller over værdigrænsen) ud fra en konfigurerbar værdigrænse (standard 10 kr.) og lade en administrator (`ADMIN`) ændre værdigrænsen samt rette fejlregistreringer på `IN_VAULT`-kort ved at opdatere `univ_kort_id` eller `inventar_id` (til en anden `ACTIVE` pose) uden sletning og uden ekstra post i `OwnershipLog`. Mens kortets pose stadig er den aktuelt åbne stream-pose (`system_settings.active_bag_id`), kortet har status `IN_VAULT` og kun har sin oprindelige `INIT`-hændelse, SKAL en `ADMIN` desuden kunne slette et fejl-/dobbeltscannet kort helt (`DELETE /api/v1/cards/{unik_kort_id}`); så snart stream-posen lukkes (eller kortet får ejerskabshistorik), SKAL sletning afvises både i API (`409`) og på databaseniveau via trigger.
- **FR-011 (Søgning, fuld oversigt og korthistorik)**: Systemet SKAL som standard vise en samlet oversigt over både alle poser og alle kort i lagervisningen, lade lageransvarlig søge via `InventarID` (indtastet eller via QR-scan) for at se posestatus, oprindeligt ordrenummer, **oprindelig ejer** samt alle kort og deres aktuelle ejere, søge via kunde (med søgbar kundedropdown på navn/Twitch-navn via `GET /api/v1/users`) for at se udelukkende den pågældende kundes egne kort og deres `InventarID`, samt lade lageransvarlig klikke ind på et vilkårligt unikt kort for at se hele dets ejerskabshistorik (`OwnershipLog`).
- **FR-012 (Statusfiltrering)**: Søgning SKAL kunne filtreres på posestatus (`ACTIVE`, `EMPTY`) samt kortstatus (på lager, afsendt, doneret).
- **FR-013 (Enkelt lageroverblik og persisterede grænser)**: Systemet SKAL vise et enkelt, graf-frit overblik over kort med status `IN_VAULT`, tilhørende `ACTIVE` poser og berørte kunder (uden `EMPTY`-poser) samt et liggetidsfilter baseret på oprettelsestidspunkt med standardværdi 60 dage. Både bulk-værdigrænsen (standard 10 kr.) og standard-liggetidsgrænsen (standard 60 dage) SKAL persisteres globalt på tværs af genstarter og kunne opdateres af `ADMIN`, samtidig med at overblikket understøtter ad-hoc overstyring af antal dage pr. visning.
- **FR-014 (Registrering og annullering af anmodninger)**: Systemet SKAL kunne registrere anmodninger om forsendelse (`SHIPMENT`), bytte (`TRADE`), donation (`DONATION`) og store credit (`BUYBACK`) på en hel pose eller udvalgte kort med status `IN_VAULT`, og afvise anmodninger på kort, der allerede er låst (`LOCKED_IN_TRADE`, `PENDING_SHIPMENT`) eller afsendt (`SHIPPED`). Anmodninger om forsendelse og bytte afvikles som 2-trinsforløb (kortene låses først i henholdsvis `PENDING_SHIPMENT` eller `LOCKED_IN_TRADE` og gennemføres derefter), mens anmodninger om donation og store credit gennemfører ejerskiftet direkte i én samlet atomisk handling uden mellemliggende låsestatus. En administrator (`ADMIN`) SKAL kunne annullere en ikke-afsendt `PENDING_SHIPMENT`- eller ikke-gennemført `LOCKED_IN_TRADE`-anmodning, så de berørte kort frigives tilbage til status `IN_VAULT`. I lagerets brugerflade SKAL disse handlinger samles under én samlet sektion med valg af type (`Forsendelse`, `Donation`, `Frigiv låst kort`), søgbar kundedropdown og automatisk valg af den valgte kundes poser og kort uden manuel indtastning af UUID'er.
- **FR-015 (Forsendelse og plukliste)**: Systemet SKAL lade lageransvarlig oprette forsendelser for udvalgte kort eller hele poser (både kundekort og donerede kort), vise pluklisten som en tydelig **modal/popup** i brugerfladen grupperet efter `InventarID` (*"Tag hele pose #ID"* eller specifikke kort med navn, sæt, nummer, variant og billede), markere afsendte kort som `SHIPPED` uden nogensinde at slette dem og automatisk markere en pose som `EMPTY`, når det sidste kort forlader posen.
- **FR-016 (Donation)**: Systemet SKAL lade lageransvarlig overføre valgte korts ejerskab til donationskontoen (`SYSTEM_DONATION`) med samtidig logføring (`DONATION`) i én atomisk handling, mens kortenes status forbliver `IN_VAULT`.
- **FR-017 (Kundeportefølje-datalevering)**: Systemet SKAL kunne levere en forespurgt kundes kort på lager (`IN_VAULT`) samt historik over tidligere trukne og afsendte kort (`SHIPPED`) beriget med kortkatalogets oplysninger og cachede markedsværdi — uden kundevendt brugerflade i MVP'en og uden at eksponere andre kunders data.
- **FR-018 (Digitalt bytte, persisterede bytteforslag og opkøb til store credit)**: Systemet SKAL understøtte overdragelse af ejerskab mellem kunder (`TRADE`, hvorefter kortet returnerer til status `IN_VAULT` under den nye ejer), persisterede bytteforslag i PostgreSQL (`PENDING` → `ACCEPTED` / `CANCELLED` via `/api/v1/trade-proposals`, som atomisk låser og frigiver eller overdrager de involverede kort) samt salg til virksomhedens systemkonto (`SYSTEM_COMPANY`, `BUYBACK`) med samtidig tildeling af `+1` `store_credit` pr. kort i MVP'en — uden fysisk ændring af posen.
- **FR-019 (Atomisk og uforanderlig ejerskabslog)**: Enhver oprettelse eller ændring af ejerskab (`INIT`, `TRADE`, `BUYBACK`, `DONATION`, `SHIPMENT`) SKAL gennemføres atomisk sammen med en uforanderlig (append-only) post i ejerskabsloggen, som registrerer hvem, hvad, hvornår og hændelsestype; ved fejl skal hele handlingen rulles tilbage.
- **FR-020 (Adgangskontrol og roller)**: Systemet SKAL kræve godkendelse af alle beskyttede handlinger og håndhæve rollebaseret adgangskontrol baseret på brugerrollerne `ADMIN`, `CUSTOMER`, `SYSTEM_COMPANY` og `SYSTEM_DONATION`. I MVP'en deler både Streamer og Lageransvarlig rollen `ADMIN` (der findes ingen særskilt `STREAMER`-rolle); uautoriserede forespørgsler afvises, og brugere uden `ADMIN`-rolle nægtes adgang til interne funktioner og fremmede kunders data.
- **FR-021 (Inputvalidering og fejlmeddelelser)**: Systemet SKAL validere alt bruger- og integrationsinput og returnere konsistente, forståelige fejlbeskeder ved ugyldige eller modstridende handlinger.
- **FR-022 (Datapersistens og sikker konfiguration)**: Systemet SKAL bevare alle lager-, kort- og ejerskabsdata på tværs af genstarter og holde alle adgangsoplysninger og eksterne nøgler adskilt fra kildekoden.
- **FR-023 (Dynamisk kortkatalog, sortimentsstyring og import af nye sæt)**: Systemet SKAL persistere Pokémon TCG-udvidelser i `card_sets` (inkl. `is_active`-flag til aktivt sortiment) og drive både ordre-sæt-udledning, sætlås-vælger og kortvisning dynamisk fra databasen uden hardkodede sæt- eller kortlister i frontend. En `ADMIN` SKAL via **"Kort-sortiment"** i lagervisningen kunne aktivere/deaktivere sæt i sortimentet uden at slette eksisterende kort (`PATCH /api/v1/catalog/sets/{set_code}`) samt søge efter og importere nye udvidelser og deres kort direkte fra `PokemonTCG/pokemon-tcg-data` (`GET /api/v1/catalog/sets/upstream`, `POST /api/v1/catalog/sets/import`).

### Key Entities *(include if feature involves data)*

- **Bruger (User)**: Repræsenterer både kunder (`CUSTOMER`, dataminimeret: fornavn + efternavns forbogstav, Twitch-brugernavn, e-mail), interne medarbejdere (`ADMIN`, som i MVP'en dækker både Streamer og Lageransvarlig) og dedikerede systemkonti (`SYSTEM_COMPANY` til opkøbte kort og `SYSTEM_DONATION` til donerede kort). Indeholder brugerrolle og `store_credit`-saldo.
- **Ordre (Order) & Ordrelinje (OrderItem)**: En købsordre hentet fra den simulerede webshop-ordrekilde, knyttet til én kunde med oprindeligt ordrenummer, oprettelsestidspunkt, samlet pakkeantal og én eller flere ordrelinjer (`OrderItem`: produkttitel, `set_code`, `pack_count`), så en ordre kan indeholde flere forskellige Pokémon TCG-sæt. Kan give anledning til én eller flere inventarposer.
- **Inventarpose (InventoryBag)**: En fysisk ziplock-pose identificeret ved et unikt, strengt fortløbende `InventarID`, knyttet til én oprindelig ordre (og valgfrit én `OrderItem`), med posens eget `set_code` (én udvidelse pr. pose, eller `NULL`/`ALL` ved mystery/custom), posestatus (`ACTIVE` eller `EMPTY`) og oprettelsestidspunkt. Indeholder bevidst ingen fysisk placerings- eller kasseangivelse.
- **Kortsæt (CardSet)**: En persisteret Pokémon TCG-udvidelse (`set_code`, navn, serie, `printed_total`, `is_active`) synkroniseret fra `PokemonTCG/pokemon-tcg-data`. Driver dynamisk sæt-udledning ved ordreimport, Streamer-sætlås og sortimentsstyring uden at slette kort i `CardCatalog`, når et sæt deaktiveres.
- **Kortkatalog (CardCatalog)**: Normaliserede stamdata for en korttype identificeret ved universel kortidentifikator (`univ_kort_id`), inkl. navn, sæt, kortnummer, variant, billede samt kortlevet cachet markedspris og opdateringstidspunkt.
- **Korteksemplar (CardItem)**: Ét konkret fysisk kort i en inventarpose med unik identifikator, reference til kortkataloget, tilhørende inventarpose, aktuel ejer, livscyklusstatus (`IN_VAULT`, `LOCKED_IN_TRADE`, `PENDING_SHIPMENT`, `SHIPPED`) samt oprettelsestidspunkt. Indeholder aldrig markedspris.
- **Ejerskabslog (OwnershipLog)**: Uforanderligt (append-only) revisionsspor over enhver oprettelse og ejerskabsændring for et korteksemplar med fra-ejer, til-ejer, hændelsestype (`INIT`, `TRADE`, `BUYBACK`, `DONATION`, `SHIPMENT`), reference og tidsstempel.
- **Forsendelse (Shipment) & Pluklinje (ShipmentItem)**: En forsendelsesbestilling tilknyttet en modtager med status (`REQUESTED`, `PICKING`, `SHIPPED`, `CANCELLED`), sporingsnummer og oprettelsestidspunkt, koblet til de konkrete korteksemplarer der skal plukkes og afsendes.
- **Bytteforslag (TradeProposal)**: Et persisteret digitalt bytteforslag mellem to kunder (`from_user_id`, `to_user_id`, ønsket kort samt `0..*` tilbudte modkort) med livscyklusstatus (`PENDING`, `ACCEPTED`, `CANCELLED`), der atomisk låser involverede kort i `LOCKED_IN_TRADE` indtil accept eller annullering.
- **Systemindstillinger (SystemSetting)**: Globalt persisterede konfigurations- og tilstandsværdier som overlever genstarter og kan opdateres af `ADMIN`, herunder bulk-værdigrænse (standard 10 kr.), standard-liggetidsgrænse (standard 60 dage), reference til den ene aktuelt aktive stream-pose (`active_bag_id`, eller tom når ingen pose er aktiv) samt aktiv sætlås (`active_set_code`, eller `"ALL"` for `"All Sets / Auto"`).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Interne medarbejdere kan vælge en aktiv pose og registrere scannede kort i et browservindue ved siden af stream-opsætningen uden at afbryde eller forstyrre live-streamen, med målsætning om svartid under 2 sekunder pr. registrering.
- **SC-002**: Lageransvarlig kan finde en vilkårlig pose via Inventar ID/QR-scan eller finde en kundes kort (inkl. ved delt ejerskab) og se fuldt indhold uden at åbne fysiske poser, med målsætning om svartid under 2 sekunder.
- **SC-003**: 100 % af alle kortoprettelser og ejerskabsændringer (initial registrering, bytte, store credit-opkøb, donation og forsendelse) efterlader en tilsvarende, uforanderlig post i ejerskabsloggen uden tabte eller halve opdateringer.
- **SC-004**: 100 % af de poser, hvor sidste tilbageværende kort markeres som afsendt, skifter automatisk status til `EMPTY`, mens delvist tømte poser forbliver `ACTIVE`.
- **SC-005**: Ved utilgængelig kortscanner eller priskilde kan streameren registrere 100 % af pakkens kort manuelt uden datatab eller nedbrud.
- **SC-006**: 0 % af lagrede kundeprofiler indeholder fuldt efternavn eller unødvendige personoplysninger ud over fornavn + efternavns forbogstav, Twitch-brugernavn og e-mail.
- **SC-007**: 100 % af uautoriserede forespørgsler og handlinger med utilstrækkelig brugerrolle afvises uden at ændre data eller eksponere fremmede kunders kort.
- **SC-008**: Alle lager- og historikdata forbliver intakte med 0 datatab efter fuld genstart af systemet.
- **SC-009**: Når en aktiv sætlås er valgt, returnerer 0 % af bekræftede scanninger kort fra en anden udvidelse (forhindrer forveksling af genoptryk/delt illustration), og uskarpe eller enkeltstående ustabile kamerabilleder udløser 0 falske registreringer.

## Assumptions

- **Uden for MVP-scope**: Produktionsklare kundevendte brugerflader (portefølje, bytte og store credit-UI), KPI- eller graf-dashboards, automatisk valg af aktiv ordre via eksternt køsystem, live stream-overlay samt ændringer i eksisterende webshop-, regnskabs-, betalings- og momssystemer er bevidst udeladt af MVP'en. *(Bemærk: `frontend/public/shop.html` er udelukkende en lokal dev/demo-testharness, som bruger `ADMIN`-JWT til at afprøve `US7`/`US8`-endpoints og `shopify-mock` under udvikling og demonstration.)*
- **Ingen manuel ordreoprettelse**: Som besluttet af teamet (FR-02 / US-01) findes der ingen manuel ordre-fallback ved nedetid i webshoppens ordrekilde, fordi webshoppen i så fald selv er utilgængelig.
- **Intet ekstra pose-scan ved indlægning**: Som besluttet af teamet (FR-04 / US-03) vælges én aktiv pose manuelt og lukkes før næste pose vælges; posens QR-kode bruges til efterfølgende opslag og plukning, ikke til et ekstra indlægningsscan.
- **Fast MVP-værdi for store credit**: I MVP'en giver hvert kort solgt til virksomheden via store credit en fast forøgelse på `+1` `store_credit` for at verificere forretningslogikken; dynamisk prisberegning er udskudt til senere versioner.
- **Lav volumen**: Virksomheden er en hobbybaseret forretning uden vækstambition (en travl dag er ca. 17 pakker), så horisontal skalerbarhed og høj samtidighed prioriteres bevidst lavere end enkelhed, pålidelighed og brugbarhed under live-stream.
- **Fælles `ADMIN`-rolle i MVP**: I MVP'en tildeles både Streamer og Lageransvarlig rollen `ADMIN`, så interne rettigheder holdes enkle i den lille to-mands-drift; en eventuel opdeling i særskilt `STREAMER`-rolle udskydes til efter MVP'en.
- **Syntetiske testdata**: Al udvikling, demonstration og test anvender udelukkende syntetiske eller anonymiserede persondata.
