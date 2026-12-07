"""Upstream Pokémon TCG catalog adapter (``PokemonTCG/pokemon-tcg-data``).

Implements :class:`vault.domain.ports.CatalogSourcePort` for T093 upstream set
discovery and on-demand set/card import. All network/HTTP/JSON errors are mapped
to :class:`vault.domain.errors.UpstreamUnavailableError` (HTTP 502).
"""

from __future__ import annotations

from decimal import Decimal
import json
import urllib.error

from vault.domain.errors import UpstreamUnavailableError
from vault.domain.models import CardCatalogEntry, CardSet
from vault.persistence import catalog_sync


class PokemonTcgCatalogAdapter:
    def fetch_sets_index(self) -> list[CardSet]:
        try:
            raw_sets = catalog_sync.fetch_upstream_sets_index()
        except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError, ValueError) as exc:
            raise UpstreamUnavailableError(
                f"Could not fetch upstream Pokémon TCG sets index: {exc}"
            ) from exc
        return [
            CardSet(
                set_code=entry["set_code"],
                name=entry["name"],
                series=entry["series"],
                printed_total=int(entry["printed_total"]),
                is_active=False,
            )
            for entry in raw_sets
        ]

    def fetch_set_cards(self, set_code: str) -> list[CardCatalogEntry]:
        try:
            raw_cards = catalog_sync.fetch_upstream_set_cards(set_code)
        except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError, ValueError) as exc:
            raise UpstreamUnavailableError(
                f"Could not fetch upstream cards for set '{set_code}': {exc}"
            ) from exc
        return [
            CardCatalogEntry(
                univ_kort_id=entry["univ_kort_id"],
                name=entry["name"],
                set_code=entry["set_code"],
                card_number=entry["card_number"],
                variant=entry.get("variant", "NORMAL"),
                image_url=entry.get("image_url"),
                cached_price=(
                    Decimal(str(entry["cached_price"]))
                    if entry.get("cached_price") is not None
                    else None
                ),
            )
            for entry in raw_cards
        ]
