# Projektgrundlag og Eksamensplan — PackMedOs (3. semester ITAR)

> **Case-virksomhed:** **PackMedOs (Pack Med Os)** (Jonas / *AmaZimA* og Lars) — livestream "rip and ship" af Pokémon-kort på Twitch  
> **Gruppe:** Elliot, Rosalina, Sebastian og Oscar  
> **Afleveringsfrist:** **Onsdag d. 16. december 2026 kl. 12:00 i Wiseflow** *(OBS: På første møde blev 18/12 nævnt — ret dette over for Jonas og Lars ved næste kontakt!)*  
> **Formelt omfang:** Maks. **30 normalsider** (à 2.400 anslag) ekskl. forside, indholdsfortegnelse, litteraturliste, referencer og bilag + offentligt/tilgængeligt **GitHub-repository** med kode, `docker-compose.yml` og GitHub Spec Kit-filer.

---

## Casebeskrivelse

I dette projekt samarbejder vi med den mindre danske virksomhed PackMedOs ("Pack Med Os"), der drives af Jonas og Lars som et hobbyprojekt, hvor overskuddet geninvesteres i virksomheden. Forretningsmodellen bygger på *rip and ship*-konceptet: Kunder køber Pokémon-kortpakker via `packmedos.dk`, hvorefter pakkerne altid åbnes live på Twitch.tv (typisk mandag og torsdag samt fredag i ulige uger). Efter åbningen vælger mange kunder at samle til bunke, hvor PackMedOs opbevarer kortene fysisk i mærkede ziplock-poser og kundekasser, indtil kunden køber fragt.

Konceptet udgør et nichemarked i Danmark med få lokale konkurrenter (ca. seks danske aktører samt internationale platforme). PackMedOs differentierer sig ikke på laveste pris, men gennem et bredt udvalg, to værter med tæt ping-pong, åbenhed om driften og et stærkt, aktivt community omkring deres streams på Twitch og Discord.

Salg og checkout håndteres via en Shopify-webshop, og ordrerne vises automatisk i en streamkø i OBS. Når pakken er åbnet, er der dog ikke noget samlet digitalt system til virksomhedens egne og kundernes åbnede kort: Hver kundes kort ligger i en håndmærket pose i en kasse på reolen, og ejerne ved hverken, hvor mange kort eller kunder de har på lager. For at undgå fejl dobbelttjekkes kortene manuelt mange gange. Manglen på et digitalt kortlager giver dermed manglende overblik, ekstra manuel kontrol, besværliggør uformel byttehandel på Discord og bremser ambitionen om digitale kundeporteføljer og opkøb af kort for *store credit*. Projektet fokuserer derfor på et MVP, der digitaliserer det interne kortlager, kan spille sammen med OBS, udforsker kortgenkendelse som et lokalt værktøj (da ejerne fravælger betalte abonnementstjenester) og udstiller et API til kundeporteføljer. Casen er valgt, fordi disse interne proces-, data- og integrationsudfordringer naturligt binder projektets tre fagområder sammen: forretningsdesign og analytics, systemudvikling samt softwarearkitektur og IT-infrastruktur.

---

## Problemformulering

### Problemfelt
PackMedOs sælger Pokémon-kortpakker via deres Shopify-webshop og åbner dem live på Twitch. De fleste kunder vælger at få kortene opbevaret, indtil de køber fragt. Salg og ordrekø (`shaft` i OBS) er digitaliseret, men når pakken er åbnet, findes der intet digitalt system til kortene. Kortene ligger i håndmærkede poser (fornavn og forbogstav pga. GDPR, Twitch-brugernavn og ordrenummer) i kundekasser på en reol, og ejerne ved hverken, hvor mange kort eller kunder de har på lager. For at undgå fejl dobbelttjekkes kortene gentagne gange. Manglen på et digitalt kortlager giver derfor manglende overblik og ekstra manuel kontrol, besværliggør uformel byttehandel på Discord og bremser samtidig ejernes ambition om digitale kundeporteføljer og opkøb af kort for *store credit*.

### Hovedspørgsmål
Hvordan kan PackMedOs gennem et digitalt kortlager, der registrerer de åbnede kort på kunde og ordre under streamen, få overblik over deres lager og reducere manuel mærkning og kontrol, og samtidig skabe grundlag for et fremtidigt byttesystem og opkøb af kort for *store credit*?

### Underspørgsmål (samt metoder)
1. **Hvordan ser PackMedOs' nuværende forretningsmodel og omverden ud, og hvilke strategiske muligheder giver et digitalt kortlager?**  
   *(Forretningsdesign: omverdensanalyse, SWOT/TOWS, BMC AS-IS/TO-BE, VPC)*
2. **Hvordan forløber processen fra køb af pakke til opbevaring og forsendelse i dag, og hvor opstår der spild og manglende overblik?**  
   *(Forretningsdesign: SIPOC, BPMN AS-IS, waste, digital modenhed)*
3. **Hvordan kan en IT-understøttet TO-BE-proces se ud, og hvilke gaps skal lukkes for at nå dertil?**  
   *(Forretningsdesign: BPMN TO-BE, gap-analyse)*
4. **Hvilke touchpoints og pains oplever streamerne under registreringen af kort og den lageransvarlige i håndteringen af lageret, og hvordan kan de forbedres?**  
   *(Systemudvikling: brugerrejse)*
5. **Hvilke arkitekturbeslutninger, grænseflader og konventioner har PackMedOs i dag (`Shopify`, `IEX` / `e-conomic`, `OBS` og køsystemet `shaft`), og hvordan skal løsningen integreres med dem?**  
   *(Softwarearkitektur)*
6. **Hvordan kan løsningen bygges som en 3-lags applikation med et dokumenteret REST API, der kører i Docker og virker sammen med OBS, så den er klar til produktion?**  
   *(Softwarearkitektur og IT-infrastruktur, udviklet med GitHub Spec Kit)*

### Målgrupper
- **Streamerne (Jonas og Lars):** Skal kunne registrere kort på kunde og ordre hurtigt under en live stream (med OBS-samspil).
- **Lager (Lars og Jonas):** Har brug for overblik over, hvilke kort og kunder der ligger på lager.
- **Lagerindkøb og Regnskab (Lars):** Står for indkøb til lager samt regnskab og revisor.
- **SoMe Manager (Jonas):** Driver kunde-engagement, content, stream-optimering og community-kontakt.
- **Kunder (sekundær visning):** Kundernes digitale portefølje er en sekundær, kundevendt read-only visning af de samme lagerdata via REST API.

### Afgrænsning
- Moms, regnskab og udskiftning af Shopify eller `e-conomic` er ikke med i løsningsscopet.
- **Ingen cloud-hosting (PaaS) i To-Be/MVP:** Systemet bygges ikke som en cloud-hostet PaaS-løsning i MVP'en, men afvikles **lokalt i Docker** (på ejernes egen computer eller en lokal server-computer).
- Opkøb af kort for *store credit* samt **intern byttefunktion** (så kunder kan bytte kort mellem bunker uden ejernes fysiske tid og indflydelse) behandles i TO-BE og LEAP, men bygges ikke som færdige brugerfunktioner i MVP'en. **Systemets datamodel og arkitektur skal dog forberedes til at understøtte en fremtidig byttefunktion** samt *store credit*-opkøb i LEAP.
- Kortgenkendelse udforskes som et **lokalt værktøj** (bag en udskiftelig Port/Adapter), da ejerne ikke ønsker en ekstern abonnementsservice (~400 kr./md.). I MVP'en er manuel registrering fortsat den deterministiske kerne og fallback.
- Der laves ikke et KPI-dashboard eller en Tableau-analyse, fordi ejerne bevidst fravælger at styre efter tal. Derfor bruges emneområde 1 og 2 i Forretningsdesign og Analytics.

### Opsummerende metode-, model- og værktøjsoversigt
*(Oversigten bygger på et potentielt udvalg, da vi trinvist vil tilpasse scope.)*

- **Forretningsdesign og Analytics** *(Emneområde 1 & 2, Emne 3/Tableau udelukket)*:
  - *Forretningsudvikling & strategi:* BMC (AS-IS & TO-BE/LEAP), Omverdensanalyse/BME (PESTEL, Porter's Five Forces), SWOT & TOWS-matrix, Value Proposition Canvas (VPC), Business Model Patterns.
  - *Proces & optimering:* BPM (4 faser), BPMN 2.0 (AS-IS & TO-BE inkl. RACI), Scoping-skema, SIPOC (VA/NNVA/NVA), Lean spildanalyse (*Muda/Mura/Muri*), Digital modenhed (Gen 1–5 & CMMI), Gap-analyse.
  - *Værktøjer:* FigJam / Camunda.
- **Systemudvikling**:
  - *Brugerresearch & analyse:* Brugerrejse (Fase 0–5), ekspertinterview, passiv observation (live stream), service safari (Shopify), desk research.
  - *Krav & modellering:* User Stories (Three Cs, INVEST, MoSCoW), Domænemodel (analyse), UML Klassediagram (design).
  - *Udvikling, QA & Go-live:* GitHub Spec Kit (`constitution → converge`), Go-live-tjekliste (ITIL-begreber).
- **Softwarearkitektur og IT-infrastruktur**:
  - *Arkitektur & design:* AS-IS arkitekturanalyse (`decisions`, `boundaries`, `conventions`), 6-felts QA-scenarier, 3-lags modulær arkitektur, Ports & Adapters.
  - *API, data & drift:* REST API, OpenAPI/Swagger UI, Insomnia/kontrakt-tests, Docker & Docker Compose *(databasetype er ikke valgt endnu)*.
  - *Sikkerhed & AI-governance:* Rolleadgang (RBAC), `.env`/secret-håndtering, prompt-log.

---

## 1. Vurdering af casen & Scope-afgrænsning

### 1.1 Kerneproblemet (internt)
På første møde sagde Lars det direkte (`[10:12]`): *"Vi har slet ikke noget for kortene endnu."* Pack Med Os sælger uåbnede Pokémon-pakker via Shopify, åbner alle pakker live på Twitch/YouTube (*rip and ship* — intet sælges forseglet) og opbevarer kundernes åbnede kort fysisk, indtil kunden ønsker dem sendt hjem (`[1:36]`, `[9:42]`).

Det svarer til en **garderobe uden garderobenumre**: Kortene ligger fysisk hos virksomheden, men der findes intet digitalt lager, der binder det enkelte kort til ejer, ordre, fysisk opbevaringsplads og forsendelsesstatus. Det passer præcist til eksamensopgavens krav om at hjælpe organisationen mod at blive mere **datadrevet og effektiv gennem digitale løsninger** med fokus på **interne processer, der kan integreres med kundevendte systemer**.

### 1.2 Tre-lags scope-opdeling (MoSCoW: MVP vs. fremtid)
Jf. Systemudvikling (lek. 3) er et **MVP** (*Minimum Viable Product*) den mindste version af et produkt, der stadig løser kerneproblemet — **ikke** "halvfærdig" eller "lav kvalitet". Og jf. Softwarearkitektur og IT-infrastruktur skal det leverede system være **klar til produktion** (uden fejl eller sikkerhedshuller).

| Lag | Prioritet (MoSCoW) | Indhold | Eksamensrolle |
|---|---|---|---|
| **Kernen (Internt system)** | **Must have** *(MVP — bygges produktionsklart)* | Digitalt kortlager, hurtig live-registrering af kort under stream koblet til kunde + Shopify-ordre, styring af fysisk lagerplacering (pose/kasse/hylde) samt overblik over lagerbeholdning og forsendelsesanmodninger. | Selve løsningen for de to interne målgrupper. |
| **Integration (Kundevendt snitflade)** | **Should have** *(bygges som REST API)* | Kundens digitale portefølje/kortoversigt som **read-only** visning af lagerdata via jeres dokumenterede REST API (OpenAPI/Swagger UI). | Opfylder kravet om integration til kundevendte systemer (og kan senere konsumeres af Shopify/web). |
| **Fremtid (Platform & community)** | **Could / Won't have** *(TO-BE / LEAP)* | Intern byttefunktion mellem kunder (uden ejernes fysiske tid og indflydelse), opkøb af kort mod *store credit* med live markedspriser (Cardmarket / PriceCharting API), videresalg af enkeltkort, auktion på stream og Pokémon-træner-avatar. | Beskrives forretningsmæssigt i BMC TO-BE/LEAP — datamodellen i MVP forberedes arkitektonisk til at understøtte fremtidig byttefunktion og *store credit*, men selve funktionerne bygges **ikke** i MVP'en. |

### 1.3 To interne målgrupper
Eksamensopgaven kræver, at løsningen først og fremmest er til **internt brug** og tilgodeser **mindst to forskellige interne målgrupper**:

1. **Streameren (Live-operatør):** Åbner pakker live på Twitch under tidspres og interaktion med chatten. Har brug for et lynhurtigt, fejlresistent workflow til at koble en ordre til de åbnede kort (og evt. vise seneste træk i OBS/overlay) uden at sinke streamen.
2. **Lager-, forsendelses- og driftsansvarlig (Backoffice / Ledelse):** Håndterer fysisk placering efter stream, pakker og afsender når kunder beder om forsendelse, retter evt. fejlregistreringer og har brug for samlet drifts- og lageroverblik (samt sporing af hvem der har ændret hvad).

> **Vigtigt til ekspertinterviewet:** Afdæk hvordan Jonas og Lars konkret deler opgaverne mellem sig (både under og efter stream), så målgrupperne og RACI-ansvaret bygger på virkelighed frem for gæt.

### 1.4 Make-or-buy på kortgenkendelse
Lars nævnte på mødet (`[7:04]`), at selve kortgenkendelsen allerede kan købes som en app til ca. **400 kr./md.**, mens Jonas pointerede (`[7:29]`): *"Det er mere det, man kan bruge det til bagefter, der gør os mere attraktive og smarte."*

- **Beslutning:** Byg **ikke** egen computer-vision/AI-kortgenkendelse fra bunden på 3 uger — det truer målet om en produktionsklar løsning.
- **Arkitektonisk greb (Ports & Adapters):** Behandl kortgenkendelse og kortkatalog som en **ekstern grænseflade (port)** med udskiftelige **adaptere**:
  - Søgning/opslag mod eksisterende kortdatabase (fx Pokémon TCG API — **tjek licens/vilkår og rate limits først**) med **lokal cache** og **manuel søgning/indtastning som deterministisk fallback**.
  - Dette giver stærkt stof til SWA fokusområde 5 (*udskiftelighed af eksterne systemer*) og fokusområde 8 (*håndtering af upålideligt netværk*).
- **Hvis AI-kortgenkendelse kobles på (Systemudvikling lek. 11):** *"Make the stochastic part small."* Hold forretningsregler og lageropdatering **100 % deterministiske**, og kræv eksplicitte **evals med pass rate** samt **menneskelig godkendelse** fra streameren, før et kort bogføres i kundens lager.

### 1.5 Uden for scope (men med i AS-IS arkitekturanalysen)
På første møde (`[12:10]`–`[13:26]`) blev det besluttet at holde **moms/brugtmoms**, **erstatning af Shopify** og **regnskab i e-conomic** (inkl. IEX-integrationen mellem Shopify og e-conomic) **uden for projektets løsningsscope**.

- Det fastholdes: Vi rører ikke regnskab, betaling/checkout eller momslogik.
- **Men:** Shopify, e-conomic/IEX, Twitch/OBS, Discord og nuværende apps **skal stadig indgå i analysen af virksomhedens nuværende arkitektur** (`decisions`, `boundaries`, `conventions`), fordi vores system skal modtage/kende ordrer og kunder fra Shopify og afgrænse **Source of Truth** (Shopify ejer ordrer/betaling; vores system ejer kortlager, fysisk placering og forsendelsesstatus for åbnede kort).

### 1.6 Forventningsafstemning med Jonas & Lars
Jonas udtrykte på mødet (`[5:38]`, `[11:17]`) bekymring for overlap med de ca. 15 ting, deres eksterne udviklere allerede arbejder på. Når I kontakter dem i dag:
1. **Ret afleveringsdatoen** til **16. december kl. 12:00** (og spørg om en kort brugertest/UAT i uge 50).
2. **Præsentér rammen** (internt kortlager + forsendelsesoverblik med to interne målgrupper + REST API til senere porteføljevisning).
3. **Tydeliggør ejerskab og frihed:** Jeres løsning er et **selvstændigt eksamensbud**, som de kvit og frit kan bruge som inspiration eller give videre til deres udviklere. Det gør det lettere for dem at dele indsigt i deres nuværende systemer og snitflader.

---

## 2. Faglig kortlægning og Den røde tråd (`@fag` & `@Teacher`)

Eksamensrapporten vurderes på **den røde tråd mellem fagområderne**. Alt arbejde skal hænge sammen i en ubrudt kæde:

> **Forretningsdesign & Analytics** *(Hvorfor + Proces: BMC, Omverden, SWOT/TOWS, Scoping-skema, SIPOC, BPMN AS-IS, Lean/Waste, Modenhed, Gap → BPMN TO-BE & BMC TO-BE/LEAP)*  
> $\rightarrow$ **Systemudvikling** *(Hvad + Hvordan med AI-disciplin: Brugerrejse Fase 0–5 → User Stories/MoSCoW → Domænemodel → GitHub Spec Kit + QA-gates → UML Klassediagram → Go-live-tjekliste/ITIL)*  
> $\rightarrow$ **Softwarearkitektur & IT-infrastruktur** *(Bygget til produktion: Claus' 10 fokusområder — AS-IS arkitektur, 6-felts QA-scenarier, 3-lags modulær arkitektur + Ports & Adapters, REST + OpenAPI/Swagger, valgt database, Docker Compose, RBAC/`.env`, Prompts & Ejerskab)*

### 2.1 Forretningsdesign og Analytics
**Formelt krav:** Inddrag teori, metode eller modeller fra **mindst 2 af 3 emneområder**, og begrund valget i metodeafsnittet.

- **Anbefalet valg af emneområder:**
  1. **Emneområde 2 – Forretningsprocesser og optimering (Kernen):** Matcher direkte casens interne flaskehals (manglende lager- og forsendelsesstyring).
  2. **Emneområde 1 – Forretningsudvikling og innovation (Strategisk overbygning):** Matcher Jonas og Lars' ambitioner om community-differentiering, højere pakkepriser og fremtidige indtægtsstrømme (byttegebyrer, *store credit*, auktion).
  3. **Emneområde 3 – Forretningsanalyse / Tableau (Udelukket):** Fravalgt efter ekspertinterviewet, da ejerne bevidst ikke ønsker KPI-dashboards eller at styre efter tal — vi bruger emneområde 1 og 2.

**Konkrete teorier og metoder fra `@fag`:**
- **Emne 2 (Processer):**
  - **BPM 4-fasers metode:** *Trin 1 Scoping og planlægning → Trin 2 Proceskortlægning (AS-IS) → Trin 3 Analyse og (re)design (TO-BE) → Trin 4 Implementering & governance*.
  - **Scoping-skema:** Navn, start/slut-trigger, volumen/frekvens, direkte udførende, interessenter, udfordringer, optimeringspotentiale.
  - **SIPOC** med farvekodning af procestrin: **Grøn** = Value Added, **Gul** = Necessary Non-Value Added, **Rød** = Waste.
  - **BPMN 2.0 AS-IS** (tegnet i FigJam eller Camunda): Pools & Lanes (inkl. kunde som ekstern pool), **RACI-roller**, **% på gateways**, artefakter (database/dataobjekter) og markering af hovedproblemer med **lyn (⚡)** — husk at adskille AS-IS problemer fra TO-BE løsninger!
  - **Lean spildanalyse** (*Muda* = spild, *Mura* = ujævnhed, *Muri* = overbelastning) + **Root Cause Analysis (5 Whys-skema)** for de væsentligste ⚡-problemer (fx kort i forkert pose / manglende forsendelsesoverblik).
  - **Business Capability Mapping:** Oversæt roller/personer til *hvad* forretningen skal kunne (kapabilitet = *hvad*, proces = *hvordan*), og markér hvad der kan digitaliseres/automatiseres.
  - **Digital modenhed & Procesmodenhed:**
    - **Pernille Kræmmergaards Generationstrappe (Gen 1–5):** Pack Med Os ligger i dag på **Gen 1** (kundevendt selvbetjening på Shopify, men manuel backend og "IT som enkeltværktøjer"). Realistisk mål med vores løsning er **Gen 2** (procesintegration mellem front-end og back-end samt standardisering af interne arbejdsgange), med fremtidigt sigte mod **Gen 3/4** (samskabelse og nye digitale services/platform).
    - **CMMI Procesmodenhed (niveau 1–5):** Vurdér nuværende niveau (typisk Niveau 1 *Initial* — uforudsigelig/reaktiv) vs. mål-niveau (Niveau 2–3 *Managed/Defined*).
  - **Gap-analyse:** Hvad mangler organisatorisk, teknisk og datamæssigt for at nå den realistiske modenhed?
  - **Problem- og idékatalog → Prioriteringsmatrix (Effekt × Indsats) → BPMN 2.0 TO-BE** inkl. procesejerens 3 roller (*Design*, *Coach*, *Advokat*) i implementerings-/governance-overvejelserne.
- **Emne 1 (Forretningsudvikling):**
  - **BMC AS-IS:** Kvalitetssikret med Strategyzers *Designing Crystal Clear Business Model Canvases* (én note pr. post-it, ingen forældreløse blokke, tydelig skelnen mellem *kendte fakta* og *antagelser*).
  - **Omverdensanalyse / Business Model Environment (BME)** (Osterwalder & Pigneur s. 201): *Key Trends* (**PESTEL** + **Industri 4.0** digitale megatrends + **AI & dataetik**), *Industry Forces* (**Porter's Five Forces** — Whatnot, Cardmarket og ca. 6 danske konkurrenter), *Market Forces* og *Macroeconomic Forces*.
  - **SWOT-analyse** (*situationsanalyse LIGE NU* — ikke fremtidsidéer i Opportunities!) + **Prioriteringsmatrix (internt: Vigtighed × Præstation)** + **Sandsynlighed/Konsekvens-matrix (eksternt)**.
  - **TOWS-matrix:** Par S/W med O/T (*Maxi/Maxi, Mini/Maxi, Maxi/Mini, Mini/Mini*) for at udlede strategiske handlemuligheder.
  - **Business Model Patterns:** Fx skift/udvidelse fra ren e-handel/underholdning mod *Gravity Creators* (kundelock-in via portefølje) og *Multi-sided / Revenue Differentiators* (byttegebyr/kommission).
  - **Value Proposition Canvas (VPC) + Fit-tjek:** Customer Profile (Jobs, Pains, Gains) mod Value Map (Products/Services, Pain Relievers, Gain Creators) — ingen forældreløse post-its.
  - **BMC TO-BE** (og evt. **LEAP** for fremtidig bytte-/auktionsplatform) + kort **Business Operating Model**.

### 2.2 Systemudvikling
**Formelle krav:** Brugerrejse (som del af rapporten, evt. figurer i bilag) + **GitHub Spec Kit** gennemført i fuld cyklus (`constitution → specify → clarify → plan → tasks → implement → converge`) med AI og opdateret på alle niveauer ved ændringer.

1. **Brugerrejse (Fase 0–5)** — målrettet vores **interne brugere** (de to målgrupper; kundens touchpoints indgår der, hvor de møder det interne flow):
   - **Fase 0a/0b:** Definér primær problemstilling + **lean personahypoteser** for Streamer og Lager-/driftsansvarlig (valideres i interviewet).
   - **Fase 1 (Research):** Kombinér **ekspertinterview**, **passiv observation** af en live Twitch-stream (vigtigt jf. lek. 2, da interviews ofte giver en idealiseret version af virkeligheden), **service safari** gennem Shopify-købet samt desk research.
   - **Fase 2 (Kortlægning):** Touchpoints, Pains, **Gains** og **Moments of Truth** (fx det øjeblik et sjældent kort trækkes på stream og skal registreres/placeres korrekt uden forveksling).
   - **Fase 3 (Analyse):** Find tværgående mønstre med et **Affinity Diagram**.
   - **Fase 4 (Anbefalinger):** Konkrete system- og procesforbedringer afledt af mønstrene.
   - **Fase 5 (Grafisk præsentation):** Samlet visuel brugerrejse med personaer, metode, analyse og anbefalinger.
2. **Kravstilling & Modellering (lek. 3 & 12):**
   - Udarbejd kravtabel med **FURPS+** (Funktionelle vs. Ikke-funktionelle krav, ID, prioritet, kilde, interessenter og testkriterier).
   - Skriv **User Stories** (`As a <user>, I can <goal>, so that <benefit>`) efter **Three Cs** (*Card, Conversation, Confirmation*) og **INVEST**-princippet, prioriteret med **MoSCoW**.
   - **Domænemodel før design (lek. 12):** Tegn først en **Domænemodel (analyse)** manuelt på papir/tavle *før* AI-generering — kun forretningsbegreber fra brugernes sprog (`Kunde`, `Ordre`, `Pakke`, `Kort`, `Lagerplacering`, `Forsendelse`), attributter **uden** datatyper, associationer navngivet `TypeName–VerbPhrase–TypeName` samt multipliciteter. Sammenlign derefter med Spec Kits `data-model.md`, før I udarbejder **UML Klassediagram (design)** med datatyper, synlighed, metoder og relationel MySQL/PostgreSQL-mapping.
3. **GitHub Spec Kit med indbyggede QA-gates (lek. 5, 6 & 11):**
   - Følg rækkefølgen: `constitution → specify → clarify ✓ → plan → checklist ✓ → tasks → analyze ✓ → implement ↔ converge ✓`.
   - **Vigtige regler i `constitution` (jf. lek. 11):**
     - Hvert acceptkriterium skal have mindst én automatiseret test.
     - Tests skrives ud fra specifikationen — **agenten må aldrig ændre en tests forventede resultat for at få den til at bestå** (*"Don't let AI mark its own homework"*).
     - Alle beregninger og forretningsregler (ejerskab, lagerstatus, forsendelse) er **deterministisk kode, aldrig AI**.
     - Menneskeligt review (Pull Requests på GitHub) af alle ændringer på tværs af spec, plan, tasks og kode.
     - Brug kun **anonymiserede eller syntetiske persondata** i kode, tests og repositories.
4. **Kvalitetssikring (QA) & Ibrugtagning / Go-live (lek. 11 & 12):**
   - Brug **V-modellen** som ramme for dokumentation af *"klar til produktion"*: Unit tests (ækvivalensklasser og grænseværdier), Integrationstests (inkl. DB og API-kontrakt), Systemtest (funktionel + non-funktionel) og **UAT (User Acceptance Test)** med Jonas og Lars.
   - Kombinér **Verifikation** (*"Byggede vi systemet rigtigt?"* — automatiserede tests, statisk analyse/linter, Spec Kit `analyze`/`converge`, PR-review, evt. second-opinion AI-review + menneskelig stikprøve) med **Validering** (*"Byggede vi det rigtige system?"* — UAT mod reelle behov).
   - **Go-live-strategi (lek. 12):** Anbefal **Parallel run** eller **Pilot** (fx at køre det nye system parallelt på 1–2 streams, før de fysiske lister/rutiner udfases — lav risiko sammenlignet med Big Bang).
   - Udfyld **Go-live-tjeklisten** (lek. 12 slide 48) med konkret evidens: tests bestået, kode/spec reviewet, datamigrering tjekket, secrets ude af repo, monitorering/logging, backup + testet restore, rollback-plan, runbook/README, brugere oplært/support aftalt, og udpeget systemejer (inddrag gerne **ITIL**-begreber: *Service desk, Incident, Problem, Change, SLA*).

### 2.3 Softwarearkitektur og IT-infrastruktur — Claus' 10 fokusområder
Brug denne tjekliste løbende i projektet, i rapporten og til forberedelse af den mundtlige eksamen:

| # | Fokusområde | Konkret plan for Pack Med Os |
|---|---|---|
| **1** | **Virksomhedens nuværende arkitektur** | Kortlæg `decisions`, `boundaries` og `conventions` for Shopify, IEX → `e-conomic`, Twitch/OBS, køsystemet `shaft`, Discord og eksterne udviklere (samt fravalget af betalt kortgenkendelses-app til ~400 kr./md.). Verificér fundene via interview + observation af shop/stream. |
| **2** | **Kvalitetsattributter & "klar til produktion"** | Vælg 2–3 vigtigste QA'er: fx **Performance** (hurtig registrering under live-stream), **Sikkerhed/Dataintegritet** (kun rigtige roller må ændre ejerskab/forsendelse) og **Vedligeholdbarhed** (udskiftelige integrationer). Forklar fravalg/trade-offs (fx skalerbarhed til tusindvis af samtidige brugere nedprioriteres i MVP). Skriv målbare **6-felts QA-scenarier** (`source → stimulus → environment → artefact → response → response measure`, fx *"Streameren registrerer et kort i systemet under aktiv stream, og databasen bekræfter gemt lagerpost på < 500 ms p95"*). |
| **3** | **Arkitekturdiagram & et request** | Tegn arkitekturoversigt/diagram og følg ét konkret request hele vejen (fx *"Streamer registrerer kort fra åbnet pakke"*): Browser → API/Presentation → Application/Domain → Persistence/DB → svar tilbage til UI. |
| **4** | **Valg af arkitektur** | Byg en **3-lags modulær arkitektur** (*Presentation → Application/Domain → Persistence*) med **downward dependency rule** (verificér imports!). Isolér eksterne systemer (kortgenkendelse/kortkatalog/Shopify) bag **Ports & Adapters** (interfaces i kernen, adaptere udenfor). |
| **5** | **Integration med virksomhedens systemer** | Definér klar **boundary** og **Source of Truth**: Shopify ejer ordrer/betaling; vores system ejer kortlager, fysisk placering og forsendelsesanmodninger. Beskriv dataudveksling (REST API/webhook eller ordreimport + eksport-API til kundeportefølje) og vis hvilke adaptere der berøres — og hvad der forbliver uberørt — hvis Shopify, OBS eller lokal kortgenkendelse skiftes ud. |
| **6** | **REST-design & API-kontrakt** | Substantiver i flertal (`/api/v1/orders`, `/api/v1/customers/{id}/cards`, `/api/v1/shipments`), korrekte HTTP-metoder og statuskoder (inkl. fejl: `400`, `401`, `403`, `404`, `409`, `422`, `502`). Dokumentér kontrakten i **OpenAPI (`spec/swagger.json`)** og servér **Swagger UI** som service i `docker-compose.yml`. Verificér match mellem spec og kode via **Insomnia/kontrakt-tests**, og beskriv versionering (`/v1/`) og *tilføj, fjern aldrig* (non-breaking ændringer). |
| **7** | **Data & valg af database** | *Databasetype er ikke valgt endnu* — vælges og begrundes ved `/plan` ud fra behovet for stærk konsistens, entydigt ejerskab over fysiske kort, normalisering vs. read/write-asymmetri, persistens via **Docker named volumes** samt backup/restore. |
| **8** | **Infrastruktur, Docker & netværk** | **Lokal Docker-drift (ingen cloud-hosting/PaaS i MVP):** Systemet kører lokalt i Docker på ejernes egen computer eller en lokal server-computer via multi-container `docker-compose.yml` (frontend/UI, backend API, valgt DB, Swagger UI — evt. lokal kortgenkendelse). Intern kommunikation via **servicenavne** (Docker DNS); kun nødvendige porte eksponeres udadtil (DB lukkes udadtil). Håndtér opstart med `healthcheck` + `depends_on` + retry. Beskriv **graceful degradation** ved netværksfejl (timeout/fallback hvis eksternt kort-API fejler; tydelig fejl ved DB-nedbrud). |
| **9** | **Sikkerhed & secrets** | Ingen secrets i kode, compose-fil, logs eller git-historik — brug `.env` (i `.gitignore`) + `.env.example` i Git. Skeln skarpt mellem **autentificering (`401 Unauthorized`)** og **autorisation (`403 Forbidden`)** med **rolleadgang (RBAC)** mellem *Streamer*, *Lager/Admin* og evt. *Kunde (read-only)*. |
| **10** | **AI, prompts & ejerskab** | Kobl Spec Kit-artefakter (`constitution`, `spec`, `plan`, `tasks`) til arkitekturbeslutningerne. Vedligehold løbende en **prompt-log (`eksamensarbejde/team/prompt_log.md`)**, så I kan udvælge de mest sigende prompts til rapporten. Dokumentér mindst én **arkitekturbeslutning foreslået af AI**, som I enten rettede eller verificerede kritisk, og vær ærlige om **arkitekturens største nuværende svaghed**. |

---

## 3. Ekspertinterview-guide (Forberedelse, Scoping & Spørgsmål)

**Metoderegler fra `@fag` (Systemudvikling lek. 2 & Forretningsdesign lek. 6–7):**
- Vær **1–2 interviewere** (én styrer samtalen, én tager noter).
- Start med formål, forventningsafstemning, anonymisering/dataetik og samtykke til optagelse (optag gerne med to enheder).
- Brug **åbne spørgsmål** (*Hvordan? Hvad sker der så? Hvorfor?*) til at udforske og **lukkede spørgsmål** til at bekræfte fakta.
- **Vigtigt:** Adskil **AS-IS problemer** fra **TO-BE løsninger** — hvis snakken glider over i nye features, så "parkér" idéen og vend tilbage til den faktiske arbejdsgang i dag.

### A. Scoping-skema (Proceskarakteristika)
1. **Start & slut:** Hvad starter processen (køb på Shopify), og hvornår er den helt færdig (kort sendt og modtaget, eller lagt på langtidslager)?
2. **Volumen & frekvens:** Hvor mange streams har I om ugen? Hvor mange pakker og enkeltkort åbnes pr. stream/uge? Hvor mange kunder har pt. kort liggende hos jer?
3. **Tidsforbrug:** Hvor lang tid bruger I på forberedelse før stream, sortering efter stream og pakning/forsendelse?

### B. Fysisk lager & AS-IS flow (til SIPOC, BPMN AS-IS & Waste)
4. **Ordre → Stream:** Hvordan finder I ud af under streamen, hvilken Shopify-ordre der hører til hvilken pakke og kunde?
5. **Registrering & opbevaring:** Hvordan holder I styr på, hvilket kort der tilhører hvilken kunde lige nu (poser, kasser, labels, regneark, Discord, hukommelse)? Kan I vise os et eksempel?
6. **Fejl & flaskehalse (5 Whys):** Hvad er de typiske steder, hvor det går galt eller tager unødigt lang tid (fx fejlplacering i forkert pose, glemte kort, dobbeltarbejde)?
7. **Forsendelse:** Hvordan beder en kunde om at få sine kort sendt hjem i dag (Shopify-produkt, Discord, mail)? Hvordan tjekker I, at alle kundens kort kommer med i forsendelsen?

### C. Roller & RACI (til de to interne målgrupper & Persona-validering)
8. **Under streamen:** Hvem åbner pakker, hvem styrer OBS/chat/ordrekø, og hvem lægger kort i poser?
9. **Mellem streams:** Hvem står for sortering, lagerorden, kundesupport og fysisk afsendelse (Jonas vs. Lars)?

### D. Eksisterende arkitektur (`decisions`, `boundaries`, `conventions`)
10. **Systemlandskab:** Hvilke systemer rører ordredata og kundedata i dag (Shopify, IEX → e-conomic, Twitch, OBS, Discord, nuværende kort-app til ~400 kr./md.)?
11. **Eksterne udviklere (grænseflade):** Hvad bygger jeres eksterne udviklere lige nu, og hvordan ser det system ud, vores løsning eventuelt skal kunne tale med? *(Gentag roligt, at vi bygger et selvstændigt eksamensbud, som de frit kan bruge eller give videre.)*
12. **Integration:** Hvis et eksternt system skulle læse kortlager-data eller sende ordrer ind, hvad vil give mest værdi for jer (ordre-webhook/CSV-import fra Shopify, REST API til brugerprofiler)?

### E. Data, KPI'er & UAT-aftale
13. **Databehov:** Hvad savner I mest at kunne se med ét blik i dag (fx antal kort på lager pr. kunde, uafhentede ordrer, ventende forsendelser, lagerværdi)?
14. **Testdata / Tableau-mulighed:** Må vi få et **anonymiseret** ordreudtræk fra Shopify (uden personfølsomme kundeoplysninger) til analyse/test?
15. **Validering (UAT):** Må vi booke 20–30 min. i uge 50 til, at I tester vores prototype/system på et par realistiske scenarier?

---

## 4. Tidsplan (Uge 48–51 frem mod 16/12 kl. 12:00)

### Uge 48 — Afklaring, Research, AS-IS & Afgrænsning
| Dag | Fokus | Konkrete leverancer |
|---|---|---|
| **Man 23/11** | Kontakt & forberedelse | Send besked til Jonas & Lars: præsentér internt fokus + 2 målgrupper, **ret afleveringsdato til 16/12**, book ekspertinterview tirs/ons. Færdiggør interviewguide. Lav første udkast til **BMC AS-IS** og foreløbig problemformulering ud fra første møde. |
| **Tirs 24/11** | Observation & Desk research | **Passiv observation** af en af deres Twitch-streams (notér hvert trin, tid, touchpoints og OBS-flow). **Service safari** gennem deres Shopify-købsflow. Kort desk research af konkurrenter (~6 danske, Whatnot, Cardmarket) til **BME/Porter's Five Forces** og **SWOT**. |
| **Ons 25/11** | Ekspertinterview & AS-IS | Gennemfør ekspertinterview (optag med samtykke). Udarbejd straks **Scoping-skema**, **SIPOC** (med grøn/gul/rød farvekodning) og **BPMN 2.0 AS-IS** (med RACI og ⚡). Kortlæg **Brugerrejse Fase 2** (touchpoints, pains, gains, moments of truth) og validér personaer. |
| **Tors 26/11** | Analyse | **Lean spildanalyse** + **5 Whys** på hovedproblemer. **Capability Mapping**, **Digital modenhed (Kræmmergaard Gen 1–5 + CMMI)** og **Gap-analyse**. **SWOT + prioritering/konsekvens → TOWS**. Kortlæg **AS-IS arkitektur** (`decisions`, `boundaries`, `conventions`). |
| **Fre 27/11** | TO-BE, MVP & Spec Kit start | **BPMN 2.0 TO-BE** + **VPC (Fit)** + **BMC TO-BE / LEAP**. Lås **MVP-scope (MoSCoW)**, **FURPS+** og **User Stories**. Tegn **manuel Domænemodel** (før AI!). Formulér 2–3 målbare **6-felts QA-scenarier**. Skriv **`constitution.md`** (inkl. QA-regler fra lek. 11) og opret `eksamensarbejde/team/prompt_log.md`. |

### Uge 49 — Specifikation, Design & Byg af Kerne-MVP
- **Man 30/11 – Tirs 1/12 (Spec Kit `specify → clarify → plan → checklist → tasks → analyze`):**
  - Kør `/specify` og `/clarify` for kerne-MVP + REST API.
  - Kør `/plan` med fastlagt stack: **3-lags modulær arkitektur + Ports & Adapters**, **valgt database (besluttes ved `/plan`)**, **Docker Compose**, **OpenAPI (`spec/swagger.json`) + Swagger UI**.
  - Sammenlign Spec Kits `data-model.md` med jeres domænemodel og tegn **UML Klassediagram**.
  - Kør `checklist` (menneskelig godkendelse), `/tasks` og `analyze` for at sikre konsistens før kode.
- **Ons 2/12 – Fre 4/12 (Spec Kit `implement`):**
  - Implementér kerne-MVP i lodrette skiver: DB-schema/migrations + named volume, auth (AuthN/AuthZ med `401`/`403` og 2 roller), live-registrering (Streamer), lager-/forsendelsesoverblik (Lager/Admin), read-only kundeportefølje-endpoint (`/api/v1/...`), samt kortkatalog-port med lokal cache + manuel fallback.
  - Skriv automatiserede unit- og integrationstests ud fra specifikationens acceptkriterier. Log nøgleprompts i `prompt_log.md` løbende.

### Uge 50 — Konvergens, QA, UAT & Rapportskrivning
- **Man 7/12 – Ons 9/12 (`implement ↔ converge` + QA):**
  - Kør `converge` iterativt mod spec, plan og tasks, indtil systemet rapporterer *"Converged"*.
  - Kør statisk analyse/linter, fuld test-suite, **OpenAPI/Swagger UI-tjek i Insomnia**, tjek for lækkede secrets i kode/git-historik, og test fejlscenarier (kort-API nede / DB-retry).
  - Gennemfør **UAT / validering med Jonas og Lars** ud fra jeres brugerhistorier og acceptkriterier.
- **Tors 10/12 – Fre 11/12 (Rapportskrivning & samkøring):**
  - Skriv hovedafsnit for Forretningsdesign & Analytics, Systemudvikling samt Softwarearkitektur & IT-infrastruktur (dæk alle **10 fokusområder**).
  - Sikr **delkonklusioner** og den **røde tråd** mellem alle tre fagområder.
  - Udvælg og kommentér de væsentligste prompts fra `prompt_log.md` samt én AI-foreslået arkitekturbeslutning, I aktivt udfordrede/rettede.

### Uge 51 — Go-live-tjek, Finpudsning & Aflevering
- **Man 14/12:** Udfyld **Go-live-tjeklisten** (inkl. dokumenteret **backup & restore-test**, rollback-plan, runbook/README og valgt **Parallel run/Pilot** go-live-strategi). Test hele systemet fra bunden med `docker compose up --build` på en ren maskine.
- **Tirs 15/12:** Færdigredigering af **Indledning**, **Problemformulering**, **Metodeafsnit** (inkl. AI-redegørelse og rød tråd) og **Konklusion**. Tjek sideomfang (maks. 30 normalsider à 2.400 anslag), fortløbende figurnumre + billedtekster, Harvard-referencer, og saml PDF-bilag.
- **Ons 16/12 (før kl. 12:00):** Sidste tjek af GitHub-repo (public/tilgængelig for bedømmere, Spec Kit-filer opdateret, `.env` ude af git) og **aflevering i Wiseflow senest kl. 12:00**.

---

## 5. Tjekliste for formelle afleveringskrav (`ITAR 3. semester eksamensopgave F26`)

- [ ] **Aflevering:** Wiseflow senest **16/12 kl. 12:00**
- [ ] **Omfang:** Maks. **30 normalsider** (à 2.400 anslag) ekskl. forside, indholdsfortegnelse, litteraturliste, referencer og bilag
- [ ] **Forside:** Titel, navne og fødselsdatoer, holdbetegnelse, dato og klikbart **link til GitHub-repository**
- [ ] **Metodeafsnit:** Begrundede metodevalg på tværs af fag, forventet udbytte, sammenhæng (rød tråd) og **redegørelse for brug af AI** til rapportskrivning, modeller og analyser
- [ ] **Fagkrav – Forretningsdesign & Analytics:** Mindst **2 af 3 emneområder** (Emne 1 + Emne 2, evt. Emne 3 hvis anonymiseret data haves)
- [ ] **Fagkrav – Systemudvikling:** **Brugerrejse** i rapport/bilag + **GitHub Spec Kit**-filer (`constitution`, `specify`, `clarify`, `plan`, `tasks`, `implement`, `converge`) synkroniseret med kode og afleveret på GitHub
- [ ] **Fagkrav – Softwarearkitektur & IT-infrastruktur:** AS-IS arkitekturanalyse (`decisions`, `boundaries`, `conventions`), begrundet arkitektur + databasevalg, dokumenteret REST API (OpenAPI/Swagger), produktionsklar + dokumenteret sikkerhed/tests, **udvalgte og kommenterede prompts i rapporten**, samt bygbar/kørbar via **Docker og Docker Compose**
- [ ] **Kilder & Figurer:** Alle kilder citeret i parentesform efter **Harvard-standarden** (ingen fodnoter) + komplet litteraturliste; alle illustrationer nummereret fortløbende med billedtekst
- [ ] **Bilag & Eksterne links:** Skriftlige bilag afleveres i **PDF-format** (nummereret fortløbende) — **ingen links til Google Docs**! Store modeller (fx FigJam/Figma/Tableau) indsættes som screenshot med link til originalplacering, og alle eksterne systemer/repos gøres umiddelbart tilgængelige for bedømmere.
- [ ] **Dataetik & GDPR:** Kun anonymiserede eller syntetiske persondata i rapport, bilag, kode og GitHub-repo.
