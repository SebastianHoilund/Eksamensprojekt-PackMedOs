# Opsummering af ekspertinterview – Pack Med Os

Interviewet dækkede virksomhedens roller, daglige arbejdsgange (AS-IS), nuværende systemlandskab, data/overblik samt fremtidige muligheder som bytte/store credit og kortgenkendelse. Nedenfor er både de rettede punkter fra den automatiske mødeopsummering og de væsentligste eksamensrelevante pointer fra transskription og interviewnoter.

## 1. Virksomhed, roller og forretningsmodel (AS-IS)
- **Hobbyprojekt uden lønudtag:** Jonas (*AmaZimA*) og Lars driver Pack Med Os som et hobbyprojekt — alt overskud geninvesteres i virksomheden/lageret.
- **Rollefordeling:** Jonas står for SoMe, content og stream-optimering; Lars står for indkøb, regnskab og revisor; begge er streamværter og har community-moderatorer tilknyttet.
- **Streamfrekvens & volumen:** Streamer 1–2 timer mandag og torsdag (samt fredag i ulige uger). En stor dag er ca. 17 pakker; de ønsker ikke at skalere meget større eller streame mere pga. hovedpine.
- **Differentiering:** Skiller sig ud fra ca. 6 danske konkurrenter, Whatnot og Cardmarket ved at være 2 værter (ping-pong med hinanden og chatten), åbenhed om ikke at trække løn ud, største sortiment, Instagram-stories og egne koncepter som *packpot*.

## 2. AS-IS proces, lager og uformel byttehandel
- **Flow:** Kunden ser stream → køber på hjemmesiden (`Shopify`) → vælger evt. live mellem flere af samme pakke → navn skrives på pose → pakke åbnes → kort lægges i ziplock med kundenavn (fornavn + forbogstav pga. GDPR), Twitch-brugernavn og ordrenummer → opbevares alfabetisk i Billy-reol og plastikkasser (hver kunde har egen kasse) → fragt købes på hjemmesiden → sendes i papkasse med bobleplast (sleeves / toploader til særlige kort).
- **Lager & fejlhåndtering:** Intet digitalt lager i dag. De dobbelttjekker manuelt mange gange for at undgå fejl; kunderne kan ikke selv se deres beholdning i dag. Omkring 7/10 kort er under 10 øre værd (kunder kan live i chatten vælge at donere kort til Julemærkehjemmet/Hjerteforeningen). Bruger ca. 20 min. efter stream på sortering/opslag.
- **Uformel byttehandel på Discord:** Kunder ved til dels, hvad de har liggende, skriver sammen på Discord og beder derefter Lars/Jonas live i stream-chatten om at lægge et trukket kort over i en anden kundes bunke/ordre.

## 3. Systemer, integrationer og krav
- **Nuværende systemlandskab:** `OBS`, `Shopify` (valgt fordi det er mest populært og nemmest, altid åbent under stream), landing page, `e-conomic`, `IEX` (`iix`), samt `shaft` (køsystem bygget af en ven, hvor overlay forsvinder, når ordren er klargjort).
- **Tekniske krav & konventioner:** Eneste hårde krav til et nyt system er, at det kan **arbejde sammen med OBS**. Af hensyn til GDPR bruges kun **fornavn og forbogstav** på poser/mærkning.
- **Data og overblik:** De følger ikke aktivt KPI'er og **ønsker ikke et salgs-/KPI-dashboard**, da det skal handle om hygge og ikke skabe stress over tal. Et **anonymiseret ordreudtræk** fra Shopify kan godt lade sig gøre.

## 4. Økonomi, Twitch-subs og kortgenkendelse (Make-or-buy)
- **Omkostninger:** Husleje/kontor og gebyrer er de største omkostninger. **e-conomic** er steget fra ca. 300 kr./md. til ca. **2.000 kr./md.** pga. mange ordrer/transaktioner.
- **Twitch-subs og donationer:** Ud af 100 kr. i Twitch-subs/donationer er der efter Twitchs andel og skat kun ca. **10 kr.** tilbage. Alt fra Twitch bruges derfor på **giveaways** (fx *Marbles* og juletiltag). De har ca. 40 subs (har tidligere haft 200) og foretrækker, at folk køber **pakker** i shoppen frem for subs.
- **Kortgenkendelse (~400 kr./md.):** De har **ikke** købt det og ønsker det ikke, når man kan udvikle det selv — 400 kr./md. er for dyrt i forhold til deres øvrige basisomkostninger/husleje.

## 5. Fremtid: Store credit vs. byttegebyr (LEAP)
- Jonas vurderer, at **opkøb af kunders kort mod store credit** (for derefter selv at videresælge kortene) giver mere mening end et P2P-byttesystem med gebyr (10 % af et 20 kr.-kort giver næsten ingenting, og der forventes ikke mange direkte bytter).
- Lars understregede, at kortværdier svinger konstant, så ved evt. bytte/opkøb skal prisen hentes i det øjeblik handlen foregår via et opdateret API (fx **Cardmarket API** eller **PriceCharting**).

## 6. Scope-afstemning, demo og opfølgning
- **MVP-afgrænsning:** Elliot afstemte forventninger med Jonas og Lars om, at eksamensgruppen bygger en **MVP** (digitalisering af kortlager + kundeportefølje/overblik over egne kort), som deres eksterne udvikler senere kan integrere med resten af deres setup.
- **Planlagt demo:** Aftalt til at vise et udkast/prototype **torsdag d. 3.** (december), da de alligevel er på kontoret for at streame torsdag (fredag har Lars børn).
- **Q&A-kanal og opfølgning:** Gruppen bruger Discord-kanalen **Questions and Answers** til løbende opklarende spørgsmål mellem gruppen og Jonas/Lars, så man undgår for mange møder. Elliot må gerne **poke Jonas privat på Messenger**, hvis spørgsmål ligger ubesvarede, da han ikke tjekker Discord hele tiden.

## Action Items
- **Elliot / Teamet** — stille løbende opklarende spørgsmål i Discord-kanalen *Questions and Answers* og poke Jonas på Messenger ved behov.
- **Elliot / Teamet** — forberede og afholde demo/udkast-fremvisning **torsdag d. 3. december**.
- **Teamet** — indhente anonymiseret ordreudtræk fra Shopify (hvis relevant til test/analyse).

## Open Questions
- Hvor går den konkrete grænse for MVP'ens integration op mod deres eksterne udviklers arbejde?
- Hvordan og i hvilket format udtrækkes anonymiserede ordredata fra Shopify til test/analyse?
- Hvordan skal evt. OBS-integration (fx visning af seneste træk) fungere teknisk?
