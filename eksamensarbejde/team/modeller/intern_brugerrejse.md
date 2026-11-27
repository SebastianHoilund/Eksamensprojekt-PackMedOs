# Intern brugerrejse (`AS-IS`) — Pack Med Os

> **Formål:** Kortlægning af den interne brugerrejse for streamerne hos Pack Med Os (`AS-IS`) på baggrund af observation af live Twitch-stream og ekspertinterview.  
> **Metode (jf. Systemudvikling lek. 2 — *Brugerrejser*):** Kronologisk kortlægning af touchpoints på tværs af **før, under og efter** en stream med udpegning af **Gains**, **Pains** og **Moment of Truth**.  
> **Signaturforklaring:**  
> - 🟢 **Gain** — Positivt højdepunkt på rejsen  
> - 🔴 **Pain** — Punkt hvor brugeren oplever friktion, afbrydelse eller manglende overblik  
> - ⭐ **Moment of Truth** — Afgørende touchpoint, der vejer tungest for oplevelsen og tilliden  
> - ⚪ **Neutral** — Almindeligt trin i arbejdsgangen  

---

## 1. Tidslinje (Post-it-oversigt fra FigJam)

| # | Fase | Trin / handling (Post-it) | Markering | Kort bemærkning |
| :---: | :--- | :--- | :---: | :--- |
| **1** | Før stream | Finder pakker frem og skriver på poser til før-stream-købte pakker | ⚪ Neutral | Manuel klargøring og mærkning af ziplock-poser før start. |
| **2** | Under stream | Starter stream med hyggesnak | 🟢 **Gain** | Opbygger god stemning og tæt community-kontakt med seerne. |
| **3** | Under stream | Åbner pakke | ⚪ Neutral | Kerneaktivitet i *rip and ship*-formatet. |
| **4** | Under stream | Trykker "Ordre klargjort" så åbnekøen går videre | ⚪ Neutral | Interaktion med ordrekøsystemet (`shaft` i OBS). |
| **5** | Under stream | Gør en ordre der kom frem under stream klar | ⚪ Neutral | Løbende håndtering af nye Shopify-ordrer under live-stream. |
| **6** | Under stream | Opfordrer kunde 1 til at få sendt kort der har været hos dem længe | 🔴 **Pain** | Manuel opfølgning uden systemunderstøttelse eller samlet overblik over liggetid/bunker. |
| **7** | Under stream | Åbner pakke | ⚪ Neutral | Fortsættelse af åbnekøen. |
| **8** | Under stream | Sleever hit | 🟢⭐ **Gain & Moment of Truth** | Afgørende øjeblik for både oplevelse og tillid: værdifuldt kort trækkes, skal beskyttes og kobles korrekt til den rigtige kunde. |
| **9** | Under stream | Trykker "Ordre klargjort" så åbnekøen går videre | ⚪ Neutral | Opdatering af køen i OBS. |
| **10** | Under stream | Kunde 2 spørger i chat om hvilke kort de har liggende | 🔴 **Pain** | Kunden har ikke selv adgang til en oversigt og må spørge live i Twitch-chatten. |
| **11** | Under stream | Kigger igennem kundes kasse | 🔴 **Pain** | Afbryder stream-flowet, fordi værterne fysisk må lede i kundens kasse for at svare. |
| **12** | Under stream | Fortæller kunde 2 hvilke kort de har på lager | ⚪ Neutral | Manuel besvarelse tilbage til kunden på stream. |
| **13** | Under stream | Stopper stream | ⚪ Neutral | Afslutning af live-udsendelsen. |
| **14** | Efter stream | Laver administrativt arbejde med at lægge poser på lager | ⚪ Neutral | Manuel sortering og placering af poser i kundekasser på reolen. |

---

## 2. Analyse af Gains, Pains og Moment of Truth

### 🟢 Gains *(Det der skal bevares)*
- **Trin 2 — Starter stream med hyggesnak:** Den uformelle, hyggelige stemning og tætte dialog med chatten er en central del af Pack Med Os' identitet. En ny IT-løsning må derfor ikke stjæle opmærksomhed fra værternes nærvær på stream.

### ⭐ Moment of Truth *(Det mest afgørende punkt)*
- **Trin 8 — Sleever hit:** Øjeblikket hvor et sjældent/værdifuldt kort (*hit*) trækkes og lægges i sleeve, er både et højdepunkt på streamen og det punkt, hvor tilliden er på spil. Kunden skal kunne stole 100 % på, at netop dette kort registreres og opbevares under den rigtige ejer uden risiko for forveksling.

### 🔴 Pains *(Friktion og manglende overblik)*
- **Trin 6 — Opfordrer kunde 1 til at få sendt kort der har været hos dem længe:** Fordi der ikke findes et digitalt lageroverblik, afhænger opfølgningen af værternes egen hukommelse og tilfældige påmindelser under streamen.
- **Trin 10 — Kunde 2 spørger i chat om hvilke kort de har liggende:** Manglen på kundevendt selvbetjening/portefølje skaber løbende forespørgsler i chatten midt under åbningen af pakker.
- **Trin 11 — Kigger igennem kundes kasse:** Den direkte konsekvens af manglende digitalt kortlager — streameren må afbryde flowet og fysisk gennemgå kundens kasse live for at finde ud af, hvad der ligger på lager.

---

## 3. Anbefalinger / forbedringsmuligheder *(Fase 4 — kobling til MVP)*
1. **Digital registrering af kort på kunde og ordre under streamen:** Giver øjeblikkeligt overblik over hvert korts ejer og lagerplacering — særligt ved *Moment of Truth* (trin 8), hvor værdifulde hits registreres entydigt.
2. **Internt lageroverblik med liggetid og status:** Fjerner behovet for ad hoc-opfordringer på stream (trin 6), da lageransvarlig og streamere kan se, hvilke kunder der har kort liggende længe.
3. **Read-only REST API til kundens digitale portefølje:** Fjerner afbrydelserne fra chat-forespørgsler og fysisk kasse-gennemgang (trin 10–11), fordi kunderne selv kan se, hvilke kort de har liggende hos Pack Med Os.
