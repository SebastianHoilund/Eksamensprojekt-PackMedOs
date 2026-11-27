# Database- og Inventarkoncept – PackMedOs

Dette dokument beskriver det systemmæssige og fysiske koncept for PackMedOs' lager- og inventarsystem samt de arkitektoniske overvejelser og afvejninger, der ligger bag datamodellen.

---

## 1. Overordnet koncept: Single Source of Truth

Kernen i systemet er at **adskille fysisk placering fra logisk ejerskab** (et såkaldt *vaulting*-mønster). Databasen fungerer som virksomhedens **Single Source of Truth** for, hvem der ejer hvert enkelt kort, og hvor det befinder sig i sin livscyklus.

* **Ingen fysisk vedligeholdelse ved digitale handler:** Brugere kan bytte kort med hinanden, sælge kort til PackMedOs for storecredit, donere eller foretage andre fremtidige manipulationer, uden at en lagermedarbejder skal røre ved kasserne på reolen.
* **Fysisk håndtering kun ved ind- og udlægning:** Poser håndteres fysisk, når en pakke åbnes og lægges på lager, og først igen når en kunde anmoder om at få tilsendt hele eller dele af sine kort.

---

## 2. Systemets flow (End-to-End)

### A. Pakkeåbning, scanning og indlægning
1. En ordre består af `1..*` pakker. Hver åbnet pakke (typisk 10 kort) får sin egen fysiske inventarpose.
2. Under åbningen bruger streameren et separat live-scanningsværktøj, som:
   * identificerer kortets universelle ID (`univ_kort_id`),
   * og kan rendere kortets live-pris på OBS-streamen, hvis der trækkes et "hit".
3. Hvert enkelt fysisk kort registreres i databasen med:
   * et globalt unikt kort-ID (`unik_kort_id`),
   * reference til kortets universelle opslags-ID (`univ_kort_id`),
   * reference til posen (`inventar_id`),
   * ejerskab (`current_owner_id`), som ved oprettelse altid er ordrens ejer,
   * status `IN_VAULT`.
4. Posen lukkes og mærkes med sit unikke, fortløbende `InventarID` samt `OriginalOrderID` (udelukkende som praktisk reference – flere poser kan dele samme `OriginalOrderID`, men `InventarID` er altid unikt).
5. Posen lægges direkte ned i den nyeste, åbne fysiske kasse på reolen.

### B. Digitale ejerskift (byt, salg til PackMedOs, donation)
* **Byt mellem brugere:** Systemet opdaterer `current_owner_id` på de involverede kort og skriver hændelsen i historiktabellen (`OwnershipLog`) – alt sammen i én samlet **ACID-databasetransaktion**, så enten gennemføres hele byttet, eller også rulles alt tilbage.
* **Salg til PackMedOs (storecredit):** Ejerskabet på kortet skifter til virksomhedens egen systemkonto (`role = SYSTEM_COMPANY`), samtidig med at kundens `store_credit` opskrives i samme transaktion. Kortet forbliver fysisk urørt i sin oprindelige pose.
* **Donation (fx til Julemærkehjemmene):** Ejerskabet på kortet skifter til en dedikeret donationskonto (`role = SYSTEM_DONATION`), og hændelsen logges i `OwnershipLog` med `type = 'DONATION'` i én ACID-transaktion. Kortets `status` forbliver `IN_VAULT`, så det senere kan indgå i en samlet `Shipment` (`PENDING_SHIPMENT` → `SHIPPED`), når donationen pakkes og sendes afsted.

### C. Kundens digitale portefølje
* Frontend kan til enhver tid vise en brugers samlede portefølje på tværs af alle poser med en enkel og hurtig SQL-forespørgsel på `current_owner_id` og `status = 'IN_VAULT'`, joinet med `CardCatalog` for kortnavn, sæt, billede og aktuel cached pris:

```sql
SELECT c.unik_kort_id, cat.name, cat.set_code, cat.card_number, cat.variant, cat.image_url, cat.cached_price
FROM card_item c
JOIN card_catalog cat ON c.univ_kort_id = cat.univ_kort_id
WHERE c.current_owner_id = 42
  AND c.status = 'IN_VAULT';
```

*(For optimal ydeevne bør der oprettes database-indekser på `card_item(current_owner_id)` og `card_item(inventar_id)`).*

### D. Fysisk pluk og forsendelse
1. Når en kunde bestiller forsendelse af hele eller dele af sine kort, oprettes en `Shipment` med tilhørende `ShipmentItem`-rækker, og de valgte kort skifter status til `PENDING_SHIPMENT` (så de ikke samtidig kan byttes eller sælges).
2. Systemet genererer en plukliste grupperet efter `InventarID`:
   * Hvis **alle** tilbageværende `IN_VAULT`/`PENDING_SHIPMENT`-kort i en pose skal med i forsendelsen, viser systemet: *"Tag hele pose #822"*.
   * Hvis kun **dele** af posen skal afsendes, viser pluklisten præcis hvilke kort der skal tages ud – inkl. kortnavn, sæt, nummer, variant og billede (hentet via `CardCatalog`).
3. Når forsendelsen er pakket og afsendt, sættes kortenes status til `SHIPPED` (kortene slettes aldrig, så historik og ordrer bevares).
4. Når det sidste kort i en pose har forladt lageret, markeres posen automatisk som `EMPTY`, og systemet kan give medarbejderen besked om, at posen nu er tom og kan kasseres.

---

## 3. Datamodel

### Tabeloversigt

| Tabel | Primærnøgle | Vigtigste felter | Ansvar |
| :--- | :--- | :--- | :--- |
| **`User`** | `user_id` | `name`, `email`, `store_credit`, `role` (`CUSTOMER`, `ADMIN`, `SYSTEM_COMPANY`, `SYSTEM_DONATION`) | Kunder, PackMedOs' systemkonto til opkøbte kort samt donationskonto |
| **`Order`** | `order_id` | `user_id`, `created_at` | Original købsordre (`1..*` poser) |
| **`InventoryBag`** | `inventar_id` *(auto-increment)* | `original_order_id`, `status` (`ACTIVE`, `EMPTY`), `created_at` | Den fysiske pose. Det sekventielle ID styrer placeringen i kasser |
| **`CardCatalog`** | `univ_kort_id` | `cardmarket_product_id`, `name`, `set_code`, `card_number`, `variant`, `image_url`, `cached_price`, `price_updated_at` | Komplet opslagstabel over Pokémon-kort + kortlevet pris-cache |
| **`CardItem`** | `unik_kort_id` | `univ_kort_id`, `inventar_id`, `current_owner_id`, `status` (`IN_VAULT`, `LOCKED_IN_TRADE`, `PENDING_SHIPMENT`, `SHIPPED`), `created_at` | Det enkelte fysiske kort (Single Source of Truth for ejerskab og tilstand) |
| **`OwnershipLog`** | `log_id` | `unik_kort_id`, `from_user_id`, `to_user_id`, `type` (`INIT`, `TRADE`, `BUYBACK`, `DONATION`, `SHIPMENT`), `reference_id`, `created_at` | Uforanderligt revisionsspor (audit trail) for alle ejerskift |
| **`Shipment`** | `shipment_id` | `user_id`, `status` (`REQUESTED`, `PICKING`, `SHIPPED`), `tracking_nr`, `created_at` | Forsendelsesordre når en kunde vil have kort sendt hjem |
| **`ShipmentItem`** | `(shipment_id, unik_kort_id)` | `picked_at` | Koblingstabel mellem forsendelse og de konkrete kort, der skal plukkes |

### ER-diagram

```mermaid
erDiagram
    User ||--o{ Order : "places"
    User ||--o{ CardItem : "owns (current_owner_id)"
    User ||--o{ Shipment : "requests"

    Order ||--|{ InventoryBag : "produces (1..*)"
    InventoryBag ||--|{ CardItem : "contains (1..*)"
    CardCatalog ||--o{ CardItem : "describes"

    CardItem ||--o{ OwnershipLog : "has history"
    Shipment ||--|{ ShipmentItem : "includes"
    CardItem ||--o| ShipmentItem : "shipped in"
```

> **Note om `CardItem` -> `ShipmentItem` (`0..1`):** Et fysisk kort kan kun forlade lageret én gang og kan derfor højst indgå i én aktiv/gennemført forsendelse (medmindre en forsendelse annulleres inden afsendelse).

---

## 4. Arkitektoniske overvejelser og pointer til eksamensrapporten

Nedenstående designvalg og afvejninger er vigtige at fremhæve og argumentere for i eksamensrapporten:

### 1. Bevidst fravalg af `box_id` i databasen (Implicit fysisk sortering)
Vi overvejede at lade databasen styre de fysiske kasser (`Box#1`, `Box#2`, osv.), så systemet selv kunne allokere plads. Vi fravalgte dette bevidst af hensyn til den praktiske arbejdsgang:
* **Hurtig indlægning ($O(1)$):** Efter en stream med f.eks. 30 nye poser skal streameren ikke bruge tid på at fordele poser ud på 24 halvtomme kasser. Alle nye poser ryger blot direkte i den nyeste, åbne kasse (f.eks. `256-`).
* **Nem komprimering uden IT-synkronisering:** Når to nabokasser over tid bliver halvtomme (f.eks. `110-184` og `185-255`), kan lagermedarbejderen blot hælde dem sammen i én kasse og opdatere etiketten til `110-255` – helt uden databaseopdateringer.
* **Mindre risiko for uoverensstemmelser:** Fordi kasseplaceringen udelukkende er deterministisk ud fra det fortløbende `InventarID`, kan databasen og den fysiske reol aldrig komme ud af synk.

### 2. Normalisering med `CardCatalog` og håndtering af Cardmarket-varianter
* Ved at udskille faste kortdata (navn, sæt, nummer, billede, pris) i en separat `CardCatalog`-tabel undgår vi massiv dataduplikering i inventartabellen (`CardItem`).
* **Cardmarket-nuance:** På Cardmarket har et kort ofte kun ét `idProduct` for et givent kortnummer, mens *Reverse Holo* er et separat flag/prisfelt frem for et eget produkt-ID. Ved at give hver unik kombination af `(cardmarket_product_id, variant)` sin egen række og nøgle (`univ_kort_id`) i `CardCatalog`, forbliver `CardItem` helt simpel og peger altid på én præcis variant med egen pris.

### 3. Pris hører ikke hjemme i inventaret (Kortlevet pris-cache + Live-scanner)
* `CardItem` indeholder **ingen** prisoplysninger – inventaret forholder sig udelukkende til ejerskab og status.
* Priserne på populære "hits" svinger konstant, men live-kald til Cardmarket API for hvert enkelt kort i en brugers portefølje vil give langsom svartid og ramme API rate limits.
* **Løsning:** Priserne gemmes udelukkende i `CardCatalog` med `cached_price` og `price_updated_at` og en kort levetid (TTL). Derudover kan live-scanneren, som alligevel henter live-priser til OBS-streamen ved hits, løbende opdatere cachen i `CardCatalog`, så de mest efterspurgte kort altid har friske priser.

### 4. Tilstandsstyring (`status`) mod "double spending" og datatab
* Introduktionen af `status` på `CardItem` (`IN_VAULT`, `LOCKED_IN_TRADE`, `PENDING_SHIPMENT`, `SHIPPED`) beskytter mod samtidighedsfejl (concurrency) – f.eks. at en kunde forsøger at bytte eller sælge et kort, som allerede er bestilt til fysisk forsendelse.
* Afsendte kort slettes ikke fra databasen, men markeres som `SHIPPED`, så historik og kundesupport stadig er fuldt sporbare.
* `InventoryBag.status` (`ACTIVE` / `EMPTY`) sikrer, at systemet kender posens tilstand og kan guide medarbejderen under pluk.

### 5. Audit Trail (`OwnershipLog`) og ACID-transaktioner
* Hvis man udelukkende overskriver `current_owner_id` på `CardItem`, mister man sporbarheden. Ved at kombinere `current_owner_id` (til hurtige portefølje-queries) med en append-only `OwnershipLog`-tabel får man både performance og fuldt revisionsspor ved tvister eller fejl.
* Alle ejerskift (især byt mellem brugere og opkøb til storecredit) skal udføres i **ACID-transaktioner**, så systemet aldrig kan ende i en inkonsistent tilstand, hvor ét kort skifter ejer, uden at modydelsen følger med.

### 6. Fysisk pluk og ombyttelighed som forretningsregel
* Fysiske Pokémon-kort har ikke vores interne `UnikKortID` trykt på sig. Derfor er det afgørende, at pluklisten viser de visuelle metadata fra `CardCatalog` (navn, sæt, nummer, variant og billede).
* Hvis en pose indeholder to 100 % identiske kort (samme `univ_kort_id`), håndteres de som ombyttelige (fungible) via en simpel **lagerregel** (medarbejderen tager blot det første eksemplar i posen) – dette kræver derfor ikke ekstra felter som f.eks. en `is_fungible`-boolean i databasen.

### 7. Ensartet ejerskab for virksomhedens eget lager (`SYSTEM_COMPANY`) og donationer (`SYSTEM_DONATION`)
* Når PackMedOs opkøber kort fra brugere for storecredit, repræsenteres virksomheden som en fast systemkonto i `User`-tabellen med rollen `SYSTEM_COMPANY`.
* Når kort doneres (fx til Julemærkehjemmene), overføres `current_owner_id` i stedet til en dedikeret donationskonto (`role = SYSTEM_DONATION`), frem for at opfinde en `DONATED`-status på `CardItem`. Dermed forbliver `CardItem.status` udelukkende en fysisk/operationel tilstand (`IN_VAULT` → `PENDING_SHIPMENT` → `SHIPPED`), virksomhedens kommercielle lager blandes ikke sammen med donationer, og donationer kan genbruge det almindelige `Shipment`- og pluklisteflow.

### 8. Bevidst fravalg af kortstand (`condition`)
* Vi udelader et `condition`-felt på `CardItem` i første version baseret på en klar domæneantagelse: Alle kort åbnes af PackMedOs selv, lægges direkte i beskyttende inventarposer og håndteres ikke fysisk igen før afsendelse. Samtlige kort antages derfor at være *Pack Fresh / Near Mint*.
