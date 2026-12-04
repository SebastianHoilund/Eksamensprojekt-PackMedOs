"""US2 integration tests: inventory bags and Zebra QR labels (FR-003, FR-004, FR-006).

Written test-first from spec.md (US2), contracts/swagger.json and research.md R7.
Expected red state until T032–T034: the bag endpoints return 404 (not mounted).

Behaviour pinned down here:
  * ``POST /bags`` -> 201 ``BagSummary`` (status ``ACTIVE``, ``label_url``
    ``/api/v1/bags/{id}/label``); an unknown order is a 404 that must NOT use up
    an InventarID (existence is checked before inserting).
  * InventarIDs are strictly consecutive, also under concurrent requests.
  * ``GET /bags?status=ACTIVE|EMPTY`` filters; the list is ordered by InventarID.
  * ``GET /bags/{id}/label`` -> 200 JSON with ``dimensions_mm`` 50.8 x 38.1 and an
    inline SVG QR code (valid XML, no scripts) that differs per bag.
  * No ``placering`` / ``box_id`` anywhere: not in the table, not in any response.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from vault.persistence import db

BAGS = "/api/v1/bags"
ORDERS = "/api/v1/orders"
FORBIDDEN_FIELDS = {"placering", "box_id", "boks", "location"}
BAG_SUMMARY_REQUIRED = {
    "inventar_id", "original_order_id", "shopify_order_number",
    "status", "created_at", "label_url",
}


# ---------------------------------------------------------------------------
# Fixtures & helpers
# ---------------------------------------------------------------------------


@pytest.fixture
def order_factory(db_pool, customer_id):
    """Insert an order directly and return ``(order_id, shopify_order_number)``."""
    counter = {"n": 0}

    def make(set_code: str | None = None) -> tuple[int, int]:
        counter["n"] += 1
        number = 1000 + counter["n"]
        with db.transaction(db_pool) as conn:
            order_id = conn.execute(
                "INSERT INTO orders (shopify_order_id, shopify_order_number, user_id, "
                "pack_count, line_summary, set_code) VALUES (%s, %s, %s, 3, "
                "'3x Pokémon 151 Booster Pack', %s) RETURNING order_id",
                (900000 + counter["n"], number, customer_id, set_code),
            ).fetchone()["order_id"]
        return order_id, number

    return make


@pytest.fixture
def order(order_factory):
    return order_factory("sv3pt5")


@pytest.fixture
def headers(admin_token, auth_header):
    return auth_header(admin_token)


def create_bag(client: TestClient, order_id: int, headers: dict):
    return client.post(BAGS, json={"order_id": order_id}, headers=headers)


def set_status(db_pool, inventar_id: int, status: str) -> None:
    with db.transaction(db_pool) as conn:
        conn.execute("UPDATE inventory_bags SET status = %s WHERE inventar_id = %s", (status, inventar_id))


def all_keys(value) -> set[str]:
    """Every dict key anywhere in a JSON value."""
    if isinstance(value, dict):
        return set(value) | {k for v in value.values() for k in all_keys(v)}
    if isinstance(value, list):
        return {k for v in value for k in all_keys(v)}
    return set()


# ---------------------------------------------------------------------------
# Access control (fail-closed)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("method", "url"),
    [("post", BAGS), ("get", BAGS), ("get", f"{BAGS}/1/label")],
)
class TestAccess:
    def _call(self, client, method, url, headers=None):
        kwargs = {"headers": headers or {}}
        if method == "post":
            kwargs["json"] = {"order_id": 1}
        return getattr(client, method)(url, **kwargs)

    def test_no_token_is_401(self, client, method, url):
        assert self._call(client, method, url).status_code == 401

    def test_customer_token_is_403(self, client, customer_token, auth_header, method, url):
        assert self._call(client, method, url, auth_header(customer_token)).status_code == 403


# ---------------------------------------------------------------------------
# POST /api/v1/bags
# ---------------------------------------------------------------------------


def test_create_bag_returns_active_bag_summary(client, order, headers):
    order_id, number = order
    response = create_bag(client, order_id, headers)
    assert response.status_code == 201, response.text
    bag = response.json()
    assert BAG_SUMMARY_REQUIRED <= set(bag), f"missing: {BAG_SUMMARY_REQUIRED - set(bag)}"
    assert bag["status"] == "ACTIVE"
    assert bag["original_order_id"] == order_id
    assert bag["shopify_order_number"] == number
    assert bag["order_set_code"] == "sv3pt5"
    assert bag["label_url"] == f"/api/v1/bags/{bag['inventar_id']}/label"
    assert isinstance(bag["inventar_id"], int) and bag["inventar_id"] > 0


def test_bag_of_order_without_set_has_null_order_set_code(client, order_factory, headers):
    order_id, _ = order_factory(None)
    assert create_bag(client, order_id, headers).json()["order_set_code"] is None


def test_inventar_ids_are_strictly_consecutive(client, order, headers):
    ids = [create_bag(client, order[0], headers).json()["inventar_id"] for _ in range(4)]
    assert ids == list(range(ids[0], ids[0] + 4))


def test_several_bags_on_one_order_and_across_orders(client, order_factory, headers):
    first, second = order_factory("sv3pt5"), order_factory("sv7")
    bags = [create_bag(client, oid, headers).json() for oid in (first[0], first[0], second[0])]
    assert [b["original_order_id"] for b in bags] == [first[0], first[0], second[0]]
    assert [b["shopify_order_number"] for b in bags] == [first[1], first[1], second[1]]
    ids = [b["inventar_id"] for b in bags]
    assert ids == list(range(ids[0], ids[0] + 3))


def test_unknown_order_is_404_and_does_not_consume_an_inventar_id(client, order, headers):
    first = create_bag(client, order[0], headers).json()["inventar_id"]
    missing = create_bag(client, 999999, headers)
    assert missing.status_code == 404
    assert missing.json()["error"]["code"]
    second = create_bag(client, order[0], headers).json()["inventar_id"]
    assert second == first + 1, "a rejected request must not leave a gap in the InventarIDs"


@pytest.mark.parametrize("body", [{}, {"order_id": "abc"}, {"order_id": None}, {"order_id": 1.5}, {"wrong": 1}])
def test_malformed_body_is_422(client, headers, body):
    response = client.post(BAGS, json=body, headers=headers)
    assert response.status_code == 422
    assert response.json()["error"]["code"]


def test_new_bag_is_listed_on_its_order(client, order, headers):
    bag = create_bag(client, order[0], headers).json()
    detail = client.get(f"{ORDERS}/{order[0]}", headers=headers).json()
    assert detail["bag_ids"] == [bag["inventar_id"]]


def test_concurrent_creation_gives_unique_consecutive_ids(app, order, admin_token, auth_header):
    def one(_):
        with TestClient(app) as c:
            return create_bag(c, order[0], auth_header(admin_token))

    with ThreadPoolExecutor(max_workers=8) as pool:
        responses = list(pool.map(one, range(8)))
    assert [r.status_code for r in responses] == [201] * 8
    ids = sorted(r.json()["inventar_id"] for r in responses)
    assert ids == list(range(ids[0], ids[0] + 8))


def test_creating_a_bag_does_not_change_the_order(client, order, headers, db_pool):
    with db_pool.connection() as conn:
        before = conn.execute("SELECT * FROM orders WHERE order_id = %s", (order[0],)).fetchone()
    assert create_bag(client, order[0], headers).status_code == 201
    with db_pool.connection() as conn:
        assert conn.execute("SELECT * FROM orders WHERE order_id = %s", (order[0],)).fetchone() == before


# ---------------------------------------------------------------------------
# GET /api/v1/bags
# ---------------------------------------------------------------------------


def test_list_bags_empty(client, headers):
    response = client.get(BAGS, headers=headers)
    assert response.status_code == 200 and response.json() == []


def test_list_bags_returns_summaries_ordered_by_inventar_id(client, order, headers):
    created = [create_bag(client, order[0], headers).json() for _ in range(3)]
    listed = client.get(BAGS, headers=headers).json()
    assert [b["inventar_id"] for b in listed] == [b["inventar_id"] for b in created]
    for bag in listed:
        assert BAG_SUMMARY_REQUIRED <= set(bag)


def test_status_filter(client, order, headers, db_pool):
    ids = [create_bag(client, order[0], headers).json()["inventar_id"] for _ in range(3)]
    set_status(db_pool, ids[1], "EMPTY")

    active = client.get(BAGS, params={"status": "ACTIVE"}, headers=headers).json()
    empty = client.get(BAGS, params={"status": "EMPTY"}, headers=headers).json()
    everything = client.get(BAGS, headers=headers).json()

    assert [b["inventar_id"] for b in active] == [ids[0], ids[2]]
    assert [b["inventar_id"] for b in empty] == [ids[1]]
    assert empty[0]["status"] == "EMPTY"
    assert len(everything) == 3


@pytest.mark.parametrize("status", ["active", "DONE", ""])
def test_invalid_status_filter_is_422(client, headers, status):
    assert client.get(BAGS, params={"status": status}, headers=headers).status_code == 422


# ---------------------------------------------------------------------------
# GET /api/v1/bags/{inventar_id}/label
# ---------------------------------------------------------------------------


def label_of(client, inventar_id, headers):
    return client.get(f"{BAGS}/{inventar_id}/label", headers=headers)


def test_label_has_contract_fields_and_zebra_dimensions(client, order, headers):
    bag = create_bag(client, order[0], headers).json()
    response = label_of(client, bag["inventar_id"], headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["inventar_id"] == bag["inventar_id"]
    assert body["original_order_id"] == order[0]
    assert body["shopify_order_number"] == order[1]
    assert body["dimensions_mm"] == {"width": 50.8, "height": 38.1}
    assert isinstance(body["qr_svg"], str) and body["qr_svg"].strip()


def test_label_qr_is_valid_inline_svg_without_active_content(client, order, headers):
    bag = create_bag(client, order[0], headers).json()
    svg = label_of(client, bag["inventar_id"], headers).json()["qr_svg"]
    root = ET.fromstring(svg)  # raises if not well-formed XML
    assert root.tag.endswith("}svg") or root.tag == "svg"
    lowered = svg.lower()
    for forbidden in ("<script", "onload", "onerror", "javascript:", "<foreignobject", "<!entity"):
        assert forbidden not in lowered
    assert re.search(r"<path\b|<rect\b", svg), "the QR modules must actually be drawn"


def test_label_qr_svg_has_standalone_namespace_and_dimensions_for_img_data_uri(client, order, headers):
    bag = create_bag(client, order[0], headers).json()
    svg = label_of(client, bag["inventar_id"], headers).json()["qr_svg"]
    assert 'xmlns="http://www.w3.org/2000/svg"' in svg
    assert "viewBox=" in svg
    assert "width=" in svg and "height=" in svg


def test_label_qr_differs_per_bag_and_is_stable_per_bag(client, order, headers):
    a = create_bag(client, order[0], headers).json()["inventar_id"]
    b = create_bag(client, order[0], headers).json()["inventar_id"]
    svg_a1 = label_of(client, a, headers).json()["qr_svg"]
    svg_a2 = label_of(client, a, headers).json()["qr_svg"]
    svg_b = label_of(client, b, headers).json()["qr_svg"]
    assert svg_a1 == svg_a2
    assert svg_a1 != svg_b


def test_label_still_available_for_empty_bag(client, order, headers, db_pool):
    bag = create_bag(client, order[0], headers).json()["inventar_id"]
    set_status(db_pool, bag, "EMPTY")
    assert label_of(client, bag, headers).status_code == 200


def test_label_for_unknown_bag_is_404(client, order, headers):
    # prove the route exists first, so a missing route cannot pass as "404"
    bag = create_bag(client, order[0], headers).json()["inventar_id"]
    assert label_of(client, bag, headers).status_code == 200
    response = label_of(client, bag + 1000, headers)
    assert response.status_code == 404 and response.json()["error"]["code"]


def test_label_with_non_numeric_id_is_422(client, headers):
    assert client.get(f"{BAGS}/abc/label", headers=headers).status_code == 422


# ---------------------------------------------------------------------------
# Implicit placement: no physical-location fields (US2 scenario, FR-006)
# ---------------------------------------------------------------------------


def test_inventory_bags_table_has_no_location_columns(db_pool):
    with db_pool.connection() as conn:
        columns = {
            r["column_name"]
            for r in conn.execute(
                "SELECT column_name FROM information_schema.columns "
                "WHERE table_schema = 'public' AND table_name = 'inventory_bags'"
            ).fetchall()
        }
    # Phase 13 (human-approved per Principle IX): order line + per-bag set marker, still no location
    assert columns == {
        "inventar_id", "original_order_id", "status", "created_at", "order_item_id", "set_code",
    }
    assert not (FORBIDDEN_FIELDS & columns)


def test_no_api_response_exposes_location_fields(client, order, headers):
    bag = create_bag(client, order[0], headers).json()
    payloads = [
        bag,
        client.get(BAGS, headers=headers).json(),
        label_of(client, bag["inventar_id"], headers).json(),
        client.get(f"{ORDERS}/{order[0]}", headers=headers).json(),
    ]
    for payload in payloads:
        assert not (FORBIDDEN_FIELDS & {k.lower() for k in all_keys(payload)})


def test_request_with_a_location_field_is_rejected_not_stored(client, order, headers):
    response = client.post(BAGS, json={"order_id": order[0], "box_id": 7}, headers=headers)
    assert response.status_code == 422
