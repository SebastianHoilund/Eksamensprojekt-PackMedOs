# Scanner Adapter – 4-trins Sæt-låst Kortgenkendelsespipeline (`scanner_adapter/`)

Dette modul rummer den selvstændige lokale klientproces for kortgenkendelse under Twitch-livestreams i **Pack Med Os – Digitalt Kortlager (MVP)** (`FR-006`, `FR-007a`–`FR-007c`, `FR-008`, `SC-009`).

---

## 1. AGPL-3.0 Licens- og Procesgrænse (Anti-Corruption Layer)

`HanClinto/CollectorVision` er udgivet under **GNU AGPL-3.0**. For at overholde projektets arkitekturprincipper og licenskrav er `scanner_adapter/` strengt isoleret som en **selvstændig lokal HTTP-klientproces** på streamerens værtsmaskine:

1. **Ingen AGPL-smitte til backend**: FastAPI-applikationen (`backend/src/vault/**`) importerer **0 moduler** fra `scanner_adapter` eller `collectorvision`, og `scanner_adapter/pipeline.py` er skrevet i **100 % ren Python-standardbibliotekskode** (verificeret automatisk via AST-analyse i `backend/tests/unit/test_us3_stream_and_pipeline.py`).
2. **Kun dokumenteret HTTP REST over netværksgrænsen**: Al kommunikation mellem scanner-processen og kortlageret sker udelukkende som en ekstern klient via Python stdlib (`urllib.request`) mod REST-kontrakten i `spec/swagger.json`:
   - `POST /api/v1/auth/tokens` (udstedelse af `ADMIN` Bearer JWT)
   - `GET  /api/v1/stream/state` (aflæsning af `active_bag_id` og `active_set_code`)
   - `GET  /api/v1/catalog/cards` (sæt-filtreret katalogopslag på `set_code` og `card_number`)
   - `POST /api/v1/stream/cards` (automatisk registrering i aktiv stream-pose med sætlås-tjek)
3. **Direkte USB-kameraadgang uden Docker-passthrough**: Live webcam-optagelse kører direkte på værtens OS uden at kræve USB-passthrough ind i Docker Desktop på Windows eller macOS, mens deterministisk simulering (`--simulate`) kræver nul eksterne pakker ud over Python 3.12+.

---

## 2. De 4 Trin i den Sæt-låste Genkendelsespipeline (`pipeline.py`)

Genkendelsen afvikles i `SetLockedScannerPipeline` gennem fire deterministiske trin:

1. **Trin 1 — Aktiv Pose & Sætlås (`FR-006`)**
   - Poller `GET /api/v1/stream/state` for `active_bag_id` og `active_set_code` (`"ALL"` = `"All Sets / Auto"`).
   - Hvis `active_bag_id` er `null`, returneres `PAUSED_NO_ACTIVE_BAG` uden katalogopslag eller registreringsforsøg.
   - Ved skift af aktiv pose eller `active_set_code` nulstilles igangværende multi-frame streak øjeblikkeligt.

2. **Trin 2 — Kortisolering, `252×352` Perspektivudretning & Skarphedsfiltrering (`FR-007a`)**
   - Detekterer kortets 4 hjørner via `CollectorVision` `NeuralCornerDetector` (med OpenCV 4-punkts kontur-fallback) og perspektivudretter kortet til `DEWARPED_SIZE = (252, 352)`. Manglende isolering eller forkert størrelse afvises med `REJECTED_NO_CARD`.
   - Beregner skarphed (Laplacian-varians) via `is_frame_sharp(...)` og kasserer uskarpe frames (`< 100.0` som standard) med `REJECTED_BLUR` samt nulstilling af ufærdig streak.

3. **Trin 3 — Samlernummer-OCR & Sæt-filtreret Katalogopslag (`FR-007b`)**
   - `parse_collector_number(...)` udtrækker kortnummer `X` fra samlernummer-formatet `X/Y` i kortets bundtekst — inkl. gendannelse af foranstillede nuller ud fra nævnerens bredde (`"4/165"` → `"004"`, `"199/165"` → `"199"`, `"TG01/TG30"` → `"TG01"`).
   - Slår kortet op mod `GET /api/v1/catalog/cards?set_code={active_set_code}&card_number={X}` (kun uden `set_code`, når `active_set_code == "ALL"`). Pipelinen håndhæver desuden lokal sæt-filtrering, så genoptryk fra andre udvidelser aldrig kan returneres (`0 %` kryds-sæt genoptryk, `SC-009`). I `"ALL"`-tilstand bruges OCR-kortnavn (`ocr_name`) til entydig disambiguering på tværs af sæt.

4. **Trin 4 — Multi-Frame Bekræftelse (`N = 3`) & Sæt-begrænset Fallback (`FR-007c`)**
   - Kræver `N = 3` på hinanden følgende skarpe frames med identisk kortkandidat (`PENDING_CONFIRMATION` ved frame 1–2, `CONFIRMED` ved frame 3), før kortet registreres via `POST /api/v1/stream/cards` med `{"univ_kort_id": "...", "enforce_set_lock": true}`.
   - Efter bekræftelse låses kortet i `ALREADY_CONFIRMED`, så et kort der holdes stille foran kameraet aldrig dobbeltregistreres, før kortet fjernes fra billedfeltet (`REJECTED_NO_CARD`), udskiftes eller `reset()` kaldes.
   - Hvis OCR fejler eller er flertydig på et skarpt, udrettet kort, falder pipelinen tilbage til visuel cosine-similarity (`cosine_similarity(...) >= 0.85`) **strengt begrænset til kandidater i det aktive sæt** — og ellers `MANUAL_REQUIRED` med sæt-filtrerede `manual_candidates` til hurtigt valg i browser-UI'et (`FR-008`).

---

## 3. CLI-brug (`collectorvision_adapter.py`)

Adapteren læser automatisk `ADMIN_EMAIL` og `ADMIN_PASSWORD` fra CLI-flags, miljøvariabler eller `.env` i projektroden og logger selv ind mod `POST /api/v1/auth/tokens` (alternativt kan et eksisterende JWT gives med `--token`).

### A. Deterministisk Simulering uden fysisk kamera (`--simulate`)

Kræver kun standard Python 3.12+ på værtsmaskinen og en kørende backend (`docker compose up -d`) med en valgt aktiv stream-pose (fx låst til `sv3pt5`):

```bash
# 1. Gyldigt kort i det låste sæt over N=3 skarpe frames -> CONFIRMED + 201 Created
python3 scanner_adapter/collectorvision_adapter.py --simulate sv3pt5-199 --frames 3

# 2. Samlernummer-OCR format med automatisk nul-padding ("4/165" -> "004")
python3 scanner_adapter/collectorvision_adapter.py --simulate 4/165 --frames 3

# 3. Afvisning af kryds-sæt genoptryk (sv7-001 mod aktiv sætlås sv3pt5) -> 0 falske registreringer
python3 scanner_adapter/collectorvision_adapter.py --simulate sv7-001 --frames 3

# 4. Afvisning af uskarpe billeder (blur rejection) -> REJECTED_BLUR, 0 registreringer
python3 scanner_adapter/collectorvision_adapter.py --simulate sv3pt5-199 --blur

# 5. Enkeltstående/ustabil aflæsning (< 3 frames) -> PENDING_CONFIRMATION (1/3), 0 registreringer
python3 scanner_adapter/collectorvision_adapter.py --simulate sv3pt5-199 --frames 1
```

### B. Live Webcam-scanning med `CollectorVision` (`--camera`)

Til fysisk kamera-scanning installeres de valgfrie CV/OCR-pakker i et separat lokalt virtuelt miljø på streamerens vært (aldrig i `backend/`-containeren):

```bash
python3 -m venv ~/.venvs/pmo-scanner
source ~/.venvs/pmo-scanner/bin/activate
pip install opencv-python numpy pillow rapidocr-onnxruntime onnxruntime
# HanClinto/CollectorVision (GNU AGPL-3.0) er ikke på PyPI endnu: installeres fra git.
# Distributionen hedder `collectorvision`, men modulet importeres som `collector_vision`.
pip install "collectorvision @ git+https://github.com/HanClinto/CollectorVision.git"
```

Hvis `collector_vision` (eller `onnxruntime`) mangler, udskrives en advarsel, og adapteren falder tilbage til OpenCV-konturdetektion uden visuelle embeddings.

**Fejlhåndtering ved registrering:** Midlertidige fejl ved `POST /api/v1/stream/cards` (backend utilgængelig, `408`, `429` eller `5xx`) forsøges igen op til 3 gange med eksponentiel backoff. Fejler alle forsøg, frigives `ALREADY_CONFIRMED`-låsen, så kortet genbekræftes over `N` nye frames og forsøges igen, mens det stadig er i billedet. Permanente afvisninger (fx `409` sætlås-konflikt) beholder låsen, så samme kort ikke sendes igen ved hver frame.

Start derefter live-loopet mod kortlagerets REST API:

```bash
python3 scanner_adapter/collectorvision_adapter.py \
  --camera 0 \
  --base-url http://localhost:8000 \
  --required-frames 3 \
  --min-sharpness 100.0 \
  --min-visual-confidence 0.85
```

**OCR af samlernummeret:**

- Kameraet åbnes i `1920x1080` (`--camera-resolution`), da webcams ellers starter i `640x480`, hvor samlernummeret kun er få pixels højt. Den opløsning, kameraet faktisk leverer, står i `[LIVE]`-linjen ved opstart.
- OCR kører på en separat udretning af kortet i dets reelle pixelstørrelse (op til 3× `252×352`). Den lille udretning bruges stadig til skarphed og visuelle embeddings.
- Bundteksten læses først som den er. Findes der intet `X/Y`, prøves varianter i rækkefølge: mørk tekst på farvet baggrund (max-kanal), sort tekst med hvid kontur (full-art/ex-kort, illustrationen fjernes), og lys tekst på mørk baggrund.
- Læser et kort dårligt, kan du gemme de bundtekst-udsnit, OCR så, samt hvad den læste: `--ocr-debug-dir ./ocr_debug` (maks. 200 frames, kun frames uden samlernummer).

### C. Live kamera-preview til Streamer-UI'et (`--preview-port`, Phase 13)

Med `--preview-port` starter adapteren en lille MJPEG-server (ren Python stdlib, [preview_server.py](preview_server.py)) i samme lokale proces, så Streamer-UI'et kan vise kamerabilledet med kortramme og streak-status:

```bash
python3 scanner_adapter/collectorvision_adapter.py --camera 0 --preview-port 8090 --base-url http://localhost:8000
```

| Endpoint | Indhold |
|---|---|
| `http://localhost:8090/stream.mjpg` | `multipart/x-mixed-replace` MJPEG-stream. Kortrammen er grøn ved `CONFIRMED`, gul ved `PENDING_CONFIRMATION` og rød ellers. Øverst står status, streak (`2/3`), kandidat og aktiv sætlås. |
| `http://localhost:8090/status` | JSON: `status`, `streak`, `required_frames`, `active_bag_id`, `active_set_code`, `candidate_univ_kort_id`, `last_registered`, `frame_seq`, `updated_at` |

- **Kun lokal adgang:** Serveren binder altid til `127.0.0.1` og sender kun CORS-headers til `http://localhost:<port>` og `http://127.0.0.1:<port>` (frontend på `:8080`).
- **AGPL-3.0-grænsen er uændret:** Preview-serveren er en del af `scanner_adapter/`, og `backend/` importerer den ikke. Browseren henter billedet direkte fra scanner-processen.
- **Offline:** Kører adapteren ikke (eller uden `--preview-port`), viser Streamer-UI'et en pæn offline-tilstand, og manuel registrering via kort-gridet virker stadig.
- `--preview-port` kræver `--camera`. Er porten optaget, stopper adapteren med en tydelig fejl; vælg så en anden port, og ret preview-URL'en i Streamer-UI'et.
- **Basis-energikort** (`set_code = 'ENERGY'`) filtreres ikke fra af den klientside sætlås, præcis som i backend (`enforce_set_lock`).

Trin-for-trin opsætning på en Windows-vært står i [manual_test_guide.md](../manual_test_guide.md) under **Del 3**.

### D. Windows 1-kliks genvej & TkInter GUI-kontrolpanel (`start_packmedos.bat` / `launcher.py`)

For daglig brug uden PowerShell-kommandoer kan hele systemet og kortscanneren styres via det indbyggede TkInter-kontrolpanel ([launcher.py](launcher.py), 100 % Python stdlib):

- **Windows-genvej:** Dobbeltklik på [start_packmedos.bat](../start_packmedos.bat) i projektroden (finder automatisk `%USERPROFILE%\.venvs\pmo-scanner\Scripts\pythonw.exe` uden et sort konsolvindue).
- **Manuel start (Windows/macOS/Linux):** `python scanner_adapter/launcher.py`
- **Funktioner:**
  - **▶ Start alt** starter Docker (`docker compose up -d`), venter på `/api/v1/health` og starter derefter scanneren på det valgte kamera.
  - **Find kameraer** auto-detekterer tilsluttede kameraer (`0`–`5`) og opløsning via OpenCV i scanner-venv'et; skift i kamera-dropdown'en mens scanneren kører genstarter automatisk scanneren på det nye kamera.
  - Hurtigknapper til **Frontend (`:8080`)**, **Swagger UI (`:8081`)** og **Demo-shop (`:8080/shop.html`)**.
  - Foldbare paneler til **Avancerede indstillinger** (preview-port, opløsning, `required-frames`, `min-sharpness`, Backend URL, Scanner Python-sti) og **Live log** for både Docker og scanner.
  - Ved lukning af vinduet spørger en dialog hvilke kørende dele (kortscanner og/eller `docker compose down`) der skal stoppes.

Vis alle tilgængelige CLI-indstillinger med:

```bash
python3 scanner_adapter/collectorvision_adapter.py --help
```
