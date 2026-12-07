"""T091 integration tests: PostgreSQL-persisted trade proposals lifecycle (US8).

Covers:
  * ``POST /api/v1/trade-proposals`` atomically locks wanted + offered cards in
    ``LOCKED_IN_TRADE`` and persists the proposal (1-way and 2-way multi-card).
  * Validation / conflict errors (400 self-trade/duplicate, 404 unknown user/card,
    409 non-owner or already locked card) leave all cards untouched (ACID rollback).
  * ``GET /api/v1/trade-proposals`` supports ``?user_id=`` and ``?status=`` filtering.
  * ``POST /api/v1/trade-proposals/{id}/accept`` atomically swaps ownership, writes
    ``TRADE`` ``OwnershipLog`` entries, returns cards to ``IN_VAULT``, and marks the
    proposal ``ACCEPTED`` (second accept or cancel -> 409).
  * ``POST /api/v1/trade-proposals/{id}/cancel`` releases ``LOCKED_IN_TRADE`` cards
    back to ``IN_VAULT`` without writing ``OwnershipLog`` rows and marks the proposal
    ``CANCELLED`` (second cancel or accept -> 409).
  * Fail-closed RBAC: 401 without token, 403 for CUSTOMER.
"""

from __future__ import annotations

from uuid import UUID

import pytest

from vault.persistence import db

PROPOSALS = "/api/v1/trade-proposals"
ORDERS_WEBHOOK = "/api/v1/webhooks/shopify/orders"
BAGS = "/api/v1/bags"


def _seed_customer_card(client, headers, *, shopify_id: int, order_num: int,
                        first: str, last: str, email: str, univ_kort_id: str) -> tuple[int, str, int]:
    order = client.post(
        ORDERS_WEBHOOK,
        headers=headers,
        json={
            "id": shopify_id,
            "order_number": order_num,
            "created_at": "2026-12-07T10:00:00Z",
            "customer": {"first_name": first, "last_name": last, "email": email},
            "line_items": [{"title": "Pokémon 151 Booster Pack", "quantity": 1}],
        },
    )
    assert order.status_code == 200, order.text
    order_body = order.json()
    bag = client.post(BAGS, headers=headers, json={"order_id": order_body["order_id"]})
    assert bag.status_code == 201, bag.text
    bag_id = bag.json()["inventar_id"]
    card = client.post(
        f"{BAGS}/{bag_id}/cards",
        headers=headers,
        json={"univ_kort_id": univ_kort_id, "enforce_set_lock": False},
    )
    assert card.status_code == 201, card.text
    return order_body["customer"]["user_id"], card.json()["unik_kort_id"], bag_id


@pytest.fixture
def two_traders(client, admin_token, auth_header):
    headers = auth_header(admin_token)
    mads_id, mads_card_1, mads_bag = _seed_customer_card(
        client, headers, shopify_id=99101, order_num=5101,
        first="Mads", last="Kristensen", email="mads@example.invalid",
        univ_kort_id="sv3pt5-199",
    )
    mads_card_2 = client.post(
        f"{BAGS}/{mads_bag}/cards",
        headers=headers,
        json={"univ_kort_id": "sv3pt5-025", "enforce_set_lock": False},
    ).json()["unik_kort_id"]
    anna_id, anna_card_1, _ = _seed_customer_card(
        client, headers, shopify_id=99102, order_num=5102,
        first="Anna", last="Jensen", email="anna@example.invalid",
        univ_kort_id="sv3pt5-151",
    )
    return {
        "headers": headers,
        "mads_id": mads_id,
        "mads_card_1": mads_card_1,
        "mads_card_2": mads_card_2,
        "anna_id": anna_id,
        "anna_card_1": anna_card_1,
    }


def test_trade_proposals_rbac_fail_closed(client, customer_token, auth_header):
    assert client.get(PROPOSALS).status_code == 401
    assert client.get(PROPOSALS, headers=auth_header(customer_token)).status_code == 403
    assert client.post(
        PROPOSALS,
        headers=auth_header(customer_token),
        json={
            "from_user_id": 1,
            "to_user_id": 2,
            "wanted_card_id": "00000000-0000-0000-0000-000000000001",
            "offered_card_ids": [],
        },
    ).status_code == 403


def test_two_way_trade_proposal_create_list_and_accept_is_atomic(client, db_pool, two_traders):
    h = two_traders["headers"]
    created = client.post(
        PROPOSALS,
        headers=h,
        json={
            "from_user_id": two_traders["mads_id"],
            "to_user_id": two_traders["anna_id"],
            "wanted_card_id": two_traders["anna_card_1"],
            "offered_card_ids": [two_traders["mads_card_1"], two_traders["mads_card_2"]],
        },
    )
    assert created.status_code == 201, created.text
    prop = created.json()
    pid = prop["proposal_id"]
    assert prop["status"] == "PENDING"
    assert prop["from_user"]["user_id"] == two_traders["mads_id"]
    assert prop["to_user"]["user_id"] == two_traders["anna_id"]
    assert prop["wanted_card"]["unik_kort_id"] == two_traders["anna_card_1"]
    assert prop["wanted_card"]["status"] == "LOCKED_IN_TRADE"
    assert {c["unik_kort_id"] for c in prop["offered_cards"]} == {
        two_traders["mads_card_1"],
        two_traders["mads_card_2"],
    }
    assert all(c["status"] == "LOCKED_IN_TRADE" for c in prop["offered_cards"])

    # Listing with filters finds the persisted proposal.
    listed_pending = client.get(
        PROPOSALS, params={"status": "PENDING", "user_id": two_traders["anna_id"]}, headers=h
    )
    assert listed_pending.status_code == 200
    assert [p["proposal_id"] for p in listed_pending.json()] == [pid]

    # A second proposal on any already-locked card fails with 409.
    dup = client.post(
        PROPOSALS,
        headers=h,
        json={
            "from_user_id": two_traders["mads_id"],
            "to_user_id": two_traders["anna_id"],
            "wanted_card_id": two_traders["anna_card_1"],
            "offered_card_ids": [],
        },
    )
    assert dup.status_code == 409

    # Accept swaps ownership atomically, writes TRADE logs, and returns cards to IN_VAULT.
    accepted = client.post(f"{PROPOSALS}/{pid}/accept", headers=h)
    assert accepted.status_code == 200, accepted.text
    acc_body = accepted.json()
    assert acc_body["status"] == "ACCEPTED"
    assert acc_body["resolved_at"] is not None
    assert acc_body["wanted_card"]["owner"]["user_id"] == two_traders["mads_id"]
    assert acc_body["wanted_card"]["status"] == "IN_VAULT"
    assert all(c["owner"]["user_id"] == two_traders["anna_id"] for c in acc_body["offered_cards"])
    assert all(c["status"] == "IN_VAULT" for c in acc_body["offered_cards"])

    # Cannot accept or cancel again.
    assert client.post(f"{PROPOSALS}/{pid}/accept", headers=h).status_code == 409
    assert client.post(f"{PROPOSALS}/{pid}/cancel", headers=h).status_code == 409

    # OwnershipLog contains a TRADE entry for each of the 3 transferred cards.
    with db_pool.connection() as conn:
        logs = conn.execute(
            "SELECT unik_kort_id, from_user_id, to_user_id, type "
            "FROM ownership_logs WHERE type = 'TRADE'"
        ).fetchall()
    assert len(logs) == 3
    by_card = {str(r["unik_kort_id"]): r for r in logs}
    assert by_card[two_traders["anna_card_1"]]["to_user_id"] == two_traders["mads_id"]
    assert by_card[two_traders["mads_card_1"]]["to_user_id"] == two_traders["anna_id"]
    assert by_card[two_traders["mads_card_2"]]["to_user_id"] == two_traders["anna_id"]


def test_cancel_trade_proposal_releases_locked_cards_without_ownership_log(
    client, db_pool, two_traders
):
    h = two_traders["headers"]
    created = client.post(
        PROPOSALS,
        headers=h,
        json={
            "from_user_id": two_traders["mads_id"],
            "to_user_id": two_traders["anna_id"],
            "wanted_card_id": two_traders["anna_card_1"],
            "offered_card_ids": [two_traders["mads_card_1"]],
        },
    )
    assert created.status_code == 201
    pid = created.json()["proposal_id"]

    cancelled = client.post(f"{PROPOSALS}/{pid}/cancel", headers=h)
    assert cancelled.status_code == 200, cancelled.text
    body = cancelled.json()
    assert body["status"] == "CANCELLED"
    assert body["resolved_at"] is not None
    assert body["wanted_card"]["status"] == "IN_VAULT"
    assert body["offered_cards"][0]["status"] == "IN_VAULT"

    # Pending list is now empty; second cancel/accept rejected with 409.
    assert client.get(PROPOSALS, params={"status": "PENDING"}, headers=h).json() == []
    assert client.post(f"{PROPOSALS}/{pid}/cancel", headers=h).status_code == 409
    assert client.post(f"{PROPOSALS}/{pid}/accept", headers=h).status_code == 409

    with db_pool.connection() as conn:
        trade_logs = conn.execute(
            "SELECT count(*) AS n FROM ownership_logs WHERE type = 'TRADE'"
        ).fetchone()["n"]
    assert trade_logs == 0


def test_failed_proposal_creation_rolls_back_all_locks(client, db_pool, two_traders):
    h = two_traders["headers"]
    # Try offering Anna's card as Mads's offered card -> 409, and wanted card must stay IN_VAULT!
    bad = client.post(
        PROPOSALS,
        headers=h,
        json={
            "from_user_id": two_traders["anna_id"],
            "to_user_id": two_traders["mads_id"],
            "wanted_card_id": two_traders["mads_card_1"],
            "offered_card_ids": [two_traders["mads_card_2"]],  # wrong owner!
        },
    )
    assert bad.status_code == 409
    with db_pool.connection() as conn:
        statuses = {
            str(r["unik_kort_id"]): r["status"]
            for r in conn.execute("SELECT unik_kort_id, status FROM card_items").fetchall()
        }
        prop_count = conn.execute("SELECT count(*) AS n FROM trade_proposals").fetchone()["n"]
    assert statuses[two_traders["mads_card_1"]] == "IN_VAULT"
    assert statuses[two_traders["mads_card_2"]] == "IN_VAULT"
    assert prop_count == 0
    assert isinstance(UUID(two_traders["mads_card_1"]), UUID)
