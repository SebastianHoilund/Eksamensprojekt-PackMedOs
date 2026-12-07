"""T092 unit tests: 29 active PackMedOs sets + inactive legacy set (sv4pt5) in catalog_sync."""

from __future__ import annotations

import json

from vault.persistence.catalog_sync import (
    ACTIVE_PACKMEDOS_SETS,
    DATA_PATH,
    INACTIVE_LEGACY_SETS,
    SETS_DATA_PATH,
    SUPPORTED_SETS,
)

EXPECTED_29_ACTIVE = {
    "sv3pt5", "swsh12pt5", "zsv10pt5", "me2pt5", "swsh9", "rsv10pt5", "sv8pt5",
    "pgo", "swsh6", "swsh12", "me55", "me2", "sv2", "swsh3", "sv10", "sv6",
    "sv8", "sv7", "sv6pt5", "sv4", "sv3", "me1", "me5", "me6", "sv1", "sv9",
    "me4", "me3", "sv5",
}


def test_supported_sets_contains_29_active_packmedos_sets_and_inactive_sv4pt5():
    assert len(ACTIVE_PACKMEDOS_SETS) == 29
    assert set(ACTIVE_PACKMEDOS_SETS) == EXPECTED_29_ACTIVE
    assert "sv4pt5" in INACTIVE_LEGACY_SETS
    assert "sv4pt5" not in ACTIVE_PACKMEDOS_SETS
    assert set(SUPPORTED_SETS) == EXPECTED_29_ACTIVE | set(INACTIVE_LEGACY_SETS)


def test_bundled_snapshots_have_exact_30_sets_and_cards_for_each():
    sets = json.loads(SETS_DATA_PATH.read_text(encoding="utf-8"))
    by_code = {s["set_code"]: s for s in sets}
    assert set(by_code) == set(SUPPORTED_SETS)

    active_codes = {s["set_code"] for s in sets if s.get("is_active") is True}
    inactive_codes = {s["set_code"] for s in sets if s.get("is_active") is False}
    assert active_codes == EXPECTED_29_ACTIVE
    assert inactive_codes == {"sv4pt5"}

    cards = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    card_sets_present = {c["set_code"] for c in cards}
    assert card_sets_present == set(SUPPORTED_SETS)
