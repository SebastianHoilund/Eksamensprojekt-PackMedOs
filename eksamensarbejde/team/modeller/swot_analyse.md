# SWOT-analyse & Prioriteringsmatricer — Post-it-klar (Pack Med Os)

> **Formål:** Situationsanalyse af Pack Med Os **LIGE NU (`AS-IS`)** baseret på ekspertinterview, første møde og gennemgang af `packmedos.dk`.  
> **Metode (jf. Forretningsdesign lek. 3):**  
> - **Interne forhold (`Strengths` & `Weaknesses`):** Forhold som virksomheden selv kan kontrollere (input fra Business Model Canvas `AS-IS`). Vurderes i **Prioriteringsmatrix (Vigtighed × Præstation)**.  
> - **Eksterne forhold (`Opportunities` & `Threats`):** Forhold og tendenser i omverdenen lige nu, som virksomheden ikke selv kan kontrollere (input fra omverdens-/konkurrentanalyse). Vurderes i **Sandsynlighed/konsekvens-matrix**.  
> - **Sammenhæng (rød tråd):** De højest prioriterede punkter føres direkte videre til [tows_matrix.md](file:///c:/Users/rosal/Desktop/it-arkitektur/3.sem%20eksamen/Eksamensprojekt-PackMedOs/eksamensarbejde/team/modeller/tows_matrix.md), hvor de parres `1 + 1` til konkrete strategier for `TO-BE` (MVP) og `LEAP`.

---

## 1. SWOT-analyse (`AS-IS` — Lige nu)

| **STRENGTHS (Interne styrker)** | **WEAKNESSES (Interne svagheder)** |
| :--- | :--- |
| • **S1:** To værter på streamen giver dynamisk ping-pong og tættere dialog med chatten.<br>• **S2:** Høj kundetillid og gratis opbevaring (*Saml til bunke* i fysiske kasser pr. kunde).<br>• **S3:** Innovative egne koncepter (*packpot*, *Marbles*-giveaways, aktivt Discord-community).<br>• **S4:** Fordi det er en hobby, geninvesterer de alt og behøver ikke løn. | • **W1:** Hovedpine begrænser streamtid til 1–2 timer få dage om ugen.<br>• **W2:** Intet digitalt lager (kort ligger i ziplock-poser og Billy-reol uden digital registrering).<br>• **W3:** Høje faste udgifter ift. skala (nyt kontor/husleje, forsikring og `e-conomic` steget fra 300 kr. til ~2.000 kr./md.). |
| **OPPORTUNITIES (Eksterne muligheder)** | **THREATS (Eksterne trusler)** |
| • **O1:** Lav differentiering blandt de ca. 6 danske rip-and-ship-konkurrenter.<br>• **O2:** Eksisterende efterspørgsel på kortbytning blandt samlere (kunder bytter allerede uformelt med hinanden på Discord under stream).<br>• **O3:** Tilgængelige eksterne kort- og pris-API'er (fx *Cardmarket API*, *PriceCharting*, *Pokémon TCG API*) gør realtids-prisopslag muligt.<br>• **O4:** Aften- og oplevelsesmarked (kunder efterspørger live-spænding og køb om aftenen kl. 22, hvor fysiske butikker som Bilka har lukket). | • **T1:** Høj volatilitet på Pokémon-kortmarkedet (kortenes værdi er drevet af hype/samlerværdi og svinger fra dag til dag).<br>• **T2:** Konkurrenter kopierer koncepter (andre danske rip-and-ship-streamere overvåger og kopierer deres tiltag).<br>• **T3:** Priskonkurrence og internationale platforme (fysiske detailkæder som Bilka sælger pakker billigere; *Whatnot* og *Cardmarket* dominerer internationalt).<br>• **T4:** Høje platformgebyrer og skat på streaming (Twitch tager ~50 % + skat, så kun ~10 kr. ud af 100 kr. er tilbage; fald fra 200 til 40 subs). |

---

## 2. Prioriteringsmatrix — Interne forhold (`S1–S4` & `W1–W3`)

Matricen vurderer de interne styrker og svagheder ud fra deres **vigtighed for forretningen/værdiskabelsen** og **nuværende præstation** for at udvælge de punkter, der skal arbejdes videre med i TOWS-matrixen.

| **VIGTIGHED $\downarrow$ \ PRÆSTATION $\rightarrow$** | **SVAGHED (`W1–W3`)** | **STYRKE (`S1–S4`)** |
| :--- | :--- | :--- |
| **STOR VIGTIGHED**<br>*(Tages med videre i TOWS)* | 🎯 **Klart indsatsområde:**<br><br>• **W2:** Intet digitalt lager (kort ligger i ziplock-poser og Billy-reol uden digital registrering). *(Højeste prioritet — skaber manuelt kontrolarbejde og forhindrer kunder i at se deres egne kort).*<br>• **W3:** Høje faste udgifter ift. skala (nyt kontor/husleje, forsikring og `e-conomic` steget til ~2.000 kr./md.). *(Gør dyre tredjeparts-abonnementer som kortgenkendelse til 400 kr./md. uattraktive).* | ⭐ **Fortsæt det gode arbejde:**<br><br>• **S1:** To værter på streamen giver dynamisk ping-pong og tættere dialog med chatten. *(Stærkeste differentiering på selve live-oplevelsen).*<br>• **S2:** Høj kundetillid og gratis opbevaring (*Saml til bunke* i fysiske kasser pr. kunde). *(Kernefundamentet for kundeloyalitet og fremtidig digital portefølje).*<br>• **S3:** Innovative egne koncepter (*packpot*, *Marbles*-giveaways, aktivt Discord-community). *(Skaber fastholdelse og ekstra oplevelsesværdi).* |
| **LILLE VIGTIGHED**<br>*(Frasorteres før TOWS)* | ⚪ **Ikke høj prioritering:**<br><br>• **W1:** Hovedpine begrænser streamtid til 1–2 timer få dage om ugen. *(Accepteret præmis for Jonas og Lars, da de driver virksomheden som hobbyprojekt og ikke ønsker at streame flere timer).* | ⚪ **Mulig besparelse ("Overkilling"):**<br><br>• **S4:** Fordi det er en hobby, geninvesterer de alt og behøver ikke løn. *(Giver økonomisk råderum, men er et internt ejervalg frem for en aktiv konkurrenceparameter over for kunden).* |

---

## 3. Sandsynlighed / Konsekvens-matrix — Eksterne forhold (`O1–O4` & `T1–T4`)

Matricerne vurderer de eksterne muligheder og trusler ud fra **sandsynligheden for, at de indtræffer**, samt **konsekvensen (attraktivitet/alvorlighed)** for Pack Med Os.

### 3.1 Mulighedsmatrix (`Opportunities: O1–O4`)

| **KONSEKVENS (Attraktivitet) $\downarrow$ \ SANDSYNLIGHED $\rightarrow$** | **STOR SANDSYNLIGHED** | **LILLE SANDSYNLIGHED** |
| :--- | :--- | :--- |
| **MEGET ATTRAKTIV**<br>*(Tages med videre i TOWS)* | ⭐ **Fokusmuligheder til TOWS:**<br><br>• **O1:** Lav differentiering blandt de ca. 6 danske rip-and-ship-konkurrenter.<br>• **O2:** Eksisterende efterspørgsel på kortbytning blandt samlere (kunder bytter allerede uformelt med hinanden på Discord under stream).<br>• **O3:** Tilgængelige eksterne kort- og pris-API'er (fx *Cardmarket API*, *PriceCharting*, *Pokémon TCG API*) gør realtids-prisopslag muligt. | *(Ingen)* |
| **MINDRE ATTRAKTIV**<br>*(Frasorteres før TOWS)* | ⚪ **Sekundær mulighed:**<br><br>• **O4:** Aften- og oplevelsesmarked (kunder efterspørger live-spænding og køb om aftenen kl. 22, hvor fysiske butikker som Bilka har lukket). *(Giver løbende aftensalg, men skaleringen er naturligt begrænset af den faste streamtid).* | *(Ingen)* |

### 3.2 Trusselsmatrix (`Threats: T1–T4`)

| **KONSEKVENS (Alvorlighed) $\downarrow$ \ SANDSYNLIGHED $\rightarrow$** | **STOR SANDSYNLIGHED** | **LILLE SANDSYNLIGHED** |
| :--- | :--- | :--- |
| **MEGET ALVORLIG**<br>*(Tages med videre i TOWS)* | ⚠️ **Fokustrusler til TOWS:**<br><br>• **T2:** Konkurrenter kopierer koncepter (andre danske rip-and-ship-streamere overvåger og kopierer deres tiltag).<br>• **T3:** Priskonkurrence og internationale platforme (fysiske detailkæder som Bilka sælger pakker billigere; *Whatnot* og *Cardmarket* dominerer internationalt).<br>• **T4:** Høje platformgebyrer og skat på streaming (Twitch tager ~50 % + skat, så kun ~10 kr. ud af 100 kr. er tilbage; fald fra 200 til 40 subs). | ⚪ **Lav sandsynlighed for totalt kollaps (frasorteres før TOWS):**<br><br>• **T1:** Høj volatilitet på Pokémon-kortmarkedet (kortenes værdi er drevet af hype/samlerværdi og svinger fra dag til dag). *(Selvom enkeltkort svinger i pris, er sandsynligheden for at hele Pokémon-brandet mister al værdi lille).* |
| **MINDRE ALVORLIG** | *(Ingen)* | *(Ingen)* |

---

## 4. Opsamling: Udvalgte højtprioriterede punkter til TOWS

Ud fra prioriteringsmatricerne ovenfor frasorteres de lavt prioriterede punkter (`S4`, `W1`, `O4`, `T1`), så kun de mest strategisk relevante punkter føres videre til [tows_matrix.md](file:///c:/Users/rosal/Desktop/it-arkitektur/3.sem%20eksamen/Eksamensprojekt-PackMedOs/eksamensarbejde/team/modeller/tows_matrix.md):

- **Strengths:** `S1`, `S2`, `S3`
- **Weaknesses:** `W2`, `W3`
- **Opportunities:** `O1`, `O2`, `O3`
- **Threats:** `T2`, `T3`, `T4`
