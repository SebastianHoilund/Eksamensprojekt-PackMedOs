# SWOT-analyse & Prioriteringsmatricer — Post-it-klar (Pack Med Os)

> **Formål:** Situationsanalyse af Pack Med Os **LIGE NU (`AS-IS`)** baseret på ekspertinterview, første møde og gennemgang af `packmedos.dk`.  
> **Metode (jf. Forretningsdesign lek. 3):**  
> - **Interne forhold (`Strengths` & `Weaknesses`):** Forhold som virksomheden selv kontrollerer. Vurderes i **Prioriteringsmatrix (Vigtighed × Præstation)**.  
> - **Eksterne forhold (`Opportunities` & `Threats`):** Forhold i omverdenen lige nu, som virksomheden ikke selv kontrollerer. Vurderes i **Sandsynlighed/konsekvens-matrix**.  
> - **Sammenhæng (rød tråd):** De højest prioriterede punkter føres videre til [tows_matrix.md](file:///c:/Users/rosal/Desktop/it-arkitektur/3.sem%20eksamen/Eksamensprojekt-PackMedOs/eksamensarbejde/team/modeller/tows_matrix.md), hvor de parres `1 + 1`.

---

## 1. SWOT-analyse (`AS-IS` — Lige nu)

### Strengths *(Interne styrker)*
- **S1:** To værter på streamen giver dynamisk ping-pong og tættere dialog med chatten.
- **S2:** Høj kundetillid og gratis opbevaring (*Saml til bunke* i fysiske kasser pr. kunde).
- **S3:** Innovative egne koncepter (*packpot*, *Marbles*-giveaways, aktivt Discord-community).
- **S4:** Fordi det er en hobby, geninvesterer de alt og behøver ikke løn.

### Weaknesses *(Interne svagheder)*
- **W1:** Hovedpine begrænser streamtid til 1–2 timer få dage om ugen.
- **W2:** Intet digitalt lager (kort ligger i ziplock-poser og Billy-reol uden digital registrering).
- **W3:** Høje faste udgifter ift. skala (nyt kontor/husleje, forsikring og `e-conomic` steget fra 300 kr. til ~2.000 kr./md.).

### Opportunities *(Eksterne muligheder)*
- **O1:** Lav differentiering blandt de ca. 6 danske rip-and-ship-konkurrenter.
- **O2:** Eksisterende efterspørgsel på kortbytning blandt samlere (kunder bytter allerede uformelt med hinanden på Discord under stream).
- **O3:** Tilgængelige eksterne kort- og pris-API'er (fx *Cardmarket API*, *PriceCharting*, *Pokémon TCG API*) gør realtids-prisopslag muligt.
- **O4:** Aften- og oplevelsesmarked (kunder efterspørger live-spænding og køb om aftenen kl. 22, hvor fysiske butikker som Bilka har lukket).

### Threats *(Eksterne trusler)*
- **T1:** Høj volatilitet på Pokémon-kortmarkedet (kortenes værdi er drevet af hype/samlerværdi og svinger fra dag til dag).
- **T2:** Konkurrenter kopierer koncepter (andre danske rip-and-ship-streamere overvåger og kopierer deres tiltag).
- **T3:** Priskonkurrence og internationale platforme (fysiske detailkæder som Bilka sælger pakker billigere; *Whatnot* og *Cardmarket* dominerer internationalt).
- **T4:** Høje platformgebyrer og skat på streaming (Twitch tager ~50 % + skat, så kun ~10 kr. ud af 100 kr. er tilbage; fald fra 200 til 40 subs).

---

## 2. Prioriteringsmatrix — Interne forhold (`S1–S4` & `W1–W3`)

| Vigtighed | Svaghed (`W1–W3`) | Styrke (`S1–S4`) |
| :--- | :--- | :--- |
| **Stor vigtighed** *(Med i TOWS)* | 🎯 **Klart indsatsområde:** `W2`, `W3` | ⭐ **Fortsæt det gode arbejde:** `S1`, `S2`, `S3` |
| **Lille vigtighed** *(Frasorteres)* | ⚪ **Ikke høj prioritering:** `W1` | ⚪ **Mulig besparelse ("Overkilling"):** `S4` |

### Begrundelse for intern prioritering
- 🎯 **`W2` (Stor vigtighed / Svaghed):** Højeste prioritet — manglen på et digitalt lager skaber manuelt kontrolarbejde og forhindrer kunder i at se deres egne kort.
- 🎯 **`W3` (Stor vigtighed / Svaghed):** De høje faste udgifter gør dyre tredjeparts-abonnementer (fx kortgenkendelses-app til 400 kr./md.) uattraktive.
- ⭐ **`S1`, `S2`, `S3` (Stor vigtighed / Styrker):** 2-værts-formatet (`S1`), *Saml til bunke*-opbevaringen (`S2`) og egne community-koncepter (`S3`) er kernen i kundeloyaliteten og fundamentet for en digital portefølje.
- ⚪ **`W1` & `S4` (Lille vigtighed — frasorteres før TOWS):** At streamtiden er 1–2 timer pga. hovedpine (`W1`), og at de ikke hæver løn (`S4`), er accepterede rammevilkår ved deres hobbyforretning.

---

## 3. Sandsynlighed / Konsekvens-matrix — Eksterne forhold (`O1–O4` & `T1–T4`)

### 3.1 Mulighedsmatrix (`Opportunities: O1–O4`)

| Konsekvens (Attraktivitet) | Stor sandsynlighed | Lille sandsynlighed |
| :--- | :--- | :--- |
| **Meget attraktiv** *(Med i TOWS)* | ⭐ `O1`, `O2`, `O3` | — |
| **Mindre attraktiv** *(Frasorteres)* | ⚪ `O4` | — |

- ⭐ **`O1`, `O2`, `O3` (Meget attraktiv / Stor sandsynlighed):** Lav differentiering hos konkurrenter (`O1`), aktiv byttekultur på Discord (`O2`) og tilgængelige kort-API'er (`O3`) er til stede lige nu og kan udnyttes direkte.
- ⚪ **`O4` (Mindre attraktiv — frasorteres før TOWS):** Aftenmarkedet kl. 22 giver fast salg på streamdagene, men kan ikke skaleres yderligere pga. det faste loft på streamtid.

### 3.2 Trusselsmatrix (`Threats: T1–T4`)

| Konsekvens (Alvorlighed) | Stor sandsynlighed | Lille sandsynlighed |
| :--- | :--- | :--- |
| **Meget alvorlig** *(Med i TOWS)* | ⚠️ `T2`, `T3`, `T4` | ⚪ `T1` *(Frasorteres)* |
| **Mindre alvorlig** | — | — |

- ⚠️ **`T2`, `T3`, `T4` (Meget alvorlig / Stor sandsynlighed):** Copycat-konkurrenter (`T2`), priskonkurrence fra Bilka/*Cardmarket* (`T3`) og høje Twitch-gebyrer (`T4`) påvirker forretningen direkte i hverdagen.
- ⚪ **`T1` (Lille sandsynlighed — frasorteres før TOWS):** Selvom priser på enkeltkort svinger, er sandsynligheden for, at hele Pokémon-kortmarkedet falder til nul, meget lav.

---

## 4. Udvalgte punkter der tages med til TOWS

- **Strengths:** `S1`, `S2`, `S3` *(frasorteret: `S4`)*
- **Weaknesses:** `W2`, `W3` *(frasorteret: `W1`)*
- **Opportunities:** `O1`, `O2`, `O3` *(frasorteret: `O4`)*
- **Threats:** `T2`, `T3`, `T4` *(frasorteret: `T1`)*
