# BPMN 2.0 AS-IS Procesbeskrivelse — Køb og åbning af pakke (Pack Med Os)

> **Model-filer:**
> - BPMN XML: [packmedos-koeb-af-pakke-as-is.bpmn](file:///Users/sebastianhoilund/Documents/EK/3.sem/Eksamensprojekt/Eksamensprojekt-PackMedOs/eksamensarbejde/team/modeller/BPMN/packmedos-koeb-af-pakke-as-is.bpmn)
> - Eksporteret diagram (PNG): [packmedos-koeb-af-pakke-as-is.png](file:///Users/sebastianhoilund/Documents/EK/3.sem/Eksamensprojekt/Eksamensprojekt-PackMedOs/eksamensarbejde/team/modeller/BPMN/packmedos-koeb-af-pakke-as-is.png)
> - Sammenhængende modeller: [sipoc_as_is.md](file:///Users/sebastianhoilund/Documents/EK/3.sem/Eksamensprojekt/Eksamensprojekt-PackMedOs/eksamensarbejde/team/modeller/sipoc_as_is.md), [value_proposition.md](file:///Users/sebastianhoilund/Documents/EK/3.sem/Eksamensprojekt/Eksamensprojekt-PackMedOs/eksamensarbejde/team/modeller/value_proposition.md), [business_model_canvas.md](file:///Users/sebastianhoilund/Documents/EK/3.sem/Eksamensprojekt/Eksamensprojekt-PackMedOs/eksamensarbejde/team/modeller/business_model_canvas.md)

---

## 1. Dokumentmetadata & Scope

| Attribut | Beskrivelse |
| :--- | :--- |
| **Procesnavn** | Køb og åbning af pakke (`AS-IS`) (`Process_PackMedOs_ASIS`) |
| **Collaboration ID** | `Collaboration_PackMedOs_ASIS` |
| **BPMN-standard** | OMG BPMN 2.0 (modelleret til Camunda Modeler 5.28.0) |
| **Virksomhed** | Pack Med Os (`packmedos.dk` / 28 Laavis ApS) |
| **Proces-trigger (Start Event)** | Kunden afgiver en ordre på en eller flere Pokémon-kortpakker via Shopify (`Ordre modtaget`) |
| **Sluttilstande (End Events)** | 1. **Pakke sendt til kunde** (`EndEvent_Sendt`) — når kunden har købt fragt på hjemmesiden<br>2. **Kort opbevaret på lager (Saml til bunke)** (`EndEvent_Lager`) — når kortene lægges i kundens fysiske kasse på lageret |
| **Formål med modellen** | At kortlægge det faktiske `AS-IS`-arbejdsflow på tværs af webshop/køsystem, Twitch-livestream og fysisk lagerhåndtering samt synliggøre flaskehalse (*Waste*) før design af `TO-BE`-løsningen. |

---

## 2. Pools, Swimlanes & Aktører

Modellen er opbygget som et **BPMN Collaboration-diagram** med to pools (én ekstern black-box pool og én intern white-box pool opdelt i tre swimlanes):

### Pool 1: `Kunde` (`Participant_Kunde`)
- **Type:** Ekstern deltager (*Black-box Pool*).
- **Rolle:** Bestiller Pokémon-kortpakker på `packmedos.dk` (Shopify), følger med i live-åbningen på Twitch, vælger enten at samle kort til bunke eller købe fragt på hjemmesiden, og modtager den færdigpakkede forsendelse.

### Pool 2: `Pack Med Os` (`Participant_PackMedOs`)
Intern proces (`Process_PackMedOs_ASIS`) fordelt på tre organisatoriske roller/swimlanes:

1. **Lane 1 — `Hjemmeside-admin` (`Lane_Admin`):**
   - Håndterer ordremodtagelsen fra Shopify og den automatiske opdatering af åbningskøen (`shaft`) samt OBS-overlayet til streamen.
2. **Lane 2 — `Streamer` (`Lane_Streamer`):**
   - Venter til næste planlagte stream, starter udsendelsen på Twitch, åbner kundens pakke live, *sleever* værdifulde kort (*hits*), mærker kundens pose med navn/Twitch-brugernavn/ordrenummer, dobbelttjekker manuelt og lægger kortene i ziplock-posen.
3. **Lane 3 — `Lager / operationsmanager` (`Lane_Lager`):**
   - Finder ordrens fysiske pakker frem før stream og håndterer efterfølgende enten fysisk opbevaring på lageret (*Saml til bunke* i Billy-reol/plastikkasser) eller pakning og afsendelse, når kunden køber fragt på hjemmesiden.

---

## 3. Visuelt Procesoverblik (Mermaid-diagram)

```mermaid
flowchart LR
    subgraph Kunde["Pool: Kunde (Black-box)"]
        K_KOEB["Køb af pakke (Shopify)"]
        K_TWITCH["Ser live-åbning (Twitch)"]
        K_FRAGT["Kunden køber fragt på hjemmesiden"]
        K_MODTAG["Modtager forsendelse"]
    end

    subgraph PackMedOs["Pool: Pack Med Os"]
        subgraph Lane_Admin["Lane: Hjemmeside-admin"]
            SE(("✉️ Ordre<br/>modtaget"))
            T1["⚙️ Opdatér køsystem (shaft)<br/>og OBS-overlay"]
            DS[("Shopify /<br/>Køsystem & Overlay")]
        end

        subgraph Lane_Lager1["Lane: Lager / operationsmanager (Før stream)"]
            T2["✋ Find ordrens pakker klar<br/>og læg i pose"]
        end

        subgraph Lane_Streamer["Lane: Streamer"]
            ICE_T(("⏱️ Vent til<br/>næste stream"))
            T3["👤 Start stream<br/>på Twitch"]
            T4["✋ Åbn pakke live<br/>fra ordre"]
            GW1{"Er der hits<br/>i pakken?"}
            T5["✋ Sleeve hits"]
            GW2{" "}
            T6["✋ ⚡ Mærk pose og<br/>dobbelttjek manuelt"]
            T7["✋ Læg kort i<br/>ziplock-pose"]
        end

        subgraph Lane_Lager2["Lane: Lager / operationsmanager (Efter åbning)"]
            GW3{"Vil kunden have<br/>det sendt?"}
            ICE_M(("✉️ Fragt købt på<br/>hjemmesiden"))
            T8["✋ Pak og send<br/>forsendelse"]
            EE1((("Pakke sendt<br/>til kunde")))
            T9["✋ ⚡ Læg pose på<br/>fysisk lager"]
            EE2((("Kort opbevaret på lager<br/>(Saml til bunke)")))
        end
    end

    %% Sequence Flows
    SE --> T1
    T1 -.-> DS
    T1 --> T2
    T2 --> ICE_T
    ICE_T --> T3 --> T4 --> GW1
    GW1 -- "Ja" --> T5 --> GW2
    GW1 -- "Nej" --> GW2
    GW2 --> T6 --> T7 --> GW3
    GW3 -- "Ja" --> ICE_M --> T8 --> EE1
    GW3 -- "Nej" --> T9 --> EE2

    %% Message Flows
    K_KOEB -. "Køb af pakke (Shopify)" .-> SE
    T4 -. "Live-åbning (Twitch)" .-> K_TWITCH
    K_FRAGT -. "Kunden køber fragt på hjemmesiden" .-> ICE_M
    T8 -. "Forsendelse sendt" .-> K_MODTAG
```

---

## 4. Detaljeret Gennemgang af Alle BPMN-Elementer

### 4.1 Hændelser (Events)

| ID | Navn | BPMN-type | Swimlane | Beskrivelse |
| :--- | :--- | :--- | :--- | :--- |
| `StartEvent_OrdreModtaget` | **Ordre modtaget** | `bpmn:startEvent` (`messageEventDefinition`) | Hjemmeside-admin | Processen startes, når en kunde gennemfører et køb af en pakke på `packmedos.dk` (Shopify), hvilket sender en besked (`Flow_Msg_Ordre`) til Pack Med Os. |
| `Event_VentTilStream` | **Vent til næste stream** | `bpmn:intermediateCatchEvent` (`timerEventDefinition`) | Streamer | Klargjorte ordrer afventer næste planlagte Twitch-livestream (typisk mandag og torsdag kl. 17:00 samt fredag i ulige/lige uger). |
| `Event_FragtKoebt` | **Fragt købt på hjemmesiden** | `bpmn:intermediateCatchEvent` (`messageEventDefinition`) | Lager / operationsmanager | Hvis kunden ønsker sine kort tilsendt, modtages beskeden `Flow_Msg_Fragt` (*"Kunden køber fragt på hjemmesiden"*), før forsendelsen pakkes og afsendes. |
| `EndEvent_Sendt` | **Pakke sendt til kunde** | `bpmn:endEvent` | Lager / operationsmanager | Sluttilstand hvor kundens åbnede og beskyttede kort er pakket i papkasse med bobleplast og overdraget til fragtselskabet. |
| `EndEvent_Lager` | **Kort opbevaret på lager (Saml til bunke)** | `bpmn:endEvent` | Lager / operationsmanager | Sluttilstand hvor kundens ziplock-pose er lagt i kundens personlige plastikkasse på Billy-reolen, indtil kunden senere bestiller fragt. |

---

### 4.2 Aktiviteter / Opgaver (Tasks)

| Trin | ID | Navn | BPMN-type | Swimlane | Beskrivelse af udførelse i `AS-IS` |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **1** | `Task_SkrivOrdre` | **Opdatér køsystem (shaft) og OBS-overlay** | `bpmn:serviceTask` (⚙️) | Hjemmeside-admin | Når ordren lander i Shopify, registreres den i køsystemet (`shaft`, udviklet af en ven) og vises i OBS-overlayet til streamen. Skriver data til `DataStoreRef_Shopify` (*"Shopify / Køsystem & Overlay"*). |
| **2** | `Task_FindPakker` | **Find ordrens pakker klar og læg i pose** | `bpmn:manualTask` (✋) | Lager / operationsmanager | Fysisk klargøring: Ordrens købte booster-pakker findes frem fra lageret og lægges klar i en pose med kundens navn, så streameren hurtigt kan tage næste ordre i køen. Når ordren er klargjort, opdateres overlayet. |
| **3** | `Task_StartStream` | **Start stream på Twitch** | `bpmn:userTask` (👤) | Streamer | Streameren åbner OBS og Shopify og starter udsendelsen på `twitch.tv/Packmedos`. |
| **4** | `Task_AabnPakke` | **Åbn pakke live fra ordre** | `bpmn:manualTask` (✋) | Streamer | Streameren kalder kundens ordre op, lader evt. kunden vælge mellem flere pakker i chatten, og åbner pakken live foran kameraet (*rip and ship*). Sender `Flow_Msg_LiveStream` (*"Live-åbning (Twitch)"*) til kunden. |
| **5** | `Task_SleeveHits` | **Sleeve hits** | `bpmn:manualTask` (✋) | Streamer | Udføres kun, hvis der er *hits* (sjældne/værdifulde kort) i pakken. Kortene sættes i beskyttende *sleeves* (og evt. *toploader* ved særlige kort). |
| **6** | `Task_IdentificerKort` | **⚡ Mærk pose og dobbelttjek manuelt** | `bpmn:manualTask` (✋) | Streamer | **Kritisk flaskehals i `AS-IS`:** Posen mærkes manuelt i hånden med kundenavn (fornavn + forbogstav pga. GDPR), Twitch-brugernavn og ordrenummer, og kort/tilhørsforhold dobbelttjekkes manuelt gentagne gange for at undgå fejl. |
| **7** | `Task_LaegIZiplock` | **Læg kort i ziplock-pose** | `bpmn:manualTask` (✋) | Streamer | De åbnede kort (både almindelige kort og *sleeved hits*) samles og lægges i kundens mærkede ziplock-pose. |
| **8a** | `Task_SendPakke` | **Pak og send forsendelse** | `bpmn:manualTask` (✋) | Lager / operationsmanager | Når kunden har købt fragt på hjemmesiden, findes kundens pose(r) frem, pakkes forsvarligt i papkasse med bobleplast og afsendes. Sender `Flow_Msg_PakkeSendt` (*"Forsendelse sendt"*) til kunden. |
| **8b** | `Task_LaegPaaLager` | **⚡ Læg pose på fysisk lager** | `bpmn:manualTask` (✋) | Lager / operationsmanager | **Skjult spild i `AS-IS`:** Hvis kunden samler til bunke, sorteres posen alfabetisk ned i kundens plastikkasse på Billy-reolen (bruger ca. 20 min. efter hver stream) uden nogen digital registrering af, hvilke kort der ligger i posen. |

---

### 4.3 Beslutningspunkter (Exclusive Gateways — XOR)

| ID | Navn / Spørgsmål | Swimlane | Udgående flows | Forretningslogik |
| :--- | :--- | :--- | :--- | :--- |
| `Gateway_Hits_Split` | **Er der hits i pakken?** | Streamer | • `Flow_Hits_Ja` (**"Ja"**) → `Task_SleeveHits`<br>• `Flow_Hits_Nej` (**"Nej"**) → `Gateway_Hits_Merge` | Vurderer under live-åbningen, om pakken indeholder sjældne eller værdifulde kort (*hits*), der kræver ekstra fysisk beskyttelse (*sleeves* / *toploader*). |
| `Gateway_Hits_Merge` | *(Merge Gateway)* | Streamer | • `Flow_8` → `Task_IdentificerKort` | Samler procesforløbet igen, uanset om der blev *sleevet* hits eller ej. |
| `Gateway_Sendes` | **Vil kunden have det sendt?** | Lager / operationsmanager | • `Flow_Send_Ja` (**"Ja"**) → `Event_FragtKoebt`<br>• `Flow_Send_Nej` (**"Nej"**) → `Task_LaegPaaLager` | Afgør om ordren skal sendes til kunden (forudsat at kunden køber fragt på hjemmesiden) eller lægges på det fysiske kortlager under *Saml til bunke*. |

---

### 4.4 Dataobjekter, Beskedflows (Message Flows) & Annotationer

#### Data Store Reference
| ID | Navn | Tilknyttet aktivitet | Beskrivelse |
| :--- | :--- | :--- | :--- |
| `DataStoreRef_Shopify` | **Shopify / Køsystem & Overlay** | `Task_SkrivOrdre` (`DataAssoc_Shopify`) | Repræsenterer koblingen mellem Shopify-ordredata, køsystemet `shaft` og OBS-overlayet, der viser den aktive åbningskø på streamen. |

#### Beskedflows (Message Flows på tværs af `Kunde` og `Pack Med Os`)
| ID | Navn | Afsender (`sourceRef`) | Modtager (`targetRef`) | Beskrivelse |
| :--- | :--- | :--- | :--- | :--- |
| `Flow_Msg_Ordre` | **Køb af pakke (Shopify)** | `Participant_Kunde` | `StartEvent_OrdreModtaget` | Kundens ordre og betaling afgivet via `packmedos.dk` / Shopify. |
| `Flow_Msg_LiveStream` | **Live-åbning (Twitch)** | `Task_AabnPakke` | `Participant_Kunde` | Visuel og interaktiv live-streaming af pakkeåbningen på Twitch.tv. |
| `Flow_Msg_Fragt` | **Kunden køber fragt på hjemmesiden** | `Participant_Kunde` | `Event_FragtKoebt` | Kundens køb af fragt på hjemmesiden, som udløser pakning og afsendelse af kundens kort. |
| `Flow_Msg_PakkeSendt` | **Forsendelse sendt** | `Task_SendPakke` | `Participant_Kunde` | Fysisk afsendelse og leveringsnotifikation til kunden. |

#### Tekstannotationer (Markerede *Waste*- og flaskehalspunkter)
| ID | Tilknyttet opgave | Tekst i diagrammet |
| :--- | :--- | :--- |
| `TextAnnotation_Flaskehals` | `Task_IdentificerKort` (*"⚡ Mærk pose og dobbelttjek manuelt"*) | *"⚡ Flaskehals (Waste): Tidskrævende manuel mærkning af pose (navn, Twitch-brugernavn, ordrenr.) og gentagne dobbelttjek uden digitalt system."* |
| `TextAnnotation_Lager` | `Task_LaegPaaLager` (*"⚡ Læg pose på fysisk lager"*) | *"⚡ Intet digitalt kortlager — risiko for fejlplacering og manglende kundeoverblik."* |

---

## 5. Komplet Sekvensflow-tabel (`Sequence Flows`)

| Flow ID | Fra (`sourceRef`) | Til (`targetRef`) | Betingelse / Label | Krydser swimlane? |
| :--- | :--- | :--- | :---: | :--- |
| `Flow_1` | `StartEvent_OrdreModtaget` | `Task_SkrivOrdre` | — | Nej (`Hjemmeside-admin`) |
| `Flow_2` | `Task_SkrivOrdre` | `Task_FindPakker` | — | **Ja:** `Hjemmeside-admin` → `Lager / operationsmanager` |
| `Flow_3` | `Task_FindPakker` | `Event_VentTilStream` | — | **Ja:** `Lager / operationsmanager` → `Streamer` |
| `Flow_4` | `Event_VentTilStream` | `Task_StartStream` | — | Nej (`Streamer`) |
| `Flow_5` | `Task_StartStream` | `Task_AabnPakke` | — | Nej (`Streamer`) |
| `Flow_6` | `Task_AabnPakke` | `Gateway_Hits_Split` | — | Nej (`Streamer`) |
| `Flow_Hits_Ja` | `Gateway_Hits_Split` | `Task_SleeveHits` | `Ja` | Nej (`Streamer`) |
| `Flow_Hits_Nej` | `Gateway_Hits_Split` | `Gateway_Hits_Merge` | `Nej` | Nej (`Streamer`) |
| `Flow_7` | `Task_SleeveHits` | `Gateway_Hits_Merge` | — | Nej (`Streamer`) |
| `Flow_8` | `Gateway_Hits_Merge` | `Task_IdentificerKort` | — | Nej (`Streamer`) |
| `Flow_9` | `Task_IdentificerKort` | `Task_LaegIZiplock` | — | Nej (`Streamer`) |
| `Flow_10` | `Task_LaegIZiplock` | `Gateway_Sendes` | — | **Ja:** `Streamer` → `Lager / operationsmanager` |
| `Flow_Send_Ja` | `Gateway_Sendes` | `Event_FragtKoebt` | `Ja` | Nej (`Lager / operationsmanager`) |
| `Flow_FragtTilSend` | `Event_FragtKoebt` | `Task_SendPakke` | — | Nej (`Lager / operationsmanager`) |
| `Flow_Send_Nej` | `Gateway_Sendes` | `Task_LaegPaaLager` | `Nej` | Nej (`Lager / operationsmanager`) |
| `Flow_11` | `Task_SendPakke` | `EndEvent_Sendt` | — | Nej (`Lager / operationsmanager`) |
| `Flow_12` | `Task_LaegPaaLager` | `EndEvent_Lager` | — | Nej (`Lager / operationsmanager`) |

---

## 6. Procesanalyse: Hvad er digitaliseret i dag, og hvor opstår spildet (*Waste*)?

BPMN-modellen viser tydeligt skellet mellem den **digitaliserede ordre- og køhåndtering før åbning** og den **100 % manuelle, fysiske håndtering efter åbning**:

1. **Digitaliseret før/under åbning (`Task_SkrivOrdre` & `DataStoreRef_Shopify`):**
   - Salget i Shopify og overførslen til streamkøen (`shaft`) og OBS-overlayet fungerer digitalt. Når ordren er klargjort, forsvinder overlayet, så streameren har styr på åbningsrækkefølgen.
2. **Flaskehals 1 — Manuel mærkning og gentagne dobbelttjek (`Task_IdentificerKort`):**
   - Så snart pakken er åbnet, ophører den digitale sporbarhed. Posen mærkes i hånden med fornavn + efternavns forbogstav (af hensyn til GDPR på stream), Twitch-brugernavn og ordrenummer.
   - Fordi der ikke sker en digital registrering af de trukne kort, må Jonas og Lars dobbelttjekke poserne manuelt mange gange for at undgå kostbare forvekslinger mellem kunder.
3. **Flaskehals 2 — Fysisk kortlager uden digitalt overblik (`Task_LaegPaaLager`):**
   - Poserne sorteres alfabetisk ned i plastikkasser i en Billy-reol (ca. 20 minutters manuelt sorteringsarbejde efter hver stream).
   - Hverken Pack Med Os eller kunden har et digitalt overblik over, hvilke kort (eller hvor mange kort/kunder) der befinder sig på lageret under *Saml til bunke*. Det blokerer både for digitale kundeporteføljer, nem byttehandel i communityet og fremtidigt opkøb af kort for *store credit*.
4. **Fragt-trigger og manuel opsamling (`Event_FragtKoebt` → `Task_SendPakke`):**
   - Når kunden senere køber fragt på hjemmesiden (`Flow_Msg_Fragt`), skal lageransvarlig manuelt finde alle kundens poser frem fra kundekassen, kontrollere dem igen og pakke dem til forsendelse.
