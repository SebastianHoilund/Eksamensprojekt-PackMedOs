# TOWS-Matrix — Post-it-klar (Pack Med Os)

> **Formål:** Omsætte de højest prioriterede punkter fra [swot_analyse.md](file:///c:/Users/rosal/Desktop/it-arkitektur/3.sem%20eksamen/Eksamensprojekt-PackMedOs/eksamensarbejde/team/modeller/swot_analyse.md) til konkrete strategier og anbefalinger, der danner overgangen fra `AS-IS` til `TO-BE` (projektets MVP) og `LEAP` (fremtidig forretningsudvikling).  
> **Metodekrav:**  
> - Kun de højtprioriterede elementer fra SWOT-prioriteringsmatricerne indgår (`S1–S3`, `W2–W3`, `O1–O3`, `T2–T4`). Lavt prioriterede elementer (`S4`, `W1`, `O4`, `T1`) er frasorteret.  
> - **1-til-1 parringsregel:** Hver strategi i TOWS parrer **præcis ét internt forhold med præcis ét eksternt forhold** (`1×S + 1×O`, `1×W + 1×O`, `1×S + 1×T` eller `1×W + 1×T`).  
> **Farvekode (forslag til FigJam):**  
> - 🟩 **Grøn post-it** = `TO-BE` (understøttes direkte af projektets MVP eller nuværende kerneforretning)  
> - 🟪 **Lilla post-it** = `Fremtid / LEAP` (langsigtet udvidelse oven på kortlagersystemet)

---

## 1. TOWS-Matrix (Kun `1 + 1` pr. strategi)

| **INTERN $\rightarrow$<br>EKSTERN $\downarrow$** | **STRENGTHS (Styrker)**<br>• **S1:** To værter på streamen (ping-pong & dialog)<br>• **S2:** Høj kundetillid & gratis opbevaring (*Saml til bunke*)<br>• **S3:** Innovative egne koncepter (*packpot*, giveaways, Discord) | **WEAKNESSES (Svagheder)**<br>• **W2:** Intet digitalt lager (kun ziplock-poser & Billy-reol)<br>• **W3:** Høje faste udgifter ift. skala (kontor, forsikring, `e-conomic` ~2.000 kr./md.) |
| :--- | :--- | :--- |
| **OPPORTUNITIES (Muligheder)**<br>• **O1:** Lav differentiering blandt de ~6 danske konkurrenter<br>• **O2:** Eksisterende efterspørgsel på kortbytning (Discord)<br>• **O3:** Tilgængelige eksterne kort- og pris-API'er (*Cardmarket*, *PriceCharting*, *Pokémon TCG API*) | **MAXI / MAXI (`SO` — `1 S + 1 O`)**<br>*Brug en styrke til at maksimere en mulighed*<br><br>🟩 **`S1 + O1` — Skil jer markant ud på 2-værts-underholdning:**<br>Brug de to værters dynamiske ping-pong og tætte chat-dialog (`S1`) aktivt til at positionere Pack Med Os mod de ~6 danske konkurrenter, der streamer alene med rent salgsfokus (`O1`).<br><br>🟪 **`S2 + O2` — Opkøb opbevarede kort mod *Store Credit* (*LEAP*):**<br>Udnyt at kundernes kort allerede ligger fysisk på lager med høj tillid (`S2`) til fremover at tilbyde opkøb af kort mod *store credit*, så kundernes efterspørgsel på at omsætte/bytte kort (`O2`) fastholdes i egen webshop. | **MINI / MAXI (`WO` — `1 W + 1 O`) ⭐ *(Projektets Kerne-MVP)***<br>*Formindsk en svaghed for at maksimere en mulighed*<br><br>🟩 **`W2 + O2` — Byg digitalt kortlager & online kundeportefølje (*MVP*):**<br>Eliminér det manglende digitale lager (`W2`) ved at bygge et internt kortlagersystem med et REST API til kundeporteføljer, så kunderne får overblik over deres opbevarede kort og nemmere kan bytte i communityet (`O2`).<br><br>🟩 **`W3 + O3` — Brug åbne kort-API'er frem for dyr betalings-app (*MVP*):**<br>Undgå at belaste de i forvejen høje faste udgifter (`W3`) med en færdig kort-app til 400 kr./md. ved i stedet at koble jeres eget kortlagersystem op på tilgængelige eksterne kort-API'er (`O3`). |
| **THREATS (Trusler)**<br>• **T2:** Konkurrenter overvåger og kopierer deres koncepter<br>• **T3:** Priskonkurrence fra Bilka samt *Whatnot* & *Cardmarket*<br>• **T4:** Høje platformgebyrer og skat på Twitch (~10 kr. tilbage af 100 kr.) | **MAXI / MINI (`ST` — `1 S + 1 T`)**<br>*Brug en styrke til at minimere en trussel*<br><br>🟩 **`S2 + T3` — Skab *Gravity Creator* (lock-in) gennem kortopbevaring:**<br>Brug den gratis fysiske kortopbevaring (*Saml til bunke*) kombineret med en ny digital portefølje (`S2`) til at øge kundeloyaliteten, så kunderne vælger Pack Med Os frem for billigere pakker i Bilka eller *Cardmarket* (`T3`).<br><br>🟩 **`S1 + T2` — Gør værtsparrets personlighed til værn mod copycats:**<br>Konkurrenter kan kopiere hjemmeside og koncepter (`T2`), men de kan ikke kopiere kemien, nærværet og relationen mellem Jonas og Lars som værtspar (`S1`).<br><br>🟩 **`S3 + T4` — Brug Twitch-penge på giveaways og flyt salg til shoppen:**<br>Da Twitch og skat æder ~90 % af sub-indtægterne (`T4`), fastholdes strategien om at bruge Twitch-indtægter på community-giveaways (`S3`) og i stedet lede kundernes køb over i pakker på webshoppen. | **MINI / MINI (`WT` — `1 W + 1 T`)**<br>*Formindsk en svaghed for at minimere en trussel*<br><br>🟩 **`W2 + T2` — Skab et internt systemforspring der ikke kan kopieres udefra:**<br>Erstat den manuelle håndtering i ziplock-poser og Billy-reol (`W2`) med et skræddersyet internt kortlager- og lokationssystem; mens konkurrenter let kan kopiere synlige tiltag på streamen (`T2`), kan de ikke kopiere en effektiv bagvedliggende IT-arkitektur. |

---

## 2. Den røde tråd fra TOWS til resten af eksamensprojektet

TOWS-matrixen binder forretningsanalysen direkte sammen med jeres procesoptimering, kravspecifikation og softwarearkitektur:

1. **Argument for projektets MVP (`MINI/MAXI: W2 + O2` og `W3 + O3`):**
   - Peger direkte på behovet for at udvikle **et internt digitalt kortlagersystem** (til Streamer og Lager/backoffice) samt **et dokumenteret REST API**, der udstiller kundens opbevarede kort som en digital portefølje, uden at påføre virksomheden dyre månedlige licensomkostninger.
2. **Argument for arkitektonisk udskiftelighed (`W3 + O3` og `W2 + T2`):**
   - Begrunder valget af en **3-lags modulær monolit med Ports & Adapters**, hvor eksterne kort- og pris-API'er (*Pokémon TCG API*, *Cardmarket*, *PriceCharting*) isoleres bag en port/adapter med lokal cache.
3. **Argument for Business Model Patterns & `BMC TO-BE / LEAP` (`S2 + T3` og `S2 + O2`):**
   - Viser hvordan kombinationen af fysisk opbevaring (*Saml til bunke*) og en digital kundeportefølje fungerer som en **Gravity Creator** (kundelock-in mod Bilka/konkurrenter), der samtidig lægger det tekniske fundament for fremtidigt opkøb af kort mod **Store Credit (`LEAP`)**.
