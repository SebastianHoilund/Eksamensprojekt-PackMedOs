# SIPOC (AS-IS) — Pack Med Os

> **Proces:** Køb, live-åbning og håndtering af Pokémon-kortpakker (`AS-IS`)  
> **Start-trigger:** Kunde gennemfører køb på `packmedos.dk` (Shopify)  
> **Slut-tilstand:** Kort sendt til kunde **eller** lagt på fysisk lager (*Saml til bunke*)  
> **Sammenhæng (rød tråd):** Følger samme overordnede procesforløb som [packmedos-koeb-af-pakke-as-is.bpmn](file:///Users/sebastianhoilund/Documents/EK/3.sem/Eksamensprojekt/Eksamensprojekt-PackMedOs/eksamensarbejde/team/modeller/BPMN/packmedos-koeb-af-pakke-as-is.bpmn) og udpeger de primære spildkilder (*Waste*) til Lean-analyse og *5 Whys*.

---

## Farvekodning af procestrin (jf. SIPOC-skabelonen)
- 🟢 **Grøn — Value Added (VA):** Aktiviteter kunden direkte betaler for og oplever værdi ved.
- 🟡 **Gul — Necessary Non-Value Added (NNVA):** Nødvendige driftsaktiviteter, som ikke i sig selv skaber merværdi for kunden, men kræves for at levere.
- 🔴 **Rød — Non-Value Added / Waste (NVA):** Spild (manuelt dobbeltarbejde, ventetid, fejlrisiko), som bør elimineres eller digitaliseres i `TO-BE`.

---

## SIPOC-oversigt (Post-it-klar)

| **S — Suppliers** | **I — Inputs** | **P — Process (AS-IS)** | **O — Outputs** | **C — Customers** |
|---|---|---|---|---|
| • Kunder (bestilling & fragtvalg)<br>• Shopify / `packmedos.dk`<br>• Betalingsudbydere (Card, MobilePay, Klarna, Google Pay)<br>• Twitch.tv & OBS<br>• Leverandører af Pokémon-pakker<br>• Kortgenkendelses-app / prisdatabaser<br>• Fragtselskaber (DAO / GLS / PostNord) | • Betalt Shopify-ordre & kundedata<br>• Forseglede Pokémon-kortpakker<br>• Manuel åbningskø<br>• Livestream-setup (kamera, OBS, Twitch)<br>• *Sleeves*, ziplock-poser & emballage<br>• Kort- og prisdata til vurdering | 1. 🟡 Modtag ordre via Shopify<br>2. 🔴 Skriv ordre manuelt ind i åbningskø<br>3. 🟡 Find ordrens pakker frem og klargør i pose<br>4. 🔴 Vent til næste planlagte Twitch-stream<br>5. 🟢 Start stream og åbn pakke live på Twitch<br>6. 🟢 *Sleeve* værdifulde kort (*hits*)<br>7. 🔴 Identificér, vurder og upload kort manuelt<br>8. 🟡 Læg åbnede kort i kundens ziplock-pose<br>9. 🟢 Pak og send forsendelse **ELLER** 🟡 læg pose på fysisk lager (*Saml til bunke*) | • Live *rip and ship*-underholdning på Twitch<br>• Åbnede og beskyttede (*sleeved*) Pokémon-kort<br>• Afsendt forsendelse til kunde<br>• Fysisk opbevarede kort på lager (*Saml til bunke*)<br><br>**Identify Waste Output:**<br>• 🔴 Spildtid på manuel ordreoverførsel til åbningskø<br>• 🔴 Tidskrævende manuel identifikation, vurdering & upload<br>• 🔴 Manglende digitalt lageroverblik (ingen kortdata pr. kunde)<br>• 🔴 Risiko for fejlplacering/glemte kort i fysiske poser<br>• 🔴 Ventetid for kunden uden indsigt i egen bunke | • **Slutkunder / samlere** (modtager live-oplevelse, kort og forsendelser)<br>• **Twitch-community / seere** (underholdning & interaktion)<br>• **Internt: Lager & drift** (Jonas & Lars efter stream)<br>• **Fragtselskaber** (modtager pakker til levering)<br>• **Regnskab** (`e-conomic` via IEX) |

---

## Visuel proceskæde (Process-kolonnen)

```mermaid
flowchart LR
    P1["1. Modtag ordre<br/>via Shopify"] --> P2["2. Skriv ordre manuelt<br/>i åbningskø"]
    P2 --> P3["3. Find pakker frem<br/>og klargør i pose"]
    P3 --> P4["4. Vent til næste<br/>Twitch-stream"]
    P4 --> P5["5. Åbn pakke live<br/>på Twitch"]
    P5 --> P6["6. Sleeve hits<br/>(beskyt kort)"]
    P6 --> P7["7. Identificér, vurder &<br/>upload kort manuelt"]
    P7 --> P8["8. Læg kort i<br/>ziplock-pose"]
    P8 --> P9A["9a. Pak og send<br/>forsendelse"]
    P8 --> P9B["9b. Læg pose på<br/>fysisk lager"]

    classDef va fill:#b7e1cd,stroke:#137333,color:#000
    classDef nnva fill:#fce8b2,stroke:#b06000,color:#000
    classDef nva fill:#f4c7c3,stroke:#c5221f,color:#000

    class P5,P6,P9A va
    class P1,P3,P8,P9B nnva
    class P2,P4,P7 nva
```

---

## Korte observationer til Lean-analysen (videre til 5 Whys & TO-BE)
- **Største spildkilde (Trin 7 — 🔴):** Manuel identifikation, vurdering og upload af kort efter åbning skaber direkte flaskehals og blokerer for digitale kundeporteføljer.
- **Dobbeltarbejde (Trin 2 — 🔴):** Manuel indtastning af Shopify-ordrer i en separat åbningskø øger risikoen for tastefejl og manglende sporbarhed.
- **Skjult spild i lageret (Trin 9b — 🟡/🔴):** Selvom opbevaring er nødvendig for *Saml til bunke*, skaber manglen på digital registrering risiko for fejlplacering og unødvendig søgetid, når kunden senere bestiller fragt.
