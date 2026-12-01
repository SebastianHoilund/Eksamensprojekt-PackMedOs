"""US1 integration tests: order import API (FR-001, FR-002, FR-006, NFR-08).

Written test-first from contracts/swagger.json and external-integrations.md §1.
Expected red state until T028/T029: every endpoint returns 404 (not mounted yet).
The order source is the ``stub_order_source`` fixture, so no network is used;
the database is the real PostgreSQL test database.
"""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from vault.domain.models import IncomingLineItem, IncomingOrder
from vault.persistence import db

SYNC = "/api/v1/orders/sync"
WEBHOOK = "/api/v1/webhooks/shopify/orders"
ORDERS = "/api/v1/orders"
NOW = datetime(2026, 11, 30, 19, 0, tzinfo=timezone.utc)

ORDER_RESPONSE_REQUIRED = {
    "order_id", "shopify_order_id", "shopify_order_number", "pack_count",
    "line_summary", "created_at", "customer",
}
USER_SUMMARY_REQUIRED = {"user_id", "name", "email", "store_credit", "role"}


def incoming(shopify_id=5001, number=1001, *, first="Mads", last="Kristensen",
             email="mads@example.invalid", twitch="MadsTCG",
             lines=(("Pokémon 151 Booster Pack", 3),)) -> IncomingOrder:
    return IncomingOrder(
        shopify_order_id=shopify_id, shopify_order_number=number, created_at=NOW,
        first_name=first, last_name=last, email=email, twitch_name=twitch,
        line_items=tuple(IncomingLineItem(t, q) for t, q in lines),
    )


def payload(shopify_id=7001, number=2001, *, first="Mads", last="Kristensen",
            email="mads@example.invalid", twitch="MadsTCG",
            lines=(("Pokémon 151 Booster Pack", 3),)) -> dict:
    """A body shaped like the swagger ``ShopifyOrderPayload``."""
    body = {
        "id": shopify_id,
        "order_number": number,
        "created_at": "2026-11-30T19:00:00Z",
        "customer": {"first_name": first, "last_name": last, "email": email},
        "line_items": [{"title": t, "quantity": q} for t, q in lines],
    }
    if twitch:
        body["note_attributes"] = [{"name": "twitch_name", "value": twitch}]
    return body


@pytest.fixture
def two_orders(stub_order_source):
    stub_order_source.orders = [
        incoming(5001, 1001),
        incoming(5002, 1002, first="Anna", last="Jensen", email="anna@example.invalid",
                 twitch=None, lines=(("Stellar Crown Booster Pack", 2),)),
    ]
    return stub_order_source


def count(db_pool, table: str) -> int:
    with db_pool.connection() as conn:
        return conn.execute(f"SELECT count(*) AS n FROM {table}").fetchone()["n"]  # noqa: S608 (fixed names)


def assert_order_response_shape(body: dict) -> None:
    assert ORDER_RESPONSE_REQUIRED <= set(body), f"missing: {ORDER_RESPONSE_REQUIRED - set(body)}"
    assert USER_SUMMARY_REQUIRED <= set(body["customer"])
    assert "password_hash" not in body["customer"]


# ---------------------------------------------------------------------------
# Access control (fail-closed)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("method", "url"),
    [("post", SYNC), ("post", WEBHOOK), ("get", ORDERS), ("get", f"{ORDERS}/1")],
)
class TestAccess:
    def _call(self, client, method, url, headers=None):
        kwargs = {"headers": headers or {}}
        if method == "post":
            kwargs["json"] = payload()
        return getattr(client, method)(url, **kwargs)

    def test_no_token_is_401(self, client, method, url):
        assert self._call(client, method, url).status_code == 401

    def test_customer_token_is_403(self, client, customer_token, auth_header, method, url):
        assert self._call(client, method, url, auth_header(customer_token)).status_code == 403


# ---------------------------------------------------------------------------
# POST /api/v1/orders/sync
# ---------------------------------------------------------------------------


def test_sync_imports_orders(client, two_orders, admin_token, auth_header, db_pool):
    response = client.post(SYNC, headers=auth_header(admin_token))
    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["synced_orders"], body["skipped_existing"]) == (2, 0)
    assert len(body["orders"]) == 2
    for order in body["orders"]:
        assert_order_response_shape(order)
    assert count(db_pool, "orders") == 2


def test_sync_twice_creates_no_duplicates(client, two_orders, admin_token, auth_header, db_pool):
    client.post(SYNC, headers=auth_header(admin_token))
    again = client.post(SYNC, headers=auth_header(admin_token))
    assert again.status_code == 200
    assert (again.json()["synced_orders"], again.json()["skipped_existing"]) == (0, 2)
    assert count(db_pool, "orders") == 2
    assert count(db_pool, "users WHERE role = 'CUSTOMER'") == 2


def test_sync_gdpr_minimises_customer_names(client, two_orders, admin_token, auth_header, db_pool):
    body = client.post(SYNC, headers=auth_header(admin_token)).json()
    names = {o["customer"]["name"] for o in body["orders"]}
    assert names == {"Mads K.", "Anna J."}
    assert "Kristensen" not in str(body) and "Jensen" not in str(body)
    with db_pool.connection() as conn:
        stored = conn.execute("SELECT name, email, twitch_name FROM users WHERE role='CUSTOMER'").fetchall()
    assert all("Kristensen" not in str(r) and "Jensen" not in str(r) for r in stored)
    assert {r["twitch_name"] for r in stored} == {"MadsTCG", None}


def test_sync_persists_set_code_pack_count_and_summary(client, two_orders, admin_token, auth_header, db_pool):
    client.post(SYNC, headers=auth_header(admin_token))
    with db_pool.connection() as conn:
        rows = {r["shopify_order_number"]: r for r in conn.execute("SELECT * FROM orders").fetchall()}
    assert rows[1001]["set_code"] == "sv3pt5" and rows[1001]["pack_count"] == 3
    assert rows[1001]["line_summary"] == "3x Pokémon 151 Booster Pack"
    assert rows[1002]["set_code"] == "sv7" and rows[1002]["pack_count"] == 2


def test_sync_mixed_set_order_has_null_set_code(client, stub_order_source, admin_token, auth_header):
    stub_order_source.orders = [incoming(lines=(("Pokémon 151 Booster Pack", 1), ("Stellar Crown Booster Pack", 1)))]
    order = client.post(SYNC, headers=auth_header(admin_token)).json()["orders"][0]
    assert order["set_code"] is None and order["pack_count"] == 2


def test_sync_picks_up_only_new_orders_later(client, two_orders, admin_token, auth_header, db_pool):
    client.post(SYNC, headers=auth_header(admin_token))
    two_orders.orders.append(incoming(5003, 1003, first="Bo", last="Hansen", email="bo@example.invalid", twitch=None))
    body = client.post(SYNC, headers=auth_header(admin_token)).json()
    assert (body["synced_orders"], body["skipped_existing"]) == (1, 2)
    assert count(db_pool, "orders") == 3


def test_sync_upstream_outage_is_502_and_database_untouched(client, two_orders, admin_token, auth_header, db_pool):
    two_orders.fail = True
    response = client.post(SYNC, headers=auth_header(admin_token))
    assert response.status_code == 502
    error = response.json()["error"]
    assert error["code"] and error["message"]
    assert count(db_pool, "orders") == 0
    assert count(db_pool, "users WHERE role = 'CUSTOMER'") == 0


def test_sync_recovers_after_outage(client, two_orders, admin_token, auth_header):
    two_orders.fail = True
    assert client.post(SYNC, headers=auth_header(admin_token)).status_code == 502
    two_orders.fail = False
    assert client.post(SYNC, headers=auth_header(admin_token)).json()["synced_orders"] == 2


def test_returning_customer_is_reused_across_orders(client, stub_order_source, admin_token, auth_header, db_pool):
    stub_order_source.orders = [incoming(5001, 1001), incoming(5002, 1002)]  # same e-mail
    body = client.post(SYNC, headers=auth_header(admin_token)).json()
    assert body["synced_orders"] == 2
    assert count(db_pool, "users WHERE role = 'CUSTOMER'") == 1
    assert body["orders"][0]["customer"]["user_id"] == body["orders"][1]["customer"]["user_id"]


# ---------------------------------------------------------------------------
# POST /api/v1/webhooks/shopify/orders
# ---------------------------------------------------------------------------


def test_webhook_imports_one_order(client, admin_token, auth_header, db_pool):
    response = client.post(WEBHOOK, json=payload(), headers=auth_header(admin_token))
    assert response.status_code == 200, response.text
    body = response.json()
    assert_order_response_shape(body)
    assert body["shopify_order_id"] == 7001 and body["shopify_order_number"] == 2001
    assert body["customer"]["name"] == "Mads K." and body["customer"]["twitch_name"] == "MadsTCG"
    assert body["set_code"] == "sv3pt5" and body["pack_count"] == 3
    assert count(db_pool, "orders") == 1


def test_webhook_is_idempotent(client, admin_token, auth_header, db_pool):
    first = client.post(WEBHOOK, json=payload(), headers=auth_header(admin_token)).json()
    again = client.post(WEBHOOK, json=payload(), headers=auth_header(admin_token))
    assert again.status_code == 200
    assert again.json()["order_id"] == first["order_id"]
    assert count(db_pool, "orders") == 1 and count(db_pool, "users WHERE role = 'CUSTOMER'") == 1


def test_webhook_after_sync_does_not_duplicate(client, two_orders, admin_token, auth_header, db_pool):
    client.post(SYNC, headers=auth_header(admin_token))
    response = client.post(WEBHOOK, json=payload(5001, 1001), headers=auth_header(admin_token))
    assert response.status_code == 200
    assert count(db_pool, "orders") == 2


@pytest.mark.parametrize(
    "mutate",
    [
        lambda p: p.pop("customer"),
        lambda p: p.pop("line_items"),
        lambda p: p.pop("id"),
        lambda p: p.update(id="not-a-number"),
        lambda p: p.update(created_at="yesterday"),
        lambda p: p["customer"].pop("email"),
        lambda p: p["line_items"][0].pop("quantity"),
    ],
)
def test_webhook_rejects_malformed_payloads_with_422(client, admin_token, auth_header, db_pool, mutate):
    body = payload()
    mutate(body)
    response = client.post(WEBHOOK, json=body, headers=auth_header(admin_token))
    assert response.status_code == 422
    assert response.json()["error"]["code"]
    assert count(db_pool, "orders") == 0


def test_webhook_without_twitch_name_is_fine(client, admin_token, auth_header):
    response = client.post(WEBHOOK, json=payload(twitch=None), headers=auth_header(admin_token))
    assert response.status_code == 200 and response.json()["customer"]["twitch_name"] is None


# ---------------------------------------------------------------------------
# GET /api/v1/orders and /api/v1/orders/{order_id}
# ---------------------------------------------------------------------------


def test_list_orders_empty(client, admin_token, auth_header):
    response = client.get(ORDERS, headers=auth_header(admin_token))
    assert response.status_code == 200 and response.json() == []


def test_list_orders_returns_imported_orders(client, two_orders, admin_token, auth_header):
    client.post(SYNC, headers=auth_header(admin_token))
    response = client.get(ORDERS, headers=auth_header(admin_token))
    assert response.status_code == 200
    orders = response.json()
    assert {o["shopify_order_number"] for o in orders} == {1001, 1002}
    for order in orders:
        assert_order_response_shape(order)


def test_get_order_by_id_includes_created_bag_ids(client, two_orders, admin_token, auth_header, db_pool):
    synced = client.post(SYNC, headers=auth_header(admin_token)).json()["orders"]
    target = next(o for o in synced if o["shopify_order_number"] == 1001)
    with db.transaction(db_pool) as conn:
        for _ in range(2):
            conn.execute("INSERT INTO inventory_bags (original_order_id) VALUES (%s)", (target["order_id"],))

    response = client.get(f"{ORDERS}/{target['order_id']}", headers=auth_header(admin_token))
    assert response.status_code == 200
    body = response.json()
    assert_order_response_shape(body)
    assert body["order_id"] == target["order_id"]
    assert len(body["bag_ids"]) == 2 and body["bag_ids"] == sorted(body["bag_ids"])
    assert body["customer"]["name"] == "Mads K."


def test_get_order_without_bags_has_empty_bag_ids(client, two_orders, admin_token, auth_header):
    order = client.post(SYNC, headers=auth_header(admin_token)).json()["orders"][0]
    body = client.get(f"{ORDERS}/{order['order_id']}", headers=auth_header(admin_token)).json()
    assert body["bag_ids"] == []


def test_get_unknown_order_is_404(client, two_orders, admin_token, auth_header):
    # Prove the route exists (known id -> 200) so a missing route can't pass as "404".
    synced = client.post(SYNC, headers=auth_header(admin_token)).json()["orders"]
    known = client.get(f"{ORDERS}/{synced[0]['order_id']}", headers=auth_header(admin_token))
    assert known.status_code == 200

    response = client.get(f"{ORDERS}/999999", headers=auth_header(admin_token))
    assert response.status_code == 404 and response.json()["error"]["code"]


def test_get_order_with_non_numeric_id_is_422(client, admin_token, auth_header):
    assert client.get(f"{ORDERS}/abc", headers=auth_header(admin_token)).status_code == 422
