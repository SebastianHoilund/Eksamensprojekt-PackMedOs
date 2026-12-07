"""T093 integration tests: ``GET /api/v1/catalog/sets/upstream`` and
``POST /api/v1/catalog/sets/import`` (US3, US5).

Uses an injected ``CatalogSourcePort`` stub so tests never touch live GitHub.
"""

from __future__ import annotations

from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from vault.domain.errors import UpstreamUnavailableError
from vault.domain.models import CardCatalogEntry, CardSet
from vault.main import create_app

UPSTREAM_URL = "/api/v1/catalog/sets/upstream"
IMPORT_URL = "/api/v1/catalog/sets/import"
CATALOG_SETS = "/api/v1/catalog/sets"
CATALOG_CARDS = "/api/v1/catalog/cards"


class _FakeCatalogSource:
    def __init__(
        self,
        sets: list[CardSet],
        cards_by_set: dict[str, list[CardCatalogEntry]],
        *,
        fail_index: bool = False,
        fail_cards: bool = False,
    ) -> None:
        self._sets = sets
        self._cards_by_set = cards_by_set
        self.fail_index = fail_index
        self.fail_cards = fail_cards

    def fetch_sets_index(self) -> list[CardSet]:
        if self.fail_index:
            raise UpstreamUnavailableError("Upstream sets index unreachable")
        return list(self._sets)

    def fetch_set_cards(self, set_code: str) -> list[CardCatalogEntry]:
        if self.fail_cards:
            raise UpstreamUnavailableError(f"Upstream cards for {set_code} unreachable")
        return list(self._cards_by_set.get(set_code, []))


@pytest.fixture()
def upstream_env(db_pool, test_config, clean_db):
    source = _FakeCatalogSource(
        sets=[
            # Already in DB
            CardSet(set_code="sv3pt5", name="151", series="Scarlet & Violet", printed_total=165, is_active=False),
            # New sets not yet in DB
            CardSet(set_code="xy12", name="Evolutions", series="XY", printed_total=108, is_active=False),
            CardSet(set_code="base1", name="Base", series="Base", printed_total=102, is_active=False),
        ],
        cards_by_set={
            "xy12": [
                CardCatalogEntry(
                    univ_kort_id="xy12-011",
                    name="Charizard",
                    set_code="xy12",
                    card_number="011",
                    variant="HOLO",
                    image_url="https://images.pokemontcg.io/xy12/11.png",
                    cached_price=Decimal("45.00"),
                ),
                CardCatalogEntry(
                    univ_kort_id="xy12-035",
                    name="Pikachu",
                    set_code="xy12",
                    card_number="035",
                    variant="NORMAL",
                    image_url="https://images.pokemontcg.io/xy12/35.png",
                    cached_price=Decimal("2.00"),
                ),
            ],
            "base1": [
                CardCatalogEntry(
                    univ_kort_id="base1-004",
                    name="Charizard",
                    set_code="base1",
                    card_number="004",
                    variant="HOLO",
                    image_url="https://images.pokemontcg.io/base1/4.png",
                    cached_price=Decimal("180.00"),
                ),
            ],
        },
    )
    app = create_app(config=test_config, pool=db_pool, catalog_source=source)
    with TestClient(app) as tc:
        yield tc, source


def test_upstream_endpoints_require_admin(upstream_env, customer_token, auth_header):
    tc, _ = upstream_env
    assert tc.get(UPSTREAM_URL).status_code == 401
    assert tc.get(UPSTREAM_URL, headers=auth_header(customer_token)).status_code == 403
    assert tc.post(IMPORT_URL, json={"set_codes": ["xy12"]}).status_code == 401
    assert (
        tc.post(IMPORT_URL, headers=auth_header(customer_token), json={"set_codes": ["xy12"]}).status_code
        == 403
    )


def test_discover_import_single_activate_and_import_all(upstream_env, admin_token, auth_header):
    tc, _ = upstream_env
    h = auth_header(admin_token)

    # 1. Discover missing upstream sets (sv3pt5 already seeded, xy12 & base1 missing)
    disc = tc.get(UPSTREAM_URL, headers=h)
    assert disc.status_code == 200, disc.text
    discovered = disc.json()
    assert [s["set_code"] for s in discovered] == ["base1", "xy12"]

    # 2. Validation error on empty import payload
    bad = tc.post(IMPORT_URL, headers=h, json={})
    assert bad.status_code == 422

    # 3. Unknown upstream set -> 404
    missing = tc.post(IMPORT_URL, headers=h, json={"set_codes": ["unknown999"]})
    assert missing.status_code == 404

    # 4. Import single set (xy12) — inactive by default
    imp_one = tc.post(IMPORT_URL, headers=h, json={"set_codes": ["xy12"]})
    assert imp_one.status_code == 201, imp_one.text
    body = imp_one.json()
    assert body["total_sets"] == 1
    assert body["total_cards"] == 2
    assert body["imported"][0]["set_code"] == "xy12"
    assert body["imported"][0]["is_active"] is False
    assert body["imported"][0]["cards_imported"] == 2

    # Cards are now queryable in card_catalog
    cards = tc.get(CATALOG_CARDS, params={"set_code": "xy12"}, headers=h)
    assert cards.status_code == 200
    assert {c["univ_kort_id"] for c in cards.json()} == {"xy12-011", "xy12-035"}

    # Post-import prompt activation via PATCH /api/v1/catalog/sets/xy12
    act = tc.patch(f"{CATALOG_SETS}/xy12", headers=h, json={"is_active": True})
    assert act.status_code == 200
    assert act.json()["is_active"] is True

    # 5. Re-discover: only base1 remains
    disc2 = tc.get(UPSTREAM_URL, headers=h)
    assert disc2.status_code == 200
    assert [s["set_code"] for s in disc2.json()] == ["base1"]

    # 6. Import all remaining missing sets
    imp_all = tc.post(IMPORT_URL, headers=h, json={"import_all": True})
    assert imp_all.status_code == 201, imp_all.text
    all_body = imp_all.json()
    assert all_body["total_sets"] == 1
    assert all_body["total_cards"] == 1
    assert all_body["imported"][0]["set_code"] == "base1"
    assert all_body["imported"][0]["is_active"] is False

    # 7. Re-discover now returns empty list
    disc3 = tc.get(UPSTREAM_URL, headers=h)
    assert disc3.status_code == 200
    assert disc3.json() == []


def test_upstream_failure_returns_502(upstream_env, admin_token, auth_header):
    tc, source = upstream_env
    h = auth_header(admin_token)

    source.fail_index = True
    res = tc.get(UPSTREAM_URL, headers=h)
    assert res.status_code == 502

    source.fail_index = False
    source.fail_cards = True
    res2 = tc.post(IMPORT_URL, headers=h, json={"set_codes": ["xy12"]})
    assert res2.status_code == 502
