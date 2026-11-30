# Eksterne Integrationskontrakter (Ports & Adapters)

**Feature**: `001-digital-card-vault` | **Dato**: 2026-11-30  
**Formål**: Definere grænseflader, *Source of Truth*-afgrænsninger, fejltilstande og udskiftelighed for de tre eksterne systemer i MVP'en ([constitution.md](../../../.specify/memory/constitution.md) Princip IV, VII, VIII og IX; SWA Fokusområde 5 og 8).

---

## 1. `OrderSourcePort` ↔ Simuleret Shopify (`http://mock-shopify:8090`)

### Arkitekturgrænse og Source of Truth
- **Source of Truth**: Webshoppen (Shopify) ejer købsordrer, betalingsstatus og bestilte pakker. Kortlageret ejer åbnede kort, poser, logisk ejerskab og forsendelsesstatus (`SHIPPED`).
- **Port i domænelaget**: `OrderSourcePort` (`backend/app/domain/ports.py`) med metoden `fetch_orders() -> list[IncomingOrder]`.
- **Adapter i persistenslaget**: `ShopifyHttpAdapter` (`backend/app/persistence/adapters/shopify_adapter.py`), som taler med `${SHOPIFY_BASE_URL}` (i Docker Compose: `http://mock-shopify:8090` — aldrig `localhost`).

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
2. **Idempotens (`FR-001`)**: `external_order_id` (`id`) er `UNIQUE`; gentagen synkronisering opdaterer ikke eller duplikerer eksisterende ordrer og kunder.
3. **Nedetidshåndtering (`NFR-08`)**: Hvis `mock-shopify` svarer med timeout (`> 3.0s`) eller HTTP `5xx`, returnerer `POST /api/v1/orders/sync` HTTP `502 Bad Gateway` med forståelig JSON-fejlbesked. Der findes bevidst ingen manuel ordre-fallback, og eksisterende data forbliver urørte.
4. **Udskiftelighed**: Skift til produktions-Shopify kræver udelukkende opdatering af `SHOPIFY_BASE_URL` og `SHOPIFY_ACCESS_TOKEN` i `.env` (ingen ændringer i `domain/`, `application/` eller `presentation/`).

---

## 2. `CardCatalogSourcePort` ↔ Cardmarket via PokémonTCG.io v2 (`https://api.pokemontcg.io/v2`)

### Arkitekturgrænse og Cache-strategi
- **Port i domænelaget**: `CardCatalogSourcePort` (`backend/app/domain/ports.py`) med metoden `fetch_card(univ_kort_id: str) -> CatalogLookupResult | None`.
- **Adapter i persistenslaget**: `PokemonTcgAdapter` (`backend/app/persistence/adapters/pokemon_tcg_adapter.py`), som kalder `GET https://api.pokemontcg.io/v2/cards/{univ_kort_id}` med valgfri header `X-Api-Key: ${POKEMON_TCG_API_KEY}` (fra `.env`, aldrig i kode) og HTTP timeout på `2.0s`.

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
2. **Deterministisk valutakonvertering (`Princip IX`)**: EUR-prisen (`reverseHoloTrend` ved `REVERSE_HOLO`, ellers `trendPrice`) ganges med `Decimal(EUR_TO_DKK_RATE)` (standard `Decimal("7.46")`) og afrundes til 2 decimaler med `ROUND_HALF_UP`.
3. **Graceful Degradation (`FR-008`, `NFR-08`)**:
   - Hvis `card_catalog` allerede har en frisk pris (`< 30 min.`), foretages intet eksternt HTTP-kald (`< 500 ms`).
   - Hvis det eksterne pris-API fejler, giver `429 Rate Limit` eller timer ud, falder applikationen tilbage til senest cachede pris i `card_catalog` eller `None` (og tillader `is_hit_override` manuelt i UI), så live-streamen aldrig blokeres.
   - Database-init seeder et grundkatalog af kort i `card_catalog`, så systemet også fungerer 100 % offline i Docker.

---

## 3. Lokalt Kortscannerværktøj (`HanClinto/CollectorVision`) → `POST /api/v1/bags/{inventar_id}/cards`

### Proces- og Licensgrænse (Anti-Corruption Layer)
- **Licensvurdering (`kravliste.md`)**: `HanClinto/CollectorVision` er licenseret under **GNU AGPL-3.0**. For at undgå netværks-copyleft-smitte på backend-applikationen samt undgå USB-webcam-problemer inde i Docker Desktop på macOS/Windows kører scanneren som en **selvstændig lokal proces på streamerens maskine** (`scanner_adapter/collectorvision_adapter.py`).
- **Intern struktur i `CollectorVision`**:
  1. `NeuralCornerDetector` finder 4 normaliserede hjørnekoordinater og skarphedsscore på kamerabilledet, hvorefter `.dewarp(frame)` producerer et 252×352 px kortbillede.
  2. `NeuralEmbedder` beregner en 128-dimensionel vektor.
  3. `Catalog.load("pokemon")` matcher vektoren til sætkode og kortnummer.
- **Anti-Corruption Layer (Adapterens ansvar)**: Oversætter scannerens interne match til kortlagerets enkle REST-kontrakt:

```http
POST http://localhost:8000/api/v1/bags/{inventar_id}/cards
Authorization: Bearer <ADMIN_JWT>
Content-Type: application/json

{
  "univ_kort_id": "sv3pt5-199"
}
```

### Fejltolerance og Udskiftelighed
- Hvis kameraet, `CollectorVision` eller adapteren er offline, kan streameren indtaste eller vælge kortet direkte i browser-UI'et via `GET /api/v1/catalog/cards` eller manuelt payload (`manual_card`) på det samme endpoint (`FR-008`, `SC-005`).
- Fordi backenden kun kender den simple JSON-kontrakt `{"univ_kort_id": "..."}`, kan `CollectorVision` til enhver tid udskiftes med en anden lokal scanner eller hardware-stregkodelæser uden en eneste ændring i backendens 3 lag.
