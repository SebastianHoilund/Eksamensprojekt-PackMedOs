# BPMN TO-BE — Kundeportefølje-anmodning / Ændring af ejerskab (Pack Med Os)

> Separat proces, der starter dage eller uger efter streamen med en ny startbegivenhed: kundens anmodning.
> Sammenlign med AS-IS "Senere forsendelse og donation". Bytte og salg til store credit findes ikke i dag – de er nye muligheder, som i MVP'en kun findes i backend.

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
            C1b["⚙ Dan plukliste<br/>(grupperet efter Inventar ID)"]
            C2["👤 Find posen via Inventar ID"]
            C3["✋ Udtag kun de kort, der skal<br/>forlade lageret"]
            G2{"Er posen tom?"}
            C4a["⚙ Posen markeres EMPTY"]
            C4["✋ Læg posen tilbage på sin plads"]
            G3{" "}
            C5["✋ Pak og send til kunden –<br/>eller aflevér til donation"]
            C6["⚙ Opdater status på kortene:<br/>PENDING_SHIPMENT → SHIPPED<br/>(donation: donationsstatus)"]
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
    G1 -- "ja (forsendelse / donation)" --> C1b
    C1b -.-> DB
    C1b --> C2 --> C3 --> G2
    G2 -- ja --> C4a --> G3
    C4a -.-> DB
    G2 -- nej --> C4 --> G3
    G3 --> C5 --> C6
    C5 -. "Forsendelse sendt" .-> K
    C6 -.-> DB
    C6 --> E2

    style ST0 fill:none,stroke:none
```

*Ikoner:* ✉ = message-event · ⚙ = service task · 👤 = user task · ✋ = manual task · stiplede pile = message flow / dataassociation.

---

## 3. Annotation i diagrammet

- **Poser åbnes kun, når et kort skal forlade lageret. Poser sorteres aldrig efter kunde eller ejerskab.** *(ved "Find posen via Inventar ID")*

---

## 4. Forklaring: Ændring af ejerskab – TO-BE

**Formål:** Vise, hvad der sker med kortene efter streamen, når kunden vil have noget sendt, donere, bytte eller sælge til store credit. Det er en separat proces, fordi den starter dage eller uger senere med en ny startbegivenhed: kundens anmodning.

**Sammenlign med:** AS-IS "Senere forsendelse og donation" på siden BPMN AS-IS. Bytte og salg til store credit findes ikke i dag – de er nye muligheder.

### Princippet: ejerskab er adskilt fra den fysiske placering
En pose (Inventar ID) kan have flere ejere, kort solgt til store credit og kort, der skal sendes. Systemet holder styr på ejerskabet – posen bliver liggende. Som i en bank: Når to kunder overfører penge, flytter banken ikke sedler mellem bokse; den ændrer bare tallene.

### Forløbet
- Kunden sender en anmodning, og den registreres på posens Inventar ID (FR-11, kun backend).
- **Skal kortet forlade lageret? Nej** (bytte eller store credit): Systemet opdaterer kun ejerskabet. Ingen fysisk håndtering.
- **Ja** (forsendelse eller donation): Kortene får status `PENDING_SHIPMENT`, og systemet danner en plukliste grupperet efter Inventar ID (FR-09). Lageret finder posen via Inventar ID og udtager kun de kort, der skal ud. Er posen tom, markeres den automatisk `EMPTY`; ellers lægges den tilbage. Kortene pakkes/sendes eller afleveres til donation, og til sidst opdateres status til `SHIPPED` (donation: donationsstatus).

### Hvorfor det er bedre end AS-IS
- Poser åbnes kun, når kort skal forlade lageret – færre åbninger giver færre muligheder for fejl og mindre dobbelttjek.
- Lageret skal aldrig sortere efter kunde, og et bytte koster kun en ændring i data.
- Gør ejernes foretrukne model, opkøb af kort for store credit, mulig – og skaber grundlag for bytte senere.

### Besluttet
- **Processen er en del af MVP'en – kun i backend** (FR-11 Must). Den kundevendte del er fremtid.
- **Store credit og bytte er kun backend.** Store credit ligger som `store_credit` på `User` i kortlageret – ikke som gavekort i Shopify.
- **Shopify er simuleret** i MVP'en.
- **Datamodellen er lavet som forslag** – se [Database_Inventory_Concept.md](../../../../softwarearkitektur/metoder/Database_Inventory_Concept.md).

### Er vi enige? Tag stilling til
- Hvem registrerer anmodningen i backend – Hjemmeside-admin manuelt, eller et (simuleret) kald fra hjemmesiden?
- Hvilken status får donerede kort? Datamodellen har i dag kun `DONATION` som type i `OwnershipLog`, ikke som status på `CardItem`.
