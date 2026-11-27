# TOWS-Matrix — Post-it-klar (Pack Med Os)

> **Formål:** Omsætte de højest prioriterede punkter fra [swot_analyse.md](file:///c:/Users/rosal/Desktop/it-arkitektur/3.sem%20eksamen/Eksamensprojekt-PackMedOs/eksamensarbejde/team/modeller/swot_analyse.md) til konkrete strategier for `TO-BE` (projektets MVP) og `LEAP` (fremtidig udvidelse).  
> **Metodekrav:**  
> - Kun de højtprioriterede elementer fra SWOT indgår (`S1–S3`, `W2–W3`, `O1–O3`, `T2–T4`).  
> - **1-til-1 parringsregel:** Hver strategi parrer **præcis ét internt forhold med præcis ét eksternt forhold** (`1 + 1`).  
> **Farvekode (forslag til FigJam):**  
> - 🟩 **Grøn post-it** = `TO-BE` (projektets MVP eller nuværende kerneforretning)  
> - 🟪 **Lilla post-it** = `Fremtid / LEAP` (langsigtet udvidelse oven på kortlagersystemet)

---

## 1. Hurtigt Matrix-overblik

| Ekstern \ Intern | **Strengths (`S1`, `S2`, `S3`)** | **Weaknesses (`W2`, `W3`)** |
| :--- | :--- | :--- |
| **Opportunities (`O1`, `O2`, `O3`)** | **MAXI / MAXI (`SO`):**<br>• 🟩 `S1 + O1` — 2-værts-differentiering<br>• 🟪 `S2 + O2` — Opkøb mod *Store Credit* *(LEAP)* | **MINI / MAXI (`WO` — Kerne-MVP):**<br>• 🟩 `W2 + O2` — Digitalt kortlager & kundeportefølje<br>• 🟩 `W3 + O3` — Brug åbne kort-API'er frem for dyr app |
| **Threats (`T2`, `T3`, `T4`)** | **MAXI / MINI (`ST`):**<br>• 🟩 `S2 + T3` — *Gravity Creator* (lock-in) via opbevaring<br>• 🟩 `S1 + T2` — Værtsparrets kemi som værn mod copycats<br>• 🟩 `S3 + T4` — Twitch-penge til giveaways, salg i shoppen | **MINI / MINI (`WT`):**<br>• 🟩 `W2 + T2` — Internt systemforspring der ikke kan kopieres udefra |

---

## 2. Post-it-klare strategier (1 + 1 parringer)

### MAXI / MAXI (`SO-strategier` — Brug en styrke til at udnytte en mulighed)
- 🟩 **`S1 + O1` — Skil jer markant ud på 2-værts-underholdning:**
  Brug de to værters dynamiske ping-pong og tætte chat-dialog (`S1`) aktivt til at positionere Pack Med Os mod de ~6 danske konkurrenter, der streamer alene med rent salgsfokus (`O1`).
- 🟪 **`S2 + O2` — Opkøb opbevarede kort mod *Store Credit* *(LEAP)*:**
  Udnyt at kundernes kort allerede ligger fysisk på lager med høj tillid (`S2`) til fremover at tilbyde opkøb af kort mod *store credit*, så kundernes efterspørgsel på at omsætte/bytte kort (`O2`) fastholdes i egen webshop.

---

### MINI / MAXI (`WO-strategier` — Formindsk en svaghed ved at udnytte en mulighed) ⭐ *Kerne-MVP*
- 🟩 **`W2 + O2` — Byg digitalt kortlager & online kundeportefølje *(MVP)*:**
  Eliminér det manglende digitale lager (`W2`) ved at bygge et internt kortlagersystem med et REST API til kundeporteføljer, så kunderne får overblik over deres opbevarede kort og nemmere kan bytte i communityet (`O2`).
- 🟩 **`W3 + O3` — Brug åbne kort-API'er frem for dyr betalings-app *(MVP)*:**
  Undgå at belaste de i forvejen høje faste udgifter (`W3`) med en færdig kort-app til 400 kr./md. ved i stedet at koble jeres eget kortlagersystem op på tilgængelige eksterne kort-API'er (`O3`).

---

### MAXI / MINI (`ST-strategier` — Brug en styrke til at minimere en trussel)
- 🟩 **`S2 + T3` — Skab *Gravity Creator* (lock-in) gennem kortopbevaring:**
  Brug den gratis fysiske kortopbevaring (*Saml til bunke*) kombineret med en ny digital portefølje (`S2`) til at øge kundeloyaliteten, så kunderne vælger Pack Med Os frem for billigere pakker i Bilka eller *Cardmarket* (`T3`).
- 🟩 **`S1 + T2` — Gør værtsparrets personlighed til værn mod copycats:**
  Konkurrenter kan kopiere hjemmeside og koncepter (`T2`), men de kan ikke kopiere kemien, nærværet og relationen mellem Jonas og Lars som værtspar (`S1`).
- 🟩 **`S3 + T4` — Brug Twitch-penge på giveaways og flyt salg til shoppen:**
  Da Twitch og skat æder ~90 % af sub-indtægterne (`T4`), fastholdes strategien om at bruge Twitch-indtægter på community-giveaways (`S3`) og i stedet lede kundernes køb over i pakker på webshoppen.

---

### MINI / MINI (`WT-strategier` — Formindsk en svaghed for at minimere en trussel)
- 🟩 **`W2 + T2` — Skab et internt systemforspring der ikke kan kopieres udefra:**
  Erstat den manuelle håndtering i ziplock-poser og Billy-reol (`W2`) med et skræddersyet internt kortlager- og lokationssystem; mens konkurrenter let kan kopiere synlige tiltag på streamen (`T2`), kan de ikke kopiere en effektiv bagvedliggende IT-arkitektur.

---

## 3. Den røde tråd fra TOWS til resten af eksamensprojektet

1. **Argument for projektets MVP (`W2 + O2` og `W3 + O3`):**
   Peger direkte på behovet for at udvikle **et internt digitalt kortlagersystem** samt **et dokumenteret REST API**, der udstiller kundens opbevarede kort som en digital portefølje uden dyre månedlige licensomkostninger.
2. **Argument for arkitektonisk udskiftelighed (`W3 + O3` og `W2 + T2`):**
   Begrunder valget af en **3-lags modulær monolit med Ports & Adapters**, hvor eksterne kort- og pris-API'er isoleres bag en port/adapter med lokal cache.
3. **Argument for Business Model Patterns & `BMC TO-BE / LEAP` (`S2 + T3` og `S2 + O2`):**
   Viser hvordan kombinationen af fysisk opbevaring (*Saml til bunke*) og en digital kundeportefølje fungerer som en **Gravity Creator** (kundelock-in), der samtidig lægger fundamentet for fremtidigt opkøb mod **Store Credit (`LEAP`)**.
