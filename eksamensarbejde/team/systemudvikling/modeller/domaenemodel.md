# Domænemodel: Pack Med Os – Digitalt Kortlager

> **Modeltype:** Analysemodel (UML Domænemodel) — jf. *ITA Systemudvikling, Lektion 12 ("From model to production")*  
> **Fokus:** Hvad findes i **forretningen**? Begreber, attributter (uden datatyper) og relationer med multipliciteter — i brugernes sprog, uden kode, metoder eller databasedetaljer.  
> **Grundlag:** [kravliste.md](../kravliste.md), [user_stories.md](../user_stories.md) og [intern_brugerrejse.md](../metoder/intern_brugerrejse.md)

---

## 1. Domænemodel (Mermaid)

```mermaid
classDiagram
    direction TB

    class Bruger {
        navn
        email
    }

    class Kunde {
        twitchNavn
        storeCredit
    }

    class Medarbejder {
        rolle
    }

    class Systemkonto {
        kontoType
    }

    class Ordre {
        ordrenummer
        antalPakker
        varelinjer
        saet
        oprettet
    }

    class Pose {
        inventarId
        status
    }

    class FysiskKort["Fysisk Kort"] {
        status
        erHit
        registreret
    }

    class Korttype {
        navn
        saet
        kortnummer
        variant
        markedspris
    }

    class Ejerskabshaendelse["Ejerskabshændelse"] {
        type
        tidspunkt
        reference
    }

    class Forsendelse {
        status
        sporingsnummer
        oprettet
        afsendt
    }

    class Plukkelinje {
        plukketTidspunkt
    }

    %% Generalisering ("er en")
    Bruger <|-- Kunde
    Bruger <|-- Medarbejder
    Bruger <|-- Systemkonto

    %% Kerneassociationer i Vaulting-domænet
    Kunde "1" -- "0..*" Ordre : Afgiver
    Ordre "1" -- "1..*" Pose : Opretter
    Pose "1" -- "0..*" FysiskKort : Indeholder
    Korttype "1" -- "0..*" FysiskKort : Beskriver
    Bruger "1" -- "0..*" FysiskKort : Ejer

    %% Revisionsspor / ejerskabshistorik
    FysiskKort "1" -- "1..*" Ejerskabshaendelse : Dokumenteres-i
    Bruger "0..1" -- "0..*" Ejerskabshaendelse : Overdrager-fra
    Bruger "1" -- "0..*" Ejerskabshaendelse : Overdrages-til
    Medarbejder "0..1" -- "0..*" Ejerskabshaendelse : Udfoerer

    %% Forsendelse og plukning (Plukkelinje fungerer som associationsklasse)
    Bruger "1" -- "0..*" Forsendelse : Modtager
    Forsendelse "1" -- "1..*" Plukkelinje : Bestaar-af
    FysiskKort "1" -- "0..1" Plukkelinje : Plukkes-i
```

> **Note om `Plukkelinje` (Associationsklasse):** I klassisk UML tegnes `Plukkelinje` som en *association class* med stiplet linje ned fra relationen mellem `Forsendelse` og `Fysisk Kort`, fordi `plukketTidspunkt` hverken tilhører selve forsendelsen eller selve kortet alene, men koblingen mellem dem. Mermaid understøtter ikke indbygget stiplet kobling midt på en linje, så den er her vist som et eksplicit mellemliggende begreb.

---

## 2. Centrale domænebegreber (Forretningssprog)

| Begreb | Beskrivelse i Pack Med Os | Bemærkning / Forretningsregel |
| :--- | :--- | :--- |
| **Bruger** | Overordnet begreb for alle aktører/ejere i systemet (`Kunde`, `Medarbejder`, `Systemkonto`). | Generalisering (*"er en"*): både kunder og systemkonti kan eje fysiske kort. |
| **Kunde** | En køber i webshoppen/på Twitch-streamen, som får opbevaret kort i kortlageret. | Navn dataminimeres (GDPR) til fornavn + efternavns forbogstav. Kan optjene `storeCredit` ved opkøb. |
| **Medarbejder** | Streamer eller lageransvarlig hos Pack Med Os, som opretter poser, scanner kort og håndterer forsendelser/bytte. | Udfører og registrerer handlinger i kortlageret. |
| **Systemkonto** | Intern ejerkonto for virksomheden (`Firma` ved opkøb/store credit) eller `Donation` (donerede kort). | Sikrer, at intet kort nogensinde står uden ejer. |
| **Ordre** | En gennemført bestilling af Pokémon-pakker fra webshoppen (Shopify). | Én ordre kan give anledning til én eller flere fysiske poser. |
| **Pose** | En fysisk ziplock-pose på lagerreolen med et unikt, fortløbende `inventarId`. | Har **bevidst ingen** fysisk kasse-/hyldeplacering — det fortløbende `inventarId` fastlægger placeringen i kasserne (Vaulting-mønsteret). Status er `ACTIVE` eller `EMPTY`. |
| **Fysisk Kort** | Ét konkret fysisk kort trukket fra en pakke på stream. | **Single Source of Truth** for ejerskab og livscyklus (`IN_VAULT`, `LOCKED_IN_TRADE`, `PENDING_SHIPMENT`, `SHIPPED`). Én pose kan derfor have kort med forskellige ejere (delt ejerskab). Slettes aldrig. |
| **Korttype** | Stamdata fra Pokémon-kataloget (fx *Charizard ex #199 fra 151*) inkl. aktuel markedspris. | Prisen hører til korttypen, aldrig til det enkelte fysiske kort. |
| **Ejerskabshændelse** | Uforanderlig registrering af, hvordan et fysisk kort er oprettet eller skiftet ejer (`INIT`, `TRADE`, `BUYBACK`, `DONATION`, `SHIPMENT`). | Ved `INIT` er der ingen tidligere ejer (`0..1`). Ved fejlrettelse af korttype/pose uden ejerskift oprettes ingen ny hændelse. |
| **Forsendelse** | En samlet forsendelse af et eller flere fysiske kort til en kunde (eller donationsmodtager). | Går fra `REQUESTED` → `PICKING` → `SHIPPED` (eller `CANCELLED` før afsendelse). |
| **Plukkelinje** | Koblingen mellem en `Forsendelse` og et konkret `Fysisk Kort`, som skal plukkes fra sin pose. | Et fysisk kort kan højst indgå i én aktiv/afsendt forsendelse (`0..1`). |

---

## 3. Multiplicitets-tjek (Læsetest fra begge ender)

En god tommelfingerregel fra undervisningen er at læse hver association som **to sætninger** — én fra hver ende:

| Association | Læst fra venstre mod højre | Læst fra højre mod venstre |
| :--- | :--- | :--- |
| `Kunde` — `Ordre` | Én kunde afgiver nul eller flere ordrer (`0..*`). | Én ordre afgives af præcis én kunde (`1`). |
| `Ordre` — `Pose` | Én ordre opretter én eller flere poser (`1..*`). | Én pose stammer fra præcis én oprindelig ordre (`1`). |
| `Pose` — `Fysisk Kort` | Én pose indeholder nul eller flere fysiske kort (`0..*`). | Ét fysisk kort ligger i præcis én pose (`1`). |
| `Korttype` — `Fysisk Kort` | Én korttype beskriver nul eller flere fysiske kort (`0..*`). | Ét fysisk kort er af præcis én korttype (`1`). |
| `Bruger` — `Fysisk Kort` | Én bruger (kunde eller systemkonto) ejer nul eller flere fysiske kort (`0..*`). | Ét fysisk kort ejes altid af præcis én bruger (`1`). |
| `Fysisk Kort` — `Ejerskabshændelse` | Ét fysisk kort dokumenteres i én eller flere ejerskabshændelser (`1..*`, mindst `INIT`). | Én ejerskabshændelse vedrører præcis ét fysisk kort (`1`). |
| `Forsendelse` — `Plukkelinje` | Én forsendelse består af én eller flere plukkelinjer (`1..*`). | Én plukkelinje hører til præcis én forsendelse (`1`). |
| `Fysisk Kort` — `Plukkelinje` | Ét fysisk kort indgår i nul eller én plukkelinje (`0..1`). | Én plukkelinje peger på præcis ét fysisk kort (`1`). |

---

## 4. Sammenligning med Spec-Kits `data-model.md` (Analyse vs. Design)

I Spec-Kit blev [data-model.md](../../../../specs/001-digital-card-vault/data-model.md) genereret i `/plan`-fasen som et **teknisk design**. Når man holder denne forretningsmæssige domænemodel op mod `data-model.md`, træder de bevidste designbeslutninger tydeligt frem:

1. **Generalisering fladet ud til én tabel:** `Bruger` (`Kunde`, `Medarbejder`, `Systemkonto`) er i designet samlet i én `users`-tabel med en `role`-kolonne (`CUSTOMER`, `ADMIN`, `SYSTEM_COMPANY`, `SYSTEM_DONATION`) og `password_hash` (kun for login-brugere).
2. **Teknisk tilstand uden for domænet:** `system_settings` (aktiv stream-pose, aktiv sætlås, `bulk_threshold_dkk`, `vault_aging_days`) findes i databasen for at give server-persisteret live-tilstand, men er ikke et kernebegreb i selve forretningsdomænet.
3. **Cache- og integrationsfelter:** `card_catalog.price_updated_at`, `cardmarket_product_id` og `orders.shopify_order_id` er tekniske felter til hhv. 30-minutters pris-cache og idempotent Shopify-synkronisering.
4. **Validerede forretningsregler:** Sammenligningen bekræfter, at **ejerskab ligger på `Fysisk Kort`** (ikke på `Pose`), at **prisen ligger på `Korttype`** (ikke på `Fysisk Kort`), og at **`Pose` ikke har noget fysisk placeringsfelt**.
