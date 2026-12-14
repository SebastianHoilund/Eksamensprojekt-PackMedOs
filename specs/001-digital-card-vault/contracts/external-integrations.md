# Eksterne Integrationskontrakter (Ports & Adapters)

**Feature**: `001-digital-card-vault` | **Dato**: 2026-12-01  
**Formål**: Definere grænseflader, *Source of Truth*-afgrænsninger, fejltilstande og udskiftelighed for de tre eksterne systemer i MVP'en ([constitution.md](../../../.specify/memory/constitution.md) Princip IV, VII, VIII og IX; SWA Fokusområde 5 og 8).

---

## 1. `OrderSourcePort` ↔ Simuleret Shopify (`http://shopify-mock:8001`)

### Arkitekturgrænse og Source of Truth
- **Source of Truth**: Webshoppen (Shopify) ejer købsordrer, betalingsstatus og bestilte pakker. Kortlageret ejer åbnede kort, poser, logisk ejerskab og forsendelsesstatus (`SHIPPED`).
- **Port i domænelaget**: `OrderSourcePort` (`backend/src/vault/domain/ports.py`) med metoden `fetch_orders() -> list[IncomingOrder]`.
- **Adapter i persistenslaget**: `ShopifyHttpAdapter` (`backend/src/vault/persistence/adapters/shopify_adapter.py`), som taler med `${SHOPIFY_BASE_URL}` (i Docker Compose: `http://shopify-mock:8001` — aldrig `localhost`).

### Wire-kontrakt (`GET /admin/api/2024-10/orders.json`)
```json
{
  "orders": [
    {
      "id": 5182934012,
      "order_number": 1042,
      "created_at": "2026-11-30T19:00:00Z",
      "customer": {
        "first_name": "Mads",
        "last_name": "Kristensen",
        "email": "mads@example.dk"
      },
      "note_attributes": [
        { "name": "twitch_name", "value": "MadsTCG" }
      ],
      "line_items": [
        { "title": "Pokémon 151 Booster Pack", "quantity": 3 }
      ]
    }
  ]
}
```

### Transformations- og Fejlregler
1. **GDPR-dataminimering ved grænsen (`FR-002`)**: `last_name` gemmes aldrig i fuld længde; domænereglen omdanner `"Mads"` + `"Kristensen"` til `"Mads K."` før persistens.
2. **Deterministisk sæt-udledning (`FR-001`, `FR-006`, `FR-023`)**: Domænereglen udleder både per-linje `order_items.set_code` og samlet `orders.set_code` fra `line_items` dynamisk ud fra persisterede udvidelser i `card_sets` (fx `"Pokémon 151 Booster Pack"` → `"sv3pt5"`, `"Stellar Crown"` → `"sv7"`). Hvis ordren blander flere udvidelser eller ikke matcher en kendt udvidelse, sættes `orders.set_code = NULL` (mens hver `order_items`-linje stadig beholder sin egen `set_code`).
3. **Idempotens (`FR-001`)**: `shopify_order_id` (`id`) er `UNIQUE`; gentagen synkronisering opretter ikke dubletter.
4. **Nedetidshåndtering (`NFR-08`)**: Hvis `shopify-mock` svarer med timeout (`> 3.0s`) eller HTTP `5xx`, returnerer `POST /api/v1/orders/sync` HTTP `502 Bad Gateway` uden manuel ordre-fallback.
5. **Dev-testendpoint (`POST /__admin/orders`)**: Til lokal test og demonstration (bl.a. fra `frontend/public/shop.html`) eksponerer `shopify-mock` desuden `POST /__admin/orders`, som tilføjer en ny syntetisk ordre til mock-butikkens in-memory liste, før `POST /api/v1/orders/sync` henter den.
6. **Udskiftelighed**: Skift til rigtig Shopify kræver kun opdatering af `SHOPIFY_BASE_URL` og `SHOPIFY_ACCESS_TOKEN` i `.env`.

---

## 2. `CardPricingPort` ↔ Cardmarket via PokémonTCG.io v2 (`https://api.pokemontcg.io/v2`)

### Arkitekturgrænse og Cache-strategi
- **Port i domænelaget**: `CardPricingPort` (`backend/src/vault/domain/ports.py`) med metoden `fetch_price_dkk(univ_kort_id: str, variant: str) -> Decimal | None`.
- **Adapter i persistenslaget**: `PokemonTcgPricingAdapter` (`backend/src/vault/persistence/adapters/pricing_adapter.py`), som kalder `GET https://api.pokemontcg.io/v2/cards/{univ_kort_id}` med valgfri header `X-Api-Key: ${POKEMON_TCG_API_KEY}` (fra `.env`) og `2.5s` HTTP-timeout.

### Wire-kontrakt (uddrag fra PokémonTCG.io v2 respons)
```json
{
  "data": {
    "id": "sv3pt5-199",
    "name": "Charizard ex",
    "number": "199",
    "set": { "id": "sv3pt5", "name": "151" },
    "cardmarket": {
      "updatedAt": "2026/11/30",
      "prices": {
        "trendPrice": 20.04,
        "reverseHoloTrend": 0.0
      }
    }
  }
}
```

### Deterministiske Regler og Graceful Degradation
1. **TTL-cache (`FR-009`)**: Priser gemmes udelukkende i `card_catalog` (`cached_price`, `price_updated_at`) med en TTL på **30 minutter** (`1800` sekunder) — aldrig på `card_items`.
2. **Deterministisk valutakonvertering (`Princip IX`)**: EUR-prisen (`reverseHoloTrend` ved `REVERSE_HOLO`, ellers `trendPrice`) ganges med `Decimal(EUR_TO_DKK_RATE)` (standard `Decimal("7.46")`) og afrundes til 2 decimaler (`ROUND_HALF_UP`).
3. **Graceful Degradation (`FR-008`, `NFR-08`)**: Frisk cache (`< 30 min.`) undgår eksternt kald (`< 500 ms`); ved fejl/rate-limit falder backenden tilbage til eksisterende cache eller `None` + manuel `is_hit_override`. Seed-katalog sikrer fuld offline-drift i Docker.

---

## 3. 4-trins Sæt-låst Kortgenkendelsespipeline (`scanner_adapter/`, `HanClinto/CollectorVision` AGPL-3.0)

### Proces- og Licensgrænse (Anti-Corruption Layer)
- **Licensvurdering (`kravliste.md`)**: `HanClinto/CollectorVision` er licenseret under **GNU AGPL-3.0**. For at beskytte backend-applikationen mod netværks-copyleft og undgå USB-webcam-problemer i Docker Desktop (macOS/Windows) afvikles hele genkendelsespipelinen i en **selvstændig lokal proces** på streamerens maskine (`scanner_adapter/`).

### Pipeline-trin (`FR-007a`–`FR-007c`, `SC-009`)
1. **Trin 1 — Active Set Lock**: Poller `GET http://localhost:8000/api/v1/stream/state` (med Bearer JWT) for at hente `active_bag_id` og `active_set_code` (`"ALL"` = `"All Sets / Auto"`). Hvis `active_bag_id` er `null`, pauseres registrering.
2. **Trin 2 — Card Isolation, Dewarping & Blur Rejection (`FR-007a`)**: `CollectorVision` `NeuralCornerDetector` (eller OpenCV-konturfallback) finder 4 hjørner, dewarper til `252×352 px` og afviser billeder under skarphedstærsklen (blur rejection).
3. **Trin 3 — Collector-Number OCR & Set-Filtered Lookup (`FR-007b`)**: Beskærer samlernummer-feltet (fx `045/165` eller `199/165`) og kortnavn, kører lokal OCR og slår op via `GET /api/v1/catalog/cards?set_code={active_set_code}&card_number={num}` (kun uden `set_code` hvis `active_set_code == "ALL"`). Dermed kan genoptryk eller delte illustrationer fra andre udvidelser aldrig returneres.
4. **Trin 4 — Multi-Frame Confirmation & Set-Restricted Visual/Manual Fallback (`FR-007c`)**: Kræver `N = 3` på hinanden følgende identiske aflæsninger, før kortet registreres via:

```http
POST http://localhost:8000/api/v1/stream/cards
Authorization: Bearer <ADMIN_JWT>
Content-Type: application/json

{
  "univ_kort_id": "sv3pt5-199",
  "enforce_set_lock": true
}
```

- Hvis OCR fejler på et skarpt udrettet kort, falder adapteren tilbage til `CollectorVision` `NeuralEmbedder` visuel cosine-matching **strengt begrænset til kandidater i `active_set_code`** — og ved fortsat lav sikkerhed sendes kortkandidaterne til hurtigt manuelt valg fra det låste sæt i browser-UI'et (`FR-008`, `SC-005`).
- Serveren afviser med `409 Conflict`, hvis ingen aktiv pose er valgt, eller hvis `univ_kort_id`'s sæt ikke matcher `system_settings.active_set_code` (når `active_set_code != "ALL"` og `enforce_set_lock = true`). Basis-energikort (`set_code = 'ENERGY'`) er altid undtaget sætlåsen både i adapter og backend.
- **Full-art/ex OCR, lav-latens preview & fejlsøgning**: Kameraet åbnes i `1920x1080` (`--camera-resolution`), OCR kører på en separat højopløst udretning (op til 3× `252×352`) med flertrins-forbehandling (inkl. sort tekst med hvid kontur til full-art/ex-kort), `grace_frames` tolererer kortvarige slørede frames under live-scanning, og `--ocr-debug-dir` gemmer ugenkendte bundtekst-udsnit til fejlsøgning. Med `--preview-port 8090` starter `scanner_adapter/preview_server.py` en lokal MJPEG-preview-server (`http://127.0.0.1:8090/stream.mjpg` og `/status` med localhost-CORS) direkte til Streamer-UI'et uden at bryde AGPL-3.0-grænsen.

---

## 4. `CatalogSourcePort` ↔ Upstream Pokémon TCG Katalog (`PokemonTCG/pokemon-tcg-data`)

### Arkitekturgrænse og Formål (`T088`, `T092`, `T093`, `FR-023`)
- **Port i domænelaget**: `CatalogSourcePort` (`backend/src/vault/domain/ports.py`) med metoderne:
  - `fetch_sets_index() -> list[CardSet]` (henter opdateret indeks over alle tilgængelige Pokémon TCG-udvidelser med `is_active = False`)
  - `fetch_set_cards(set_code: str) -> list[CardCatalogEntry]` (henter og normaliserer samtlige kort i ét valgt sæt)
- **Adapter i persistenslaget**: `PokemonTcgCatalogAdapter` (`backend/src/vault/persistence/adapters/pokemon_tcg_catalog_adapter.py`) bruger `catalog_sync.py` mod `PokemonTCG/pokemon-tcg-data` (`sets/en.json` og `cards/en/{set_code}.json`).
- **Fejlhåndtering og offline-robusthed**:
  - Alle netværks-, timeout-, HTTP- og JSON-parsefejl mappes til `UpstreamUnavailableError` (HTTP `502 Bad Gateway` på `GET /api/v1/catalog/sets/upstream` og `POST /api/v1/catalog/sets/import`).
  - Ved opstart og i offline Docker-drift seedes de 29 aktive PackMedOs-sæt fra bundlet data (`backend/src/vault/persistence/data/card_sets.json` og `catalog_sets.json`), så live-stream og lagerdrift aldrig afhænger af ekstern GitHub-adgang.
