# Ekspertinterview – Spørgsmål og svar

## 1. Virksomheden og rollerne (5 min)

| Spørgsmål | Bruges til | Svar |
| :--- | :--- | :--- |
| **Hvordan fordeler I opgaverne mellem jer – hvem gør hvad under og efter en stream?** | Målgrupper, roller og rettigheder | jonas står for some og content og optimere stream<br>lars indkøb, regnskab, revisor<br>begge stream vært og ligger kort på lager|
| Hvor mange timer om ugen streamer I, og hvor meget tid går til alt det udenom? | Waste, kvalitetsattributter | stream: mandag og torsdag fredag i ulige uden fredag lige<br>de streamer i 1-2 timer<br>hobby projekt<br>variere meget fra ue til uge, kommer i perioder, meget for tiden pga projekter, low sæson |
| Har I hjælpere, moderatorer eller planer om at ansætte? | Målgrupper, fremtidige brugere | massere moderatorer fra community<br>alt hvad der tjenes ryger tilbage i firma, |
| Hvad er jeres mål for virksomheden det næste år? | BMC TO-BE, SWOT | vil ikke være meget større, stor dag er 17 pakker,<br>vil ikke streame mere end de gør pga hovedpine |

## 2. Flowet fra køb til forsendelse (15 min – tegn det sammen med dem)

| Spørgsmål | Bruges til | Svar |
| :--- | :--- | :--- |
| Gå os igennem én ordre: fra kunden køber en pakke, til kortene ligger hjemme hos kunden. Hvad sker der i hvert trin? | BPMN AS-IS, SIPOC | ser stream, går på hjemmeside, skriver på plastikpose under stream, åbner pakke, ligger på lager, får evt sendt.,<br>kunden vælger desuden live mellem flere af samme pakke så de er med til at vælge |
| Hvordan ved I under streamen, hvilken pakke tilhører hvilken kunde? | BPMN, pains | shopify er altid åbent, |
| Hvad sker der med kortene lige efter åbningen – fysisk og på skrift? | BPMN, lager | ligger dem i ziplock med kundenavn, twitch-brugernavn, ordrenummer. |
| Hvor længe ligger kort typisk på lager, og hvordan beder kunden om forsendelse? | BPMN, touchpoints | de ligger i reol og plastikkasser efter alfabetisk rækkefølge |
| Hvordan pakker og sender I – enkeltvis eller samlet? Hvilken fragt bruger I? | SIPOC (suppliers), waste | bobleplast, papkasse, nogle kort i sleeve, særlige kort i toploader |
| Hvem er i kontakt med kunden undervejs, og via hvilke kanaler (Twitch-chat, Discord, mail)? | Touchpoints, brugerrejse | fragt købes på hjemmesiden |

## 3. Lageret af kort i dag (10 min)

| Spørgsmål | Bruges til | Svar |
| :--- | :--- | :--- |
| **Hvordan holder I styr på, hvilken kunde der ejer hvilket kort? Poser, regneark, papir, hukommelse?** | AS-IS, digital modenhed | slet ikke digitalt. De har |
| **Er der gået noget galt – forkert kort i forkert pose, et kort der ikke kunne findes, en kunde der var uenig?** Hvad skete der? | Pains, 5 why's | nej, hver kunde har deres egen kasse. en stolthed og bekymring om at det ikke er sket. de dobbeltchekker 10 gange |
| Kan en kunde i dag se, hvilke kort I har liggende for dem? Spørger de om det? | Brugerrejse, portefølje | de kan ikke. de spørger ikke rigtig om det, de hiver dem til tider frem og spørger hov skal du ikke have dem her hjem? |
| Hvor mange kort og kunder har I cirka på lager lige nu? | Volumen, datamodel | de er ikke helt sikker:(, vi kan se antal ordre i shopify, de har ikke mulighed for at tracke det? |
| Registrerer I kortenes værdi eller stand? Hvornår og Hvordan finder I værdien? | Datamodel, KPI'er | det er ikke noget som de gør, nogle gange under stream for at snakke om det. "battle ward" med manuelt arbejde |
| Hvor meget tid bruger I om ugen på sortering, opslag og forsendelse? | Waste, gevinst ved TO-BE | 20 min efter stream, det synes de ikke er så meget arbejde. |

> Julemærkehjem og hjerteforening: live i chat vælger kd at sige det skal til JMH, 7/10 kort er under 10 øre værd.

## 4. Systemer og integrationer (10 min)

| Spørgsmål | Bruges til | Svar |
| :--- | :--- | :--- |
| **Hvilke systemer bruger I i dag, og hvordan hænger de sammen?** (Shopify, Shopify-apps, e-conomic, Twitch, OBS, Discord, fragt) **Køen på twitch, kommer den automatisk?** | Arkitekturanalyse: boundaries | obs, shopify, landing page, economics, iix, shaft<br>køsystem lavet af en ven, overlay forsvinder når ordren er klargjort |
| Hvordan kommer ordren fra Shopify ud til jer – notifikation, liste, print? | Integration, REST-grænseflade | de sidder og kigger hele tiden |
| Hvem har sat systemerne op, og hvorfor valgte I netop dem? | Arkitekturanalyse: decisions | shopify er mest populært og nemmest |
| Har I faste regler eller navngivning – fx ordrenumre, SKU'er, posemærkning? | Arkitekturanalyse: conventions | kun fornavne og forbogstav ift regler (nok gdpr) |
| Hvilke krav har I, hvis et nyt system skal ind: pris, hosting, login, at det virker under en live stream? | Kvalitetsattributter, drift | de har ingen specifikke krav selv ud over at det skal arbejde sammen med obs |

## 5. Data og overblik (5 min)

| Spørgsmål | Bruges til | Svar |
| :--- | :--- | :--- |
| Hvilke tal følger I med i nu – salg, pakker åbnet, seere, afventende forsendelser? | Datakilder | salg, stream, prøver at få det til at handle om at hygge.<br>vil lowkey IKKE have et dashboard fordi de ikke vil stresse over det<br>De kan se hvor mang følgere de får hver stream, og der er også en smule på Shopify, men vil ikke præges af tallene. |
| Må vi få et anonymiseret udtræk af ordrer fra Shopify? | Db schema | det kan godt lade sig gøre |
| Hvilken slags data om kunder holder i på? | | standart shopify-stats |

## 6. Fremtid og forretning (5 min)

| Spørgsmål | Bruges til | Svar |
| :--- | :--- | :--- |
| **Sidst nævnte I bytte med gebyr og eller store credit. Hvilken af dem er vigtigst for jer, og hvorfor? (bare kort)** | BMC TO-BE, revenue streams | Værdier svinger hele tiden fra dag til dag, så prisen skal hentes i selve øjeblikket via opdateret API (fx **Cardmarket API** eller **PriceCharting**).<br>**Opkøb af folks kort mod store credit** (for selv at videresælge kortene) giver klart mest mening, da pengene så bliver i deres egen shop til køb af pakker.<br>Et P2P-byttesystem med gebyr baseret på kortværdi giver mindre mening (10 % af et 20 kr.-kort er næsten ingenting, og de forventer ikke mange direkte bytter).<br>Der er dog allerede uformel/lowkey bytning via Discord, hvor kunder aftaler internt og beder live i stream-chatten om at få lagt et trukket kort over i en anden kundes bunke, men vil gerne have muligheden for at lave et system der tillader kunder gør dette uden deres fysiske tid og indflydelse|
| Hvordan skiller I jer ud fra de ca. seks andre danske rip-and-ship-streamere, Whatnot og Cardmarket? | Omverden, SWOT, VPC | **2 værter** (ping-pong med hinanden og mere dialog med chatten frem for bare at åbne ordrer alene).<br>**Community & åbenhed:** Tydelige omkring at det handler om community og at de **ikke trækker løn ud** til sig selv — alt geninvesteres for at vokse og tilbyde det **største sortiment**.<br>**Nye koncepter:** Laver løbende nye tiltag som *packpot*, Instagram-stories og en ordentlig hjemmeside (oplever at konkurrenter holder øje og kopierer dem). |
| Hvad driver jeres indtjening i dag, og hvad er de største omkostninger? | BMC AS-IS | **Indtjening:** Salg af pakker/kort (lidt dyrere end fx Bilka, men kunden betaler for live-oplevelsen/servicen, og man kan ikke købe pakker i butik kl. 22).<br>**Største omkostninger:** **Husleje/kontor**, **forsikring** og **dyre gebyrer**. **e-conomic** er steget fra ca. 300 kr./md. til ca. **2.000 kr./md.** pga. mange ordrer/transaktioner.<br>De har ikke haft måneder i minus, men kan tydeligt mærke de øgede faste udgifter efter at være flyttet fra hjemmekontor. |
| Får i Donationer og Subs fra twitch der giver indtjening? | BMC AS-IS | De *kunne* have fået indtjening, men **alt der kommer ind fra Twitch bruges på giveaways** (fx *Marbles*-spil og juletiltag).<br>Dårlig afregning: ud af 100 kr. tager Twitch halvdelen, og efter skat er der kun ca. **10 kr.** tilbage.<br>Har ca. **40 subs** nu (har haft over **200 subs**). Foretrækker klart, at folk køber **pakker i shoppen** frem for subs, da det giver content på streamen. |
| Overvejer I at købe kortgenkendelse (ca. 400 kr./md.)? Hvad holder jer tilbage? | Make-or-buy | **Nej**, de ønsker **ikke** en betalt abonnementsservice (400 kr./md.), men vil gerne have, at vi udforsker kortgenkendelse som et **lokalt værktøj**, man kan udvikle selv.<br>Ved 1 mio. kr. i månedlig omsætning ville 400 kr./md. for en lille feature give mening, men i deres nuværende skala svarer det næsten til deres grundlæggende driftsudgifter, så det giver ikke mening for dem. |

## Afslutning (3 min)

- **Må vi vende tilbage med opfølgende spørgsmål og vise et udkast i slutningen af uge 2?**
  - **Ja — helst torsdag d. 3. december**, da de alligevel er på kontoret for at streame torsdag (fredag har Lars børn).
  - Til løbende små opklarende spørgsmål bruges Discord-kanalen **Questions and Answers**, og Elliot må gerne **poke Jonas privat på Messenger**, hvis noget ligger ubesvaret (da han ikke tjekker Discord hele tiden).
- **Er der noget, vi ikke har spurgt om, som vi burde vide?**
  - Jonas spurgte ind til grænsen for, hvad de skal bidrage med ift. deres eget eksisterende arbejde. Elliot afstemte forventningerne: gruppen bygger en **MVP** (digitalisering af kortlager + kundeoverblik over opbevarede kort), som deres eksterne udvikler efterfølgende kan koble på og tilpasse til deres eksisterende systemer.
