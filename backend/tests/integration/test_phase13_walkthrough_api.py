"""T075 Phase 13 integration tests (spec.md Session 2026-12-03, plan.md "Phase 13").

Written test-first. Expected red state until T076–T080:

  * ``order_items``: every imported Shopify line item is stored once per order
    (idempotent re-sync) and exposed as ``OrderResponse.items``
    (``order_item_id``, ``product_title``, ``set_code``, ``pack_count``).
  * ``POST /api/v1/bags`` accepts optional ``order_item_id`` and ``set_code``.
    The bag's ``set_code`` is the explicit one, else the order line's, else ``null``.
    Extra "custom" bags beyond ``pack_count`` are allowed (D1: soft UI warning only).
  * ``BagSummary`` / ``BagDetailResponse`` expose ``set_code`` and ``order_item_id``;
    ``BagDetailResponse.original_owner`` is the order's customer (``orders.user_id``),
    whoever owns the cards now.
  * Stream set lock: ``bag.set_code → order.set_code → ALL``; basic Energy cards
    (``card_catalog.set_code = 'ENERGY'``) pass every set lock (D2).
  * ``GET /api/v1/cards/{unik_kort_id}/history`` (ADMIN): the append-only
    ``OwnershipLog`` of one card, oldest first.
  * ``GET /api/v1/users`` (ADMIN): searchable user list (``q``, ``role``) for the
    redesigned request UI (D4).

Choices the spec leaves open, pinned down here:
  * An ``order_item_id`` that does not belong to the given order (or does not
    exist) is a ``422`` validation error, not a ``404``.
  * The history endpoint is ADMIN-only, like every other card endpoint:
    a CUSTOMER gets ``403`` even for a card they own.
  * ``GET /api/v1/users`` without ``role`` lists every role; results are sorted
    by name (case-insensitive), then ``user_id``.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from vault.domain.models import IncomingLineItem, IncomingOrder
from vault.persistence import db

ORDERS = "/api/v1/orders"
SYNC = "/api/v1/orders/sync"
WEBHOOK = "/api/v1/webhooks/shopify/orders"
BAGS = "/api/v1/bags"
ACTIVE_BAG = "/api/v1/stream/active-bag"
STREAM_CARDS = "/api/v1/stream/cards"
HISTORY = "/api/v1/cards/{unik_kort_id}/history"
USERS = "/api/v1/users"

NOW = datetime(2026, 12, 3, 19, 0, tzinfo=timezone.utc)
ORDER_ITEM_REQUIRED = {"order_item_id", "product_title", "set_code", "pack_count"}
USER_SUMMARY_REQUIRED = {"user_id", "name", "email", "store_credit", "role"}
HISTORY_REQUIRED = {
    "unik_kort_id", "univ_kort_id", "inventar_id", "status", "current_owner", "card", "events",
}
EVENT_REQUIRED = {"log_id", "type", "from_user", "to_user", "reference_id", "created_at"}

MIXED_LINES = (
    ("Pokémon 151 Booster Pack", 2),
    ("Surging Sparks Booster Pack", 1),
    ("Mystery Booster Pack", 1),
)


def incoming(shopify_id=9001, number=3001, *, lines=MIXED_LINES,
             email="mads@example.invalid", first="Mads", last="Kristensen") -> IncomingOrder:
    return IncomingOrder(
        shopify_order_id=shopify_id, shopify_order_number=number, created_at=NOW,
        first_name=first, last_name=last, email=email, twitch_name=None,
        line_items=tuple(IncomingLineItem(t, q) for t, q in lines),
    )


def assert_error(res, status: int) -> None:
    assert res.status_code == status, res.text
    assert set(res.json()) == {"error"}


@pytest.fixture
def admin(admin_token, auth_header):
    return auth_header(admin_token)


@pytest.fixture
def mixed_order(client, admin, stub_order_source) -> dict:
    """One synced mixed-set order (sv3pt5 x2, sv8 x1, mystery x1)."""
    stub_order_source.orders = [incoming()]
    res = client.post(SYNC, headers=admin)
    assert res.status_code == 200, res.text
    return res.json()["orders"][0]


def item_for(order: dict, set_code: str | None) -> dict:
    return next(i for i in order["items"] if i["set_code"] == set_code)


def catalog_id(db_pool, set_code: str) -> str:
    with db_pool.connection() as conn:
        row = conn.execute(
            "SELECT univ_kort_id FROM card_catalog WHERE set_code = %s ORDER BY univ_kort_id LIMIT 1",
            (set_code,),
        ).fetchone()
    assert row is not None, f"no {set_code} card seeded in card_catalog"
    return row["univ_kort_id"]


# ---------------------------------------------------------------------------
# Expanded catalog seed (D2, T076)
# ---------------------------------------------------------------------------


def test_catalog_seed_covers_multiple_sets_and_nine_basic_energy_cards(client, db_pool):
    with db_pool.connection() as conn:
        rows = conn.execute(
            "SELECT univ_kort_id, set_code, image_url FROM card_catalog"
        ).fetchall()
    energy = [r for r in rows if r["set_code"] == "ENERGY"]
    regular = [r for r in rows if r["set_code"] != "ENERGY"]
    assert len(energy) == 9
    assert 15 <= len(regular) <= 30
    assert {"sv3pt5", "sv7", "sv8", "sv6", "sv4pt5"} <= {r["set_code"] for r in regular}
    assert all(
        (r["image_url"] or "").startswith("https://images.pokemontcg.io/") for r in rows
    )


def test_schema_is_rerunnable_with_order_items(client, db_pool):
    db.run_schema(db_pool)
    db.run_schema(db_pool)
    with db_pool.connection() as conn:
        cols = {
            r["column_name"]
            for r in conn.execute(
                "SELECT column_name FROM information_schema.columns "
                "WHERE table_name = 'inventory_bags'"
            ).fetchall()
        }
    assert {"order_item_id", "set_code"} <= cols
    assert not {"placering", "box_id"} & cols  # FR-005 still holds


# ---------------------------------------------------------------------------
# order_items on import (FR-001)
# ---------------------------------------------------------------------------


def test_sync_stores_one_order_item_per_line_with_its_own_set(mixed_order):
    items = mixed_order["items"]
    assert len(items) == 3
    for item in items:
        assert ORDER_ITEM_REQUIRED <= set(item)
    assert [(i["product_title"], i["set_code"], i["pack_count"]) for i in items] == [
        ("Pokémon 151 Booster Pack", "sv3pt5", 2),
        ("Surging Sparks Booster Pack", "sv8", 1),
        ("Mystery Booster Pack", None, 1),
    ]
    assert mixed_order["pack_count"] == 4
    assert mixed_order["set_code"] is None  # mixed order: no order-level lock


def test_resync_does_not_duplicate_order_items(client, admin, mixed_order, db_pool):
    again = client.post(SYNC, headers=admin)
    assert again.status_code == 200
    assert again.json()["skipped_existing"] == 1
    assert again.json()["orders"][0]["items"] == mixed_order["items"]
    with db_pool.connection() as conn:
        assert conn.execute("SELECT count(*) AS n FROM order_items").fetchone()["n"] == 3


def test_get_and_list_orders_include_items(client, admin, mixed_order):
    one = client.get(f"{ORDERS}/{mixed_order['order_id']}", headers=admin).json()
    listed = client.get(ORDERS, headers=admin).json()
    assert one["items"] == mixed_order["items"]
    assert listed[0]["items"] == mixed_order["items"]


def test_webhook_import_stores_order_items(client, admin):
    body = {
        "id": 9101,
        "order_number": 3101,
        "created_at": "2026-12-03T19:00:00Z",
        "customer": {"first_name": "Anna", "last_name": "Jensen", "email": "anna@example.invalid"},
        "line_items": [
            {"title": "Twilight Masquerade Booster Pack", "quantity": 1},
            {"title": "Paldean Fates Booster Pack", "quantity": 2},
        ],
    }
    res = client.post(WEBHOOK, json=body, headers=admin)
    assert res.status_code == 200, res.text
    assert [(i["set_code"], i["pack_count"]) for i in res.json()["items"]] == [
        ("sv6", 1), ("sv4pt5", 2),
    ]


def test_legacy_order_without_items_returns_empty_list(client, admin, db_pool, customer_id):
    with db.transaction(db_pool) as conn:
        order_id = conn.execute(
            "INSERT INTO orders (shopify_order_id, shopify_order_number, user_id, pack_count, "
            "line_summary, set_code) VALUES (1, 1, %s, 1, '1x pack', 'sv3pt5') RETURNING order_id",
            (customer_id,),
        ).fetchone()["order_id"]
    res = client.get(f"{ORDERS}/{order_id}", headers=admin)
    assert res.status_code == 200
    assert res.json()["items"] == []


# ---------------------------------------------------------------------------
# Bags per order line / custom bags (US2, D1)
# ---------------------------------------------------------------------------


def test_bag_from_order_item_takes_the_line_set(client, admin, mixed_order):
    sv8 = item_for(mixed_order, "sv8")
    res = client.post(
        BAGS, json={"order_id": mixed_order["order_id"], "order_item_id": sv8["order_item_id"]},
        headers=admin,
    )
    assert res.status_code == 201, res.text
    bag = res.json()
    assert bag["order_item_id"] == sv8["order_item_id"]
    assert bag["set_code"] == "sv8"
    listed = client.get(BAGS, headers=admin).json()
    assert listed[0]["set_code"] == "sv8"
    assert listed[0]["order_item_id"] == sv8["order_item_id"]


def test_explicit_set_code_wins_over_order_item(client, admin, mixed_order):
    item = item_for(mixed_order, "sv3pt5")
    res = client.post(
        BAGS,
        json={"order_id": mixed_order["order_id"], "order_item_id": item["order_item_id"],
              "set_code": "sv6"},
        headers=admin,
    )
    assert res.status_code == 201
    assert res.json()["set_code"] == "sv6"


def test_custom_bag_without_item_has_no_set_and_extra_bags_are_allowed(client, admin, mixed_order):
    order_id = mixed_order["order_id"]
    created = [client.post(BAGS, json={"order_id": order_id}, headers=admin) for _ in range(5)]
    assert [r.status_code for r in created] == [201] * 5  # 5 > pack_count 4: still allowed
    assert all(r.json()["set_code"] is None and r.json()["order_item_id"] is None for r in created)
    order = client.get(f"{ORDERS}/{order_id}", headers=admin).json()
    assert len(order["bag_ids"]) == 5


@pytest.mark.parametrize("bad_item", ["other-order", "unknown"])
def test_order_item_from_another_order_is_rejected(client, admin, stub_order_source, bad_item):
    stub_order_source.orders = [
        incoming(),
        incoming(9002, 3002, lines=(("Stellar Crown Booster Pack", 1),),
                 email="anna@example.invalid", first="Anna", last="Jensen"),
    ]
    orders = client.post(SYNC, headers=admin).json()["orders"]
    other_item = orders[1]["items"][0]["order_item_id"]
    item_id = other_item if bad_item == "other-order" else other_item + 999
    res = client.post(
        BAGS, json={"order_id": orders[0]["order_id"], "order_item_id": item_id}, headers=admin
    )
    assert_error(res, 422)


@pytest.mark.parametrize("bad_set", ["", "   ", "x" * 33])
def test_blank_or_too_long_bag_set_code_is_rejected(client, admin, mixed_order, bad_set):
    res = client.post(
        BAGS, json={"order_id": mixed_order["order_id"], "set_code": bad_set}, headers=admin
    )
    assert_error(res, 422)


# ---------------------------------------------------------------------------
# Stream: per-bag set lock & Energy exemption (US3, FR-006, D2)
# ---------------------------------------------------------------------------


def _bag(client, admin, order, set_code_of_item):
    item = item_for(order, set_code_of_item)
    res = client.post(
        BAGS, json={"order_id": order["order_id"], "order_item_id": item["order_item_id"]},
        headers=admin,
    )
    assert res.status_code == 201, res.text
    return res.json()["inventar_id"]


def test_activating_a_bag_locks_the_stream_to_the_bag_set(client, admin, mixed_order, db_pool):
    bag_id = _bag(client, admin, mixed_order, "sv8")
    res = client.put(ACTIVE_BAG, json={"inventar_id": bag_id}, headers=admin)
    assert res.status_code == 200, res.text
    assert res.json()["active_set_code"] == "sv8"
    assert res.json()["active_bag"]["set_code"] == "sv8"

    ok = client.post(STREAM_CARDS, json={"univ_kort_id": catalog_id(db_pool, "sv8")}, headers=admin)
    assert ok.status_code == 201, ok.text
    wrong = client.post(
        STREAM_CARDS, json={"univ_kort_id": catalog_id(db_pool, "sv3pt5")}, headers=admin
    )
    assert_error(wrong, 409)


def test_custom_bag_on_mixed_order_activates_with_all_sets(client, admin, mixed_order):
    bag_id = client.post(BAGS, json={"order_id": mixed_order["order_id"]}, headers=admin).json()[
        "inventar_id"
    ]
    res = client.put(ACTIVE_BAG, json={"inventar_id": bag_id}, headers=admin)
    assert res.json()["active_set_code"] == "ALL"


def test_energy_cards_register_under_any_set_lock(client, admin, mixed_order, db_pool):
    bag_id = _bag(client, admin, mixed_order, "sv3pt5")
    assert client.put(ACTIVE_BAG, json={"inventar_id": bag_id}, headers=admin).status_code == 200
    energy = catalog_id(db_pool, "ENERGY")
    res = client.post(
        STREAM_CARDS, json={"univ_kort_id": energy, "enforce_set_lock": True}, headers=admin
    )
    assert res.status_code == 201, res.text
    assert res.json()["inventar_id"] == bag_id
    assert res.json()["card"]["set_code"] == "ENERGY"


def test_explicit_registration_uses_the_target_bag_set(client, admin, mixed_order, db_pool):
    sv8_bag = _bag(client, admin, mixed_order, "sv8")  # not the active stream bag
    url = f"{BAGS}/{sv8_bag}/cards"
    assert_error(
        client.post(url, json={"univ_kort_id": catalog_id(db_pool, "sv3pt5")}, headers=admin), 409
    )
    assert client.post(
        url, json={"univ_kort_id": catalog_id(db_pool, "sv8")}, headers=admin
    ).status_code == 201
    assert client.post(
        url, json={"univ_kort_id": catalog_id(db_pool, "ENERGY")}, headers=admin
    ).status_code == 201


# ---------------------------------------------------------------------------
# Original owner on bag lookup (US4)
# ---------------------------------------------------------------------------


def test_bag_detail_shows_original_owner_after_cards_change_hands(
    client, admin, mixed_order, db_pool, customer_factory
):
    bag_id = _bag(client, admin, mixed_order, "sv3pt5")
    newcomer = customer_factory("Bo B.", email="bo@example.invalid")
    card = client.post(
        f"{BAGS}/{bag_id}/cards", json={"univ_kort_id": catalog_id(db_pool, "sv3pt5")},
        headers=admin,
    ).json()
    with db.transaction(db_pool) as conn:
        conn.execute(
            "UPDATE card_items SET current_owner_id = %s WHERE unik_kort_id = %s",
            (newcomer, card["unik_kort_id"]),
        )

    detail = client.get(f"{BAGS}/{bag_id}", headers=admin)
    assert detail.status_code == 200
    body = detail.json()
    assert USER_SUMMARY_REQUIRED <= set(body["original_owner"])
    assert body["original_owner"]["user_id"] == mixed_order["customer"]["user_id"]
    assert body["original_owner"]["name"] == "Mads K."
    assert "password_hash" not in body["original_owner"]
    assert body["cards"][0]["owner"]["user_id"] == newcomer
    assert body["set_code"] == "sv3pt5"


# ---------------------------------------------------------------------------
# GET /api/v1/cards/{unik_kort_id}/history (US4)
# ---------------------------------------------------------------------------


@pytest.fixture
def traded_card(db_pool, clean_db, customer_factory) -> dict:
    """One card: INIT -> Mads, TRADE Mads -> Anna, DONATION Anna -> SYSTEM_DONATION."""
    mads = customer_factory("Mads K.", email="mads2@example.invalid")
    anna = customer_factory("Anna J.", email="anna2@example.invalid")
    start = NOW - timedelta(days=3)
    with db.transaction(db_pool) as conn:
        donation = conn.execute(
            "SELECT user_id FROM users WHERE role = 'SYSTEM_DONATION'"
        ).fetchone()["user_id"]
        order = conn.execute(
            "INSERT INTO orders (shopify_order_id, shopify_order_number, user_id, pack_count, "
            "line_summary) VALUES (77, 77, %s, 1, '1x pack') RETURNING order_id", (mads,),
        ).fetchone()["order_id"]
        bag = conn.execute(
            "INSERT INTO inventory_bags (original_order_id) VALUES (%s) RETURNING inventar_id",
            (order,),
        ).fetchone()["inventar_id"]
        uid = conn.execute(
            "INSERT INTO card_items (univ_kort_id, inventar_id, current_owner_id, is_hit) "
            "VALUES ('sv3pt5-199', %s, %s, TRUE) RETURNING unik_kort_id", (bag, donation),
        ).fetchone()["unik_kort_id"]
        # inserted out of order on purpose: the endpoint must sort oldest first
        events = [
            ("DONATION", anna, donation, "donation:1", start + timedelta(days=2)),
            ("INIT", None, mads, f"order:{order}", start),
            ("TRADE", mads, anna, "trade:abc", start + timedelta(days=1)),
        ]
        for kind, frm, to, ref, at in events:
            conn.execute(
                "INSERT INTO ownership_logs (unik_kort_id, from_user_id, to_user_id, type, "
                "reference_id, actor_user_id, created_at) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                (uid, frm, to, kind, ref, clean_db, at),
            )
    return {"id": str(uid), "bag": bag, "mads": mads, "anna": anna, "donation": donation}


def test_history_lists_every_ownership_event_oldest_first(client, admin, traded_card):
    res = client.get(HISTORY.format(unik_kort_id=traded_card["id"]), headers=admin)
    assert res.status_code == 200, res.text
    body = res.json()
    assert HISTORY_REQUIRED <= set(body)
    assert body["unik_kort_id"] == traded_card["id"]
    assert body["inventar_id"] == traded_card["bag"]
    assert body["current_owner"]["user_id"] == traded_card["donation"]
    assert body["card"]["univ_kort_id"] == "sv3pt5-199"

    events = body["events"]
    assert [e["type"] for e in events] == ["INIT", "TRADE", "DONATION"]
    for e in events:
        assert EVENT_REQUIRED <= set(e)
    assert events[0]["from_user"] is None
    assert events[0]["to_user"]["user_id"] == traded_card["mads"]
    assert events[1]["from_user"]["user_id"] == traded_card["mads"]
    assert events[1]["to_user"]["user_id"] == traded_card["anna"]
    assert events[1]["reference_id"] == "trade:abc"
    assert events[2]["to_user"]["role"] == "SYSTEM_DONATION"
    # sorted by time, not by insertion order (log_id)
    assert [e["created_at"] for e in events] == sorted(e["created_at"] for e in events)


def test_history_requires_admin(client, customer_token, auth_header, traded_card):
    url = HISTORY.format(unik_kort_id=traded_card["id"])
    assert_error(client.get(url), 401)
    assert_error(client.get(url, headers=auth_header(customer_token)), 403)


def test_history_unknown_or_malformed_card(client, admin):
    assert_error(
        client.get(HISTORY.format(unik_kort_id="00000000-0000-0000-0000-000000000000"), headers=admin),
        404,
    )
    assert_error(client.get(HISTORY.format(unik_kort_id="not-a-uuid"), headers=admin), 422)


# ---------------------------------------------------------------------------
# GET /api/v1/users (D4: searchable customer picker)
# ---------------------------------------------------------------------------


@pytest.fixture
def people(customer_factory) -> dict[str, int]:
    return {
        "mads": customer_factory("Mads K.", email="mads3@example.invalid", twitch_name="MadsLive"),
        "anna": customer_factory("Anna J.", email="anna3@example.invalid", twitch_name="AnnaDraws"),
        "bo": customer_factory("bo B.", email="bo3@example.invalid"),
    }


def test_users_lists_customers_sorted_by_name(client, admin, people):
    res = client.get(USERS, params={"role": "CUSTOMER"}, headers=admin)
    assert res.status_code == 200, res.text
    body = res.json()
    assert [u["user_id"] for u in body] == [people["anna"], people["bo"], people["mads"]]
    for u in body:
        assert USER_SUMMARY_REQUIRED <= set(u)
        assert "password_hash" not in u
        assert u["role"] == "CUSTOMER"


def test_users_without_role_lists_every_role(client, admin, people):
    roles = {u["role"] for u in client.get(USERS, headers=admin).json()}
    assert roles == {"CUSTOMER", "ADMIN", "SYSTEM_COMPANY", "SYSTEM_DONATION"}


@pytest.mark.parametrize(
    ("q", "expected"),
    [
        ("mad", ["mads"]),          # name, case-insensitive
        ("annadraws", ["anna"]),    # twitch name
        ("BO3@", ["bo"]),           # e-mail
        ("  anna  ", ["anna"]),     # trimmed
        ("%", []),                  # LIKE wildcards are literal
        ("_", []),
        ("zzz", []),
    ],
)
def test_users_search(client, admin, people, q, expected):
    res = client.get(USERS, params={"q": q, "role": "CUSTOMER"}, headers=admin)
    assert res.status_code == 200
    assert [u["user_id"] for u in res.json()] == [people[k] for k in expected]


def test_users_requires_admin(client, customer_token, auth_header, people):
    assert_error(client.get(USERS), 401)
    assert_error(client.get(USERS, headers=auth_header(customer_token)), 403)


def test_users_rejects_unknown_role(client, admin):
    assert_error(client.get(USERS, params={"role": "BOGUS"}, headers=admin), 422)
