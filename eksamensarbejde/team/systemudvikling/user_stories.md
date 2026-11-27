# PackMedOs – User Stories (Systemudvikling & Spec-Kit)

Dette dokument omsætter de funktionelle og ikke-funktionelle krav fra [kravliste.md](file:///c:/Users/Hunte/Documents/EK/3%20Semester/Eksamensprojekt-PackMedOs/eksamensarbejde/team/systemudvikling/kravliste.md) og scope-afgrænsningen i [project_init.md](file:///c:/Users/Hunte/Documents/EK/3%20Semester/Eksamensprojekt-PackMedOs/eksamensarbejde/team/project_init.md) til **User Stories**, der er klar til faget **Systemudvikling** (Three Cs, INVEST, MoSCoW) og som direkte input til **GitHub Spec Kit** (`/specify` → `/clarify` → `/plan` → `/tasks` → `/implement` → `/converge`).

---

## Metode og struktur

Hver user story er opbygget efter:
- **Card:** `Som <rolle> vil jeg <mål>, så <værdi>`
- **Conversation:** Domæneregler, afgrænsninger, edge cases og tekniske noter til Spec-Kit
- **Confirmation (Given / When / Then):** Testbare acceptscenarier (happy path + fejl/fallback)
- **Succeskriterier:** Målbare kriterier, der kan omsættes 1:1 til automatiserede tests (unit/integration) og UAT med Jonas og Lars

---

## Oversigt og sporbarhedsmatrix

| US-ID | Titel | Rolle | Prioritet (MoSCoW) | Krav | Gap | Primære entiteter |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **US-01** | Manuel oprettelse af ordre | Lageransvarlig | **Must** | FR-01, NFR-03 | A | `User`, `Order` |
| **US-02** | Automatisk ordrehentning fra simuleret Shopify-API | Lageransvarlig | **Must** *(simuleret)* | FR-02, NFR-08 | A, G | `User`, `Order` |
| **US-03** | Opret pose med fortløbende Inventar ID og label | Lageransvarlig | **Must** | FR-03 | A | `Order`, `InventoryBag` |
| **US-04** | Vælg aktiv ordre/pose og registrér kort automatisk | Streamer | **Must** | FR-04, NFR-01, NFR-07 | A | `InventoryBag`, `CardCatalog`, `CardItem` |
| **US-05** | Scan kort via lokalt open source-kamera og pris-cache | Streamer | **Must** | FR-13, NFR-04, NFR-08 | A, B | `CardCatalog`, `CardItem` |
| **US-06** | Scan posens Inventar ID for at bekræfte ordre og ejer | Streamer | **Must** | FR-05, NFR-05 | B | `InventoryBag`, `CardItem`, `OwnershipLog` |
| **US-07** | Implicit fysisk placering efter fortløbende Inventar ID | Lageransvarlig | **Must** | FR-06 | C | `InventoryBag` |
| **US-08** | Søg pose frem via Inventar ID eller kunde | Lageransvarlig | **Must** | FR-07, NFR-07 | C, D | `InventoryBag`, `CardItem`, `CardCatalog`, `User` |
| **US-09** | Enkelt lageroverblik over aktive poser og liggetid | Lageransvarlig | **Must** | FR-08 | C | `InventoryBag`, `CardItem`, `User` |
| **US-10** | Registrér anmodning på pose eller udvalgte kort | Lageransvarlig | **Must** *(kun backend)* | FR-11, NFR-05 | D | `CardItem`, `Shipment`, `OwnershipLog` |
| **US-11** | Forsendelse, donation og plukliste med automatisk EMPTY | Lageransvarlig | **Must** *(sendt)* / **Should** *(doneret)* | FR-09, NFR-05 | D | `Shipment`, `ShipmentItem`, `InventoryBag`, `CardItem`, `OwnershipLog` |
| **US-12** | Backend-endpoint til kundens kort på lager | Kunde *(sekundær)* | **Should** *(kun backend)* | FR-10, NFR-02 | E | `User`, `CardItem`, `CardCatalog` |
| **US-13** | Ejerskabsoverdragelse (bytte) og salg til store credit | Lageransvarlig | **Should** *(kun backend)* | FR-12, NFR-05 | F | `CardItem`, `User`, `OwnershipLog` |
| **US-14** | Rollebaseret adgangskontrol (RBAC) og dataminimering | Streamer / Lageransvarlig / Kunde | **Must** | NFR-02, NFR-03, NFR-04 | – | `User` |

---

## Detaljerede User Stories

### US-01: Manuel oprettelse af ordre
**Prioritet:** Must · **Krav:** FR-01, NFR-03 · **Gap:** A · **Entiteter:** `User`, `Order`

> **Som** lageransvarlig  
> **vil jeg** kunne oprette en ordre manuelt med kundeoplysninger (fornavn + forbogstav og Twitch-navn), unikt ordrenummer og antal pakker  
> **så** kortene kan knyttes til ordren, også når automatisk import ikke bruges eller er utilgængelig.

**Conversation (Noter til Spec-Kit):**
- Pga. GDPR og dataminimering (NFR-03) gemmes kun kundens **fornavn + forbogstav** (fx `"Mads K."`) og **Twitch-brugernavn** — aldrig fulde navn eller unødige persondata.
- `order_id` / Shopify-ordrenummer skal være unikt i systemet.
- Hvis kunden allerede findes (matchet på brugeridentifikator/Twitch-navn), genbruges den eksisterende `User`.

**Confirmation (Given / When / Then):**
1. **Happy path – oprettelse af gyldig ordre**
   - **Given** jeg er logget ind som `Lageransvarlig` (eller `Streamer`) og befinder mig på ordreoprettelsen
   - **When** jeg indtaster et unikt ordrenummer (fx `ORD-1042`), kundeoplysninger (`fornavn + forbogstav` samt `Twitch-navn`) og antal pakker (`> 0`) og gemmer
   - **Then** oprettes en ny `Order` tilknyttet den relevante `User`, og systemet returnerer HTTP `201` med den oprettede ordre.
2. **Fejlscenarie – duplikeret ordrenummer**
   - **Given** der allerede findes en ordre med ordrenummer `ORD-1042` i databasen
   - **When** jeg forsøger at oprette en ny ordre med ordrenummer `ORD-1042`
   - **Then** afviser systemet oprettelsen med en tydelig fejlbesked (HTTP `409 Conflict`), og der oprettes ingen dublet.
3. **Fejlscenarie – manglende eller ugyldigt input**
   - **Given** jeg er ved at oprette en ordre
   - **When** antal pakker er `0` eller negativt, eller ordrenummer/kundenavn mangler
   - **Then** afvises inputtet med HTTP `400`/`422` og en forståelig valideringsfejl.

**Succeskriterier:**
- [ ] Ordre kan oprettes via UI og `POST /api/v1/orders` med `order_id`, kunde (`fornavn + forbogstav`, `twitch_name`) og `pack_count >= 1`.
- [ ] Unikhed på ordrenummer håndhæves både i applikationslag og database (unique constraint).
- [ ] Automatiske tests verificerer både gyldig oprettelse, dublet-afvisning (`409`) og inputvalidering (`400`/`422`).

---

### US-02: Automatisk ordrehentning fra simuleret Shopify-API
**Prioritet:** Must *(simuleret Shopify)* · **Krav:** FR-02, NFR-08 · **Gap:** A, G · **Entiteter:** `User`, `Order`

> **Som** lageransvarlig  
> **vil jeg** have ordrer hentet automatisk fra en simuleret Shopify-API  
> **så** jeg slipper for manuel indtastning og minimerer tastefejl før stream.

**Conversation (Noter til Spec-Kit):**
- Shopify-integrationen skal bygges bag en udskiftelig **Port & Adapter** i 3-lags arkitekturen.
- I MVP'en kører en **mock Shopify-service i Docker Compose** med samme JSON-struktur som Shopify, så den rigtige Shopify-API/webhook kan kobles på senere uden at ændre domænelogikken.
- Hvis den simulerede Shopify-tjeneste er nede eller svarer med fejl, skal systemet degradere gracefully (NFR-08), og lageransvarlig skal stadig kunne oprette ordrer manuelt via **US-01**.

**Confirmation (Given / When / Then):**
1. **Happy path – synkronisering af nye ordrer**
   - **Given** den simulerede Shopify-service er tilgængelig og indeholder nye ordrer, der endnu ikke er importeret
   - **When** systemet henter/synkroniserer ordrer fra Shopify-adapteren
   - **Then** gemmes de nye ordrer og tilhørende kunder (dataminimeret) i databasen uden at duplikere allerede importerede ordrer.
2. **Idempotens – samme ordre hentes to gange**
   - **Given** ordren `ORD-2001` allerede er importeret fra Shopify-API'et
   - **When** synkroniseringen kører igen og modtager `ORD-2001`
   - **Then** springes ordren over eller opdateres idempotent, så der kun eksisterer én `Order` med `ORD-2001`.
3. **Fallback – Shopify-service er nede**
   - **Given** den simulerede Shopify-service ikke svarer eller returnerer timeout/`5xx`
   - **When** systemet forsøger at hente ordrer
   - **Then** vises en tydelig advarsel om manglende forbindelse til Shopify (HTTP `502`/UI-notifikation), eksisterende data forbliver intakte, og brugeren kan fortsætte med manuel ordreoprettelse (US-01).

**Succeskriterier:**
- [ ] Mock Shopify-service kører som container i `docker-compose.yml` og eksponerer realistiske ordredata.
- [ ] Shopify-klienten er isoleret bag et interface (Port/Adapter), så domænelogikken ikke kender til Shopify-specifikke detaljer.
- [ ] Synkronisering er idempotent (gentagne kald skaber ikke dubletter).
- [ ] Ved nedetid på mock-servicen kan ordrer stadig oprettes manuelt uden at streamen blokeres.

---

### US-03: Opret pose med fortløbende Inventar ID og label
**Prioritet:** Must · **Krav:** FR-03 · **Gap:** A · **Entiteter:** `Order`, `InventoryBag`

> **Som** lageransvarlig  
> **vil jeg** kunne oprette en pose på en ordre med et unikt, fortløbende `InventarID` og udskrive en label  
> **så** den fysiske pose entydigt kan identificeres i systemet og på reolen.

**Conversation (Noter til Spec-Kit):**
- `InventoryBag.inventar_id` er et **auto-increment, fortløbende heltal** (fx `672`, `673`, ...), som aldrig genbruges.
- En ny pose oprettes altid med status `ACTIVE` og reference til `original_order_id`.
- Labelen skal indeholde `InventarID` (både som **QR-kode** og læsbar **tekst**) samt `OriginalOrderID` som reference — **uden** at kræve navn på posen til fysisk sortering.

**Confirmation (Given / When / Then):**
1. **Happy path – oprettelse af pose og visning af label**
   - **Given** ordren `ORD-1042` eksisterer i systemet
   - **When** jeg opretter en ny pose tilknyttet `ORD-1042`
   - **Then** genererer databasen det næste fortløbende `inventar_id` (fx `673`) med status `ACTIVE` og `original_order_id = ORD-1042`, og systemet genererer en printklar label med `InventarID` (QR-kode + tekst) og `OriginalOrderID`.
2. **Fejlscenarie – ukendt ordre**
   - **Given** ordrenummeret `ORD-9999` ikke eksisterer
   - **When** jeg forsøger at oprette en pose til `ORD-9999`
   - **Then** afviser systemet oprettelsen med HTTP `404 Not Found`.

**Succeskriterier:**
- [ ] `inventar_id` tildeles atomart og fortløbende via databasens auto-increment/sequence.
- [ ] Ny pose har altid `status = 'ACTIVE'` og gyldig `original_order_id`.
- [ ] Label-visning/endpoint genererer både QR-kode og tekst for `InventarID` samt `OriginalOrderID`.

---

### US-04: Vælg aktiv ordre/pose og registrér kort automatisk
**Prioritet:** Must · **Krav:** FR-04, NFR-01, NFR-07 · **Gap:** A · **Entiteter:** `InventoryBag`, `CardCatalog`, `CardItem`

> **Som** streamer  
> **vil jeg** kunne vælge den aktive ordre/pose og få kort registreret automatisk, når deres universelle ID modtages fra scanneren  
> **så** jeg hurtigt kan registrere åbnede kort under live stream uden at forstyrre streamen.

**Conversation (Noter til Spec-Kit):**
- I MVP'en vælges den aktive ordre/pose **manuelt** af streameren (automatisk valg via `shaft`-køsystemet er uden for scope).
- Når kortlageret modtager `univ_kort_id` via et dokumenteret REST-endpoint:
  1. Slås kortets faste metadata og cached pris op i `CardCatalog` (eller hentes fra ekstern kilde og caches i `CardCatalog`).
  2. Oprettes en ny række i `CardItem` med unikt `unik_kort_id`, valgt `inventar_id`, `current_owner_id` (ordrens kunde) og status `IN_VAULT`.
  3. Klassificeres kortet som **bulk** (under konfigurerbar værdigrænse, standard `< 10 kr.`) eller **hit** (`>= 10 kr.`).
- **Vigtigt:** `CardItem` må **ikke** gemme pris — priser ligger kun i `CardCatalog`.
- `Lageransvarlig` kan ændre værdigrænsen i konfigurationen og rette fejlagtige kortregistreringer.
- UI'et skal kunne bruges i et browservindue ved siden af OBS (NFR-01).

**Confirmation (Given / When / Then):**
1. **Happy path – automatisk registrering af scannet kort**
   - **Given** streameren har valgt pose `673` (`ACTIVE`, tilhørende `Ejer 67`) som aktiv pose, og værdigrænsen for hits er `10 kr.`
   - **When** scanneren sender `univ_kort_id` for et kort med `cached_price = 45 kr.` til registrerings-endpointet
   - **Then** oprettes et nyt `CardItem` med unikt `unik_kort_id`, `inventar_id = 673`, `current_owner_id = Ejer 67` og `status = 'IN_VAULT'`, kortet markeres som `hit`, og registreringen bekræftes i UI'et uden at blokere streamen (målsætning `< 2 sek.`).
2. **Klassificering – bulk vs. hit og ændring af grænse**
   - **Given** værdigrænsen er konfigureret til `10 kr.`
   - **When** et kort med `cached_price = 3 kr.` registreres
   - **Then** klassificeres kortet som `bulk` (og `Lageransvarlig` kan efterfølgende ændre værdigrænsen til fx `15 kr.` eller rette en forkert registrering).
3. **Fejlscenarie – ingen aktiv pose valgt eller pose er `EMPTY`**
   - **Given** der ikke er valgt en aktiv `ACTIVE` pose
   - **When** der sendes et `univ_kort_id` til registrerings-endpointet
   - **Then** afvises registreringen med HTTP `400`/`409` og en tydelig besked om, at en aktiv pose skal vælges først.

**Succeskriterier:**
- [ ] REST-endpointet accepterer `univ_kort_id` + `inventar_id` og opretter `CardItem` med `IN_VAULT`.
- [ ] `CardItem`-tabellen indeholder **intet** prisfelt.
- [ ] Klassificering (`bulk`/`hit`) styres af en konfigurerbar tærskelværdi (standard `10 kr.`), som `Lageransvarlig` kan opdatere.
- [ ] `Lageransvarlig` kan rette/slette en fejlregistrering på en aktiv pose med sporbarhed.

---

### US-05: Scan kort via lokalt open source-kamera og pris-cache
**Prioritet:** Must *(gratis open source)* · **Krav:** FR-13, NFR-04, NFR-08 · **Gap:** A, B · **Entiteter:** `CardCatalog`, `CardItem`

> **Som** streamer  
> **vil jeg** kunne scanne kort med et lokalt open source-kameraværktøj, der sender kortets universelle ID til kortlageret, samt falde tilbage på manuel indtastning ved fejl  
> **så** vi undgår dyre abonnementer (~400 kr./md.) og streamen aldrig stopper, hvis scanner eller pris-API fejler.

**Conversation (Noter til Spec-Kit):**
- Scannerværktøjet er et eksternt, lokalt open source-værktøj (fra GitHub), som integreres via en dokumenteret grænseflade (evt. med et lille mellemled/adapter, hvis værktøjet ikke selv kan kalde REST-API'et).
- Priser hentes fra Cardmarket/kortkatalog via API-nøgler placeret i `.env` (NFR-04) og caches i `CardCatalog` (`cached_price`, `price_updated_at`) med en kort TTL (ca. 30 min.), så der ikke spørges for hvert enkelt kort.
- **Vigtigt:** Ingen frontend i MVP'en viser kortets pengeværdi til brugeren/chatten — værdien bruges internt til bulk/hit-klassificering.
- Hvis scanneren eller Cardmarket fejler (NFR-08), kan streameren registrere kortet manuelt via søgning/indtastning i `CardCatalog`.

**Confirmation (Given / When / Then):**
1. **Happy path – pris-cache hit**
   - **Given** `CardCatalog` har et kort med `price_updated_at` inden for de seneste 30 minutter
   - **When** kortet registreres via `univ_kort_id`
   - **Then** genbruges `cached_price` fra `CardCatalog` uden at kalde det eksterne Cardmarket-API.
2. **Cache miss / udløbet TTL – opslag mod eksternt API**
   - **Given** `CardCatalog` mangler prisen eller `price_updated_at` er ældre end 30 minutter
   - **When** kortet registreres
   - **Then** kaldes den eksterne pris-adapter (med API-nøgle fra `.env`), og `cached_price` samt `price_updated_at` opdateres i `CardCatalog`.
3. **Fallback – scanner eller pris-API er nede**
   - **Given** det lokale kameraværktøj ikke genkender kortet, eller Cardmarket-API'et returnerer fejl/timeout
   - **When** streameren vælger manuel registrering/søgning i UI'et
   - **Then** kan kortet stadig registreres i `CardItem` med `IN_VAULT` (uden at pris-API-fejl blokerer oprettelsen).

**Succeskriterier:**
- [ ] API-nøgler til eksterne kort-/pris-API'er ligger udelukkende i `.env` og aldrig i Git eller `docker-compose.yml`.
- [ ] Pris-cache i `CardCatalog` respekterer TTL (30 min.) og dokumenteres i arkitekturen.
- [ ] Manuel fallback fungerer deterministisk, når scanner eller eksternt API er utilgængeligt.

---

### US-06: Scan posens Inventar ID for at bekræfte ordre og ejer
**Prioritet:** Must · **Krav:** FR-05, NFR-05 · **Gap:** B · **Entiteter:** `InventoryBag`, `CardItem`, `OwnershipLog`

> **Som** streamer  
> **vil jeg** kunne scanne posens `InventarID` (QR-kode/ID), når kortene lægges i posen  
> **så** systemet bekræfter ordre og kunde, advarer ved forkert pose og registrerer kunden som ejer af indholdet.

**Conversation (Noter til Spec-Kit):**
- Dette er det afgørende *Moment of Truth* fra brugerrejsen: at sikre at kortene fysisk ender i den rigtige pose.
- Når stregkoden/QR-koden på posen scannes, sammenlignes det scannede `InventarID` med den aktuelt valgte/forventede pose.
- Ved bekræftelse sættes/bekræftes `current_owner_id` på alle posens `CardItem` med `status = 'IN_VAULT'`, og initialt ejerskab logges i `OwnershipLog` med `type = 'INIT'`.

**Confirmation (Given / When / Then):**
1. **Happy path – scanning af korrekt pose**
   - **Given** streameren arbejder på ordre `ORD-1042` (`Ejer 67`) og aktiv pose `673`
   - **When** streameren scanner QR-koden/ID'et for pose `673` og bekræfter
   - **Then** viser systemet ordre `ORD-1042`, kunden `Ejer 67` samt listen af registrerede kort i posen, bekræfter `current_owner_id = Ejer 67` og `status = 'IN_VAULT'`, og sikrer `INIT`-log i `OwnershipLog`.
2. **Fejlscenarie – forkert pose scannet**
   - **Given** streameren har valgt aktiv pose `673` (tilhørende `ORD-1042`)
   - **When** streameren ved en fejl scanner pose `674` (som tilhører en anden ordre/kunde)
   - **Then** viser systemet en tydelig visuel advarsel (*"Forkert pose scannet: Pose #674 tilhører ikke den aktive ordre"*) og ændrer **ikke** ejerskab eller kortplacering.

**Succeskriterier:**
- [ ] Scanning af `InventarID` returnerer posens `OriginalOrderID`, kunde og tilknyttede `CardItem`.
- [ ] Mismatch mellem forventet pose og scannet pose udløser tydelig advarsel uden databaseændring.
- [ ] Bekræftelse logger initialt ejerskab i append-only `OwnershipLog` (`type = 'INIT'`).

---

### US-07: Implicit fysisk placering efter fortløbende Inventar ID
**Prioritet:** Must · **Krav:** FR-06 · **Gap:** C · **Entiteter:** `InventoryBag`

> **Som** lageransvarlig  
> **vil jeg** kunne placere poser i den nyeste åbne fysiske kasse sorteret fortløbende efter `InventarID` uden at registrere kasse- eller reolplacering i databasen  
> **så** fysiske kasser kan komprimeres og flyttes på reolen uden manuel IT-synkronisering.

**Conversation (Noter til Spec-Kit):**
- Dette er en central arkitekturbeslutning: `InventoryBag` har **bevidst intet `placering`- eller `box_id`-felt** i databasen.
- Fordi `inventar_id` er fortløbende (`672`, `673`, `674`...) og poser altid lægges i den nyeste åbne kasse (fx kasse `400-733`, derefter `734`), er den fysiske placering deterministisk ud fra `InventarID` og de fysiske intervaller på kasserne.

**Confirmation (Given / When / Then):**
1. **Datamodel og API – intet placeringsfelt**
   - **Given** systemets datamodel og API-kontrakt for `InventoryBag`
   - **When** en pose oprettes, hentes eller opdateres
   - **Then** findes der intet `placering`- eller `box_id`-felt på `InventoryBag`, og posens `inventar_id` er entydigt og fortløbende stigende.
2. **Brugervejledning i UI**
   - **Given** lageransvarlig ser en ny eller søgt pose (fx `InventarID 673`)
   - **When** posen vises i UI'et
   - **Then** fremhæves `InventarID` tydeligt som den fysiske nøgle, så lageransvarlig direkte ved, hvor i den fortløbende rækkefølge posen ligger.

**Succeskriterier:**
- [ ] Database-skemaet for `InventoryBag` indeholder kun `inventar_id`, `original_order_id`, `status` og `created_at` (intet `placering`/`box_id`).
- [ ] Poser sorteres altid deterministisk efter `inventar_id`.

---

### US-08: Søg pose frem via Inventar ID eller kunde
**Prioritet:** Must · **Krav:** FR-07, NFR-07 · **Gap:** C, D · **Entiteter:** `InventoryBag`, `CardItem`, `CardCatalog`, `User`

> **Som** lageransvarlig  
> **vil jeg** kunne søge en pose frem via `InventarID` eller kunde  
> **så** jeg hurtigt kan se posens status, hvilke kort den indeholder, og hvem der ejer hvert enkelt kort.

**Conversation (Noter til Spec-Kit):**
- Fordi kort kan have skiftet ejer (bytte/store credit), kan én fysisk pose indeholde kort med **forskellige ejere** (`current_owner_id`) og **forskellige statusser** (`IN_VAULT`, `LOCKED_IN_TRADE`, `PENDING_SHIPMENT`, `SHIPPED`).
- Søgning på `InventarID` eller kundenavn/Twitch-navn skal returnere posen (`inventar_id`, `original_order_id`, `status`: `ACTIVE`/`EMPTY`) samt alle tilknyttede `CardItem` joinet med `CardCatalog` (navn, sæt, kortnummer, variant, billede) inkl. aktuel ejer og kortstatus.
- Målsætning for svartid: `< 2 sek.` (NFR-07).

**Confirmation (Given / When / Then):**
1. **Happy path – søgning via Inventar ID**
   - **Given** pose `672` (`ACTIVE`, `OriginalOrderID = 455`) indeholder 5 kort, hvoraf 4 ejes af `Ejer 67` og 1 af `Ejer 42`
   - **When** jeg søger på `672`
   - **Then** vises pose `672` med `OriginalOrderID = 455`, status `ACTIVE`, og alle 5 kort med navn, sæt, nummer, variant, aktuel ejer (`Ejer 67` / `Ejer 42`) og kortstatus.
2. **Happy path – søgning via kunde**
   - **Given** kunden `Ejer 42` ejer kort, der ligger i både pose `672` og pose `822`
   - **When** jeg søger på `Ejer 42` (fornavn/Twitch-navn)
   - **Then** returnerer systemet alle poser, hvor `Ejer 42` enten er oprindelig ordrekunde eller ejer mindst ét aktivt kort i posen.
3. **Edge case – ingen resultater**
   - **Given** der ikke findes nogen pose eller kunde, der matcher søgeteksten `ukendt123`
   - **When** jeg udfører søgningen
   - **Then** returnerer systemet en tom liste (HTTP `200` med `[]` eller tydelig *"Ingen poser fundet"*-besked) uden fejl.

**Succeskriterier:**
- [ ] `GET /api/v1/bags` understøtter filtrering på `inventar_id` og `customer` (navn/Twitch-navn).
- [ ] Svaret inkluderer `CardItem` joinet med `CardCatalog` samt aktuel ejer (`current_owner_id` + navn) og status.
- [ ] Søgesvartid måles i test/verifikation til under 2 sekunder under normal lokal belastning.

---

### US-09: Enkelt lageroverblik over aktive poser og liggetid
**Prioritet:** Must · **Krav:** FR-08 · **Gap:** C · **Entiteter:** `InventoryBag`, `CardItem`, `User`

> **Som** lageransvarlig  
> **vil jeg** kunne se et enkelt lageroverblik med antal aktive poser, kort og kunder samt filtrere på poser, der har ligget længe  
> **så** jeg har styr på lagerets omfang og kan følge op på gamle poser uden et komplekst KPI-dashboard.

**Conversation (Noter til Spec-Kit):**
- Ejerne fravælger bevidst grafer og dashboards — overblikket skal være en **enkel liste med nøgletal** (antal `ACTIVE` poser, antal kort med `IN_VAULT`/aktive på lager, antal unikke ejere med kort på lager).
- Poser med status `EMPTY` skal **ikke** tælles med i de aktive poser.
- Filter for *"ligget mere end X dage"* beregnes ud fra `InventoryBag.created_at`.

**Confirmation (Given / When / Then):**
1. **Happy path – visning af samlet lageroverblik**
   - **Given** der findes 3 `ACTIVE` poser (med i alt 12 kort ejet af 2 forskellige kunder) og 2 `EMPTY` poser i databasen
   - **When** jeg åbner lageroverblikket
   - **Then** vises `3` aktive poser, `12` kort på lager og `2` kunder på lager (de 2 `EMPTY` poser medtages ikke).
2. **Filtrering på liggetid**
   - **Given** pose `600` er oprettet for 45 dage siden (`ACTIVE`), og pose `672` er oprettet for 2 dage siden (`ACTIVE`)
   - **When** jeg filtrerer på poser, der har ligget mere end `30` dage
   - **Then** vises kun pose `600` i listen (og ikke pose `672`).

**Succeskriterier:**
- [ ] Overblikket viser nøgletal og tabel/liste uden grafer eller dashboard-komponenter.
- [ ] Kun poser med `status = 'ACTIVE'` indgår i aktivt overblik.
- [ ] Filterparameter (fx `?older_than_days=30`) filtrerer præcist baseret på `created_at`.

---

### US-10: Registrér anmodning på pose eller udvalgte kort
**Prioritet:** Must *(kun backend)* · **Krav:** FR-11, NFR-05 · **Gap:** D · **Entiteter:** `CardItem`, `Shipment`, `OwnershipLog`

> **Som** lageransvarlig  
> **vil jeg** kunne registrere en anmodning (forsendelse, donation, bytte eller store credit) på en hel pose eller udvalgte kort  
> **så** kortene låses mod utilsigtede ændringer, før den endelige afsendelse eller ejerskabsændring gennemføres.

**Conversation (Noter til Spec-Kit):**
- Bruges internt i backend/admin-flow (ingen kundevendt UI i MVP).
- Når en anmodning registreres:
  - Ved forsendelse/donation skifter de valgte kort fra `IN_VAULT` til `PENDING_SHIPMENT`.
  - Ved bytte/store credit skifter de valgte kort fra `IN_VAULT` til `LOCKED_IN_TRADE`.
- Kort, der allerede er `SHIPPED`, `PENDING_SHIPMENT` eller `LOCKED_IN_TRADE`, må ikke kunne reserveres igen (beskyttelse mod dobbeltforsendelse/konflikt).

**Confirmation (Given / When / Then):**
1. **Happy path – registrering af forsendelsesanmodning på udvalgte kort**
   - **Given** kunden `Ejer 67` har 5 kort med status `IN_VAULT` i pose `672`
   - **When** lageransvarlig registrerer en forsendelsesanmodning for 3 af kortene
   - **Then** skifter de 3 kort status til `PENDING_SHIPMENT` i databasen (de øvrige 2 forbliver `IN_VAULT`).
2. **Happy path – låsning til bytte/store credit**
   - **Given** et kort har status `IN_VAULT`
   - **When** der registreres en bytte- eller store credit-anmodning på kortet
   - **Then** skifter kortets status til `LOCKED_IN_TRADE`.
3. **Fejlscenarie – kort er allerede låst eller sendt**
   - **Given** et kort allerede har status `PENDING_SHIPMENT` eller `SHIPPED`
   - **When** der forsøges at registrere en ny anmodning på kortet
   - **Then** afvises anmodningen med HTTP `409 Conflict` og en tydelig fejlbesked.

**Succeskriterier:**
- [ ] Tilstandsovergange fra `IN_VAULT` til `PENDING_SHIPMENT` eller `LOCKED_IN_TRADE` håndhæves deterministisk.
- [ ] Samtidige eller duplikerede anmodninger på samme kort afvises med `409 Conflict`.

---

### US-11: Forsendelse, donation og plukliste med automatisk EMPTY
**Prioritet:** Must *(sendt)* / Should *(doneret)* · **Krav:** FR-09, NFR-05 · **Gap:** D · **Entiteter:** `Shipment`, `ShipmentItem`, `InventoryBag`, `CardItem`, `OwnershipLog`

> **Som** lageransvarlig  
> **vil jeg** kunne markere hele eller dele af en poses indhold som sendt eller doneret og danne en plukliste  
> **så** jeg hurtigt kan plukke de rigtige kort fra poserne, og så tømte poser automatisk markeres som `EMPTY` med fuld historik.

**Conversation (Noter til Spec-Kit):**
- Ved forsendelse oprettes en `Shipment` (`REQUESTED` → `PICKING` → `SHIPPED`, evt. med `tracking_nr`) samt `ShipmentItem`-rækker for hvert valgt `CardItem`.
- Valgte kort skifter status til `PENDING_SHIPMENT` og ved endelig afsendelse/udlevering til `SHIPPED` — **kort slettes aldrig** fra databasen.
- Ved **donation** overdrages ejerskabet/udtagningen og logges i `OwnershipLog` med `type = 'DONATION'`; ved forsendelse logges `type = 'SHIPMENT'`.
- **Plukliste-gruppering:** Grupperes efter `InventarID`. Hvis *alle* aktive kort i en pose skal med, vises *"Tag hele pose #ID"*; ellers vises de specifikke kort med **navn, sæt, nummer, variant og billede** fra `CardCatalog`.
- **Automatisk `EMPTY`:** Når det sidste tilbageværende kort i en pose forlader lageret (`SHIPPED`), skifter `InventoryBag.status` automatisk til `EMPTY` i samme ACID-transaktion.

**Confirmation (Given / When / Then):**
1. **Happy path – plukliste for hel pose vs. delvis pose**
   - **Given** en `Shipment` indeholder alle 5 kort fra pose `822` og 2 af 5 kort fra pose `672`
   - **When** lageransvarlig genererer pluklisten for forsendelsen
   - **Then** grupperes pluklisten efter `InventarID` og viser *"Tag hele pose #822"* for pose `822`, samt de 2 specifikke kort (med navn, sæt, nummer, variant og billede) for pose `672`.
2. **Happy path – markér som afsendt og automatisk `EMPTY`**
   - **Given** pose `822` har 5 kort med `PENDING_SHIPMENT` knyttet til en `Shipment`, og ingen `IN_VAULT`-kort tilbage
   - **When** lageransvarlig markerer forsendelsen som `SHIPPED`
   - **Then** opdateres de 5 `CardItem` til `SHIPPED`, `Shipment` sættes til `SHIPPED`, `OwnershipLog` får en `SHIPMENT`-post pr. kort, og pose `822` skifter automatisk status til `EMPTY` i én samlet transaktion.
3. **Delvis udtagning – posen forbliver `ACTIVE`**
   - **Given** pose `672` har 5 kort, hvoraf 2 markeres som `SHIPPED` (eller doneret) og 3 stadig har `IN_VAULT`
   - **When** forsendelsen/donationen gennemføres
   - **Then** forbliver pose `672` i status `ACTIVE`.

**Succeskriterier:**
- [ ] Pluklisten grupperer korrekt efter `InventarID` og skelner mellem *"Tag hele pose #ID"* og enkeltkort med fuld `CardCatalog`-info.
- [ ] `CardItem`-rækker slettes aldrig ved afsendelse eller donation.
- [ ] Posen skifter automatisk til `EMPTY` præcis når 0 kort i posen har status `IN_VAULT` / `LOCKED_IN_TRADE` / `PENDING_SHIPMENT`.
- [ ] Hele afsendelsen/donationen inkl. `OwnershipLog` og pose-status kører i én ACID-transaktion.

---

### US-12: Backend-endpoint til kundens kort på lager
**Prioritet:** Should *(kun backend)* · **Krav:** FR-10, NFR-02 · **Gap:** E · **Entiteter:** `User`, `CardItem`, `CardCatalog`

> **Som** kunde *(via fremtidig kundevendt integration)*  
> **vil jeg** kunne få udleveret en samlet oversigt over mine egne kort på lager via et REST-endpoint  
> **så** der findes et dokumenteret API-grundlag for en fremtidig digital kundeportefølje.

**Conversation (Noter til Spec-Kit):**
- Der bygges **ingen** kundevendt brugerflade i MVP'en — kun backend/REST-endpointet (dokumenteret i OpenAPI/Swagger).
- Endpointet (fx `GET /api/v1/customers/{id}/cards`) returnerer kun kort hvor `current_owner_id = {id}` og `status = 'IN_VAULT'` på tværs af alle poser, joinet med `CardCatalog`.
- **Autorisation (NFR-02):** En logget ind kunde (`CUSTOMER`) må kun hente sine egne kort (`403 Forbidden` ved forsøg på at læse en anden kundes kort). `Lageransvarlig`/`Streamer` må slå op på kunden.

**Confirmation (Given / When / Then):**
1. **Happy path – kunden henter egne kort**
   - **Given** `Ejer 42` har 2 `IN_VAULT`-kort i pose `672` og 4 `IN_VAULT`-kort i pose `822` samt 1 `SHIPPED`-kort
   - **When** der kaldes `GET /api/v1/customers/42/cards` med gyldig adgang for `Ejer 42`
   - **Then** returnerer API'et HTTP `200` med præcis de 6 `IN_VAULT`-kort joinet med `CardCatalog`-metadata (og ikke det afsendte kort).
2. **Sikkerhed – adgang til anden kundes kort**
   - **Given** brugeren er logget ind med rollen `CUSTOMER` som `Ejer 67`
   - **When** brugeren kalder `GET /api/v1/customers/42/cards`
   - **Then** afviser systemet kaldet med HTTP `403 Forbidden`.

**Succeskriterier:**
- [ ] Endpointet er dokumenteret i OpenAPI/Swagger UI og returnerer kun `IN_VAULT`-kort for den pågældende `current_owner_id`.
- [ ] `CUSTOMER`-rolle kan ikke tilgå andre kunders kort (`403 Forbidden`).

---

### US-13: Ejerskabsoverdragelse (bytte) og salg til store credit
**Prioritet:** Should *(kun backend)* · **Krav:** FR-12, NFR-05 · **Gap:** F · **Entiteter:** `CardItem`, `User`, `OwnershipLog`

> **Som** lageransvarlig  
> **vil jeg** kunne overdrage ejerskabet af et kort til en anden kunde (bytte) eller til virksomhedens systemkonto (`SYSTEM_COMPANY` ved store credit) uden fysisk håndtering  
> **så** byttehandel og opkøb kan ske digitalt i én sporbar transaktion uden at flytte kortene mellem poser.

**Conversation (Noter til Spec-Kit):**
- Kernen i *vaulting*-mønstret: Ejerskab ligger på `CardItem.current_owner_id`, ikke på `InventoryBag`.
- Ved **bytte** opdateres `current_owner_id` til modtagerens `user_id`, og `OwnershipLog` får en post med `type = 'TRADE'`.
- Ved **salg til store credit** opdateres `current_owner_id` til systemkontoen `SYSTEM_COMPANY`, kundens `store_credit` opdateres i `User`, og `OwnershipLog` får en post med `type = 'BUYBACK'`.
- Begge operationer skal udføres i **én samlet ACID-databasetransaktion** (NFR-05): Enten gennemføres både ejerskifte, evt. store credit-opdatering og `OwnershipLog`-indsættelse, eller også rulles alt tilbage.
- Fysisk pose (`inventar_id`) ændres **ikke**.

**Confirmation (Given / When / Then):**
1. **Happy path – bytte mellem to kunder uden fysisk flytning**
   - **Given** kort `Kort 24y1` i pose `672` ejes af `Ejer 67` (status `IN_VAULT` eller `LOCKED_IN_TRADE`)
   - **When** ejerskabet overdrages til `Ejer 42` som bytte
   - **Then** opdateres `CardItem.current_owner_id` til `Ejer 42`, `inventar_id` forbliver `672`, status sættes tilbage til `IN_VAULT`, og der indsættes en `TRADE`-post (`from: Ejer 67`, `to: Ejer 42`) i `OwnershipLog` i samme transaktion.
2. **Happy path – salg til store credit (`SYSTEM_COMPANY`)**
   - **Given** kort `Kort 35s5` ejes af `Ejer 67` og sælges til virksomheden for `50 kr.` i store credit
   - **When** buyback-transaktionen udføres
   - **Then** opdateres `CardItem.current_owner_id` til `SYSTEM_COMPANY`, `Ejer 67`'s `store_credit` forøges med `50`, og `OwnershipLog` får en `BUYBACK`-post (`from: Ejer 67`, `to: SYSTEM_COMPANY`) i én samlet ACID-transaktion.
3. **Fejlscenarie – rollback ved transaktionsfejl**
   - **Given** en ejerskabsændring startes, men skrivning til `OwnershipLog` fejler
   - **When** transaktionen afbrydes
   - **Then** rulles hele transaktionen tilbage, så `current_owner_id` og `store_credit` forbliver uændrede.

**Succeskriterier:**
- [ ] `OwnershipLog` er append-only (ingen `UPDATE`/`DELETE` på log-rækker).
- [ ] Integrationstest verificerer atomar rollback, hvis en del af transaktionen fejler.
- [ ] `inventar_id` på `CardItem` ændres aldrig ved bytte eller buyback.

---

### US-14: Rollebaseret adgangskontrol (RBAC) og dataminimering
**Prioritet:** Must · **Krav:** NFR-02, NFR-03, NFR-04 · **Gap:** – · **Entiteter:** `User`

> **Som** systemejer (lageransvarlig og streamer)  
> **vil jeg** have login med rollebaseret adgangskontrol (`Streamer`, `Lageransvarlig`, `Customer`) samt beskyttelse af secrets og persondata  
> **så** uautoriserede ikke kan ændre lagerdata, og vi overholder GDPR og sikkerhedskrav til produktion.

**Conversation (Noter til Spec-Kit):**
- Skarp skelnen mellem **autentificering (`401 Unauthorized`)** og **autorisation (`403 Forbidden`)**.
- Roller:
  - `Streamer`: Oprette poser, registrere kort, vælge aktiv pose, scanne `InventarID` (samt se relevante ordrer).
  - `Lageransvarlig` (`ADMIN`): Alt som `Streamer` + ordreoprettelse/-synk, lageroverblik, søgning, forsendelse/pluklister, donation, ejerskabsændring, rette registreringer og ændre værdigrænse.
  - `Customer`: Kun read-only adgang til egne `IN_VAULT`-kort (FR-10).
- Alle passwords, tokens og API-nøgler ligger i `.env` (uden for Git og `docker-compose.yml`).

**Confirmation (Given / When / Then):**
1. **Manglende login (`401`)**
   - **Given** en klient ikke er autentificeret (intet/ugyldigt token eller session)
   - **When** klienten kalder et beskyttet API-endpoint (fx `POST /api/v1/orders` eller `GET /api/v1/bags`)
   - **Then** afvises kaldet med HTTP `401 Unauthorized`.
2. **Forkert rolle (`403`)**
   - **Given** brugeren er logget ind med rollen `Streamer` (eller `Customer`)
   - **When** brugeren forsøger at oprette en forsendelse/plukliste eller ændre bulk-værdigrænsen (som kræver `Lageransvarlig`)
   - **Then** afvises kaldet med HTTP `403 Forbidden`.
3. **Dataminimering og secrets**
   - **Given** kodebase, database og `.env.example`
   - **When** systemet bygges og startes med `docker compose up`
   - **Then** findes ingen rigtige secrets/passwords i Git-historik eller `docker-compose.yml`, og kundedata indeholder kun fornavn + forbogstav og Twitch-navn.

**Succeskriterier:**
- [ ] Alle beskyttede endpoints returnerer `401` uden gyldigt login og `403` ved utilstrækkelig rolle.
- [ ] `.env` er i `.gitignore`, og kun `.env.example` committes til Git.
- [ ] Automatiske tests dækker RBAC-matricen på tværs af de centrale endpoints.

---

## Klar til næste skridt i GitHub Spec Kit

Disse 14 user stories kan bruges direkte som input til Spec-Kit i rækkefølgen:
1. **`/constitution`**: Fastlæg de 8 arkitektur- og kvalitetsprincipper fra `kravliste.md` (vaulting-mønster, stream-first, append-only `OwnershipLog` + ACID, 3-lags arkitektur, test-disciplin, dataminimering, Docker Compose, ingen ændring i eksterne systemer).
2. **`/specify`**: Referér til `user_stories.md` (US-01 til US-14) samt datamodellen i `kravliste.md` som funktionel specifikation.
3. **`/clarify` → `/plan` → `/tasks` → `/implement` → `/converge`**: Nedbryd hvert `Succeskriterier`-punkt til automatiske tests og lodrette skiver.
