# Pack Med Os – Kravliste til spec-kit (MVP: digitalt kortlager)

Opdateret 26/11-2026 efter gruppens beslutninger. Bygger på gap-analysen, BPMN TO-BE, waste, digital modenhed, VPC og interviewet 25/11.

## Formål og scope

MVP’en er et internt digitalt kortlager, hvor hver pose får et Inventar ID, og hvor ejerskabet af kortene registreres logisk i systemet i stedet for at være bundet til den fysiske placering. Kravene lukker gap A–E og G fra gap-analysen. For gap F (bytte og store credit) og gap E (kundeportefølje) bygges backend-logikken og API-endpoints i MVP’en, mens den kundevendte brugerflade udelades (kan evt. simuleres i en intern dev-test-UI). Kolonnen "Gap" viser, hvilket gap hvert krav lukker.

## Brugere og roller

| Rolle | Hvem | Behov | Rettigheder |
| --- | --- | --- | --- |
| Streamer | Jonas og Lars under stream | Registrere kort hurtigt uden at forstyrre streamen | Oprette poser, registrere kort, scanne Inventar ID |
| Lageransvarlig | Lars (indkøb, regnskab og lager) | Overblik over aktive poser, kort og kunder; finde poser via Inventar ID og håndtere forsendelse og donation | Alt som streamer + finde poser via Inventar ID, forsendelse, donation og lageroverblik |
| Kunde (sekundær) | Købere på packmedos.dk | Se egne kort på lager | Ingen kundevendt brugerflade i MVP’en – backend kan levere kundens kort (FR-10) |

## Funktionelle krav

MoSCoW: Must = MVP virker ikke uden · Should = vigtigt, men der findes en nødløsning · Could = hvis tiden tillader · Won’t = fremtid. Farver i prioritet: grøn = Must, gul = Should, grå = Could, lilla = Won’t.

| ID | Krav (som brugerhistorie) | Acceptkriterier | Prioritet | Gap |
| --- | --- | --- | --- | --- |
| FR-01 | Som lageransvarlig vil jeg oprette en ordre med kunde (fornavn + forbogstav og Twitch navn) og ordrenummer, så kortene kan knyttes til den. | Ordre kan oprettes manuelt med ordrenummer, kunde og antal pakker. Ordrenummer er unikt. | Must | A |
| FR-02 | Som lageransvarlig vil jeg have ordrer hentet automatisk fra Shopify, så jeg ikke skal taste dem. | Ordrer hentes fra en simuleret Shopify-API (mock service i Docker Compose) med samme struktur som Shopify, så den rigtige Shopify kan kobles på senere. Fejler integrationen, kan ordren oprettes manuelt (FR-01). | Must (simuleret Shopify) | A, G |
| FR-03 | Som lageransvarlig vil jeg oprette en pose med et unikt, fortløbende Inventar ID på en ordre og udskrive en label, så posen kan identificeres. | Systemet genererer et unikt, fortløbende `InventarID` (auto-increment) med status `ACTIVE`. Label kan vises/printes med `InventarID` (som QR-kode og tekst) samt `OriginalOrderID` som reference. | Must | A |
| FR-04 | Som streamer vil jeg vælge den aktive ordre/pose og derefter have kortene registreret automatisk, når de scannes med kameraet. | Den aktive ordre/pose vælges manuelt i MVP’en. Kortlageret modtager kortets universelle ID (`univ_kort_id`) fra scanneren via et dokumenteret REST-endpoint, slår kortdata og cached pris op i `CardCatalog` (eller Cardmarket) og opretter hvert kort i `CardItem` med `unik_kort_id`, `inventar_id`, `current_owner_id` og status `IN_VAULT`. Kort under en konfigurerbar værdigrænse (standard: under 10 kr.) kan klassificeres som bulk og kort over som hits; lageransvarlig kan ændre grænsen og rette registreringer. | Must | A |
| FR-05 | Som streamer vil jeg scanne posens Inventar ID, når kortene lægges i posen, så systemet bekræfter ordre og kunde. | Scanning viser ordre, kunde og registrerede kort. Forkert pose giver en tydelig advarsel. Ved bekræftelse registreres kunden som ejer (`current_owner_id`) af alt indhold med status `IN_VAULT`. | Must | B |
| FR-06 | Som lageransvarlig vil jeg lægge poser på lager i den nyeste åbne fysiske kasse ud fra et fortløbende Inventar ID, så fysisk placering er implicit uden manuel registrering i databasen. | Poser placeres i rækkefølge efter det fortløbende `InventarID` direkte i den nyeste, åbne fysiske kasse (fx `256-`) – aldrig efter kunde. Der gemmes bevidst intet `placering`- eller `box_id`-felt på `InventoryBag` i databasen (implicit fysisk sortering, så halvtomme nabokasser kan komprimeres fysisk uden IT-synkronisering). | Must | C |
| FR-07 | Som lageransvarlig vil jeg søge en pose frem via Inventar ID eller kunde og se posens status, indhold og ejere. | Søgning viser posens `InventarID` (som deterministisk angiver kassen på reolen), `OriginalOrderID`, posestatus (`ACTIVE`/`EMPTY`) samt alle tilknyttede kort (`CardItem` joinet med `CardCatalog`) med ejer og status. Målsætning: hurtigt svar – ikke et afgørende krav. | Must | C, D |
| FR-08 | Som lageransvarlig vil jeg se et enkelt lageroverblik: antal aktive poser, kort og kunder på lager samt poser, der har ligget længe. | Liste/tal uden grafer – ikke et dashboard. Viser `ACTIVE` poser (ikke `EMPTY`) og kan filtreres på "ligget mere end X dage" via `created_at`. | Must | C |
| FR-09 | Som lageransvarlig vil jeg markere hele eller dele af en poses indhold som sendt eller doneret og danne en plukliste, så ejerskab og status er sporbare. | Ved **donation** skifter valgte korts `current_owner_id` til donationskontoen (`SYSTEM_DONATION`) med `OwnershipLog.type = 'DONATION'` i én ACID-transaktion, mens status forbliver `IN_VAULT`. Ved **forsendelse** (både til kunder og af donerede kort) oprettes `Shipment` og `ShipmentItem`, og valgte kort skifter status til `PENDING_SHIPMENT` og ved afsendelse til `SHIPPED` (slettes aldrig). Pluklisten grupperes efter `InventarID` og viser enten *"Tag hele pose #ID"* eller de specifikke kort med navn, sæt, nummer, variant og billede fra `CardCatalog`. Når sidste kort forlader en pose, markeres posen automatisk som `EMPTY`. Historik logges i `OwnershipLog`. | Must (sendt) / Should (doneret) | D |
| FR-10 | Systemet kan levere en kundes kort på lager (grundlag for en fremtidig kundeportefølje). | Backend/REST-endpoint returnerer kun den valgte kundes kort (`current_owner_id` og `status = 'IN_VAULT'`) på tværs af poser, joinet med `CardCatalog`. Ingen kundevendt brugerflade i MVP’en. | Should (kun backend) | E |
| FR-11 | Som lageransvarlig vil jeg registrere en anmodning (bytte, store credit, donation, forsendelse) på en pose eller udvalgte kort. | Backend kan registrere en anmodning (`PENDING_SHIPMENT` / `LOCKED_IN_TRADE`) og føre den videre til ejerskabsændring eller udtagning. Bruges internt – ingen kundevendt brugerflade. | Must (kun backend) | D |
| FR-12 | Ejerskab kan overdrages til en anden kunde eller markeres som solgt til store credit uden fysisk håndtering. | `current_owner_id` opdateres (ved salg til store credit til virksomhedens systemkonto `SYSTEM_COMPANY`), og ændringen logges i `OwnershipLog` i én samlet ACID-databasetransaktion. Ingen fysisk håndtering eller ændring af posen. | Should (kun backend logik) | F |
| FR-13 | Som streamer vil jeg scanne kortene med kameraet via et lokalt open source scannerværktøj (fra GitHub), der genkender kortet og sender dets universelle ID til kortlageret. | Scannerværktøjet kører lokalt og leverer kortets universelle ID (`univ_kort_id`). Priser gemmes udelukkende i `CardCatalog` (`cached_price` og `price_updated_at` med kort TTL) – ikke på `CardItem`. Ingen frontend viser værdien i MVP’en. Fejler scanner eller Cardmarket, kan kortet registreres manuelt (NFR-08). | Must (gratis open source værktøj) | A, B |

## Ikke-funktionelle krav og kvalitetsattributter

De tre vigtigste kvalitetsattributter er brugbarhed under stream, sikkerhed og pålidelighed. Skalerbarhed vælges bevidst fra, fordi virksomheden ikke vil vokse (en stor dag er 17 pakker).

| ID | Krav | Målbart kriterium | Kilde |
| --- | --- | --- | --- |
| NFR-01 | Virker sammen med OBS og forstyrrer ikke streamen | Kan bruges i et browservindue ved siden af OBS. Målsætning: registrering skal være hurtig nok til ikke at forstyrre streamen – tid er ikke et afgørende krav. | Interview: eneste krav fra ejerne |
| NFR-02 | Autentificering og roller | Login kræves for interne brugere (Streamer og Lageransvarlig); uden login 401, forkert rolle 403. Der er intet kundelogin eller kundevendt frontend i MVP’en; backend-endpoints til kundedata returnerer kun den forespurgte kundes egne kort | Opgavekrav, fokusområde 9 |
| NFR-03 | Persondata minimeres (GDPR) | Kun fornavn + forbogstav, Twitch-navn og e-mail gemmes om kunden | Interview: konvention i dag |
| NFR-04 | Secrets ligger uden for koden | Passwords og API nøgler i .env, ikke i git eller compose filen | Fokusområde 9 |
| NFR-05 | Pålidelighed og sporbarhed | Ingen ændring af ejerskab uden log (hvem, hvad, hvornår). Data overlever genstart af containere (volume) | Waste: tryghed og dobbelttjek |
| NFR-06 | Klar til produktion | Validering af input, fejlhåndtering med forståelige beskeder, automatiske tests af kernefunktioner | Opgavekrav |
| NFR-07 | Svartid | Målsætning: søgning og scanning svarer hurtigt (fx under 2 sek.) – ikke et afgørende krav. | Fokusområde 2 |
| NFR-08 | Robust over for eksterne systemer | Er Shopify eller kortscanneren nede, kan ordrer og kort registreres manuelt, og streamen kan fortsætte | Fokusområde 8 |

Tekniske rammer fra opgaven: 3-lags arkitektur, dokumenteret REST API (OpenAPI/Swagger), Docker og Docker Compose, kildekode og spec-kit-filer på GitHub, begrundet valg af database og et udvalg af de vigtigste prompts i rapporten.

## Datamodel (udkast)

Tilrettet efter inventar- og databasekonceptet (Single Source of Truth / vaulting-mønster). Kernen er, at ejerskab ligger på det enkelte fysiske kort (`CardItem`) – ikke på posen (`InventoryBag`). Priser gemmes ikke på `CardItem`, men i opslagstabellen `CardCatalog` med kortlevet cache. Fysisk placering gemmes bevidst ikke i databasen, men er deterministisk ud fra det fortløbende `inventar_id`. Relationerne taler for en relationel database (fx PostgreSQL).

| Entitet | Vigtige felter | Relationer |
| --- | --- | --- |
| `User` | `user_id`, `name` (fornavn + forbogstav / Twitch navn), `email`, `store_credit`, `role` (`CUSTOMER`, `ADMIN`, `SYSTEM_COMPANY`, `SYSTEM_DONATION`) | Afgiver ordrer og forsendelser; ejer `CardItem` (inkl. virksomhedens `SYSTEM_COMPANY`-konto og `SYSTEM_DONATION`-kontoen) |
| `Order` | `order_id`, `user_id`, `created_at` (evt. Shopify ordrenummer, antal pakker) | Tilhører én `User`; producerer `1..*` `InventoryBag` |
| `InventoryBag` | `inventar_id` *(auto-increment, fortløbende)*, `original_order_id`, `status` (`ACTIVE`, `EMPTY`), `created_at` *(intet `placering`/`box_id`-felt)* | Oprettet fra én `Order`; indeholder `1..*` `CardItem` |
| `CardCatalog` | `univ_kort_id`, `cardmarket_product_id`, `name`, `set_code`, `card_number`, `variant`, `image_url`, `cached_price`, `price_updated_at` | Beskriver `0..*` `CardItem` (normaliserede kortdata + kortlevet pris-cache) |
| `CardItem` | `unik_kort_id`, `univ_kort_id`, `inventar_id`, `current_owner_id`, `status` (`IN_VAULT`, `LOCKED_IN_TRADE`, `PENDING_SHIPMENT`, `SHIPPED`), `created_at` *(ingen pris)* | Ligger i én `InventoryBag`; peger på én `CardCatalog`; ejes af én `User` |
| `OwnershipLog` | `log_id`, `unik_kort_id`, `from_user_id`, `to_user_id`, `type` (`INIT`, `TRADE`, `BUYBACK`, `DONATION`, `SHIPMENT`), `reference_id`, `created_at` | Append-only revisionsspor for alle ejerskift på `CardItem` (NFR-05) |
| `Shipment` | `shipment_id`, `user_id`, `status` (`REQUESTED`, `PICKING`, `SHIPPED`), `tracking_nr`, `created_at` | Bestilles af én `User`; inkluderer `1..*` `ShipmentItem` |
| `ShipmentItem` | `(shipment_id, unik_kort_id)`, `picked_at` | Koblingstabel mellem `Shipment` og de konkrete `CardItem`, der skal plukkes (`0..1`) |

## Uden for scope

- Kundevendte brugerflader til portefølje, bytte og store credit – logikken findes i backend, men intet kundevendt bygges.
- OBS-overlay med trukne kort samt automatisk valg af aktiv ordre via shaft-køsystemet (fremtid – i MVP’en vælges ordren manuelt).
- Dashboard, KPI’er og Tableau – ejerne fravælger bevidst at styre efter tal.
- Ændringer i Shopify, e-conomic, moms og regnskab samt i det eksisterende køsystem.
- Betaling og checkout (fragt købes fortsat på hjemmesiden).

## Input til spec-kit

Rækkefølgen i spec-kit er constitution → specify → plan → tasks → implement → converge (som opgaven kræver). Principperne går i `/constitution`, og teksten nedenfor kan bruges som udgangspunkt for `/specify`.

### Principper til constitution:

1. Ejerskab er logisk og adskilt fra fysisk placering (vaulting-mønster) – poser sorteres implicit efter fortløbende `InventarID` i den nyeste åbne kasse uden `placering`/`box_id` i databasen, og et kort flyttes kun fysisk, når det forlader lageret.
2. Streamen kommer først: Registrering under live-stream skal være hurtig og må aldrig blokere streamen.
3. Ingen ændring af ejerskab uden append-only log i `OwnershipLog` (hvem, hvad, hvornår) og samlede ACID-databasetransaktioner; virksomhedens egne opkøbte kort ejes af systemkontoen `SYSTEM_COMPANY`.
4. 3-lags arkitektur med afhængigheder, der kun peger nedad, og et dokumenteret REST API (OpenAPI).
5. Klar til produktion: input valideres, fejl håndteres, kernefunktioner testes, og secrets ligger i .env.
6. Dataminimering: kun fornavn + forbogstav, Twitch-navn og e-mail om kunder.
7. Kører med docker compose up, og data overlever genstart.
8. Vi ændrer ikke eksisterende systemer (Shopify, e-conomic, køsystem) – vi integrerer med dem.

### Udgangspunkt til /specify:

Byg et internt kortlager til Pack Med Os, der åbner Pokémon-kortpakker live på Twitch og opbevarer kundernes kort. Hver fysisk pose (`InventoryBag`) får et unikt, fortløbende `InventarID` (`auto-increment`) og status (`ACTIVE`/`EMPTY`), uden `placering`- eller `box_id`-felt i databasen (implicit fysisk sortering i nyeste åbne kasse). Ejerskab registreres på det enkelte fysiske kort (`CardItem` med `unik_kort_id`, `current_owner_id` og status `IN_VAULT`, `LOCKED_IN_TRADE`, `PENDING_SHIPMENT`, `SHIPPED`) – ikke på posen – så én pose kan have flere ejere og statusser. Faste kortdata og kortlevet pris-cache ligger separat i `CardCatalog` (`univ_kort_id`, `cached_price`, `price_updated_at`), mens `CardItem` ikke indeholder priser.

Brugere: Streamer (registrerer kort under stream) og Lageransvarlig (forsendelse/pluklister, donation og overblik). Backend skal også kunne levere en kundes kort (`current_owner_id` + `IN_VAULT`) og håndtere anmodninger og ejerskabsændringer (bytte, store credit via `SYSTEM_COMPANY`) i ACID-transaktioner med append-only `OwnershipLog`, men der bygges intet kundevendt.

MVP: opret ordre (manuelt og fra en simuleret Shopify-API), opret pose med fortløbende `InventarID` og label (med `InventarID` + `OriginalOrderID`), vælg aktiv ordre/pose manuelt, modtag kortets universelle ID (`univ_kort_id`) fra et lokalt open source-scannerværktøj, slå prisen op i `CardCatalog` / Cardmarket og klassificér ud fra en konfigurerbar værdigrænse (standard 10 kr.), scan `InventarID` for at bekræfte ordre og ejer, søg pose via `InventarID` eller kunde, enkelt lageroverblik over `ACTIVE` poser uden dashboard, og markér hele eller dele af en pose som sendt eller doneret via `Shipment`/`ShipmentItem` med plukliste grupperet efter `InventarID` og automatisk `EMPTY`-markering af tømte poser.

Uden for scope: kundevendte brugerflader, OBS-overlay og dashboards. Løsningen skal kunne bruges i en browser ved siden af OBS.

## Tre ting at være opmærksomme på, især til arkitekturdelen:

- Scannerværktøjet er et eksternt system, som I ikke selv har bygget. Tjek repoets licens, og beskriv grænsefladen (hvad værktøjet sender, og i hvilket format) i jeres arkitekturanalyse. Hvis værktøjet ikke selv kan sende til jeres API, skal der bygges et lille mellemled.
- Cardmarket-API’et kræver typisk en konto og API nøgler. Undersøg det tidligt. Nøglerne skal ligge i .env (NFR-04), og priserne bør caches i en halv time, så I ikke spørger for hvert kort hver gang det ønskes set.
- Kilder i rapporten: Henvis til GitHub repoet og Reddit tråden, og skriv i metodeafsnittet, hvorfor I valgte et gratis værktøj frem for den betalte løsning til ca. 400 kr. om måneden. Det kan I begrunde med ejernes egne ord fra interviewet.

---

### Illustration fra PDF: Fysisk lager vs. logisk ejerskab

**Kasser:** `400-733`, `734`  
**Poser:**

- **InventarID 672** (`OrgOrdNr 455`):
  - `Kort 24y1` | `UnivKortID: 2 8379526` | `EjerID: Ejer 67`
  - `Kort 35s5` | `UnivKortID: 8 3274142` | `EjerID: Ejer 67`
  - `Kort 079d` | `UnivKortID: 9 0839262` | `EjerID: Ejer 67`
  - `Kort 6753` | `UnivKortID: 87 362512` | `EjerID: Ejer 67`
  - `Kort 65s1` | `UnivKortID: 3 9879212` | `EjerID: Ejer 67`
- **InventarID 822** (`OrgOrdNr 743`):
  - `Kort 24y1` | `UnivKortID: 78 323523` | `EjerID: Ejer 42`
  - `Kort 35s5` | `UnivKortID: 67 253324` | `EjerID: Ejer 42`
  - `Kort 079d` | `UnivKortID: 3 7624234` | `EjerID: Ejer 42`
  - `Kort 6753` | `UnivKortID: 7 3862433` | `EjerID: Ejer 42`
  - `Kort 65s1` | `UnivKortID: 7 0396582` | `EjerID: Ejer 42`

**Efter byt:** Dele af posernes ejerskab ændres, men fysisk uændret på lageret (fx skifter én linje i pose `672` til `Ejer 42` og én linje i pose `822` til `Ejer 67`).
