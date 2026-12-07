"""T093 unit tests: upstream set discovery, import filtering, and adapter
normalisation / error mapping (US3, US5).

Pure unit tests — never hit live GitHub.
"""

from __future__ import annotations

from contextlib import contextmanager
from decimal import Decimal
import urllib.error

import pytest

from vault.application.bag_stream_service import BagStreamService
from vault.domain.errors import NotFoundError, UpstreamUnavailableError, ValidationError
from vault.domain.models import CardCatalogEntry, CardSet, ImportedSetResult
from vault.persistence.adapters.pokemon_tcg_catalog_adapter import (
    PokemonTcgCatalogAdapter,
)


class _StubCatalogRepo:
    def __init__(self, initial_sets: list[CardSet] | None = None) -> None:
        self.sets: dict[str, CardSet] = {s.set_code: s for s in (initial_sets or [])}
        self.cards: dict[str, CardCatalogEntry] = {}

    def list_card_sets(self, conn, *, active_only: bool = False) -> list[CardSet]:
        values = list(self.sets.values())
        if active_only:
            values = [s for s in values if s.is_active]
        return sorted(values, key=lambda s: s.set_code)

    def upsert_card_set_with_cards(
        self, conn, card_set: CardSet, cards: list[CardCatalogEntry]
    ) -> ImportedSetResult:
        existing = self.sets.get(card_set.set_code)
        effective = CardSet(
            set_code=card_set.set_code,
            name=card_set.name,
            series=card_set.series,
            printed_total=card_set.printed_total,
            is_active=existing.is_active if existing is not None else card_set.is_active,
        )
        self.sets[card_set.set_code] = effective
        inserted = 0
        for card in cards:
            if card.univ_kort_id not in self.cards:
                self.cards[card.univ_kort_id] = card
                inserted += 1
        return ImportedSetResult(card_set=effective, cards_imported=inserted)


class _StubCatalogSource:
    def __init__(
        self,
        sets: list[CardSet],
        cards_by_set: dict[str, list[CardCatalogEntry]] | None = None,
        *,
        fail_index: bool = False,
        fail_cards_for: set[str] | None = None,
    ) -> None:
        self._sets = sets
        self._cards_by_set = cards_by_set or {}
        self._fail_index = fail_index
        self._fail_cards_for = fail_cards_for or set()
        self.fetched_card_sets: list[str] = []

    def fetch_sets_index(self) -> list[CardSet]:
        if self._fail_index:
            raise UpstreamUnavailableError("GitHub unavailable")
        return list(self._sets)

    def fetch_set_cards(self, set_code: str) -> list[CardCatalogEntry]:
        self.fetched_card_sets.append(set_code)
        if set_code in self._fail_cards_for:
            raise UpstreamUnavailableError(f"Failed fetching {set_code}")
        return list(self._cards_by_set.get(set_code, []))


def _make_service(repo: _StubCatalogRepo, source: _StubCatalogSource) -> BagStreamService:
    @contextmanager
    def _tx():
        yield object()

    return BagStreamService(
        bags=None,  # type: ignore[arg-type]
        transaction=_tx,
        catalog_repo=repo,  # type: ignore[arg-type]
        catalog_source=source,
    )


def _sample_card(set_code: str, num: str, name: str) -> CardCatalogEntry:
    return CardCatalogEntry(
        univ_kort_id=f"{set_code}-{num}",
        name=name,
        set_code=set_code,
        card_number=num,
        variant="NORMAL",
        image_url=f"https://images.pokemontcg.io/{set_code}/{int(num)}.png",
        cached_price=Decimal("2.00"),
    )


def test_list_upstream_catalog_sets_excludes_existing_sets():
    repo = _StubCatalogRepo(
        [CardSet(set_code="sv3pt5", name="151", series="Scarlet & Violet", printed_total=165, is_active=True)]
    )
    source = _StubCatalogSource(
        [
            CardSet(set_code="sv3pt5", name="151", series="Scarlet & Violet", printed_total=165, is_active=False),
            CardSet(set_code="xy12", name="Evolutions", series="XY", printed_total=108, is_active=False),
            CardSet(set_code="base1", name="Base", series="Base", printed_total=102, is_active=False),
        ]
    )
    svc = _make_service(repo, source)

    missing = svc.list_upstream_catalog_sets()
    assert [s.set_code for s in missing] == ["base1", "xy12"]
    assert all(s.is_active is False for s in missing)


def test_import_upstream_single_set_and_import_all():
    repo = _StubCatalogRepo(
        [CardSet(set_code="sv3pt5", name="151", series="Scarlet & Violet", printed_total=165, is_active=True)]
    )
    source = _StubCatalogSource(
        [
            CardSet(set_code="sv3pt5", name="151", series="Scarlet & Violet", printed_total=165, is_active=False),
            CardSet(set_code="xy12", name="Evolutions", series="XY", printed_total=108, is_active=False),
            CardSet(set_code="base1", name="Base", series="Base", printed_total=102, is_active=False),
        ],
        cards_by_set={
            "xy12": [_sample_card("xy12", "011", "Charizard"), _sample_card("xy12", "035", "Pikachu")],
            "base1": [_sample_card("base1", "004", "Charizard")],
        },
    )
    svc = _make_service(repo, source)

    # Import one set (inactive by default)
    res_one = svc.import_upstream_catalog_sets(set_codes=["xy12"])
    assert len(res_one) == 1
    assert res_one[0].card_set.set_code == "xy12"
    assert res_one[0].card_set.is_active is False
    assert res_one[0].cards_imported == 2
    assert "xy12" in repo.sets
    assert "xy12-011" in repo.cards

    # Import all remaining missing sets (should only fetch base1, not sv3pt5 or xy12)
    source.fetched_card_sets.clear()
    res_all = svc.import_upstream_catalog_sets(import_all=True)
    assert [r.card_set.set_code for r in res_all] == ["base1"]
    assert source.fetched_card_sets == ["base1"]
    assert res_all[0].cards_imported == 1


def test_import_upstream_validation_not_found_and_upstream_errors():
    repo = _StubCatalogRepo()
    source = _StubCatalogSource(
        [CardSet(set_code="xy12", name="Evolutions", series="XY", printed_total=108, is_active=False)],
        fail_cards_for={"xy12"},
    )
    svc = _make_service(repo, source)

    with pytest.raises(ValidationError):
        svc.import_upstream_catalog_sets(set_codes=[], import_all=False)

    with pytest.raises(NotFoundError):
        svc.import_upstream_catalog_sets(set_codes=["does-not-exist"])

    with pytest.raises(UpstreamUnavailableError):
        svc.import_upstream_catalog_sets(set_codes=["xy12"])
    # Nothing persisted on upstream failure
    assert "xy12" not in repo.sets


def test_pokemon_tcg_catalog_adapter_maps_url_error_to_upstream_unavailable(monkeypatch):
    def _boom(*args, **kwargs):
        raise urllib.error.URLError("connection refused")

    monkeypatch.setattr("vault.persistence.catalog_sync.urllib.request.urlopen", _boom)
    adapter = PokemonTcgCatalogAdapter()

    with pytest.raises(UpstreamUnavailableError):
        adapter.fetch_sets_index()

    with pytest.raises(UpstreamUnavailableError):
        adapter.fetch_set_cards("xy12")
