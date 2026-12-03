"""US4 integration tests: bag lookup and customer/card search (FR-011, FR-012).

Written test-first from spec.md (US4), contracts/swagger.json
(``GET /api/v1/bags/{inventar_id}`` -> ``BagDetailResponse`` and
``GET /api/v1/cards`` -> ``CardSearchItem[]``) and the RBAC rules of US9.
Expected red state until T047–T049 are implemented.

Cards are seeded straight into PostgreSQL, so these tests do not depend on the
registration, request or trade endpoints of other phases.

Choices the spec leaves open, pinned down here:
  * ``donated=true``  = the card's current owner is ``SYSTEM_DONATION`` (donated
    cards stay ``IN_VAULT``, FR-016); ``donated=false`` = any other owner.
  * ``customer`` matches the owner's name OR Twitch name, case-insensitively and
    as a substring; LIKE wildcards in the term are matched literally.
    A blank ``customer`` is ignored (no filter).
  * An unknown customer or ``inventar_id`` on ``/cards`` gives ``200 []``;
    an unknown bag on ``/bags/{inventar_id}`` gives ``404``.
  * Filters combine with AND. Results are ordered by ``inventar_id``, then card
    creation time, so they are stable.
  * Both endpoints are ADMIN-only: no token -> 401, CUSTOMER -> 403.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pytest

from vault.persistence import db

BAG_URL = "/api/v1/bags/{inventar_id}"
CARDS_URL = "/api/v1/cards"
UNKNOWN_BAG = 999_999

BAG_DETAIL_REQUIRED = {
    "inventar_id", "original_order_id", "shopify_order_number", "status", "created_at", "cards",
}
BAG_CARD_REQUIRED = {
    "unik_kort_id", "univ_kort_id", "status", "is_hit", "created_at", "owner", "card",
}
CARD_SEARCH_REQUIRED = {
    "unik_kort_id", "inventar_id", "bag_status", "status", "is_hit", "created_at", "owner", "card",
}
CATALOG_REQUIRED = {"univ_kort_id", "name", "set_code", "card_number", "variant"}
USER_REQUIRED = {"user_id", "name", "email", "store_credit", "role"}


@dataclass
class World:
    mads: int
    anna: int
    donation: int
    orders: dict[str, int] = field(default_factory=dict)  # label -> order_id
    bags: dict[str, int] = field(default_factory=dict)    # label -> inventar_id
    cards: dict[str, str] = field(default_factory=dict)   # label -> unik_kort_id


@pytest.fixture
def seed(db_pool, clean_db, customer_factory):
    """
    bag A (ACTIVE, order #1042 by Mads, set sv3pt5) — shared ownership:
        m1 Mads  IN_VAULT          sv3pt5-199
        m2 Mads  PENDING_SHIPMENT  sv7-001
        a1 Anna  IN_VAULT          sv3pt5-199   (traded to Anna)
        d1 SYSTEM_DONATION IN_VAULT sv7-001     (donated by Mads)
    bag B (EMPTY, order #1043 by Anna, no set):
        m3 Mads  SHIPPED           sv3pt5-199
        a2 Anna  SHIPPED           sv7-001
    """
    mads = customer_factory("Mads K.", email="mads@example.invalid", twitch_name="MadsTCG")
    anna = customer_factory("Anna J.", email="anna@example.invalid", twitch_name="AnnaTCG")
    with db.transaction(db_pool) as conn:
        donation = conn.execute(
            "SELECT user_id FROM users WHERE role = 'SYSTEM_DONATION'"
        ).fetchone()["user_id"]
        world = World(mads, anna, donation)

        for label, (shopify_id, number, owner, set_code) in {
            "A": (1, 1042, mads, "sv3pt5"),
            "B": (2, 1043, anna, None),
        }.items():
            world.orders[label] = conn.execute(
                "INSERT INTO orders (shopify_order_id, shopify_order_number, user_id, pack_count, "
                "line_summary, set_code) VALUES (%s, %s, %s, 1, '1x pack', %s) RETURNING order_id",
                (shopify_id, number, owner, set_code),
            ).fetchone()["order_id"]

        for label, status in (("A", "ACTIVE"), ("B", "EMPTY")):
            world.bags[label] = conn.execute(
                "INSERT INTO inventory_bags (original_order_id, status) VALUES (%s, %s) "
                "RETURNING inventar_id",
                (world.orders[label], status),
            ).fetchone()["inventar_id"]

        def add(label, bag, owner, status, univ):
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

        add("m1", "A", mads, "IN_VAULT", "sv3pt5-199")
        add("m2", "A", mads, "PENDING_SHIPMENT", "sv7-001")
        add("a1", "A", anna, "IN_VAULT", "sv3pt5-199")
        add("d1", "A", donation, "IN_VAULT", "sv7-001")
        add("m3", "B", mads, "SHIPPED", "sv3pt5-199")
        add("a2", "B", anna, "SHIPPED", "sv7-001")
    return world


def labels(world: World, items) -> set[str]:
    by_id = {uid: label for label, uid in world.cards.items()}
    return {by_id[item["unik_kort_id"]] for item in items}


def get_bag(client, inventar_id, headers, **params):
    return client.get(BAG_URL.format(inventar_id=inventar_id), headers=headers, params=params)


def search(client, headers, **params):
    return client.get(CARDS_URL, headers=headers, params=params)


@pytest.fixture
def admin(admin_token, auth_header):
    return auth_header(admin_token)


# ===========================================================================
# GET /api/v1/bags/{inventar_id}
# ===========================================================================


def test_bag_lookup_shows_status_order_and_all_cards_with_individual_owners(client, seed, admin):
    resp = get_bag(client, seed.bags["A"], admin)
    assert resp.status_code == 200, resp.text
    body = resp.json()

    assert BAG_DETAIL_REQUIRED <= body.keys()
    assert body["inventar_id"] == seed.bags["A"]
    assert body["status"] == "ACTIVE"
    assert body["original_order_id"] == seed.orders["A"]
    assert body["shopify_order_number"] == 1042
    assert body["order_set_code"] == "sv3pt5"

    assert labels(seed, body["cards"]) == {"m1", "m2", "a1", "d1"}
    owners = {c["owner"]["user_id"] for c in body["cards"]}
    assert owners == {seed.mads, seed.anna, seed.donation}  # shared ownership

    by_label = {labels(seed, [c]).pop(): c for c in body["cards"]}
    for card in body["cards"]:
        assert BAG_CARD_REQUIRED <= card.keys()
        assert CATALOG_REQUIRED <= card["card"].keys()
        assert USER_REQUIRED <= card["owner"].keys()
        assert "password_hash" not in card["owner"]
    assert by_label["m1"]["card"]["name"] == "Charizard ex"
    assert by_label["m1"]["card"]["set_code"] == "sv3pt5"
    assert by_label["m1"]["owner"]["name"] == "Mads K."
    assert by_label["m2"]["status"] == "PENDING_SHIPMENT"
    assert by_label["a1"]["owner"]["twitch_name"] == "AnnaTCG"
    assert by_label["d1"]["owner"]["role"] == "SYSTEM_DONATION"


def test_empty_bag_lookup_reports_empty_status_and_shipped_cards(client, seed, admin):
    body = get_bag(client, seed.bags["B"], admin).json()
    assert body["status"] == "EMPTY"
    assert body["shopify_order_number"] == 1043
    assert body["order_set_code"] is None
    assert labels(seed, body["cards"]) == {"m3", "a2"}
    assert {c["status"] for c in body["cards"]} == {"SHIPPED"}


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        ({"card_status": "IN_VAULT"}, {"m1", "a1", "d1"}),
        ({"card_status": "PENDING_SHIPMENT"}, {"m2"}),
        ({"card_status": "SHIPPED"}, set()),
        ({"donated": "true"}, {"d1"}),
        ({"donated": "false"}, {"m1", "m2", "a1"}),
        ({"card_status": "IN_VAULT", "donated": "false"}, {"m1", "a1"}),
    ],
)
def test_bag_lookup_filters_cards_but_keeps_bag_facts(client, seed, admin, params, expected):
    resp = get_bag(client, seed.bags["A"], admin, **params)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["inventar_id"] == seed.bags["A"]
    assert body["status"] == "ACTIVE"
    assert labels(seed, body["cards"]) == expected


def test_unknown_bag_is_404_with_error_body(client, seed, admin):
    resp = get_bag(client, UNKNOWN_BAG, admin)
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "NOT_FOUND"


def test_bag_lookup_rejects_invalid_card_status(client, seed, admin):
    resp = get_bag(client, seed.bags["A"], admin, card_status="DONATED")
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "VALIDATION_ERROR"


def test_bag_lookup_requires_admin(client, seed, token_factory, auth_header):
    url = BAG_URL.format(inventar_id=seed.bags["A"])
    assert client.get(url).status_code == 401
    customer = auth_header(token_factory(seed.mads, "CUSTOMER"))
    assert client.get(url, headers=customer).status_code == 403


def test_bag_label_route_still_resolves_next_to_bag_detail(client, seed, admin):
    resp = client.get(f"/api/v1/bags/{seed.bags['A']}/label", headers=admin)
    assert resp.status_code == 200
    assert resp.json()["inventar_id"] == seed.bags["A"]


# ===========================================================================
# GET /api/v1/cards
# ===========================================================================


@pytest.mark.parametrize("term", ["Mads K.", "mads k.", "MadsTCG", "madstcg", "dsTC"])
def test_customer_search_by_name_or_twitch_shows_only_own_cards_with_bag(client, seed, admin, term):
    resp = search(client, admin, customer=term)
    assert resp.status_code == 200, resp.text
    items = resp.json()

    # Only Mads's own cards — not Anna's card or the donated card in the same bag
    assert labels(seed, items) == {"m1", "m2", "m3"}
    assert {i["owner"]["user_id"] for i in items} == {seed.mads}
    by_label = {labels(seed, [i]).pop(): i for i in items}
    assert by_label["m1"]["inventar_id"] == seed.bags["A"]
    assert by_label["m1"]["bag_status"] == "ACTIVE"
    assert by_label["m1"]["status"] == "IN_VAULT"
    assert by_label["m3"]["inventar_id"] == seed.bags["B"]
    assert by_label["m3"]["bag_status"] == "EMPTY"
    assert by_label["m3"]["status"] == "SHIPPED"


def test_search_items_match_card_search_item_contract(client, seed, admin):
    items = search(client, admin).json()
    assert len(items) == 6
    for item in items:
        assert CARD_SEARCH_REQUIRED <= item.keys()
        assert CATALOG_REQUIRED <= item["card"].keys()
        assert USER_REQUIRED <= item["owner"].keys()
        assert "password_hash" not in item["owner"]


def test_search_results_are_ordered_by_bag(client, seed, admin):
    items = search(client, admin).json()
    bag_ids = [i["inventar_id"] for i in items]
    assert bag_ids == sorted(bag_ids)


@pytest.mark.parametrize(
    "params",
    [
        {"customer": "Ukendt Kunde"},
        {"customer": "%"},          # LIKE wildcards are matched literally
        {"customer": "_"},
        {"inventar_id": UNKNOWN_BAG},
    ],
)
def test_unknown_customer_or_bag_gives_empty_list(client, seed, admin, params):
    resp = search(client, admin, **params)
    assert resp.status_code == 200
    assert resp.json() == []


def test_blank_customer_term_is_ignored(client, seed, admin):
    assert labels(seed, search(client, admin, customer="   ").json()) == set(seed.cards)


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        ({"inventar_id": "A"}, {"m1", "m2", "a1", "d1"}),
        ({"bag_status": "ACTIVE"}, {"m1", "m2", "a1", "d1"}),
        ({"bag_status": "EMPTY"}, {"m3", "a2"}),
        ({"card_status": "IN_VAULT"}, {"m1", "a1", "d1"}),
        ({"card_status": "SHIPPED"}, {"m3", "a2"}),
        ({"card_status": "LOCKED_IN_TRADE"}, set()),
        ({"donated": "true"}, {"d1"}),
        ({"donated": "false"}, {"m1", "m2", "a1", "m3", "a2"}),
        ({"customer": "Mads", "card_status": "SHIPPED"}, {"m3"}),
        ({"customer": "Anna", "bag_status": "ACTIVE"}, {"a1"}),
        ({"inventar_id": "A", "card_status": "IN_VAULT", "donated": "false"}, {"m1", "a1"}),
    ],
)
def test_search_filters_combine(client, seed, admin, params, expected):
    if params.get("inventar_id") == "A":
        params = {**params, "inventar_id": seed.bags["A"]}
    resp = search(client, admin, **params)
    assert resp.status_code == 200, resp.text
    assert labels(seed, resp.json()) == expected


@pytest.mark.parametrize(
    "params",
    [{"bag_status": "FULL"}, {"card_status": "DONATED"}, {"inventar_id": "abc"}, {"donated": "maybe"}],
)
def test_search_rejects_invalid_filter_values(client, seed, admin, params):
    resp = search(client, admin, **params)
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "VALIDATION_ERROR"


def test_search_requires_admin(client, seed, token_factory, auth_header):
    assert client.get(CARDS_URL).status_code == 401
    customer = auth_header(token_factory(seed.mads, "CUSTOMER"))
    assert client.get(CARDS_URL, headers=customer, params={"customer": "Mads"}).status_code == 403
