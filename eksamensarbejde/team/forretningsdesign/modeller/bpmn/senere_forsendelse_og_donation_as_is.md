# BPMN AS-IS — Senere forsendelse og donation (Pack Med Os)

> **Kilde & synkronisering:** Matcher 1:1 sektionen **BPMN AS-IS – Senere forsendelse og donation** på FigJam-siden **BPMN AS-IS** (`147:301`).  
> **Sammenlign med:** [aendring_af_ejerskab_to_be.md](file:///c:/Users/Hunte/Documents/EK/3%20Semester/Eksamensprojekt-PackMedOs/eksamensarbejde/team/forretningsdesign/modeller/bpmn/to-be/aendring_af_ejerskab_to_be.md) (som viser `TO-BE`-udgaven inkl. digitalt ejerskifte, plukliste, bytte og *store credit*).

---

## 1. Pools og lanes

| Pool | Lane | Ansvar i `AS-IS` |
| :--- | :--- | :--- |
| **Kunde** *(black-box pool)* | – | Køber fragt på hjemmesiden, deltager i chat-afstemning, modtager pakke eller påmindelse |
| **PackMedOs** | Hjemmeside-admin | Ser fragtordren i Shopify |
| | Streamer | Håndterer bulk-kort, når chatten stemmer for donation til Julemærkehjemmene |
| | Lager/operationsmanager | Finder kundens kasse i Billy-reolen (alfabetisk), dobbelttjekker, pakker og sender, samt minder kunder med gamle kasser |

**Datalager:** `Shopify` *(ingen digital registrering af kort på lager eller donationer)*

---

## 2. Diagram (`AS-IS`)

Diagrammet viser de tre efterfølgende manuelle forløb, der opstår dage eller uger efter live-åbningen i `AS-IS`:

```mermaid
flowchart LR
    K([Kunde])

    subgraph PMO["PackMedOs (AS-IS)"]
        direction LR

        subgraph HA["Hjemmeside-admin"]
            S1(("✉ Fragt købt"))
            A1["👤 Se fragtordren i Shopify"]
            DB1[("Shopify")]
        end

        subgraph ST["Streamer"]
            S3(("✉ Chatten stemmer<br/>for donation"))
            B1["✋ Læg bulk-kort til side<br/>til Julemærkehjemmene"]
            B2["✋ Aflevér bulk-kort<br/>til donation"]
            E3((("Bulk doneret")))
        end

        subgraph LA["Lager/operationsmanager"]
            C1["✋ Find kundens kasse i<br/>Billy-reolen (alfabetisk)"]
            C2["✋ Tag kortene ud og dobbelttjek,<br/>at de tilhører kunden"]
            C3["✋ Pak kortene i bobleplast og<br/>papkasse (sleeves/toploader)"]
            C4["✋ Send pakken"]
            E1((("Pakke sendt")))

            S2(("⏱ Kasse har<br/>ligget længe"))
            C5["✋ Træk kassen frem og spørg kunden,<br/>om kortene skal sendes"]
            E2((("Kunde påmindet")))
        end
    end

    %% Flow 1: Forsendelse efter fragtkøb
    K -. "Køber fragt" .-> S1
    S1 --> A1
    A1 -.-> DB1
    A1 --> C1 --> C2 --> C3 --> C4 --> E1
    C4 -. "Forsendelse" .-> K

    %% Flow 2: Manuel påmindelse om liggetid
    S2 --> C5 --> E2
    C5 -. "Påmindelse" .-> K

    %% Flow 3: Donation af bulk-kort
    K -. "Chat-afstemning" .-> S3
    S3 --> B1 --> B2 --> E3
```

---

## 3. Identificeret spild (*Waste*) og begrænsninger i `AS-IS`

- **Waste (Forsendelse):** Kassen findes manuelt efter alfabetet i Billy-reolen, og kortene dobbelttjekkes manuelt – der findes intet digitalt overblik over, hvad der ligger på lager.
- **Waste (Liggetid):** Ejerne skal selv huske, hvilke kasser der har ligget længe, trække kassen fysisk frem og kontakte kunden.
- **Ingen bytte / store credit i `AS-IS`:** Bytte mellem kunder og salg til *store credit* findes ikke i dag (kort flyttes højst uformelt mellem poser – utydeligt i interviewet).
- **Ingen sporbarhed på donation:** Bulk-kort lægges fysisk til side og afleveres til Julemærkehjemmene uden registrering i noget system.
