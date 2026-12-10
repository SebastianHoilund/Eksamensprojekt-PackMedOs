
# **’Styr på bunken’**

## *Et digitalt kortlager, der giver overblik og tryghed*

## **En Rapport af ROSE:** Elliot Theodor Lyhne Christensen, Oscar Bertram Merino Andersen, Rosalina Hoff Kjærgaard, Sebastian Høilund

## **Hold:** ITA-E25A

## **Afleveringsdato:** 16.12.2026

## **Link til Github:** [https://github.com/SebastianHoilund/Eksamensprojekt-PackMedOs](https://github.com/SebastianHoilund/Eksamensprojekt-PackMedOs)

## 1. Indledning

PackMedOs er en lille dansk virksomhed, der sælger Pokémon-kortpakker efter konceptet "rip and ship". Kunden køber en pakke i webshoppen, og pakken bliver åbnet live på Twitch, mens kunden kigger med i chatten. Kortene kan derefter sendes hjem med det samme, eller de kan blive liggende gratis hos PackMedOs, så kunden kan samle dem til én forsendelse senere. Det kalder de "saml til bunke". For kunden handler det lige så meget om spændingen ved åbningen og fællesskabet på streamen som om selve kortene.

Virksomheden består af de to stiftere, Jonas og Lars, som selv står for alle processer. Jonas tager sig af sociale medier, content og streamen, mens Lars står for indkøb, regnskab og lager. PackMedOs drives som et hobbyprojekt, og ejerne har ikke et stærkt ønske om at vokse. Det skal først og fremmest være hyggeligt.

Vores motivation for casen er, at PackMedOs er på et tidligt digitalt stadie. Salget kører digitalt via Shopify, men alt, hvad der sker med kortene efter åbningen, foregår i hånden. Det betyder, at vi som studerende kan få en reel indflydelse på, hvordan virksomheden arbejder. Det er sjældent muligt i en større virksomhed, hvor systemerne allerede er på plads.

Eksamensopgaven handler om, hvordan en mindre virksomhed kan blive mere datadrevet og effektiv gennem interne digitale løsninger. PackMedOs er et godt eksempel: De digitale systemer udadtil fungerer fint, mens alt efter åbningen af pakkerne foregår manuelt og hviler på ejernes dobbelttjek.

At blive mere datadrevet betyder i denne case noget andet end i en større virksomhed. Ejerne har bevidst fravalgt dashboards og nøgletal, fordi de ikke vil stresse over tallene. For PackMedOs handler det i stedet om, at beslutninger i hverdagen bygger på registrerede data frem for hukommelse. Hvilken pose skal findes, hvem ejer et kort, og hvad har ligget længe på lager? Når de oplysninger findes ét sted, kan ejerne stole på systemet i stedet for at tjekke det hele selv. Effektiviteten handler derfor mindre om tid end om at fjerne unødvendige manuelle trin og give overblik og ro i maven.

Samlet viser opgaven, hvordan en lille virksomhed kan tage et realistisk skridt op ad den digitale trappe, uden at det går ud over det, der gør den særlig: hyggen og fællesskabet på streamen.

## 2. Problemformulering, målgrupper og afgrænsning

### Problemfelt

PackMedOs solgte Pokémon-kortpakker via deres Shopify-webshop og åbnede dem live på Twitch. De fleste kunder valgte at lade kortene ligge hos PackMedOs, indtil de købte fragt. Salget og ordrekøen var digitale. Ordrerne kom ind via Shopify og blev automatisk vist på streamen gennem et køsystem. Men så snart pakken var åbnet, fandtes der ingen data om kortene. Kortene blev lagt i en pose, som blev mærket i hånden med kundens navn, Twitch-navn og ordrenummer, og poserne blev lagt i kundekasser på en Billy-reol, sorteret efter alfabetet.

Det svarede til en garderobe uden garderobenumre. Jakkerne blev hængt pænt op, men det eneste, der fortalte, hvis jakke var hvis, var garderobepersonalets hukommelse og en seddel i lommen. Det fungerede, så længe der var styr på det, men ingen vidste præcis, hvor mange jakker der hang, eller hvem der ejede dem.

Ejerne havde aldrig oplevet en fejl, men trygheden hvilede på, at de dobbelttjekkede kortene, nogle gange op til ti gange (Ekspertinterview, 2026). De vidste hverken, hvor mange kort eller kunder de havde på lager, og de skulle selv huske at minde kunderne om at få kortene sendt. Problemet var altså ikke, at arbejdet tog lang tid, for det tog kun ca. 20 minutter efter hver stream. Problemet var manglende overblik og en tryghed, der afhang af manuel kontrol. Samtidig gjorde manglen på data det umuligt at tilbyde det, ejerne selv ønskede på sigt: at kunderne kunne opbygge en portefølje på deres side og sælge kort til PackMedOs mod store credit, hvilket også ville gøre det muligt at bytte kort inden for communityet.

### Hovedspørgsmål og underspørgsmål

På den baggrund formulerede vi følgende hovedspørgsmål:

*Hvordan kan PackMedOs gennem et digitalt kortlager, der registrerer de åbnede kort på kunde og ordre under streamen, få overblik over deres lager og reducere manuel mærkning og kontrol – og samtidig skabe grundlag for et fremtidigt byttesystem og opkøb af kort for store credit?*

For at besvare hovedspørgsmålet delte vi det i seks underspørgsmål, der fulgte opgavens tre fagområder:

1. Forretningsdesign: Hvordan så PackMedOs' forretningsmodel og omverden ud, og hvilke strategiske muligheder gav et digitalt kortlager? (omverdensanalyse, SWOT og TOWS, BMC AS-IS og TO-BE, VPC)
2. Forretningsdesign: Hvordan forløb processen fra køb af pakke til opbevaring og forsendelse, og hvor opstod der spild og manglende overblik? (SIPOC, BPMN AS-IS, waste-analyse, digital modenhed)
3. Forretningsdesign: Hvordan kunne en IT-understøttet TO-BE-proces se ud, og hvilke gaps skulle lukkes? (BPMN TO-BE, gap-analyse)
4. Systemudvikling: Hvilke touchpoints og pains oplevede streamerne under registrering af kort og den lageransvarlige i håndteringen af lageret, og hvordan kunne de forbedres? (brugerrejse)
5. Softwarearkitektur og IT-infrastruktur: Hvilke arkitekturbeslutninger, grænseflader og konventioner havde PackMedOs med Shopify, e-conomic, OBS og køsystemet, og hvordan skulle løsningen integreres med dem?
6. Softwarearkitektur og IT-infrastruktur: Hvordan kunne løsningen bygges som en 3-lags applikation med et dokumenteret REST API i Docker, der virker sammen med OBS og er klar til produktion?

Løsningen blev udviklet med GitHub Spec Kit.

### Målgrupper

Løsningen var først og fremmest et internt værktøj med to målgrupper med forskellige behov. Den første var streamerne, Jonas og Lars, som skulle registrere kortene på den rigtige kunde og ordre uden at forstyrre streamen, så systemet skulle være hurtigt og nemt at bruge ved siden af OBS. Den anden var den lageransvarlige, Lars, der efter streamen skulle kunne finde en pose via Inventar ID og se, hvad der lå på lager, og hvad der skulle sendes eller doneres. Jonas fik desuden gavn af overblikket, når han svarede kunder på Discord og i chatten.

Kunderne var en sekundær målgruppe. De så ikke systemet i MVP'en, men backend kunne levere en liste over den enkelte kundes kort, og det var grundlaget for en fremtidig visning, hvor kunden selv kunne se sine kort. Vores validering viste dog, at kunderne kun en sjælden gang spurgte, hvad de havde liggende. Derfor var det ejernes behov, der styrede løsningen.

### Afgrænsning

Vi afgrænsede opgaven på flere punkter. Vi beskæftigede os ikke med moms, regnskab eller udskiftning af Shopify og e-conomic, selvom ejerne selv nævnte brugtmoms som et problem ved første møde. Kortlageret integrerede med de eksisterende systemer i stedet for at ændre dem, og Shopify-integrationen blev simuleret i MVP'en.

Løsningen kørte lokalt i Docker uden cloud-tjenester eller abonnementer. Derfor byggede vi ikke selv kortgenkendelse, men brugte et gratis, lokalt open source-værktøj bag en port/adapter, så det kan skiftes ud senere, og kort kan registreres manuelt, hvis scanneren fejler.

Opkøb af kort for store credit og bytte mellem kunder blev forberedt i datamodellen og backend-logikken og beskrevet i TO-BE og LEAP, men der blev ikke bygget en kundevendt brugerflade, kun en simpel testside (*/shop.html*, se afsnit 6.2). Endelig lavede vi hverken et dashboard eller en Tableau-analyse (begrundelsen står i metodeafsnittet).

## 3. Metodeafsnit

Metoderne følger en rød tråd fra problem til løsning. Interview, observation og desk research giver data til AS-IS-analysen (BMC, omverden, SWOT, SIPOC, BPMN, waste og digital modenhed), som peger på én rodårsag. TOWS, VPC, BMP, BPMN TO-BE og gap-analyse omsætter den til en strategi og en TO-BE-proces. Brugerrejsen oversætter processen til krav, user stories og en domænemodel, som Spec Kit omsætter til arkitektur og kode. Løsningen testes efter V-modellen og valideres med ejerne. Tableau er fravalgt, fordi ejerne ikke ønsker dashboards.

### 3.1 Dataindsamling

Vi har kombineret flere dataindsamlingsmetoder for at skabe et solidt datagrundlag.

#### Ekspertinterview

Ved et semistruktureret ekspertinterview stiller man forberedte, åbne spørgsmål til personer med dybdegående viden om virksomheden og dens arbejdsgange, samtidig med at der er plads til opfølgende spørgsmål. Vi valgte metoden som opstart for at få førstehåndsindsigt i virksomhedens situation og finde ud af, hvilke problemstillinger der skulle arbejdes videre med. Udbyttet er grundlag for vores AS-IS-modeller (BMC, SIPOC, BPMN og den interne del af SWOT). Efter første møde begyndte vi på modellerne og satte nåle i de punkter, vi var i tvivl om, så vi kunne spørge ind til dem ved interviewet. Først derefter kunne vi færdiggøre modellerne.

#### Passiv observation og service safari

Vi beskriver disse metoder i sammenhæng, da vi anvendte dem i forlængelse af hinanden for at validere interviewdataene i praksis. Ved en service safari sætter man sig selv i brugerens sted og afprøver servicen på egen krop for at opdage eventuelle problemer, mens man ved passiv observation indsamler data ved at observere en situation udspille sig uden selv at interagere.

Vi brugte service safari til selv at gennemgå købsflowet og lægge pakker i kurven og passiv observation til at se livestreamen og opleve jargonen mellem chatten og PackMedOs. Hvis vi selv havde chattet med, ville situationen være påvirket af en udefrakommende uden dyb Pokémon-viden, hvilket ikke er repræsentativt. Metoderne giver tilsammen indsigt i touchpoints og pains til brugerrejsen og BPMN AS-IS.

#### Desk research

Ved desk research indsamler og analyserer man eksisterende sekundær data om virksomheden, markedet, konkurrenter og relevante teknologier via nettet. Vi anvender metoden til at afdække de eksterne rammevilkår, som virksomheden opererer i, hvilket leverer direkte input til omverdensanalysen og den eksterne del af SWOT- og TOWS-analysen.

### 3.2 Forretningsdesign og analytics

Til Forretningsdesign og analytics blev vi bedt om at vælge to ud af tre emneområder. Vi fravalgte *3. Forretningsanalyse/Tableau*, fordi ejerne af PackMedOs fortalte os at de slet ikke er interesserede i at se statistikker for deres firma, fordi de ikke vil stresse over tallene, og som de selv forklarede *“streamen skal handle om hygge.”*(Ekspertinterview, 2026) Derved blev et traditionelt dashboard med al mulig data fravalgt. Til gengæld var *1. Forretningsudvikling og innovation* og *2. Forretningsprocesser og optimering* mere relevante, da de lagde sig godt op ad vores problemstilling.

#### Business Model Canvas

BMC er udviklet af Osterwalder og Pigneur (2010). Den består af 9 felter, der beskriver, hvordan en virksomhed skaber, leverer og fastholder værdi, herunder kunder, partnere og leverandører. Den udfyldes først som AS-IS og derefter som TO-BE. Vi brugte den også som byggesten til de interne dele af SWOT.

#### Omverdensanalyse

Omverdensanalysen (Business Model Environment, Osterwalder og Pigneur, 2010) fokuserer på de eksterne kræfter, der kan påvirke virksomheden. Vi brugte den som grundlag for de eksterne felter i SWOT.

#### SWOT og TOWS

SWOT (Andersen et al., 2022) beskriver virksomhedens nuværende situation i fire felter: interne styrker og svagheder samt eksterne muligheder og trusler. Den må kun afspejle situationen, som den er i dag. Vi vurderede punkternes vigtighed med en prioriteringsmatrix og en sandsynlighed/konsekvens-matrix og tog de vigtigste med til TOWS (Weihrich, 1982). TOWS kombinerer styrker og svagheder med muligheder og trusler for at finde strategier til forbedring eller udvidelse og er grundlaget for, hvad vi valgte at bygge.

#### Value Proposition Canvas og Business Model Patterns

Value Proposition Canvas (VPC) (Osterwalder og Pigneur, 2014) kortlægger kundens opgaver (*Jobs*), frustrationer (*Pains*) og ønskede gevinster (*Gains*) og sætter dem op mod virksomhedens *Pain Relievers* og *Gain Creators*. Vi brugte den til at tjekke, at løsningen passer til kundernes behov, og resultatet føres ind i BMC TO-BE. Business Model Patterns (BMP) (Osterwalder et al., 2020) er en samling af kendte måder at opbygge en forretningsmodel på, som vi brugte til at beskrive PackMedOs' mønstre i dag og med løsningen. Begge modeller ligger i bilag.

#### SIPOC, BPMN 2.0 og Waste (Lean)

SIPOC (Suppliers, Inputs, Process, Outputs, Customers) giver et højniveau-overblik over en proces, hvor procestrinene farvekodes efter, om de skaber værdi, er nødvendige eller er spild. BPMN 2.0 (Silver, 2011) modellerer arbejdsgangen i detaljer på tværs af aktører og systemer. Sammen med en Lean-spildanalyse (Modig og Åhlström, 2012) udpeger de ikke-værdiskabende aktiviteter, som danner grundlag for BPMN TO-BE.

#### Digital modenhed og Gap-analyse

Vi vurderede den digitale modenhed ud fra Kræmmergaards generationstrappe (Kræmmergaard, 2021) ved at placere hvert procesområde i en generation. Vurderingen viser kun AS-IS og var input til gap-analysen, der afdækkede spændet til det ønskede digitale niveau (TO-BE), så løsningen passer til virksomhedens størrelse og ressourcer.

### 3.3 Systemudvikling

#### Brugerrejse

En brugerrejse (User Journey) (Thomsen, 2021) kortlægger brugernes oplevelse gennem en proces trin for trin med fokus på kontaktpunkter (Touchpoints), frustrationer (Pains) og kritiske øjeblikke (Moments of Truth).

#### Kravspecifikation (User Stories og MoSCoW)

For at omsætte brugerrejsens indsigter til strukturerede systemkrav opdeler vi kravene i funktionelle krav og ikke-funktionelle kvalitetskrav (fx brugervenlighed, performance og sikkerhed). Kravene formuleres som User Stories set fra brugerens perspektiv med testbare acceptkriterier i "Given, When, Then"-strukturen. Efterfølgende prioriteres kravene med MoSCoW-modellen (Must, Should, Could, Won't have), hvilket giver en skarp afgrænsning af vores Minimum Viable Product (MVP).

#### Domænemodel og UML Klassediagram

En domænemodel viser virksomhedens centrale forretningsbegreber og deres indbyrdes relationer uden tekniske detaljer (Fowler, 2004) og giver en fælles forståelse af forretningsdomænet. Den videreudvikles til et UML-klassediagram og et databaseskema, som styrer kodeimplementeringen.

#### GitHub Spec Kit, V-modellen og Go-live

Til selve udviklingen anvender vi Spec-Driven Development via GitHub Spec Kit (GitHub, 2025), hvor AI-assisteret udvikling styres gennem faste faser (constitution, specify, clarify, plan, tasks, implement og converge). Det sikrer, at kode og dokumentation hele tiden stemmer overens. Kvalitetssikringen følger V-modellen (Valente, 2024), hvor kravene verificeres gennem automatiserede tests (unit-, integrations- og API-tests) og valideres via en brugeraccepttest (UAT) med virksomheden, før vi opstiller en go-live-plan for sikker idriftsættelse.

### 3.4 Softwarearkitektur og IT-infrastruktur

Vi analyserer først PackMedOs' nuværende systemer ud fra decisions, boundaries og conventions. Løsningen bygges som en 3-lags arkitektur med Ports & Adapters, så forretningslogikken er adskilt fra web og database, og eksterne systemer kan skiftes ud. Vi dokumenterer et REST API i OpenAPI, vælger en relationel database begrundet i behovet for ACID-transaktioner og pakker alt i Docker Compose. Sikkerhed håndteres med JWT og rollebaseret adgang, og kvalitetsattributter formuleres som målbare krav. Metoderne bygger på kravene fra brugerrejsen og gap-analysen og realiseres med Spec Kit.

### 3.5 Anvendelse af AI

I vores projekt har vi brugt AI til mange forskellige ting.

Helt generelt brugte vi Claude og Gemini indbygget i Antigravity IDE. I vores repository havde vi en mappe med al undervisningsmateriale, så vores AI kunne danne sig et overblik over indholdet fra vores undervisning. Hver gang vi har lavet en model i Figma har vi brugt AI til at lave en Markdown-fil i en anden mappe i vores repository. Derfor har vores AI kunnet svare velinformeret, når vi har haft spørgsmål løbende.

Vi brugte AI til at tjekke vores modeller, efter vi selv var færdige, og nogle gange til at gøre dem mindre eller tilføje mangler, hvis vi sad fast.

Selve koden er genereret ved hjælp af AI gennem GitHub Spec Kit, mens gruppen har haft ansvaret for krav, arkitekturbeslutninger, verificering og iterationer (uddybes i afsnit 6.1).

Under rapportskrivning har vi brugt AI til at omformulere sætninger og afsnit når vi ikke selv vidste hvad en god formulering kunne være. I den afsluttende del af skriveprocessen bad vi den gennemtjekke, om den røde tråd gav mening, samt for kommateringsfejl og gentagelser.

AI har på intet tidspunkt fået lov til at stå alene. Når den har været brugt har vi holdt den i hånden undervejs og gennemlæst hvad den har lavet af modelændringer og omformuleringer før det er blevet tilføjet i vores projekt.

AI er et stærkt redskab, og vi havde ikke nået en tiendedel af projektet uden den, men det var et aktivt valg fra start, at den ikke var et gruppemedlem og ikke tog beslutninger for os. Ved tvivl skulle den altid spørge os først.

## 4. Nuværende situation (AS-IS)

### 4.1 Forretningsmodel og omverden

**Omverden** For at forstå de kræfter, der påvirker PackMedOs udefra, brugte vi Business Model Environment (Osterwalder og Pigneur, 2010). Den deler omverdenen op i markedskræfter, branchekræfter, nøgletendenser og makroøkonomiske kræfter. Vi lavede det første udkast ud fra mødet d. 19/11 og vores konkurrentanalyse og markerede de punkter, vi ikke var sikre på, som antagelser. Efter interviewet d. 25/11 farvede vi de punkter grønne, der blev bekræftet eller tilføjet.

Markedskræfterne viste, at kunderne først og fremmest er danske Pokémon-samlere, der betaler lidt mere end andre steder, fordi de køber oplevelsen og fællesskabet med. Bulk-kort doneres efter en afstemning i chatten, da 7 ud af 10 kort er under 10 øre værd. Opbevaringen er usynlig for kunden, og ejerne må selv minde kunderne om at få kortene sendt, men de opbevarede kort binder samtidig kunden til PackMedOs.

Branchekræfterne viste et marked med lave barrierer og ca. seks danske konkurrenter, bl.a. Evolution Cards med et "kort-hotel", men ingen tilbyder portefølje eller bytte, og konkurrenterne kopierer PackMedOs' formater, fx pack-pot. Erstatninger er bl.a. Cardmarket, forseglede pakker og udenlandske streamere, og Whatnot kan blive en trussel, hvis platformen åbner for danske sælgere.

Billedgenkendelse og AI bliver billigere, og prisdata kan hentes fra Cardmarket-API'et eller PriceCharting, men ejerne havde fravalgt en færdig kortgenkendelse til ca. 400 kr. om måneden. Brugtmoms giver tung administration, og makroøkonomisk fylder Pokémon 30 år i 2026, mens PackMedOs har fået nye faste udgifter til kontoret.

**BMC AS-IS** Vi brugte Business Model Canvas (Osterwalder og Pigneur, 2010) til at få et samlet billede af, hvordan PackMedOs skaber værdi i dag. Værditilbuddet er et bredt dansk udvalg af Pokémon-pakker og frem for alt oplevelsen: en underholdende live-åbning, et socialt fællesskab og "saml til bunke", hvor kunden kan lade kortene ligge gratis, indtil de vil have dem sendt. Kundesegmentet er danske samlere og faste community-købere samt Twitch-seere, der søger underholdning og fællesskab. Kunderelationen bygger på direkte dialog på Twitch, et aktivt Discord-community og tillid til, at kortene bliver passet på.

Kanalerne er webshoppen, Twitch og fragtfirmaerne, suppleret af Discord, Instagram og fysiske shows. Indtægten kommer stort set kun fra pakker og fragt, da Twitch-subs og donationer bevidst er fravalgt. Nøgleressourcerne er ejerne, communityet, kontoret og varelageret, og nøgleaktiviteterne er streams, indkøb og den manuelle håndtering af kortene, som er modellens svageste del. Omkostningerne er varekøb, husleje, udstyr og platformsgebyrer. Platformsgebyrerne er ifølge ejerne steget fra ca. 300 til ca. 2.000 kr. om måneden.

**SWOT** Ud fra BMC'en og omverdensanalysen lavede vi en SWOT-analyse, som vi derefter prioriterede med en prioriteringsmatrix og en sandsynlighed/konsekvens-matrix. De vigtigste styrker var de to værters dynamiske "ping-pong" og tætte dialog med chatten (S1), den høje kundetillid og gratis opbevaring (S2) og deres egne koncepter som pack-pot og et aktivt Discord (S3). Den klart vigtigste svaghed var, at der ikke findes noget digitalt lager (W2). Kortene ligger i ziplock-poser i en Billy-reol uden registrering. De høje faste udgifter i forhold til virksomhedens størrelse (W3) var også et indsatsområde, mens hovedpine, der begrænser streamtiden (W1), fik lav prioritet, fordi vi ikke kan løse den med IT.

De vigtigste muligheder var den lave differentiering blandt de ca. seks danske konkurrenter (O1), at kunderne allerede bytter uformelt på Discord (O2), og at der findes åbne kort- og pris-API'er (O3). De vigtigste trusler var, at konkurrenterne kopierer koncepterne (T2), priskonkurrence fra fx Bilka og internationale platforme (T3), og at Twitch og skat tager det meste af indtægten fra streaming (T4). Prisudsvingene på kortmarkedet (T1) er alvorlige, men lidt mindre sandsynlige at ramme PackMedOs direkte, fordi de sælger forseglede pakker.

**Hvordan interviewet ændrede vores forståelse** Flere af vores antagelser holdt ikke. Vi troede, at problemet var tidsspild og fejl, men ejerne fortalte, at der aldrig er sket en fejl, og at 20 minutters efterarbejde ikke er meget. Til gengæld dobbelttjekker de kortene op til ti gange af "stolthed og bekymring" og ved ikke, hvor mange kort og kunder de har på lager, så problemet flyttede sig fra tid til overblik og tryghed. Vi antog også, at ordrerne blev skrevet ind manuelt (køsystemet viser dem automatisk i OBS), at kunderne tit spurgte efter deres kort (det sker sjældent), og at bytte var ejernes største ønske (de vil hellere købe kort for store credit, da mange kort er under 10 øre værd). Indsigterne rettede vi ind i BME, BMC og SWOT og i problemformuleringen.

### 4.2 Processer, spild og digital modenhed

**SIPOC**

 Vi lavede en SIPOC over forløbet fra køb til forsendelse (se bilag). Leverandørerne er bl.a. distributører, Shopify, Twitch, OBS, køsystemet og fragtfirmaerne, og processen har 12 trin fra køb over live-åbning og håndmærkning til opbevaring i Billy-reolen og forsendelse, når kunden køber fragt. Output er live-underholdning, kort på lager og forsendelser, men ingen data om selve kortene. SIPOC'en pegede allerede på fire typer spild: dobbelttjekket, den manuelle mærkning, det manglende kortlager og at kunderne ikke kan se deres kort.

**BPMN AS-IS**

 Derefter modellerede vi processen med BPMN 2.0 med swimlanes for kunden, hjemmeside-admin, streameren og lageret i to diagrammer. Den første proces, "Køb af pakke", følger ordren fra køb i Shopify gennem live-åbningen, hvor streameren åbner pakken, sleever hits, mærker posen og dobbelttjekker label og indhold flere gange. Vi markerede to flaskehalse: den manuelle mærkning og dobbelttjek og det manglende digitale kortlager.

Den anden proces, "Senere forsendelse og donation", starter dage eller uger senere, når kunden køber fragt, eller når en kasse har ligget længe. Her skal lageret finde kundens kasse alfabetisk i reolen, tage kortene ud, dobbelttjekke dem igen og pakke dem. Hvis kassen har ligget længe, må ejerne selv huske at spørge kunden, om kortene skal sendes. Bulk-kort bliver lagt til side og doneret efter en afstemning i chatten. Diagrammet viste også, at bytte og salg for store credit ikke findes i dag.

**Spildanalyse** Vi holdt de otte typer spild fra Lean (DOWNTIME) op mod BPMN AS-IS. Det største spild var lager, fordi kortene ligger i kasser uden noget register, og overprocessering, fordi kortene bliver dobbelttjekket op til ti gange. Den manuelle mærkning af poserne var også overprocessering, fordi oplysningerne allerede findes i Shopify. Bevægelse fandt vi, når kasser skal findes i reolen eller trækkes frem til påmindelser. Ventetid ved kunden fandt vi også, men den er en del af konceptet, fordi pakkerne åbnes på faste stream-aftener. Transport var næsten ikke et problem, fordi kontoret er lille.

Konklusionen var, at spildet ikke er stort målt i tid. Det handler i stedet om manglende overblik og ekstra kontrol: Ingen ved, hvad der ligger på lageret, og trygheden afhænger af, at ejerne tjekker alting selv. Det betød, at gevinsten ved en løsning primært ville være overblik og tryghed og ikke tidsbesparelse.

**Digital modenhed**

 Til sidst vurderede vi PackMedOs' digitale modenhed (Kræmmergaard, 2021). Salg og betaling ligger i generation 2, fordi Shopify er integreret med e-conomic. Det samme gælder ordrehåndteringen til streamen, hvor køsystemet automatisk viser ordrerne i OBS. Live-åbningen ligger i generation 1: Streamen er digital, men poserne mærkes i hånden. Det samme gælder data og beslutninger, fordi ejerne følger med i salg og følgere, men bevidst ikke vil styre efter tal.

Alt, hvad der handler om kortene efter åbningen, ligger under generation 1. Registreringen af kort er "slet ikke digital", lageret er en Billy-reol, og kunderne har intet overblik over deres kort. Modenheden er altså skæv. Den del af forretningen, kunderne møder, er digital, mens alt bagved foregår i hånden.

### 4.3 Intern brugerrejse

Vi udarbejdede en brugerrejse (Thomsen, 2021) for Jonas og Lars før, under og efter en stream (se bilag), ud fra ekspertinterviewet og passiv observation af en optaget stream (VOD) på deres Twitch-kanal. Vi vurderede derefter gains, pains og moments of truth i hvert touchpoint.

Starten på streamen med hyggesnak er en klar gain, fordi båndet til seerne er deres største glæde ved arbejdet. Det andet gain er også vores Moment of Truth: at lægge et Hit (et særligt kort) i en beskyttelseslomme (sleeve). Chatten bliver begejstret sammen med streameren, og det er her, streameren mærker, at processen giver mening. Det er vigtigt at bevare kundernes tillid til, at deres gode kort ikke bliver væk hos PackMedOs.

Gains viser, hvad der ikke må ændres, mens pains viser, hvad der bør ændres. Det første pain er, at streameren selv skal huske at minde kunder om kort, der ligger hos PackMedOs og ikke er sendt. Det kræver, at kunden er til stede i chatten, og at streameren manuelt husker, hvem der har hvilke kort, da der ikke findes en database. Alternativt skal streameren før streamen gennemgå datoerne på poserne i kasserne. Det er allerede irriterende og bliver værre, hvis virksomheden vokser. Det andet pain skyldes også manglen på digitalt overblik. Kunderne skal selv holde styr på, hvilke kort de har liggende, så en kunde, der har glemt det, spørger i chatten, og streameren må pause udpakningen eller hyggesnakken for at finde kassen frem. Her kan løsningen forbedre processen, fordi medarbejderen kan se, hvilke kort der ligger på lager.

Flere touchpoints er neutrale, hvor vi sigter mod at gøre dem til gains, fjerne det overflødige eller holde dem neutrale – fx arbejdet efter streamen med at lægge poser i kasser. Det må ikke blive en pain på grund af vores system og skal være omtrent lige så simpelt som i dag.

### 4.4 Nuværende IT-arkitektur (AS-IS)

PackMedOs' systemlandskab bestod af Shopify som det primære system, koblet til e-conomic via IEX, OBS til streamen på Twitch og køsystemet shaft, som en ven havde lavet. Vi analyserede det ud fra decisions (hvilke beslutninger der var truffet), boundaries (hvor grænserne gik) og conventions (faste regler og navngivning).

**Sådan afdækkede vi det** Vi fik det første billede af systemerne ved mødet d. 19/11, og til interviewet d. 25/11 havde vi et tema om systemer og integrationer: hvilke systemer de brugte, hvordan de hang sammen, hvem der havde sat dem op, om de havde faste regler for fx ordrenumre og posemærkning, og hvad deres eksterne udviklere var i gang med, så vi ikke byggede det samme. Svarene verificerede vi med service safari på købsflowet og passiv observation af, hvordan ordrerne dukkede op som overlay i OBS. Mindre spørgsmål stillede vi bagefter i Discord-kanalen Q&A.

**Beslutninger** Ejerne havde valgt standardsystemer, der kunne sættes op uden egne udviklere. Shopify stod for webshop, betaling og fragt, og e-conomic stod for regnskabet. Køsystemet var bygget af en ven, fordi de ville have ordrerne vist automatisk på streamen. Ejerne havde også truffet beslutninger om, hvad de ikke ville have. De havde fravalgt en færdig kortgenkendelse, fordi den var for dyr i forhold til omsætningen, og de ønskede bevidst ikke et dashboard. Et sted havde systemet presset dem til en nødløsning: Fordi brugtmoms og almindelig moms skal behandles forskelligt, var samme vare oprettet som to forskellige produkter i Shopify. Det var en løsning, ejerne selv var utilfredse med, men den lå uden for vores opgave.

**Grænser** Shopify ejede ordrer, kunder og betaling, og alle ordrer startede der. e-conomic ejede regnskabet og fik ordrer, produkter og kunder automatisk fra Shopify gennem IEX. Køsystemet shaft hentede ordrerne fra Shopify og viste dem som overlay i OBS, indtil ordren var klargjort, og OBS og Twitch ejede selve streamen. Data flød altså i én retning fra Shopify, uden at nogen skulle taste dem ind.

Det vigtigste fund var, hvor den digitale kæde holdt op. Så snart en pakke var åbnet, var der intet system, der ejede data om kortene. Hvem der ejede hvilket kort, hvilken pose det lå i, og om det var sendt eller doneret, fandtes kun på poserne og i ejernes hukommelse. Det var præcis der, vores løsning skulle ind. Ligesom shaft skulle kortlageret hente ordrer fra Shopify, men selv eje kort, poser og ejerskab, uden at overtage noget fra de systemer, der allerede virkede.

**Konventioner** Shopify-ordrenummeret koblede en pose til en ordre, posen blev mærket med fornavn og forbogstav, Twitch-navn og ordrenummer, og hver kunde havde sin egen kasse i Billy-reolen sorteret efter alfabetet. Af hensyn til GDPR viste de kun fornavn og forbogstav på streamen. Ordrenummeret blev derfor kortlagerets reference til Shopify, og dataminimeringen blev et krav til løsningen.

**Beslutninger, vi måtte rette os efter** Analysen gav os en række rammer, som vores løsning skulle respektere. De eksisterende systemer måtte ikke ændres, kun integreres med. Ejernes eneste krav var, at løsningen skulle virke sammen med OBS, så den skulle kunne bruges i et browservindue ved siden af streamen. Fordi de faste udgifter allerede var steget, skulle løsningen køre lokalt uden nye abonnementer. Det var også derfor, vi valgte et gratis open source-værktøj til kortgenkendelse frem for den betalte løsning. Vi fik ikke adgang til PackMedOs' rigtige Shopify, så vi simulerede Shopify-API'et med samme struktur, så den rigtige Shopify kan kobles på senere. Endelig holdt vi os væk fra det arbejde, deres eksterne udviklere var i gang med.

### 4.5 Tværfaglig delkonklusion (AS-IS)

Analysen pegede på de samme flaskehalse fra fire vinkler. Forretningsmæssigt var den gratis opbevaring en styrke, men usynlig for kunden, og det manglende digitale lager (W2) var den vigtigste svaghed, som også spærrede for opkøb for store credit. Procesmæssigt lå spildet i håndmærkning, dobbelttjek og at finde kasser, og modenheden var skæv. Brugerne manglede overblik over, hvad der lå på lager, og teknisk ejede intet system data om kortene, mens en ny løsning skulle virke sammen med OBS uden at ændre de eksisterende systemer.

Alle flaskehalsene førte tilbage til én rodårsag: Ejerskabet af kortene var bundet til den fysiske placering i stedet for at være registreret som data. Det er udgangspunktet for TO-BE-løsningen i næste kapitel.

## 5. Fremtidig løsning (TO-BE)

### 5.1 Strategisk retning og fremtidig forretningsmodel

Her beskriver vi, hvordan TOWS, VPC, Business Model Patterns og BMC TO-BE gav en strategisk retning og en fremtidig forretningsmodel.

#### Fra SWOT til strategi

Kun de højest prioriterede SWOT-punkter kom med videre til TOWS, og for at holde strategierne skarpe parrede vi altid ét internt forhold med ét eksternt.

De to WO-strategier pegede direkte på vores MVP. Den første parrede det manglende digitale lager (W2) med efterspørgslen på bytte blandt samlerne (O2), så et internt kortlager med REST API gav overblik og grundlag for kundeportefølje og bytte. Den anden parrede de høje faste udgifter (W3) med åbne kort- og pris-API'er (O3), så PackMedOs slap for ca. 400 kr. om måneden til en færdig kort-app ved i stedet at bruge gratis, eksterne API'er.

Den ene SO-strategi brugte værternes dynamik og tætte dialog med chatten (S1) til at skille sig ud fra de ca. seks danske konkurrenter, der ofte streamer alene og har mere fokus på salg (O1). Den anden pegede længere frem: Fordi kortene allerede lå hos PackMedOs med høj kundetillid (S2), kunne de på sigt købe kort mod store credit og holde efterspørgslen på salg og bytte (O2) i egen webshop. Den strategi placerede vi i LEAP.

ST-strategierne beskyttede mod konkurrencen. Gratis opbevaring med en digital portefølje (S2) gjorde det sværere for kunderne at skifte til billigere pakker i Bilka eller på Cardmarket (T3) og blev udgangspunktet for mønstret Gravity Creators. Konkurrenterne kunne kopiere hjemmesiden og koncepterne (T2), men ikke kemien mellem Jonas og Lars (S1). Fordi Twitch og skat tager hovedparten af subs (T4), blev Twitch-pengene brugt på giveaways til communityet (S3), og selve salget blev flyttet til webshoppen. Endelig viste WT-strategien, at et internt kortlager (W2) gav et forspring, der var svært at kopiere (T2), fordi konkurrenterne kunne efterligne alt på streamen, men ikke systemet bag.

Tilsammen pegede strategierne på det samme: et internt digitalt kortlager uden dyre licenser, som giver ejerne overblik i dag og lægger fundamentet for kundeportefølje, bytte og store credit i fremtiden.

#### Kundernes perspektiv

Med Value Proposition Canvas (se bilag) undersøgte vi, om løsningen passede til det, kunderne gik op i. De vigtigste jobs var at opleve spændingen ved en live-åbning, at være en del af et dansk Pokémon-community og at spare fragt ved at samle kortene til bunke, og de vigtigste pains var manglende overblik over egne kort og risikoen for forvekslede eller glemte kort ved manuel håndtering. Valideringen ved interviewet nuancerede billedet: Kunderne gik først og fremmest op i communityet og live-oplevelsen og spurgte kun sjældent, hvad de havde liggende. Løsningen ændrer derfor ikke værditilbuddet, men styrker leveringen af det, og kundeporteføljen og muligheden for bytte og store credit er placeret som fremtidige gain creators.

#### Business Model Patterns

Med Business Model Patterns (se bilag) undersøgte vi, hvordan løsningen ændrede forretningsmodellen og ikke kun processerne. PackMedOs brugte delvist mønstret Gravity Creators: Den gratis opbevaring lader kunderne vente med at købe fragt, men lock-in'et er begrænset, fordi kunden selv skal holde styr på, hvad der ligger hos PackMedOs. Når kortene registreres digitalt, kan kunden på sigt se en portefølje over sine kort og senere bytte eller sælge dem for store credit, og det giver en stærkere og mere varig fastholdelse (S2 og T3). Mønstret Activity Differentiators styrkes, fordi digital registrering fjerner det manuelle dobbelttjek (W2 og O2), og Cost Differentiators (Technologists) kommer til, fordi løsningen kører lokalt i Docker med gratis værktøjer og åbne API'er i stedet for dyre abonnementer (W3 og O3).

#### Den fremtidige forretningsmodel

Resultaterne fra TOWS, VPC og BMP blev samlet i BMC TO-BE. Vi skelnede mellem TO-BE, som er det, vores løsning gør muligt, og LEAP, som er et større spring, virksomheden kan tage senere.

I TO-BE kom der nye elementer i flere af byggeklodserne. Under nøgleaktiviteter kom digital kortregistrering og drift af lagersystemet, og under nøgleressourcer kom selve kortlageret med database, REST API og kortscanner. Pokémon TCG API (Cardmarket-priser) blev en ny nøglepartner til kortdata. I værditilbuddet tilføjede vi hurtig kortregistrering efter åbningen og et digitalt overblik over de opbevarede kort. Under kunderelationer og kanaler beskrev vi en kundeportefølje på hjemmesiden, som bygger på data fra kortlageret. Indtægten ændrede sig ikke direkte, men vi forventede, at overblikket over tid ville give flere genkøb og større loyalitet.

LEAP-perspektivet byggede på de idéer, ejerne selv kom med ved første møde: bytte mellem kunder mod et gebyr, auktion og opkøb af kort for store credit. Det kræver bl.a. brugerkonti, en saldo for store credit, prisopslag i realtid og et nyt kundesegment af samlere, der vil bytte og sælge. Til gengæld kan det give nye indtægter fra gebyrer og videresalg. Fordi ejerskabet allerede bliver registreret på kortene i vores løsning, er et bytte blot en ændring i data. Kortet bliver liggende i samme pose. Vores MVP er derfor ikke kun en løsning på dagens problem, men også det fundament, som LEAP-scenariet kan bygges på.

### 5.2 Optimerede processer og gap-analyse

Gap-analysen sammenligner AS-IS, som den er kortlagt i SIPOC, BPMN, waste-analysen og digital modenhed, med TO-BE i syv områder. Datagappet (A) er, at kortene ikke registreres, og posen mærkes i hånden, selvom oplysningerne findes i Shopify; i TO-BE hentes ordren automatisk, og posen får et Inventar ID. Kontrolgappet (B) er de gentagne dobbelttjek, som erstattes af systemets bekræftelse. Overbliksgappet (C) er, at ejerskabet er bundet til den fysiske kasse; det lukkes ved at registrere ejerskab på det enkelte kort. Procesgappet (D) er, at kassen findes manuelt uden sporbarhed; i TO-BE findes posen via Inventar ID, og status opdateres til sendt eller doneret. Synlighedsgappet (E) er, at kunderne ikke kan se deres kort, og lukkes med et API. Kapabilitetsgappet (F) er, at bytte og store credit ikke er mulige uden digitalt ejerskab, og integrationsgappet (G) er, at kortdata ikke har nogen ejer, så kortlageret bliver Source of Truth for kort og ejerskab uden at ændre køsystemet.

Gapsene er både tekniske og organisatoriske. De tekniske gaps (A, E, F og G) handler om manglende data og integration, mens de organisatoriske (B, C og D) handler om arbejdsgange, der i dag hviler på hukommelse og gentagen kontrol. Alle gaps peger dog tilbage på samme rodårsag: der findes intet digitalt register over kortene, og ejerskabet er bundet til den fysiske placering. MVP'en lukker derfor gap A–E og G med ét kortlager baseret på poser og logisk ejerskab, og gap F lukkes med forretningslogik og API til bytte og opkøb for store credit.

BPMN 2.0 TO-BE består af to processer (se figur X og Y). Den første, Køb af pakke, er en kopi af AS-IS-modellen, hvor nye og ændrede elementer er markeret med grønt. Ordre og kunde oprettes automatisk i kortlageret fra Shopify, så data findes, før streamen starter. Den håndskrevne mærkning erstattes af en label med Inventar ID, og hvert kort registreres på posen under streamen og klassificeres automatisk som hit eller bulk ud fra en konfigurerbar grænse på 10 kr. Systemets bekræftelse erstatter de gentagne dobbelttjek, som waste-analysen udpegede som det største spild. Til sidst lægges posen i den nyeste åbne kasse efter Inventar ID i stedet for at blive sorteret alfabetisk efter kunde, og placeringen registreres ikke, fordi kassen kan udledes af det fortløbende nummer. Køsystemet, OBS-overlayet, live-åbningen og fragtkøbet er uændrede, da de virker i dag.

Den anden proces, Ændring af ejerskab, er ny og starter dage eller uger efter streamen med kundens anmodning. En gateway afgør, om kortene skal forlade lageret. Ved bytte eller salg for store credit opdateres kun ejerskabet i systemet, uden fysisk håndtering. Ved forsendelse eller donation dannes en plukliste grupperet efter Inventar ID, kun de relevante kort udtages, og en tom pose markeres automatisk EMPTY. Samlet løfter TO-BE registrering, lager og kundeoverblik fra generation 1 til 2–3.

### 5.3 Kravspecifikation og domænemodellering

Kravene er udledt af gap-analysen, BPMN TO-BE, waste-analysen og ekspertinterviewet, og hvert funktionelt krav er koblet til det gap, det lukker, så der er sporbarhed fra forretningsproblem til krav og kode. Kravlisten (se bilag) har elleve funktionelle krav (FR-02–FR-13), der dækker ordrehentning, poser med Inventar ID, registrering med kortgenkendelse og manuel fallback, søgning, lageroverblik, forsendelse og donation samt portefølje, bytte og store credit. De otte ikke-funktionelle krav (NFR-01–NFR-08) samler sig om tre kvalitetsattributter, som uddybes i afsnit 5.4.

Kravene er omsat til tolv user stories (US-01–US-12, se bilag), hver med to Given–When–Then-scenarier: en happy path og et fejltilfælde. I US-03 oprettes kortet med status IN\_VAULT, når API'et modtager kortets universelle ID til en valgt aktiv pose, mens fejltilfældet sikrer, at intet kort oprettes uden aktiv pose. Med MoSCoW er ti stories Must (US-01–US-09 og US-12) og udgør MVP'en. Donation, kundeportefølje (US-10) og bytte og store credit (US-11) er Should, og Won't omfatter OBS-overlay med trukne kort, automatisk ordrevalg fra køsystemet samt dashboards og KPI'er.

Domænemodellen (se figur X) beskriver forretningens begreber i brugernes eget sprog uden datatyper: Kunde, Ordre, Pose, Fysisk Kort, Korttype, Ejerskabshændelse, Forsendelse og Plukkelinje. Bruger er generaliseret til Kunde, Medarbejder og Systemkonto, så både kunder og virksomhedens systemkonti kan eje kort. Modellen fastlægger tre centrale forretningsregler. Ejerskabet ligger på det fysiske kort og ikke på posen, så én pose kan have flere ejere. Markedsprisen ligger på korttypen og ikke på det enkelte kort. Og posen har ingen placering, fordi det fortløbende Inventar ID bestemmer kassen. Plukkelinje er modelleret som associationsklasse mellem Forsendelse og Fysisk Kort, fordi plukketidspunktet hører til koblingen og hverken til forsendelsen eller kortet alene.

Klassediagrammet (se bilag) oversætter domænemodellen til software. Det bevidste designvalg er, at generaliseringen af Bruger er fladet ud til én users-tabel med en role-kolonne (single table inheritance). Datamodellen er designet, så bytte og opkøb for store credit kan tilføjes uden større ændringer: Ejerskabet ligger i current\_owner\_id på det enkelte kort, så et bytte blot er et ejerskifte, systemkontiene SYSTEM\_COMPANY og SYSTEM\_DONATION sikrer, at et kort aldrig står uden ejer, statussen LOCKED\_IN\_TRADE understøtter bytte i to trin, og ejerskabsloggen har allerede hændelsestyperne TRADE og BUYBACK. Det holdt i praksis, da vi byggede bytte og opkøb.

### 5.4 Målarkitektur og kvalitetsattributter

#### Kvalitetsattributter

Ud fra de ikke-funktionelle krav har vi prioriteret tre kvalitetsattributter, mens skalerbarhed er fravalgt, da en stor dag er 17 pakker, og ejerne ikke ønsker at vokse. Den første er brugbarhed og performance under stream. En sætlås fortæller på forhånd systemet, hvilket sæt pakken tilhører, og en pris-cache på 30 minutter minimerer eksterne API-kald. Det målbare krav er en svartid under 2 sekunder (mål under 500 ms lokalt) og 0 % fejlregistreringer på tværs af sæt.

Den anden er fejltolerance (graceful degradation), så streamen kan fortsætte, hvis scanneren eller pris-API'et fejler. Er systemet ikke sikkert på kortet (fx ved uskarpe billeder), gemmes det ikke, og streameren registrerer det manuelt fra det aktive sæt. Svarer pris-API'et ikke inden for 2,5 sekunder, bruges den cachede værdi eller manuel hit-markering. Målene er maks. 2,5 sekunders timeout, 0 falske registreringer fra uskarpe billeder og at 100 % af kortene kan registreres manuelt.

Den tredje kvalitetsattribut er dataintegritet (ACID) og sikkerhed (RBAC), som både skaber tryghed i den daglige drift og udgør fundamentet for fremtidige LEAP-funktioner som bytte og store credit. Der må ikke opstå halve opdateringer ved ejerskifte, og brugere må ikke kunne tilgå funktioner eller kort, de ikke har rettigheder til (uddybes i afsnit 6.3 og 6.5). De målbare krav er derfor 100 % konsistens mellem card\_items, store\_credit og ownership\_logs samt 0 uautoriserede handlinger eller lækkede fremmede kort.

#### 3-lagsarkitektur

Vi har opbygget backenden i en 3-lags arkitektur (Python/FastAPI). Udover at opgavebeskrivelsen lægger op til netop denne arkitektur, er den et stærkt valg her, fordi den giver en klar ansvarsfordeling, gør forretningslogikken nem at teste og er enkel at drifte lokalt i Docker.

I koden (backend/src/vault/) er lagene opdelt således:

- Præsentationslaget (presentation/): Håndterer kun HTTP i form af FastAPI-routes, Pydantic-validering af input/output og JWT/RBAC-tjek.
- Forretningslaget (application/ og domain/): Det midterste lag er delt i to mapper: application/ styrer arbejdsgange og transaktioner, mens domain/ rummer modeller, forretningsregler (fx hit/bulk-grænse og GDPR-navneregler) og porte i ren Python uden afhængigheder til web-framework eller database.
- Persistenslaget (persistence/): Håndterer SQL-forespørgsler til PostgreSQL samt eksterne API-kald.

Lagene må ikke springe hinanden over, og afhængighederne peger kun nedad – presentation/ og persistence/ taler altså aldrig direkte sammen. Det gør forretningsreglerne nemme at unit-teste isoleret, og en automatisk import-test i pytest verificerer løbende, at laggrænserne overholdes.

#### Ports & Adapters

Som fastlagt i afsnit 4.4 må vi ikke ændre PackMedOs' eksisterende systemer. Alle eksterne integrationer er derfor isoleret bag grænseflader (porte) i domain/ports.py med tilhørende adaptere i persistence/adapters/ (ShopifyHttpAdapter til ordrer og PokemonTcgPricingAdapter til kortpriser). Kortscanneren (scanner\_adapter/) kører som en selvstændig lokal klientproces, der kun taler med backenden via REST API, hvilket isolerer både kameraadgang og AGPL-3.0-licensen. Hvis PackMedOs senere skifter til rigtig Shopify, et andet pris-API eller en ny scanner, skal kun den enkelte adapter eller klient ændres – domain/ og application/ forbliver helt uberørte.

#### Arkitekturdiagram

Figur X viser systemets samlede komponenter og kommunikationsveje. Et konkret kald – registrering af et kort under stream via POST /api/v1/stream/cards – forløber sådan her:

- **Klient (browser-UI eller scanner\_adapter):** Sender kort-ID og Bearer JWT til backenden.
- **presentation/:** Validerer JWT (401), tjekker ADMIN-rolle (403) og input via Pydantic (422).
- **application/ & domain/:** Tjekker aktiv pose og sætlås (409 ved forkert sæt), henter pris fra 30-min. cache (eller CardPricingPort med 2,5 s timeout/fallback) og afgør deterministisk, om kortet er et *Hit* eller *Bulk*.
- **persistence/ (PostgreSQL):** Låser aktiv pose i én ACID-transaktion, gemmer kortet i card\_items (IN\_VAULT) og skriver INIT i ownership\_logs.
- **Svar tilbage (presentation/):** Returnerer 201 Created med det gemte kort og hit-status til brugeren.

Figur

### 5.5 Tværfaglig delkonklusion (TO-BE)

Forretningsmæssigt styrker et digitalt kortlager mønstret Gravity Creators uden at ændre det, kunderne betaler for, og BPMN TO-BE erstatter håndmærkning og gentagne dobbelttjek med registrering på Inventar ID. Gap-analysen viser, at MVP'en lukker gap A–E og G. Set fra brugerne får streamerne en hurtig registrering ved siden af OBS, og lageret kan finde poser uden at lede i kasserne. Teknisk bygger kravene på en 3-lags arkitektur med Ports & Adapters, hvor kortlageret ejer kort og ejerskab, og Shopify er uberørt. Det er udgangspunktet for realiseringen i kapitel 6.

---

## 6. Realisering med SDD

### 6.1 Udvikling m. GitHub Spec Kit, prompts og AI-ejerskab

Til at bygge systemet ud fra kravene og målarkitekturen (afsnit 5) brugte vi GitHub Spec Kit. Først samlede vi eksamensopgaven, materialet fra alle tre fag og markdown-kopier af modeller, kravliste og user stories i vores repository, så gruppen og AI-agenterne havde samme source of truth.

Vi arbejdede igennem Spec-Kits faste faser fra constitution til *tasks* før vi begyndte at implementere kode. I constitution-fasen skrev vi ni faste regler ned, der blandt andet slog fast, at systemet skulle bygges med 3-lags arkitektur, baseret på Python og PostgreSQL. Herefter brugte vi specify og clarify-faserne til at omsætte vores kravliste og user stories til en samlet specifikation i spec.md, hvor vi fik afklaret de åbne spørgsmål undervejs. I plan-fasen blev kravene oversat til den tekniske systemplan, datamodellen og API-kontrakten (swagger.json). Til sidst blev planen til 73 implementeringsopgaver i *tasks.md*.

Vi ville ikke køre hele projektet på de dyreste AI-modeller, så i *ModelsForTasks.md* fordelte vi opgaverne efter sværhed og risiko. 48 af de 73 opgaver (ca. 66 %) kunne laves med lettere modeller (Gemini 4 Hydrogen og Neon), mens de 25 mest følsomme om databasemodel, ACID, sikkerhed og den afsluttende test brugte Gemini 4 Carbon.

Undervejs har vi gemt vores vigtigste prompts og beslutninger i *prompt\_log.md*. Det var vigtigt for os at have prompts, der viser hvordan vi styrer dens arbejde, f.eks. her hvor vi lavede constitution, der forklarede vores repo og dens mappestruktur, og hvordan vi i forvejen har lavet en masse forarbejde som den skal tage til sig:

*"Please read through all material for the project.*

*The assignment is found in @\[eksamensarbejde/Teacher\].*

*All the groups prep-work is located in @\[eksamensarbejde/team\] and context to all our subjects is in @\[eksamensarbejde/fag\].*

*Look at @\[eksamensarbejde/team/systemudvikling/kravliste.md\] for specifications. Don't make any decisions without consulting us."*

Med den prompt undgik vi vibe coding, der opstår af manglende kontekst og gættearbejde: Agenten skulle først læse al kontekst og stoppe og spørge ved tvivl. I specify-fasen byggede den ***spec.md*** ud fra vores kravliste og user\_stories, og derefter rettede vi ind med:

    *"Streamer er også en 'ADMIN' rolle i MVP, så slet STREAMER og gør det til ADMIN."*

Det var netop et af de steder, hvor vi valgte at gå imod AI'ens forslag. Agenten foreslog at vente med at vælge database til plan-fasen, og den foreslog en separat STREAMER-rolle ved siden af ADMIN. Begge dele lavede vi om. Vi valgte at låse projektet til PostgreSQL allerede i constitution.md, så vi var sikre på at den fulgte 3-lags arkitekturen og havde styr på de SQL-baserede transaktioner fra starten. Og vi droppede STREAMER som en adgangsrolle, fordi PackMedOs kun drives af Jonas og Lars. En ekstra intern rolle ville bare gøre systemet mere besværligt uden at give reel værdi, mens vi stadig holder systemets adgang adskilt mellem ADMIN- og CUSTOMER-rollerne. Hver gang agenten kom med forslag, tjekkede vi dem op mod kravliste.md og pensum i softwarearkitektur for at sikre, at produktet der implementeres ikke drifter væk fra vores vision.

Hvis vi skal pege på den største svaghed i vores arkitektur i dag, er det de eksterne dele, som kører uden for Docker. Kortscanneren og kamerabilledet kører lokalt på værtens maskine på grund af kameraadgang og licenser, og vi har kun testet mod en simuleret Shopify-API og cachede priser fra Cardmarket, ikke under en rigtig livestream. Vi har dog bygget løsningen med Ports & Adapters og manuel fallback, så streamerne stadig kan registrere kort i hånden, hvis scanneren eller et eksternt API fejler.

### 6.2 REST API-design og API-kontrakt

Systemets backend udstiller et REST API, hvor URL'erne er bygget op om navneord i flertal og følger de faste HTTP-metoder som GET til at hente, POST til at oprette, PATCH til opdatering og DELETE til sletning af data.

Et konkret eksempel er “*POST /api/v1/bags/{inventar\_id}/cards”*, som registrerer et nyt kort i en bestemt pose. Her vises relationen direkte mellem posen og kortet, og *POST* bruges, fordi der oprettes nye data. Endpointet bruger statuskoder til at give klienten klart svar: *201 Created*, når kortet er gemt, *400* eller *422* ved ugyldigt input, *401* ved manglende eller ugyldig token, *403* hvis brugeren ikke har ADMIN-rolle, *404* hvis posen eller korttypen ikke findes, og *409 Conflict*, hvis en forretningsregel brydes (f.eks. hvis kortet ikke matcher den aktive sætlås, eller posen er lukket).

API'et bruges af den interne web-frontend, som Jonas og Lars bruger under stream og på lageret, og af den lokale kortscanner via *POST /api/v1/stream/cards*. Derudover findes kundevendte endpoints til fremtidige funktioner på webshoppen: kundeporteføljen (*GET /api/v1/users/{user\_id}/cards*), anmodninger om forsendelse og store credit (*POST /api/v1/requests*) og bytte (*POST /api/v1/trade-proposals*).

*/shop.html* er et simpelt testværktøj, der simulerer kundesiden og kalder de rigtige endpoints, så vi kunne bekræfte, at kundehandlinger dukker op i den interne frontend.

Hele API-kontrakten er dokumenteret i OpenAPI-format i *spec/swagger.json* og kan tilgås og testes direkte i FastAPIs indbyggede Swagger UI. For at sikre, at dokumentationen og koden altid stemmer overens, kører der en automatisk kontrakttest, der sammenligner *spec/swagger.json* med det skema FastAPI selv genererer.

Alle endpoints er versioneret med */api/v1/*. Mindre udvidelser som nye valgfrie felter kan tilføjes direkte i v1, mens større ændringer håndteres ved at oprette */api/v2/,* så eksisterende klienter fortsat kan virke med v1.

### 6.3 Data, databasevalg og Source of Truth

Vi har valgt en relationel database (PostgreSQL 16) frem for en dokumentdatabase, da systemet kræver stærk datakonsistens, og dataen har faste relationer mellem kunder, ordrer, ordrelinjer, poser, kort, forsendelser og ejerskabslog. Med Postgres får vi ACID-transaktioner, så et ejerskifte og log-førsel altid gennemføres i én transaktion, så en forespørgsel enten gennemføres fuldstændigt eller slet ikke. Det samme kort kan derfor ikke sendes eller byttes væk to gange.

Der er en klar opdeling af source of truth mellem systemerne. Shopify ejer salg, betaling og kundeordrer, som kortlageret kun læser ind uden at ændre i webshoppen. Kortlageret er derimod source of truth for alt efter pakkeåbningen som poser, fysiske kort, nuværende ejer, ejerskabslog, forsendelser og store credit. Eksterne API'er bruges kun som kilde til kortdata og markedspriser, som caches lokalt.

Database containeren gemmer alle data i en lokal persistent “Docker volume”. Data overlever derfor både genstart og nedlukning af containerne og slettes kun, hvis vi manuelt sletter volume (*docker compose down -v)*. Backup af databasen efter hver stream anbefales (se afsnit 7.2).

### 6.4 Infrastruktur, Docker, netværk og drift

Systemet er pakket i Docker og startes med én kommando, *docker compose up* (docker-compose.yml i bilag). Det består af fem containere: frontend (nginx), backend (Python), db (PostgreSQL 16), shopify-mock (simulerer webshoppens API) og swagger-ui (API-kontrakt), plus en valgfri seed-container med demodata (*docker compose run --rm --build seed*).

Når man kører docker compose up, opretter Docker et fælles internt netværk, hvor containerne finder hinanden via deres navne. backend taler f.eks. med databasen på *db:5432* og ordrekilden på *<http://shopify-mock:8001>*. På maskinen der kører containerne, er kun de nødvendige porte åbne: 8080 (frontend), 8000 (backend), 8081 (Swagger UI) og 8001 (Shopify-mock). Databaseporten 5432 er kun eksponeret internt i Docker-netværket. Opstartsrækkefølgen styres med *depends\_on* og *pg\_isready* på databasen, så backend først starter, når databasen er klar til forbindelser, og frontend starter efter backend.

Netværk og eksterne tjenester kan fejle, så systemet er designet til at håndtere udfald kontrolleret. Hvis databasen ikke svarer, melder */api/v1/health 503 Service Unavailable*. Svarer Shopify-mock ikke med ordrestatus under en synkronisering, returneres *502 Bad Gateway* med en tydelig besked, mens eksisterende ordrer og lagerdata forbliver urørte. Hvis pris-API'et eller den lokale kortscanner falder ud under en stream, går systemet ikke i stå, fordi systemet falder tilbage på cachede priser og manuel kortregistrering i streamer-frontend.

I vores MVP har vi valgt lokal drift frem for cloud. PackMedOs drives som et hobbyprojekt af to personer fra samme lokale setup med kamera og labelprinter, og ejerne vil undgå faste udgifter til hosting og abonnementer. Lokal drift i Docker er gratis og giver lav forsinkelse til det lokale udstyr og holder data internt.

Systemet kan senere flyttes i skyen, da hele applikationen er bygget af containere, hvis de f.eks. vil åbne kundeporteføljen og byttefunktionen op for eksterne brugere.

### 6.5 Sikkerhed og secrets

Alle følsomme værdier (*POSTGRES\_PASSWORD*, *JWT\_SECRET* og *ADMIN\_PASSWORD*) ligger samlet i en lokal *.env* fil. Filen står i *.gitignore*, så der hverken ligger secrets i kildekoden, i git-historikken eller i *docker-compose.yml*. I vores GitHub repository ligger der kun en *.env.example*, som skal udfyldes og omdøbes for at systemet virker. Dette gør at kun personer med direkte adgang til driftsmaskinen kan læse filen. Hvis en secret ved fejl bliver pushet i vores git repo, er den permanent i git historikken og skal “roteres”, altså ugyldiggøres og udskiftes med en ny lokalt i *.env*.

Systemet håndterer og skelner mellem autentificering (hvem er brugeren) og autorisation (hvad må brugeren). Brugere logger ind via *POST /api/v1/auth/tokens* med adgangskoder og får udstedt en JWT-token. Mangler der en gyldig token på et beskyttet endpoint, returnerer API *401 Unauthorized*. Er brugeren logget ind, men mangler rettigheder til handlinger, returneres *403 Forbidden*.

Adgang styres med RBAC (Role Based Access Control), i MVP har vi to interne målgrupper, streamer og lager, som hver har deres eget login, men samme *ADMIN*-rolle til systemet, da begge har ansvar for driften med streamer- og lagerværktøjerne. Kunder har derimod en *CUSTOMER*-rolle og har kun adgang til at se deres egne kort og oprette anmodninger som bytte af egne kort og sælge sine egne kort til store credit, hvis et kald til en ADMIN beskyttet endpoint (f.eks. */api/v1/stream/cards* som putter et angivet kort i lagerposen) skulle ske med en JWT-token tilhørende en *CUSTOMER*-rolle, vil handlingen blokeres med en *403 Forbidden* fejlkode.

### 6.6 Tværfaglig delkonklusion (realisering)

Spec Kit forbandt kravene med arkitekturbeslutningerne: constitution, spec, plan og tasks låste 3 lag, PostgreSQL og Ports & Adapters fast, og AI-forslag blev rettet, når de afveg fra vores krav. Resultatet er et dokumenteret REST API i fem Docker-containere med en relationel database som Source of Truth for kort og ejerskab, secrets uden for koden og rollebaseret adgang. Den største svaghed er de eksterne dele, scanneren og de eksterne API'er, som ikke er testet under en rigtig stream.

---

## 7. Implementering, iteration og kvalitetssikring

### 7.1 Første version og converge-iteration

Den første version blev bygget fase for fase ud fra tasks.md som lodrette skiver gennem alle tre lag. Vi startede med login, roller og revisionsspor, så alle senere endpoints var beskyttet fra start. Den 3. december var alle 73 opgaver gennemført, og valideringen i Docker gav 583 beståede tests, ingen fejlede og én bevidst sprunget over, fordi den kræver kamerabiblioteker uden for backend. Hele kæden virkede dermed fra automatisk ordrehentning og GDPR-anonymisering til Zebra-label, kortregistrering og automatisk tom pose.

Kontrakttesten mellem vores Swagger-dokumentation og FastAPI viste, at 14 endpoints kunne returnere en valideringsfejl, som ikke stod i kontrakten, og at health-endpointet manglede sin fejlkode. I stedet for at svække testen rettede vi kode og kontrakt, så de stemte overens. Et review af scanneradapteren viste desuden, at registreringen gik i stå ved midlertidige netværksfejl, og at installationsvejledningen var forkert, hvilket vi rettede med automatiske genforsøg og en opdateret vejledning.

De vigtigste mangler fandt vi ved at gennemgå produktet manuelt, som om vi selv streamede og stod på lageret. Systemet opfyldte kravene på papiret, men passede ikke til PackMedOs' arbejdsgang. Den største fejl var, at en ordre kun kunne have ét sæt, selvom kunder ofte køber pakker fra flere sæt, så sætlåsen må følge pakken og ikke ordren. Sætlåsen afviste også basis-energikort, selvom de ligger i næsten alle pakker. Streamerdelen krævede for mange klik og manglede live kamerabillede til at se, om kortet blev genkendt.

På lagersiden skulle medarbejderen indtaste lange tekniske ID'er for at oprette en anmodning, lagervisningen var tom før søgning, og pluklisten lå nederst. Man kunne heller ikke se posens oprindelige ejer eller et korts ejerskabshistorik, og det var uafklaret, hvad der skulle ske ved flere poser end købte pakker.

Vi brugte converge til at holde specifikation, modeller og kode synkroniseret og skrev fundene ind som en ny clarify-session i spec.md frem for at rette direkte i koden. Blandede sæt løste vi med en ordrelinje-tabel, hvor hver linje har sit eget sæt og antal pakker, og hver pose sætter sætlåsen automatisk, når den åbnes. Energikort blev undtaget. Ved ekstra poser valgte vi en advarsel frem for blokering, da der kan være gode grunde til en ekstra pose, og vi beholdt låsningen af kort under bytte, så intet kort kan byttes væk to gange.

Derefter blev plan.md, data-model.md og API-kontrakten opdateret, og tasks.md fik 22 nye opgaver. Live-stream workflowet blev forenklet til én "Start kø"-visning, hvor værten vælger en ordre og klikker på en pakke for automatisk at oprette og aktivere posen med label. Kortene vises i et grid med billeder og en energikort-bjælke ved siden af kamerabilledet. På lagersiden blev pluklisten en popup og kundesøgningen en søgbar liste, så medarbejderen vælger kunde, pose og kort uden tekniske ID'er.

Testene blev skrevet før koden, og eksisterende tests måtte kun suppleres, så vi sikrede, at ændringerne ikke ødelagde noget eksisterende. Databaseændringerne tilføjer kun tabeller og felter, så ingen data gik tabt. Specifikation, plan, datamodel, kontrakt, tests og kode beskriver nu det samme system, og i git-historikken kan hver ændring spores tilbage til fundet, der udløste den.

### 7.2 Kvalitetssikring og "klar til produktion"

#### Teststrategi

Hele projektet handlede om tryghed, så det var ikke nok, at kortlageret virkede ved manuel afprøvning. Vi skulle kunne vise, at det blev ved med at virke ved kodeændringer, især fordi AI skrev koden. Vi fulgte V-modellen (Valente, 2024), som kobler hvert specifikationsniveau til et testniveau og passer godt til Spec Kit, fordi man både tjekker, at systemet er bygget rigtigt, og at det er det rigtige system: forretningsbehovet valideres i brugeraccepttesten (kapitel 8), de 12 user stories testes samlet i Docker med faste testdata, API-kontrakten med integrationstests og forretningsreglerne med unittests.

Testene blev skrevet ud fra acceptkriterierne før koden. Vores constitution kræver mindst én automatiseret test pr. acceptkriterie og forbyder AI'en at ændre en tests forventning uden godkendelse, så den ikke kan "rette sine egne lektier". Given–When–Then-scenarierne blev direkte til tests, fx fejlscenariet i US-03 om, at intet kort må oprettes uden en aktiv pose.

#### Automatiserede tests og sikkerhed

Alle 583 tests kører i backend-containeren med én kommando. Unittestene dækker reglerne i domænelaget, fx hit/bulk-grænsen på 10 kr., pluklisten og sætlåsen. Uden afhængigheder til database og framework kan de testes hurtigt og isoleret. Integrationstestene sender rigtige API-kald mod en separat PostgreSQL-testdatabase og verificerer bl.a., at Shopify-ordrer ikke importeres to gange, at en pose markeres EMPTY, når sidste kort er sendt, og at et bytte rulles tilbage ved fejl.

Sikkerheden er testet på samme måde: ingen adgang uden login (401), kunder kan ikke se andres kort eller bruge medarbejderfunktioner (403), og forkert adgangskode og ukendt e-mail giver samme svar, så man ikke kan gætte konti. Databasen afviser selv ændring og sletning i ejerskabsloggen, så selv en kodefejl ikke kan slette historikken, og GDPR-navnereglen er testet med dobbeltnavne, bindestreger og danske bogstaver. En gennemgang af hele git-historikken bekræftede, at ingen secrets er endt i Git. Endelig gav slukket Shopify-mock en tydelig fejlbesked uden datatab, og ved genstart af alle containere var ordrer, poser, kort og log bevaret.

#### Hvad testene ikke viser

Tests viser, at de fejl, man har tænkt på, ikke er der – men ikke, at der slet ingen fejl er. Testene køres manuelt og ikke automatisk på GitHub (fx via en CI/CD-pipeline), frontenden har ingen automatiserede tests, og eksterne biblioteker er ikke tjekket for sårbarheder (out of scope). Løsningen bruger HTTP, hvilket vi accepterede på det lokale netværk. Vigtigst er, at scanneren og prisopslaget er testet af os selv, men ikke under en rigtig stream.

#### Go-live

Løsningen overdrages som GitHub-repository med vejledning til opsætning, drift og test, og vi gennemgår "Start kø" og lageret med Jonas og Lars, så de er trygge ved brugen ved siden af OBS. De laver selv nye adgangskoder og nøgler, så intet fra udviklingen følger med i drift, og demodata-kommandoen må aldrig køres i drift, da den nulstiller lageret. Containerne genstarter automatisk efter strømsvigt, og data ligger uden for containerne, men det beskytter ikke mod en ødelagt harddisk. Vi anbefaler derfor backup af databasen efter hver stream et andet sted end på computeren samt mindst én prøvegendannelse.

Systemet bør køre parallelt med håndmærkede poser i en pilotperiode på et par streams, før mærkning og dobbelttjek droppes. Fejler systemet under en stream, kan streamen fortsætte som i dag og kortene registreres bagefter, da Shopify, e-conomic, OBS og køsystemet er uændrede. Ved opdateringer tages backup først, og versioner mærkes i Git, så man kan rulle tilbage. Samlet er løsningen teknisk klar inden for MVP'ens rammer, men mangler afprøvning under en rigtig stream.

---

## 8. Validering med PackMedOs

Vi præsenterede løsningen for Jonas og Lars over Discord d. 11. december og lod dem selv prøve systemet med testdata, mens de tænkte højt.

Lars prøvede "Start kø"-forløbet, og det gjorde mest indtryk, at posen blev oprettet med label ved ét klik på pakken. Det erstattede den håndskrevne mærkning, som de bruger mest energi på. Scanneren genkendte almindelige kort, men et holo-kort tog et par sekunder på grund af genskin fra ringlightet. Jonas var mest optaget af stemningen. Når et hit trækkes, vil han vise det til chatten først, og han var tryg, da han så, at kortene kunne registreres, inden posen lukkes, og ikke i selve øjeblikket. Han spurgte også, om trukne hits kunne vises som overlay i OBS, hvilket viser, at systemet på sigt også kan styrke selve streamen.

På lageret fandt Lars en pose via Inventar ID uden at kigge i kasserne, og listen over poser med lang liggetid erstattede noget, han i dag skal huske selv. Han foreslog, at kassens nummer kom på labelen. Lageroverblikket så de ikke som et dashboard, men som et svar på spørgsmålet om, hvad der egentlig ligger på lager. Da vi spurgte, om de ville stoppe med at dobbelttjekke, svarede han: "Vi tjekker nok stadig de første par gange, men hvis det passer hver gang, så stopper vi nok af os selv." Opkøb for store credit vakte størst interesse, mens de var lunkne over bytte, fordi mange kort kun er få øre værd.

Valideringen bekræftede, at værdien ligger i overblik og tryghed, og at løsningen lukker den vigtigste svaghed (W2) uden at ændre oplevelsen på streamen. Vi anbefaler en pilotperiode med kassenummer på labelen, derefter rigtig Shopify, og mod LEAP opkøb for store credit før portefølje og bytte.

---

## 9. Konklusion

Projektets hovedspørgsmål var, hvordan PackMedOs gennem et digitalt kortlager kan få overblik over lageret, reducere manuel mærkning og kontrol og skabe grundlag for bytte og opkøb af kort for store credit. Svaret er at gøre ejerskab til data i stedet for fysisk placering. Hvert åbnet kort registreres under streamen i en pose med et fortløbende Inventar ID, der er koblet til kunde og Shopify-ordre, og alle senere ejerskift skrives i en ejerskabslog, der ikke kan ændres eller slettes. Dermed kan ejerne se, hvilke kort og kunder der ligger på lager, uden at åbne kasserne. Analysen viser samtidig, at gevinsten først og fremmest er overblik og tryghed og ikke tidsbesparelse, da efterarbejdet i dag kun tager ca. 20 minutter pr. stream.

**Forretningsdesign og Analytics.** Omverdensanalysen og SWOT viste en stærk frontstage, men en manuel backstage, hvor det manglende digitale lager (W2) er den vigtigste svaghed, og TOWS pegede på W2 + O2 som projektets kerne. BMC TO-BE og Business Model Patterns viser, at kortlageret styrker forretningsmodellen uden at ændre det, kunderne betaler for: Gravity Creators udvikles fra fysisk til digital fastholdelse, Activity Differentiators styrkes, og Cost Differentiators (Technologists) tilføjes (underspørgsmål 1). Spildet ligger i manuel mærkning, gentagne dobbelttjek og et lager uden register, og modenheden er skæv: generation 2 for salg og ordrekø, generation 1 efter åbningen (underspørgsmål 2). Alle gaps fører tilbage til samme rodårsag, og TO-BE lukker gap A–E og G med et kortlager baseret på poser og logisk ejerskab (underspørgsmål 3).

**Systemudvikling.** Brugerrejsen viste to pains: Værterne skal selv huske at minde kunder om kort på lager, og de må afbryde streamen for at lede i kassen, når en kunde spørger. Løsningen adresserer begge med "Start kø", hvor en pakke bliver til en pose med ét klik, og et lageroverblik med søgning og liggetid (underspørgsmål 4).

**Softwarearkitektur og IT-infrastruktur.** Shopify ejer ordrer og betaling, mens kortlageret ejer kort, poser, ejerskab og forsendelsesstatus. Ordrer, priser og kortgenkendelse ligger bag udskiftelige adaptere, så den rigtige Shopify kan kobles på senere, og et betalt abonnement undgås (underspørgsmål 5). Løsningen er en 3-lags applikation med Ports & Adapters, et dokumenteret REST API, rollebaseret adgang og ACID-transaktioner i fem Docker-containere, og kontrakttest, lagkontrol og automatiserede tests dokumenterer, at den er teknisk klar til produktion (underspørgsmål 6).

To forbehold er vigtige. Løsningen er ikke afprøvet under en rigtig stream eller med rigtige kunder, og bytte og opkøb er kun bygget som backend og en simpel testside, så vi ved ikke, om kunderne vil bruge dem. Om løsningen erstatter de mange dobbelttjek, bør vises i en pilot på et par streams, før de håndmærkede poser udfases.
