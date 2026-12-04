"""US3 integration tests: live stream state, set-lock enforcement, catalog lookup,
manual fallback, pricing-outage resilience, and FR-010 card correction
(FR-006, FR-007, FR-008, FR-009, FR-010, SC-001, SC-003, SC-005, SC-009).

Written test-first from spec.md (US3 scenarios 1–7), data-model.md (§3, §5),
research.md (R4, R8), and contracts/swagger.json.
Expected red state until T038–T043: the 8 stream/card/catalog endpoints are not
mounted yet and return 404.

Endpoints covered (all guarded by ADMIN RBAC -> 401 unauthenticated, 403 CUSTOMER):
  1. ``GET    /api/v1/stream/state``              -> 200 ``StreamStateResponse``
  2. ``PUT    /api/v1/stream/active-bag``         -> 200 / 404 / 409 / 422
  3. ``DELETE /api/v1/stream/active-bag``         -> 200 ``{"closed_inventar_id": int | None}``
  4. ``PUT    /api/v1/stream/active-set``         -> 200 / 422
  5. ``POST   /api/v1/stream/cards``              -> 201 / 404 / 409 / 422
  6. ``POST   /api/v1/bags/{inventar_id}/cards``  -> 201 / 404 / 409 / 422
  7. ``GET    /api/v1/catalog/cards``             -> 200 ``list[CardCatalogItem]``
  8. ``PATCH  /api/v1/cards/{unik_kort_id}``      -> 200 / 404 / 409 / 422

Key pricing-fallback invariant (research.md R4, quickstart.md §4.4):
  * When ``CardPricingPort.fetch_price_dkk`` returns ``None`` (e.g. offline/rate-limited
    adapter or unconfigured stub) OR raises ``UpstreamUnavailableError``, registration
    still succeeds and any existing ``card_catalog.cached_price`` (including seeded
    prices) is preserved rather than overwritten with ``NULL``.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID, uuid4

import pytest

from vault.persistence import db

STREAM_STATE = "/api/v1/stream/state"
ACTIVE_BAG = "/api/v1/stream/active-bag"
ACTIVE_SET = "/api/v1/stream/active-set"
STREAM_CARDS = "/api/v1/stream/cards"
BAGS = "/api/v1/bags"
CARDS = "/api/v1/cards"
CATALOG_CARDS = "/api/v1/catalog/cards"

STREAM_STATE_REQUIRED = {"active_bag_id", "active_set_code"}
BAG_DETAIL_REQUIRED = {
    "inventar_id",
    "original_order_id",
    "shopify_order_number",
    "status",
    "created_at",
    "cards",
}
REGISTERED_CARD_REQUIRED = {
    "unik_kort_id",
    "inventar_id",
    "univ_kort_id",
    "current_owner_id",
    "status",
    "is_hit",
    "card",
}
CATALOG_ITEM_REQUIRED = {"univ_kort_id", "name", "set_code", "card_number", "variant"}
FORBIDDEN_PRICE_COLUMNS_ON_ITEMS = {"cached_price", "price", "market_price", "price_dkk"}


# ---------------------------------------------------------------------------
# Fixtures & DB helpers
# ---------------------------------------------------------------------------


@pytest.fixture
def headers(admin_token, auth_header) -> dict[str, str]:
    return auth_header(admin_token)


@pytest.fixture
def order_factory(db_pool, customer_id):
    """Insert a synthetic order and return ``(order_id, shopify_order_number)``."""
    counter = {"n": 0}

    def make(set_code: str | None = "sv3pt5", *, owner_id: int | None = None) -> tuple[int, int]:
        counter["n"] += 1
        number = 2000 + counter["n"]
        with db.transaction(db_pool) as conn:
            order_id = conn.execute(
                "INSERT INTO orders (shopify_order_id, shopify_order_number, user_id, "
                "pack_count, line_summary, set_code) VALUES (%s, %s, %s, 3, "
                "'3x Booster Pack', %s) RETURNING order_id",
                (800000 + counter["n"], number, owner_id or customer_id, set_code),
            ).fetchone()["order_id"]
        return order_id, number

    return make


@pytest.fixture
def bag_factory(client, headers, order_factory):
    """Create an ACTIVE bag via ``POST /api/v1/bags`` and return its ``inventar_id``."""

    def make(set_code: str | None = "sv3pt5", *, order_id: int | None = None) -> int:
        oid = order_id if order_id is not None else order_factory(set_code)[0]
        res = client.post(BAGS, json={"order_id": oid}, headers=headers)
        assert res.status_code == 201, res.text
        return res.json()["inventar_id"]

    return make


def _assert_error(response, status: int) -> dict:
    assert response.status_code == status, response.text
    body = response.json()
    assert set(body) == {"error"}
    assert body["error"]["code"] and body["error"]["message"]
    return body["error"]


def _assert_registered_card_shape(body: dict) -> None:
    assert REGISTERED_CARD_REQUIRED <= set(body), (
        f"missing keys: {REGISTERED_CARD_REQUIRED - set(body)}"
    )
    UUID(body["unik_kort_id"])  # valid UUID string
    assert CATALOG_ITEM_REQUIRED <= set(body["card"])


def _set_bag_status(db_pool, inventar_id: int, status: str) -> None:
    with db.transaction(db_pool) as conn:
        conn.execute(
            "UPDATE inventory_bags SET status = %s WHERE inventar_id = %s",
            (status, inventar_id),
        )


def _set_card_status(db_pool, unik_kort_id: str, status: str) -> None:
    with db.transaction(db_pool) as conn:
        conn.execute(
            "UPDATE card_items SET status = %s WHERE unik_kort_id = %s",
            (status, unik_kort_id),
        )


def _logs_for_card(db_pool, unik_kort_id: str) -> list[dict]:
    with db_pool.connection() as conn:
        return conn.execute(
            "SELECT * FROM ownership_logs WHERE unik_kort_id = %s ORDER BY log_id",
            (unik_kort_id,),
        ).fetchall()


def _count_rows(db_pool, table: str) -> int:
    with db_pool.connection() as conn:
        return conn.execute(f"SELECT count(*) AS n FROM {table}").fetchone()["n"]  # noqa: S608


# ---------------------------------------------------------------------------
# Fail-closed RBAC across all 8 US3 endpoints (401 & 403)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("method", "url", "body"),
    [
        ("get", STREAM_STATE, None),
        ("put", ACTIVE_BAG, {"inventar_id": 1}),
        ("delete", ACTIVE_BAG, None),
        ("put", ACTIVE_SET, {"set_code": "sv3pt5"}),
        ("post", STREAM_CARDS, {"univ_kort_id": "sv3pt5-199"}),
        ("post", f"{BAGS}/1/cards", {"univ_kort_id": "sv3pt5-199"}),
        ("get", CATALOG_CARDS, None),
        ("patch", f"{CARDS}/00000000-0000-0000-0000-000000000001", {"is_hit": True}),
    ],
)
class TestAccessControl:
    def _call(self, client, method: str, url: str, body: dict | None, headers=None):
        kwargs: dict = {"headers": headers or {}}
        if body is not None:
            kwargs["json"] = body
        return getattr(client, method)(url, **kwargs)

    def test_unauthenticated_is_401(self, client, method, url, body):
        _assert_error(self._call(client, method, url, body), 401)

    def test_customer_role_is_403(self, client, customer_token, auth_header, method, url, body):
        _assert_error(self._call(client, method, url, body, auth_header(customer_token)), 403)


# ---------------------------------------------------------------------------
# Stream state, single active-bag mutex, auto set-lock & closing (FR-006)
# ---------------------------------------------------------------------------


def test_initial_stream_state_has_no_active_bag_and_all_sets(client, headers):
    res = client.get(STREAM_STATE, headers=headers)
    assert res.status_code == 200, res.text
    body = res.json()
    assert STREAM_STATE_REQUIRED <= set(body)
    assert body["active_bag_id"] is None
    assert body["active_set_code"] == "ALL"
    assert body.get("active_bag") is None


def test_activate_bag_prefills_set_lock_from_order_and_persists_in_db(
    client, headers, bag_factory, db_pool
):
    bag_id = bag_factory("sv3pt5")
    res = client.put(ACTIVE_BAG, json={"inventar_id": bag_id}, headers=headers)
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["active_bag_id"] == bag_id
    assert body["active_set_code"] == "sv3pt5"
    assert body["active_bag"] is not None
    assert BAG_DETAIL_REQUIRED <= set(body["active_bag"])
    assert body["active_bag"]["inventar_id"] == bag_id
    assert body["active_bag"]["order_set_code"] == "sv3pt5"
    assert body["active_bag"]["cards"] == []

    # Persisted in singleton system_settings (survives across requests/restarts)
    with db_pool.connection() as conn:
        settings = conn.execute("SELECT * FROM system_settings WHERE config_id = 1").fetchone()
    assert settings["active_bag_id"] == bag_id
    assert settings["active_set_code"] == "sv3pt5"

    # Subsequent GET /stream/state reflects the same server-persisted state
    fetched = client.get(STREAM_STATE, headers=headers).json()
    assert fetched["active_bag_id"] == bag_id
    assert fetched["active_set_code"] == "sv3pt5"


def test_activate_bag_from_mixed_order_defaults_set_lock_to_all(client, headers, bag_factory):
    bag_id = bag_factory(None)
    res = client.put(ACTIVE_BAG, json={"inventar_id": bag_id}, headers=headers)
    assert res.status_code == 200, res.text
    assert res.json()["active_bag_id"] == bag_id
    assert res.json()["active_set_code"] == "ALL"


def test_activate_bag_accepts_explicit_set_code_override(client, headers, bag_factory):
    bag_id = bag_factory("sv3pt5")
    res = client.put(
        ACTIVE_BAG, json={"inventar_id": bag_id, "set_code": "sv7"}, headers=headers
    )
    assert res.status_code == 200, res.text
    assert res.json()["active_bag_id"] == bag_id
    assert res.json()["active_set_code"] == "sv7"


def test_activating_second_bag_before_closing_current_is_rejected_with_409(
    client, headers, bag_factory
):
    first_bag = bag_factory("sv3pt5")
    second_bag = bag_factory("sv7")

    assert client.put(ACTIVE_BAG, json={"inventar_id": first_bag}, headers=headers).status_code == 200
    _assert_error(client.put(ACTIVE_BAG, json={"inventar_id": second_bag}, headers=headers), 409)

    # Original active bag and set lock remain intact
    state = client.get(STREAM_STATE, headers=headers).json()
    assert state["active_bag_id"] == first_bag
    assert state["active_set_code"] == "sv3pt5"


def test_activate_unknown_or_empty_bag_is_rejected(client, headers, bag_factory, db_pool):
    bag_id = bag_factory("sv3pt5")
    # Prove endpoint exists first on valid bag, then close it
    assert client.put(ACTIVE_BAG, json={"inventar_id": bag_id}, headers=headers).status_code == 200
    assert client.delete(ACTIVE_BAG, headers=headers).status_code == 200

    # Unknown bag -> 404
    _assert_error(client.put(ACTIVE_BAG, json={"inventar_id": bag_id + 9999}, headers=headers), 404)

    # EMPTY bag -> 409 Conflict
    _set_bag_status(db_pool, bag_id, "EMPTY")
    _assert_error(client.put(ACTIVE_BAG, json={"inventar_id": bag_id}, headers=headers), 409)


def test_close_active_bag_resets_stream_state_while_bag_stays_active_on_shelf(
    client, headers, bag_factory, db_pool
):
    first_bag = bag_factory("sv3pt5")
    second_bag = bag_factory("sv7")
    assert client.put(ACTIVE_BAG, json={"inventar_id": first_bag}, headers=headers).status_code == 200

    closed = client.delete(ACTIVE_BAG, headers=headers)
    assert closed.status_code == 200, closed.text
    assert closed.json() == {"closed_inventar_id": first_bag}

    # Closing again when idle is idempotent and returns null
    closed_again = client.delete(ACTIVE_BAG, headers=headers)
    assert closed_again.status_code == 200
    assert closed_again.json() == {"closed_inventar_id": None}

    # Physical shelf status of first_bag MUST still be ACTIVE
    with db_pool.connection() as conn:
        status = conn.execute(
            "SELECT status FROM inventory_bags WHERE inventar_id = %s", (first_bag,)
        ).fetchone()["status"]
    assert status == "ACTIVE"

    # Stream state is reset to idle/ALL, and next bag can now be activated
    idle = client.get(STREAM_STATE, headers=headers).json()
    assert idle["active_bag_id"] is None and idle["active_set_code"] == "ALL"

    next_res = client.put(ACTIVE_BAG, json={"inventar_id": second_bag}, headers=headers)
    assert next_res.status_code == 200
    assert next_res.json()["active_bag_id"] == second_bag
    assert next_res.json()["active_set_code"] == "sv7"


def test_override_active_set_lock_and_reject_blank_set_code(client, headers, bag_factory):
    bag_id = bag_factory("sv3pt5")
    assert client.put(ACTIVE_BAG, json={"inventar_id": bag_id}, headers=headers).status_code == 200

    switched = client.put(ACTIVE_SET, json={"set_code": "sv7"}, headers=headers)
    assert switched.status_code == 200, switched.text
    assert switched.json()["active_bag_id"] == bag_id
    assert switched.json()["active_set_code"] == "sv7"

    all_sets = client.put(ACTIVE_SET, json={"set_code": "ALL"}, headers=headers)
    assert all_sets.status_code == 200
    assert all_sets.json()["active_set_code"] == "ALL"

    _assert_error(client.put(ACTIVE_SET, json={"set_code": "   "}, headers=headers), 422)
    _assert_error(client.put(ACTIVE_SET, json={}, headers=headers), 422)


# ---------------------------------------------------------------------------
# Catalog lookup (GET /api/v1/catalog/cards — FR-007b, FR-008)
# ---------------------------------------------------------------------------


def test_catalog_lookup_filters_strictly_by_set_number_and_query(client, headers):
    all_cards = client.get(CATALOG_CARDS, headers=headers)
    assert all_cards.status_code == 200, all_cards.text
    items = all_cards.json()
    assert len(items) >= 7
    for item in items:
        assert CATALOG_ITEM_REQUIRED <= set(item)

    # Bulbasaur #001 exists in BOTH sv3pt5 and sv7 -> set_code isolates the exact set
    sv151_bulba = client.get(
        CATALOG_CARDS, params={"set_code": "sv3pt5", "card_number": "001"}, headers=headers
    ).json()
    assert [c["univ_kort_id"] for c in sv151_bulba] == ["sv3pt5-001"]

    sv7_bulba = client.get(
        CATALOG_CARDS, params={"set_code": "sv7", "card_number": "001"}, headers=headers
    ).json()
    assert [c["univ_kort_id"] for c in sv7_bulba] == ["sv7-001"]

    # Set-only filter returns exclusively cards from that expansion
    sv151_all = client.get(CATALOG_CARDS, params={"set_code": "sv3pt5"}, headers=headers).json()
    assert sv151_all and all(c["set_code"] == "sv3pt5" for c in sv151_all)

    # Case-insensitive free-text query combined with set filter
    charizard = client.get(
        CATALOG_CARDS, params={"q": "charizard", "set_code": "sv3pt5"}, headers=headers
    ).json()
    assert [c["univ_kort_id"] for c in charizard] == ["sv3pt5-199"]
    assert (
        client.get(CATALOG_CARDS, params={"q": "charizard", "set_code": "sv7"}, headers=headers).json()
        == []
    )


# ---------------------------------------------------------------------------
# Stream card registration, set-lock 409, INIT log & 30-min cache (FR-007/009)
# ---------------------------------------------------------------------------


def test_stream_register_without_active_bag_is_409_and_creates_no_orphan_card(
    client, headers, db_pool
):
    # Ensure route is mounted by checking GET /stream/state == 200 first
    assert client.get(STREAM_STATE, headers=headers).status_code == 200

    _assert_error(
        client.post(STREAM_CARDS, json={"univ_kort_id": "sv3pt5-199"}, headers=headers), 409
    )
    assert _count_rows(db_pool, "card_items") == 0
    assert _count_rows(db_pool, "ownership_logs") == 0


def test_stream_register_creates_in_vault_card_init_log_and_uses_30_min_price_cache(
    client, headers, bag_factory, customer_id, admin_id, stub_pricing, db_pool
):
    stub_pricing.prices["sv3pt5-199"] = Decimal("149.50")
    stub_pricing.prices["sv3pt5-001"] = Decimal("1.50")
    bag_id = bag_factory("sv3pt5")
    assert client.put(ACTIVE_BAG, json={"inventar_id": bag_id}, headers=headers).status_code == 200

    # 1) First registration refreshes stale NULL price_updated_at via CardPricingPort -> hit (149.50 >= 10.00)
    hit_res = client.post(STREAM_CARDS, json={"univ_kort_id": "sv3pt5-199"}, headers=headers)
    assert hit_res.status_code == 201, hit_res.text
    hit = hit_res.json()
    _assert_registered_card_shape(hit)
    assert hit["inventar_id"] == bag_id
    assert hit["univ_kort_id"] == "sv3pt5-199"
    assert hit["current_owner_id"] == customer_id
    assert hit["status"] == "IN_VAULT"
    assert hit["is_hit"] is True
    assert hit["cached_price"] == pytest.approx(149.50)
    assert len(stub_pricing.calls) == 1

    # Verify atomic INIT OwnershipLog row
    logs = _logs_for_card(db_pool, hit["unik_kort_id"])
    assert len(logs) == 1
    assert logs[0]["type"] == "INIT"
    assert logs[0]["from_user_id"] is None
    assert logs[0]["to_user_id"] == customer_id
    assert logs[0]["actor_user_id"] == admin_id

    # 2) Second registration of same catalog card within 30-min TTL hits warm DB cache (no new pricing call)
    hit_again = client.post(STREAM_CARDS, json={"univ_kort_id": "sv3pt5-199"}, headers=headers)
    assert hit_again.status_code == 201
    assert hit_again.json()["unik_kort_id"] != hit["unik_kort_id"]
    assert len(stub_pricing.calls) == 1, "warm 30-min cache must skip external pricing port"

    # 3) Bulk card (< 10.00 DKK) classified as is_hit = False
    bulk_res = client.post(STREAM_CARDS, json={"univ_kort_id": "sv3pt5-001"}, headers=headers)
    assert bulk_res.status_code == 201
    assert bulk_res.json()["is_hit"] is False
    assert bulk_res.json()["cached_price"] == pytest.approx(1.50)

    # 4) Active bag in GET /stream/state now lists all 3 registered cards
    state = client.get(STREAM_STATE, headers=headers).json()
    assert len(state["active_bag"]["cards"]) == 3


def test_expired_30_min_price_cache_triggers_fresh_lookup(
    client, headers, bag_factory, stub_pricing, db_pool
):
    bag_id = bag_factory("sv3pt5")
    assert client.put(ACTIVE_BAG, json={"inventar_id": bag_id}, headers=headers).status_code == 200

    # Plant a 31-minute-old cached price (8.00 DKK -> bulk) while live pricing now says 15.00 DKK -> hit
    stale_time = datetime.now(timezone.utc) - timedelta(minutes=31)
    with db.transaction(db_pool) as conn:
        conn.execute(
            "UPDATE card_catalog SET cached_price = 8.00, price_updated_at = %s "
            "WHERE univ_kort_id = 'sv3pt5-025'",
            (stale_time,),
        )
    stub_pricing.prices["sv3pt5-025"] = Decimal("15.00")

    res = client.post(STREAM_CARDS, json={"univ_kort_id": "sv3pt5-025"}, headers=headers)
    assert res.status_code == 201, res.text
    assert res.json()["cached_price"] == pytest.approx(15.00)
    assert res.json()["is_hit"] is True
    assert stub_pricing.calls == [("sv3pt5-025", "NORMAL")]


def test_cross_set_card_is_rejected_with_409_until_switched_to_all_sets(
    client, headers, bag_factory, db_pool
):
    """SC-009: 0 % cross-set registrations while locked to a specific set."""
    bag_id = bag_factory("sv3pt5")
    assert client.put(ACTIVE_BAG, json={"inventar_id": bag_id}, headers=headers).status_code == 200

    # sv7-001 (Bulbasaur from Stellar Crown) rejected against sv3pt5 lock
    _assert_error(
        client.post(STREAM_CARDS, json={"univ_kort_id": "sv7-001"}, headers=headers), 409
    )
    assert _count_rows(db_pool, "card_items") == 0
    assert _count_rows(db_pool, "ownership_logs") == 0

    # Switching set lock to "ALL" ("All Sets / Auto") allows cross-set single cards
    assert client.put(ACTIVE_SET, json={"set_code": "ALL"}, headers=headers).status_code == 200
    allowed = client.post(STREAM_CARDS, json={"univ_kort_id": "sv7-001"}, headers=headers)
    assert allowed.status_code == 201, allowed.text
    assert allowed.json()["univ_kort_id"] == "sv7-001"


def test_unknown_catalog_card_without_manual_payload_is_404(client, headers, bag_factory, db_pool):
    bag_id = bag_factory("sv3pt5")
    assert client.put(ACTIVE_BAG, json={"inventar_id": bag_id}, headers=headers).status_code == 200

    _assert_error(
        client.post(STREAM_CARDS, json={"univ_kort_id": "sv3pt5-999"}, headers=headers), 404
    )
    assert _count_rows(db_pool, "card_items") == 0
    assert _count_rows(db_pool, "ownership_logs") == 0


def test_updated_bulk_threshold_applies_to_subsequent_classifications(
    client, headers, bag_factory, db_pool
):
    """US3 scenario 7: changing bulk_threshold_dkk affects subsequent cards, not already stored ones."""
    bag_id = bag_factory("sv3pt5")
    assert client.put(ACTIVE_BAG, json={"inventar_id": bag_id}, headers=headers).status_code == 200

    # Seeded sv3pt5-151 (Mew ex) has cached_price = 25.00 DKK -> hit at default 10.00 threshold
    first = client.post(STREAM_CARDS, json={"univ_kort_id": "sv3pt5-151"}, headers=headers)
    assert first.status_code == 201 and first.json()["is_hit"] is True

    # Raise global threshold to 30.00 DKK -> next Mew ex (25.00 DKK) is classified as bulk
    with db.transaction(db_pool) as conn:
        conn.execute("UPDATE system_settings SET bulk_threshold_dkk = 30.00 WHERE config_id = 1")

    second = client.post(STREAM_CARDS, json={"univ_kort_id": "sv3pt5-151"}, headers=headers)
    assert second.status_code == 201 and second.json()["is_hit"] is False

    # First card's stored is_hit remains True
    with db_pool.connection() as conn:
        first_hit = conn.execute(
            "SELECT is_hit FROM card_items WHERE unik_kort_id = %s",
            (first.json()["unik_kort_id"],),
        ).fetchone()["is_hit"]
    assert first_hit is True


def test_card_items_table_never_stores_prices(db_pool):
    """FR-009 / Constitution Principle IV: prices live exclusively in card_catalog."""
    with db_pool.connection() as conn:
        cols = {
            r["column_name"]
            for r in conn.execute(
                "SELECT column_name FROM information_schema.columns "
                "WHERE table_schema = 'public' AND table_name = 'card_items'"
            ).fetchall()
        }
    assert not (FORBIDDEN_PRICE_COLUMNS_ON_ITEMS & cols)


# ---------------------------------------------------------------------------
# Explicit bag registration, manual fallback & pricing outage (FR-008, SC-005)
# ---------------------------------------------------------------------------


def test_manual_registration_into_explicit_bag_and_pricing_outage_resilience(
    client, headers, bag_factory, customer_id, stub_pricing, db_pool
):
    bag_id = bag_factory("sv3pt5")
    # Note: no active stream bag is set (active_bag_id is None) — explicit bag endpoint still works!
    stub_pricing.fail = True  # Simulate external PokémonTCG.io / Cardmarket outage

    # 1) Existing seeded card falls back to its stored cached_price (850.00 DKK) despite outage
    seeded = client.post(
        f"{BAGS}/{bag_id}/cards",
        json={"univ_kort_id": "sv3pt5-199", "enforce_set_lock": False},
        headers=headers,
    )
    assert seeded.status_code == 201, seeded.text
    assert seeded.json()["cached_price"] == pytest.approx(850.00)
    assert seeded.json()["is_hit"] is True

    # 2) Brand-new manual card (not in catalog) during pricing outage + manual is_hit_override=True
    manual_hit = client.post(
        f"{BAGS}/{bag_id}/cards",
        json={
            "univ_kort_id": "sv3pt5-205",
            "enforce_set_lock": False,
            "is_hit_override": True,
            "manual_card": {
                "name": "Mew ex Hyper Rare",
                "set_code": "sv3pt5",
                "card_number": "205",
                "variant": "HYPER_RARE",
            },
        },
        headers=headers,
    )
    assert manual_hit.status_code == 201, manual_hit.text
    body = manual_hit.json()
    _assert_registered_card_shape(body)
    assert body["inventar_id"] == bag_id
    assert body["current_owner_id"] == customer_id
    assert body["is_hit"] is True
    assert body["cached_price"] is None
    assert body["card"]["name"] == "Mew ex Hyper Rare"
    assert body["card"]["variant"] == "HYPER_RARE"
    assert len(_logs_for_card(db_pool, body["unik_kort_id"])) == 1

    # 3) Brand-new manual card during outage without override defaults cleanly to bulk (is_hit=False)
    manual_bulk = client.post(
        f"{BAGS}/{bag_id}/cards",
        json={
            "univ_kort_id": "sv3pt5-010",
            "enforce_set_lock": False,
            "manual_card": {
                "name": "Caterpie",
                "set_code": "sv3pt5",
                "card_number": "010",
            },
        },
        headers=headers,
    )
    assert manual_bulk.status_code == 201, manual_bulk.text
    assert manual_bulk.json()["is_hit"] is False
    assert manual_bulk.json()["cached_price"] is None


def test_explicit_bag_registration_rejects_unknown_or_empty_bag(
    client, headers, bag_factory, db_pool
):
    bag_id = bag_factory("sv3pt5")
    # Prove route exists first
    ok = client.post(
        f"{BAGS}/{bag_id}/cards", json={"univ_kort_id": "sv3pt5-001"}, headers=headers
    )
    assert ok.status_code == 201

    # Unknown bag -> 404
    _assert_error(
        client.post(
            f"{BAGS}/{bag_id + 9999}/cards", json={"univ_kort_id": "sv3pt5-001"}, headers=headers
        ),
        404,
    )

    # EMPTY bag -> 409 Conflict
    _set_bag_status(db_pool, bag_id, "EMPTY")
    _assert_error(
        client.post(
            f"{BAGS}/{bag_id}/cards", json={"univ_kort_id": "sv3pt5-001"}, headers=headers
        ),
        409,
    )


# ---------------------------------------------------------------------------
# FR-010 Card correction without deletion or OwnershipLog noise
# (PATCH /api/v1/cards/{unik_kort_id})
# ---------------------------------------------------------------------------


def test_fr010_correct_card_updates_catalog_ref_and_bag_without_new_ownership_log(
    client, headers, bag_factory, customer_id, db_pool
):
    bag_a = bag_factory("sv3pt5")
    bag_b = bag_factory("sv3pt5")

    # Mis-scanned as Bulbasaur (1.50 DKK -> bulk) in bag_a
    created = client.post(
        f"{BAGS}/{bag_a}/cards", json={"univ_kort_id": "sv3pt5-001"}, headers=headers
    )
    assert created.status_code == 201, created.text
    card_id = created.json()["unik_kort_id"]
    assert created.json()["is_hit"] is False
    assert len(_logs_for_card(db_pool, card_id)) == 1

    # Correct to Charizard ex (850.00 DKK -> hit) and move to ACTIVE bag_b
    corrected = client.patch(
        f"{CARDS}/{card_id}",
        json={"univ_kort_id": "sv3pt5-199", "inventar_id": bag_b},
        headers=headers,
    )
    assert corrected.status_code == 200, corrected.text
    body = corrected.json()
    _assert_registered_card_shape(body)
    assert body["unik_kort_id"] == card_id              # same physical card record, never deleted
    assert body["univ_kort_id"] == "sv3pt5-199"
    assert body["inventar_id"] == bag_b
    assert body["current_owner_id"] == customer_id
    assert body["status"] == "IN_VAULT"
    assert body["is_hit"] is True                       # recomputed from Charizard ex cached_price
    assert body["card"]["name"] == "Charizard ex"

    # Explicit is_hit correction works without changing univ_kort_id or bag
    override_res = client.patch(
        f"{CARDS}/{card_id}", json={"is_hit": False}, headers=headers
    )
    assert override_res.status_code == 200
    assert override_res.json()["is_hit"] is False

    # Zero deletions and STILL only the single original INIT row in ownership_logs (FR-010)
    assert _count_rows(db_pool, "card_items") == 1
    logs = _logs_for_card(db_pool, card_id)
    assert len(logs) == 1 and logs[0]["type"] == "INIT"


@pytest.mark.parametrize("locked_status", ["LOCKED_IN_TRADE", "PENDING_SHIPMENT", "SHIPPED"])
def test_fr010_rejects_correction_when_card_is_not_in_vault(
    client, headers, bag_factory, db_pool, locked_status
):
    bag_a = bag_factory("sv3pt5")
    bag_b = bag_factory("sv3pt5")
    card_id = client.post(
        f"{BAGS}/{bag_a}/cards", json={"univ_kort_id": "sv3pt5-001"}, headers=headers
    ).json()["unik_kort_id"]

    _set_card_status(db_pool, card_id, locked_status)

    _assert_error(
        client.patch(
            f"{CARDS}/{card_id}",
            json={"univ_kort_id": "sv3pt5-199", "inventar_id": bag_b},
            headers=headers,
        ),
        409,
    )

    # Card remains untouched in bag_a as sv3pt5-001
    with db_pool.connection() as conn:
        row = conn.execute(
            "SELECT univ_kort_id, inventar_id, status FROM card_items WHERE unik_kort_id = %s",
            (card_id,),
        ).fetchone()
    assert (row["univ_kort_id"], row["inventar_id"], row["status"]) == (
        "sv3pt5-001",
        bag_a,
        locked_status,
    )


def test_fr010_rejects_moving_card_into_empty_bag_with_409(
    client, headers, bag_factory, db_pool
):
    bag_active = bag_factory("sv3pt5")
    bag_empty = bag_factory("sv3pt5")
    card_id = client.post(
        f"{BAGS}/{bag_active}/cards", json={"univ_kort_id": "sv3pt5-001"}, headers=headers
    ).json()["unik_kort_id"]

    _set_bag_status(db_pool, bag_empty, "EMPTY")

    _assert_error(
        client.patch(
            f"{CARDS}/{card_id}", json={"inventar_id": bag_empty}, headers=headers
        ),
        409,
    )

    with db_pool.connection() as conn:
        stored_bag = conn.execute(
            "SELECT inventar_id FROM card_items WHERE unik_kort_id = %s", (card_id,)
        ).fetchone()["inventar_id"]
    assert stored_bag == bag_active


def test_fr010_unknown_entities_return_404_and_empty_patch_returns_422(
    client, headers, bag_factory
):
    bag_id = bag_factory("sv3pt5")
    card_id = client.post(
        f"{BAGS}/{bag_id}/cards", json={"univ_kort_id": "sv3pt5-001"}, headers=headers
    ).json()["unik_kort_id"]
    # Prove PATCH route exists first
    assert client.patch(f"{CARDS}/{card_id}", json={"is_hit": True}, headers=headers).status_code == 200

    # Unknown card UUID -> 404
    _assert_error(
        client.patch(f"{CARDS}/{uuid4()}", json={"is_hit": False}, headers=headers), 404
    )
    # Unknown univ_kort_id -> 404
    _assert_error(
        client.patch(f"{CARDS}/{card_id}", json={"univ_kort_id": "sv3pt5-999"}, headers=headers),
        404,
    )
    # Unknown target inventar_id -> 404
    _assert_error(
        client.patch(f"{CARDS}/{card_id}", json={"inventar_id": bag_id + 9999}, headers=headers),
        404,
    )
    # Empty body {} and invalid UUID -> 422
    _assert_error(client.patch(f"{CARDS}/{card_id}", json={}, headers=headers), 422)
    _assert_error(client.patch(f"{CARDS}/not-a-uuid", json={"is_hit": True}, headers=headers), 422)


def test_delete_active_stream_card_removes_card_and_init_log_while_bag_is_open(
    client, headers, bag_factory, db_pool
):
    bag_id = bag_factory("sv3pt5")
    assert client.put(ACTIVE_BAG, json={"inventar_id": bag_id}, headers=headers).status_code == 200

    first = client.post(STREAM_CARDS, json={"univ_kort_id": "sv3pt5-199"}, headers=headers).json()
    duplicate = client.post(STREAM_CARDS, json={"univ_kort_id": "sv3pt5-199"}, headers=headers).json()

    deleted = client.delete(f"{CARDS}/{duplicate['unik_kort_id']}", headers=headers)
    assert deleted.status_code == 204
    assert deleted.content == b""

    with db_pool.connection() as conn:
        assert conn.execute(
            "SELECT count(*) AS n FROM card_items WHERE unik_kort_id = %s",
            (duplicate["unik_kort_id"],),
        ).fetchone()["n"] == 0
        assert conn.execute(
            "SELECT count(*) AS n FROM ownership_logs WHERE unik_kort_id = %s",
            (duplicate["unik_kort_id"],),
        ).fetchone()["n"] == 0
        assert conn.execute(
            "SELECT count(*) AS n FROM card_items WHERE unik_kort_id = %s",
            (first["unik_kort_id"],),
        ).fetchone()["n"] == 1


def test_delete_card_rejected_with_409_and_db_trigger_once_stream_bag_closed(
    client, headers, bag_factory, db_pool
):
    import psycopg

    bag_id = bag_factory("sv3pt5")
    assert client.put(ACTIVE_BAG, json={"inventar_id": bag_id}, headers=headers).status_code == 200
    card_id = client.post(
        STREAM_CARDS, json={"univ_kort_id": "sv3pt5-001"}, headers=headers
    ).json()["unik_kort_id"]

    # Close the active stream bag -> card is now permanently finalized in the vault
    assert client.delete(ACTIVE_BAG, headers=headers).status_code == 200

    _assert_error(client.delete(f"{CARDS}/{card_id}", headers=headers), 409)

    with pytest.raises(psycopg.errors.RestrictViolation):
        with db.transaction(db_pool) as conn:
            conn.execute("DELETE FROM card_items WHERE unik_kort_id = %s", (card_id,))


def test_delete_card_enforces_rbac_404_and_blocks_cards_with_post_init_history(
    client, headers, customer_token, auth_header, bag_factory, db_pool
):
    bag_id = bag_factory("sv3pt5")
    assert client.put(ACTIVE_BAG, json={"inventar_id": bag_id}, headers=headers).status_code == 200
    created = client.post(
        STREAM_CARDS, json={"univ_kort_id": "sv3pt5-025"}, headers=headers
    ).json()
    card_id = created["unik_kort_id"]

    # Unauthenticated -> 401; CUSTOMER -> 403; unknown UUID -> 404; bad UUID -> 422
    _assert_error(client.delete(f"{CARDS}/{card_id}"), 401)
    _assert_error(client.delete(f"{CARDS}/{card_id}", headers=auth_header(customer_token)), 403)
    _assert_error(client.delete(f"{CARDS}/{uuid4()}", headers=headers), 404)
    _assert_error(client.delete(f"{CARDS}/not-a-uuid", headers=headers), 422)

    # Append a DONATION event while the bag is still open -> deletion must be blocked (409)
    with db_pool.connection() as conn:
        with conn.transaction():
            donation_id = conn.execute(
                "SELECT user_id FROM users WHERE role = 'SYSTEM_DONATION'"
            ).fetchone()["user_id"]
            owner_id = conn.execute(
                "SELECT current_owner_id FROM card_items WHERE unik_kort_id = %s", (card_id,)
            ).fetchone()["current_owner_id"]
            conn.execute(
                "UPDATE card_items SET current_owner_id = %s WHERE unik_kort_id = %s",
                (donation_id, card_id),
            )
            conn.execute(
                "INSERT INTO ownership_logs (unik_kort_id, from_user_id, to_user_id, type) "
                "VALUES (%s, %s, %s, 'DONATION')",
                (card_id, owner_id, donation_id),
            )

    _assert_error(client.delete(f"{CARDS}/{card_id}", headers=headers), 409)
