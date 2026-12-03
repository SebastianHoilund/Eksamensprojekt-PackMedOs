"""US8 integration tests: digital trade and store-credit buyback (FR-018, FR-019).

Written test-first from spec.md (US8 scenarios 1–3), data-model.md §5 and
contracts/swagger.json (``POST /api/v1/trades``, ``POST /api/v1/requests``
with ``type="BUYBACK"``). Expected red state until T068–T070: ``/trades`` is
404 and BUYBACK requests are rejected as "not supported yet".

Cards are seeded straight into PostgreSQL. The mid-transaction failure is
injected with a temporary trigger that makes the ownership-log INSERT for one
chosen card fail, so the test does not depend on how T068 is written.

Behaviour pinned down here (beyond the contract):
  * Tradable / buyable: cards with status ``IN_VAULT`` or ``LOCKED_IN_TRADE``
    owned by a CUSTOMER. ``SHIPPED`` and ``PENDING_SHIPMENT`` are 409.
  * TRADE: ``to_user_id`` must be another CUSTOMER (409 otherwise, incl. self).
    BUYBACK via /trades: ``to_user_id`` must be SYSTEM_COMPANY (400 otherwise).
  * The same card twice in one request is a 400.
  * ``credit_deltas`` maps the selling customer's id (as a string) to the number
    of credits gained; it is empty for TRADE.
  * BUYBACK via ``/requests`` follows the request rules (only ``IN_VAULT``),
    moves the cards to SYSTEM_COMPANY and adds +1 store credit per card.
  * Any failure rolls back everything: owners, statuses, credit and log rows.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from vault.persistence import db

TRADES = "/api/v1/trades"
REQUESTS = "/api/v1/requests"


@dataclass
class World:
    alice: int
    bob: int
    company: int
    donation: int
    bag: int
    cards: dict[str, str] = field(default_factory=dict)


@pytest.fixture
def seed(db_pool, clean_db, customer_factory):
    """
    alice (credit 0): a1, a2 IN_VAULT · a3 LOCKED_IN_TRADE · a4 SHIPPED · a5 PENDING_SHIPMENT
    bob   (credit 2): b1 IN_VAULT
    SYSTEM_DONATION : d1 IN_VAULT
    All cards in one ACTIVE bag.
    """
    alice = customer_factory("Alice A.", email="alice@example.invalid")
    bob = customer_factory("Bob B.", email="bob@example.invalid", store_credit=2)
    with db.transaction(db_pool) as conn:
        system = {r["role"]: r["user_id"] for r in conn.execute(
            "SELECT role, user_id FROM users WHERE role IN ('SYSTEM_COMPANY', 'SYSTEM_DONATION')"
        ).fetchall()}
        order = conn.execute(
            "INSERT INTO orders (shopify_order_id, shopify_order_number, user_id, pack_count, "
            "line_summary) VALUES (1, 1001, %s, 1, 'x') RETURNING order_id", (alice,),
        ).fetchone()["order_id"]
        bag = conn.execute(
            "INSERT INTO inventory_bags (original_order_id) VALUES (%s) RETURNING inventar_id", (order,),
        ).fetchone()["inventar_id"]
        world = World(alice, bob, system["SYSTEM_COMPANY"], system["SYSTEM_DONATION"], bag)

        def add(label, owner, status="IN_VAULT"):
            uid = conn.execute(
                "INSERT INTO card_items (univ_kort_id, inventar_id, current_owner_id, status, is_hit) "
                "VALUES ('sv3pt5-199', %s, %s, %s, TRUE) RETURNING unik_kort_id",
                (bag, owner, status),
            ).fetchone()["unik_kort_id"]
            conn.execute(
                "INSERT INTO ownership_logs (unik_kort_id, to_user_id, type) VALUES (%s, %s, 'INIT')",
                (uid, owner),
            )
            world.cards[label] = str(uid)

        add("a1", alice)
        add("a2", alice)
        add("a3", alice, "LOCKED_IN_TRADE")
        add("a4", alice, "SHIPPED")
        add("a5", alice, "PENDING_SHIPMENT")
        add("b1", bob)
        add("d1", world.donation)
    return world


@pytest.fixture
def h(admin_token, auth_header):
    return auth_header(admin_token)


def card(db_pool, unik_kort_id: str) -> dict:
    with db_pool.connection() as conn:
        return conn.execute(
            "SELECT current_owner_id, status, inventar_id FROM card_items WHERE unik_kort_id = %s",
            (UUID(unik_kort_id),),
        ).fetchone()


def credit(db_pool, user_id: int) -> int:
    with db_pool.connection() as conn:
        return conn.execute(
            "SELECT store_credit FROM users WHERE user_id = %s", (user_id,)
        ).fetchone()["store_credit"]


def last_log(db_pool, unik_kort_id: str) -> dict:
    with db_pool.connection() as conn:
        return conn.execute(
            "SELECT type, from_user_id, to_user_id, actor_user_id, reference_id FROM ownership_logs "
            "WHERE unik_kort_id = %s ORDER BY log_id DESC LIMIT 1", (UUID(unik_kort_id),),
        ).fetchone()


def snapshot(db_pool) -> dict:
    with db_pool.connection() as conn:
        return {
            "cards": conn.execute(
                "SELECT unik_kort_id, current_owner_id, status, inventar_id FROM card_items ORDER BY 1"
            ).fetchall(),
            "credit": conn.execute("SELECT user_id, store_credit FROM users ORDER BY 1").fetchall(),
            "logs": conn.execute("SELECT count(*) AS n FROM ownership_logs").fetchone()["n"],
        }


def trade(client, h, kind, *transfers):
    body = {"type": kind, "transfers": [{"unik_kort_id": c, "to_user_id": u} for c, u in transfers]}
    return client.post(TRADES, json=body, headers=h)


# ---------------------------------------------------------------------------
# Access control
# ---------------------------------------------------------------------------


def test_trades_without_token_is_401(client, seed):
    assert trade(client, {}, "TRADE", (seed.cards["a1"], seed.bob)).status_code == 401


def test_trades_with_customer_token_is_403(client, seed, token_factory, auth_header):
    token = auth_header(token_factory(seed.alice, "CUSTOMER"))
    assert trade(client, token, "TRADE", (seed.cards["a1"], seed.bob)).status_code == 403


# ---------------------------------------------------------------------------
# TRADE (US8 scenario 1)
# ---------------------------------------------------------------------------


def test_one_way_trade_moves_ownership_and_logs(client, h, seed, db_pool, admin_id):
    response = trade(client, h, "TRADE", (seed.cards["a1"], seed.bob))
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["type"] == "TRADE" and body["transferred_cards"] == 1
    assert body["trade_id"] and body["credit_deltas"] == {}

    row = card(db_pool, seed.cards["a1"])
    assert row["current_owner_id"] == seed.bob and row["status"] == "IN_VAULT"
    assert row["inventar_id"] == seed.bag, "the bag must not change (no physical move)"
    log = last_log(db_pool, seed.cards["a1"])
    assert (log["type"], log["from_user_id"], log["to_user_id"]) == ("TRADE", seed.alice, seed.bob)
    assert log["actor_user_id"] == admin_id and log["reference_id"] == body["trade_id"]
    assert credit(db_pool, seed.alice) == 0 and credit(db_pool, seed.bob) == 2


def test_two_way_trade_swaps_both_cards_at_once(client, h, seed, db_pool):
    response = trade(client, h, "TRADE", (seed.cards["a1"], seed.bob), (seed.cards["b1"], seed.alice))
    assert response.status_code == 200, response.text
    assert response.json()["transferred_cards"] == 2
    assert card(db_pool, seed.cards["a1"])["current_owner_id"] == seed.bob
    assert card(db_pool, seed.cards["b1"])["current_owner_id"] == seed.alice
    assert last_log(db_pool, seed.cards["b1"])["from_user_id"] == seed.bob


def test_locked_in_trade_card_is_completed_back_to_in_vault(client, h, seed, db_pool):
    response = trade(client, h, "TRADE", (seed.cards["a3"], seed.bob))
    assert response.status_code == 200, response.text
    row = card(db_pool, seed.cards["a3"])
    assert row["status"] == "IN_VAULT" and row["current_owner_id"] == seed.bob


@pytest.mark.parametrize("label", ["a4", "a5"])  # SHIPPED, PENDING_SHIPMENT
def test_shipped_or_pending_card_cannot_be_traded(client, h, seed, db_pool, label):
    before = snapshot(db_pool)
    response = trade(client, h, "TRADE", (seed.cards[label], seed.bob))
    assert response.status_code == 409 and response.json()["error"]["code"]
    assert snapshot(db_pool) == before


def test_one_bad_card_rejects_the_whole_trade(client, h, seed, db_pool):
    before = snapshot(db_pool)
    response = trade(client, h, "TRADE", (seed.cards["a1"], seed.bob), (seed.cards["a4"], seed.bob))
    assert response.status_code == 409
    assert snapshot(db_pool) == before


@pytest.mark.parametrize("target", ["alice", "company", "donation"])
def test_trade_target_must_be_another_customer(client, h, seed, db_pool, target):
    before = snapshot(db_pool)
    response = trade(client, h, "TRADE", (seed.cards["a1"], getattr(seed, target)))
    assert response.status_code == 409
    assert snapshot(db_pool) == before


def test_card_owned_by_a_system_account_cannot_be_traded(client, h, seed, db_pool):
    before = snapshot(db_pool)
    assert trade(client, h, "TRADE", (seed.cards["d1"], seed.bob)).status_code == 409
    assert snapshot(db_pool) == before


def test_same_card_twice_is_400(client, h, seed, db_pool):
    before = snapshot(db_pool)
    response = trade(client, h, "TRADE", (seed.cards["a1"], seed.bob), (seed.cards["a1"], seed.bob))
    assert response.status_code == 400
    assert snapshot(db_pool) == before


@pytest.mark.parametrize(
    "build",
    [
        lambda w: ("00000000-0000-0000-0000-00000000dead", w.bob),  # unknown card
        lambda w: (w.cards["a1"], 999999),                          # unknown user
    ],
)
def test_unknown_card_or_user_is_404(client, h, seed, db_pool, build):
    # prove the route exists first, so a missing route cannot pass as "404"
    assert trade(client, h, "TRADE", (seed.cards["a2"], seed.bob)).status_code == 200
    before = snapshot(db_pool)
    response = trade(client, h, "TRADE", build(seed))
    assert response.status_code == 404 and response.json()["error"]["code"]
    assert snapshot(db_pool) == before


@pytest.mark.parametrize(
    "body",
    [
        {"type": "TRADE", "transfers": []},
        {"type": "TRADE"},
        {"type": "STEAL", "transfers": [{"unik_kort_id": "00000000-0000-0000-0000-000000000001", "to_user_id": 1}]},
        {"type": "TRADE", "transfers": [{"unik_kort_id": "not-a-uuid", "to_user_id": 1}]},
        {"type": "TRADE", "transfers": [{"unik_kort_id": "00000000-0000-0000-0000-000000000001"}]},
    ],
)
def test_malformed_trade_body_is_422(client, h, seed, body):
    assert client.post(TRADES, json=body, headers=h).status_code == 422


# ---------------------------------------------------------------------------
# BUYBACK via /trades (US8 scenario 2)
# ---------------------------------------------------------------------------


def test_buyback_moves_to_company_and_adds_one_credit_per_card(client, h, seed, db_pool, admin_id):
    response = trade(client, h, "BUYBACK", (seed.cards["a1"], seed.company), (seed.cards["a2"], seed.company))
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["type"] == "BUYBACK" and body["transferred_cards"] == 2
    assert body["credit_deltas"] == {str(seed.alice): 2}

    assert credit(db_pool, seed.alice) == 2
    for label in ("a1", "a2"):
        row = card(db_pool, seed.cards[label])
        assert row["current_owner_id"] == seed.company and row["status"] == "IN_VAULT"
        assert row["inventar_id"] == seed.bag
        log = last_log(db_pool, seed.cards[label])
        assert (log["type"], log["from_user_id"], log["to_user_id"]) == ("BUYBACK", seed.alice, seed.company)
        assert log["actor_user_id"] == admin_id


def test_buyback_from_two_customers_credits_each_of_them(client, h, seed, db_pool):
    response = trade(client, h, "BUYBACK", (seed.cards["a1"], seed.company), (seed.cards["b1"], seed.company))
    assert response.status_code == 200, response.text
    assert response.json()["credit_deltas"] == {str(seed.alice): 1, str(seed.bob): 1}
    assert credit(db_pool, seed.alice) == 1 and credit(db_pool, seed.bob) == 3


def test_buyback_of_locked_in_trade_card_is_allowed(client, h, seed, db_pool):
    assert trade(client, h, "BUYBACK", (seed.cards["a3"], seed.company)).status_code == 200
    assert card(db_pool, seed.cards["a3"])["status"] == "IN_VAULT"
    assert credit(db_pool, seed.alice) == 1


@pytest.mark.parametrize("label", ["a4", "a5"])
def test_buyback_of_shipped_or_pending_card_is_409(client, h, seed, db_pool, label):
    before = snapshot(db_pool)
    assert trade(client, h, "BUYBACK", (seed.cards[label], seed.company)).status_code == 409
    assert snapshot(db_pool) == before


def test_buyback_of_a_card_the_company_already_owns_is_409(client, h, seed, db_pool):
    trade(client, h, "BUYBACK", (seed.cards["a1"], seed.company))
    before = snapshot(db_pool)
    assert trade(client, h, "BUYBACK", (seed.cards["a1"], seed.company)).status_code == 409
    assert snapshot(db_pool) == before


def test_buyback_to_anyone_but_the_company_is_400(client, h, seed, db_pool):
    before = snapshot(db_pool)
    assert trade(client, h, "BUYBACK", (seed.cards["a1"], seed.bob)).status_code == 400
    assert snapshot(db_pool) == before


def test_concurrent_buybacks_of_one_card_credit_only_once(app, seed, db_pool, admin_token, auth_header):
    def one(_):
        with TestClient(app) as c:
            return trade(c, auth_header(admin_token), "BUYBACK", (seed.cards["a1"], seed.company)).status_code

    with ThreadPoolExecutor(max_workers=4) as pool:
        codes = sorted(pool.map(one, range(4)))
    assert codes == [200, 409, 409, 409]
    assert credit(db_pool, seed.alice) == 1


# ---------------------------------------------------------------------------
# BUYBACK via POST /requests
# ---------------------------------------------------------------------------


def test_buyback_request_on_cards_is_executed_atomically(client, h, seed, db_pool):
    response = client.post(REQUESTS, json={
        "type": "BUYBACK", "user_id": seed.alice, "unik_kort_ids": [seed.cards["a1"], seed.cards["a2"]],
    }, headers=h)
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["type"] == "BUYBACK" and body["affected_cards"] == 2
    assert body["new_card_status"] == "IN_VAULT" and body["new_owner_id"] == seed.company
    assert body.get("shipment_id") is None
    assert credit(db_pool, seed.alice) == 2
    assert last_log(db_pool, seed.cards["a1"])["type"] == "BUYBACK"


def test_buyback_request_on_a_whole_bag_takes_the_users_cards(client, h, seed, db_pool):
    # bag holds alice's a1, a2 (IN_VAULT) plus locked/shipped/pending cards -> the locked one blocks it
    before = snapshot(db_pool)
    response = client.post(REQUESTS, json={"type": "BUYBACK", "user_id": seed.alice,
                                           "inventar_id": seed.bag}, headers=h)
    assert response.status_code == 409  # request rules: a3 LOCKED_IN_TRADE is not IN_VAULT
    assert snapshot(db_pool) == before
    response = client.post(REQUESTS, json={"type": "BUYBACK", "user_id": seed.bob,
                                           "inventar_id": seed.bag}, headers=h)
    assert response.status_code == 201 and response.json()["affected_cards"] == 1
    assert credit(db_pool, seed.bob) == 3


@pytest.mark.parametrize("label", ["a3", "a4", "a5"])
def test_buyback_request_follows_request_rules(client, h, seed, db_pool, label):
    before = snapshot(db_pool)
    response = client.post(REQUESTS, json={"type": "BUYBACK", "user_id": seed.alice,
                                           "unik_kort_ids": [seed.cards[label]]}, headers=h)
    assert response.status_code == 409
    assert snapshot(db_pool) == before


# ---------------------------------------------------------------------------
# Full rollback on a failure in the middle (US8 scenario 3)
# ---------------------------------------------------------------------------


@pytest.fixture
def fail_log_insert_for(db_pool):
    """Make the ownership-log INSERT for one chosen card raise; always removed afterwards."""
    def install(unik_kort_id: str) -> None:
        with db.transaction(db_pool) as conn:
            conn.execute(f"""
                CREATE OR REPLACE FUNCTION test_fail_log_insert() RETURNS trigger
                LANGUAGE plpgsql AS $$
                BEGIN
                    IF NEW.unik_kort_id = '{UUID(unik_kort_id)}'::uuid THEN
                        RAISE EXCEPTION 'injected failure';
                    END IF;
                    RETURN NEW;
                END $$;
            """)
            conn.execute(
                "CREATE OR REPLACE TRIGGER test_fail_log_insert BEFORE INSERT ON ownership_logs "
                "FOR EACH ROW EXECUTE FUNCTION test_fail_log_insert()"
            )
    yield install
    with db.transaction(db_pool) as conn:
        conn.execute("DROP TRIGGER IF EXISTS test_fail_log_insert ON ownership_logs")
        conn.execute("DROP FUNCTION IF EXISTS test_fail_log_insert()")


@pytest.fixture
def lenient_client(app):
    """A client that returns 500 responses instead of re-raising server errors."""
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c


def test_trade_rolls_back_completely_on_mid_transaction_error(
    lenient_client, h, seed, db_pool, fail_log_insert_for
):
    before = snapshot(db_pool)
    fail_log_insert_for(seed.cards["b1"])  # the second leg of a two-way trade fails
    response = trade(lenient_client, h, "TRADE", (seed.cards["a1"], seed.bob), (seed.cards["b1"], seed.alice))
    assert response.status_code == 500
    assert "injected" not in response.text  # internal detail is not leaked
    assert snapshot(db_pool) == before


def test_buyback_rolls_back_credit_too_on_mid_transaction_error(
    lenient_client, h, seed, db_pool, fail_log_insert_for
):
    before = snapshot(db_pool)
    fail_log_insert_for(seed.cards["a2"])
    response = trade(lenient_client, h, "BUYBACK", (seed.cards["a1"], seed.company), (seed.cards["a2"], seed.company))
    assert response.status_code == 500
    assert snapshot(db_pool) == before
    assert credit(db_pool, seed.alice) == 0


def test_buyback_request_rolls_back_on_mid_transaction_error(
    lenient_client, h, seed, db_pool, fail_log_insert_for
):
    before = snapshot(db_pool)
    fail_log_insert_for(seed.cards["a2"])
    response = lenient_client.post(REQUESTS, json={
        "type": "BUYBACK", "user_id": seed.alice, "unik_kort_ids": [seed.cards["a1"], seed.cards["a2"]],
    }, headers=h)
    assert response.status_code == 500
    assert snapshot(db_pool) == before


def test_injection_trigger_is_installed_while_a_test_needs_it(db_pool, seed, fail_log_insert_for):
    """Harness check: the fixture really installs the trigger (removal is checked below)."""
    fail_log_insert_for(seed.cards["a1"])
    with db_pool.connection() as conn:
        assert conn.execute(
            "SELECT count(*) AS n FROM pg_trigger WHERE tgname = 'test_fail_log_insert'"
        ).fetchone()["n"] == 1


def test_no_injected_trigger_leaks_between_tests(db_pool, clean_db):
    """Harness check: runs after the tests above, so the trigger must be gone."""
    with db_pool.connection() as conn:
        assert conn.execute(
            "SELECT count(*) AS n FROM pg_trigger WHERE tgname = 'test_fail_log_insert'"
        ).fetchone()["n"] == 0
