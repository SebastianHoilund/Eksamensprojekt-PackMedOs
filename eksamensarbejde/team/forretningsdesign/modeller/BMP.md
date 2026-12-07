# Business Model Patterns (BMP) — Pack Med Os (`Final-Lager`)

> **Formål:** Analysere de udvalgte forretningsmodelmønstre (*Business Model Patterns*) fra `AS-IS` til `TO-BE` (MVP) for Pack Med Os' digitale kortlager, baseret 1:1 på sektionen **Final-Lager** på FigJam-siden **BMP** (`336:365`).  
> **Teoretisk grundlag (jf. Forretningsdesign lek. 3):** *The Invincible Company* (Osterwalder et al., 2020) — opdeling i **Frontstage**, **Backstage** og **Profit Formula**, samt vurdering via bogens **Assessment-skala (-3 til +3)** og **4 innovationsrisici** (*Desirability, Feasibility, Viability, Adaptability*).  
> **Sammenhæng (rød tråd):** Bygger direkte på [BMC As-Is_To-Be_LEAP.md](file:///c:/Users/Hunte/Documents/EK/3%20Semester/Eksamensprojekt-PackMedOs/eksamensarbejde/team/forretningsdesign/modeller/bmc/BMC%20As-Is_To-Be_LEAP.md), [swot_analyse.md](file:///c:/Users/Hunte/Documents/EK/3%20Semester/Eksamensprojekt-PackMedOs/eksamensarbejde/team/forretningsdesign/metoder/swot_analyse.md), [tows_matrix.md](file:///c:/Users/Hunte/Documents/EK/3%20Semester/Eksamensprojekt-PackMedOs/eksamensarbejde/team/forretningsdesign/metoder/tows_matrix.md) og [value_proposition.md](file:///c:/Users/Hunte/Documents/EK/3%20Semester/Eksamensprojekt-PackMedOs/eksamensarbejde/team/forretningsdesign/modeller/value_proposition.md).  
> **Signaturforklaring (jf. FigJam `Final-Lager`):**  
> - 🟨 **Gul** = `AS-IS` (nuværende mønstre i dag)  
> - 🟩 **Grøn** = `TO-BE` (muliggjort af eksamensprojektets MVP)  
> - ⭐ = Nyt pattern i forhold til `AS-IS`  
> - **Fed skrift** = Ændring / tilføjelse i mønstret fra `AS-IS` til `TO-BE`  
> - 🎯 **Fokus** = Primært forretningsmæssigt fokusområde (`Gravity Creators`)

---

## 1. Overblik: Udvalgte Business Model Patterns (`AS-IS` → `TO-BE`)

I `Final-Lager`-afgrænsningen fokuserer eksamensprojektet på **3 centrale Business Model Patterns** fordelt på de tre arenaer — hvor **Gravity Creators** er udpeget som det primære fokusområde:

| Arena | Pattern | 🟨 `AS-IS` *(I dag)* | 🟩 `TO-BE` *(MVP — eksamensprojektet)* |
| :--- | :--- | :--- | :--- |
| **Frontstage** 🎯 *Fokus* | **Gravity Creators** | *(Begyndende / Delvis)* Gratis fysisk opbevaring (*Saml til bunke*), der gør at kunden hellere vil fortsætte med at købe fra dem, så de skal betale mindre fragt. | *(Stærkt)* Gratis fysisk opbevaring (*Saml til bunke*), **kobles med selvbetjent digital kundeportefølje (REST API) → højere *switching costs* (`S2 + T3`)**. |
| **Backstage** | **Activity Differentiators** | *(Begyndende / Delvis)* Build-to-Order (pakker åbnes først live efter betaling), men manuel lagerhåndtering skaber spild (`W2`). | *(Stærk)* Build-to-Order (pakker åbnes først live efter betaling), **digital registrering på kunde, ordre og lagerplacering fjerner manuelt dobbelttjek (`W2 + O2`)**. |
| **Profit Formula** | ⭐ **Cost Differentiators** *(Technologists)* | *(Ikke aktivt i `AS-IS`)* | ⭐ *(Nyt pattern)* **Lokal Docker-drift + åbne kort-API'er erstatter manuel tid og undgår dyre SaaS/PaaS-abonnementer (`W3 + O3`).** |

---

## 2. Fokusområde: `Gravity Creators` *(Frontstage)* 🎯

> *Direkte fra gruppens fokus-note i FigJam (`Final-Lager`):*

Pack Med Os har særligt stort potentiale for at blive stærke **Gravity Creators**, hvor forretningen fastholder kunderne gennem høj værdi og øgede *switching costs*.

- **I dag (`AS-IS`):** De har kun en begrænset lock-in gennem deres fysiske lagerordning (*Saml til bunke*), hvor kunder kan vente med fragt, til de har samlet nok kort, men hvor kunden selv skal følge tæt med og holde overblik over, hvad de har liggende.
- **Med eksamensprojektet (`TO-BE`):** Ved at introducere en **digital portefølje** over kundens opbevarede kort fjerner man den største friktion ved at lade kortene blive hos Pack Med Os. En stor del af glæden ved Pokémon-kort handler netop om at se og følge sin samling, så med et digitalt overblik mister kunden reelt ikke andet end at holde det fysiske kort i hånden.
- **På sigt:** Dette kan styrkes yderligere med muligheden for at bytte opbevarede kort med andre kunder (eller omsætte dem til *store credit*). Det gør det markant mere værdifuldt at have sine kort liggende hos Pack Med Os — en fordel, man kun får adgang til ved at købe pakker hos dem — og skaber dermed en stærk, vedvarende kundelock-in.

---

## 3. Detaljeret gennemgang: `AS-IS` → `TO-BE`

### 3.1 `AS-IS` — Nuværende mønstre
- 🟨 **Gravity Creators *(Frontstage — Begyndende / Delvis)*:** Gratis fysisk opbevaring (*Saml til bunke*) giver incitament til genkøb før forsendelse for at spare fragt (`S2`), men uden digitalt overblik er lock-in-effekten begrænset.
- 🟨 **Activity Differentiators *(Backstage — Begyndende / Delvis)*:** Pakker åbnes først live efter betaling (*Build-to-Order*), men efterfølgende manuel lagerhåndtering i ziplock-poser med håndskrevne labels og dobbelttjek skaber spild (`W2`).
- 🟨 **Profit Formula:** Ingen aktive omkostnings- eller teknologimønstre i `AS-IS`; manuel tid og høje faste udgifter (`W3`) presser driften.

### 3.2 `TO-BE` (MVP) — Med det digitale kortlager
- 🟩 **Gravity Creators *(Frontstage — Stærkt)* 🎯:** Fysisk opbevaring (*Saml til bunke*) kobles med en **selvbetjent digital kundeportefølje via REST API**, så kunderne kan se deres opbevarede kort døgnet rundt. Det fjerner friktionen ved opbevaring og øger *switching costs* over for billigere konkurrenter (`S2 + T3`).
- 🟩 **Activity Differentiators *(Backstage — Stærk)*:** *Build-to-Order* fastholdes, og **digital registrering på kunde, ordre og lagerplacering** (fortløbende `InventarID` + live scanning) fjerner manuelt dobbelttjek og mindsker fejlrisikoen ved pakning og forsendelse (`W2 + O2`).
- 🟩 ⭐ **Cost Differentiators (*Technologists*) *(Profit Formula — Nyt pattern)*:** Ved at køre løsningen **lokalt i Docker** (ingen cloud/PaaS-regning) og anvende **åbne kort-API'er** med lokal cache og manuel fallback erstattes manuel arbejdstid, samtidig med at dyre SaaS-abonnementer (fx ~400 kr./md. for betalt kortscanner) undgås (`W3 + O3`).

---

## 4. Assessment af de 3 Business Model Patterns (`-3` til `+3`)

Jf. *The Invincible Company* (Osterwalder et al., 2020) vurderes styrken af de 3 udvalgte mønstre på skalaen fra **-3** (*konventionel / svag*) til **+3** (*stærk konkurrencefordel / svær at kopiere*):

| Pattern (Arena) | Assessment-spørgsmål (kort) | 🟨 `AS-IS` | 🟩 `TO-BE` (MVP) | Begrundelse for udviklingen |
| :--- | :--- | :---: | :---: | :--- |
| **Gravity Creators** *(Frontstage — 🎯 Fokus)* | Hvor stærk er kundelock-in / *switching costs*? | **0** | **+2** | Fysisk opbevaring alene kræver, at kunden selv holder styr på bunken (`0`); digital kundeportefølje fjerner friktionen og skaber stærk fastholdelse (`+2`). |
| **Activity Differentiators** *(Backstage)* | Skaber aktiviteterne unik værdi / høj effektivitet? | **-2** | **+1** | Manuelt lager og dobbelttjek skaber spild i dag (`-2`); digital registrering på kunde, ordre og lagerplacering fjerner dobbeltarbejde (`+1`). |
| ⭐ **Cost Differentiators (*Technologists*)** *(Profit Formula)* | Bruger vi teknologi til at opnå en skarp omkostningsstruktur? | **-1** | **+1** | Manuel arbejdstid og dyre faste/SaaS-udgifter trækker ned i dag (`-1`); lokal Docker-drift + åbne API'er erstatter manuel tid uden nye SaaS/PaaS-abonnementer (`+1`). |

---

## 5. Innovationsrisiko for `TO-BE` (MVP — *Exploit / Safe Play*)

Jf. Osterwalder et al. (2020, s. 18–19) vurderes skiftet fra `AS-IS` til `TO-BE` på de **4 innovationsrisici**:

| Risiko-type | Vurdering for `TO-BE` (MVP) |
| :--- | :--- |
| **Desirability** *(Vil kunderne/brugerne have det?)* | **Lav risiko:** Både ejere (behov for hurtigt lageroverblik uden dobbelttjek) og kunder (efterspørger overblik over deres opbevarede kort) har bekræftet behovet. |
| **Feasibility** *(Kan vi bygge og drifte det?)* | **Lav–mellem risiko:** Bygges som 3-lags Python-applikation i lokal Docker med PostgreSQL, REST API, OBS-venligt UI og manuel fallback ved kortopslag/scanning. |
| **Viability** *(Kan det betale sig?)* | **Lav risiko:** Ingen løbende cloud- eller SaaS-omkostninger (lokal Docker + åbne API'er), samtidig med at løsningen sparer manuel kontroltid og styrker kundefastholdelsen. |
| **Adaptability** *(Passer det til omverdenen?)* | **Lav risiko:** Ports & Adapters-arkitektur sikrer, at eksterne integrationer (kort-API, scanner, Shopify) kan udskiftes uden ændringer i kernen. |

---

## 6. Den røde tråd til resten af eksamensprojektet

1. **Forretningsdesign (`BMC`, `VPC`, `TOWS` → `BMP`):**  
   De 3 udvalgte patterns omsætter direkte de prioriterede strategier fra [tows_matrix.md](file:///c:/Users/Hunte/Documents/EK/3%20Semester/Eksamensprojekt-PackMedOs/eksamensarbejde/team/forretningsdesign/metoder/tows_matrix.md) (`S2 + T3`, `W2 + O2`, `W3 + O3`) til sammenhængende forretningsværdi i [BMC As-Is_To-Be_LEAP.md](file:///c:/Users/Hunte/Documents/EK/3%20Semester/Eksamensprojekt-PackMedOs/eksamensarbejde/team/forretningsdesign/modeller/bmc/BMC%20As-Is_To-Be_LEAP.md).
2. **Systemudvikling (`User Stories`, `Domænemodel`, `Class/ER`):**  
   **Activity Differentiators** (hurtig digital registrering af poser og kort) og **Gravity Creators** (digital kundeportefølje + forberedelse til bytning/store credit) driver direkte de prioriterede krav og domænemodellen.
3. **Softwarearkitektur & IT-infrastruktur:**  
   **Cost Differentiators (*Technologists*)** begrunder valget af **lokal Docker Compose-drift** (ingen PaaS) samt **Ports & Adapters** omkring åbne kort-API'er og lokal open source-kortgenkendelse.

---

## Litteraturliste

- Osterwalder, A., Pigneur, Y., Etiemble, F. & Smith, A. (2020) *The Invincible Company: How to Constantly Reinvent Your Organization with Inspiration From the World's Best Business Models*. Hoboken, NJ: John Wiley & Sons.
- Osterwalder, A. & Pigneur, Y. (2010) *Business Model Generation: A Handbook for Visionaries, Game Changers, and Challengers*. Hoboken, NJ: John Wiley & Sons.
