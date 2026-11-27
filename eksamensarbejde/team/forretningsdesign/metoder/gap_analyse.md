# Gap-analyse — Pack Med Os

> **Fra manuelt kortlager til digitalt ejerskab**
>
> **Farver:** 🟥 nuværende tilstand (AS-IS) · 🟨 identificeret gap · 🟩 ønsket tilstand (TO-BE) · 🟪 fremtid

---

| Område | 🟥 Nuværende tilstand (AS-IS) | 🟨 Identificeret gap | 🟩 Ønsket tilstand (TO-BE) | Tiltag |
|---|---|---|---|---|
| **A. Registrering af ordre og kort** | Ordren ses i Shopify og køsystemet, men kortene registreres slet ikke digitalt ("slet ikke digitalt"). Posen mærkes i hånden med kundenavn, Twitch-navn og ordrenummer under streamen. | **Datagap** – Ingen digital kobling mellem ordre, pose og kort. Mærkningen er manuelt dobbeltarbejde, selvom oplysningerne allerede findes i Shopify. | Ordre og kunde oprettes automatisk i kortlageret fra Shopify. Hver pose får et Inventar ID, og hits og antal bulk-kort registreres på posen under streamen. | 🟩 MVP: kortlager med pose (Inventar ID) og registrering |
| **B. Kontrol og tryghed** | Kortene dobbelttjekkes op til 10 gange for at undgå fejl. Der er aldrig sket fejl, men trygheden hviler på manuel kontrol – "stolthed og bekymring". | **Kontrolgap** – Ingen systemunderstøttet kontrol. Kvaliteten afhænger af gentagne manuelle tjek, som tager tid og fylder mentalt. | Posen scannes, og systemet bekræfter, at kortene hører til den rigtige ordre. Kunden registreres som ejer af alt indhold i posen. | 🟩 MVP: scanning af Inventar ID |
| **C. Lageroverblik og ejerskab** | Kortene ligger i kundekasser i Billy-reolen, sorteret alfabetisk. Ejerne ved ikke, hvor mange kort og kunder der er på lager, og skal selv huske kasser, der har ligget længe. | **Overbliksgap** – Ejerskab er bundet til den fysiske placering, og der findes ingen oversigt over lagerets indhold. | Poser lægges på lager i rækkefølge efter fortløbende Inventar ID i den nyeste åbne kasse (implicit fysisk sortering uden registreret placering i databasen). Ejerskab er logisk i systemet, så én pose kan have flere ejere. Ejerne har overblik over aktive poser, kort og kunder – bevidst uden dashboard. | 🟩 MVP: lageroverblik og implicit sortering via Inventar ID |
| **D. Forsendelse og donation** | Når kunden køber fragt, findes kassen manuelt efter alfabetet, og kortene tages ud og dobbelttjekkes. Bulk doneres til Julemærkehjemmene efter chat-afstemning uden registrering. | **Procesgap** – Hver forsendelse kræver manuel søgning og kontrol, og der er ingen sporbarhed på, hvad der er sendt eller doneret. | Posen findes via Inventar ID. Kun de kort, der skal forlade lageret, udtages, posen lægges tilbage, og ejerskabet opdateres til sendt eller doneret. | 🟩 MVP: find via Inventar ID og markér som sendt/doneret (anmodningsflow afgøres af gruppen) |
| **E. Kundeoverblik** | Kunderne kan ikke se deres opbevarede kort og spørger kun en sjælden gang. Ejerne minder selv kunderne om at få kortene sendt. | **Synlighedsgap** – Kunden har ingen digital adgang til egne kort, så overblikket afhænger af ejernes hukommelse. | Kortene vises i kundeporteføljen, så kunden selv kan se, hvad der ligger på lager. | 🟩 MVP (lavere prioritet): kundeportefølje via API · 🟪 Fremtid: kundevendt UI (TO-BE/LEAP i BMC) |
| **F. Bytte og store credit** | Findes ikke. Kunder med store hits sælger dem selv videre (fx Cardmarket), og bytte sker højst uformelt. | **Kapabilitetsgap** – Uden digitalt ejerskab kan virksomheden ikke tilbyde opkøb af kort for store credit eller bytte mellem kunder. | Et bytte eller salg til store credit ændrer kun ejerskabet i systemet – ingen fysisk håndtering. Opkøb for store credit (ejernes prioritet) og senere bytte bliver mulige. | 🟩 MVP: backend-logik og API-endpoints · 🟪 Fremtid: kundevendt UI (TO-BE/LEAP i BMC) |
| **G. Systemintegration** | Shopify (ordrer), e-conomic (regnskab via integration), OBS og et køsystem lavet af en ven. Data om kortene findes ingen steder. | **Integrationsgap** – Ingen grænseflade mellem webshoppen og et kortlager – kortdata har ingen ejer eller "source of truth". | Kortlageret er source of truth for kort og ejerskab, henter ordrer fra Shopify via API og virker sammen med OBS uden at ændre køsystemet. | 🟩 MVP: REST API og Shopify-integration (A: kræver API-adgang) |

---

## Konklusion

Alle gaps peger på samme rodårsag – **der findes intet digitalt register over kortene, og ejerskab er bundet til den fysiske placering**. MVP'en lukker gap A–E og G med ét kortlager baseret på poser med Inventar ID og logisk ejerskab, og bygger backend-logik og API-endpoints til både gap E (kundeportefølje) og gap F (bytte og store credit), mens den kundevendte brugerflade (UI) for begge ligger i fremtiden.
