"""T090 tests: Mega Evolution — Delta Reign (``me6``) in catalog_sync and bundled snapshots."""

from __future__ import annotations

import json

from vault.persistence.catalog_sync import (
    DATA_PATH,
    SET_PAD_WIDTH,
    SETS_DATA_PATH,
    SUPPORTED_SETS,
)


def test_me6_is_registered_in_supported_sets_and_pad_width():
    assert "me6" in SUPPORTED_SETS
    assert SET_PAD_WIDTH["me6"] == 3


def test_me6_is_present_in_bundled_card_sets_and_catalog_snapshots():
    card_sets = json.loads(SETS_DATA_PATH.read_text(encoding="utf-8"))
    me6_meta = next((s for s in card_sets if s["set_code"] == "me6"), None)
    assert me6_meta == {
        "set_code": "me6",
        "name": "Delta Reign",
        "series": "Mega Evolution",
        "printed_total": 103,
        "is_active": True,
    }

    catalog_cards = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    me6_cards = [c for c in catalog_cards if c["set_code"] == "me6"]
    assert len(me6_cards) >= 103
    assert all(c["univ_kort_id"].startswith("me6-") for c in me6_cards)
