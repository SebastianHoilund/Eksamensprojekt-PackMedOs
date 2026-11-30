---
model: Business Model Canvas (Strategyzer)
designed_for: PackMedOs
designed_by: ROSE
date: 24/11
version: "2.0"
verified_against: eksamensarbejde/EkspertInterview/summary.md, questions.md & transcript.md
phases:
  - As-Is (nuværende forretningsmodel — verificeret mod ekspertinterview)
  - To-Be (eksamensprojektets MVP — lokalt Docker-hostet kortlager, kundeportefølje, REST API & OBS-kompatibilitet)
  - LEAP (langsigtet vision — intern bytte-, salgs- og auktionsplatform samt opkøb af kunders kort mod store credit & videresalg)
---

# Business Model Canvas — PackMedOs (As-Is / To-Be / LEAP)

> **Formål:** Struktureret og faktatjekket AI-kontekst for PackMedOs' Business Model Canvas v2.0 (synkroniseret med visuel BMC v2.0 samt uddybninger fra ekspertinterviewet med Jonas/*AmaZimA* og Lars).  
> **Faser:**
> - **As-Is** *(Gul)* — Eksisterende drift og forretningsmodel i dag (hobbyprojekt uden lønudtag).
> - **To-Be** *(Grøn)* — Målmodel muliggjort af eksamensprojektets MVP: digitalt kortlagersystem, relationel database, REST API, OBS-kompatibilitet og online kundeportefølje — **kører lokalt i Docker** (egen computer eller lokal server, **ikke** cloud-hostet PaaS).
> - **LEAP** *(Lilla)* — Fremtidig forretningsudvikling oven på systemet: brugerkonti, trænerprofiler, **intern bytte-, salgs- og auktionsplatform** (så kunder kan bytte uden ejernes fysiske tid/indflydelse) samt **opkøb af kunders kort mod *store credit*** (baseret på live pris-API) og videresalg af enkeltkort.

---

## 1. Customer Segments (Kundesegmenter)

### As-Is
- Danske Pokémon TCG-samlere og hobby-entusiaster
- Twitch-seere der søger live-underholdning og **socialt** fællesskab
- Tilbagevendende community-medlemmer der køber pakker fast

### LEAP
- Samlere der ønsker at bytte eller sælge enkeltkort internt
- Samlere der ønsker at sælge opbevarede enkeltkort tilbage til PackMedOs mod *store credit*
- Samlere der ønsker at købe videresolgte enkeltkort fra PackMedOs

---

## 2. Value Propositions (Værditilbud)

### As-Is
- Bredeste danske sortiment af nye og ældre Pokémon booster packs og samleprodukter
- Stærkt, socialt dansk fællesskab med 2 værter (ping-pong og dialog med chatten) og åbenhed om non-profit/hobbydrift uden lønudtag
- Live udpakning af kort (*Rip N Ship*-underholdning, egne koncepter som *packpot* samt giveaways som *Marbles* og juletiltag; inkl. tilgængelighed uden for fysisk åbningstid, fx kl. 22 om aftenen)
- *Saml til bunke* (gratis opbevaring af kort) og *charity donation* til Julemærkehjemmet / Hjerteforeningen *(mulighed for at donere lavværdikort <10 øre, ca. 7/10 kort)*
- Sikker og beskyttet forsendelse: papkasse med bobleplast, *sleeves* og *toploaders* til særlige kort

### To-Be
- Digitalt overblik over egne opbevarede kort (online kundeportefølje / portfolio)
- Hurtig og fejlfri identifikation og registrering af kort efter åbning *(egenudviklet lokalt værktøj uden dyrt eksternt abonnement; OBS-kompatibelt)*

### LEAP
- Fremtidig intern bytte-, salgs- og auktionsplatform *(gør det muligt for kunder at bytte kort uden ejernes fysiske tid og indflydelse)*
- Nemt opkøb af kunders opbevarede kort mod *store credit* *(baseret på opdaterede live-markedspriser)*
- Mulighed for at købe videresolgte enkeltkort i webshoppen

---

## 3. Channels (Kanaler)

### As-Is
- Webshop: `packmedos.dk` (Shopify Buy Button & Shopify Checkout) *(samt landing page)*
- Twitch.tv (livestreams og direkte chat — *mandag & torsdag + fredag i ulige uger, 1–2 timer*)
- YouTube, Instagram & Discord (community og opdateringer — *Instagram-stories som vigtig tiltrækningskanal; Discord også til uformel kunde-til-kunde-koordinering*)
- Fysiske Pokémon-shows og private community-arrangementer
- Fragtselskaber (DAO / GLS / PostNord)

### To-Be
- Online kundeportefølje på hjemmesiden (via REST API)

---

## 4. Customer Relationships (Kunderelationer)

### As-Is
- Personlig og direkte interaktion i Twitch-chatten, 2 værter med ping-pong *(støttet af frivillige community-moderatorer)*
- Aktiv community-pleje på Discord & Instagram og til fysiske shows *(inkl. giveaways finansieret af Twitch-indtægter)*
- Tillidsbaseret opbevaring af kort (*Saml til bunke* — *individuelle kundekasser mærket med fornavn + forbogstav pga. GDPR, samt uformel manuel flytning af kort mellem kunders bunker efter aftale på Discord/chat*)
- Direkte kundesupport via mail (`kontakt@packmedos.dk`) og Discord

### To-Be
- Selvbetjent digital portefølje med eget lageroverblik *(Gain Creator / Gravity Creator – lock-in)*

### LEAP
- Personlig trænerprofil/brugerkonto med *store credit*-saldo og nem indløsning af kort til kredit *(samt selvbetjent intern byttehandel)*

---

## 5. Revenue Streams (Indtægtsstrømme)

### As-Is
- Direkte salg af Pokémon-pakker, bokse og samleprodukter inkl. underholdning/service *(premium-pris; alt overskud geninvesteres i virksomheden og lageret)*
- Fragtbetaling ved samlet afsendelse (49–55 kr. pr. forsendelse)
- *(Uddybning til AI-kontekst: Twitch-subs (~40 aktive, tidligere op til 200) og donationer er ikke en profitkilde — efter Twitchs andel og skat er kun ca. 10 kr. tilbage pr. 100 kr., og alt geninvesteres i giveaways. Ejerne foretrækker pakkekøb i shoppen.)*

### To-Be
- Øget genkøb via kundeloyalitet gennem digital portefølje *(indirekte)*

### LEAP
- Gebyr/kommission på intern byttehandel og live-auktioner *(bemærk: ejerne vurderer i interviewet, at kommission på små kort giver lav indtjening, men ønsker stadig muligheden for en selvbetjent byttefunktion uden deres fysiske tid)*
- *Store credit*-model ved opkøb af kunders kort, der fastholder omsætning i egen webshop
- Margin/fortjeneste ved PackMedOs' eget videresalg af opkøbte enkeltkort

---

## 6. Key Resources (Nøgleressourcer)

### As-Is
- Ejere på hobbybasis uden lønudtag: Jonas (*SoMe, content, stream-optimering*) & Lars (*indkøb, regnskab, revisor*); begge som streamværter *(støttet af frivillige community-moderatorer)*
- Fysisk lager af både nye og ældre Pokémon-serier *(største udvalg)*
- Kontor (lejet), streaming-udstyr (PC, kameraer, skærme, OBS) og fysisk kortlager (reol af plastikkasser og ziplock-poser)
- Aktivt og engageret dansk Pokémon-community
- Webshop-opsætning (`packmedos.dk` / Shopify / `shaft` — *kø-/overlay-system udviklet af en ven*)

### To-Be
- Digitalt kortlagersystem, relationel database og dokumenteret REST API (MVP), OBS-kompatibel integration og egenudviklet kortgenkendelse

### LEAP
- Brugerkontosystem (login/auth), trænerprofiler og *store credit*-saldo
- Internt bytte-, salgs-, opkøbs- og prissætningsmodul koblet på live markedspris-API oven på kortlagersystemet

---

## 7. Key Activities (Nøgleaktiviteter)

### As-Is
- Afvikling af faste Twitch-livestreams (*rip and ship*, 2–3 gange om ugen — *1–2 timer man/tors + fre i ulige uger; stor dag ca. 17 pakker; bevidst valg ikke at skalere volumen markant*)
- Indkøb og kuratering af bredt udvalg af Pokémon-serier *(Lars)*
- Identifikation, vurdering, *sleeving*, sortering og fysisk opbevaring af kort *(inkl. GDPR-mærkning med fornavn + forbogstav, Twitch-brugernavn, ordrenr., manuel dobbelttjek, ca. 20 min. efter stream samt evt. uformel flytning mellem bunker eller velgørenhedsdonation)*
- Pakning, forsendelse og håndtering af kundesupport
- Community-opbygning på Twitch, Discord og til shows *(samt SoMe/Instagram-stories og content-optimering ved Jonas; regnskab/revisor ved Lars)*

### To-Be
- Digital registrering af kort, ejer og lagerplacering under/efter stream *(OBS-kompatibelt)*
- Drift og vedligeholdelse af kortlagersystem (lokalt i Docker) og API-integration *(overdraget til ekstern udvikler efter MVP)*

### LEAP
- Videreudvikling og drift af bytte-, auktions- og *store credit*-funktioner *(inkl. opkøb med realtids-prissætning og videresalg af enkeltkort)*
- Moderation af brugerhandler, tvistløsning og regnskab for *store credit*

---

## 8. Key Partnerships (Nøglepartnere)

### As-Is
- Leverandører/grossister af nye og brugte Pokémon-pakker
- Shopify (e-handel og checkout-platform)
- Betalingsudbydere (Shopify Payments, MobilePay, Klarna, Google Pay)
- Twitch.tv, Instagram & Discord (streaming- og community-platforme)
- Fragtselskaber (DAO, GLS, PostNord)
- IEX & `e-conomic` (integration og regnskab — *samt revisor*)
- Ekstern udvikler samt ven der har bygget køsystemet `shaft` *(ingen betalt kortgenkendelses-app)*
- Velgørenhedsorganisationer til kortdonationer (Julemærkehjemmet / Hjerteforeningen)

### To-Be
- Ekstern kortdatabase/API (fx Pokémon TCG API) til analytics af kort

### LEAP
- Realtids pris-API (**Cardmarket API** eller **PriceCharting**) til opdateret værdisætning i handelsøjeblikket
- Juridisk/regnskabsmæssig rådgivning (revisor) til *store credit* og opkøb/videresalg af brugte kort

---

## 9. Cost Structure (Omkostningsstruktur)

### As-Is
- Varekøb (Pokémon-pakker, bokse, *sleeves*, *toploaders*, bobleplast, emballage og fragtudgifter)
- Faste udgifter til kontorleje, streaming-udstyr og internet *(samt varelagerforsikring — husleje og gebyrer er blandt de største udgifter)*
- Platform- og transaktionsgebyrer (Shopify, betalingsgateways, IEX, `e-conomic` — *uddybning: `e-conomic` er steget fra ca. 300 kr./md. til ca. 2.000 kr./md. pga. mange ordrer/transaktioner; dertil kommer revisor*)
- Udgifter til eksterne udviklere
- Manuelt tidsforbrug og dobbelttjek på kortregistrering og lagerhåndtering (~20 min. efter stream + løbende manuel verifikation — *AS-IS flaskehals*)
- *(Uddybning til AI-kontekst: Ingen lønudgifter til ejere pga. hobbyprojekt; intet abonnement på kortgenkendelses-app, da ~400 kr./md. blev afvist som for dyrt.)*

### To-Be
- Bemærk til rapport: ingen ændring af prisen til vedligeholdelse af eget system.

### LEAP
- Udviklings- og driftsomkostninger til bytte-, *store credit*- og opkøbsmodul samt evt. betalt adgang til pris-API (Cardmarket / PriceCharting)
- Compliance-, betalings- og administrationsomkostninger ved opkøb/videresalg af brugte kort, kommission og *store credit*

---

## Opsummering af faseovergange (AI-kontekst)

| Fase | Fokus | Central forandring |
| :--- | :--- | :--- |
| **As-Is** | Hobbydrevet live *Rip N Ship* + manuelt kortlager | Stærkt community med 2 værter og stort udvalg, men intet digitalt lager — kunder mangler overblik, og ejerne bruger tid på manuel dobbelttjek og sortering (~20 min. efter stream). |
| **To-Be (MVP)** | Lokalt Docker-hostet kortlager, REST API, OBS-kompatibilitet & kundeportefølje | Fjerner den manuelle flaskehals uden løbende cloud- eller SaaS-abonnementer (kører lokalt i Docker på egen/server-PC), giver kunder selvbetjent porteføljeoverblik (*Gain Creator*) og forbereder datamodellen til fremtidig byttefunktion og *store credit*. |
| **LEAP** | Intern bytte-/auktionsplatform + opkøb mod *store credit* & videresalg | Gør det muligt for kunder at bytte kort uden ejernes fysiske indblanding, fastholder omsætning via *store credit* og skaber ny indtægtsstrøm gennem videresalg af opkøbte kort baseret på live pris-API (Cardmarket / PriceCharting). |

## Vigtige rammevilkår & beslutninger (AI-kontekst)
- **Lokal Docker-drift (ingen cloud-PaaS i MVP):** I To-Be/MVP bygges **ikke** et cloud-hostet PaaS-system; løsningen kører **lokalt i Docker** på egen computer eller lokal server-computer.
- **Forberedt til LEAP-byttefunktion og *store credit*:** Systemets datamodel og arkitektur skal i MVP forberedes til at understøtte en fremtidig **byttefunktion** (så kunder kan bytte kort internt uden ejernes fysiske tid og indflydelse) samt opkøb mod *store credit* og videresalg.
- **Ingen salgs-/KPI-dashboard:** Ejerne ønsker *ikke* et KPI- eller salgsdashboard — driften skal forblive hyggelig og uden tal-stress.
- **Eneste hårde tekniske krav fra ejerne:** Et nyt system skal kunne **arbejde sammen med OBS**.
- **GDPR-konvention:** Fysiske poser/mærkning (og synlige overlays) må kun bruge **fornavn + forbogstav** (plus Twitch-brugernavn og ordrenummer).
- **Make-or-buy på kortgenkendelse:** Betalt kortgenkendelse (~400 kr./md.) er eksplicit afvist som for dyrt; kortgenkendelse udforskes som et **lokalt værktøj**, man udvikler selv.
- **Bevidst vækstloft:** Streamer 2–3 gange/uge (1–2 timer, stor dag ~17 pakker) og ønsker ikke at skalere volumen kraftigt.
- **MVP-grænse:** Eksamensgruppen leverer en velfungerende MVP (kortlager + kundeportefølje), som PackMedOs' eksterne udvikler efterfølgende kan koble på resten af deres setup.

---

## Skåret ind til benet (Forenklet version til underviser)

> *1:1-kopi af det nedskalerede FigJam-board **Skåret ind til benet** (33 sticky notes — halveret i ord og antal noter). Den fulde kontekstversion (**Post Expert interview og Morten noter**) står uændret ovenfor.*

### 1. Customer Segments (Kundesegmenter)
- **As-Is:** Danske Pokémon TCG-samlere & faste community-købere
- **As-Is:** Twitch-seere der søger live-underholdning og fællesskab
- **LEAP:** Samlere der vil bytte, sælge mod store credit eller købe enkeltkort (LEAP)

### 2. Value Propositions (Værditilbud)
- **As-Is:** Bredt dansk udvalg af Pokémon-pakker & sikker forsendelse
- **As-Is:** Underholdende live-åbning, socialt fællesskab & "Saml til bunke"
- **To-Be:** Digitalt overblik over opbevarede kort (kundeportefølje)
- **To-Be:** Hurtig, fejlfri kortregistrering efter åbning
- **LEAP:** Intern bytte-/auktionsplatform & opkøb mod store credit (LEAP)

### 3. Channels (Kanaler)
- **As-Is:** Webshop (`packmedos.dk`), Twitch.tv & fragt (DAO/GLS/PostNord)
- **As-Is:** Discord, Instagram, YouTube & fysiske shows
- **To-Be:** Online kundeportefølje på hjemmesiden (REST API)

### 4. Customer Relationships (Kunderelationer)
- **As-Is:** Direkte Twitch-dialog, Discord-community & tillidsbaseret opbevaring
- **To-Be:** Selvbetjent digital portefølje med eget lageroverblik
- **LEAP:** Trænerprofil med store credit & indløsning af kort (LEAP)

### 5. Revenue Streams (Indtægtsstrømme)
- **As-Is:** Salg af Pokémon-pakker & samleprodukter (premium-pris) + fragt
- **To-Be:** Øget genkøb og kundeloyalitet via digital portefølje (indirekte)
- **LEAP:** Bytte-/auktionsgebyr, store credit-fastholdelse & videresalg af kort (LEAP)

### 6. Key Resources (Nøgleressourcer)
- **As-Is:** 2 hobbyejere (Jonas & Lars), community & kontor/stream-setup
- **As-Is:** Bredt fysisk varelager & webshop (`packmedos.dk` / Shopify)
- **To-Be:** Digitalt kortlagersystem, DB, REST API, OBS & kortscanner
- **LEAP:** Brugerkonti, store credit-saldo & bytte-/prissætningsmodul (LEAP)

### 7. Key Activities (Nøgleaktiviteter)
- **As-Is:** Twitch Rip N Ship-streams (2–3x/uge) & indkøb
- **As-Is:** Manuel sortering, opbevaring, pakning & kundesupport
- **To-Be:** Digital kortregistrering & drift af lagersystem
- **LEAP:** Drift/moderation af bytte, auktion & store credit (LEAP)

### 8. Key Partnerships (Nøglepartnere)
- **As-Is:** Leverandører af pakker, Shopify & betalingsudbydere
- **As-Is:** Twitch, Instagram, Discord, fragt (DAO/GLS) & `e-conomic`
- **To-Be:** Pokémon TCG API til kortdata
- **LEAP:** Live pris-API (Cardmarket/PriceCharting) & revisor (LEAP)

### 9. Cost Structure (Omkostningsstruktur)
- **As-Is:** Varekøb (pakker, emballage, fragt), husleje, gear & ekstern udvikler
- **As-Is:** Platform-/transaktionsgebyrer (Shopify, `e-conomic`, IEX)
- **As-Is:** Manuelt tidsforbrug på kortregistrering & lager (~20 min/stream)
- **LEAP:** Udvikling, drift, pris-API & compliance for bytte/store credit (LEAP)

---

## Litteraturliste
- Osterwalder, A. & Pigneur, Y. (2010) *Business Model Generation: A Handbook for Visionaries, Game Changers, and Challengers*. Hoboken, NJ: John Wiley & Sons.
