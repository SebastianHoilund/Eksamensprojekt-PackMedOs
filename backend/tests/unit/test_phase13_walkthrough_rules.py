"""T074 Phase 13 unit tests: Energy set-lock exemption, per-line set inference
and per-bag set-lock precedence (spec.md Session 2026-12-03, FR-001, FR-006).

Written test-first. Expected red state until T077 adds to
``vault.domain.rules``:

  * ``ENERGY_SET_CODE == "ENERGY"``
  * ``enforce_set_lock(card_set_code, active_set_code, *, enforce=True)`` lets
    basic Energy cards (``set_code == "ENERGY"``, any case) through every lock.
  * ``infer_line_set_code(title: str) -> str | None`` — set code of ONE product title.
  * ``parse_order_line_items(line_items) -> tuple[OrderLine, ...]`` — one
    ``OrderLine(product_title, set_code, pack_count)`` per Shopify line item.
  * ``resolve_active_set_code(order_set_code, override_set_code=None, *, bag_set_code=None)``
    with precedence ``override → bag.set_code → order.set_code → "ALL"``.

Choices the spec leaves open, pinned down here:
  * A bag whose own ``set_code`` is ``"ALL"`` locks to ``ALL`` (an explicit
    mystery/custom bag), it does not fall back to the order's set.
  * A blank / ``None`` bag set code means "not set" and falls back to the order.
  * Line items are kept in the order Shopify sent them; equal titles are not merged.
"""

from __future__ import annotations

import pytest

from vault.domain.errors import ConflictError, ValidationError
from vault.domain.models import ALL_SETS, IncomingLineItem, OrderLine
from vault.domain.rules import (
    ENERGY_SET_CODE,
    enforce_set_lock,
    infer_line_set_code,
    infer_order_set_code,
    parse_order_line_items,
    resolve_active_set_code,
)


def line(title: str, quantity: int = 1) -> IncomingLineItem:
    return IncomingLineItem(title=title, quantity=quantity)


# ---------------------------------------------------------------------------
# Energy exemption (D2)
# ---------------------------------------------------------------------------


def test_energy_set_code_constant():
    assert ENERGY_SET_CODE == "ENERGY"


@pytest.mark.parametrize("active", ["sv3pt5", "sv7", "sv8", "sv6", "sv4pt5", ALL_SETS])
@pytest.mark.parametrize("energy", ["ENERGY", "energy", " Energy "])
def test_energy_cards_pass_every_set_lock(energy, active):
    enforce_set_lock(energy, active)  # must not raise


def test_energy_exemption_does_not_open_the_lock_for_other_sets():
    enforce_set_lock("ENERGY", "sv3pt5")
    with pytest.raises(ConflictError):
        enforce_set_lock("sv7", "sv3pt5")
    with pytest.raises(ConflictError):
        enforce_set_lock("ENERGY-sv7", "sv3pt5")  # only the exact Energy set is exempt


def test_energy_exemption_still_validates_blank_input():
    with pytest.raises(ValidationError):
        enforce_set_lock("ENERGY", "")
    with pytest.raises(ValidationError):
        enforce_set_lock("", "sv3pt5")


# ---------------------------------------------------------------------------
# infer_line_set_code / parse_order_line_items (FR-001)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("Pokémon 151 Booster Pack", "sv3pt5"),
        ("Stellar Crown Booster Pack", "sv7"),
        ("Surging Sparks Booster Pack", "sv8"),
        ("Twilight Masquerade Booster Pack", "sv6"),
        ("Paldean Fates Booster Pack", "sv4pt5"),
        ("  POKEMON   151 booster pack ", "sv3pt5"),
        ("Mystery Booster Pack", None),
        ("Card Sleeves", None),
        ("", None),
    ],
)
def test_infer_line_set_code(title, expected):
    assert infer_line_set_code(title) == expected


def test_parse_mixed_set_order_keeps_one_line_per_item_with_its_own_set():
    items = (
        line("Pokémon 151 Booster Pack", 2),
        line("Surging Sparks Booster Pack", 1),
        line("Mystery Booster Pack", 3),
    )
    parsed = parse_order_line_items(items)
    assert parsed == (
        OrderLine(product_title="Pokémon 151 Booster Pack", set_code="sv3pt5", pack_count=2),
        OrderLine(product_title="Surging Sparks Booster Pack", set_code="sv8", pack_count=1),
        OrderLine(product_title="Mystery Booster Pack", set_code=None, pack_count=3),
    )
    assert sum(p.pack_count for p in parsed) == 6
    # the order as a whole is still mixed (no single order-level set lock)
    assert infer_order_set_code(items) is None


def test_parse_sanitises_titles_and_keeps_duplicate_lines():
    parsed = parse_order_line_items(
        (line("  Stellar   Crown Booster Pack ", 1), line("Stellar Crown Booster Pack", 4))
    )
    assert [p.product_title for p in parsed] == [
        "Stellar Crown Booster Pack",
        "Stellar Crown Booster Pack",
    ]
    assert [p.pack_count for p in parsed] == [1, 4]
    assert {p.set_code for p in parsed} == {"sv7"}


@pytest.mark.parametrize(
    "items",
    [
        (),                                     # nothing ordered
        (line("Pokémon 151 Booster Pack", 0),),  # zero packs
        (line("Pokémon 151 Booster Pack", -1),),
        (line("   ", 1),),                      # blank title
    ],
)
def test_parse_rejects_invalid_lines(items):
    with pytest.raises(ValidationError):
        parse_order_line_items(items)


# ---------------------------------------------------------------------------
# resolve_active_set_code precedence: override → bag → order → ALL (FR-006)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("order_set", "bag_set", "expected"),
    [
        ("sv3pt5", "sv8", "sv8"),        # bag wins over order (mixed order, one set per bag)
        (None, "sv7", "sv7"),            # mixed order (no order set) still locks via bag
        ("sv3pt5", None, "sv3pt5"),      # bag without own set falls back to the order
        ("sv3pt5", "  ", "sv3pt5"),      # blank bag set = not set
        (None, None, ALL_SETS),          # nothing known -> ALL
        ("sv3pt5", "ALL", ALL_SETS),     # explicit custom/mystery bag
        ("sv3pt5", "all", ALL_SETS),
    ],
)
def test_bag_set_code_precedence(order_set, bag_set, expected):
    assert resolve_active_set_code(order_set, bag_set_code=bag_set) == expected


def test_override_still_wins_over_bag_and_order():
    assert resolve_active_set_code("sv3pt5", "sv6", bag_set_code="sv8") == "sv6"
    assert resolve_active_set_code("sv3pt5", "ALL", bag_set_code="sv8") == ALL_SETS


def test_existing_two_argument_calls_are_unchanged():
    assert resolve_active_set_code("sv3pt5") == "sv3pt5"
    assert resolve_active_set_code(None) == ALL_SETS
    assert resolve_active_set_code("sv3pt5", "sv7") == "sv7"


# ===========================================================================
# T081: local MJPEG live preview (scanner_adapter/preview_server.py, D3)
#
# The preview is pure stdlib and lives on the scanner side of the AGPL-3.0
# process boundary; these tests import it the same way the US3 scanner tests do.
# ===========================================================================

import importlib  # noqa: E402
import json  # noqa: E402
import sys  # noqa: E402
import urllib.error  # noqa: E402
import urllib.request  # noqa: E402
from pathlib import Path  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[3]


def _scanner_module(name: str):
    for base in (REPO_ROOT, Path(__file__).resolve().parents[2], Path("/")):
        if (base / "scanner_adapter" / "preview_server.py").is_file():
            if str(base) not in sys.path:
                sys.path.insert(0, str(base))
            break
    try:
        return importlib.import_module(f"scanner_adapter.{name}")
    except ModuleNotFoundError as exc:
        pytest.fail(f"scanner_adapter.{name} not importable: {exc}")


@pytest.fixture(scope="module")
def preview():
    return _scanner_module("preview_server")


def test_mjpeg_part_framing(preview):
    part = preview.mjpeg_part(b"\xff\xd8JPEG\xff\xd9")
    assert part == (
        b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: 8\r\n\r\n"
        b"\xff\xd8JPEG\xff\xd9\r\n"
    )
    with pytest.raises(ValueError):
        preview.mjpeg_part(b"")


@pytest.mark.parametrize(
    ("origin", "allowed"),
    [
        ("http://localhost:8080", True),
        ("http://127.0.0.1:8080", True),
        ("http://localhost", True),
        ("https://localhost:8080", False),
        ("http://evil.example", False),
        ("http://localhost.evil.example", False),
        ("http://127.0.0.1:8080.evil", False),
        (None, False),
        ("", False),
    ],
)
def test_cors_only_for_same_machine_origins(preview, origin, allowed):
    assert preview.is_allowed_origin(origin) is allowed


def test_status_payload_and_overlay_label(preview):
    payload = preview.build_status_payload(
        status="PENDING_CONFIRMATION", streak=2, required_frames=3,
        active_bag_id=7, active_set_code="sv3pt5", candidate_univ_kort_id="sv3pt5-199",
    )
    assert payload["streak"] == 2 and payload["active_bag_id"] == 7
    assert json.loads(json.dumps(payload)) == payload  # JSON-safe
    assert preview.overlay_label(payload) == "PENDING_CONFIRMATION 2/3 sv3pt5-199 | set sv3pt5"


def test_preview_state_publish_and_wait(preview):
    state = preview.PreviewState()
    assert state.wait_for_frame(0, timeout=0.01) == (0, None)
    payload = preview.build_status_payload(
        status="REJECTED_BLUR", streak=0, required_frames=3, active_bag_id=None,
        active_set_code="ALL",
    )
    state.publish(b"jpg-1", payload)
    state.publish(None, {**payload, "status": "REJECTED_NO_CARD"})  # status-only update
    assert state.wait_for_frame(0, timeout=0.01) == (1, b"jpg-1")
    snapshot = state.status()
    assert snapshot["status"] == "REJECTED_NO_CARD"
    assert snapshot["frame_seq"] == 1


def test_preview_server_refuses_non_loopback_hosts(preview):
    with pytest.raises(ValueError):
        preview.PreviewServer(preview.PreviewState(), port=0, host="0.0.0.0")


def test_preview_server_serves_status_and_mjpeg_on_loopback(preview):
    state = preview.PreviewState()
    state.publish(
        b"\xff\xd8frame\xff\xd9",
        preview.build_status_payload(
            status="CONFIRMED", streak=3, required_frames=3, active_bag_id=4,
            active_set_code="sv8", last_registered="sv8-057",
        ),
    )
    with preview.PreviewServer(state, port=0) as server:
        base = f"http://127.0.0.1:{server.port}"

        req = urllib.request.Request(f"{base}/status", headers={"Origin": "http://localhost:8080"})
        with urllib.request.urlopen(req, timeout=5) as res:
            assert res.headers["Access-Control-Allow-Origin"] == "http://localhost:8080"
            body = json.loads(res.read())
        assert body["status"] == "CONFIRMED" and body["last_registered"] == "sv8-057"

        evil = urllib.request.Request(f"{base}/status", headers={"Origin": "http://evil.example"})
        with urllib.request.urlopen(evil, timeout=5) as res:
            assert res.headers.get("Access-Control-Allow-Origin") is None

        server._httpd.max_parts = 1  # end the endless stream after one frame
        with urllib.request.urlopen(f"{base}/stream.mjpg", timeout=5) as res:
            assert res.headers["Content-Type"] == "multipart/x-mixed-replace; boundary=frame"
            assert res.read() == preview.mjpeg_part(b"\xff\xd8frame\xff\xd9")

        with pytest.raises(urllib.error.HTTPError) as missing:
            urllib.request.urlopen(f"{base}/other", timeout=5)
        assert missing.value.code == 404


def test_scanner_client_side_set_filter_keeps_energy_cards():
    pipeline_mod = _scanner_module("pipeline")
    C = pipeline_mod.CatalogCandidate
    cards = (
        C("sv3pt5-001", "Bulbasaur", "sv3pt5", "001"),
        C("sv7-001", "Bulbasaur", "sv7", "001"),
        C("sve-001", "Basic Grass Energy", "ENERGY", "001"),
    )
    kept = pipeline_mod.SetLockedScannerPipeline._filter_to_set(cards, "sv3pt5")
    assert [c.univ_kort_id for c in kept] == ["sv3pt5-001", "sve-001"]


def test_preview_port_requires_camera_mode():
    adapter = _scanner_module("collectorvision_adapter")
    with pytest.raises(SystemExit):
        adapter.main(["--simulate", "sv3pt5-199", "--preview-port", "8090"])
    args = adapter.build_arg_parser().parse_args(["--camera", "0", "--preview-port", "8090"])
    assert args.preview_port == 8090
