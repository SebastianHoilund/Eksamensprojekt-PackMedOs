# BPMN TO-BE — Kundeportefølje-anmodning / Ændring af ejerskab (Pack Med Os)

> Separat proces, der starter dage eller uger efter streamen med en ny startbegivenhed: kundens anmodning.
> Sammenlign med AS-IS "Senere forsendelse og donation". Bytte og salg til store credit findes ikke i dag – de er nye muligheder.

---

## 1. Pools og lanes

| Pool | Lane | Ansvar |
|---|---|---|
| **Kunde** *(sort pool, kollapset)* | – | Sender anmodning, modtager bekræftelse og forsendelse |
| **PackMedOs** | Hjemmeside-admin | Registrerer anmodningen og afgør, om kort skal forlade lageret |
| | Streamer | *(ingen opgaver i denne proces)* |
| | Lager/operationsmanager | Opdaterer ejerskab, finder poser, sender eller donerer kort |

**Datalager:** `Kortlager (MVP)`

---

## 2. Diagram

```mermaid
flowchart LR
    K([Kunde])

    subgraph PMO["PackMedOs"]
        direction LR
        subgraph HA["Hjemmeside-admin"]
            S1(("✉ Anmodning<br/>modtaget"))
            A1["👤 Registrér anmodningen på posens<br/>Inventar ID (bytte, store credit,<br/>donation eller forsendelse)"]
            G1{"Skal kort forlade<br/>lageret?"}
        end

        subgraph ST["Streamer"]
            ST0[" "]
        end

        subgraph LA["Lager/operationsmanager"]
            DB[("Kortlager (MVP)")]
            C1["⚙ Opdater ejerskab i posen<br/>(ny ejer eller solgt til store credit)"]
            E1((("Ejerskab opdateret –<br/>ingen fysisk håndtering")))
            C2["👤 Find posen via Inventar ID<br/>og placering"]
            C3["✋ Udtag kun de kort, der skal<br/>forlade lageret"]
            C4["✋ Læg posen tilbage på sin plads"]
            C5["✋ Pak og send til kunden –<br/>eller aflevér til donation"]
            C6["⚙ Opdater ejerskab i posen:<br/>sendt eller doneret"]
            E2((("Lager er tilrettet<br/>handling")))
        end
    end

    K -. "Ønsker bytte, store credit, donation<br/>eller (delvis) forsendelse" .-> S1
    S1 --> A1 --> G1
    A1 -.-> DB
    G1 -- "nej (bytte / store credit)" --> C1
    C1 -.-> DB
    C1 -. "Bekræftelse og opdateret portefølje" .-> K
    C1 --> E1
    G1 -- "ja (forsendelse / donation)" --> C2
    C2 --> C3 --> C4 --> C5 --> C6
    C5 -. "Forsendelse sendt" .-> K
    C6 -.-> DB
    C6 --> E2

    style ST0 fill:none,stroke:none
```

*Ikoner:* ✉ = message-event · ⚙ = service task · 👤 = user task · ✋ = manual task · stiplede pile = message flow / dataassociation.

---

## 3. Annotation i diagrammet

- **Poser åbnes kun, når et kort skal forlade lageret. Poser sorteres aldrig efter kunde eller ejerskab.** *(ved "Find posen via Inventar ID og placering")*

---

## 4. Forklaring: Ændring af ejerskab – TO-BE

**Formål:** Vise, hvad der sker med kortene efter streamen, når kunden vil have noget sendt, donere, bytte eller sælge til store credit. Det er en separat proces, fordi den starter dage eller uger senere med en ny startbegivenhed: kundens anmodning.

**Sammenlign med:** AS-IS "Senere forsendelse og donation" på siden BPMN AS-IS. Bytte og salg til store credit findes ikke i dag – de er nye muligheder.

### Princippet: ejerskab er adskilt fra den fysiske placering
En pose (Inventar ID) kan have flere ejere, kort solgt til store credit og kort, der skal sendes. Systemet holder styr på ejerskabet – posen bliver liggende. Som i en bank: Når to kunder overfører penge, flytter banken ikke sedler mellem bokse; den ændrer bare tallene.

### Forløbet
- Kunden sender en anmodning, og den registreres på posens Inventar ID.
- **Skal kortet forlade lageret? Nej** (bytte eller store credit): Systemet opdaterer kun ejerskabet. Ingen fysisk håndtering.
- **Ja** (forsendelse eller donation): Lageret finder posen via Inventar ID, udtager kun de kort, der skal ud, lægger posen tilbage og pakker/sender eller afleverer til donation. Til sidst opdateres ejerskabet til sendt eller doneret.

### Hvorfor det er bedre end AS-IS
- Poser åbnes kun, når kort skal forlade lageret – færre åbninger giver færre muligheder for fejl og mindre dobbelttjek.
- Lageret skal aldrig sortere efter kunde, og et bytte koster kun en ændring i data.
- Gør ejernes foretrukne model, opkøb af kort for store credit, mulig – og skaber grundlag for bytte senere.

### Er vi enige? Tag stilling til
- Er denne proces en del af MVP'en, eller kun en TO-BE/fremtid vi beskriver? (Store credit og bytte er i dag sat til fremtid.)
- Hvem registrerer anmodningen – Hjemmeside-admin manuelt, eller kunden selv via hjemmesiden?
- Hvordan udstedes store credit i Shopify (fx gavekort)? Skal det undersøges i arkitekturdelen?
- Datamodel: pose (Inventar ID) med kortlinjer, der hver har ejer og status (ejet, solgt til store credit, skal sendes, sendt, doneret). Er vi enige?
