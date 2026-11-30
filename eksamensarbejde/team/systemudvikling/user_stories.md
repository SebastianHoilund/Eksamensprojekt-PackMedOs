# PackMedOs – User Stories (Systemudvikling & Spec-Kit)

> **1:1-kopi** af de 12 User Stories (`US-01`–`US-12`) på FigJam-siden **User Stories** (`264:13434`).  
> Bygger på [kravliste.md](file:///c:/Users/Hunte/Documents/EK/3%20Semester/Eksamensprojekt-PackMedOs/eksamensarbejde/team/systemudvikling/kravliste.md) og bruges som direkte grundsten i **GitHub Spec-kit** (`/specify` → `/plan` → `/tasks` → `/implement` → `/converge`).

---

## Oversigt

| US-ID | Titel | Prioritet | Krav | Gap | Primære entiteter |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **US-01** | Automatisk ordrehentning fra simuleret Shopify-API | Must *(simuleret Shopify)* | FR-02, NFR-08 | A, G | `User`, `Order` |
| **US-02** | Opret pose med fortløbende Inventar ID og label | Must | FR-03 | A | `Order`, `InventoryBag` |
| **US-03** | Vælg aktiv pose og registrér kort automatisk | Must | FR-04, NFR-01, NFR-05, NFR-07 | A, B | `InventoryBag`, `CardCatalog`, `CardItem`, `OwnershipLog` |
| **US-04** | Lokalt open source-scannerværktøj og pris-cache | Must *(open source)* | FR-13, NFR-04, NFR-08 | A, B | `CardCatalog`, `CardItem` |
| **US-05** | Implicit fysisk placering efter fortløbende Inventar ID | Must | FR-06 | C | `InventoryBag` |
| **US-06** | Søg pose/kort frem via Inventar ID (QR) eller kunde | Must | FR-07, NFR-07 | C, D | `InventoryBag`, `CardItem`, `CardCatalog`, `User` |
| **US-07** | Enkelt lageroverblik over kort på lager og liggetid | Must | FR-08 | C | `InventoryBag`, `CardItem`, `User` |
| **US-08** | Registrér anmodning på pose eller udvalgte kort | Must *(kun backend)* | FR-11, NFR-05 | D | `CardItem`, `Shipment`, `OwnershipLog` |
| **US-09** | Forsendelse, donation og plukliste med automatisk EMPTY | Must *(sendt)* / Should *(doneret)* | FR-09, NFR-05 | D | `Shipment`, `ShipmentItem`, `InventoryBag`, `CardItem`, `OwnershipLog` |
| **US-10** | Backend-endpoint til kundens kort på lager og historik | Should *(kun backend)* | FR-10, NFR-02 | E | `User`, `CardItem`, `CardCatalog` |
| **US-11** | Ejerskabsoverdragelse (bytte) og salg til store credit | Should *(kun backend)* | FR-12, NFR-05 | F | `CardItem`, `User`, `OwnershipLog` |
| **US-12** | Rollebaseret adgangskontrol (JWT), 3-lags Python & tests | Must | NFR-02, NFR-03, NFR-04, NFR-05, NFR-06 | – | `User` |

---

## Detaljerede User Stories (1:1 med FigJam)

### US-01: Automatisk ordrehentning fra simuleret Shopify-API
**Prioritet:** Must (simuleret Shopify) · **Krav:** FR-02, NFR-08 · **Gap:** A, G · **Entiteter:** `User`, `Order`

**1. CARD (User Story)**
> Som lageransvarlig  
> vil jeg have ordrer hentet automatisk fra Shopify,  
> så jeg ikke skal taste dem manuelt.

**2. CONVERSATION (Fra kravliste.md + teamets noter)**
- Mock-service i Docker Compose med samme JSON-struktur som Shopify, så rigtig Shopify kan kobles på senere.
- Ingen manuel backup: hvis Shopify er nede, er webshoppen alligevel nede.

**3A. CONFIRMATION — Happy Path (Given / When / Then)**
- **GIVEN** den simulerede Shopify-API svarer med nye ordrer
- **WHEN** systemet henter ordrer fra Shopify-adapteren
- **THEN** oprettes Order og User automatisk uden dubletter.

**3B. CONFIRMATION — Fejl / Edge Case (Given / When / Then)**
- **GIVEN** den simulerede Shopify-API er nede eller giver fejl
- **WHEN** systemet forsøger at hente ordrer
- **THEN** vises en tydelig fejl/advarsel (HTTP 502/503), eksisterende data forbliver intakte, og ingen dubletter oprettes.

**4. SUCCESKRITERIER (Acceptkriterier fra kravliste)**
- [ ] Mock Shopify-service kører i Docker Compose
- [ ] Samme datastruktur som Shopify (Port/Adapter)
- [ ] Idempotent import + fejlhåndtering ved nedetid (uden manuel backup)

**TEAMETS NOTER / BESLUTTET**
- **Synkronisering:** Manuel *"Synkronisér ordrer"*-knap (`POST /api/v1/orders/sync`) + valgfri webhook (`POST /api/v1/webhooks/shopify/orders`) eller polling hvert 30.–60. sek.
- **Mock-payload fra Shopify** *(dataminimeret til `fornavn + forbogstav` ved import pga. NFR-03)*:
  ```json
  {
    "id": 5182934012,
    "order_number": 1042,
    "created_at": "2026-11-30T19:00:00Z",
    "customer": { "first_name": "Mads", "last_name": "Kristensen", "email": "mads@example.dk" },
    "note_attributes": [{ "name": "twitch_name", "value": "MadsTCG" }],
    "line_items": [{ "title": "Pokémon 151 Booster Pack", "quantity": 3 }]
  }
  ```

---

### US-02: Opret pose med fortløbende Inventar ID og label
**Prioritet:** Must · **Krav:** FR-03 · **Gap:** A · **Entiteter:** `Order`, `InventoryBag`

**1. CARD (User Story)**
> Som lageransvarlig  
> vil jeg oprette en pose med et unikt, fortløbende Inventar ID på en ordre og udskrive en label,  
> så posen kan identificeres.

**2. CONVERSATION (Fra kravliste.md + teamets noter)**
- InventarID er auto-increment og fortløbende med startstatus ACTIVE.
- Label vises/printes med InventarID (QR-kode + tekst) og OriginalOrderID.
- Erstatter håndskrevet mærkning på ziplock-pose.

**3A. CONFIRMATION — Happy Path (Given / When / Then)**
- **GIVEN** en eksisterende ordre (Order)
- **WHEN** jeg opretter en pose på ordren
- **THEN** genereres et unikt, fortløbende InventarID (ACTIVE) og en printbar QR-label.

**3B. CONFIRMATION — Fejl / Edge Case (Given / When / Then)**
- **GIVEN** ordren ikke findes (ugyldigt OrderID)
- **WHEN** jeg forsøger at oprette en pose
- **THEN** afvises oprettelsen med 404/400 fejl.

**4. SUCCESKRITERIER (Acceptkriterier fra kravliste)**
- [ ] Auto-increment InventarID med status ACTIVE
- [ ] Label med QR-kode + tekst (InventarID) og OriginalOrderID
- [ ] Flere poser kan knyttes til samme ordre

**TEAMETS NOTER / MANGLER AT UDFYLDE**
- Label-format / størrelse til printer? Som udgangspunkt i format af: *“Zebra Label roll, 50.8 x 38.1mm”*
- En pose kan oprettes før eller under stream.

---

### US-03: Vælg aktiv pose og registrér kort automatisk
**Prioritet:** Must · **Krav:** FR-04, NFR-01, NFR-05, NFR-07 · **Gap:** A, B · **Entiteter:** `InventoryBag`, `CardCatalog`, `CardItem`, `OwnershipLog`

**1. CARD (User Story)**
> Som streamer  
> vil jeg vælge den aktive ordre/pose og få kortene registreret automatisk ved scanning,  
> så registreringen ikke forstyrrer streamen, samt spare for lager tid efter stream.

**2. CONVERSATION (Fra kravliste.md + teamets noter)**
- Kun 1 aktiv pose ad gangen (vælges manuelt og lukkes før næste vælges – ingen ekstra scan ved tilføjelse til lager).
- Ved registrering/lukning gemmes kunden som `current_owner_id` (`IN_VAULT`) og logges i `OwnershipLog` (`INIT`).
- Prisgrænse (standard 10 kr.) adskiller bulk og hits – lageransvarlig kan ændre grænsen og rette.

**3A. CONFIRMATION — Happy Path (Given / When / Then)**
- **GIVEN** jeg har valgt en aktiv pose og scanner et kort
- **WHEN** API modtager `univ_kort_id`
- **THEN** slås kort + pris op i `CardCatalog`, og `CardItem` oprettes med status `IN_VAULT`.

**3B. CONFIRMATION — Fejl / Edge Case (Given / When / Then)**
- **GIVEN** ingen aktiv pose er valgt (eller ukendt kort-ID)
- **WHEN** scanneren sender `univ_kort_id`
- **THEN** returneres tydelig fejl, og intet kort oprettes uden pose.

**4. SUCCESKRITERIER (Acceptkriterier fra kravliste)**
- [ ] Manuel valg af 1 aktiv ordre/pose ved siden af OBS (NFR-01)
- [ ] REST-endpoint modtager `univ_kort_id`, opretter `CardItem` (`IN_VAULT`) og logger `OwnershipLog` (`INIT`)
- [ ] Konfigurerbar bulk-grænse (standard 10 kr.) + rettelse

**TEAMETS NOTER / BESLUTTET**
- **Endpoint:** `POST /api/v1/bags/{inventar_id}/cards`
  - **Request:** `{ "univ_kort_id": "sv3pt5-199" }`
  - **Response (`201 Created`):** `{ "unik_kort_id": "c7a1f2e0-...", "inventar_id": 734, "univ_kort_id": "sv3pt5-199", "current_owner_id": 42, "status": "IN_VAULT", "is_hit": true, "cached_price": 149.50, "card": { "name": "Charizard ex", "set_code": "sv3pt5", "card_number": "199", "variant": "SIR" } }`
- **UI:** I MVP vises kortdata i systemvinduet. Hvis det er en “Hit”, renderes kortets data live på OBS streamen (laves manuelt).

---

### US-04: Lokalt open source-scannerværktøj og pris-cache
**Prioritet:** Must (open source) · **Krav:** FR-13, NFR-04, NFR-08 · **Gap:** A, B · **Entiteter:** `CardCatalog`, `CardItem`

**1. CARD (User Story)**
> Som streamer  
> vil jeg scanne kortene med kameraet via et lokalt open source-værktøj (GitHub),  
> så vi undgår betalt abonnement (~400 kr./md.).

**2. CONVERSATION (Fra kravliste.md + teamets noter)**
- Priser gemmes kun i `CardCatalog` (`cached_price` + `price_updated_at` med kort TTL, fx 30 min) – aldrig på `CardItem`.
- Kortets værdi (`cached_price`) udstilles i MVP via portefølje-endpointet (`US-10`) sammen med øvrige kortdata fra `US-03`.
- Cardmarket API-nøgler ligger i `.env` (NFR-04).

**3A. CONFIRMATION — Happy Path (Given / When / Then)**
- **GIVEN** kamera-scanneren genkender et kort
- **WHEN** den sender `univ_kort_id` til kortlageret
- **THEN** caches prisen i `CardCatalog`, og kortet registreres hurtigt.

**3B. CONFIRMATION — Fejl / Edge Case (Given / When / Then)**
- **GIVEN** scanneren eller Cardmarket-API'et er nede
- **WHEN** kort skal registreres
- **THEN** kan streameren registrere kortet manuelt (NFR-08).

**4. SUCCESKRITERIER (Acceptkriterier fra kravliste)**
- [ ] Integration/mellemled til lokalt GitHub-scannerværktøj
- [ ] Pris-cache i `CardCatalog` med TTL (API-nøgler i `.env`)
- [ ] Manuel fallback hvis scanner/Cardmarket fejler

**TEAMETS NOTER / BESLUTTET**
- **Link til valgte GitHub-repo + licens-tjek:** `https://github.com/HanClinto/CollectorVision`
- **Format / Adapter:** Et lille Python-mellemled/adapter oversætter outputtet fra `CollectorVision` til vores eget rene API-format (`{"univ_kort_id": "<set_code>-<card_number>"}` mod `POST /api/v1/bags/{inventar_id}/cards`), så 3-lags backenden er helt afkoblet fra scannerens interne format.

---

### US-05: Implicit fysisk placering efter fortløbende Inventar ID
**Prioritet:** Must · **Krav:** FR-06 · **Gap:** C · **Entiteter:** `InventoryBag`

**1. CARD (User Story)**
> Som lageransvarlig  
> vil jeg lægge poser på lager i den nyeste åbne kasse ud fra fortløbende Inventar ID,  
> så fysisk placering er implicit uden DB-felt.

**2. CONVERSATION (Fra kravliste.md + teamets noter)**
- Poser sorteres aldrig efter kunde.
- Der gemmes bevidst INTET `placering`- eller `box_id`-felt på `InventoryBag`.
- Halvtomme nabokasser kan komprimeres fysisk uden IT-synkronisering.

**3A. CONFIRMATION — Happy Path (Given / When / Then)**
- **GIVEN** en pose er færdigbehandlet med `InventarID` (fx `#734`)
- **WHEN** den lægges i den nyeste åbne kasse
- **THEN** findes den senere deterministisk via sit fortløbende `InventarID`.

**3B. CONFIRMATION — Fejl / Edge Case (Given / When / Then)**
- **GIVEN** to kasser komprimeres fysisk på reolen
- **WHEN** kasserne flyttes sammen
- **THEN** kræves ingen opdatering i databasen, fordi rækkefølgen bevares.

**4. SUCCESKRITERIER (Acceptkriterier fra kravliste)**
- [ ] Intet `placering`-/`box_id`-felt i `InventoryBag`-tabellen
- [ ] `InventarID` er strengt fortløbende (auto-increment)

**TEAMETS NOTER / MANGLER AT UDFYLDE**
- Sådan mærkes kasserne fysisk på Billy-reolen: fx `400-733`, `734-____` (nuværende kasse ikke fyldt endnu / blank max).

---

### US-06: Søg pose/kort frem via Inventar ID (QR) eller kunde
**Prioritet:** Must · **Krav:** FR-07, NFR-07 · **Gap:** C, D · **Entiteter:** `InventoryBag`, `CardItem`, `CardCatalog`, `User`

**1. CARD (User Story)**
> Som lageransvarlig  
> vil jeg søge via Inventar ID (eller QR-scan) eller kunde,  
> så jeg hurtigt kan se indhold og ejerskab af en pose uden at åbne den.

**2. CONVERSATION (Fra kravliste.md + teamets noter)**
- Ved pose-søgning (`InventarID` / QR-scan): viser posestatus (`ACTIVE`/`EMPTY`), `OriginalOrderID` samt alle kort og deres ejere (OBS: én pose kan have delt ejerskab).
- Ved kunde-søgning: viser kundens kort (fremfor hele posen) inkl. hvilket `InventarID` hvert kort ligger i.
- Kan filtreres på status (`ACTIVE`/`EMPTY`, `IN_VAULT`, `SHIPPED`, doneret).

**3A. CONFIRMATION — Happy Path (Given / When / Then)**
- **GIVEN** der findes poser på lager
- **WHEN** jeg søger på `InventarID` eller kundenavn/Twitch-navn
- **THEN** vises posens status, `OriginalOrderID` og alle `CardItem` + `CardCatalog`-data.

**3B. CONFIRMATION — Fejl / Edge Case (Given / When / Then)**
- **GIVEN** der søges på et ikke-eksisterende `InventarID` eller ukendt kunde
- **WHEN** søgningen udføres
- **THEN** returneres tomt resultat / 404 med klar besked.

**4. SUCCESKRITERIER (Acceptkriterier fra kravliste)**
- [ ] Søgning via `InventarID` (inkl. QR-scan) og kunde
- [ ] Ved kundesøgning vises kundens egne kort (håndterer delt ejerskab i poser)
- [ ] Filter på status (`ACTIVE`/`EMPTY`, på lager, afsendt, doneret)
- [ ] Hurtig svartid (< 2 sek. som mål)

**TEAMETS NOTER / MANGLER AT UDFYLDE**
- Søgning skal også kunne filtreres på status (`ACTIVE` vs. `EMPTY`), eller om det er afsendt/doneret.

---

### US-07: Enkelt lageroverblik over kort på lager og liggetid
**Prioritet:** Must · **Krav:** FR-08 · **Gap:** C · **Entiteter:** `InventoryBag`, `CardItem`, `User`

**1. CARD (User Story)**
> Som lageransvarlig  
> vil jeg se et enkelt overblik over kort på lager (`IN_VAULT`), deres ejere og liggetid,  
> så vi kan minde kunder om forsendelse.

**2. CONVERSATION (Afklaring + kravliste)**
- Status-forskel: `ACTIVE`/`EMPTY` er status på POSEN (`InventoryBag`). `IN_VAULT`/`LOCKED_IN_TRADE`/`PENDING_SHIPMENT`/`SHIPPED` er status på KORTET (`CardItem`).
- Fokus er kort på lager (`IN_VAULT`) og deres liggetid (`created_at`) – ikke et KPI-dashboard.
- Standard liggetidsfilter: 60 dage (konfigurerbart ligesom bulk-grænsen).

**3A. CONFIRMATION — Happy Path (Given / When / Then)**
- **GIVEN** der ligger kort med status `IN_VAULT` (og evt. `SHIPPED`) i systemet
- **WHEN** jeg åbner lageroverblikket med filter > 60 dage (konfigurerbart)
- **THEN** vises antal `IN_VAULT`-kort, berørte kunder, aktive poser samt listen af kort over liggetidsgrænsen.

**3B. CONFIRMATION — Fejl / Edge Case (Given / When / Then)**
- **GIVEN** der ikke findes aktive poser over X dage
- **WHEN** filteret anvendes
- **THEN** vises 0 resultater uden fejl (`EMPTY`-poser udelades altid).

**4. SUCCESKRITERIER (Acceptkriterier fra kravliste)**
- [ ] Enkel liste/tal uden grafer eller dashboard
- [ ] Tæller og viser kort på lager (`status = IN_VAULT`) + tilhørende poser/kunder
- [ ] Konfigurerbart liggetidsfilter (standard 60 dage via `created_at`)

**TEAMETS NOTER / MANGLER AT UDFYLDE**
- Standardværdien for X dage (fx 30 eller 60 dage): **60** (kan justeres ligesom lageret kan justere bulk-værdi).

---

### US-08: Registrér anmodning på pose eller udvalgte kort
**Prioritet:** Must (kun backend) · **Krav:** FR-11, NFR-05 · **Gap:** D · **Entiteter:** `CardItem`, `Shipment`, `OwnershipLog`

**1. CARD (User Story)**
> Som lageransvarlig  
> vil jeg registrere en anmodning (bytte, store credit, donation, forsendelse) på en pose eller udvalgte kort,  
> så videre håndtering kan styres sikkert.

**2. CONVERSATION (Fra kravliste.md + teamets noter)**
- MVP'en udstiller et backend REST-API, så en kundevendt frontend kan kobles på i fremtiden (ingen kunde-UI i MVP).
- Kortene låses i relevant status (`PENDING_SHIPMENT` eller `LOCKED_IN_TRADE`).
- Grundlag for både pluklister (`US-09`) og ejerskifte (`US-11`).

**3A. CONFIRMATION — Happy Path (Given / When / Then)**
- **GIVEN** en pose eller udvalgte kort med status `IN_VAULT`
- **WHEN** jeg registrerer en anmodning via backend/endpoint
- **THEN** sættes kortene i `PENDING_SHIPMENT` / `LOCKED_IN_TRADE`.

**3B. CONFIRMATION — Fejl / Edge Case (Given / When / Then)**
- **GIVEN** et valgt kort allerede er `LOCKED_IN_TRADE` eller `SHIPPED`
- **WHEN** anmodningen registreres
- **THEN** afvises handlingen med `409 Conflict` for at undgå dobbeltbrug.

**4. SUCCESKRITERIER (Acceptkriterier fra kravliste)**
- [ ] Backend kan registrere anmodning på hel pose eller enkeltkort
- [ ] Status skifter korrekt (`PENDING_SHIPMENT` / `LOCKED_IN_TRADE`)
- [ ] Låste/sendte kort kan ikke dobbelt-anmodes

**TEAMETS NOTER / BESLUTTET**
- **Endpoint:** `POST /api/v1/requests`
  - **Request** *(hele posen hvis `unik_kort_ids` udelades, ellers specifikke kort; `type`: `"SHIPMENT"`, `"DONATION"`, `"TRADE"`, `"BUYBACK"`)*:
    `{ "type": "SHIPMENT", "user_id": 42, "inventar_id": 734, "unik_kort_ids": ["c7a1f2e0-..."] }`
  - **Response (`201 Created`):**
    `{ "request_id": "req-901", "type": "SHIPMENT", "affected_cards": 1, "new_card_status": "PENDING_SHIPMENT" }`

---

### US-09: Forsendelse, donation og plukliste med automatisk EMPTY
**Prioritet:** Must (sendt) / Should (doneret) · **Krav:** FR-09, NFR-05 · **Gap:** D · **Entiteter:** `Shipment`, `ShipmentItem`, `InventoryBag`, `CardItem`, `OwnershipLog`

**1. CARD (User Story)**
> Som lageransvarlig  
> vil jeg markere hele eller dele af en pose som sendt/doneret og danne en plukliste,  
> så ejerskab og status er sporbare.

**2. CONVERSATION (Fra kravliste.md + teamets noter)**
- Donation: `current_owner_id` -> `SYSTEM_DONATION` + `OwnershipLog` (`DONATION`) i ACID-transaktion (status forbliver `IN_VAULT`).
- Forsendelse: `Shipment` + `ShipmentItem`, status `PENDING_SHIPMENT` -> `SHIPPED` (slettes aldrig).
- Plukliste grupperes efter `InventarID`; tom pose bliver automatisk `EMPTY`.

**3A. CONFIRMATION — Happy Path (Given / When / Then)**
- **GIVEN** kort er udvalgt til forsendelse eller donation
- **WHEN** pluklisten dannes og forsendelsen bekræftes
- **THEN** logges `OwnershipLog`, status bliver `SHIPPED`, og tomme poser markeres `EMPTY`.

**3B. CONFIRMATION — Fejl / Edge Case (Given / When / Then)**
- **GIVEN** en pose kun delvist tømmes (nogle kort bliver i posen)
- **WHEN** valgte kort markeres `SHIPPED`
- **THEN** forbliver posen `ACTIVE` for de resterende kort.

**4. SUCCESKRITERIER (Acceptkriterier fra kravliste)**
- [ ] Plukliste grupperet efter `InventarID` (`'Tag hele pose #ID'` eller enkeltkort)
- [ ] Donation -> `SYSTEM_DONATION` + ACID `OwnershipLog`
- [ ] Automatisk `EMPTY` når sidste kort forlader posen

**TEAMETS NOTER / MANGLER AT UDFYLDE**
- Pluklisten skal kunne vises i UI.

---

### US-10: Backend-endpoint til kundens kort på lager og historik
**Prioritet:** Should (kun backend) · **Krav:** FR-10, NFR-02 · **Gap:** E · **Entiteter:** `User`, `CardItem`, `CardCatalog`

**1. CARD (User Story)**
> Som kunde (sekundær)  
> vil jeg have systemet til at kunne vise mine kort PackMedOs har på lager,  
> så en fremtidig kundeportefølje kan vise dem.

**2. CONVERSATION (Fra kravliste.md + teamets noter)**
- MVP'en udstiller et REST-API (`GET /api/v1/users/{id}/cards`), så en kunde-frontend kan kobles på i fremtiden.
- Returnerer kundens kort på lager (`IN_VAULT`) samt historik over tidligere trukne og afsendte kort (`SHIPPED`).
- Inkluderer `CardCatalog`-data inkl. cached værdi (`cached_price`).

**3A. CONFIRMATION — Happy Path (Given / When / Then)**
- **GIVEN** en kunde har både `IN_VAULT`-kort og tidligere afsendte (`SHIPPED`) kort
- **WHEN** `GET /api/v1/users/{id}/cards` kaldes
- **THEN** returneres kundens kort på lager + historik over tidligere trukne/afsendte kort med `CardCatalog`-detaljer og værdi.

**3B. CONFIRMATION — Fejl / Edge Case (Given / When / Then)**
- **GIVEN** en bruger forsøger at hente en anden kundes kort uden admin-rolle
- **WHEN** kaldet modtages
- **THEN** afvises det med 401/403 (NFR-02).

**4. SUCCESKRITERIER (Acceptkriterier fra kravliste)**
- [ ] `GET /api/v1/users/{id}/cards` returnerer `IN_VAULT`-kort + historik (tidligere trukne/`SHIPPED`)
- [ ] Joinet med `CardCatalog` (navn, sæt, nummer, variant, billede og værdi)
- [ ] Ingen fremmed kundedata eksponeres (401/403)

**TEAMETS NOTER / MANGLER AT UDFYLDE**
- Præcis endpoint-sti: `GET /api/v1/users/{id}/cards`.

---

### US-11: Ejerskabsoverdragelse (bytte) og salg til store credit
**Prioritet:** Should (kun backend) · **Krav:** FR-12, NFR-05 · **Gap:** F · **Entiteter:** `CardItem`, `User`, `OwnershipLog`

**1. CARD (User Story)**
> Som lageransvarlig  
> vil jeg kunne overdrage ejerskab til en anden kunde eller til store credit uden fysisk håndtering,  
> så bytte og opkøb kan ske rent digitalt.

**2. CONVERSATION (Fra kravliste.md + teamets noter)**
- Kun backend-logik i MVP.
- Ved store credit overføres ejerskab til `SYSTEM_COMPANY`.
- Ændring af `current_owner_id` + `OwnershipLog` (`TRADE`/`BUYBACK`) sker i én ACID-transaktion – posen røres ikke fysisk.

**3A. CONFIRMATION — Happy Path (Given / When / Then)**
- **GIVEN** et kort med status `IN_VAULT` (eller `LOCKED_IN_TRADE`)
- **WHEN** ejerskab overdrages (bytte) eller sælges til `SYSTEM_COMPANY`
- **THEN** opdateres `current_owner_id` og `OwnershipLog` i én ACID-transaktion.

**3B. CONFIRMATION — Fejl / Edge Case (Given / When / Then)**
- **GIVEN** databasen fejler midt i overdragelsen (eller kortet er `SHIPPED`)
- **WHEN** transaktionen kører
- **THEN** rulles alt tilbage (rollback), så ejer og log altid stemmer.

**4. SUCCESKRITERIER (Acceptkriterier fra kravliste)**
- [ ] Overdragelse mellem kunder (`TRADE`) og til `SYSTEM_COMPANY` (`BUYBACK`)
- [ ] Én samlet ACID-transaktion med append-only `OwnershipLog`
- [ ] Ingen fysisk ændring af posen

**TEAMETS NOTER / MANGLER AT UDFYLDE**
- Hvordan beregnes/opdateres `User.store_credit` i MVP'en: Store Credit i MVP betyder at user får `+1 store_credit` (alle kort i MVP tælles som en værdi af “1” i MVP); fokus med dette i MVP er blot at kunne teste logikken virker mellem kunde og PackMedOs.

---

### US-12: Rollebaseret adgangskontrol (JWT), 3-lags Python & tests
**Prioritet:** Must · **Krav:** NFR-02, NFR-03, NFR-04, NFR-05, NFR-06 · **Gap:** – · **Entiteter:** `User`

**1. CARD (User Story)**
> Som systemejer/udvikler  
> vil jeg sikre JWT-autentificering, roller, 3-lags Python-arkitektur, GDPR-dataminimering, `.env`-secrets og automatiske tests,  
> så systemet er sikkert, testbart og opfylder eksamenskravene.

**2. CONVERSATION (Beslutning: Python + JWT + 3-lags arkitektur)**
- Auth: Stateless JWT (Bearer token) med roller (`Streamer` / `Lageransvarlig`); uden token -> 401, forkert rolle -> 403.
- Arkitektur: Python 3-lags arkitektur (API/Router -> Service/Domain -> Repository/DB) + dokumenteret OpenAPI/Swagger.
- Secrets/API-nøgler kun i `.env`; data persisteres i Docker volumes.

**3A. CONFIRMATION — Happy Path (Given / When / Then)**
- **GIVEN** en bruger logger ind og modtager en gyldig JWT med rollen `Streamer` eller `Lageransvarlig`
- **WHEN** brugeren kalder et tilladt REST-endpoint med Bearer-token og gyldigt input
- **THEN** udføres kaldet gennem 3-lags arkitekturen, og data persisteres i Docker volume.

**3B. CONFIRMATION — Fejl / Edge Case (Given / When / Then)**
- **GIVEN** et API-kald mangler JWT, har udløbet/ugyldig JWT eller forkert rolle
- **WHEN** Python-API'et modtager kaldet
- **THEN** returneres HTTP 401 (unauthenticated) eller 403 (forbidden).

**4. SUCCESKRITERIER (Acceptkriterier fra kravliste)**
- [ ] Stateless JWT-auth + 401/403 RBAC på alle beskyttede endpoints
- [ ] Python 3-lags arkitektur med OpenAPI/Swagger og secrets i `.env`
- [ ] Docker Compose med persistent volume + `pytest`-suite (unit & integration)

**TEAMETS NOTER / BESLUTTET STACK**
- Auth-mekanisme: **JWT** (Bearer token).
- Backend-sprog & arkitektur: **Python** i **3-lags arkitektur** (fx FastAPI).
- Test-rammeværk: **`pytest` + `httpx` / `TestClient`** (unit + API-integrationstests).

---

## Noter og overvejelser til rapporten (fra kommentar-post-its i FigJam)

Nedenstående punkter stammer direkte fra gruppens kommentar-post-its i FigJam (`Feedback og tanker til User Stories`) og dokumenterer de arkitektur- og scope-beslutninger, der kan inddrages i eksamensrapporten:

1. **Fravalg af manuel ordreoprettelse og fallback ved Shopify-nedetid *(tidl. US-01 & US-02)*:**
   > *"US01: Dette er meget niche user story, hvis shopify er nede. Og måske for niche til at være den første user story. I vores MVP havde vi vidst snakket om, at lave en mocked Shopify API der leger den er shopify API, hvor ordre sendes til systemet. Derfor er ordrenummer også automatisk? Vi forestiller os ikke det bliver nødtvendigt noglesinde at lave en ordre manuelt. Selv hvis dette ikke var en MVP og var fuld integreret, vil PackMedOs shoppen være nede hvis shopify også var nede og det er OKAY?"*  
   > *"US02- ret til at den ikke kan bruge manuel backup."*
2. **Fravalg af ekstra pose-scan ved tilføjelse til lager *(tidl. US-06 → flettet ind i US-03 & US-06)*:**
   > *"US06 - Rettelse: Posen skal IKKE scannes ved tilføjelse til lager, US04´s flow er alt der er nødvendigt. Posen er allerede valgt, der kun 1 pose aktiv ad gangen og streamer vælger næste pose manuelt efter forrige pose lukkes. Dog vil vi gerne tilpasse, så QR kode kan bruges til at efterfølgende at søge en pose op i databasen."*
3. **Kortværdi og historik i MVP'ens portefølje-API *(US-04 & US-10)*:**
   > *"US05- rettelse vi vil gerne vise kortets værdi i MVP, men som en del af vores portfølje endpoint. Evt sammen med det andet data fra US04."*  
   > *"US-12: Redigeret 1.CARD. tilføjet i sucesskriterie: “og værdi”. Skal også kunne se en historik, med kort kunden førhen har pulled og shipped."*
4. **Delt ejerskab i poser og søgevisning *(US-06)*:**
   > *"US08 - Rettelse: tilføjet “se indhold og ejerskab af pose uden at åbne den.” Tilføjet: (OBS på delt ejerskab af nogle posers indhold, vis evt indholdet/kortene frem for “posen”)."*
5. **Statusmodel for poser vs. kort og fokus på liggetid *(US-07)*:**
   > *"US09- Afklar med os: Er der forskel på status som “ACTIVE”, ”EMPTY” og status som “IN_VAULT” og “SHIPPED”? er det ene status for kort and det andet status for poser? For denne userstory er det vigtigste, at have overblik over kort (fremfor poser) der er på lager og deres liggetid."*
6. **API-first mod fremtidig kunde-frontend *(US-08)*:**
   > *"US-10: MVP’en skal som udgangspunkt udstille et APi, hvor brugeren kan se sine egne kort. Hertil kan en frond-end tilkobles i fremtiden."*
7. **Valg af JWT, Python 3-lags arkitektur og `pytest` *(US-12)*:**
   > *"US-14: Start en samtale om at hjælpe os med valget her: “Valg af auth-mekanisme (JWT / session) og test-rammeværk.”"* → Besluttet: Stateless **JWT**, **Python 3-lags arkitektur** og **`pytest`**.
8. **Afkobling af ekstern kortscanner via adapter-lag *(US-04)*:**
   > I stedet for at binde 3-lags backendens domæne- og API-lag til `HanClinto/CollectorVision`s interne format, oversætter et lille Python-mellemled (adapter / anti-corruption layer) scannerens output til vores eget rene API-format (`{"univ_kort_id": "<set_code>-<card_number>"}` mod `POST /api/v1/bags/{inventar_id}/cards`). Det gør scanneren udskiftelig uden ændringer i kernearkitekturen.
