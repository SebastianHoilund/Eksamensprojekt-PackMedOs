"""``CardPricingPort`` HTTP adapter against PokémonTCG.io v2 (Cardmarket EUR -> DKK).

Follows specs/001-digital-card-vault/contracts/external-integrations.md §2:
* ``GET https://api.pokemontcg.io/v2/cards/{univ_kort_id}`` with optional ``X-Api-Key``.
* Strict ``2.5s`` timeout so a slow upstream never stalls live stream registration.
* Exact ``Decimal(str(...))`` + ``convert_eur_to_dkk`` (never float arithmetic).
* Graceful ``None`` fallback on network errors, timeouts, HTTP 404/429/5xx, or
  missing Cardmarket prices so callers preserve cached prices or fall back to
  manual hit/bulk classification (FR-008, FR-009, NFR-08).
"""

from __future__ import annotations

import json
import logging
from decimal import Decimal, InvalidOperation
from urllib.parse import quote

import httpx

from vault.domain.errors import ValidationError
from vault.domain.rules import DEFAULT_EUR_TO_DKK_RATE, convert_eur_to_dkk

log = logging.getLogger(__name__)

DEFAULT_BASE_URL = "https://api.pokemontcg.io/v2"
DEFAULT_TIMEOUT_SECONDS = 2.5


class PokemonTcgPricingAdapter:
    def __init__(
        self,
        *,
        api_key: str | None = None,
        eur_to_dkk_rate: Decimal = DEFAULT_EUR_TO_DKK_RATE,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
        client: httpx.Client | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._eur_to_dkk_rate = eur_to_dkk_rate
        self._timeout = timeout
        self._headers = {"Accept": "application/json"}
        if api_key and api_key.strip():
            self._headers["X-Api-Key"] = api_key.strip()
        self._client = client

    def fetch_price_dkk(self, univ_kort_id: str, variant: str = "NORMAL") -> Decimal | None:
        card_id = (univ_kort_id or "").strip()
        if not card_id:
            return None

        url = f"{self._base_url}/cards/{quote(card_id, safe='')}"
        try:
            if self._client is not None:
                response = self._client.get(url, headers=self._headers, timeout=self._timeout)
            else:
                response = httpx.get(url, headers=self._headers, timeout=self._timeout)
            response.raise_for_status()
            payload = json.loads(response.text, parse_float=Decimal)
        except httpx.TimeoutException:
            log.warning("Pricing lookup timed out after %.1fs for %s", self._timeout, card_id)
            return None
        except httpx.HTTPStatusError as exc:
            log.warning(
                "Pricing lookup returned HTTP %s for %s",
                exc.response.status_code,
                card_id,
            )
            return None
        except (httpx.HTTPError, ValueError, TypeError) as exc:
            log.warning("Pricing lookup failed for %s: %s", card_id, exc)
            return None

        if not isinstance(payload, dict):
            return None
        data = payload.get("data")
        if not isinstance(data, dict):
            return None
        cardmarket = data.get("cardmarket")
        if not isinstance(cardmarket, dict):
            return None
        prices = cardmarket.get("prices")
        if not isinstance(prices, dict):
            return None

        price_field = (
            "reverseHoloTrend"
            if (variant or "").strip().upper() == "REVERSE_HOLO"
            else "trendPrice"
        )
        raw_eur = prices.get(price_field)
        if raw_eur is None or isinstance(raw_eur, bool):
            return None

        try:
            eur = raw_eur if isinstance(raw_eur, Decimal) else Decimal(str(raw_eur))
            if not eur.is_finite() or eur <= Decimal("0"):
                return None
            return convert_eur_to_dkk(eur, self._eur_to_dkk_rate)
        except (InvalidOperation, ValidationError):
            log.warning("Invalid Cardmarket EUR price %r for %s", raw_eur, card_id)
            return None
