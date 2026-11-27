# BPMN TO-BE — Køb af pakke (Pack Med Os)

> **Læsevejledning:** Diagrammet er en kopi af AS-IS. Hvide elementer er uændrede og står samme sted; grønne er nye eller ændrede.
> I teksten nedenfor er nye/ændrede elementer markeret med 🟩.

---

## 1. Pools og lanes

| Pool | Lane | Ansvar |
|---|---|---|
| **Kunde** *(sort pool, kollapset)* | – | Køber pakke, ser live-åbning, køber fragt |
| **PackMedOs** | Hjemmeside-admin | Modtager ordre, opdaterer køsystem/OBS, opretter ordre og kunde i kortlageret |
| | Streamer | Live-stream, åbning af pakker, sleeves, registrering og scanning |
| | Lager/operationsmanager | Klargør poser, lægger på lager, finder og sender poser |

**Datalagre:** `Shopify / køsystem og overlay` · `Kortlager (MVP)` 🟩

---

## 2. Diagram

```mermaid
flowchart LR
    K([Kunde])

    subgraph PMO["PackMedOs"]
        direction LR
        subgraph HA["Hjemmeside-admin"]
            S1(("✉ Modtager ordre"))
            A1["⚙ Opdater køsystem (shaft)<br/>og OBS-overlay"]
            DB1[("Shopify / køsystem<br/>og overlay")]
            A2["🟩 ⚙ Opret ordre og kunde i<br/>kortlageret (hentes fra Shopify)"]
        end

        subgraph ST["Streamer"]
            T1(("⏱ Vent til stream"))
            B1["👤 Start live-stream på twich"]
            B2["✋ Åbn pakke live fra ordre"]
            G1{"Er der hits<br/>i pakken?"}
            B3["✋ Sleeve hits-kort"]
            G2{" "}
            B4["🟩 ✋ Registrér hits og antal bulk-kort<br/>på posens Inventar ID"]
            B5["🟩 ✋ Læg kortene i posen og scan<br/>Inventar ID – kunden ejer alt indhold"]
        end

        subgraph LA["Lager/operationsmanager"]
            C1["🟩 ✋ Find ordrens pakker og klargør<br/>pose med nyt Inventar ID (label)"]
            DB2[("🟩 Kortlager (MVP)")]
            G3{"Vil kunden<br/>have det sendt?"}
            M1(("✉ Fragt købt på<br/>hjemmesiden"))
            C2["✋ Find posen via Inventar ID,<br/>pak og send"]
            C3["🟩 ✋ Læg posen i nyeste åbne<br/>kasse efter Inventar ID"]
            E1((("Pakke sendt<br/>til kunde")))
            E2((("Pose på lager – ejerskab<br/>registreret i kortlageret")))
        end
    end

    K -. "Køb af pakke (shopify)" .-> S1
    S1 --> A1 --> DB1 --> A2
    A2 -.-> DB2
    A2 --> C1
    C1 -.-> DB2
    C1 --> T1 --> B1 --> B2
    B2 -. "Live-åbning (Twich)" .-> K
    B2 --> G1
    G1 -- ja --> B3 --> G2
    G1 -- nej --> G2
    G2 --> B4 --> B5
    B4 -.-> DB2
    B5 -.-> DB2
    B5 -. "Kundens kort kan leveres af backend (FR-10)" .-> K
    B5 --> G3
    G3 -- Ja --> M1
    K -. "Kunden køber fragt på hjemmesiden" .-> M1
    M1 --> C2
    C2 -. "Forsendelse sendt" .-> K
    C2 -.-> DB2
    C2 --> E1
    G3 -- Nej --> C3
    C3 -.-> DB2
    C3 --> E2
```

*Ikoner:* ✉ = message-event · ⏱ = timer-event · ⚙ = service task · 👤 = user task · ✋ = manual task · stiplede pile = message flow / dataassociation.

---

## 3. Annotationer i diagrammet

- 🟩 **NYT:** Inventar ID erstatter håndskrevet mærkning *(ved "Find ordrens pakker og klargør pose")*
- 🟩 **NYT:** Registrering + scanning erstatter dobbelttjek op til 10 gange *(ved "Registrér hits" / "Læg kortene i posen")*
- 🟩 **Ejerskab er logisk:** poser sorteres ikke efter kunde *(ved "Læg posen i nyeste åbne kasse")*

---

## 4. Forklaring: Køb af pakke – TO-BE

**Formål:** Vise, hvordan købsprocessen ændrer sig, når Pack Med Os får et digitalt kortlager. Diagrammet er en kopi af vores AS-IS: hvide elementer er uændrede og står samme sted, grønne er nye eller ændrede.

**Start og slut:** Samme som AS-IS. Processen starter, når kunden køber en pakke i Shopify, og slutter, når posen er sendt eller ligger på lager.

### Hvad ændrer sig – og hvorfor
- **Ordre og kunde oprettes automatisk i kortlageret (hentes fra Shopify).** Hvorfor: Så data findes, før streamen starter, uden ekstra indtastning.
- **Hver pose får et nyt Inventar ID (label).** Hvorfor: Erstatter den håndskrevne mærkning med navn, Twitch-navn og ordrenummer (waste: overprocessering).
- **Hits og antal bulk-kort registreres på posens Inventar ID.** Hvorfor: Kun hits enkeltvis, fordi 7 ud af 10 kort er under 10 øre værd – det holder streamen hurtig og hyggelig.
- **Posen scannes, og kunden registreres som ejer af alt indhold.** Hvorfor: Scanning erstatter dobbelttjek op til 10 gange (største waste) og bevarer trygheden.
- **Poser lægges i nyeste åbne kasse efter Inventar ID – ikke sorteret efter kunde, og uden registreret placering (FR-06).** Hvorfor: Ejerskab er logisk i systemet, og kassen kan udledes af det fortløbende Inventar ID, så lageret aldrig skal sortere eller flytte kort mellem poser.
- **Backend kan levere kundens kort (FR-10). Den kundevendte visning er fremtid.** Hvorfor: Forbereder løsningen på den lille pain fra VPC'en (kunderne spørger en sjælden gang, hvad der ligger på lager).

### Hvad er uændret
Køsystemet og OBS-overlayet, live-åbningen, at kunden vælger pakken, sleeves på hits og at kunden køber fragt på hjemmesiden. Det virker i dag, og ejernes eneste krav er, at et nyt system skal virke sammen med OBS.

### Besluttet
- **Shopify er simuleret** i MVP'en – ordren hentes fra en simuleret Shopify-integration.
- **Kundeporteføljen er kun backend** (FR-10) – den kundevendte visning er fremtid.

### Er vi enige? Tag stilling til
- Skal hits registreres enkeltvis og bulk kun som antal – eller skal alle kort registreres?
- Er label-print og scanning (fx med telefonens kamera) realistisk under en stream? Skal vi spørge ejerne i Q&A-kanalen eller d. 3/12?
