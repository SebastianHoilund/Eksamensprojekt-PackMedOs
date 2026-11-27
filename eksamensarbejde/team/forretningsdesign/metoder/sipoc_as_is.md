# SIPOC (AS-IS) — Pack Med Os: fra køb af pakke til opbevaring og forsendelse (opdateret efter interview 25/11)

> **Grundlag:** Bygger på interviewnoterne 25/11. Farver: grøn = værditilføjende (`Value Added`), rød = ikke-værditilføjende / spild (`Non-Value Added`), gul = nødvendig, men ikke værditilføjende (`Necessary Non-Value Added`). Bulk-kort doneres til Julemærkehjemmene efter afstemning i chatten.  
> **Proces:** Fra køb af pakke på Shopify til live-åbning på Twitch, opbevaring i Billy-reol og forsendelse (`AS-IS`)  
> **Sammenhæng (rød tråd):** Danner det overordnede procesgrundlag for [packmedos-koeb-af-pakke-as-is.bpmn](file:///Users/sebastianhoilund/Documents/EK/3.sem/Eksamensprojekt/Eksamensprojekt-PackMedOs/eksamensarbejde/team/modeller/BPMN/packmedos-koeb-af-pakke-as-is.bpmn) ([BPMM_AS-IS.md](file:///Users/sebastianhoilund/Documents/EK/3.sem/Eksamensprojekt/Eksamensprojekt-PackMedOs/eksamensarbejde/team/modeller/BPMM_AS-IS.md)) og udpeger de primære spildkilder (*Waste*) til Lean-analyse og *5 Whys*.

---

## Farvekodning af procestrin (Process Mapping)
- 🟢 **Grøn — Value Added (VA):** Værditilføjende aktiviteter, som kunden direkte betaler for og oplever værdi ved.
- 🔴 **Rød — Non-Value Added (NVA):** Ikke-værditilføjende aktiviteter (spild: manuelt dobbeltarbejde, gentagne kontroller, manglende systemunderstøttelse), som bør elimineres eller digitaliseres i `TO-BE`.
- 🟡 **Gul — Necessary Non-Value Added (NNVA):** Nødvendige driftsaktiviteter, som ikke i sig selv er værditilføjende for kunden, men som kræves for at afvikle processen i dag.

---

## SIPOC-oversigt (Matcher FigJam-tavlen 1:1)

| **S — Suppliers** | **I — Inputs** | **P — Process (Process mapping)** | **O — Outputs** | **C — Customers** |
|---|---|---|---|---|
| • Leverandører/distributører af nye pakker<br>• Opkøb af ældre serier (brugtmoms)<br>• Shopify (webshop, ordrer og fragt)<br>• Twitch, OBS og køsystem/overlay (lavet af en ven)<br>• Fragtselskaber (DAO / GLS / PostNord)<br>• Kunden (bestilling og valg af forsendelse/opbevaring) | • Booster-pakker på lager<br>• Kundens ordre fra Shopify<br>• Streamkø/overlay med ordrer<br>• Stream-setup: kamera, lys, OBS<br>• Ziplock-poser, sleeves og toploaders<br>• Bobleplast og papkasser<br>• Aktuelle kortpriser til vurdering af kort – interview 25/11 | 1. 🟢 Kunden ser streamen og køber en pakke på Shopify<br>2. 🟡 Ordren dukker op i streamkøen (køsystem lavet af en ven, vises som overlay i OBS)<br>3. 🟡 Ejerne holder løbende øje med nye ordrer i Shopify under streamen<br>4. 🟢 Kunden vælger live mellem flere af samme pakke<br>5. 🔴 Kundenavn, Twitch-navn og ordrenummer skrives i hånden på en ziplock-pose<br>6. 🟢 Pakken åbnes live på stream<br>7. 🟢 Hits sleeves, og særlige kort kommer i toploader<br>8. 🔴 👎 Kortene lægges i posen og dobbelttjekkes (op til 10 gange)<br>9. 🟡 Overlayet forsvinder, når ordren er klargjort<br>10. 🟡 Posen lægges i kundens egen kasse i Billy-reolen (alfabetisk) – ca. 20 min. efter stream<br>11. 🟡 Kunden køber fragt på hjemmesiden, når kortene skal sendes (ejerne minder nogle gange kunden om det)<br>12. 🟢 Kortene pakkes i bobleplast og papkasse og sendes | • Åbnede kort i kundens ziplock-pose<br>• Live-underholdning og stream-indhold<br>• Kort opbevaret i kundens egen kasse i Billy-reolen<br>• Pakket forsendelse, når kunden har købt fragt<br>• Ordre- og kundedata i Shopify – ingen data om kortene<br>• Bulk-kort doneret til Julemærkehjemmene (7 ud af 10 kort er under 10 øre værd)<br><br>**Identify waste output:**<br>• 🔴 Dobbelttjek op til 10 gange, fordi der ikke er et system at stole på<br>• 🔴 Manuel mærkning af poser under streamen – data findes allerede i Shopify<br>• 🔴 Intet digitalt kortlager – ejerne ved ikke, hvor mange kort og kunder der ligger på lager<br>• 🔴 Kunderne kan ikke se deres kort – ejerne må selv huske at minde dem om forsendelse | • Kunden, der køber pakken og modtager kortene<br>• Seere og community på Twitch<br>• **Lager/operationsmanager**, der modtager poser til opbevaring<br>• **Regnskab (e-conomic)**, der modtager ordre- og salgsdata |

---

## Visuel proceskæde (Process Mapping: Trin 1–12)

```mermaid
flowchart LR
    subgraph R1["Ordre & Klargøring"]
        P1["1. Kunden ser streamen og<br/>køber en pakke på Shopify"] --> P2["2. Ordren dukker op i streamkøen<br/>(køsystem / overlay i OBS)"]
        P2 --> P3["3. Ejerne holder løbende øje med<br/>nye ordrer i Shopify under streamen"]
    end

    subgraph R2["Valg, Mærkning & Live-åbning"]
        P4["4. Kunden vælger live mellem<br/>flere af samme pakke"] --> P5["5. Kundenavn, Twitch-navn og ordrenr.<br/>skrives i hånden på en ziplock-pose"]
        P5 --> P6["6. Pakken åbnes live<br/>på stream"]
    end

    subgraph R3["Sleeving, Dobbelttjek & Overlay"]
        P7["7. Hits sleeves, og særlige<br/>kort kommer i toploader"] --> P8["8. 👎 Kortene lægges i posen og<br/>dobbelttjekkes (op til 10 gange)"]
        P8 --> P9["9. Overlayet forsvinder,<br/>når ordren er klargjort"]
    end

    subgraph R4["Opbevaring i Billy-reol & Forsendelse"]
        P10["10. Posen lægges i kundens egen kasse<br/>i Billy-reolen (alfabetisk) – ca. 20 min."] --> P11["11. Kunden køber fragt på hjemmesiden,<br/>når kortene skal sendes"]
        P11 --> P12["12. Kortene pakkes i bobleplast<br/>og papkasse og sendes"]
    end

    P3 --> P4
    P6 --> P7
    P9 --> P10

    classDef va fill:#c6efce,stroke:#2e7d32,color:#000
    classDef nnva fill:#ffeb9c,stroke:#b06000,color:#000
    classDef nva fill:#ffc7ce,stroke:#c62828,color:#000

    class P1,P4,P6,P7,P12 va
    class P2,P3,P9,P10,P11 nnva
    class P5,P8 nva
```

---

## Centrale observationer fra SIPOC til Lean-analyse (5 Whys & TO-BE)

1. **Manuel mærkning på trods af eksisterende Shopify-data (Trin 5 — 🔴):**
   - Selvom kundenavn og ordrenummer allerede ligger digitalt i Shopify, skrives fornavn + forbogstav (pga. GDPR), Twitch-navn og ordrenummer i hånden på hver enkelt ziplock-pose under streamen.
2. **Gentagne manuelle dobbelttjek uden systemstøtte (Trin 8 — 🔴 👎):**
   - Fordi der ikke findes et digitalt system, der binder de åbnede kort til kunden og ordren, må Jonas og Lars dobbelttjekke poserne manuelt op til 10 gange for at undgå fejl og forvekslinger.
3. **Fysisk kortlager uden digitalt overblik (Trin 10 & Waste Output — 🟡/🔴):**
   - Poserne sorteres alfabetisk ned i kundernes egne plastikkasser i Billy-reolen (~20 min. efter hver stream). Der gemmes kun ordre- og kundedata i Shopify — ingen data om selve kortene. Ejerne ved derfor ikke, hvor mange kort eller kunder der ligger på lager.
4. **Manglende kundeindsigt og manuelle påmindelser (Trin 11 & Waste Output — 🟡/🔴):**
   - Kunderne kan ikke selv se deres opbevarede kort online, hvilket betyder, at ejerne nogle gange selv må huske at minde kunderne om at købe fragt på hjemmesiden.
