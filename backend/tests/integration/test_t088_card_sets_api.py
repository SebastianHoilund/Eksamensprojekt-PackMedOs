"""T088 integration tests: persistent ``card_sets`` table, ``catalog_sync``
loader, ``GET /api/v1/catalog/sets``, and DB-driven order set inference (US1, US3).

Written test-first (Constitution Principle IX).
"""

from __future__ import annotations

from datetime import datetime, timezone

from vault.domain.models import IncomingLineItem, IncomingOrder
from vault.persistence import db
from vault.persistence.catalog_sync import load_bundled_sets

CATALOG_SETS = "/api/v1/catalog/sets"
SYNC = "/api/v1/orders/sync"
WEBHOOK = "/api/v1/webhooks/shopify/orders"

NOW = datetime(2026, 12, 7, 11, 0, tzinfo=timezone.utc)
CARD_SET_REQUIRED = {"set_code", "name", "series", "printed_total"}


def test_card_sets_table_seeded_idempotently_with_official_metadata(client, db_pool):
    db.run_schema(db_pool)
    with db.transaction(db_pool) as conn:
        loaded = load_bundled_sets(conn)
        assert loaded >= 5
        rows = conn.execute(
            "SELECT set_code, name, series, printed_total FROM card_sets ORDER BY set_code"
        ).fetchall()

    by_code = {r["set_code"]: r for r in rows}
    assert {"sv3pt5", "sv4pt5", "sv6", "sv7", "sv8"} <= set(by_code)
    assert "ENERGY" not in by_code
    assert by_code["sv3pt5"] == {
        "set_code": "sv3pt5",
        "name": "151",
        "series": "Scarlet & Violet",
        "printed_total": 165,
    }
    assert by_code["sv7"]["name"] == "Stellar Crown"
    assert by_code["sv7"]["printed_total"] == 142


def test_get_catalog_sets_enforces_admin_rbac_and_returns_persisted_sets(
    client, admin_token, customer_token, auth_header
):
    unauth = client.get(CATALOG_SETS)
    assert unauth.status_code == 401
    assert set(unauth.json()) == {"error"}

    forbidden = client.get(CATALOG_SETS, headers=auth_header(customer_token))
    assert forbidden.status_code == 403
    assert set(forbidden.json()) == {"error"}

    ok = client.get(CATALOG_SETS, headers=auth_header(admin_token))
    assert ok.status_code == 200, ok.text
    sets = ok.json()
    assert isinstance(sets, list) and len(sets) >= 5
    for entry in sets:
        assert CARD_SET_REQUIRED <= set(entry)
        assert isinstance(entry["printed_total"], int) and entry["printed_total"] >= 0

    codes = [s["set_code"] for s in sets]
    assert codes == sorted(codes)
    assert {"sv3pt5", "sv4pt5", "sv6", "sv7", "sv8"} <= set(codes)


def test_order_sync_and_webhook_infer_set_codes_from_persisted_card_sets(
    client, db_pool, admin_token, auth_header, stub_order_source
):
    headers = auth_header(admin_token)

    # 1. Before Evolutions (xy12) is in card_sets, an order for it has set_code = None.
    stub_order_source.orders = [
        IncomingOrder(
            shopify_order_id=9801,
            shopify_order_number=4801,
            created_at=NOW,
            first_name="Mads",
            last_name="Kristensen",
            email="mads@example.invalid",
            line_items=(IncomingLineItem("Evolutions Booster Pack", 2),),
        )
    ]
    before = client.post(SYNC, headers=headers)
    assert before.status_code == 200, before.text
    order_before = before.json()["orders"][0]
    assert order_before["set_code"] is None
    assert order_before["items"][0]["set_code"] is None

    # 2. Insert Evolutions into card_sets -> subsequent sync & webhook infer xy12!
    with db.transaction(db_pool) as conn:
        conn.execute(
            "INSERT INTO card_sets (set_code, name, series, printed_total) "
            "VALUES ('xy12', 'Evolutions', 'XY', 108)"
        )

    listed = client.get(CATALOG_SETS, headers=headers).json()
    assert any(s["set_code"] == "xy12" and s["name"] == "Evolutions" for s in listed)

    webhook_res = client.post(
        WEBHOOK,
        headers=headers,
        json={
            "id": 9802,
            "order_number": 4802,
            "created_at": "2026-12-07T11:05:00Z",
            "customer": {
                "first_name": "Anna",
                "last_name": "Jensen",
                "email": "anna@example.invalid",
            },
            "line_items": [{"title": "Evolutions Booster Pack", "quantity": 3}],
        },
    )
    assert webhook_res.status_code == 200, webhook_res.text
    body = webhook_res.json()
    assert body["set_code"] == "xy12"
    assert body["items"][0]["set_code"] == "xy12"

    # 3. Deleting a seeded set from card_sets stops inferring it on new orders.
    with db.transaction(db_pool) as conn:
        conn.execute("DELETE FROM card_sets WHERE set_code = 'sv4pt5'")

    removed_res = client.post(
        WEBHOOK,
        headers=headers,
        json={
            "id": 9803,
            "order_number": 4803,
            "created_at": "2026-12-07T11:10:00Z",
            "customer": {
                "first_name": "Anna",
                "last_name": "Jensen",
                "email": "anna@example.invalid",
            },
            "line_items": [{"title": "Paldean Fates Booster Pack", "quantity": 1}],
        },
    )
    assert removed_res.status_code == 200, removed_res.text
    assert removed_res.json()["set_code"] is None
    assert removed_res.json()["items"][0]["set_code"] is None
