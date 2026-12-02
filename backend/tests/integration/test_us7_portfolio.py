"""US7 integration tests: customer portfolio data (FR-017, US-10).

Written test-first from spec.md (US7), contracts/swagger.json
(``GET /api/v1/users/{user_id}/cards`` -> ``UserPortfolioResponse``) and the
RBAC rules of US9. Expected red state until T064–T066: the endpoint returns 404
(not mounted yet).

Cards are seeded straight into PostgreSQL, so these tests do not depend on the
card-registration endpoints of Phase 6.

Choices the spec leaves open, pinned down here:
  * ``in_vault``  = the user's cards with status ``IN_VAULT`` — nothing else.
  * ``history``   = the user's cards with status ``SHIPPED``.
  * Cards that are ``LOCKED_IN_TRADE`` / ``PENDING_SHIPMENT`` are in neither list
    (they are neither "on stock" nor "shipped" yet).
  * Cards donated away belong to ``SYSTEM_DONATION`` and so leave the customer's lists.
  * Prices are the cached catalog values; reading a portfolio never calls the pricing port.
  * A CUSTOMER asking for a user id that does not exist gets 403, not 404, so
    ids cannot be probed; only ADMIN sees 404.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pytest

from vault.persistence import db

URL = "/api/v1/users/{user_id}/cards"
PRICE_UPDATED = "2026-11-30T12:00:00+00:00"
CARD_ITEM_REQUIRED = {
    "unik_kort_id", "inventar_id", "bag_status", "status", "is_hit", "created_at", "owner", "card",
}
CATALOG_REQUIRED = {"univ_kort_id", "name", "set_code", "card_number", "variant"}


@dataclass
class World:
    customer: int
    other: int
    donation: int
    bags: dict[str, int] = field(default_factory=dict)
    cards: dict[str, str] = field(default_factory=dict)  # label -> unik_kort_id


@pytest.fixture
def seed(db_pool, clean_db, customer_factory):
    """
    customer (Mads K., store_credit 3) owns:
        c1 IN_VAULT   sv3pt5-199 (cached 850.00)      bag A (ACTIVE)
        c2 IN_VAULT   sv7-001    (cached 1.00)        bag A
        c3 IN_VAULT   test-noprice (no cached price)  bag A
        c4 LOCKED_IN_TRADE                            bag A
        c5 PENDING_SHIPMENT                           bag A
        c6 SHIPPED    sv3pt5-199                      bag B (EMPTY)
    other customer (Anna J.): o1 IN_VAULT in bag A, o2 SHIPPED in bag B
    donation account: d1 IN_VAULT in bag A (donated by the customer earlier)
    """
    customer = customer_factory("Mads K.", email="mads@example.invalid",
                                twitch_name="MadsTCG", store_credit=3)
    other = customer_factory("Anna J.", email="anna@example.invalid", twitch_name="AnnaTCG")
    with db.transaction(db_pool) as conn:
        donation = conn.execute(
            "SELECT user_id FROM users WHERE role = 'SYSTEM_DONATION'"
        ).fetchone()["user_id"]
        conn.execute(
            "UPDATE card_catalog SET price_updated_at = %s WHERE univ_kort_id = 'sv3pt5-199'",
            (PRICE_UPDATED,),
        )
        conn.execute(
            "INSERT INTO card_catalog (univ_kort_id, name, set_code, card_number, variant) "
            "VALUES ('test-noprice', 'Prisløs Test', 'sv9', '001', 'NORMAL')"
        )
        order = conn.execute(
            "INSERT INTO orders (shopify_order_id, shopify_order_number, user_id, pack_count, "
            "line_summary, set_code) VALUES (1, 1001, %s, 2, '2x pack', 'sv3pt5') RETURNING order_id",
            (customer,),
        ).fetchone()["order_id"]

        world = World(customer, other, donation)
        for name, status in (("A", "ACTIVE"), ("B", "EMPTY")):
            world.bags[name] = conn.execute(
                "INSERT INTO inventory_bags (original_order_id, status) VALUES (%s, %s) "
                "RETURNING inventar_id", (order, status),
            ).fetchone()["inventar_id"]

        def add(label, bag, owner, status="IN_VAULT", univ="sv3pt5-199"):
            uid = conn.execute(
                "INSERT INTO card_items (univ_kort_id, inventar_id, current_owner_id, status, is_hit) "
                "VALUES (%s, %s, %s, %s, TRUE) RETURNING unik_kort_id",
                (univ, world.bags[bag], owner, status),
            ).fetchone()["unik_kort_id"]
            conn.execute(
                "INSERT INTO ownership_logs (unik_kort_id, to_user_id, type) VALUES (%s, %s, 'INIT')",
                (uid, owner),
            )
            world.cards[label] = str(uid)

        add("c1", "A", customer)
        add("c2", "A", customer, univ="sv7-001")
        add("c3", "A", customer, univ="test-noprice")
        add("c4", "A", customer, "LOCKED_IN_TRADE")
        add("c5", "A", customer, "PENDING_SHIPMENT")
        add("c6", "B", customer, "SHIPPED")
        add("o1", "A", other)
        add("o2", "B", other, "SHIPPED")
        add("d1", "A", donation)
    return world


def get(client, user_id, headers=None):
    return client.get(URL.format(user_id=user_id), headers=headers or {})


def ids(items) -> set[str]:
    return {item["unik_kort_id"] for item in items}


# ---------------------------------------------------------------------------
# Access control (US7 scenario 2, US9)
# ---------------------------------------------------------------------------


def test_no_token_is_401(client, seed):
    response = get(client, seed.customer)
    assert response.status_code == 401
    assert "Mads" not in response.text


def test_invalid_token_is_401(client, seed, token_factory, auth_header):
    bad = token_factory(seed.customer, "CUSTOMER", secret="x" * 40)
    assert get(client, seed.customer, auth_header(bad)).status_code == 401


def test_customer_may_read_their_own_portfolio(client, seed, token_factory, auth_header):
    token = token_factory(seed.customer, "CUSTOMER")
    response = get(client, seed.customer, auth_header(token))
    assert response.status_code == 200, response.text
    assert response.json()["user"]["user_id"] == seed.customer


def test_customer_cannot_read_another_customers_portfolio(client, seed, token_factory, auth_header):
    token = token_factory(seed.customer, "CUSTOMER")
    # own portfolio works (route exists) ...
    assert get(client, seed.customer, auth_header(token)).status_code == 200
    # ... a stranger's does not, and nothing about them leaks
    response = get(client, seed.other, auth_header(token))
    assert response.status_code == 403
    assert response.json()["error"]["code"]
    for secret in ("Anna", "AnnaTCG", "anna@example.invalid"):
        assert secret not in response.text


def test_customer_asking_for_unknown_user_gets_403_not_404(client, seed, token_factory, auth_header):
    token = token_factory(seed.customer, "CUSTOMER")
    assert get(client, seed.customer, auth_header(token)).status_code == 200  # route exists
    assert get(client, 999999, auth_header(token)).status_code == 403


def test_admin_may_read_any_portfolio(client, seed, admin_token, auth_header):
    for user_id in (seed.customer, seed.other):
        response = get(client, user_id, auth_header(admin_token))
        assert response.status_code == 200 and response.json()["user"]["user_id"] == user_id


def test_admin_gets_404_for_unknown_user(client, seed, admin_token, auth_header):
    assert get(client, seed.customer, auth_header(admin_token)).status_code == 200  # route exists
    response = get(client, 999999, auth_header(admin_token))
    assert response.status_code == 404 and response.json()["error"]["code"]


def test_non_numeric_user_id_is_422(client, seed, admin_token, auth_header):
    assert client.get("/api/v1/users/abc/cards", headers=auth_header(admin_token)).status_code == 422


# ---------------------------------------------------------------------------
# Contents (US7 scenario 1, FR-017)
# ---------------------------------------------------------------------------


@pytest.fixture
def portfolio(client, seed, admin_token, auth_header):
    response = get(client, seed.customer, auth_header(admin_token))
    assert response.status_code == 200, response.text
    return response.json()


def test_response_has_user_in_vault_and_history(portfolio):
    assert set(portfolio) == {"user", "in_vault", "history"}


def test_user_summary_includes_store_credit_and_no_secrets(portfolio):
    user = portfolio["user"]
    assert {"user_id", "name", "email", "store_credit", "role"} <= set(user)
    assert user["name"] == "Mads K." and user["store_credit"] == 3
    assert user["twitch_name"] == "MadsTCG" and user["role"] == "CUSTOMER"
    assert "password_hash" not in user


def test_in_vault_holds_only_the_users_in_vault_cards(portfolio, seed):
    assert ids(portfolio["in_vault"]) == {seed.cards[c] for c in ("c1", "c2", "c3")}
    assert all(item["status"] == "IN_VAULT" for item in portfolio["in_vault"])


def test_history_holds_only_the_users_shipped_cards(portfolio, seed):
    assert ids(portfolio["history"]) == {seed.cards["c6"]}
    assert all(item["status"] == "SHIPPED" for item in portfolio["history"])


def test_locked_and_pending_cards_are_in_neither_list(portfolio, seed):
    listed = ids(portfolio["in_vault"]) | ids(portfolio["history"])
    assert seed.cards["c4"] not in listed  # LOCKED_IN_TRADE
    assert seed.cards["c5"] not in listed  # PENDING_SHIPMENT


def test_other_customers_and_donated_cards_never_appear(client, portfolio, seed, admin_token, auth_header):
    listed = ids(portfolio["in_vault"]) | ids(portfolio["history"])
    for label in ("o1", "o2", "d1"):
        assert seed.cards[label] not in listed
    assert "Anna" not in str(portfolio) and "anna@example.invalid" not in str(portfolio)


def test_each_card_item_has_the_contract_fields(portfolio):
    for item in portfolio["in_vault"] + portfolio["history"]:
        assert CARD_ITEM_REQUIRED <= set(item), f"missing: {CARD_ITEM_REQUIRED - set(item)}"
        assert CATALOG_REQUIRED <= set(item["card"])
        assert {"user_id", "name", "email", "role"} <= set(item["owner"])
        assert "password_hash" not in item["owner"]


def test_card_details_come_from_the_catalog(portfolio, seed):
    by_id = {item["unik_kort_id"]: item for item in portfolio["in_vault"] + portfolio["history"]}
    zard = by_id[seed.cards["c1"]]["card"]
    assert zard["univ_kort_id"] == "sv3pt5-199" and zard["name"] == "Charizard ex"
    assert (zard["set_code"], zard["card_number"], zard["variant"]) == ("sv3pt5", "199", "NORMAL")
    assert zard["image_url"].startswith("http")
    assert by_id[seed.cards["c2"]]["card"]["name"] == "Bulbasaur"


def test_cached_price_is_a_number_with_its_timestamp(portfolio, seed):
    by_id = {item["unik_kort_id"]: item for item in portfolio["in_vault"] + portfolio["history"]}
    priced = by_id[seed.cards["c1"]]["card"]
    assert priced["cached_price"] == 850.0 and isinstance(priced["cached_price"], float)
    assert priced["price_updated_at"].startswith("2026-11-30T12:00:00")
    assert by_id[seed.cards["c2"]]["card"]["cached_price"] == 1.0


def test_card_without_a_cached_price_has_null_price(portfolio, seed):
    unpriced = next(i for i in portfolio["in_vault"] if i["unik_kort_id"] == seed.cards["c3"])
    assert unpriced["card"]["cached_price"] is None and unpriced["card"]["price_updated_at"] is None


def test_history_card_carries_bag_status_and_original_bag(portfolio, seed):
    shipped = portfolio["history"][0]
    assert shipped["inventar_id"] == seed.bags["B"] and shipped["bag_status"] == "EMPTY"
    vault_item = next(i for i in portfolio["in_vault"] if i["unik_kort_id"] == seed.cards["c1"])
    assert vault_item["inventar_id"] == seed.bags["A"] and vault_item["bag_status"] == "ACTIVE"


def test_owner_of_each_item_is_the_requested_user(portfolio, seed):
    for item in portfolio["in_vault"] + portfolio["history"]:
        assert item["owner"]["user_id"] == seed.customer


def test_hit_flag_is_returned(portfolio):
    assert all(item["is_hit"] is True for item in portfolio["in_vault"])


def test_result_is_stable_between_calls(client, seed, admin_token, auth_header, portfolio):
    again = get(client, seed.customer, auth_header(admin_token)).json()
    assert again == portfolio, "same data must come back in the same order"


# ---------------------------------------------------------------------------
# Edge cases
# ---------------------------------------------------------------------------


def test_user_without_cards_gets_empty_lists(client, seed, customer_factory, admin_token, auth_header):
    empty = customer_factory("Tom N.", email="tom@example.invalid")
    response = get(client, empty, auth_header(admin_token))
    assert response.status_code == 200
    assert response.json()["in_vault"] == [] and response.json()["history"] == []
    assert response.json()["user"]["store_credit"] == 0


def test_donation_account_portfolio_shows_donated_cards(client, seed, admin_token, auth_header):
    body = get(client, seed.donation, auth_header(admin_token)).json()
    assert body["user"]["role"] == "SYSTEM_DONATION"
    assert ids(body["in_vault"]) == {seed.cards["d1"]}


def test_store_credit_reflects_the_database(client, seed, db_pool, admin_token, auth_header):
    with db.transaction(db_pool) as conn:
        conn.execute("UPDATE users SET store_credit = 7 WHERE user_id = %s", (seed.customer,))
    assert get(client, seed.customer, auth_header(admin_token)).json()["user"]["store_credit"] == 7


def test_status_changes_move_cards_between_lists(client, seed, db_pool, admin_token, auth_header):
    with db.transaction(db_pool) as conn:
        conn.execute("UPDATE card_items SET status = 'SHIPPED' WHERE unik_kort_id = %s",
                     (seed.cards["c1"],))
        conn.execute("UPDATE card_items SET status = 'IN_VAULT' WHERE unik_kort_id = %s",
                     (seed.cards["c4"],))
    body = get(client, seed.customer, auth_header(admin_token)).json()
    assert seed.cards["c1"] in ids(body["history"]) and seed.cards["c1"] not in ids(body["in_vault"])
    assert seed.cards["c4"] in ids(body["in_vault"])


def test_reading_a_portfolio_never_calls_the_pricing_source(client, seed, stub_pricing, admin_token, auth_header):
    assert get(client, seed.customer, auth_header(admin_token)).status_code == 200
    assert stub_pricing.calls == []


def test_portfolio_is_read_only(client, seed, db_pool, admin_token, auth_header):
    def snapshot():
        with db_pool.connection() as conn:
            return (
                conn.execute("SELECT unik_kort_id, status, current_owner_id FROM card_items ORDER BY 1").fetchall(),
                conn.execute("SELECT count(*) AS n FROM ownership_logs").fetchone()["n"],
                conn.execute("SELECT user_id, store_credit FROM users ORDER BY 1").fetchall(),
            )
    before = snapshot()
    assert get(client, seed.customer, auth_header(admin_token)).status_code == 200
    assert snapshot() == before
