# Oplæg til mundtlig eksamen: "Styr på bunken"

Dette dokument er gruppens støtte til det mundtlige forsvar. Rapporten er den korte version, og her står det, der er skåret ud af rapporten eller kun fylder en sætning dér, så rapport og oplæg tilsammen dækker alle pointer.

**Sådan læses det**
- **[Kun her]** betyder, at pointen ikke (eller kun kort) står i rapporten.
- **[Verificér]** betyder, at tallet eller udsagnet skal tjekkes, før I siger det højt.
- Opgavens krav og Claus' 10 fokusområder er dækket i afsnit 7 og 8. Fokusområderne er de spørgsmål, vi med størst sandsynlighed får.

---

## 1. Den røde tråd i ét minut

PackMedOs er digital udadtil og manuel indadtil. Salget og ordrekøen kører via Shopify og et køsystem i OBS, men så snart en pakke er åbnet, findes der ingen data om kortene. Ejerskabet er bundet til, hvilken kasse en pose står i, og trygheden bygger på, at ejerne dobbelttjekker kortene op til ti gange.

Vores analyse flyttede problemet fra *tid* (efterarbejdet tager kun ca. 20 minutter) til *overblik og tryghed*. Rodårsagen er, at ejerskab er fysisk placering i stedet for data. "Mere datadrevet" betyder derfor i denne case ikke dashboards og KPI'er, men at beslutninger i hverdagen bygger på registrerede data frem for hukommelse. Svaret er et digitalt kortlager, der gør ejerskab til data: Hvert kort registreres under streamen i en pose med et fortløbende Inventar ID, koblet til kunde og Shopify-ordre, og alle ejerskift skrives i en log, der ikke kan ændres eller slettes.

Den samme tråd går gennem alle tre fag:
- **Forretningsdesign:** SWOT, TOWS, BPMN, waste og gap-analysen peger alle på manglende digitalt lager (W2) som kernen.
- **Systemudvikling:** brugerrejsen viser pains ved at huske og lede, og kravene er koblet til gaps.
- **Arkitektur:** en 3-lags løsning med Ports & Adapters, hvor kortlageret ejer kort og ejerskab og lader Shopify, e-conomic, OBS og køsystemet være urørte.

---

## 2. Forslag til opbygning (tilpas til eksamenstiden)

| Del | Indhold | Forslag til tid (ved ca. 15 min.) |
|---|---|---|
| 1 | Case, problem og rød tråd | 1,5 |
| 2 | Forretningsdesign: AS-IS, strategi, TO-BE | 3 |
| 3 | Systemudvikling: brugerrejse og krav | 2 |
| 4 | Arkitektur og drift (request-gennemgang i diagrammet) | 4 |
| 5 | AI og Spec Kit: hvad AI foreslog, og hvad vi ændrede | 2,5 |
| 6 | Test, produktionsklarhed og validering | 1,5 |
| 7 | Konklusion, forbehold og næste skridt | 0,5 |

Ud over de 15 minutter: en kort demo (afsnit 12), hvis der er tid og eksaminator ønsker det.

---

## 3. Case og problem (uddybning)

**I rapporten:** "rip and ship", "saml til bunke", Jonas (SoMe/content/stream) og Lars (indkøb/regnskab/lager), hobbyprojekt, garderobe uden numre.

**De to interne målgrupper (opgavekrav):**
- **Streamerne (Jonas og Lars under live-åbning):** har brug for hurtig og enkel kortregistrering i et browservindue ved siden af OBS, uden at det forstyrrer streamen.
- **Den lageransvarlige (Lars efter stream):** har brug for at finde poser via Inventar ID, se lageroverblik/liggetid og håndtere forsendelse og donation uden at lede i kasserne. (Jonas får indirekte gavn på Discord/chatten).
- **Sekundær målgruppe – kunderne:** ser ikke systemet i MVP'en, men backend er forberedt til kundeportefølje, bytte og store credit.

**[Kun her]** Baggrundsfakta fra interviewet, som kan bruges til at vise, at vi kender virksomheden:
- De streamer 1-2 timer mandag og torsdag og fredag i ulige uger. En stor dag er ca. 17 pakker. Derfor har vi bevidst fravalgt skalerbarhed som kvalitetsattribut.
- 7 ud af 10 kort er under 10 øre værd. Bulk-kort doneres til Julemærkehjemmene efter en afstemning i chatten.
- Ud af 100 kr. i Twitch-subs og donationer er der efter Twitchs andel og skat ca. 10 kr. tilbage. De har ca. 40 subs (tidligere ca. 200) og foretrækker, at folk køber pakker i shoppen. Twitch-pengene bruges på giveaways.
- Platformsgebyrerne er ifølge ejerne steget fra ca. 300 til ca. 2.000 kr. pr. måned. Det er en forklaring på, at de ikke vil have flere faste udgifter.
- Shopify er valgt, fordi det er mest populært og nemmest, og fordi det er altid åbent under stream.
- Konkurrenter: ca. 6 danske, bl.a. Evolution Cards (kort-hotel), PackNu og Cappai. Ingen har portefølje eller bytte.

**Hvorfor det er et godt case for 3. semester:** virksomheden er på et tidligt digitalt stadie, og vi kan få reel indflydelse på, hvordan den arbejder. Det er sjældent i en stor virksomhed.

**Mulig misforståelse at rydde af vejen:** I første møde lød det, som om de allerede betalte ca. 400 kr. om måneden for en kortgenkendelsesapp. Interviewet rettede det: De har ikke købt den og vil ikke, fordi den er for dyr i forhold til deres øvrige udgifter. Derfor valgte vi et gratis open source-værktøj.

---

## 4. Metode og AI

**I rapporten:** semistruktureret ekspertinterview, passiv observation og service safari, desk research. To af tre emneområder (forretningsudvikling og forretningsprocesser), Tableau fravalgt.

**Uddybning (dækket i rapporten kap. 3 og 4.4):**
- **Hvorfor to af tre:** Opgaven kræver minimum to af de tre emneområder. Ejerne sagde direkte: "streamen skal handle om hygge", og de vil ikke se statistik. Et dashboard ville være en løsning, ingen havde brug for. Dét er en pointe, vi kan bruge som eksempel på, at vi lyttede til kunden i stedet for at presse en metode ned over casen.
- **Iteration:** Efter første møde begyndte vi på modellerne og satte nåle i de punkter, vi var i tvivl om. Interviewet lukkede dem. Flere antagelser holdt ikke (se afsnit 5.1).
- **Passiv observation:** Vi så en optaget stream (VOD). Vi chattede bevidst ikke med, fordi en udefrakommende uden Pokémon-viden ikke er repræsentativ.
- **Validering af interviewdata:** service safari på købsflowet og passiv observation af, hvordan ordrer dukker op som overlay i OBS.
- **AI i rapportskrivning:** Claude og Gemini i Antigravity IDE. Alle undervisningsmaterialer og markdown-kopier af Figma-modellerne lå i repositoriet, så AI'en havde samme kontekst som os (en "single source of truth"). AI omformulerede og tjekkede rød tråd, kommatering og gentagelser, men intet kom ind uden at være gennemlæst. AI har ikke været et gruppemedlem og tog ingen beslutninger.

**Forventet spørgsmål:** "Hvordan sikrede I, at I ikke bare accepterede AI'ens svar?"
- Stikord: Vi bad den stoppe og spørge, når den var i tvivl. Vi tjekkede forslag mod kravlisten og pensum. Vi har konkrete eksempler, hvor vi afviste eller ændrede (afsnit 8).

---

## 5. Forretningsdesign

### 5.1 Nuværende situation (AS-IS)

**I rapporten:** BME (omverden), BMC AS-IS, SWOT med prioritering, SIPOC, BPMN AS-IS (to processer), Lean-spildanalyse (DOWNTIME), digital modenhed (Kræmmergaard).

**Hvordan interviewet ændrede vores forståelse** (kort i rapporten, her i fuld form):

| Antagelse | Virkelighed |
|---|---|
| Problemet er tidsspild og fejl | Der er aldrig sket en fejl. 20 minutters efterarbejde er "ikke meget". De dobbelttjekker op til ti gange af "stolthed og bekymring". |
| Ordrer skrives manuelt ind under streamen | Køsystemet shaft (lavet af en ven) viser dem automatisk i OBS. |
| Kunder spørger tit efter deres kort | Det sker kun sjældent. |
| Byttesystem er det største ønske | De vil hellere købe kort af kunderne for store credit. Et byttegebyr på 10 % af et 20 kr.-kort giver næsten intet. |
| (nyt) | Eneste krav til et nyt system: det skal virke sammen med OBS. De vil ikke have et dashboard. |

**Pointe:** Problemet flyttede sig fra tid til overblik og tryghed. Derfor er gevinsten tryghed, ikke sparet tid, og det skal vi være ærlige om.

**SWOT-prioritering i korte træk:** Styrker: vært-kemi og dialog (S1), høj kundetillid og gratis opbevaring (S2), egne koncepter og Discord (S3). Svagheder: intet digitalt lager (W2 – absolut vigtigst), høje faste udgifter (W3), mens hovedpine (W1) fik lav prioritet, da den ikke kan løses med IT. Muligheder: lav differentiering blandt konkurrenter (O1), uformelt bytte på Discord (O2), åbne kort-/pris-API'er (O3). Trusler: kopiering af koncepter (T2), priskonkurrence fra Bilka/Cardmarket (T3), Twitch/skat tager hovedparten af subs (T4).

**Lean-spild i korte træk:** størst er lager (ingen registrering) og overprocessering (dobbelttjek, manuel mærkning af oplysninger, der allerede findes i Shopify). Bevægelse er at finde kasser. Ventetid ved kunden er en del af konceptet (faste stream-aftener). Transport er næsten ikke et problem.

**Digital modenhed:** salg og ordrekø er generation 2, live-åbning og data/beslutninger er generation 1, og alt med kortene efter åbningen ligger under generation 1. Modenheden er skæv, forretningen er digital forrest og manuel bagved.

### 5.2 Strategi (TOWS, VPC, BMP, BMC TO-BE, LEAP)

**I rapporten:** TOWS (WO, SO, ST, WT) med de to WO-strategier som projektets kerne (W2+O2, W3+O3), VPC, BMP, BMC TO-BE, LEAP.

**Øvrige TOWS-strategier (hvis de spørger ud over WO):**
- **SO:** Brug værternes kemi (S1) til at skille sig ud fra konkurrenterne (O1); på sigt brug allerede opbevarede kort og tillid (S2) til opkøb mod store credit (O2) → LEAP.
- **ST:** Gratis opbevaring + digital portefølje (S2) mod priskonkurrence (T3) → Gravity Creators; kemi kan ikke kopieres (S1/T2); Twitch-penge bruges på giveaways, salg i webshop (S3/T4).
- **WT:** Internt kortlager (W2) giver et forspring, der er svært at kopiere (T2) – konkurrenterne kan kopiere streamen, men ikke systemet bag.

**Business Model Patterns (beskrevet i rapporten, figur i bilag):**
- **Gravity Creators** (primært mønster): I dag begrænset lock-in, fordi kunden selv skal holde styr på, hvad der ligger hos PackMedOs. Med digital portefølje og senere bytte/opkøb for store credit bliver det en fordel, man kun får ved at købe pakker hos dem (S2 og T3). Pointen om, at en stor del af glæden ved Pokémon-kort er at *se* sin samling, så kunden kun mister at holde kortet i hånden.
- **Activity Differentiators:** pakker åbnes først, når kunden har betalt (build-to-order), og digital registrering fjerner det manuelle dobbelttjek (W2, O2).
- **Cost Differentiators (Technologists)** er nyt: lokal Docker, gratis værktøjer og åbne API'er i stedet for dyre abonnementer (W3, O3).

**Value Proposition Canvas (beskrevet i rapporten, figur i bilag):**
- Jobs: opleve live-åbning, være del af et dansk Pokémon-community, spare fragt ved at samle kort til bunke.
- Pains: manglende overblik over egne kort, risiko for forvekslede eller glemte kort, høje fragtomkostninger ved hyppige forsendelser.
- Validering: kunderne går op i community og live-oplevelse. Løsningen ændrer derfor ikke værditilbuddet, men styrker leveringen af det (tryg opbevaring). Portefølje, bytte og store credit er fremtidige gain creators.

**BMC TO-BE og LEAP:** TO-BE er det, løsningen gør muligt (digital registrering, lagersystem, REST API, scanner som ressourcer, Pokémon TCG API som nøglepartner). LEAP er et større spring: bytte mod gebyr, auktion og opkøb for store credit. LEAP kræver brugerkonti, saldo, realtidspriser og et nyt kundesegment. Fordi ejerskab allerede er data, er et bytte blot en dataændring, og kortet bliver liggende i samme pose.

**Forventet spørgsmål:** "Hvorfor valgte I opkøb frem for bytte?" Svar: Det var ejernes eget input. De vil hellere købe kort af kunderne for store credit, fordi mange kort kun er få øre værd, og et gebyr på bytte derfor næsten intet giver. Valideringen bekræftede det: opkøb for store credit vakte størst interesse, mens de var lunkne over for bytte.

### 5.3 Processer og gap-analyse

**I rapporten:** BPMN TO-BE med to processer ("Køb af pakke" og "Ændring af ejerskab"), gap A-G og lukning af A-E og G i MVP'en.

- **Gap-typerne og capabilities:** A data, B kontrol, C overblik, D proces, E synlighed, F kapabilitet, G integration. A-E og G lukkes af kortlageret, tilpasset virksomhedens digitale modenhed og ressourcer (capabilities). F (bytte og store credit) lukkes i backend-logik og API, ikke i en kundevendt brugerflade.
- **Fysisk placering som designvalg:** Poser lægges i den nyeste åbne kasse efter Inventar ID og placeringen registreres ikke. **[Kun her]** Det gør det muligt at komprimere halvtomme nabokasser uden IT-synkronisering.
- **Hit/bulk:** Kort klassificeres automatisk ud fra en konfigurerbar grænse (standard 10 kr.).
- **Ejerskab ligger på kortet, ikke posen:** Én pose kan have flere ejere, hvilket gør delt ejerskab og senere bytte mulige uden fysisk flytning.

---

## 6. Systemudvikling

### 6.1 Brugerrejse

**I rapporten:** Intern brugerrejse for Jonas/Lars før, under og efter en stream. Gains og et Moment of Truth, to pains.

**Primær problemstilling (sig den eksplicit):** Der findes ikke digitalt overblik over, hvilke kort kunderne har liggende hos PackMedOs.

**Touchpoints at nævne:** hyggesnak i starten, pakken åbnes, et Hit lægges i en sleeve (Moment of Truth), posen mærkes og lægges i kassen, påmindelser til kunder om, at kortene kan sendes.

**Pains:**
1. Streameren skal selv huske at minde kunder om kort, der ligger hos PackMedOs. Det kræver, at kunden er i chatten, og at streameren husker eller kigger datoer på poserne.
2. En kunde spørger i chatten, hvad de har, og streameren må pause for at finde kassen.
- Begge pains vokser, hvis virksomheden vokser.

**Gains der ikke må ændres:** hyggesnak og båndet til seerne. Det er derfor, vi ikke bygger noget, der trækker opmærksomhed væk fra streamen.

**Neutrale touchpoints:** at lægge poser i kasser efter streamen skal forblive lige så simpelt som i dag.

**Forbindelse til løsning:** Pain 1 og 2 er det, "Start kø" og lageroverblikket (liggetid, søgning på Inventar ID) løser.

### 6.2 Krav, user stories og domænemodel

**I rapporten:** 11 FR (FR-02 til FR-13), 8 NFR, 12 user stories, MoSCoW (10 Must), domænemodel, klassediagram (i bilag).

**Hovedpointer (dækket i rapporten 5.3):**
- **Sporbarhed:** gap → krav → user story → test → kode. Hvert FR er koblet til et gap.
- **Won't:** OBS-overlay med trukne kort (Jonas spurgte om det under valideringen), automatisk valg af ordre fra køsystemet, dashboards/KPI'er.
- **Domænemodellens tre regler:** ejerskab på kortet, pris på korttypen (ikke det enkelte kort), og posen har ingen placering. Plukkelinje er en associationsklasse mellem Forsendelse og Fysisk Kort, fordi plukketidspunktet hører til koblingen.
- **Fra domænemodel til klassediagram:** Bruger fladet ud til én users-tabel med en role-kolonne (single table inheritance). Tekniske felter tilføjet: pris-cachens tidsstempel (30-minutters cache) og Shopifys ordre-id (dubletfri synkronisering). Brugeren har et store_credit-felt, prisen ligger på korttypen, og ejerskabsloggen har allerede hændelsestyperne TRADE og BUYBACK.
- **Forberedelsen til LEAP holdt:** Vi byggede bytte og opkøb uden større ændringer i datamodellen (**[Kun her]** der kom dog en tabel til afventende bytteforslag, `trade_proposals`).

---

## 7. Softwarearkitektur og IT-infrastruktur: Claus' 10 fokusområder

For hvert punkt: **kort svar** (15 sekunder) og **hvis de spørger videre**.

### 7.1 Virksomhedens nuværende arkitektur
- **Kort svar:** Shopify (webshop, betaling, fragt, ejer ordrer og kunder) → e-conomic via IEX → regnskab. shaft er et køsystem, der henter ordrer fra Shopify og viser dem som overlay i OBS. OBS/Twitch ejer streamen. Dataene flyder i én retning: Shopify til e-conomic og shaft.
- **Decisions:** standardsystemer uden egne udviklere, bevidst fravalg af betalt kortgenkendelse og dashboard. Nødløsning: samme vare oprettet som to Shopify-produkter pga. brugtmoms vs. almindelig moms (ejerne er utilfredse, men det ligger uden for opgaven).
- **Boundaries:** Der er intet system, der ejer data om kortene efter åbningen. Det er der, vi kommer ind.
- **Conventions:** Shopify-ordrenummer er nøglen, der kobler pose til ordre. Poser mærkes med fornavn + forbogstav, Twitch-navn og ordrenummer. Kasser sorteres alfabetisk. GDPR: kun fornavn og forbogstav på stream.
- **Hvordan vi fandt ud af det:** mødet 19/11, temaet om systemer i interviewet 25/11, service safari, observation, Q&A-kanal på Discord. Vi spurgte også, hvad deres eksterne udviklere arbejder på, så vi ikke byggede det samme.
- **Hvilke beslutninger måtte vi rette os efter:** ændre ikke eksisterende systemer, virk sammen med OBS (browservindue), ingen nye abonnementer (lokalt), ingen adgang til rigtig Shopify (derfor simuleret med samme struktur).

### 7.2 Kvalitetsattributter og "klar til produktion"
- **Valgt:** (1) brugbarhed og performance under stream, (2) fejltolerance (graceful degradation), (3) dataintegritet (ACID) og sikkerhed (RBAC). **Fravalgt:** skalerbarhed (en stor dag er 17 pakker).
- **Målbare eksempler:** svartid under 2 s (mål under 500 ms lokalt), 0 falske registreringer fra uskarpe billeder, 100 % af kort kan registreres manuelt, maks. 2,5 s timeout på pris-API, 100 % konsistens mellem card_items, store_credit og ownership_logs, 0 uautoriserede handlinger.
- **Hvordan viser vi produktionsklar:** automatiserede tests (unit, integration, kontrakt), arkitektur- og secret-audit, E2E i Docker, genstart af containere uden datatab. Se afsnit 9.
- **Sætlås:** Systemet ved på forhånd, hvilket sæt pakken tilhører (fra ordren), så scanneren ikke skal lede blandt alle kort. Det reducerer falske matches ved genoptryk.

### 7.3 Arkitekturdiagram og et request

**Komponenter og kommunikation (gennemgå først på diagrammet):**
- **Vores komponenter:** Browser-UI (nginx frontend, port 8080) → HTTP/REST → FastAPI backend (port 8000) → SQL → PostgreSQL 16 (internt Docker-netværk, port 5432), plus lokal `scanner_adapter` på værtens maskine, som kalder backend via HTTP/REST.
- **Virksomhedens og eksterne systemer:** Shopify (simuleret via `shopify-mock` på port 8001, læsende REST-kald fra backend), PokémonTCG.io pris-API (HTTPS/REST med 30-min. cache og 2,5 s timeout), lokal Zebra-labelprinter samt OBS/`shaft` og e-conomic/IEX (urørte, kører side om side).

**Ét request trin for trin:** Følg én handling fra Jonas/Lars: *registrér et kort under streamen* (`POST /api/v1/stream/cards`).
1. **Klient** (browser-UI eller scanner_adapter) sender kort-ID og Bearer JWT.
2. **presentation/** validerer JWT (401), tjekker ADMIN-rolle (403) og input via Pydantic (422).
3. **application/ + domain/** tjekker aktiv pose og sætlås (409 ved forkert sæt), henter pris fra 30-minutters cache (eller via CardPricingPort med 2,5 s timeout og fallback) og afgør deterministisk hit eller bulk.
4. **persistence/ (PostgreSQL)** låser aktiv pose i én ACID-transaktion, gemmer kortet (IN_VAULT) og skriver INIT i ownership_logs.
5. **Svar:** 201 Created med det gemte kort og hit-status.

**[Kun her] Kortscanneren (hvordan den virker, hvis de spørger):** en 4-trins sæt-låst pipeline: (1) aktiv sætlås, (2) isolering og dewarping med blur-filter, (3) samlernummer-OCR med sætfiltreret opslag, (4) multi-frame-bekræftelse (N=3) og fallback til manuel registrering. Scanneren er et selvstændigt værktøj (`HanClinto/CollectorVision`, AGPL-3.0), som kører lokalt uden for backend og kun taler med den via REST. Det isolerer både kameraadgang (Docker-USB) og licensen.

### 7.4 Valg af arkitektur
- **3-lag og kodegrænser (`backend/src/vault/`):**
  - `presentation/`: kun HTTP (FastAPI-routes, Pydantic input/output-validering, JWT/RBAC).
  - `application/` og `domain/`: midterste lag delt i workflows/transaktioner (`application/`) og ren Python-domænelogik, modeller, forretningsregler og porte (`domain/`) uden web- eller databaseafhængigheder.
  - `persistence/`: SQL-forespørgsler til PostgreSQL og eksterne adaptere (`persistence/adapters/`).
- **Afhængighedsretning:** Afhængigheder peger kun nedad, og `presentation/` og `persistence/` taler aldrig direkte sammen. En automatisk import-test i pytest verificerer det løbende.
- **Ports & Adapters:** `domain/ports.py` definerer porte, `persistence/adapters/` har `ShopifyHttpAdapter`, `PokemonTcgPricingAdapter` og kataloget.
- **Hvad vi vandt:** testbarhed (hurtige, isolerede unit tests af forretningsreglerne), udskiftelige integrationer.
- **Hvad vi tabte/accepterede:** noget boilerplate, og scanneren kører uden for Docker.
- **Ingen ORM:** rå parametriseret SQL med psycopg, så transaktionsgrænserne er tydelige (valg fra constitution).

### 7.5 Integration med virksomhedens systemer
- **Grænsen og dataudveksling:** Shopify ejer salg, betaling og kundeordrer; vi henter kun ordrer læsende via HTTP/REST. Vi er source of truth for poser, kort, ejer, ejerskabslog, forsendelser og store credit. Eksterne pris-API'er kaldes via HTTP/REST og caches lokalt. OBS, `shaft` og e-conomic ændres ikke og kører side om side.
- **Hvis de skifter Shopify:** kun ShopifyHttpAdapter skal skiftes. domain/ og application/ er uberørte. Samme for pris-API og scanner.
- **Hvorfor simuleret Shopify:** vi fik ikke adgang til den rigtige. Mock-servicen har samme struktur, så den rigtige kan kobles på senere.

### 7.6 REST-design og API-kontrakt
- **Eksempel:** `POST /api/v1/bags/{inventar_id}/cards`. Ressourcer i flertal, POST fordi vi opretter, relationen mellem pose og kort står i URL'en.
- **Statuskoder:** 201 (oprettet), 400/422 (ugyldigt input), 401 (ingen/ugyldig token), 403 (ikke ADMIN), 404 (pose/korttype findes ikke), 409 (forretningsregel brydes, fx forkert sæt eller lukket pose).
- **Kunder til API'et:** vores interne frontend (Jonas/Lars), den lokale scanner, og fremtidige kundevendte endpoints (portefølje, anmodninger, bytteforslag). `/shop.html` er et testværktøj, der simulerer kundesiden, så vi kunne vise kundeflowet.
- **Dokumentation:** OpenAPI i `spec/swagger.json` og FastAPIs Swagger UI.
- **Hvordan sikrer vi, at doku og kode stemmer overens:** en kontrakttest sammenligner `spec/swagger.json` med det skema, FastAPI genererer. Den afslørede, at 14 endpoints kunne returnere en valideringsfejl (422), som ikke stod i kontrakten, og at health-endpointet manglede sin fejlkode (503). Vi svækkede ikke testen, men rettede kode og kontrakt.
- **Versionering:** `/api/v1/`. Nye valgfrie felter kan tilføjes i v1. Breaking changes kræver `/api/v2/`.
- **[Kun her]** Ikke alle URL'er er rene navneord (`/requests/cancel`, `/orders/sync`). Det er en pragmatisk afvigelse, vi kan indrømme.

### 7.7 Data og valg af database
- **PostgreSQL 16 (relationel)** frem for dokumentdatabase: faste relationer mellem kunder, ordrer, ordrelinjer, poser, kort, forsendelser og ejerskabslog, og vi har brug for ACID, så ejerskifte og log skrives i én transaktion, og samme kort ikke kan sendes eller byttes to gange.
- **[Kun her] Invarianter i databasen:** append-only trigger på ownership_logs (ingen ændring eller sletning), sletningsbeskyttelse på card_items, intet placerings- eller box_id-felt på poser.
- **Source of truth:** Shopify for salg, kortlageret for alt efter åbningen.
- **Når containere lukkes ned:** data ligger i en Docker volume og overlever genstart og nedlukning. Kun `docker compose down -v` sletter dem.
- **Backup og gendannelse:** anbefalet backup af databasen efter hver stream til et andet sted end computeren og mindst én prøvegendannelse. **[Verificér]** hvis I vil sige et konkret værktøj (fx pg_dump), så sig, at det er en anbefaling og ikke implementeret.

### 7.8 Infrastruktur, Docker og netværk
- **Containere:** frontend (nginx, port 8080), backend (Python/FastAPI, 8000), db (PostgreSQL 16, kun internt, 5432 ikke åbnet udadtil), shopify-mock (8001), swagger-ui (8081). Plus en valgfri seed-container til demodata.
- **`docker compose up`:** opretter et internt netværk, hvor containerne finder hinanden via servicenavne (backend taler med `db:5432` og `http://shopify-mock:8001`). Opstartsrækkefølge styres med `depends_on` og `pg_isready`, så backend først starter, når databasen er klar.
- **Når noget ikke svarer:** databasen nede → health giver 503. Shopify-mock nede under synkronisering → 502 med tydelig besked, og eksisterende data er urørte. Pris-API eller scanner nede → cachede priser og manuel registrering.
- **Drift:** lokalt (on-prem) frem for sky. Ejerne vil undgå faste udgifter, har et lokalt setup med kamera og labelprinter, lokal drift giver lav forsinkelse og holder data internt. Alt er containeriseret og kan flyttes til skyen senere, fx hvis kundeporteføljen åbnes for eksterne.
- Den ene skarpe kant: scanneren og kamerabilledet kører uden for Docker.

### 7.9 Sikkerhed og secrets
- **Hvor ligger secrets:** `POSTGRES_PASSWORD`, `JWT_SECRET` og `ADMIN_PASSWORD` i en lokal `.env` (i `.gitignore`). Repositoriet har kun `.env.example`. Ingen secrets i kode, git-historik, compose-filen eller browser-JS (vi gennemsøgte historikken).
- **Hvad hvis en secret lækkes:** den er permanent i git-historikken, så den skal roteres: ugyldiggøres og udskiftes med en ny lokalt. For JWT_SECRET betyder det, at alle eksisterende tokens bliver ugyldige. [Verificér] at I kan stå inde for den konkrete konsekvens.
- **401 vs. 403:** 401 = ikke logget ind eller ugyldig token. 403 = logget ind, men forkert rolle.
- **To målgrupper, forskellige rettigheder?** De to interne målgrupper (streamer og lager) har hvert deres login, men samme ADMIN-rolle, fordi begge har ansvar for driften. CUSTOMER-rollen har kun adgang til egne kort og kan oprette anmodninger. Et kald med en CUSTOMER-token til et ADMIN-endpoint (fx `/api/v1/stream/cards`) giver 403.
- **E-mail og GDPR:** Man kan ikke gætte, hvilke e-mails der har en konto, fordi forkert adgangskode og ukendt e-mail giver samme svar. GDPR: kun fornavn og forbogstav samt Twitch-navn gemmes (**[Kun her]** og tests og seed-data bruger kun syntetiske data).

### 7.10 AI, prompts og ejerskab
Se afsnit 8.

---

## 8. AI, Spec Kit og ejerskab

**Kæden:** constitution (9 principper) → specify → clarify → plan → tasks → implement → converge. Alt er gemt i repositoriet, og vi opdaterede alle niveauer, når krav eller kode ændrede sig.

**Constitutions 9 principper (kort):** (I) logisk ejerskab adskilt fra fysisk placering, (II) streamen først og graceful degradation, (III) uforanderlig sporbarhed og ACID, (IV) 3-lags, Ports & Adapters og dokumenteret REST, (V) produktionsklarhed, sikkerhed og secrets, (VI) dataminimering og GDPR, (VII) reproducerbar lokal Docker-drift, (VIII) integration frem for ændring af eksisterende systemer, (IX) spec-drevet QA og AI-disciplin ("AI må ikke rette egne lektier").

**Hvordan spec-kit-filerne hænger sammen med arkitekturbeslutningerne:** princip IV → 3-lag og Ports & Adapters, III → ownership_logs og transaktioner, VII → Docker Compose, VIII → grænsen mod Shopify. Hver fase valideres mod constitutionen.

### Hvor vi ændrede eller afviste AI'ens forslag

| Fase | AI foreslog | Vi besluttede | Hvordan vi tjekkede |
|---|---|---|---|
| constitution | Udskyd valg af database til plan-fasen | Lås PostgreSQL og rå parametriseret SQL (psycopg, ingen ORM) fra start | Krydstjekket mod kursusmaterialet og kravlisten |
| specify | Separat STREAMER-rolle ved siden af ADMIN | Afvist: begge deler ADMIN i MVP'en (en to-mands virksomhed har ikke brug for kunstig rolleopdeling) | Mod kravliste.md og user stories |
| clarify | Ny hændelsestype CORRECTION i ejerskabsloggen ved rettelse af fejlscannede kort | Afvist: ADMIN må rette uden ny logtype, så loggen holder sig til de 5 ejerskabshændelser | Skrevet ind i spec.md, tjekliste 16/16 genvalideret |
| specify (opdatering) | Første udkast modtog kun et kort-ID fra scanneren | Vi indførte sætlåst genkendelse for at undgå falske matches ved genoptryk | Konsistens mod constitution II og IX |
| plan | Scanner i separat proces (AGPL), pris via PokémonTCG.io med cache og fallback | Godkendt: direkte Cardmarket-API var begrænset for nye konti | Krydstjek mod spec, constitution og kursets fokusområder |
| tasks | Sikkerhed (JWT/RBAC, GDPR, triggers) før forretningsfeatures | Godkendt: alt bygges fail-closed fra første endpoint | Maskinelt tjek af alle opgaver (73) og filstier |
| implement (T071) | Kontrakttest slog fejl: 14 endpoints manglede 422-fejl og health manglede 503 i kontrakten | Vi svækkede ikke testen, men rettede kode og kontrakt | pytest (kontrakt + unit) |
| implement (T073) | docker-compose manglede mount af scanner_adapter for tests | Godkendt, uden at tilføje scanner til backendens importsti (0 runtime-afhængigheder) | 583 beståede tests, import-audit uden brud |

**Vores egen favoritbeslutning at fortælle om:** STREAMER-rollen. Det viser, at vi forstod virksomheden bedre end AI'en: to personer, delt ansvar, så to roller ville give kompleksitet uden værdi, mens skellet mellem ADMIN og CUSTOMER er det, der gælder sikkerhedsmæssigt.

### De prompts vi viser i rapporten, og hvorfor
1. **Constitution-prompten** ("Please read through all material… Don't make any decisions without consulting us."): AI'en får al kontekst først og får en eksplicit bremse mod gætteri. Det er vores anti-vibe-coding.
2. **Rettelsen i specify** ("Streamer er også en 'ADMIN' rolle i MVP, så slet STREAMER…"): viser, at vi ejer domænebeslutningerne.
3. **[Kun her] Sætlåst-opdateringen:** "replace unrestricted whole-catalog visual matching with a set-locked identification pipeline…". Viser, at vi opdagede en domænerisiko (genoptryk og delte illustrationer på tværs af sæt) og opdaterede specifikationen først, før koden.

**Valg af AI-modeller (kost/nytte):** vi lavede en ModelsForTasks.md, der fordeler opgaver efter sværhedsgrad. 48 af 73 opgaver (ca. 66 %) kunne laves med lettere modeller (Gemini 4 Hydrogen og Neon): mappestruktur, standardkode, brugerflader. De 25 mest følsomme (databasemodel, ACID, sikkerhed, afsluttende test på tværs af containere) brugte den tungere Gemini 4 Carbon. Det sparede tid og ressourcer uden at gå på kompromis med kvaliteten.

**Største svaghed i arkitekturen i dag:** de eksterne dele, der kører uden for Docker (scanner og kamera), og at vi kun har testet mod en simuleret Shopify og cachede priser, ikke under en rigtig stream. Afbødning: Ports & Adapters og manuel fallback.

**Hvis eksaminator spørger, om koden er "jeres":** vi ejer kravene, arkitekturbeslutningerne, verificeringen og iterationerne. AI skrev koden under disse rammer. Vi kan forklare hvert lag, hver kvalitetsattribut og hver testtype.

---

## 9. Test, kvalitet og go-live (uddybning af kapitel 7)

**I rapporten:** V-modellen, testene skrevet før koden, 583 beståede tests ved slutvalideringen (3. december), konvergering af specifikation og kode, kort om sikkerhed og go-live. **[Verificér]** det endelige testantal, hvis der er kørt flere tests siden.

**Converge-iterationen i korte stikord (dækket i rapporten 7.1):**
- **Fund ved manuel gennemgang** ("som om vi selv stod i lageret og streamede"): en ordre kunne kun have ét sæt (men kunder køber ofte pakker fra flere sæt), sætlåsen afviste basis-energikort, for mange klik fra ordre til aktiv pose, intet live kamerabillede, lange tekniske ID'er ved anmodninger, tom lagervisning, posens oprindelige ejer og kortets ejerskabshistorik kunne ikke ses, pluklisten lå nederst, og det var uafklaret, hvad der sker ved flere poser end købte pakker.
- **Rettelser:** ny tabel til ordrelinjer, så hver pose har sit eget sæt, som automatisk sætter sætlåsen. Energikort undtaget. Advarsel frem for blokering ved ekstra poser. Låsning af kort under bytte, så samme kort ikke kan byttes væk to gange. "Start kø"-visning, hvor værten vælger en ordre og klikker på en pakke, og posen oprettes og aktiveres med label. Pluklisten som popup og kundesøgning som søgbar liste, så ingen skal kende tekniske ID'er.
- **Reglen:** testene til ændringerne blev skrevet før koden, og eksisterende tests måtte kun suppleres. Databaseændringer tilføjer kun tabeller og felter, så ingen data tabes.
- **Scanner-review:** registreringen gik i stå ved midlertidige netværksfejl, og installationsvejledningen var forkert. Rettet med automatiske genforsøg og en ny vejledning.

**Testene i detaljer (dækket i rapporten 7.2):**
- **Unit:** hit/bulk-grænsen, pluklistens gruppering, sætlåsen, GDPR-navneregler (dobbeltnavne, bindestreger, danske bogstaver).
- **Integration:** mod en separat testdatabase (rører aldrig rigtige data): Shopify-ordre importeres ikke to gange, pose markeres EMPTY, når sidste kort er sendt, bytte rulles helt tilbage ved fejl.
- **Sikkerhed:** 401/403, kunder kan ikke se andres kort, ens svar på forkert adgangskode og ukendt e-mail. Databasen afviser selv ændring og sletning i ejerskabsloggen, så en fejl i koden ikke kan slette historikken. Secrets er ikke i historikken.
- **Når noget fejler:** simuleret Shopify slukket giver tydelig fejl uden datatab. Genstart af alle containere bevarer ordrer, poser, kort og log.
- **Hvorfor så meget test:** det var AI, der skrev koden, og hele projektet handler om tryghed. Hvis kortlageret skal erstatte de mange dobbelttjek, skal vi kunne *vise*, at det virker.
- **AI må ikke rette egne lektier:** Constitutionen forbyder AI at ændre en tests forventning uden vores godkendelse.

**Hvad testene ikke viser (vær ærlige):** de køres manuelt, ikke automatisk ved hver ændring på GitHub (ingen CI/CD). Frontenden har ingen automatiserede tests. Eksterne biblioteker er ikke tjekket for kendte sårbarheder. Løsningen bruger HTTP, ikke HTTPS (accepteret på lokalt netværk). Scanner og prisopslag er testet af os, men ikke under en rigtig stream.

**Go-live:**
- Overdragelse som GitHub-repository med vejledning til opsætning, drift og test. Jonas og Lars laver selv nye adgangskoder og nøgler. Demodata-kommandoen må aldrig køres i drift, fordi den nulstiller lageret.
- Containerne genstarter selv efter strømsvigt. Det beskytter ikke mod ødelagt harddisk, derfor backup.
- **Pilotperiode:** Systemet kører ved siden af de håndmærkede poser i et par streams, før de dropper mærkningen og dobbelttjekket. Trygheden skal bygges op, ikke påstås.
- **Rollback:** Systemet ændrer ikke Shopify, e-conomic, OBS eller køsystemet, så hvis det fejler under en stream, fortsætter streamen som i dag, og kortene registreres bagefter. Ved opdateringer tages backup først, og versioner mærkes i Git.

---

## 10. Validering med PackMedOs (11. december)

**[Verificér]** at valideringen er gennemført, og at tallene og citater passer, før oplægget bruges.

- **Lars:** Det gjorde mest indtryk, at en pose oprettes med label ved ét klik. Det erstatter den håndskrevne mærkning. Scanneren genkendte almindelige kort, men havde problemer med ét holo-kort pga. genskin fra ringlightet, og det lykkedes efter et par sekunder. Han fandt en pose via Inventar ID uden at kigge i kasserne, og listen over poser med lang liggetid erstattede noget, han selv skal huske. Han foreslog, at kassens nummer kom på labelen.
- **Jonas:** Mest optaget af stemningen: Når et hit trækkes, vil han vise det til chatten først. Han var tryg ved, at kort kan registreres, inden posen lukkes. Han spurgte, om trukne hits kunne vises som overlay i OBS, hvilket viser, at systemet på sigt kan styrke selve streamen.
- **Citat om dobbelttjek:** "Vi tjekker nok stadig de første par gange, men hvis det passer hver gang, så stopper vi nok af os selv."
- **Opkøb for store credit** vakte størst interesse. De var lunkne over for bytte, fordi mange kort kun er få øre værd. Lageroverblikket ser de ikke som et dashboard, men som svar på, hvad der ligger på lager.
- **Tolkning:** værdien ligger i overblik og tryghed, ikke sparet tid.

---

## 11. Konklusion, forbehold og næste skridt

**Svar på hovedspørgsmålet:** Gør ejerskab til data i stedet for fysisk placering.

**To forbehold:**
1. Løsningen er ikke afprøvet i drift, hverken under en rigtig stream eller med rigtige kunder.
2. Bytte og opkøb er kun bygget som backend og en simpel testside. Vi ved ikke, om kunderne vil bruge dem.

**Næste skridt (rækkefølge):**
1. Pilotperiode parallelt med håndmærkede poser (med kassenummer på labelen).
2. Kobl rigtig Shopify på.
3. Opkøb for store credit før kundeportefølje og bytte (ejernes eget ønske).
4. Eventuelt flyt til skyen, hvis kundeporteføljen åbnes for eksterne.
5. Teknisk gæld: CI/CD, automatiserede frontend-tests, HTTPS, sårbarhedstjek, backup-rutine.

---

## 12. Demo-forslag (3-4 minutter)

1. `docker compose up` og `docker compose ps`: fem containere og åbne porte.
2. Login som ADMIN. Åbn "Start kø": vælg en ordre, klik på en pakke, pose med label oprettes.
3. Registrér et kort (scanner eller manuelt fra det aktive sæt) og vis hit/bulk-klassificeringen.
4. Lageroverblik: søg efter Inventar ID og vis posens indhold og ejerskabshistorik.
5. Swagger UI på port 8081: vis endpointet og et 403-svar med en CUSTOMER-token.
6. `/shop.html`: vis, at en kundeanmodning dukker op i den interne frontend.
7. Valgfrit: sluk shopify-mock og vis 502 med tydelig besked og urørte data.

---

## 13. Svære spørgsmål og stikord til svar

| Spørgsmål | Stikord |
|---|---|
| Hvorfor et system, når arbejdet kun tager 20 minutter? | Det er ikke tiden, men overblik og tryghed. Ejerne ved ikke, hvad de har, og dobbelttjekker op til ti gange. Det er også grundlaget for opkøb og portefølje. |
| Hvorfor ikke Tableau? | Ejerne ønsker ikke statistik ("streamen skal handle om hygge"). Opgaven kræver to af tre emneområder. Lageroverblikket er et svar på "hvad ligger der", ikke et dashboard. |
| Hvorfor to ADMIN-roller i stedet for streamer og lager? | Hobbyvirksomhed med to personer, delt ansvar. Skellet, der betyder noget sikkerhedsmæssigt, er ADMIN vs. CUSTOMER. |
| Er løsningen klar til produktion? | Teknisk ja inden for MVP'ens rammer: tests, kontraktparitet, audit af lag og secrets. Men ikke afprøvet under en rigtig stream, derfor pilotperiode. |
| Hvad hvis scanneren fejler? | Manuel registrering fra det aktive sæt. Uskarpe billeder gemmes aldrig. Pris-API nede → cachet pris eller manuel hit-markering. |
| Hvorfor lokalt og ikke sky? | Ingen faste udgifter, lokalt udstyr (kamera, labelprinter), data internt. Containeriseret, så det kan flyttes. |
| Hvorfor PostgreSQL og ikke MongoDB? | Faste relationer og ACID for ejerskifte og log i én transaktion. |
| Hvorfor ikke en ORM? | Tydelige transaktionsgrænser, rå parametriseret SQL, valgt i constitution. |
| Hvad er jeres største risiko? | Eksterne dele uden for Docker og manglende test med rigtig Shopify og rigtig stream. |
| Hvordan undgår I, at AI "snyder" med tests? | Constitution IX: AI må ikke ændre en tests forventning uden vores godkendelse. Kontrakttesten fastholdt vi 100 % striks. |
| Hvad ville I gøre anderledes? | Sætte CI/CD op fra start, teste scanneren under en rigtig stream tidligere, tale med ejerne om kassenummer på label før bygning. |
| Hvad sker der ved GDPR? | Kun fornavn og forbogstav, Twitch-navn og e-mail. Syntetiske data i tests og seed. |
| Hvordan hænger forretningsdesign sammen med koden? | Gap A-G → krav → user stories → tests. Hvert FR er koblet til et gap. |

---

## 14. Ting at afklare før eksamen

- **Testantal:** Rapporten siger 583. [Verificér] om der er kørt flere tests siden.
- **Dato for validering:** 11. december. [Verificér] at den er afholdt, og at referatet passer.
- **Bilag:** VPC, BMP og klassediagram er flyttet til bilag og skal kunne vises hurtigt (print eller skærmbillede klar).
- **Litteraturliste:** mangler endnu. Husk Kræmmergaard (2021), Thomsen (2021), Osterwalder og Pigneur (2010, 2014), Osterwalder et al. (2020), Andersen et al. (2022), Weihrich (1982), Silver (2011), Modig og Åhlström (2012), Fowler (2004), Valente (2024), GitHub (2025).
- **Forside:** fødselsdatoer mangler.
- **Demo:** prøv demo-forløbet af på den maskine, I bruger til eksamen, inklusiv kamera og scanner.
