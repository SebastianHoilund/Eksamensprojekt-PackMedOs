"""T088 unit tests: ``CardSet`` entity, ``sets/en.json`` normalisation, and
persisted-set-driven order set inference (US1, US3).

Written test-first (Constitution Principle IX). Verifies that:
  * ``CardSet(set_code, name, series, printed_total)`` lives in ``vault.domain.models``
    using pure Python stdlib;
  * ``infer_line_set_code``, ``infer_order_set_code`` and ``parse_order_line_items``
    resolve product titles dynamically against the supplied ``known_sets`` sequence
    (returning ``None`` when ``known_sets`` is empty, matching whole tokens so
    ``"151"`` never matches ``"1510"``, and disambiguating series-prefix titles
    such as ``"Scarlet & Violet 151 Booster Pack"`` or
    ``"Mega Evolution — Delta Reign Booster Pack"``);
  * ``OrderSyncService`` queries its injected ``sets`` store inside the sync/webhook
    transaction rather than relying on a hardcoded map;
  * ``catalog_sync.normalize_tcg_set`` maps ``PokemonTCG/pokemon-tcg-data``
    ``sets/en.json`` entries into ``card_sets`` rows.
"""

from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone

import pytest

from vault.application.order_sync_service import OrderSyncService
from vault.domain.models import CardSet, IncomingLineItem, IncomingOrder, Order, OrderItem, User, UserRole
from vault.domain.rules import (
    infer_line_set_code,
    infer_order_set_code,
    parse_order_line_items,
)
from vault.persistence.catalog_sync import normalize_tcg_set

NOW = datetime(2026, 12, 7, 11, 0, tzinfo=timezone.utc)

SAMPLE_SETS: tuple[CardSet, ...] = (
    CardSet("sv1", "Scarlet & Violet", "Scarlet & Violet", 198),
    CardSet("sv3pt5", "151", "Scarlet & Violet", 165),
    CardSet("sv7", "Stellar Crown", "Scarlet & Violet", 142),
    CardSet("swsh12pt5", "Crown Zenith", "Sword & Shield", 159),
    CardSet("me1", "Mega Evolution", "Mega Evolution", 132),
    CardSet("me6", "Delta Reign", "Mega Evolution", 103),
    CardSet("pgo", "Pokémon GO", "Sword & Shield", 78),
)


def line(title: str, quantity: int = 1) -> IncomingLineItem:
    return IncomingLineItem(title=title, quantity=quantity)


# ---------------------------------------------------------------------------
# normalize_tcg_set (PokemonTCG/pokemon-tcg-data sets/en.json)
# ---------------------------------------------------------------------------


def test_normalize_tcg_set_extracts_official_fields():
    raw = {
        "id": "sv3pt5",
        "name": "151",
        "series": "Scarlet & Violet",
        "printedTotal": 165,
        "total": 207,
    }
    assert normalize_tcg_set(raw) == {
        "set_code": "sv3pt5",
        "name": "151",
        "series": "Scarlet & Violet",
        "printed_total": 165,
    }


def test_normalize_tcg_set_falls_back_when_printed_total_is_null():
    raw = {
        "id": "me55c",
        "name": "30th Celebration: Classic Collection",
        "series": "Mega Evolution",
        "printedTotal": None,
        "total": 25,
    }
    assert normalize_tcg_set(raw)["printed_total"] == 25


# ---------------------------------------------------------------------------
# Dynamic set inference driven by persisted CardSet sequences
# ---------------------------------------------------------------------------


def test_empty_known_sets_infers_nothing():
    assert infer_line_set_code("Pokémon 151 Booster Pack", known_sets=()) is None
    assert infer_order_set_code((line("Pokémon 151 Booster Pack"),), known_sets=()) is None
    parsed = parse_order_line_items((line("Pokémon 151 Booster Pack", 2),), known_sets=())
    assert parsed[0].set_code is None


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("Pokémon 151 Booster Pack", "sv3pt5"),
        ("151 Booster Pack", "sv3pt5"),
        ("Scarlet & Violet 151 Booster Pack", "sv3pt5"),
        ("Scarlet & Violet Base Booster Pack", "sv1"),
        ("Scarlet & Violet Booster Pack", "sv1"),
        ("Crown Zenith Booster Pack", "swsh12pt5"),
        ("Mega Evolution Booster Pack", "me1"),
        ("Mega Evolution — Delta Reign Booster Pack", "me6"),
        ("Delta Reign Booster Pack", "me6"),
        ("Pokemon GO Booster Pack", "pgo"),
        ("Booster Pack #1510", None),
        ("Pokémon 151 & Stellar Crown Bundle", None),
        ("Mystery Booster Pack", None),
    ],
)
def test_infer_line_set_code_from_persisted_sets(title: str, expected: str | None):
    assert infer_line_set_code(title, known_sets=SAMPLE_SETS) == expected


def test_infer_order_and_parse_lines_use_supplied_persisted_sets():
    custom_only = (CardSet("swsh12pt5", "Crown Zenith", "Sword & Shield", 159),)
    single_items = (line("Crown Zenith Booster Pack", 3),)
    assert infer_order_set_code(single_items, known_sets=custom_only) == "swsh12pt5"

    mixed_items = (
        line("Crown Zenith Booster Pack", 2),
        line("Pokémon 151 Booster Pack", 1),  # not in custom_only -> None
    )
    assert infer_order_set_code(mixed_items, known_sets=custom_only) is None
    parsed = parse_order_line_items(mixed_items, known_sets=custom_only)
    assert [p.set_code for p in parsed] == ["swsh12pt5", None]


# ---------------------------------------------------------------------------
# OrderSyncService driven by CardSetStore
# ---------------------------------------------------------------------------


class _FakeConn:
    pass


class _FakeOrderStore:
    def __init__(self) -> None:
        self.orders: list[Order] = []

    def upsert_order(self, conn, *, shopify_order_id, shopify_order_number, user_id,
                     pack_count, line_summary, set_code, created_at):
        order = Order(
            order_id=len(self.orders) + 1,
            shopify_order_id=shopify_order_id,
            shopify_order_number=shopify_order_number,
            user_id=user_id,
            pack_count=pack_count,
            line_summary=line_summary,
            set_code=set_code,
            created_at=created_at,
        )
        self.orders.append(order)
        return order, True

    def list_orders(self, conn):
        return list(self.orders)

    def get_order(self, conn, order_id):
        return next((o for o in self.orders if o.order_id == order_id), None)

    def bag_ids_for(self, conn, order_id):
        return []

    def insert_order_items(self, conn, order_id, lines):
        return [
            OrderItem(idx + 1, order_id, l.product_title, l.pack_count, l.set_code)
            for idx, l in enumerate(lines)
        ]

    def items_for(self, conn, order_id):
        return []


class _FakeUserStore:
    def upsert_customer(self, *, full_name, email, twitch_name=None, conn=None):
        return User(1, full_name, email, UserRole.CUSTOMER, twitch_name=twitch_name)

    def get_by_id(self, user_id, *, conn=None):
        return User(user_id, "Mads K.", "mads@example.invalid", UserRole.CUSTOMER)


class _FakeSetStore:
    def __init__(self, sets: list[CardSet]) -> None:
        self.sets = sets
        self.calls = 0

    def list_card_sets(self, conn) -> list[CardSet]:
        self.calls += 1
        return list(self.sets)


class _FakeSource:
    def __init__(self, orders):
        self._orders = orders

    def fetch_orders(self):
        return list(self._orders)


def test_order_sync_service_uses_persisted_sets_from_set_store():
    fake_conn = _FakeConn()

    @contextmanager
    def tx():
        yield fake_conn

    set_store = _FakeSetStore([
        CardSet("me6", "Delta Reign", "Mega Evolution", 103),
    ])
    raw_order = IncomingOrder(
        shopify_order_id=9901,
        shopify_order_number=4001,
        created_at=NOW,
        first_name="Mads",
        last_name="Kristensen",
        email="mads@example.invalid",
        line_items=(line("Mega Evolution — Delta Reign Booster Pack", 2),),
    )
    order_store = _FakeOrderStore()
    svc = OrderSyncService(
        _FakeSource([raw_order]),
        order_store,
        _FakeUserStore(),
        tx,
        items=order_store,
        sets=set_store,
    )

    res = svc.sync_orders()
    assert set_store.calls >= 1
    assert res.orders[0].order.set_code == "me6"
    assert res.orders[0].items[0].set_code == "me6"
