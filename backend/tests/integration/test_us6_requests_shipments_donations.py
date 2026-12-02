"""US6 integration tests: requests, cancellation, donation, shipments, picklist, auto-EMPTY.

Written test-first from spec.md (US6 scenarios 1–5, FR-014–FR-016, FR-019),
data-model.md §5 and contracts/swagger.json. Expected red state until
T058–T061: the endpoints return 404 (not mounted yet).

Cards are seeded straight into PostgreSQL by the ``seed`` fixture, so these
tests do not depend on the card-registration endpoints of Phase 6.

Behaviour pinned down here (beyond the contract):
  * ``POST /requests`` takes EITHER ``inventar_id`` (the user's not-yet-shipped
    cards in that bag) OR ``unik_kort_ids`` — neither or both is a 400.
  * Every card must belong to ``user_id``; any card that is not ``IN_VAULT``,
    or owned by someone else, makes the whole request a 409 and nothing changes.
  * Unknown user / bag / card is a 404. A bag with none of the user's cards is a 409.
  * DONATION moves ownership to SYSTEM_DONATION, keeps ``IN_VAULT`` and writes one
    ``DONATION`` ownership-log row per card (``from`` = old owner).
  * TRADE only locks (``LOCKED_IN_TRADE``): no owner change, no log row yet.
  * Shipments follow REQUESTED -> PICKING -> SHIPPED (REQUESTED -> SHIPPED is a 409).
  * SHIPPED writes one ``SHIPMENT`` log row per card, never deletes a card, marks a
    bag ``EMPTY`` when its last card leaves and reports it in ``emptied_bag_ids``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from uuid import UUID

import pytest

from vault.persistence import db

REQUESTS = "/api/v1/requests"
CANCEL = "/api/v1/requests/cancel"
SHIPMENTS = "/api/v1/shipments"
SHIPMENT_SUMMARY_REQUIRED = {"shipment_id", "user_id", "status", "created_at", "item_count"}


# ---------------------------------------------------------------------------
# Seeding helpers
# ---------------------------------------------------------------------------


@dataclass
class World:
    customer: int
    other: int
    donation: int
    company: int
    bags: dict[str, int] = field(default_factory=dict)
    cards: dict[str, str] = field(default_factory=dict)  # label -> unik_kort_id (str)


@pytest.fixture
def seed(db_pool, clean_db, customer_factory):
    """Customer + second customer, three bags, cards in known states.

    bag "whole"  : c1, c2 (customer, IN_VAULT)          -> can be emptied completely
    bag "shared" : c3 (customer), o1 (other customer)   -> stays ACTIVE when c3 ships
    bag "mixed"  : c4 IN_VAULT, c5 LOCKED_IN_TRADE, c6 SHIPPED (all customer)
    """
    customer = customer_factory("Mads K.", email="mads@example.invalid")
    other = customer_factory("Anna J.", email="anna@example.invalid")
    with db.transaction(db_pool) as conn:
        system = {r["role"]: r["user_id"] for r in conn.execute(
            "SELECT role, user_id FROM users WHERE role IN ('SYSTEM_DONATION', 'SYSTEM_COMPANY')"
        ).fetchall()}
        order = conn.execute(
            "INSERT INTO orders (shopify_order_id, shopify_order_number, user_id, pack_count, "
            "line_summary, set_code) VALUES (1, 1001, %s, 3, '3x Pokémon 151 Booster Pack', 'sv3pt5') "
            "RETURNING order_id", (customer,),
        ).fetchone()["order_id"]
        world = World(customer, other, system["SYSTEM_DONATION"], system["SYSTEM_COMPANY"])
        for name in ("whole", "shared", "mixed"):
            world.bags[name] = conn.execute(
                "INSERT INTO inventory_bags (original_order_id) VALUES (%s) RETURNING inventar_id", (order,),
            ).fetchone()["inventar_id"]

        def add(label, bag, owner, status="IN_VAULT", univ="sv3pt5-001"):
            uid = conn.execute(
                "INSERT INTO card_items (univ_kort_id, inventar_id, current_owner_id, status, is_hit) "
                "VALUES (%s, %s, %s, %s, FALSE) RETURNING unik_kort_id",
                (univ, world.bags[bag], owner, status),
            ).fetchone()["unik_kort_id"]
            conn.execute(
                "INSERT INTO ownership_logs (unik_kort_id, to_user_id, type) VALUES (%s, %s, 'INIT')",
                (uid, owner),
            )
            world.cards[label] = str(uid)

        add("c1", "whole", customer, univ="sv3pt5-199")
        add("c2", "whole", customer, univ="sv3pt5-025")
        add("c3", "shared", customer)
        add("o1", "shared", other)
        add("c4", "mixed", customer)
        add("c5", "mixed", customer, "LOCKED_IN_TRADE")
        add("c6", "mixed", customer, "SHIPPED")
    return world


def card_row(db_pool, unik_kort_id: str) -> dict:
    with db_pool.connection() as conn:
        return conn.execute(
            "SELECT status, current_owner_id, inventar_id FROM card_items WHERE unik_kort_id = %s",
            (UUID(unik_kort_id),),
        ).fetchone()


def statuses(db_pool, world: World, *labels: str) -> list[str]:
    return [card_row(db_pool, world.cards[label])["status"] for label in labels]


def bag_status(db_pool, inventar_id: int) -> str:
    with db_pool.connection() as conn:
        return conn.execute(
            "SELECT status FROM inventory_bags WHERE inventar_id = %s", (inventar_id,)
        ).fetchone()["status"]


def logs(db_pool, unik_kort_id: str) -> list[dict]:
    with db_pool.connection() as conn:
        return conn.execute(
            "SELECT type, from_user_id, to_user_id, actor_user_id FROM ownership_logs "
            "WHERE unik_kort_id = %s ORDER BY log_id", (UUID(unik_kort_id),),
        ).fetchall()


def table_snapshot(db_pool) -> dict:
    with db_pool.connection() as conn:
        return {
            "cards": conn.execute(
                "SELECT unik_kort_id, status, current_owner_id FROM card_items ORDER BY unik_kort_id"
            ).fetchall(),
            "logs": conn.execute("SELECT count(*) AS n FROM ownership_logs").fetchone()["n"],
            "shipments": conn.execute("SELECT count(*) AS n FROM shipments").fetchone()["n"],
            "bags": conn.execute("SELECT inventar_id, status FROM inventory_bags ORDER BY 1").fetchall(),
        }


@pytest.fixture
def h(admin_token, auth_header):
    return auth_header(admin_token)


def request(client, h, **body):
    return client.post(REQUESTS, json=body, headers=h)


def ship_cards(client, h, world, *labels):
    response = request(client, h, type="SHIPMENT", user_id=world.customer,
                       unik_kort_ids=[world.cards[label] for label in labels])
    assert response.status_code == 201, response.text
    return response.json()["shipment_id"]


def patch_status(client, h, shipment_id, status, **extra):
    return client.patch(f"{SHIPMENTS}/{shipment_id}", json={"status": status, **extra}, headers=h)


# ---------------------------------------------------------------------------
# Access control (fail-closed)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("method", "url", "body"),
    [
        ("post", REQUESTS, {"type": "SHIPMENT", "user_id": 1, "inventar_id": 1}),
        ("post", CANCEL, {"shipment_id": 1}),
        ("get", SHIPMENTS, None),
        ("get", f"{SHIPMENTS}/1", None),
        ("get", f"{SHIPMENTS}/1/picklist", None),
        ("patch", f"{SHIPMENTS}/1", {"status": "PICKING"}),
    ],
)
class TestAccess:
    def _call(self, client, method, url, body, headers=None):
        kwargs = {"headers": headers or {}}
        if body is not None:
            kwargs["json"] = body
        return getattr(client, method)(url, **kwargs)

    def test_no_token_is_401(self, client, method, url, body):
        assert self._call(client, method, url, body).status_code == 401

    def test_customer_token_is_403(self, client, customer_token, auth_header, method, url, body):
        assert self._call(client, method, url, body, auth_header(customer_token)).status_code == 403


# ---------------------------------------------------------------------------
# POST /api/v1/requests — SHIPMENT
# ---------------------------------------------------------------------------


def test_shipment_request_on_selected_cards_locks_them(client, h, seed, db_pool):
    response = request(client, h, type="SHIPMENT", user_id=seed.customer,
                       unik_kort_ids=[seed.cards["c1"], seed.cards["c3"]])
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["type"] == "SHIPMENT" and body["affected_cards"] == 2
    assert body["new_card_status"] == "PENDING_SHIPMENT"
    assert isinstance(body["shipment_id"], int) and body["request_id"]
    assert statuses(db_pool, seed, "c1", "c3", "c2") == ["PENDING_SHIPMENT", "PENDING_SHIPMENT", "IN_VAULT"]

    shipment = client.get(f"{SHIPMENTS}/{body['shipment_id']}", headers=h).json()
    assert shipment["status"] == "REQUESTED" and shipment["item_count"] == 2
    assert shipment["user_id"] == seed.customer


def test_shipment_request_on_whole_bag_takes_the_users_cards(client, h, seed, db_pool):
    response = request(client, h, type="SHIPMENT", user_id=seed.customer, inventar_id=seed.bags["whole"])
    assert response.status_code == 201, response.text
    assert response.json()["affected_cards"] == 2
    assert statuses(db_pool, seed, "c1", "c2") == ["PENDING_SHIPMENT", "PENDING_SHIPMENT"]


def test_whole_bag_request_leaves_other_owners_cards_alone(client, h, seed, db_pool):
    response = request(client, h, type="SHIPMENT", user_id=seed.customer, inventar_id=seed.bags["shared"])
    assert response.status_code == 201 and response.json()["affected_cards"] == 1
    assert statuses(db_pool, seed, "c3", "o1") == ["PENDING_SHIPMENT", "IN_VAULT"]


def test_requests_do_not_change_ownership_or_write_logs(client, h, seed, db_pool):
    before = logs(db_pool, seed.cards["c1"])
    ship_cards(client, h, seed, "c1")
    assert card_row(db_pool, seed.cards["c1"])["current_owner_id"] == seed.customer
    assert logs(db_pool, seed.cards["c1"]) == before


# ---------------------------------------------------------------------------
# POST /api/v1/requests — TRADE and DONATION
# ---------------------------------------------------------------------------


def test_trade_request_locks_without_changing_owner(client, h, seed, db_pool):
    response = request(client, h, type="TRADE", user_id=seed.customer, unik_kort_ids=[seed.cards["c1"]])
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["new_card_status"] == "LOCKED_IN_TRADE" and body["affected_cards"] == 1
    assert body.get("shipment_id") is None
    row = card_row(db_pool, seed.cards["c1"])
    assert row["status"] == "LOCKED_IN_TRADE" and row["current_owner_id"] == seed.customer
    assert [entry["type"] for entry in logs(db_pool, seed.cards["c1"])] == ["INIT"]


def test_donation_transfers_to_system_donation_and_stays_in_vault(client, h, seed, db_pool, admin_id):
    response = request(client, h, type="DONATION", user_id=seed.customer,
                       unik_kort_ids=[seed.cards["c1"], seed.cards["c2"]])
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["new_card_status"] == "IN_VAULT" and body["affected_cards"] == 2
    assert body["new_owner_id"] == seed.donation
    for label in ("c1", "c2"):
        row = card_row(db_pool, seed.cards[label])
        assert row["status"] == "IN_VAULT" and row["current_owner_id"] == seed.donation
        entries = logs(db_pool, seed.cards[label])
        assert [e["type"] for e in entries] == ["INIT", "DONATION"]
        assert entries[-1]["from_user_id"] == seed.customer
        assert entries[-1]["to_user_id"] == seed.donation
        assert entries[-1]["actor_user_id"] == admin_id


def test_donated_cards_can_then_be_shipped_by_the_donation_account(client, h, seed, db_pool):
    request(client, h, type="DONATION", user_id=seed.customer, unik_kort_ids=[seed.cards["c1"]])
    response = request(client, h, type="SHIPMENT", user_id=seed.donation, unik_kort_ids=[seed.cards["c1"]])
    assert response.status_code == 201, response.text
    assert statuses(db_pool, seed, "c1") == ["PENDING_SHIPMENT"]


def test_donation_is_all_or_nothing(client, h, seed, db_pool):
    before = table_snapshot(db_pool)
    response = request(client, h, type="DONATION", user_id=seed.customer,
                       unik_kort_ids=[seed.cards["c4"], seed.cards["c5"]])  # c5 is locked
    assert response.status_code == 409
    assert table_snapshot(db_pool) == before


# ---------------------------------------------------------------------------
# POST /api/v1/requests — conflicts and validation (FR-014)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("request_type", ["SHIPMENT", "TRADE", "DONATION"])
@pytest.mark.parametrize("label", ["c5", "c6"])  # LOCKED_IN_TRADE, SHIPPED
def test_locked_or_shipped_card_is_409_and_nothing_changes(client, h, seed, db_pool, request_type, label):
    before = table_snapshot(db_pool)
    response = request(client, h, type=request_type, user_id=seed.customer, unik_kort_ids=[seed.cards[label]])
    assert response.status_code == 409
    assert response.json()["error"]["code"]
    assert table_snapshot(db_pool) == before


def test_one_conflicting_card_rejects_the_whole_request(client, h, seed, db_pool):
    before = table_snapshot(db_pool)
    response = request(client, h, type="SHIPMENT", user_id=seed.customer,
                       unik_kort_ids=[seed.cards["c4"], seed.cards["c5"]])
    assert response.status_code == 409
    assert table_snapshot(db_pool) == before


def test_card_already_pending_cannot_join_a_second_shipment(client, h, seed, db_pool):
    ship_cards(client, h, seed, "c1")
    response = request(client, h, type="SHIPMENT", user_id=seed.customer, unik_kort_ids=[seed.cards["c1"]])
    assert response.status_code == 409


def test_bag_request_with_a_locked_card_of_the_user_is_409(client, h, seed, db_pool):
    before = table_snapshot(db_pool)
    response = request(client, h, type="SHIPMENT", user_id=seed.customer, inventar_id=seed.bags["mixed"])
    assert response.status_code == 409  # c5 is LOCKED_IN_TRADE
    assert table_snapshot(db_pool) == before


def test_card_owned_by_someone_else_is_409(client, h, seed, db_pool):
    before = table_snapshot(db_pool)
    response = request(client, h, type="SHIPMENT", user_id=seed.customer, unik_kort_ids=[seed.cards["o1"]])
    assert response.status_code == 409
    assert table_snapshot(db_pool) == before


def test_bag_without_any_of_the_users_cards_is_409(client, h, seed):
    response = request(client, h, type="SHIPMENT", user_id=seed.other, inventar_id=seed.bags["whole"])
    assert response.status_code == 409


@pytest.mark.parametrize(
    "overrides",
    [
        {"unik_kort_ids": ["00000000-0000-0000-0000-00000000dead"]},
        {"inventar_id": 999999},
        {"user_id": 999999},
    ],
)
def test_unknown_card_bag_or_user_is_404(client, h, seed, overrides):
    # prove the route exists, so a missing route cannot pass as "404"
    assert request(client, h, type="TRADE", user_id=seed.customer,
                   unik_kort_ids=[seed.cards["c2"]]).status_code == 201
    body = {"type": "SHIPMENT", "user_id": seed.customer, "unik_kort_ids": [seed.cards["c1"]], **overrides}
    if "inventar_id" in overrides:
        body.pop("unik_kort_ids")
    response = client.post(REQUESTS, json=body, headers=h)
    assert response.status_code == 404 and response.json()["error"]["code"]


@pytest.mark.parametrize(
    "body_builder",
    [
        lambda w: {"type": "SHIPMENT", "user_id": w.customer},                                   # neither
        lambda w: {"type": "SHIPMENT", "user_id": w.customer, "unik_kort_ids": []},              # empty list
        lambda w: {"type": "SHIPMENT", "user_id": w.customer, "inventar_id": w.bags["whole"],
                   "unik_kort_ids": [w.cards["c1"]]},                                             # both
    ],
)
def test_target_must_be_exactly_one_of_bag_or_cards(client, h, seed, body_builder):
    response = client.post(REQUESTS, json=body_builder(seed), headers=h)
    assert response.status_code == 400 and response.json()["error"]["code"]


@pytest.mark.parametrize(
    "body",
    [
        {"type": "STEAL", "user_id": 1, "inventar_id": 1},
        {"user_id": 1, "inventar_id": 1},
        {"type": "SHIPMENT", "inventar_id": 1},
        {"type": "SHIPMENT", "user_id": 1, "unik_kort_ids": ["not-a-uuid"]},
    ],
)
def test_malformed_request_body_is_422(client, h, seed, body):
    assert client.post(REQUESTS, json=body, headers=h).status_code == 422


# ---------------------------------------------------------------------------
# POST /api/v1/requests/cancel (FR-014)
# ---------------------------------------------------------------------------


def test_cancel_shipment_releases_cards_and_marks_cancelled(client, h, seed, db_pool):
    shipment_id = ship_cards(client, h, seed, "c1", "c2")
    response = client.post(CANCEL, json={"shipment_id": shipment_id}, headers=h)
    assert response.status_code == 200, response.text
    assert response.json() == {"released_cards": 2, "cancelled_shipment_id": shipment_id}
    assert statuses(db_pool, seed, "c1", "c2") == ["IN_VAULT", "IN_VAULT"]
    assert client.get(f"{SHIPMENTS}/{shipment_id}", headers=h).json()["status"] == "CANCELLED"


def test_cancelled_cards_can_be_requested_again(client, h, seed):
    shipment_id = ship_cards(client, h, seed, "c1")
    client.post(CANCEL, json={"shipment_id": shipment_id}, headers=h)
    assert request(client, h, type="SHIPMENT", user_id=seed.customer,
                   unik_kort_ids=[seed.cards["c1"]]).status_code == 201


def test_cancel_picking_shipment_is_allowed(client, h, seed, db_pool):
    shipment_id = ship_cards(client, h, seed, "c1")
    assert patch_status(client, h, shipment_id, "PICKING").status_code == 200
    assert client.post(CANCEL, json={"shipment_id": shipment_id}, headers=h).status_code == 200
    assert statuses(db_pool, seed, "c1") == ["IN_VAULT"]


def test_cancel_trade_lock_by_card_ids(client, h, seed, db_pool):
    response = client.post(CANCEL, json={"unik_kort_ids": [seed.cards["c5"]]}, headers=h)
    assert response.status_code == 200, response.text
    assert response.json() == {"released_cards": 1, "cancelled_shipment_id": None}
    row = card_row(db_pool, seed.cards["c5"])
    assert row["status"] == "IN_VAULT" and row["current_owner_id"] == seed.customer


def test_cancel_shipped_shipment_is_409_and_cards_stay_shipped(client, h, seed, db_pool):
    shipment_id = ship_cards(client, h, seed, "c1")
    patch_status(client, h, shipment_id, "PICKING")
    assert patch_status(client, h, shipment_id, "SHIPPED").status_code == 200
    response = client.post(CANCEL, json={"shipment_id": shipment_id}, headers=h)
    assert response.status_code == 409
    assert statuses(db_pool, seed, "c1") == ["SHIPPED"]


def test_cancel_already_cancelled_shipment_is_409(client, h, seed):
    shipment_id = ship_cards(client, h, seed, "c1")
    client.post(CANCEL, json={"shipment_id": shipment_id}, headers=h)
    assert client.post(CANCEL, json={"shipment_id": shipment_id}, headers=h).status_code == 409


@pytest.mark.parametrize("label", ["c6", "c4"])  # SHIPPED, IN_VAULT (nothing to cancel)
def test_cancel_card_that_is_not_locked_is_409(client, h, seed, db_pool, label):
    before = table_snapshot(db_pool)
    response = client.post(CANCEL, json={"unik_kort_ids": [seed.cards[label]]}, headers=h)
    assert response.status_code == 409
    assert table_snapshot(db_pool) == before


def test_cancel_unknown_shipment_is_404(client, h, seed):
    known = ship_cards(client, h, seed, "c1")
    assert client.post(CANCEL, json={"shipment_id": known}, headers=h).status_code == 200
    assert client.post(CANCEL, json={"shipment_id": 999999}, headers=h).status_code == 404


def test_cancel_without_target_is_400(client, h, seed):
    assert client.post(CANCEL, json={}, headers=h).status_code == 400


# ---------------------------------------------------------------------------
# GET /api/v1/shipments and /api/v1/shipments/{id}
# ---------------------------------------------------------------------------


def test_list_shipments(client, h, seed):
    assert client.get(SHIPMENTS, headers=h).json() == []
    first = ship_cards(client, h, seed, "c1")
    second = ship_cards(client, h, seed, "c3")
    listed = client.get(SHIPMENTS, headers=h).json()
    assert [s["shipment_id"] for s in listed] == [first, second]
    for shipment in listed:
        assert SHIPMENT_SUMMARY_REQUIRED <= set(shipment)


def test_get_shipment_and_404(client, h, seed):
    shipment_id = ship_cards(client, h, seed, "c1", "c2")
    body = client.get(f"{SHIPMENTS}/{shipment_id}", headers=h).json()
    assert SHIPMENT_SUMMARY_REQUIRED <= set(body)
    assert body["item_count"] == 2 and body["tracking_nr"] is None and body["shipped_at"] is None
    assert client.get(f"{SHIPMENTS}/999999", headers=h).status_code == 404  # route proven above


# ---------------------------------------------------------------------------
# GET /api/v1/shipments/{id}/picklist (US6 scenario 3)
# ---------------------------------------------------------------------------


def test_picklist_groups_by_bag_whole_vs_itemised(client, h, seed):
    shipment_id = ship_cards(client, h, seed, "c1", "c2", "c3")
    response = client.get(f"{SHIPMENTS}/{shipment_id}/picklist", headers=h)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["shipment_id"] == shipment_id and body["status"] == "REQUESTED"

    groups = {g["inventar_id"]: g for g in body["groups"]}
    assert list(groups) == sorted(groups), "groups are ordered by InventarID"
    whole, shared = groups[seed.bags["whole"]], groups[seed.bags["shared"]]
    assert whole["take_whole_bag"] is True
    assert whole["instruction"] == f"Tag hele pose #{seed.bags['whole']}"
    assert shared["take_whole_bag"] is False  # o1 (another owner) stays behind
    assert {c["unik_kort_id"] for c in shared["cards"]} == {seed.cards["c3"]}
    assert {c["unik_kort_id"] for c in whole["cards"]} == {seed.cards["c1"], seed.cards["c2"]}


def test_picklist_cards_carry_catalog_details_for_picking(client, h, seed):
    shipment_id = ship_cards(client, h, seed, "c1")
    group = client.get(f"{SHIPMENTS}/{shipment_id}/picklist", headers=h).json()["groups"][0]
    card = group["cards"][0]
    assert card["univ_kort_id"] == "sv3pt5-199" and card["status"] == "PENDING_SHIPMENT"
    assert {"name", "set_code", "card_number", "variant", "image_url"} <= set(card["card"])
    assert card["card"]["name"] == "Charizard ex"
    assert card["owner"]["user_id"] == seed.customer and card["owner"]["name"] == "Mads K."


def test_picklist_ignores_cards_shipped_earlier(client, h, seed):
    shipment_id = ship_cards(client, h, seed, "c4")  # bag "mixed": c5 locked stays, c6 already gone
    group = client.get(f"{SHIPMENTS}/{shipment_id}/picklist", headers=h).json()["groups"][0]
    assert group["take_whole_bag"] is False  # c5 (LOCKED_IN_TRADE) is still in the bag


def test_picklist_unknown_shipment_is_404(client, h, seed):
    known = ship_cards(client, h, seed, "c1")
    assert client.get(f"{SHIPMENTS}/{known}/picklist", headers=h).status_code == 200
    assert client.get(f"{SHIPMENTS}/999999/picklist", headers=h).status_code == 404


# ---------------------------------------------------------------------------
# PATCH /api/v1/shipments/{id} — lifecycle, SHIPPED, auto-EMPTY (US6 scenario 4)
# ---------------------------------------------------------------------------


def test_full_lifecycle_ships_cards_logs_and_empties_bag(client, h, seed, db_pool, admin_id):
    shipment_id = ship_cards(client, h, seed, "c1", "c2")

    picking = patch_status(client, h, shipment_id, "PICKING")
    assert picking.status_code == 200, picking.text
    assert picking.json()["shipment"]["status"] == "PICKING" and picking.json()["emptied_bag_ids"] == []

    shipped = patch_status(client, h, shipment_id, "SHIPPED", tracking_nr="PN-123")
    assert shipped.status_code == 200, shipped.text
    body = shipped.json()
    assert body["shipment"]["status"] == "SHIPPED"
    assert body["shipment"]["tracking_nr"] == "PN-123" and body["shipment"]["shipped_at"]
    assert body["emptied_bag_ids"] == [seed.bags["whole"]]

    assert statuses(db_pool, seed, "c1", "c2") == ["SHIPPED", "SHIPPED"]
    assert bag_status(db_pool, seed.bags["whole"]) == "EMPTY"
    for label in ("c1", "c2"):
        entry = logs(db_pool, seed.cards[label])[-1]
        assert entry["type"] == "SHIPMENT" and entry["from_user_id"] == seed.customer
        assert entry["actor_user_id"] == admin_id


def test_bag_with_cards_left_stays_active(client, h, seed, db_pool):
    shipment_id = ship_cards(client, h, seed, "c3")  # o1 of the other customer stays
    patch_status(client, h, shipment_id, "PICKING")
    body = patch_status(client, h, shipment_id, "SHIPPED").json()
    assert body["emptied_bag_ids"] == []
    assert bag_status(db_pool, seed.bags["shared"]) == "ACTIVE"
    assert statuses(db_pool, seed, "c3", "o1") == ["SHIPPED", "IN_VAULT"]


def test_last_remaining_card_empties_a_bag_that_had_earlier_shipments(client, h, seed, db_pool):
    # bag "mixed": c6 already SHIPPED, c5 locked -> release c5 first, then ship c4 + c5
    client.post(CANCEL, json={"unik_kort_ids": [seed.cards["c5"]]}, headers=h)
    shipment_id = ship_cards(client, h, seed, "c4", "c5")
    patch_status(client, h, shipment_id, "PICKING")
    body = patch_status(client, h, shipment_id, "SHIPPED").json()
    assert body["emptied_bag_ids"] == [seed.bags["mixed"]]
    assert bag_status(db_pool, seed.bags["mixed"]) == "EMPTY"


def test_shipping_never_deletes_cards(client, h, seed, db_pool):
    with db_pool.connection() as conn:
        before = conn.execute("SELECT count(*) AS n FROM card_items").fetchone()["n"]
    shipment_id = ship_cards(client, h, seed, "c1", "c2")
    patch_status(client, h, shipment_id, "PICKING")
    patch_status(client, h, shipment_id, "SHIPPED")
    with db_pool.connection() as conn:
        assert conn.execute("SELECT count(*) AS n FROM card_items").fetchone()["n"] == before


def test_emptied_active_stream_bag_is_released(client, h, seed, db_pool):
    with db.transaction(db_pool) as conn:
        conn.execute("UPDATE system_settings SET active_bag_id = %s, active_set_code = 'sv3pt5'",
                     (seed.bags["whole"],))
    shipment_id = ship_cards(client, h, seed, "c1", "c2")
    patch_status(client, h, shipment_id, "PICKING")
    patch_status(client, h, shipment_id, "SHIPPED")
    with db_pool.connection() as conn:
        row = conn.execute("SELECT active_bag_id, active_set_code FROM system_settings").fetchone()
    assert row["active_bag_id"] is None and row["active_set_code"] == "ALL"


def test_patch_cancelled_releases_cards(client, h, seed, db_pool):
    shipment_id = ship_cards(client, h, seed, "c1")
    response = patch_status(client, h, shipment_id, "CANCELLED")
    assert response.status_code == 200
    assert response.json()["shipment"]["status"] == "CANCELLED"
    assert statuses(db_pool, seed, "c1") == ["IN_VAULT"]


@pytest.mark.parametrize(
    ("steps", "target"),
    [
        ([], "SHIPPED"),                        # REQUESTED -> SHIPPED skips PICKING
        (["PICKING", "SHIPPED"], "PICKING"),    # SHIPPED is terminal
        (["PICKING", "SHIPPED"], "CANCELLED"),
        (["CANCELLED"], "PICKING"),             # CANCELLED is terminal
        (["PICKING"], "PICKING"),               # no-op move
    ],
)
def test_illegal_status_transitions_are_409(client, h, seed, db_pool, steps, target):
    shipment_id = ship_cards(client, h, seed, "c1")
    for step in steps:
        assert patch_status(client, h, shipment_id, step).status_code == 200
    before = table_snapshot(db_pool)
    response = patch_status(client, h, shipment_id, target)
    assert response.status_code == 409
    assert table_snapshot(db_pool) == before


def test_patch_unknown_shipment_is_404(client, h, seed):
    known = ship_cards(client, h, seed, "c1")
    assert patch_status(client, h, known, "PICKING").status_code == 200
    assert patch_status(client, h, 999999, "PICKING").status_code == 404


@pytest.mark.parametrize("body", [{}, {"status": "REQUESTED"}, {"status": "LOST"}])
def test_patch_with_invalid_status_is_422(client, h, seed, body):
    shipment_id = ship_cards(client, h, seed, "c1")
    assert client.patch(f"{SHIPMENTS}/{shipment_id}", json=body, headers=h).status_code == 422
