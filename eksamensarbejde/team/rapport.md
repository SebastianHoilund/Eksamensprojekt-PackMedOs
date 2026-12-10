
# **’Styr på bunken’**

## *Et digitalt kortlager, der giver overblik og tryghed*





## **En Rapport af ROSE:**Elliot Theodor Lyhne Christensen, Oscar Bertram Merino Andersen, Rosalina Hoff Kjærgaard, Sebastian Høilund

## **Afleveringsdato:**16.12.2026

## **Link til Github:**[https://github.com/SebastianHoilund/Eksamensprojekt-PackMedOs](https://github.com/SebastianHoilund/Eksamensprojekt-PackMedOs)







#### **1. Indledning** 

PackMedOs er en lille dansk virksomhed, der sælger Pokémon-kortpakker efter konceptet "rip and ship". Kunden køber en pakke i webshoppen, og pakken bliver åbnet live på Twitch, mens kunden kigger med i chatten. Kortene kan derefter sendes hjem med det samme, eller de kan blive liggende gratis hos PackMedOs, så kunden kan samle dem til én forsendelse senere. Det kalder de "saml til bunke". For kunden handler det lige så meget om spændingen ved åbningen og fællesskabet på streamen som om selve kortene.

Virksomheden består af de to stiftere, Jonas og Lars, som selv står for alle processer. Jonas tager sig af sociale medier, content og streamen, mens Lars står for indkøb, regnskab og lager. PackMedOs drives som et hobbyprojekt, og ejerne har ikke et stærkt ønske om at vokse. Det skal først og fremmest være hyggeligt.

Vores motivation for casen er, at PackMedOs er på et tidligt digitalt stadie. Salget kører digitalt via Shopify, men alt, hvad der sker med kortene efter åbningen, foregår i hånden. Det betyder, at vi som studerende kan få en reel indflydelse på, hvordan virksomheden arbejder. Det er sjældent muligt i en større virksomhed, hvor systemerne allerede er på plads.

Eksamensopgaven handler om, hvordan en mindre virksomhed kan blive mere datadrevet og effektiv gennem interne digitale løsninger. PackMedOs er et godt eksempel på en virksomhed, hvor de digitale systemer udadtil fungerer fint, mens det interne arbejde stadig foregår manuelt. Ordrerne kommer ind via Shopify og vises automatisk på streamen, men når pakken er åbnet, findes der ingen data om kortene. Poserne bliver mærket i hånden, kortene ligger i kundekasser i en reol, og ejerne ved ikke, hvor mange kort og kunder de har på lager. Trygheden hviler på, at de dobbelttjekker kortene, nogle gange op til ti gange.

At blive mere datadrevet betyder i denne case noget andet end i en større virksomhed. Ejerne har bevidst fravalgt dashboards og nøgletal, fordi de ikke vil stresse over tallene. For PackMedOs handler det i stedet om, at beslutninger i hverdagen bygger på registrerede data frem for hukommelse. Hvilken pose skal findes, hvem ejer et kort, og hvad har ligget længe på lager? Når de oplysninger findes ét sted, kan ejerne stole på systemet i stedet for at tjekke det hele selv. Effektiviteten handler derfor mindre om at spare tid, for arbejdet efter en stream tager kun ca. 20 minutter. Den handler mere om at fjerne unødvendige manuelle trin og give overblik og ro i maven.

Samlet viser opgaven, hvordan en lille virksomhed kan tage et realistisk skridt op ad den digitale trappe, uden at det går ud over det, der gør den særlig: hyggen og fællesskabet på streamen.

#### **2. Problemformulering, målgrupper og afgrænsning**

##### **Problemfelt**

PackMedOs solgte Pokémon-kortpakker via deres Shopify-webshop og åbnede dem live på Twitch. De fleste kunder valgte at lade kortene ligge hos PackMedOs, indtil de købte fragt. Salget og ordrekøen var digitale. Ordrerne kom ind via Shopify og blev automatisk vist på streamen gennem et køsystem. Men så snart pakken var åbnet, fandtes der ingen data om kortene. Kortene blev lagt i en pose, som blev mærket i hånden med kundens navn, Twitch-navn og ordrenummer, og poserne blev lagt i kundekasser på en Billy-reol, sorteret efter alfabetet.

Det svarede til en garderobe uden garderobenumre. Jakkerne blev hængt pænt op, men det eneste, der fortalte, hvis jakke var hvis, var garderobepersonalets hukommelse og en seddel i lommen. Det fungerede, så længe der var styr på det, men ingen vidste præcis, hvor mange jakker der hang, eller hvem der ejede dem. 

Ejerne havde aldrig oplevet en fejl, men trygheden hvilede på, at de dobbelttjekkede kortene, nogle gange op til ti gange (interview, 25/11). De vidste hverken, hvor mange kort eller kunder de havde på lager, og de skulle selv huske at minde kunderne om at få kortene sendt. Problemet var altså ikke, at arbejdet tog lang tid, for det tog kun ca. 20 minutter efter hver stream. Problemet var manglende overblik og en tryghed, der afhang af manuel kontrol. Samtidig gjorde manglen på data det umuligt at tilbyde det, ejerne selv ønskede på sigt: at kunderne kunne opbygge en portefølje på deres side og sælge kort til PackMedOs mod store credit, hvilket også ville gøre det muligt at bytte kort inden for communityet.

##### **Hovedspørgsmål og underspørgsmål**

På den baggrund formulerede vi følgende hovedspørgsmål:

*Hvordan kan PackMedOs gennem et digitalt kortlager, der registrerer de åbnede kort på kunde og ordre under streamen, få overblik over deres lager og reducere manuel mærkning og kontrol – og samtidig skabe grundlag for et fremtidigt byttesystem og opkøb af kort for store credit?*

For at besvare hovedspørgsmålet delte vi det op i seks underspørgsmål, der fulgte opgavens tre fagområder. De første tre spørgsmål hørte til forretningsdesign. Først undersøgte vi, hvordan PackMedOs' nuværende forretningsmodel og omverden så ud, og hvilke strategiske muligheder et digitalt kortlager gav. Det besvarede vi med omverdensanalyse, SWOT og TOWS, BMC AS-IS og TO-BE samt VPC. Dernæst så vi på, hvordan processen fra køb af pakke til opbevaring og forsendelse forløb, og hvor der opstod spild og manglende overblik. Her brugte vi SIPOC, BPMN AS-IS, waste-analyse og digital modenhed. Til sidst i forretningsdelen undersøgte vi, hvordan en IT-understøttet TO-BE-proces kunne se ud, og hvilke gaps der skulle lukkes for at nå dertil. Det gjorde vi med BPMN TO-BE og en gap-analyse.

Det fjerde underspørgsmål hørte til systemudvikling og handlede om, hvilke touchpoints og pains streamerne oplevede under registreringen af kort, og den lageransvarlige oplevede i håndteringen af lageret, og hvordan de kunne forbedres. Det besvarede vi med en brugerrejse. De sidste to underspørgsmål hørte til softwarearkitektur og IT-infrastruktur. Vi undersøgte, hvilke arkitekturbeslutninger, grænseflader og konventioner PackMedOs havde med Shopify, e-conomic, OBS og køsystemet, og hvordan løsningen skulle integreres med dem. Afslutningsvis undersøgte vi, hvordan løsningen kunne bygges som en 3-lags applikation med et dokumenteret REST API, der kørte i Docker og virkede sammen med OBS, så den var klar til produktion. Løsningen blev udviklet med GitHub Spec Kit.

##### **Målgrupper**

Løsningen var først og fremmest et internt værktøj. PackMedOs bestod kun af to personer, men de havde forskellige roller og derfor også forskellige behov. Den første målgruppe var streamerne, Jonas og Lars, som åbnede pakkerne live. De skulle kunne registrere kortene på den rigtige kunde og ordre uden at forstyrre streamen, så for dem var det vigtigste, at systemet var hurtigt og nemt at bruge ved siden af OBS. Den anden målgruppe var den, der stod for lager, indkøb og regnskab, hvilket var Lars. Han håndterede poserne, når streamen var slut, og havde brug for at kunne finde en pose via Inventar ID, se hvad der lå på lager, og hvad der skulle sendes eller doneres. Jonas, der stod for sociale medier og community, brugte ikke kortlageret direkte, men fik gavn af overblikket, fordi han kunne svare kunderne på Discord og i chatten uden at skulle ud til reolen og lede.

Kunderne var en sekundær målgruppe. De så ikke systemet i MVP'en, men backend kunne levere en liste over den enkelte kundes kort, og det var grundlaget for en fremtidig visning, hvor kunden selv kunne se sine kort. Vores validering viste dog, at kunderne kun en sjælden gang spurgte, hvad de havde liggende. Derfor var det ejernes behov, der styrede løsningen.

##### **Afgrænsning**

Vi afgrænsede opgaven på flere punkter. Vi beskæftigede os ikke med moms, regnskab eller udskiftning af Shopify og e-conomic, selvom ejerne selv nævnte brugtmoms som et problem ved første møde. Kortlageret integrerede med de eksisterende systemer i stedet for at ændre dem, og Shopify-integrationen blev simuleret i MVP'en.

Løsningen kørte lokalt i Docker hos PackMedOs, og vi brugte ingen cloud-tjenester eller abonnementer i MVP'en. Det passede til en virksomhed, der ikke ønskede at vokse og helst ville undgå faste udgifter. Af samme grund byggede vi ikke selv kortgenkendelse. Vi brugte i stedet et gratis open source-værktøj, der kørte lokalt og sendte kortets universelle ID til kortlageret. Værktøjet blev koblet på gennem en afgrænset grænseflade, en såkaldt port/adapter, så det kunne skiftes ud senere uden at ændre resten af systemet. Hvis scanneren fejlede, kunne kortet registreres manuelt.

Opkøb af kort for store credit og bytte mellem kunder blev forberedt i datamodellen og backend-logikken og beskrevet i TO-BE og LEAP, men de kundevendte brugerflader blev ikke bygget. Endelig lavede vi hverken et dashboard eller en Tableau-analyse, fordi ejerne bevidst havde fravalgt at styre efter tal.





## Metodeafsnit

### Dataindsamling

For at skabe et solidt datagrundlag for projektet har vi kombineret flere dataindsamlingsmetoder. I de følgende afsnit beskrives metoderne kort, samt hvordan de hænger sammen med projektets øvrige analyser.


#### Ekspertinterview

Ved et semistruktureret ekspertinterview stiller man forberedte, åbne spørgsmål til personer med dybdegående viden om virksomheden og dens arbejdsgange, samtidig med at der er plads til opfølgende spørgsmål. Vi har valgt metoden som opstart på projektet for at få førstehåndsindsigt i virksomhedens nuværende situation og identificere, hvilke problemstillinger der skal arbejdes videre med. Udbyttet herfra danner grundlag for vores AS-IS-modeller (BMC, SIPOC, BPMN og den interne del af SWOT). Vi havde efter vores første møde begyndt på flere modeller og havde sat nåle i dem vi fortsat var i tvivl om præcis hvordan fungerede. På den måde var vi sikre på at få stillet det som spørgsmål til ekspertinterviewet vi holdte. Først efter ekspertinterviewet kunne vi færdiggøre vores modeller.


#### Passiv observation og service safari

Vi beskriver disse metoder i sammenhæng, da vi anvendte dem i forlængelse af hinanden for at validere interviewdataene i praksis. Ved en service safari sætter man sig selv i brugerens sted og afprøver servicen på egen krop for at opdage eventuelle problemer, mens man ved passiv observation indsamler data ved at observere en situation udspille sig uden selv at interagere.

Til vores proces gav det mening at følge kundeoplevelsen med begge metoder: Vi brugte service safari til selv at gennemgå købsflowet og lægge pakker i kurven på hjemmesiden, hvorefter vi brugte passiv observation til at se livestreamen og opleve den sædvanlige jargon mellem chatten og PackMedOs. Hvis vi selv havde chattet med, ville situationen være påvirket af en udefrakommende uden dyb Pokémon-viden, hvilket ikke er repræsentativt. Tilsammen giver metoderne konkret indsigt i touchpoints og pains til brugerrejsen og BPMN AS-IS.


#### Desk research

Ved desk research indsamler og analyserer man eksisterende sekundær data om virksomheden, markedet, konkurrenter og relevante teknologier via nettet. Vi anvender metoden til at afdække de eksterne rammevilkår, som virksomheden opererer i, hvilket leverer direkte input til omverdensanalysen og den eksterne del af SWOT- og TOWS-analysen.

### Forretningsdesign og analytics

Til Forretningsdesign og analytics blev vi bedt om at vælge to ud af tre emneområder. Vi fravalgte *3. Forretningsanalyse/Tableau*, fordi ejerne af PackMedOs fortalte os at de slet ikke er interesserede i at se statistikker for deres firma,  fordi de ikke vil stresse over tallene, og som de selv forklarede *“streamen skal handle om hygge.”*(interview, 25/11) Derved blev et traditionelt dashboard med al mulig data fravalgt. Til gengæld var *1. Forretningsudvikling og innovation* og *2. Forretningsprocesser og optimering* også mere relevante, da de lagde sig godt op ad vores problemstilling.

#### Business Model Canvas

BMC er en model udviklet af Osterwalder og Pigneur (2010). Den består af 9 felter, der beskriver hvordan en virksomhed skaber, leverer og fastholder værdi. Den indeholder også kunder, partnere og leverandører. En fuldt udfyldt BMC danner et godt overblik over virksomheden. Først kan man udfylde den som AS-IS, men derefter kan man tilføje mere til forestillingen om fremtidig grundlag for værdi (TO-BE).  Vi har også brugt den som byggesten til de interne dele af SWOT.


#### Omverdensanalyse

Omverdensanalyse (Business Model Environment, Osterwalder og Pigneur, 2010) giver overblik over de kræfter, der rundt om firmaet påvirker det. Til en omverdensanalyse handler det på mange måder ikke om firmaet selv, men fokuserer man på de eksterne kræfter der potentielt kan påvirke firmaet. Vi brugte omverdensanalysen til at sørge for at have et godt grundlag for de eksterne felter af vores SWOT. 


#### SWOT og TOWS

SWOT (Andersen et al., 2022) beskriver virksomhedens nuværende situation: interne styrker og svagheder samt eksterne muligheder og trusler. Her er det meget vigtigt ikke at udvide fra hvad der er gældende i det sekund man laver SWOT. Den laves med fire felter, positivt og negativt gældende for intern og ekstern. Da vi havde udfyldt flere punkter til hvert felt, vurderede vi, hvor vigtigt og relevant det var, med prioriteringsmatrix og sandsynlighed/konsekvens-matrix. De vigtigste punkter tog vi med til TOWS (Weihrich, 1982). Det er brugbart at se hvilke styrker firmaet har da man så i en TOWS kan bruge det sammen med hvilke muligheder der er i omverdenen som firmaet kan bruge til at nå længere. TOWS bliver brugt til at finde strategier til forbedringer eller udvidelser af firmaet. TOWS er derfra grundlag til hvad vi vælger at bygge til firmaet.

#### Value Proposition Canvas

Value Proposition Canvas (VPC) er ligesom BMC udviklet af Osterwalder og Pigneur (2014) og zoomer ind på sammenhængen mellem to centrale felter fra BMC: kundesegmentet og værditilbuddet. Modellen er delt i to sider: en kundeprofil, der kortlægger kundens opgaver (*Jobs*), frustrationer (*Pains*) og ønskede gevinster (*Gains*), samt et værdikort, der beskriver virksomhedens produkter/services, *Pain Relievers* og *Gain Creators*. Vi bruger VPC til at sikre, at der er et tydeligt *fit* mellem de problemer, brugerne oplever i dag, og de funktioner vi foreslår i vores løsning på baggrund af TOWS-analysen. Resultatet fra VPC føres derefter direkte tilbage i vores fremtidige forretningsmodel (BMC TO-BE). 

#### Business Model Pattern

Business Model Patterns (BMP) (Osterwalder et al., 2020) er en samling af kendte måder at opbygge en forretningsmodel på. Man bruger dem som inspiration til at forbedre eller udvikle sin egen. Vi brugte modellen til at finde ud af, hvilke mønstre PackMedOs bruger i dag, og hvordan vores løsning gør dem stærkere i TO-BE.

Vi brugte modellen på to måder. Først fandt vi de mønstre, PackMedOs allerede bruger i dag (AS-IS). Derefter så vi på, hvilke mønstre der blev styrket, eller som kom til, med vores løsning (TO-BE).


#### SIPOC, BPMN 2.0 og Waste (Lean)

SIPOC (Suppliers, Inputs, Process, Outputs, Customers) giver et højniveau-overblik over en proces fra start til slut, hvor procestrinene farvekodes efter, om de skaber værdi for kunden, er nødvendige driftsopgaver eller udgør spild (Waste). Derefter bruges BPMN 2.0 (Silver, 2011) til at modellere selve arbejdsgangen i detaljer på tværs af aktører og systemer (Pools og Swimlanes). Ved at kombinere SIPOC og BPMN AS-IS med en Lean spildanalyse (Waste) (Modig og Åhlström, 2012) udpeger vi ikke-værdiskabende aktiviteter som manuelt dobbeltarbejde, ventetid og fejlrisiko i de nuværende arbejdsgange. Disse fund danner direkte grundlag for vores optimerede BPMN TO-BE-proces.


#### Digital modenhed og Gap-analyse

Vi vurderede virksomhedens digitale modenhed ud fra Kræmmergaards generationstrappe (Kilde) ved at placere hvert område i processen, fx salg, live-åbning og lager af kort, i en generation. Vurderingen viser kun den nuværende situation (AS-IS) og blev brugt som input til en gap-analyse, der afdækkede spændet mellem det nuværende, manuelle niveau og det ønskede digitale niveau (TO-BE). Det sikrede, at vores procesforbedringer og tekniske løsning passer realistisk til virksomhedens størrelse og ressourcer.

### Systemudvikling

#### Brugerrejse

En brugerrejse (User Journey) (Thomsen, 2021) kortlægger brugernes oplevelse gennem en proces trin for trin med fokus på kontaktpunkter (Touchpoints), frustrationer (Pains) og kritiske øjeblikke (Moments of Truth).

#### Kravspecifikation (User Stories og MoSCoW)

For at omsætte brugerrejsens indsigter til strukturerede systemkrav opdeler vi kravene i funktionelle krav og ikke-funktionelle kvalitetskrav (fx brugervenlighed, performance og sikkerhed). Kravene formuleres som User Stories set fra brugerens perspektiv med testbare acceptkriterier i "Given, When, Then"-strukturen. Efterfølgende prioriteres kravene med MoSCoW-modellen (Must, Should, Could, Won't have), hvilket giver en skarp afgrænsning af vores Minimum Viable Product (MVP).


#### Domænemodel og UML Klassediagram

En domænemodel viser virksomhedens centrale forretningsbegreber og deres indbyrdes relationer uden tekniske detaljer. (Fowler, 2004) Vi har udarbejdet domænemodellen for at sikre en fælles forståelse af forretningsdomænet. Domænemodellen videreudvikles derefter til et teknisk UML Klassediagram og et databaseskema, som styrer kodeimplementeringen.


#### GitHub Spec Kit, V-modellen og Go-live

Til selve udviklingen anvender vi Spec-Driven Development via GitHub Spec Kit (GitHub, 2025), hvor AI-assisteret udvikling styres gennem faste faser (constitution, specify, clarify, plan, tasks, implement og converge). Det sikrer, at kode og dokumentation hele tiden stemmer overens. Kvalitetssikringen følger V-modellen (Valente, 2024), hvor kravene verificeres gennem automatiserede tests (unit-, integrations- og API-tests) og valideres via en brugeraccepttest (UAT) med virksomheden, før vi opstiller en go-live-plan for sikker idriftsættelse.


### Anvendelse af AI

I vores projekt har vi brugt AI til mange forskellige ting. I dette afsnit vil vi redegøre for, hvordan vi har anvendt AI, samt vores overvejelser i forbindelse hermed.

Helt generelt brugte vi Claude og Gemini indbygget i Antigravity IDE. I vores repository havde vi en mappe med al undervisningsmateriale, så vores AI kunne danne sig et overblik over indholdet fra vores undervisning. Hver gang vi har lavet en model i Figma har vi brugt AI til at lave en Markdown-fil i en anden mappe i vores repository, så vi har kunnet bruge vores repository som Single Source of Truth. Derfor har vores AI kunnet svare velinformeret, når vi har haft spørgsmål løbende.

Vi brugte AI som en hjælpende hånd, når vi udarbejdede modeller. Altid efter vi selv var færdige til at tjekke efter og nogle gange til at gøre dem mindre eller tilføje mangler, hvis vi sad fast.

Selve koden er genereret ved hjælp af AI gennem GitHub Spec Kit, mens gruppen har haft ansvaret for krav, arkitekturbeslutninger, verificering og iterationer (uddybes i afsnit 6.1).

Under rapportskrivning har vi brugt AI til at omformulere sætninger og afsnit når vi ikke selv vidste hvad en god formulering kunne være. I den afsluttende del af skriveprocessen bad vi den gennemtjekke, om den røde tråd gav mening, samt for kommateringsfejl og gentagelser

AI har på intet tidspunkt fået lov til at stå alene. Når den har været brugt har vi holdt den i hånden undervejs og gennemlæst hvad den har lavet af modelændringer og omformuleringer før det er blevet tilføjet i vores projekt.

AI er et stærkt redskab og vi havde ikke nået en tiendedel af projektet uden den hjælp, men AI har ikke været et gruppemedlem. Den har ikke taget nogen beslutninger for os. Det var et aktivt valg, vi tog fra start og gjorde tydeligt for den så ofte som der var behov for. Hvis den var i tvivl om noget, skulle den altid spørge os først.


## 4. Nuværende situation (AS-IS)

##### **4.1 Forretningsmodel og omverden**

**Omverden**For at forstå de kræfter, der påvirker PackMedOs udefra, brugte vi Business Model Environment (Osterwalder og Pigneur, 2010). Modellen dækker mange af de samme forhold som PESTEL og Porters Five Forces, men er bygget op omkring forretningsmodellen. Den deler omverdenen op i markedskræfter, branchekræfter, nøgletendenser og makroøkonomiske kræfter. Vi lavede det første udkast ud fra mødet d. 19/11 og vores konkurrentanalyse og markerede de punkter, vi ikke var sikre på, som antagelser. Efter interviewet d. 25/11 farvede vi de punkter grønne, der blev bekræftet eller tilføjet.

Markedskræfterne viste, at PackMedOs' kunder først og fremmest er danske Pokémon-samlere, der følger streamen og vælger pakker live sammen med værterne. Ejerne bekræftede, at kunderne betaler lidt mere end andre steder, fordi de køber oplevelsen og fællesskabet med. Kunder, der trækker store hits, sælger dem tit videre selv, mens bulk-kort bliver doneret til Julemærkehjemmene efter en afstemning i chatten. 7 ud af 10 kort er under 10 øre værd. En vigtig pointe var, at opbevaringen er usynlig for kunden: Kunden kan ikke se sine kort, og ejerne må selv minde kunderne om at få dem sendt. Til gengæld binder de opbevarede kort kunden til PackMedOs, og det gør det sværere at skifte til en konkurrent.

Branchekræfterne viste et marked med lave barrierer. Der kommer hele tiden nye streamere til, og i Danmark konkurrerer PackMedOs med bl.a. Evolution Cards, PackNu og Cappai. Evolution Cards tilbyder et "kort-hotel" uden tidsgrænse, men ingen af konkurrenterne har en portefølje eller en byttefunktion. Ejerne fortalte, at konkurrenterne holder øje med dem og kopierer deres nye formater, fx pack-pot. Erstatninger er bl.a. Cardmarket til enkeltkort, forseglede pakker man åbner selv, og udenlandske streamere på TikTok og YouTube. Whatnot er lukket for danske sælgere, men kan blive en trussel, hvis platformen åbner.

Blandt nøgletendenserne var der både muligheder og begrænsninger. Billedgenkendelse og AI bliver billigere, og prisdata kan hentes fra Cardmarket-API'et eller PriceCharting. Ejerne havde dog fravalgt en færdig kortgenkendelse til ca. 400 kr. om måneden, fordi den var for dyr i forhold til deres omsætning. På den regulatoriske side giver forskellen på brugtmoms og almindelig moms tung administration, og af hensyn til GDPR viser de kun kundens fornavn og forbogstav på streamen. De makroøkonomiske kræfter handlede bl.a. om, at Pokémon er stort globalt og fylder 30 år i 2026, men også om, at PackMedOs har fået nye faste udgifter til husleje og forsikring for kontoret.

**BMC AS-IS**Vi brugte Business Model Canvas (Osterwalder og Pigneur, 2010) til at få et samlet billede af, hvordan PackMedOs skaber værdi i dag. Værditilbuddet er et bredt dansk udvalg af Pokémon-pakker og frem for alt oplevelsen: en underholdende live-åbning, et socialt fællesskab og "saml til bunke", hvor kunden kan lade kortene ligge gratis, indtil de vil have dem sendt. Kundesegmentet er danske samlere og faste community-købere samt Twitch-seere, der søger underholdning og fællesskab. Kunderelationen bygger på direkte dialog på Twitch, et aktivt Discord-community og tillid til, at kortene bliver passet på.

Kanalerne er webshoppen på Shopify, Twitch og fragtfirmaerne, suppleret af Discord, Instagram og fysiske shows. Indtægten kommer stort set kun fra salg af pakker og fragt. Ved interviewet fandt vi ud af, at Twitch-subs og donationer bevidst er fravalgt, fordi ejerne hellere vil have, at kunderne bruger pengene i shoppen. Nøgleressourcerne er de to ejere, communityet, kontoret med stream-setup og varelageret. Nøgleaktiviteterne er streams og indkøb, men også manuel sortering, opbevaring og pakning af kortene. Det var den svageste del af modellen: Der er intet system til kortene, og efterarbejdet tager ca. 20 minutter pr. stream. Omkostningerne er varekøb, husleje, udstyr og platformsgebyrer, som ifølge ejerne er steget fra ca. 300 til ca. 2.000 kr. om måneden.

**SWOT**Ud fra BMC'en og omverdensanalysen lavede vi en SWOT-analyse, som vi derefter prioriterede med en prioriteringsmatrix og en sandsynlighed/konsekvens-matrix. De vigtigste styrker var de to værters dynamiske "ping-pong" og tætte dialog med chatten (S1), den høje kundetillid og gratis opbevaring (S2) og deres egne koncepter som pack-pot og et aktivt Discord (S3). Den klart vigtigste svaghed var, at der ikke findes noget digitalt lager (W2). Kortene ligger i ziplock-poser i en Billy-reol uden registrering. De høje faste udgifter i forhold til virksomhedens størrelse (W3) var også et indsatsområde, mens hovedpine, der begrænser streamtiden (W1), fik lav prioritet, fordi vi ikke kan løse den med IT.

De vigtigste muligheder var den lave differentiering blandt de ca. seks danske konkurrenter (O1), at kunderne allerede bytter uformelt på Discord (O2), og at der findes åbne kort- og pris-API'er (O3). De vigtigste trusler var, at konkurrenterne kopierer koncepterne (T2), priskonkurrence fra fx Bilka og internationale platforme (T3), og at Twitch og skat tager det meste af indtægten fra streaming (T4). Prisudsvingene på kortmarkedet (T1) er alvorlige, men lidt mindre sandsynlige at ramme PackMedOs direkte, fordi de sælger forseglede pakker.

**Hvordan interviewet ændrede vores forståelse**Vi arbejdede iterativt. Efter første møde begyndte vi på modellerne og satte en nål i det, vi var i tvivl om, så vi kunne spørge ind til det ved interviewet. Flere af vores antagelser holdt ikke. Vi troede, at problemet var tidsspild og fejl i håndteringen af kortene. Men ejerne fortalte, at der aldrig er sket en fejl, og at de ikke synes, de 20 minutters efterarbejde er meget. Til gengæld dobbelttjekker de kortene op til ti gange af "stolthed og bekymring", og de ved ikke, hvor mange kort og kunder de har på lager. Problemet flyttede sig derfor fra tid til overblik og tryghed.

Vi troede også, at ordrerne blev skrevet ind manuelt under streamen, men et køsystem lavet af en ven viser dem automatisk som overlay i OBS. Vi antog, at kunderne tit spurgte efter deres kort, men det sker kun sjældent. Og hvor vi havde regnet med, at et byttesystem var ejernes største ønske, fortalte de, at de hellere vil købe kort af kunderne for store credit, fordi mange kort kun er ca. 20 øre værd, og et gebyr på bytte derfor næsten intet giver. Endelig fandt vi ud af, at deres eneste krav til et nyt system er, at det skal virke sammen med OBS, og at de bevidst ikke vil have et dashboard. Det skal handle om hygge. Disse indsigter rettede vi ind i BME, BMC og SWOT og senere i problemformuleringen.

##### **4.2 Processer, spild og digital modenhed**

**SIPOC**

For at få et overblik over hele forløbet fra køb til forsendelse lavede vi en SIPOC, hvor procestrinene blev farvekodet efter, om de skaber værdi, er nødvendige eller er spild. Leverandørerne er bl.a. distributører af pakker, Shopify, Twitch, OBS og køsystemet samt fragtfirmaerne. Input er pakkerne, kundens ordre, stream-setuppet og ziplock-poser, sleeves og emballage. Processen har 12 trin. Kunden køber en pakke, ordren dukker op i køen, kunden vælger pakke live, og pakken bliver åbnet på streamen. Derefter skrives kundens navn, Twitch-navn og ordrenummer i hånden på en pose, kortene lægges i posen og dobbelttjekkes, og posen lægges i kundens kasse i Billy-reolen. Først når kunden køber fragt, bliver kortene pakket og sendt. Output er live-underholdning, kort på lager og forsendelser, men også ordredata i Shopify uden nogen data om selve kortene. SIPOC'en pegede allerede her på fire typer spild: dobbelttjekket, den manuelle mærkning, det manglende kortlager og at kunderne ikke kan se deres kort.

**BPMN AS-IS**

Derefter modellerede vi processen i detaljer med BPMN 2.0, med swimlanes for kunden, hjemmeside-admin, streameren og lageret. Vi endte med to diagrammer, fordi forløbet består af to adskilte processer. Den første, "Køb af pakke", starter, når kunden køber en pakke i Shopify, og følger ordren gennem live-åbningen, hvor streameren åbner pakken, sleever hits, mærker posen og dobbelttjekker både label og indhold flere gange. Den slutter, når posen er sendt eller ligger på lager. Vi markerede to flaskehalse: den tidskrævende manuelle mærkning og dobbelttjek og det manglende digitale kortlager, som giver risiko for fejlplacering og manglende overblik over kunderne.

Den anden proces, "Senere forsendelse og donation", starter dage eller uger senere, når kunden køber fragt, eller når en kasse har ligget længe. Her skal lageret finde kundens kasse alfabetisk i reolen, tage kortene ud, dobbelttjekke dem igen og pakke dem. Hvis kassen har ligget længe, må ejerne selv huske at spørge kunden, om kortene skal sendes. Bulk-kort bliver lagt til side og doneret efter en afstemning i chatten. Diagrammet viste også, at bytte og salg for store credit ikke findes i dag.

**Spildanalyse**Vi holdt de otte typer spild fra Lean (DOWNTIME) op mod BPMN AS-IS. Det største spild var lager, fordi kortene ligger i kasser uden noget register, og overprocessering, fordi kortene bliver dobbelttjekket op til ti gange. Den manuelle mærkning af poserne var også overprocessering, fordi oplysningerne allerede findes i Shopify. Bevægelse fandt vi, når kasser skal findes i reolen eller trækkes frem til påmindelser. Ventetid ved kunden fandt vi også, men den er en del af konceptet, fordi pakkerne åbnes på faste stream-aftener. Transport var næsten ikke et problem, fordi kontoret er lille.

Konklusionen var, at spildet ikke er stort målt i tid. Det handler i stedet om manglende overblik og ekstra kontrol: Ingen ved, hvad der ligger på lageret, og trygheden afhænger af, at ejerne tjekker alting selv. Det betød, at gevinsten ved en løsning primært ville være overblik og tryghed og ikke tidsbesparelse.

**Digital modenhed**

Til sidst vurderede vi PackMedOs' digitale modenhed ud fra Kræmmergaards generationstrappe (Kræmmergaard, 2021) ved at placere hvert område i processen i en generation. Salg og betaling ligger i generation 2, fordi Shopify er integreret med e-conomic. Det samme gælder ordrehåndteringen til streamen, hvor køsystemet automatisk viser ordrerne i OBS. Live-åbningen ligger i generation 1: Streamen er digital, men poserne mærkes i hånden. Det samme gælder data og beslutninger, fordi ejerne følger med i salg og følgere, men bevidst ikke vil styre efter tal.

Alt, hvad der handler om kortene efter åbningen, ligger under generation 1. Registreringen af kort er "slet ikke digital", lageret er en Billy-reol, og kunderne har intet overblik over deres kort. Modenheden er altså skæv. Den del af forretningen, kunderne møder, er digital, mens alt bagved foregår i hånden. Vurderingen beskriver kun den nuværende situation og blev brugt som input til gap-analysen i kapitel 5.


#### Intern brugerrejse



Vi udarbejdede en brugerrejse (KILDE) for oplevelsen for Jonas eller Lars før, under og efter en stream. (Se bilag)  Først skrev vi hele deres oplevelse baseret på ekspertinterview og passiv observation i form af at se en optaget stream (VOD) på deres Twitch-kanal.

Efter vi havde fundet alle deres touchpoints, vurderede vi deres gains, pains og eventuelle moments of truth. Starten på stream med hyggesnak var en klar gain, da det var her, at streamerens bånd til seerne var fremhævet og det er deres største glæde ved arbejdet.

Det andet gain vi har fremhævet er også vores Moment of Truth, nemlig det at lægge et 'Hit' i en beskyttelseslomme (sleeve). Et “Hit” er trækningen af et særligt kort. Deres live-chat bliver altid begejstrede sammen med streameren når der bliver trukket et Hit og det er også der, at streameren får en følelse af at hele processen giver mening. Derfor er det et gain og Moment of Truth. Det er vigtigt at beholde kundernes tillid til at de ikke vil miste deres gode kort når de ligger hos PMO.

De identificerede pains var særligt vigtige for vores projekt, fordi hvor gains fortalte os hvad der ikke måtte ændres, fortalte pains os hvad der burde ændres så processen er så tæt på fri fra pains som muligt. Vores første pain vi fandt, var at streameren bliver nødt til selv at huske at minde en kunde om at de har kort liggende hos PMO, som de ikke har fået sendt. For det første krævede det at kunden var til stede i chatten og for det andet kræver det at streameren husker hvilke kort de har liggende fra hvem manuelt, da de ikke har en database over hvilke kort de har og for hvem. Så enten skal streameren huske det selv eller også skal de hen og kigge i kasserne sorteret efter kunde for at se datoen skrevet på de individuelle poser fra hver pakke inden stream for at være klar til at påminde folk. På den størrelse virksomheden har nu er det allerede et irriterende punkt, men det er også et der ville blive proportionelt værre hvis de vokser.

Det andet pain vi har fremhævet er også relateret til deres mangel på digitalt overblik. Her er der nemlig en kunde der spørger i chatten hvilke kort de har liggende. Det gælder nemlig for deres kunder at de selv holder styr på hvilke kort de har liggende hos PMO. I brugerrejsen er der så en kunde der har glemt det, så streameren pauser udpakningen eller hyggesnakken for at finde kundens kasse frem. Derfra kan de så vise eller fortælle hvilke kort kunden har liggende.

Denne brugerrejse tydeliggører hvordan vores løsning, i form af at både kunden og medarbejderen kan gå ind og se hvilke kort der ligger på PMOs lager, ville kunne forbedre deres proces.

Der er naturligvis også flere touchpoints der hverken hører til gain eller pains. Her er vores fokus på enten at gøre det til et gain, fjerne det hvis det er overflødigt eller lade det forblive neutralt. Det er f.eks. gældende for det administrative arbejde der er efter stream i at lægge poser i passende kasser. Det skal ikke gøres til en pain pga. vores nye system og skal derfor være omtrent så simpelt som det er for dem nu.


##### **4.4 Nuværende IT-arkitektur (AS-IS)**

I PackMedOs' nuværende systemlandskab var Shopify det primære system. Shopify var koblet op på e-conomic via integrationen IEX, OBS blev brugt til at afvikle streamen på Twitch, og så havde de et køsystem, shaft, som en bekendt havde lavet for dem til åbningen af pakkerne. Vi analyserede landskabet ud fra tre spørgsmål: hvilke beslutninger der var truffet (decisions), hvor grænserne mellem systemerne gik (boundaries), og hvilke faste regler og navngivninger de arbejdede efter (conventions).

**Sådan afdækkede vi det**Vi fik det første billede af systemerne ved mødet d. 19/11. Til interviewet d. 25/11 havde vi et særskilt tema om systemer og integrationer. Her spurgte vi, hvilke systemer de brugte, hvordan de hang sammen, hvem der havde sat dem op og hvorfor, og om de havde faste regler for fx ordrenumre og posemærkning. Vi spurgte også, hvad deres eksterne udviklere var i gang med, så vi ikke byggede det samme. Svarene verificerede vi på to måder. Med service safari gik vi selv købsflowet igennem på hjemmesiden, og med passiv observation så vi på streamen, hvordan ordrerne dukkede op som overlay i OBS. Mindre spørgsmål stillede vi bagefter i en Q&A-kanal på Discord.

**Beslutninger**Ejerne havde valgt standardsystemer, der kunne sættes op uden egne udviklere. Shopify stod for webshop, betaling og fragt, og e-conomic stod for regnskabet. Køsystemet var bygget af en ven, fordi de ville have ordrerne vist automatisk på streamen. Ejerne havde også truffet beslutninger om, hvad de ikke ville have. De havde fravalgt en færdig kortgenkendelse til ca. 400 kr. om måneden, fordi den var for dyr i forhold til omsætningen, og de ønskede bevidst ikke et dashboard. Et sted havde systemet presset dem til en nødløsning: Fordi brugtmoms og almindelig moms skal behandles forskelligt, var samme vare oprettet som to forskellige produkter i Shopify. Det var en løsning, ejerne selv var utilfredse med, men den lå uden for vores opgave.

**Grænser**Hvert system ejede sin egen del af data. Shopify ejede ordrer, kunder og betaling og var det sted, alle ordrer startede. e-conomic ejede regnskabet og fik data fra Shopify gennem IEX, en integration der automatisk overfører ordrer, produkter og kunder fra webshoppen til e-conomic. Køsystemet shaft var et API, der hentede ordrerne fra Shopify og viste dem som overlay i OBS under streamen. Når en ordre var klargjort, forsvandt den fra overlayet. OBS og Twitch ejede selve streamen. Dataene flød altså i én retning: fra Shopify videre til både e-conomic og shaft, uden at nogen skulle taste dem ind. 

Det vigtigste fund var, hvor den digitale kæde holdt op. Så snart en pakke var åbnet, var der intet system, der ejede data om kortene. Hvem der ejede hvilket kort, hvilken pose det lå i, og om det var sendt eller doneret, fandtes kun på poserne og i ejernes hukommelse. Det var præcis der, vores løsning skulle ind. Ligesom shaft skulle kortlageret hente ordrer fra Shopify, men selv eje kort, poser og ejerskab, uden at overtage noget fra de systemer, der allerede virkede.

**Konventioner**PackMedOs havde flere faste regler, selvom de ikke var skrevet ned. Shopify-ordrenummeret var den nøgle, der koblede en pose til en ordre. Posen blev mærket med kundens fornavn og forbogstav, Twitch-navn og ordrenummer, og hver kunde havde sin egen kasse i Billy-reolen, sorteret efter alfabetet. Af hensyn til GDPR viste de kun fornavn og forbogstav på streamen. Disse konventioner gav os en god start på datamodellen: Ordrenummeret blev referencen fra kortlageret til Shopify, og princippet om kun at gemme fornavn, forbogstav og Twitch-navn blev et krav til løsningen.

**Beslutninger, vi måtte rette os efter**Analysen gav os en række rammer, som vores løsning skulle respektere. Vi måtte ikke ændre de eksisterende systemer, men skulle integrere med dem. Ejernes eneste krav var, at løsningen skulle virke sammen med OBS, så den skulle kunne bruges i et browservindue ved siden af streamen. Fordi de faste udgifter allerede var steget, skulle løsningen køre lokalt uden nye abonnementer. Det var også derfor, vi valgte et gratis open source-værktøj til kortgenkendelse frem for den betalte løsning. Vi fik ikke adgang til PackMedOs' rigtige Shopify, så vi simulerede Shopify-API'et med samme struktur, så den rigtige Shopify kan kobles på senere. Endelig holdt vi os væk fra moms, regnskab og det arbejde, deres eksterne udviklere var i gang med.

##### **4.5 Tværfaglig delkonklusion (AS-IS)**

Analysen af den nuværende situation pegede på de samme flaskehalse fra fire forskellige vinkler. Forretningsmæssigt var den gratis opbevaring en af PackMedOs' største styrker, men den var usynlig for kunden, og manglen på et digitalt lager (W2) var den vigtigste svaghed. Den betød også, at ejernes ønske om at købe kort for store credit ikke kunne lade sig gøre. Procesmæssigt lå spildet i den manuelle mærkning af poserne, dobbelttjekket op til ti gange og i at finde kasser i reolen og huske påmindelser. Modenheden var skæv: Salget var digitalt, mens alt efter åbningen lå under generation 1.

Set fra brugerne skulle streamerne håndtere poser og kort manuelt midt i en stream, og den lageransvarlige havde intet overblik over, hvad der lå på lager. Kunderne kunne ikke se deres kort, selvom de kun sjældent spurgte efter dem. Teknisk fandtes der ikke noget system, der ejede data om kortene, og en ny løsning skulle passe ind i et landskab, der ikke måtte ændres, og som skulle fungere sammen med OBS.

Alle flaskehalsene førte tilbage til én rodårsag: Ejerskabet af kortene var bundet til den fysiske placering i stedet for at være registreret som data. Problemet var ikke tid, men overblik og tryghed. Det er udgangspunktet for TO-BE-løsningen i næste kapitel.

## Fremtidig løsning (TO-BE)

#### **5.1 Strategisk retning og fremtidig forretningsmodel**

Analysen af PackMedOs' nuværende situation viste en virksomhed med et stærkt community og en loyal kundebase, men uden noget digitalt overblik over de kort, de opbevarede for kunderne. I dette afsnit beskriver vi, hvordan vi brugte TOWS, Value Proposition Canvas, Business Model Patterns og BMC TO-BE til at finde en strategisk retning og omsætte den til en fremtidig forretningsmodel.


##### **Fra SWOT til strategi**

Med prioriteringsmatrixen og sandsynlighed/konsekvens-matrixen sorterede vi SWOT'ens punkter, så kun de højest prioriterede kom med videre til TOWS. Det var styrkerne S1–S3, svaghederne W2–W3, mulighederne O1–O3 og truslerne T2–T4. For at holde strategierne skarpe parrede vi altid præcis ét internt forhold med præcis ét eksternt forhold.

De vigtigste strategier for projektet var de to WO-strategier, fordi de pegede direkte på vores MVP. Den første parrede det manglende digitale lager (W2) med den eksisterende efterspørgsel på bytte blandt samlerne (O2). Ved at bygge et internt kortlager med et REST API kunne PackMedOs få overblik over kortene og samtidig skabe grundlaget for en kundeportefølje og bytte i communityet. Den anden parrede de høje faste udgifter (W3) med de tilgængelige kort- og pris-API'er (O3). I stedet for at betale ca. 400 kr. om måneden for en færdig kort-app kunne PackMedOs koble deres eget kortlager op på gratis, eksterne API'er.

Blandt SO-strategierne handlede den ene om at bruge de to værters dynamik og tætte dialog med chatten (S1) til at skille sig ud fra de ca. seks danske konkurrenter, der ofte streamer alene og har mere fokus på salg (O1). Den anden pegede længere frem: Fordi kundernes kort allerede lå hos PackMedOs, og kunderne havde stor tillid til opbevaringen (S2), kunne virksomheden på sigt tilbyde at købe kortene mod store credit og dermed holde kundernes efterspørgsel på at sælge og bytte (O2) inde i deres egen webshop. Den strategi placerede vi i LEAP.

ST-strategierne handlede om at beskytte PackMedOs mod konkurrencen. Den gratis opbevaring kombineret med en digital portefølje (S2) kunne gøre det sværere for kunderne at skifte til billigere pakker i Bilka eller på Cardmarket (T3). Det blev udgangspunktet for vores arbejde med mønstret Gravity Creators. Konkurrenterne kunne kopiere hjemmesiden og koncepterne (T2), men ikke kemien mellem Jonas og Lars (S1). Og fordi Twitch og skat tager hovedparten af indtægterne fra subs (T4), gav det mening at fortsætte med at bruge Twitch-pengene på giveaways til communityet (S3) og flytte selve salget over i webshoppen. Endelig pegede WT-strategien på, at et internt kortlager (W2) også gav et forspring, der var svært at kopiere (T2). Konkurrenterne kunne se og efterligne alt, hvad der skete på streamen, men ikke det system, der lå bag.

Tilsammen pegede strategierne på det samme: et internt digitalt kortlager uden dyre licenser, som giver ejerne overblik i dag og lægger fundamentet for kundeportefølje, bytte og store credit i fremtiden.

##### **Kundernes perspektiv**

Med Value Proposition Canvas undersøgte vi, om løsningen passede til det, kunderne faktisk gik op i. Kundeprofilen viste, at de vigtigste jobs var at opleve spændingen ved en live-åbning, at være en del af et dansk Pokémon-community og at spare fragt ved at samle kortene til bunke. Kundernes pains var bl.a. manglende overblik over egne kort på lager, risikoen for at kort blev forvekslet eller glemt ved manuel håndtering og høje fragtomkostninger ved hyppige forsendelser.


Link: https://www.figma.com/board/fFVJd9WeeZbbPB8pKD1TII/Eksamensprojekt?node-id=124-8903&t=1OWWJOpkhrhmogxr-1

Valideringen ved interviewet nuancerede billedet. Kunderne gik først og fremmest op i communityet og live-oplevelsen, og det var kun en sjælden gang, at de spurgte, hvad de havde liggende. Det betød, at vores løsning ikke ændrede selve værditilbuddet, men styrkede leveringen af det: Når hvert kort bliver registreret på kunde og ordre, bliver den trygge opbevaring endnu mere tryg. Kundeporteføljen og muligheden for bytte og store credit blev derfor placeret som fremtidige gain creators. Datamodellen og API'et er forberedt til dem, men de bliver ikke vist for kunden i MVP'en.

##### **Business Model Patterns**


Link: https://www.figma.com/board/fFVJd9WeeZbbPB8pKD1TII/Eksamensprojekt?node-id=130-5702&t=1OWWJOpkhrhmogxr-1

Med Business Model Patterns undersøgte vi, hvordan løsningen ændrede forretningsmodellen og ikke kun processerne. I dag brugte PackMedOs delvist mønstret Gravity Creators, hvor en virksomhed holder på kunderne ved at gøre det besværligt at skifte. Den gratis opbevaring betød, at kunderne kunne vente med at købe fragt, til de havde samlet nok kort. Men lock-in'et var begrænset, fordi kunden selv skulle holde styr på, hvad der lå hos PackMedOs.

Vi valgte at fokusere på netop dette mønster, fordi det var her, PackMedOs havde det største potentiale. Når kortene bliver registreret digitalt, kan PackMedOs på sigt vise kunden en portefølje over sine opbevarede kort. Det fjerner den største ulempe ved at lade kortene blive liggende. En stor del af glæden ved Pokémon-kort handler om at se og følge sin samling, så med et digitalt overblik mister kunden reelt kun det at holde kortet i hånden. Hvis kunderne senere kan bytte kort med hinanden eller sælge dem for store credit, bliver det endnu mere værdifuldt at have kortene liggende hos PackMedOs. Det er en fordel, man kun får ved at købe pakker hos dem, og det giver en stærkere og mere varig fastholdelse (S2 og T3).

Løsningen styrkede også mønstret Activity Differentiators. PackMedOs åbnede allerede pakkerne først, når kunden havde betalt, men den manuelle håndtering af lageret skabte spild. Med digital registrering forsvinder det manuelle dobbelttjek (W2 og O2). Derudover kom et nyt mønster til, Cost Differentiators i form af Technologists, fordi løsningen kører lokalt i Docker og bruger gratis værktøjer og åbne API'er i stedet for dyre abonnementer (W3 og O3).

##### **Den fremtidige forretningsmodel**

Resultaterne fra TOWS, VPC og BMP blev samlet i BMC TO-BE. Vi skelnede mellem TO-BE, som er det, vores løsning gør muligt, og LEAP, som er et større spring, virksomheden kan tage senere.

I TO-BE kom der nye elementer i flere af byggeklodserne. Under nøgleaktiviteter kom digital kortregistrering og drift af lagersystemet, og under nøgleressourcer kom selve kortlageret med database, REST API og kortscanner. Pokémon TCG API'et blev en ny nøglepartner til kortdata. I værditilbuddet tilføjede vi hurtig kortregistrering efter åbningen og et digitalt overblik over de opbevarede kort. Under kunderelationer og kanaler beskrev vi en kundeportefølje på hjemmesiden, som bygger på data fra kortlageret. Indtægten ændrede sig ikke direkte, men vi forventede, at overblikket over tid ville give flere genkøb og større loyalitet.

LEAP-perspektivet byggede på de idéer, ejerne selv kom med ved første møde: bytte mellem kunder mod et gebyr, auktion og opkøb af kort for store credit. Det kræver bl.a. brugerkonti, en saldo for store credit, prisopslag i realtid og et nyt kundesegment af samlere, der vil bytte og sælge. Til gengæld kan det give nye indtægter fra gebyrer og videresalg. Fordi ejerskabet allerede bliver registreret på kortene i vores løsning, er et bytte blot en ændring i data. Kortet bliver liggende i samme pose. Vores MVP er derfor ikke kun en løsning på dagens problem, men også det fundament, som LEAP-scenariet kan bygges på.


**5.2 Optimerede processer og gap-analyse**

Gap-analysen sammenligner den nuværende proces, som den er kortlagt i SIPOC, BPMN AS-IS, waste-analysen og vurderingen af digital modenhed, med den ønskede tilstand i TO-BE. Vi har opdelt analysen i syv områder, og for hvert område har vi beskrevet, hvilken type gap der skal lukkes, og hvilket tiltag der lukker det. Det første er et datagap i registreringen af ordre og kort (A). Kortene registreres slet ikke digitalt, og posen mærkes i hånden med navn, Twitch-navn og ordrenummer, selvom oplysningerne allerede findes i Shopify. I TO-BE hentes ordren automatisk, og hver pose får et Inventar ID. Det hænger tæt sammen med et kontrolgap (B), fordi kortene i dag dobbelttjekkes op til ti gange, og trygheden udelukkende hviler på manuel kontrol. I stedet bekræfter systemet, at kortene hører til den rigtige pose og ordre. Lageroverblikket rummer et overbliksgap (C), da ejerskabet er bundet til den fysiske kasse, og ejerne ikke ved, hvor mange kort og kunder der ligger på lager. Det lukkes ved at registrere ejerskabet logisk på det enkelte kort. Forsendelse og donation har et procesgap (D), fordi kassen skal findes manuelt, og der ikke er sporbarhed på, hvad der er sendt eller doneret. I TO-BE findes posen via Inventar ID, og status opdateres til sendt eller doneret. Kunderne kan ikke se deres opbevarede kort, hvilket er et synlighedsgap (E), som lukkes med et API, der kan levere kundens kort. Bytte og store credit udgør et kapabilitetsgap (F), da ingen af delene er mulige uden digitalt ejerskab. Endelig er der et integrationsgap (G), fordi kortdata i dag ikke har nogen ejer. Kortlageret bliver derfor Source of Truth for kort og ejerskab og henter ordrer fra Shopify uden at ændre køsystemet.


Gapsene er både tekniske og organisatoriske. De tekniske gaps (A, E, F og G) handler om manglende data og integration, mens de organisatoriske (B, C og D) handler om arbejdsgange, der i dag hviler på hukommelse og gentagen kontrol. Alle gaps peger dog tilbage på samme rodårsag: der findes intet digitalt register over kortene, og ejerskabet er bundet til den fysiske placering. MVP'en lukker derfor gap A–E og G med ét kortlager baseret på poser og logisk ejerskab, og gap F lukkes med forretningslogik, API og en brugerflade til bytte og opkøb for store credit.

BPMN 2.0 TO-BE består af to processer (se figur X og Y). Den første, Køb af pakke, er en kopi af AS-IS-modellen, hvor nye og ændrede elementer er markeret med grønt. Ordre og kunde oprettes automatisk i kortlageret fra Shopify, så data findes, før streamen starter. Den håndskrevne mærkning erstattes af en label med Inventar ID, og hvert kort registreres på posen under streamen og klassificeres automatisk som hit eller bulk ud fra en konfigurerbar grænse på 10 kr. Systemets bekræftelse erstatter de gentagne dobbelttjek, som waste-analysen udpegede som det største spild. Til sidst lægges posen i den nyeste åbne kasse efter Inventar ID i stedet for at blive sorteret alfabetisk efter kunde, og placeringen registreres ikke, fordi kassen kan udledes af det fortløbende nummer. Køsystemet, OBS-overlayet, live-åbningen og fragtkøbet er uændrede, da de virker i dag. 


Den anden proces, Ændring af ejerskab, er ny og starter dage eller uger efter streamen med kundens anmodning. En gateway afgør, om kortene skal forlade lageret. Ved bytte eller salg for store credit opdateres kun ejerskabet i systemet, uden fysisk håndtering. Ved forsendelse eller donation dannes en plukliste grupperet efter Inventar ID, kun de relevante kort udtages, og en tom pose markeres automatisk EMPTY. Samlet løfter TO-BE registrering, lager og kundeoverblik fra modenhedsniveau 1 til 2–3, og gevinsten er først og fremmest overblik og tryghed snarere end tid, da efterarbejdet i dag kun tager ca. 20 minutter pr. stream.


**5.3 Kravspecifikation og domænemodellering**

Kravene er udledt direkte af gap-analysen, BPMN TO-BE, waste-analysen og ekspertinterviewet, og hvert funktionelt krav er koblet til det gap, det lukker. Det giver sporbarhed fra forretningsproblem til krav og videre til kode. Kravlisten indeholder elleve funktionelle krav (FR-02–FR-13). De dækker automatisk ordrehentning fra en simuleret Shopify-API (FR-02), oprettelse af poser med fortløbende Inventar ID og label (FR-03) og registrering af kort i den aktive pose (FR-04) med lokal kortgenkendelse og manuel fallback (FR-13). Dertil kommer implicit fysisk placering (FR-06), søgning og lageroverblik (FR-07 og FR-08), forsendelse, donation og plukliste (FR-09) samt funktioner til kundeportefølje, anmodninger, bytte og store credit (FR-10–FR-12). De otte ikke-funktionelle krav (NFR-01–NFR-08) samler sig om tre kvalitetsattributter. Den første er brugbarhed under stream, hvor løsningen skal kunne bruges i et browservindue ved siden af OBS uden at forstyrre streamen. Den anden er sikkerhed med JWT-login, roller, dataminimering til fornavn og forbogstav og secrets i .env. Den tredje er pålidelighed, hvor intet ejerskifte må ske uden log, data skal overleve genstart, og kort skal kunne registreres manuelt, hvis scanner eller prisopslag fejler. Skalerbarhed er bevidst fravalgt, da en stor dag er 17 pakker, og ejerne ikke ønsker at vokse.


Kravene er omsat til tolv user stories (US-01–US-12) efter Three Cs-princippet. Hver story er skrevet som to Given–When–Then-scenarier: en happy path og et fejl- eller grænsetilfælde. I US-03 lyder happy path eksempelvis, at givet en valgt aktiv pose og et scannet kort, når API'et modtager kortets universelle ID, så oprettes kortet med status IN\_VAULT. Fejltilfældet sikrer, at hvis ingen aktiv pose er valgt, returneres en tydelig fejl, og intet kort oprettes. US-08 sikrer tilsvarende, at et kort, der allerede er låst eller afsendt, afvises med 409 Conflict, så det ikke kan indgå i to modstridende anmodninger. Prioriteringen er lavet med MoSCoW. Ti stories er Must (US-01–US-09 og US-12) og udgør MVP'en, der dækker ordreimport, poser, registrering, placering, søgning, overblik, anmodninger, forsendelse og adgangskontrol. Donation i US-09 er Should, og det samme gælder kundeporteføljen (US-10) og bytte og store credit (US-11), som i den oprindelige afgrænsning kun skulle findes i backend. Won't omfatter OBS-overlay med trukne kort, automatisk valg af ordre fra køsystemet samt dashboards og KPI'er, som ejerne bevidst har fravalgt.


Domænemodellen (se figur X) beskriver forretningens begreber i brugernes eget sprog uden datatyper: Kunde, Ordre, Pose, Fysisk Kort, Korttype, Ejerskabshændelse, Forsendelse og Plukkelinje. Bruger er generaliseret til Kunde, Medarbejder og Systemkonto, så både kunder og virksomhedens systemkonti kan eje kort. Modellen fastlægger tre centrale forretningsregler. Ejerskabet ligger på det fysiske kort og ikke på posen, så én pose kan have flere ejere. Markedsprisen ligger på korttypen og ikke på det enkelte kort. Og posen har ingen placering, fordi det fortløbende Inventar ID bestemmer kassen. Plukkelinje er modelleret som associationsklasse mellem Forsendelse og Fysisk Kort, fordi plukketidspunktet hører til koblingen og hverken til forsendelsen eller kortet alene. 


Klassediagrammet (se figur Y) oversætter domænemodellen til software med datatyper, synlighed og tilstande som enumerationcs, fx CardStatus og ShipmentStatus. Når det holdes op mod Spec Kits data-model.md, fremgår de bevidste designvalg: generaliseringen af Bruger er fladet ud til én users-tabel med en role-kolonne (single table inheritance), og tekniske felter som pris-cachens tidsstempel og Shopifys ordre-id er tilføjet for henholdsvis 30-minutters cache og dubletfri synkronisering.

Datamodellen i klassediagrammet og databasen er designet, så bytte og opkøb for store credit kan tilføjes uden at ændre strukturen. Fordi ejerskabet ligger i feltet current\_owner\_id på det enkelte kort, er et bytte blot et ejerskifte uden fysisk håndtering. Systemkontiene SYSTEM\_COMPANY og SYSTEM\_DONATION sikrer, at et kort aldrig står uden ejer, så et opkøb er en overdragelse til virksomhedens konto. Brugeren har desuden et store\_credit-felt, statussen LOCKED\_IN\_TRADE understøtter bytte i to trin, og ejerskabsloggen har allerede hændelsestyperne TRADE og BUYBACK. Endelig gør prisen på korttypen det muligt senere at basere opkøb på live-markedspriser. Forberedelsen holdt i praksis, da vi kunne bygge forretningslogikken til bytte og opkøb uden ændringer i datamodellen.



#### 5.4 Målarkitektur og kvalitetsattributter

##### Kvalitetsattributter

Som nævnt i afsnit 5.3 har vi prioriteret tre kvalitetsattributter. Den første er brugbarhed og performance, hvor målet er, at systemet fungerer gnidningsfrit under en live-stream uden at forsinke arbejdsgangen. Her bruger vi en sætlås, hvor systemet på forhånd får at vide, hvilket sæt pakken tilhører, så det ikke skal lede blandt lige så mange kort. Ligeledes har vi en pris-cache over kortenes værdi, som forbliver varm i 30 minutter, hvilket minimerer antallet af eksterne API-kald under streamen. Det målbare krav er en svartid på under 2 sekunder (mål under 500 ms lokalt) og 0 % fejlregistreringer på tværs af sæt.


Vores anden kvalitetsattribut er fejltolerance (graceful degradation), som sikrer, at streamen kan fortsætte, selv hvis kortscanneren eller det eksterne pris-API fejler. Hvis systemet ikke er fuldstændig sikkert på, hvilket kort der scannes (fx ved uskarpe billeder), gemmes det ikke i databasen; i stedet kan streameren hurtigt slå kortet op og registrere det manuelt fra det aktive sæt. Hvis et eksternt API-kald til kortets værdi er langsommere end timeout-grænsen på 2,5 sekunder eller fejler, falder systemet tilbage til den cachede værdi – eller til manuel hit-markering, hvis der ingen cache findes. De målbare krav er her maks. 2,5 sekunders timeout, 0 falske registreringer fra uskarpe billeder, og at 100 % af kortene kan registreres manuelt.


Den tredje kvalitetsattribut er dataintegritet (ACID) og sikkerhed (RBAC), som både skaber tryghed i den daglige drift og udgør fundamentet for fremtidige LEAP-funktioner som bytte og store credit. Der må ikke opstå halve opdateringer ved ejerskifte, og brugere må ikke kunne tilgå funktioner eller kort, de ikke har rettigheder til (uddybes i afsnit 6.3 og 6.5). De målbare krav er derfor 100 % konsistens mellem card\_items, store\_credit og ownership\_logs samt 0 uautoriserede handlinger eller lækkede fremmede kort.


##### 3-lagsarkitektur

Vi har opbygget backenden i en 3-lags arkitektur (Python/FastAPI). Udover at opgavebeskrivelsen lægger op til netop denne arkitektur, er den et stærkt valg her, fordi den giver en klar ansvarsfordeling, gør forretningslogikken nem at teste og er enkel at drifte lokalt i Docker.


I koden (backend/src/vault/) er lagene opdelt således:


- Præsentationslaget (presentation/): Håndterer kun HTTP i form af FastAPI-routes, Pydantic-validering af input/output og JWT/RBAC-tjek.
- Forretningslaget (application/ og domain/): Det midterste lag er delt i to mapper: application/ styrer arbejdsgange og transaktioner, mens domain/ rummer modeller, forretningsregler (fx hit/bulk-grænse og GDPR-navneregler) og porte i ren Python uden afhængigheder til web-framework eller database.
- Persistenslaget (persistence/): Håndterer SQL-forespørgelser til PostgreSQL samt eksterne API-kald.


Lagene må ikke springe hinanden over, og afhængighederne peger kun nedad – presentation/ og persistence/ taler altså aldrig direkte sammen. Det gør forretningsreglerne nemme at unit-teste isoleret, og en automatisk import-test i pytest verificerer løbende, at laggrænserne overholdes.


##### Ports & Adapters

Som fastlagt i afsnit 4.4 må vi ikke ændre PackMedOs' eksisterende systemer. Alle eksterne integrationer er derfor isoleret bag grænseflader (porte) i domain/ports.py med tilhørende adaptere i persistence/adapters/ (ShopifyHttpAdapter til ordrer og PokemonTcgPricingAdapter til kortpriser). Kortscanneren (scanner\_adapter/) kører som en selvstændig lokal klientproces, der kun taler med backenden via REST API, hvilket isolerer både kameraadgang og AGPL-3.0-licensen. Hvis PackMedOs senere skifter til rigtig Shopify, et andet pris-API eller en ny scanner, skal kun den enkelte adapter eller klient ændres – domain/ og application/ forbliver helt uberørte.

##### Arkitekturdiagram


Figur X viser systemets samlede komponenter og kommunikationsveje. Et konkret kald – registrering af et kort under stream via POST /api/v1/stream/cards – forløber sådan her:

- **Klient (browser-UI eller scanner\_adapter):** Sender kort-ID og Bearer JWT til backenden.
- **presentation/:** Validerer JWT (401), tjekker ADMIN-rolle (403) og input via Pydantic (422).
- **application/ & domain/:** Tjekker aktiv pose og sætlås (409 ved forkert sæt), henter pris fra 30-min. cache (eller CardPricingPort med 2,5 s timeout/fallback) og afgør deterministisk, om kortet er et *Hit* eller *Bulk*.
- **persistence/ (PostgreSQL):** Låser aktiv pose i én ACID-transaktion, gemmer kortet i card\_items (IN\_VAULT) og skriver INIT i ownership\_logs.
- **Svar tilbage (presentation/):** Returnerer 201 Created med det gemte kort og hit-status til brugeren.


Figur 


- **5.5 Tværfaglig delkonklusion (TO-BE)** *(ca. 0,5 side)*
    - Overgang fra design og krav til selve realiseringen.

---



## 6. Realisering med SDD

### 6.1 Udvikling m. GitHub Spec Kit, prompts og AI-ejerskab 

Til at bygge systemet ud fra vores krav og målarkitektur (afsnit 5) har vi brugt GitHub Spec Kit. Inden vi gik i gang med selve koden, samlede vi alt vores forarbejde i vores GitHub-repository. Her lå eksamensopgaven, materialet fra alle tre fag og markdown-kopier af vores modeller, kravliste og user stories fra FigJam. På den måde havde både gruppen og AI-agenter en samlet intern source of truth, så vi hele tiden kunne henvise til de samme dokumenter af vores forrige arbejde.


Vi arbejdede igennem Spec-Kits faste faser fra constitution til *tasks* før vi begyndte at implementere kode. I constitution-fasen skrev vi ni faste regler ned, der blandt andet slog fast, at systemet skulle bygges med 3-lags arkitektur, baseret på Python og PostgreSQL. Herefter brugte vi specify og clarify-faserne til at omsætte vores kravliste og user stories til en samlet specifikation i spec.md, hvor vi fik afklaret de åbne spørgsmål undervejs. I plan-fasen blev kravene oversat til den tekniske systemplan, datamodellen og API-kontrakten (swagger.json). Til sidst blev planen til 73 implementeringsopgaver i *tasks.md*.


Vi ville ikke bare køre hele projektet igennem på de største og dyreste AI-modeller. Derfor lavede vi en *ModelsForTasks.md*, hvor vi fordelte opgaverne efter, hvor svære og risikable de var, samt en implementeringsplan, der angav, hvis nogle lettere tasks i rækkefølge kunne udføres i samme prompt. Ud af de 73 oprindelige opgaver kunne 48 (ca. 66 %) laves med lettere/billigere modeller som Gemini 4 Hydrogen og Neon, fordi de handlede om mappestruktur, standardkode og brugerflader. De sidste 25 opgaver (ca. 34 %) handlede om mere følsomme ting som databasemodel, ACID-transaktioner, sikkerhed og den afsluttende test på tværs af containere, hvor den tungere model 4 Carbon bruges. Den sparede både tid og ressourcer, samtidig med at vi holdt kvaliteten høj.


Undervejs har vi gemt vores vigtigste prompts og beslutninger i *prompt\_log.md*. Det var vigtigt for os at have prompts, der viser hvordan vi styrer dens arbejde, f.eks. her hvor vi lavede constitution, der forklarede vores repo og dens mappestruktur, og hvordan vi i forvejen har lavet en masse forarbejde som den skal tage til sig:


*"Please read through all material for the project.* 

*The assignment is found in @\[eksamensarbejde/Teacher\].* 

*All the groups prep-work is located in @\[eksamensarbejde/team\] and context to all our subjects is in @\[eksamensarbejde/fag\].* 

*Look at @\[eksamensarbejde/team/systemudvikling/kravliste.md\] for specifications. Don't make any decisions without consulting us."*



Med den prompt undgik vi vibe coding-artefakter, som kommer af manglende kontekst, overladt ansvar og gættearbejde til en AI-Agent. Agenten skulle først læse hele vores kontekst, og vi promptede den til at stoppe og spørge når den var i tvivl, så den ikke traf beslutninger uden os. Det samme gjorde vi i specify-fasen, hvor vi bad den bygge ***spec.md*** ud fra vores egen kravliste og user\_stories og derefter rettede vi ind med: 


    *"Streamer er også en 'ADMIN' rolle i MVP, så slet STREAMER og gør det til ADMIN."*


Det var netop et af de steder, hvor vi valgte at gå imod AI'ens forslag. Agenten foreslog at vente med at vælge database til plan-fasen, og den foreslog en separat STREAMER-rolle ved siden af ADMIN. Begge dele lavede vi om. Vi valgte at låse projektet til PostgreSQL allerede i constitution.md, så vi var sikre på at den fulgte 3-lags arkitekturen og havde styr på de SQL-baserede transaktioner fra starten. Og vi droppede STREAMER som en adgangs-specificeret rolle, fordi PackMedOs kun drives af Jonas og Lars. En ekstra intern rolle ville bare gøre systemet mere besværligt uden at give reel værdi, mens vi stadig holder systemets adgang adskilt mellem ADMIN- og CUSTOMER-rollerne. Hver gang agenten kom med forslag, tjekkede vi dem op mod kravliste.md, pensum i softwarearkitektur for at sikre, at produktet der implementeres ikke drifter væk fra vores vision.


Hvis vi skal pege på den største svaghed i vores arkitektur i dag, er det de eksterne dele, som kører uden for Docker. Kortscanneren og kamerabilledet kører lokalt på værtens maskine på grund af kameraadgang og licenser, og vi har kun testet mod en simuleret Shopify-API og cachede priser fra Cardmarket, ikke under en rigtig livestream. Vi har dog bygget løsningen med Ports & Adapters og manuel fallback, så streamerne stadig kan registrere kort i hånden, hvis scanneren eller et eksternt API fejler.


### 6.2 REST API-design og API-kontrakt

Systemets backend udstiller et REST API, hvor URL'erne er bygget op om navneord i flertal og følger de faste HTTP-metoder som GET til at hente, POST til at oprette, PATCH til opdatering og DELETE til sletning af data.


Et konkret eksempel er “*POST /api/v1/bags/{inventar\_id}/cards”*, som registrerer et nyt kort i en bestemt pose. Her vises relationen direkte mellem posen og kortet, og *POST* bruges, fordi der oprettes nye data. Endpointet bruger statuskoder til at give klienten klart svar: *201 Created*, når kortet er gemt, *400* eller *422* ved ugyldigt input, *401* ved manglende eller ugyldig token, *403* hvis brugeren ikke har ADMIN-rolle, *404* hvis posen eller korttypen ikke findes, og *409 Conflict*, hvis en forretningsregel brydes (f.eks. hvis kortet ikke matcher den aktive sætlås, eller posen er lukket).


API'et bruges primært af vores egen interne web-frontend, som Jonas og Lars bruger under stream og på lageret, samt af den lokale kortscanner, der sender scannede kort ind til den aktive pose via *POST /api/v1/stream/cards*. Derudover udstiller API'et kundevendte endpoints til fremtidige funktioner på webshoppen, som ikke indgår i den interne frontend. Det gælder kundeporteføljen (*GET /api/v1/users/{user\_id}/cards*), anmodninger om forsendelse og salg til store credit (*POST /api/v1/requests*) samt bytte mellem kunder (*POST /api/v1/trade-proposals*). 


For at kunne teste og demonstrere hele kundeflowet har vi lavet */shop.html* som et simpelt udviklingsværktøj, der simulerer en kundeside og kalder de rigtige endpoints til nye ordrer, portefølje, forsendelsesanmodninger, bytte og salg til store credit, så vi kunne bekræfte handlingerne virker og kan aflæses i den interne admin frontend.


Hele API-kontrakten er dokumenteret i OpenAPI-format i *spec/swagger.json* og kan tilgås og testes direkte i FastAPIs indbyggede Swagger UI. For at sikre, at dokumentationen og koden altid stemmer overens, kører der en automatisk kontrakttest, der sammenligner *spec/swagger.json* med det skema FastAPI selv genererer.


Alle endpoints er versioneret med */api/v1/*. Mindre udvidelser som nye valgfrie felter kan tilføjes direkte i v1, mens større ændringer håndteres ved at oprette */api/v2/,* så eksisterende klienter fortsat kan virke med v1.


### 6.3 Data, databasevalg og Source of Truth

Vi har valgt en relationel database (PostgreSQL 16) frem for en dokumentdatabase, da systemet kræver stærk datakonsistens, og dataen har faste relationer mellem kunder, ordrer, ordrelinjer, poser, kort, forsendelser og ejerskabslog. Med Postgres får vi ACID-transaktioner, så et ejerskifte og log-førsel altid gennemføres i én transaktion, så alle queries alle gennemføres korrekt, for de er gyldige. Det samme kort kan derfor ikke sendes eller byttes væk to gange.


Der er en klar opdeling af source of truth mellem systemerne. Shopify ejer salg, betaling og kundeordrer, som kortlageret kun læser ind uden at ændre i webshoppen. Kortlageret er derimod source of truth for alt efter pakkeåbningen som poser, fysiske kort, nuværende ejer, ejerskabslog, forsendelser og store credit. Eksterne API'er bruges kun som kilde til kortdata og markedspriser, som caches lokalt.


Database containeren gemmer alle data i en lokal persistent “Docker volume”. Data overlever derfor både genstart og nedlukning af containerne og slettes kun, hvis vi manuelt sletter volume (*docker compose down -v)*.

### 6.4 Infrastruktur, Docker, netværk og drift

Vores produkt er et 3-lags system pakket i Docker og det hele startes op med en enkelt “docker compose up” kommando. Hele vores docker-compose.yml kan ses i bilag. Systemet har 5 containere:

1. “frontend” (nginx)
1. “backend” (python)
1. “db” (PostgreSQL 16)
1. “shopify-mock” (simulerer webshoppens API)
1. “swagger-ui” (API kontrakt)
- Der er også en valgfri “seed” container (*docker compose run --rm --build seed*) som fylder databasen med demodata til test af features og user stories.


Når man kører docker compose up, opretter Docker et fælles internt netværk, hvor containerne finder hinanden via deres navne. backend taler f.eks. med databasen på *db:5432* og ordrekilden på *http://shopify-mock:8001*. På maskinen der kører containerne, er kun de nødvendige porte åbne: 8080 (frontend), 8000 (backend), 8081 (Swagger UI) og 8001 (Shopify-mock). Databaseporten 5432 er kun eksponeret internt i Docker-netværket. Opstartsrækkefølgen styres med *depends\_on* og *pg\_isready* på databasen, så backend først starter, når databasen er klar til forbindelser, og frontend starter efter backend.


Netværk og eksterne tjenester kan fejle, så systemet er designet til at håndtere udfald kontrolleret. Hvis databasen ikke svarer, melder */api/v1/health 503 Service Unavailable*. Svarer Shopify-mock ikke med ordrestatus under en synkronisering, returneres *502 Bad Gateway* med en tydelig besked, mens eksisterende ordrer og lagerdata forbliver urørte. Hvis pris-API'et eller den lokale kortscanner falder ud under en stream, går systemet ikke i stå, fordi systemet falder tilbage på cachede priser og manuel kortregistrering i streamer-frontend.


I vores MVP har vi valgt lokal drift frem for cloud. PackMedOs drives som et hobbyprojekt af to personer fra samme lokale setup med kamera og labelprinter, og ejerne vil undgå faste udgifter til hosting og abonnementer. Lokal drift i Docker er gratis og giver lav forsinkelse til det lokale udstyr samt at det holder data internt. 

Systemet kan senere flyttes i skyen, da hele applikationen er bygget af containere, hvis de f.eks. vil åbne kundeporteføljen og byttefunktionen op for eksterne brugere.

### 6.5 Sikkerhed og secrets

Alle følsomme værdier (*POSTGRES\_PASSWORD*, *JWT\_SECRET* og *ADMIN\_PASSWORD*) ligger samlet i en lokal *.env* fil. Filen står i *.gitignore*, så der hverken ligger secrets i kildekoden, i git-historikken eller i *docker-compose.yml*. I vores GitHub repository ligger der kun en *.env.example*, som skal udfyldes og omdøbes for at systemet virker. Dette gør at kun personer med direkte adgang til driftsmaskinen kan læse filen. Hvis en secret ved fejl bliver pushet i vores git repo, er den permanent i git historikken og secrets skal “roteres”, altså slettes permanent og udskiftes lokalt i *.env*.   


Systemet håndterer og skelner mellem autentificering (hvem er brugeren) og autorisation (hvad må brugeren). Brugere logger ind via *POST /api/v1/auth/tokens* med adgangskoder og får udstedt en JWT-token. Mangler der en gyldig token på et beskyttet endpoint, returnerer API *401 Unauthorized*. Er brugeren logget ind, men mangler rettigheder til handlinger, returneres *403 Forbidden*.


Adgang styres med RBAC (Role Based Access Control), i MVP har vi 2 interne målgrupper, Jonas og Lars har begge eget login, men samme *ADMIN*-rolle til systemet, da de begge har ansvar for driften med streamer- og lagerværktøjerne. Kunder har derimod en *CUSTOMER*-rolle og har kun adgang til at se deres egne kort og oprette anmodninger som byt af egne kort og sælge sine egne kort til store credit, hvis et kald til en ADMIN beskyttet endpoint (f.eks. */api/v1/stream/cards* som putter et angivet kort i lagerposen) skulle ske med en JWT-token tilhørende en *CUSTOMER*-rolle, vil handlingen blokeres med en *403 Forbidden* fejlkode.


---

## 7. Implementering, iteration og kvalitetssikring *(ca. 3–3,5 sider)* — \[SU + SWA/ITI\]

- **7.1 Første version og converge-iteration \[SU\]** *(ca. 1,5 side)*
    - Hvad fungerede i første produkt, og hvilke fejl/mangler fandt I?
    - Brug af converge: hvordan I synkroniserede ændringer på tværs af specifikation, modeller og kode (fx blandede sæt, live-stream workflow, plukliste og kundesøgning).

**7.1 Første version og converge-iteration**

Den første version af systemet blev bygget fase for fase ud fra tasks.md. Hver user story blev lavet som en lodret skive gennem alle tre lag, så den virkede fra brugerfladen og helt ned i databasen. Vi startede med login, roller og revisionsspor, fordi alle senere endpoints skulle være beskyttet fra starten. Derefter byggede vi ordrehentningen fra webshoppen og oprettelse af poser med fortløbende Inventar ID og label. Så fulgte live-registrering af kort, søgning, lageroverblik, forsendelse og donation og til sidst kundeportefølje, bytte og opkøb. Den 3. december var alle 73 opgaver i den oprindelige plan gennemført. Den samlede validering i Docker gav 583 beståede tests, ingen fejlede, og én blev bevidst sprunget over, fordi den kræver kamerabiblioteker, som vi har holdt ude af backend. Hele kæden fra ordre til afsendt pakke virkede altså. En ordre blev hentet automatisk, og kundens navn blev anonymiseret efter vores GDPR-regel. Posen fik sit Inventar ID og en label, der kunne printes på Zebra-printeren, og kortene blev registreret med en ejer. Når det sidste kort i en pose var sendt, blev posen automatisk markeret som tom.

Allerede mens vi byggede, fandt testene fejl, som vi ellers nok ikke havde opdaget. Kontrakttesten sammenligner vores Swagger-dokumentation med det, FastAPI faktisk genererer. Den viste, at 14 endpoints i praksis kunne returnere en valideringsfejl, som ikke stod i kontrakten, og at health-endpointet manglede sin fejlkode. Vi gjorde ikke testen mindre streng. I stedet rettede vi koden og kontrakten, så de passer sammen 1:1. Et review af scanneradapteren viste desuden, at registreringen gik i stå ved midlertidige netværksfejl, og at installationsvejledningen til kortgenkendelsen var forkert. Det rettede vi med automatiske genforsøg og en opdateret vejledning.

De vigtigste mangler fandt vi dog først, da vi gennemgik hele produktet manuelt, som om vi selv stod i lageret og streamede. Systemet opfyldte kravene på papiret, men flere ting passede ikke til den måde, PackMedOs faktisk arbejder på. Den største fejl var, at en ordre kun kunne have ét sæt, selvom kunderne ofte køber pakker fra flere forskellige sæt i samme ordre. Det gav problemer med sætlåsen, fordi den skal følge den enkelte pakke og ikke hele ordren. Sætlåsen afviste også basis-energikort, selvom de ligger i næsten alle pakker. I streamerdelen krævede det for mange klik at komme fra ordre til aktiv pose, og der var intet live billede fra kameraet, så værten kunne ikke se, om kortet blev genkendt.

På lagersiden var der også flere problemer. Medarbejderen skulle indtaste lange tekniske ID'er for at oprette en anmodning, og lagervisningen var tom, indtil man søgte. Posens oprindelige ejer stod ingen steder, man kunne ikke se et korts ejerskabshistorik, og pluklisten lå nederst på siden, hvor den var nem at overse. Endelig var det uafklaret, hvad der skulle ske, hvis man oprettede flere poser end antallet af købte pakker.

Her brugte vi converge-trinnet i Spec Kit til at holde specifikation, modeller og kode synkroniseret. Vi rettede ikke direkte i koden. I stedet skrev vi fundene ind som en ny clarify-session i spec.md, hvor hver beslutning blev formuleret som et spørgsmål med et svar. Blandede sæt løste vi med en ny tabel til ordrelinjer, så hver linje i en ordre har sit eget sæt og antal pakker. Hver pose fik sit eget sæt, som automatisk sætter sætlåsen, når posen åbnes til stream. Energikort blev undtaget fra sætlåsen. Ved ekstra poser valgte vi en advarsel frem for en blokering, fordi der kan være gode grunde til en ekstra pose. Vi besluttede også at beholde låsningen af kort under et bytte, så det samme kort ikke kan byttes væk to gange.

Derefter fik plan.md en ny fase, data-model.md og API-kontrakten blev opdateret, og tasks.md fik 15 nye opgaver. Live-stream workflowet blev forenklet til én "Start stream"-visning. Her vælger værten en ordre og klikker på en pakke, hvorefter posen automatisk oprettes og aktiveres med label. Kortene vises i et grid med billeder og en fast bjælke til energikort, ved siden af kamerabilledet. Pluklisten blev lavet om til en popup, og kundesøgningen blev til en søgbar liste. Nu vælger medarbejderen kunde, pose og kort uden at skulle kende et eneste ID.

Det vigtige ved converge var rækkefølgen. Testene til ændringerne blev skrevet før koden, og vi havde en fast regel om, at eksisterende tests ikke måtte ændres, kun suppleres. På den måde kunne vi være sikre på, at de nye ændringer ikke ødelagde noget, der allerede virkede. Ændringerne i databasen blev lavet, så de kun tilføjer nye tabeller og felter, og der gik derfor ingen eksisterende data tabt. Resultatet er, at specifikation, plan, datamodel, kontrakt, tests og kode beskriver det samme system. I git-historikken kan man følge hver ændring tilbage til det fund i gennemgangen, der udløste den.

**7.2 Kvalitetssikring og "klar til produktion"**

**Teststrategi**

Hele projektet handlede om tryghed. Jonas og Lars dobbelttjekkede kortene op til ti gange, fordi de ikke havde andet at stole på end sig selv. Hvis kortlageret skulle erstatte de mange tjek, var det ikke nok, at det virkede, når vi selv klikkede rundt i det. Vi skulle kunne vise, at det virkede, og at det blev ved med at virke, når koden ændrede sig. Det blev ekstra vigtigt, fordi det var AI, der skrev koden.


Vi tilrettelagde derfor kvalitetssikringen efter V-modellen (Valente, 2024). Modellen kobler hvert niveau i specifikationen til et tilsvarende testniveau, så man både tjekker, at systemet er bygget rigtigt, og at det er det rigtige system, der er bygget. Det passede godt til Spec Kit, fordi vi allerede havde dokumenterne at teste op imod. Øverst lå forretningsbehovet fra interviewet og BPMN TO-BE, som vi validerede sammen med Jonas og Lars i brugeraccepttesten (afsnit 8). Kravspecifikationen og de 12 user stories testede vi som et samlet system, hvor hele løsningen kørte i Docker, og vi gik scenarierne igennem ét for ét med et fast sæt testdata. Arkitekturen og API-kontrakten testede vi med integrationstests, og nederst testede vi de enkelte forretningsregler med unittests.


En vigtig beslutning var, at testene blev skrevet ud fra acceptkriterierne, før koden blev skrevet. Vi skrev det ind i vores constitution, at hvert acceptkriterie skulle dækkes af mindst én automatiseret test, og at AI'en aldrig måtte ændre, hvad en test forventede, for at få den til at bestå, uden at vi havde godkendt det. Uden den regel kunne AI'en i princippet have "rettet sine egne lektier", så en fejl i koden i stedet blev til en fejl i testen. Given–When–Then-scenarierne fra user stories blev på den måde direkte til tests. Fejlscenariet i US-03, hvor intet kort må oprettes uden en aktiv pose, er et eksempel på det.



**Automatiserede tests**

Testene kørte i backend-containeren med én kommando, og ved den seneste fulde kørsel bestod alle 730 testcases. 

Unittestene tjekkede de regler, der ligger i domænelaget, fx grænsen mellem hit og bulk på 10 kr., grupperingen af pluklisten og sætlåsen under streamen. Fordi reglerne var skrevet uden afhængigheder til database og framework, kunne de testes hurtigt og isoleret. Integrationstestene gik et skridt videre og sendte rigtige kald til API'et, som blev gemt i en PostgreSQL-database. De kørte mod en separat testdatabase, så de aldrig rørte rigtige data. Her testede vi hele vejen fra klik til gemt data, fx at en Shopify-ordre ikke blev importeret to gange, at en pose automatisk blev markeret EMPTY, når det sidste kort var sendt, og at et bytte blev rullet helt tilbage, hvis noget gik galt midt i det.


**Sikkerhedstjek**

Vi testede sikkerheden på samme måde som funktionaliteten, så den ikke kun hvilede på, at vi havde skrevet koden rigtigt. Testene viste, at man ikke kunne komme ind uden at være logget ind (401), og at en kunde ikke kunne se andre kunders kort eller bruge medarbejdernes funktioner (403). De viste også, at man ikke kunne gætte sig til, hvilke e-mails der havde en konto, fordi forkert adgangskode og ukendt e-mail gav det samme svar.


Ejerskabsloggen var hjertet i løsningen, fordi den var det, der skulle erstatte ejernes hukommelse. Derfor lod vi ikke kun koden beskytte den. Databasen afviste selv alle forsøg på at ændre eller slette i loggen, og det testede vi. Selv en fejl i koden kunne altså ikke slette historikken. GDPR-reglen om kun at gemme fornavn og forbogstav testede vi med en række svære navne, fx dobbeltnavne, bindestreger og danske bogstaver.


Til sidst tjekkede vi, at ingen secrets var endt i Git repositoriet. Adgangskoder og nøgler lå kun i en .env-fil, som Git ignorerede, og da vi fik gennemsøgt hele historikken, fandt vi ingen spor af dem. 

Vi testede også, hvad brugeren oplevede, når noget gik galt. Når vi slog den simulerede Shopify fra, fik brugeren en tydelig fejlbesked, og de eksisterende data var urørte. Og når vi genstartede alle containere, var ordrer, poser, kort og log der stadig.


**Hvad testene ikke viser**

Tests kan vise, at de fejl, man har tænkt på, ikke er der, men ikke at der slet ingen fejl er. Vi var bevidste om nogle huller. Testene blev kørt manuelt og ikke automatisk ved hver ændring på GitHub, f.eks. ved integration af en CI/CD pipeline, frontenden havde ingen automatiserede tests, og vi tjekkede ikke de eksterne biblioteker for kendte sårbarheder, da det er out of scope. Løsningen brugte desuden HTTP og ikke HTTPS, hvilket vi accepterede, fordi den kun kørte på vores eget lokale netværk. Vigtigst var, at scanneren og prisopslaget kun var testet med simulerede data og ikke under en rigtig stream. Teknisk var løsningen klar, men den var ikke afprøvet i hverdagen.


**Go-live**

Når løsningen skulle tages i brug, ville vi overdrage den som GitHub-repositoriet med en vejledning til opsætning, drift og test. Jonas og Lars skulle selv lave nye adgangskoder og nøgler på deres computer, så intet fra udviklingen fulgte med i drift. Vi ville også gå "Start stream"-forløbet og lageret igennem sammen med dem, så de følte sig trygge ved at bruge det ved siden af OBS. Det var også vigtigt at forklare, at kommandoen til demodata aldrig måtte køres i drift, fordi den nulstiller lageret.


Driften var enkel, fordi løsningen kørte lokalt i Docker. Containerne startede selv igen efter et strømsvigt, og data lå gemt uden for containerne, så de overlevede en genstart. Det beskyttede dog ikke mod en ødelagt harddisk. Vi anbefaler derfor en backup af databasen efter hver stream, som blev gemt et andet sted end på computeren, og at de prøvede at gendanne en backup mindst én gang, så de vidste, at den virkede.


Vi anbefaler heller ikke, at håndmærkningen forsvandt fra den ene dag til den anden. I stedet skulle systemet køre ved siden af de håndmærkede poser i en pilotperiode på et par streams. Først når kortlageret og reolen havde stemt overens nogle gange, kunne de droppe mærkningen og de mange dobbelttjek. Trygheden skulle bygges op, ikke bare påstås.


Hvis noget gik galt, var det let at gå tilbage. Kortlageret ændrede ikke Shopify, e-conomic, OBS eller køsystemet, så hvis vores system fejlede under en stream, kunne streamen fortsætte som i dag, og kortene kunne registreres bagefter. Ved opdateringer skulle der først tages en backup, og hver version skulle mærkes i Git, så man kunne gå tilbage til den forrige version og gendanne data, hvis en opdatering gav problemer.


Samlet viste testene og sikkerhedstjekkene, at løsningen var teknisk klar til at blive taget i brug inden for MVP'ens rammer. Det, der manglede, var ikke teknisk, men praktisk: at den blev afprøvet under en rigtig stream, og det var netop det, en potentiel pilotperiod skulle bruges til. 

---

8. Validering med PackMedOs


Vi præsenterede løsningen for Jonas og Lars på over Discord  d. 11. december og lod dem selv prøve systemet med testdata, mens de tænkte højt.


Lars prøvede "Start kø"-forløbet, og det gjorde mest indtryk, at posen blev oprettet med label ved ét klik på pakken. Det erstattede den håndskrevne mærkning, som de bruger mest energi på. Scanneren genkendte almindelige kort, men havde problemer med ét holo-kort på grund af genskin fra ringlightet - men det lykkedes efter et par sekunder. Jonas var mest optaget af stemningen. Når et hit trækkes, vil han vise det til chatten først, og han var tryg, da han så, at kortene kunne registreres, inden posen lukkes, og ikke i selve øjeblikket. Han spurgte også, om trukne hits kunne vises som overlay i OBS, hvilket viser, at systemet på sigt også kan styrke selve streamen.


På lageret fandt Lars en pose via Inventar ID uden at kigge i kasserne, og listen over poser med lang liggetid erstattede noget, han i dag skal huske selv. Han foreslog, at kassens nummer kom på labelen. Lageroverblikket så de ikke som et dashboard, men som et svar på spørgsmålet om, hvad der egentlig ligger på lager. Da vi spurgte, om de ville stoppe med at dobbelttjekke, svarede han: "Vi tjekker nok stadig de første par gange, men hvis det passer hver gang, så stopper vi nok af os selv." Opkøb for store credit vakte størst interesse, mens de var lunkne over bytte, fordi mange kort kun er få øre værd.


Valideringen bekræftede, at værdien ligger i overblik og tryghed og ikke i sparet tid. Løsningen lukker den vigtigste svaghed (W2) uden at ændre oplevelsen på streamen, som kunderne betaler for. Vi anbefaler en pilotperiode, hvor systemet kører ved siden af de håndmærkede poser, med kassenummer på labelen. Derefter bør den rigtige Shopify kobles på, og mod LEAP bør opkøb for store credit komme før kundeportefølje og bytte.



---

## 9. Konklusion

Projektets hovedspørgsmål var, hvordan PackMedOs gennem et digitalt kortlager kan få overblik over lageret, reducere manuel mærkning og kontrol og skabe grundlag for bytte og opkøb af kort for store credit. Svaret er at gøre ejerskab til data i stedet for fysisk placering. Hvert åbnet kort registreres under streamen i en pose med et fortløbende Inventar ID, der er koblet til kunde og Shopify-ordre, og alle senere ejerskift skrives i en ejerskabslog, der ikke kan ændres eller slettes. Dermed kan ejerne se, hvilke kort og kunder der ligger på lager, uden at åbne kasserne. Analysen viser samtidig, at gevinsten først og fremmest er overblik og tryghed og ikke tidsbesparelse, da efterarbejdet i dag kun tager ca. 20 minutter pr. stream.

**Forretningsdesign og Analytics.** Omverdensanalysen og SWOT-analysen viste en stærk frontstage med to værter, et aktivt community og gratis opbevaring, men en manuel backstage, hvor det manglende digitale lager (W2) er den vigtigste svaghed. TOWS-matricen pegede på WO-strategien W2 + O2 som projektets kerne. VPC-valideringen viste, at kunderne først og fremmest går op i community og live-oplevelsen, så løsningen styrker leveringen af det eksisterende værditilbud frem for at skabe et nyt. BMC TO-BE og Business Model Patterns viser, at kortlageret ikke ændrer kernen i forretningsmodellen, men styrker den: Gravity Creators udvikles fra fysisk til digital fastholdelse, og Efficiency Disruptors tilføjes, uden at det, kunderne betaler for, ændres (underspørgsmål 1). SIPOC, BPMN AS-IS og waste-analysen viste, at spildet ligger i manuel mærkning af poser, op til ti dobbelttjek og et lager uden register. Den digitale modenhed er skæv: niveau 3 for salg og ordrekø, men niveau 1 for alt, der sker efter åbningen (underspørgsmål 2). Gap-analysen førte alle gaps tilbage til én rodårsag: der findes intet digitalt register over kortene, og ejerskabet er bundet til den fysiske placering. TO-BE-processen lukker gap A–E og G med et kortlager baseret på poser og logisk ejerskab (underspørgsmål 3).

**Systemudvikling.** Brugerrejsen viste, at de største pains opstår i håndmærkningen og dobbelttjekket af poserne, og når en pose skal findes i reolen. Det sker også en sjælden gang, at kunder spørger i chatten om deres kort, og så må værterne afbryde streamen for at lede i kassen. Moment of Truth er det øjeblik, hvor et værdifuldt kort trækkes og skal kobles til den rigtige kunde. Løsningen adresserer begge dele med et forenklet "Start stream"-forløb, hvor en pakke bliver til en pose med ét klik, og kortet vælges i et billedgrid eller via lokal kortgenkendelse, samt et lageroverblik med søgning og liggetid (underspørgsmål 4).

**Softwarearkitektur og IT-infrastruktur.** AS-IS-analysen afgrænsede, hvem der ejer hvilke data: Shopify ejer ordrer og betaling, mens kortlageret ejer kort, poser, ejerskab og forsendelsesstatus. e-conomic, OBS og køsystemet shaft forbliver uberørte. Ordrer hentes kun læsende fra en simuleret Shopify-API bag en udskiftelig adapter, så den rigtige Shopify kan kobles på senere, og kortgenkendelse og prisopslag ligger tilsvarende bag porte, så en betalt abonnementstjeneste kan undgås (underspørgsmål 5). Løsningen er bygget som en 3-lags applikation med Ports & Adapters, et REST API dokumenteret i OpenAPI, rollebaseret adgang og ACID-transaktioner, og den kører lokalt i fem Docker-containere. Kontrakttest, kontrol af lagafhængigheder og beståede automatiserede tests ved slutvalideringen dokumenterer, at løsningen er teknisk klar til produktion (underspørgsmål 6).

To forbehold er vigtige. Løsningen er ikke afprøvet i drift, hverken med Jonas og Lars under en rigtig stream eller med rigtige kunder. Det gælder også den kundevendte brugerflade til bytte og opkøb for store credit, som vi nåede at bygge. Den virker teknisk, men vi ved endnu ikke, om kunderne vil bruge den, især fordi valideringen viste, at de først og fremmest går op i community og live-oplevelsen. Desuden er scanneren og Cardmarket-API'et eksterne afhængigheder, som ikke er testet under en rigtig stream. Om løsningen faktisk erstatter de mange dobbelttjek, og om kunderne tager byttefunktionen til sig, bør vises i en pilot eller parallel kørsel på et par streams, før de håndmærkede poser udfases.


