"""T092 integration tests: 29 active PackMedOs sets, ``is_active`` filter,
and ``PATCH /api/v1/catalog/sets/{set_code}`` (US3, US5).
"""

from __future__ import annotations

from vault.persistence import db

CATALOG_SETS = "/api/v1/catalog/sets"
CATALOG_CARDS = "/api/v1/catalog/cards"


def test_seeded_card_sets_have_29_active_and_sv4pt5_inactive(client, admin_token, auth_header):
    h = auth_header(admin_token)
    all_res = client.get(CATALOG_SETS, headers=h)
    assert all_res.status_code == 200, all_res.text
    all_sets = all_res.json()
    assert len(all_sets) == 30

    active_res = client.get(CATALOG_SETS, params={"active_only": "true"}, headers=h)
    assert active_res.status_code == 200, active_res.text
    active_sets = active_res.json()
    assert len(active_sets) == 29
    assert all(s["is_active"] is True for s in active_sets)

    by_code = {s["set_code"]: s for s in all_sets}
    assert by_code["sv4pt5"]["is_active"] is False
    assert by_code["sv3pt5"]["is_active"] is True
    assert by_code["me6"]["is_active"] is True
    assert by_code["swsh12pt5"]["is_active"] is True


def test_patch_catalog_set_toggles_is_active_preserves_cards_and_survives_schema_rerun(
    client, db_pool, admin_token, customer_token, auth_header
):
    # RBAC checks
    assert client.patch(f"{CATALOG_SETS}/sv3pt5", json={"is_active": False}).status_code == 401
    assert (
        client.patch(
            f"{CATALOG_SETS}/sv3pt5",
            headers=auth_header(customer_token),
            json={"is_active": False},
        ).status_code
        == 403
    )

    h = auth_header(admin_token)
    # Unknown set_code -> 404
    assert client.patch(f"{CATALOG_SETS}/nonexistent999", headers=h, json={"is_active": False}).status_code == 404

    # Deactivate sv3pt5
    off = client.patch(f"{CATALOG_SETS}/sv3pt5", headers=h, json={"is_active": False})
    assert off.status_code == 200, off.text
    assert off.json()["set_code"] == "sv3pt5"
    assert off.json()["is_active"] is False

    # Excluded from ?active_only=true, still present in full list
    active_codes = {s["set_code"] for s in client.get(CATALOG_SETS, params={"active_only": "true"}, headers=h).json()}
    assert "sv3pt5" not in active_codes
    assert len(active_codes) == 28

    # Cards from inactive set remain in PostgreSQL card_catalog!
    cards_res = client.get(CATALOG_CARDS, params={"set_code": "sv3pt5"}, headers=h)
    assert cards_res.status_code == 200
    assert len(cards_res.json()) > 0

    # Re-running schema startup preserves admin's toggle (persisted across restarts)
    db.run_schema(db_pool)
    after_restart = {
        s["set_code"]: s["is_active"]
        for s in client.get(CATALOG_SETS, headers=h).json()
    }
    assert after_restart["sv3pt5"] is False

    # Re-activate sv4pt5
    on = client.patch(f"{CATALOG_SETS}/sv4pt5", headers=h, json={"is_active": True})
    assert on.status_code == 200
    assert on.json()["is_active"] is True
