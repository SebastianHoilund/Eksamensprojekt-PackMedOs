"""US5 integration tests: graph-free vault overview and persisted thresholds (FR-013).

Written test-first from spec.md (US5), quickstart.md §US5 and contracts/swagger.json
(``GET /api/v1/vault/overview`` -> ``VaultOverviewResponse``, ``GET/PATCH
/api/v1/settings`` -> ``SystemSettings``) and the RBAC rules of US9.
Expected red state until T052–T054 are implemented (routes not mounted -> 404).

Cards are seeded straight into PostgreSQL with explicit ``created_at`` values, so
these tests do not depend on the registration endpoints of Phase 6.

Choices the spec leaves open, pinned down here:
  * Everything in the overview is about ``IN_VAULT`` cards in ``ACTIVE`` bags;
    ``EMPTY`` bags are always left out, even if a card in one is still ``IN_VAULT``.
  * ``total_in_vault_cards`` counts every such card, whoever owns it (donated and
    bought-back cards are physically on stock too).
  * ``active_bags_count`` = distinct ``ACTIVE`` bags holding at least one such card
    ("tilhørende ACTIVE poser", FR-013).
  * ``affected_customers_count`` = distinct ``CUSTOMER`` owners of such cards; the
    system accounts (``SYSTEM_DONATION``, ``SYSTEM_COMPANY``) are not customers.
  * ``aging_cards`` = such cards registered MORE than X days ago (strictly), oldest
    first, where X is ``older_than_days`` if given, else the persisted
    ``vault_aging_days``. The override never changes the persisted setting.
  * ``older_than_days`` and ``vault_aging_days`` accept 0..36500 (100 years);
    ``bulk_threshold_dkk`` accepts 0..99999999.99 (``NUMERIC(10,2)``). Anything
    else is 422 and leaves the settings unchanged.
  * ``PATCH /settings`` needs at least one of the two fields; unknown fields are 422.
  * All three endpoints are ADMIN-only: no token -> 401, CUSTOMER -> 403.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pytest
from fastapi.testclient import TestClient

from vault.main import create_app
from vault.persistence import db

OVERVIEW_URL = "/api/v1/vault/overview"
SETTINGS_URL = "/api/v1/settings"
MAX_DAYS = 36_500

OVERVIEW_REQUIRED = {
    "total_in_vault_cards", "active_bags_count", "affected_customers_count",
    "older_than_days_threshold", "aging_cards",
}
CARD_SEARCH_REQUIRED = {
    "unik_kort_id", "inventar_id", "bag_status", "status", "is_hit", "created_at", "owner", "card",
}
SETTINGS_REQUIRED = {"bulk_threshold_dkk", "vault_aging_days", "active_set_code", "updated_at"}


@dataclass
class World:
    mads: int
    anna: int
    donation: int
    bags: dict[str, int] = field(default_factory=dict)
    cards: dict[str, str] = field(default_factory=dict)


@pytest.fixture
def admin(admin_token, auth_header):
    return auth_header(admin_token)


@pytest.fixture
def seed(db_pool, clean_db, customer_factory):
    """
    bag A ACTIVE:  m_old  Mads IN_VAULT 90 d · m_new Mads IN_VAULT 10 d · a_lock Anna LOCKED_IN_TRADE 150 d
    bag B ACTIVE:  a_mid  Anna IN_VAULT 45 d · d_old SYSTEM_DONATION IN_VAULT 100 d
    bag C EMPTY:   m_ship Mads SHIPPED 200 d · stray Mads IN_VAULT 300 d (inconsistent; must be ignored)
    bag D ACTIVE:  a_pend Anna PENDING_SHIPMENT 120 d          (no IN_VAULT cards)
    bag E ACTIVE:  no cards at all
    """
    mads = customer_factory("Mads K.", email="mads@example.invalid", twitch_name="MadsTCG")
    anna = customer_factory("Anna J.", email="anna@example.invalid", twitch_name="AnnaTCG")
    with db.transaction(db_pool) as conn:
        donation = conn.execute(
            "SELECT user_id FROM users WHERE role = 'SYSTEM_DONATION'"
        ).fetchone()["user_id"]
        world = World(mads, anna, donation)
        order = conn.execute(
            "INSERT INTO orders (shopify_order_id, shopify_order_number, user_id, pack_count, "
            "line_summary, set_code) VALUES (1, 1042, %s, 5, '5x pack', 'sv3pt5') RETURNING order_id",
            (mads,),
        ).fetchone()["order_id"]
        for label, status in (("A", "ACTIVE"), ("B", "ACTIVE"), ("C", "EMPTY"),
                              ("D", "ACTIVE"), ("E", "ACTIVE")):
            world.bags[label] = conn.execute(
                "INSERT INTO inventory_bags (original_order_id, status) VALUES (%s, %s) "
                "RETURNING inventar_id",
                (order, status),
            ).fetchone()["inventar_id"]

        def add(label, bag, owner, status, days_ago):
            uid = conn.execute(
                "INSERT INTO card_items (univ_kort_id, inventar_id, current_owner_id, status, "
                "is_hit, created_at) VALUES ('sv3pt5-199', %s, %s, %s, TRUE, "
                "NOW() - make_interval(days => %s)) RETURNING unik_kort_id",
                (world.bags[bag], owner, status, days_ago),
            ).fetchone()["unik_kort_id"]
            conn.execute(
                "INSERT INTO ownership_logs (unik_kort_id, to_user_id, type) VALUES (%s, %s, 'INIT')",
                (uid, owner),
            )
            world.cards[label] = str(uid)

        add("m_old", "A", mads, "IN_VAULT", 90)
        add("m_new", "A", mads, "IN_VAULT", 10)
        add("a_lock", "A", anna, "LOCKED_IN_TRADE", 150)
        add("a_mid", "B", anna, "IN_VAULT", 45)
        add("d_old", "B", donation, "IN_VAULT", 100)
        add("m_ship", "C", mads, "SHIPPED", 200)
        add("stray", "C", mads, "IN_VAULT", 300)
        add("a_pend", "D", anna, "PENDING_SHIPMENT", 120)
    return world


def labels(world: World, items) -> list[str]:
    by_id = {uid: label for label, uid in world.cards.items()}
    return [by_id[item["unik_kort_id"]] for item in items]


def overview(client, headers, **params):
    return client.get(OVERVIEW_URL, headers=headers, params=params)


def read_settings_row(db_pool) -> dict:
    with db.transaction(db_pool) as conn:
        return conn.execute(
            "SELECT bulk_threshold_dkk, vault_aging_days FROM system_settings WHERE config_id = 1"
        ).fetchone()


# ===========================================================================
# GET /api/v1/vault/overview
# ===========================================================================


def test_overview_counts_only_in_vault_cards_in_active_bags(client, seed, admin):
    resp = overview(client, admin)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert OVERVIEW_REQUIRED <= body.keys()

    assert body["total_in_vault_cards"] == 4          # m_old, m_new, a_mid, d_old
    assert body["active_bags_count"] == 2             # A and B (C EMPTY; D, E hold no IN_VAULT)
    assert body["affected_customers_count"] == 2      # Mads and Anna; donation account excluded


def test_overview_defaults_to_persisted_60_day_threshold_oldest_first(client, seed, admin):
    body = overview(client, admin).json()
    assert body["older_than_days_threshold"] == 60
    assert labels(seed, body["aging_cards"]) == ["d_old", "m_old"]
    for item in body["aging_cards"]:
        assert CARD_SEARCH_REQUIRED <= item.keys()
        assert item["status"] == "IN_VAULT"
        assert item["bag_status"] == "ACTIVE"
        assert "password_hash" not in item["owner"]

    by_label = dict(zip(labels(seed, body["aging_cards"]), body["aging_cards"]))
    assert by_label["m_old"]["owner"]["name"] == "Mads K."
    assert by_label["m_old"]["inventar_id"] == seed.bags["A"]
    assert by_label["d_old"]["owner"]["role"] == "SYSTEM_DONATION"
    assert by_label["d_old"]["inventar_id"] == seed.bags["B"]


@pytest.mark.parametrize(
    ("days", "expected"),
    [
        (30, ["d_old", "m_old", "a_mid"]),
        (0, ["d_old", "m_old", "a_mid", "m_new"]),
        (95, ["d_old"]),
        (MAX_DAYS, []),
    ],
)
def test_ad_hoc_override_changes_only_this_view(client, seed, admin, days, expected):
    body = overview(client, admin, older_than_days=days).json()
    assert body["older_than_days_threshold"] == days
    assert labels(seed, body["aging_cards"]) == expected
    # Counts do not depend on the aging filter
    assert (body["total_in_vault_cards"], body["active_bags_count"],
            body["affected_customers_count"]) == (4, 2, 2)
    # The persisted default is untouched
    assert client.get(SETTINGS_URL, headers=admin).json()["vault_aging_days"] == 60


def test_no_card_over_threshold_gives_zero_results_without_error(client, seed, admin):
    resp = overview(client, admin, older_than_days=365)
    assert resp.status_code == 200
    assert resp.json()["aging_cards"] == []


def test_empty_vault_gives_zeroes(client, clean_db, admin):
    body = overview(client, admin).json()
    assert body == {
        "total_in_vault_cards": 0,
        "active_bags_count": 0,
        "affected_customers_count": 0,
        "older_than_days_threshold": 60,
        "aging_cards": [],
    }


def test_overview_uses_updated_persisted_default(client, seed, admin):
    assert client.patch(SETTINGS_URL, headers=admin, json={"vault_aging_days": 40}).status_code == 200
    body = overview(client, admin).json()
    assert body["older_than_days_threshold"] == 40
    assert labels(seed, body["aging_cards"]) == ["d_old", "m_old", "a_mid"]


@pytest.mark.parametrize("days", ["-1", "abc", "1.5", str(MAX_DAYS + 1)])
def test_overview_rejects_invalid_older_than_days(client, seed, admin, days):
    resp = client.get(OVERVIEW_URL, headers=admin, params={"older_than_days": days})
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "VALIDATION_ERROR"


# ===========================================================================
# GET / PATCH /api/v1/settings
# ===========================================================================


def test_settings_defaults(client, clean_db, admin):
    resp = client.get(SETTINGS_URL, headers=admin)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert SETTINGS_REQUIRED <= body.keys()
    assert body["bulk_threshold_dkk"] == 10.0
    assert body["vault_aging_days"] == 60
    assert body["active_set_code"] == "ALL"
    assert body["active_bag_id"] is None


def test_patch_updates_both_thresholds_and_survives_restart(
    client, clean_db, admin, db_pool, test_config, stub_order_source, stub_pricing
):
    resp = client.patch(SETTINGS_URL, headers=admin,
                        json={"bulk_threshold_dkk": 12.5, "vault_aging_days": 45})
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["bulk_threshold_dkk"] == 12.5
    assert body["vault_aging_days"] == 45
    assert client.get(SETTINGS_URL, headers=admin).json()["vault_aging_days"] == 45

    # Stored in PostgreSQL, not in process memory
    row = read_settings_row(db_pool)
    assert (str(row["bulk_threshold_dkk"]), row["vault_aging_days"]) == ("12.50", 45)

    # A freshly started app (a "restart") still sees the updated values
    restarted = create_app(config=test_config, pool=db_pool,
                           order_source=stub_order_source, pricing=stub_pricing)
    with TestClient(restarted) as fresh:
        again = fresh.get(SETTINGS_URL, headers=admin).json()
    assert again["bulk_threshold_dkk"] == 12.5
    assert again["vault_aging_days"] == 45


def test_patch_one_field_keeps_the_other(client, clean_db, admin):
    client.patch(SETTINGS_URL, headers=admin, json={"vault_aging_days": 90})
    body = client.patch(SETTINGS_URL, headers=admin, json={"bulk_threshold_dkk": 25}).json()
    assert body["bulk_threshold_dkk"] == 25.0
    assert body["vault_aging_days"] == 90


def test_patch_accepts_zero(client, clean_db, admin):
    body = client.patch(SETTINGS_URL, headers=admin,
                        json={"bulk_threshold_dkk": 0, "vault_aging_days": 0}).json()
    assert body["bulk_threshold_dkk"] == 0.0
    assert body["vault_aging_days"] == 0


@pytest.mark.parametrize(
    "payload",
    [
        {"bulk_threshold_dkk": -0.01},
        {"vault_aging_days": -1},
        {"vault_aging_days": 1.5},
        {"vault_aging_days": "abc"},
        {"vault_aging_days": True},
        {"vault_aging_days": MAX_DAYS + 1},
        {"bulk_threshold_dkk": 100_000_000},
        {"bulk_threshold_dkk": "NaN"},
        {},
        {"vault_aging_days": None},
        {"vault_aging_days": 30, "active_set_code": "sv7"},
    ],
)
def test_patch_rejects_invalid_values_and_changes_nothing(client, clean_db, admin, db_pool, payload):
    resp = client.patch(SETTINGS_URL, headers=admin, json=payload)
    assert resp.status_code == 422, resp.text
    assert resp.json()["error"]["code"] == "VALIDATION_ERROR"
    row = read_settings_row(db_pool)
    assert (str(row["bulk_threshold_dkk"]), row["vault_aging_days"]) == ("10.00", 60)


def test_updated_bulk_threshold_applies_to_new_registrations(client, seed, admin):
    """FR-013 + FR-010: the persisted threshold classifies newly registered cards."""
    url = f"/api/v1/bags/{seed.bags['E']}/cards"
    payload = {"univ_kort_id": "sv3pt5-199", "enforce_set_lock": False}  # cached price 850.00

    client.patch(SETTINGS_URL, headers=admin, json={"bulk_threshold_dkk": 900})
    first = client.post(url, headers=admin, json=payload)
    assert first.status_code == 201, first.text
    assert first.json()["is_hit"] is False

    client.patch(SETTINGS_URL, headers=admin, json={"bulk_threshold_dkk": 100})
    second = client.post(url, headers=admin, json=payload)
    assert second.status_code == 201, second.text
    assert second.json()["is_hit"] is True


# ===========================================================================
# RBAC
# ===========================================================================


@pytest.mark.parametrize(
    ("method", "url", "body"),
    [
        ("get", OVERVIEW_URL, None),
        ("get", SETTINGS_URL, None),
        ("patch", SETTINGS_URL, {"vault_aging_days": 1}),
    ],
)
def test_endpoints_require_admin(client, clean_db, customer_id, token_factory, auth_header,
                                 db_pool, method, url, body):
    kwargs = {"json": body} if body is not None else {}
    assert getattr(client, method)(url, **kwargs).status_code == 401
    customer = auth_header(token_factory(customer_id, "CUSTOMER"))
    assert getattr(client, method)(url, headers=customer, **kwargs).status_code == 403
    assert read_settings_row(db_pool)["vault_aging_days"] == 60
