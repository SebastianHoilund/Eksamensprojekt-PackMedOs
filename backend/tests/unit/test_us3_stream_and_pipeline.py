"""US3 unit tests: Decimal bulk/hit rules, 30-min cache TTL, EUR->DKK conversion,
set-lock rules, and standalone 4-step scanner pipeline (FR-006, FR-007a-c, FR-008,
FR-009, FR-010, SC-009, Constitution Principle IX).

Written test-first from spec.md (US3), research.md (R3, R4, R8),
contracts/external-integrations.md (§2, §3), and contracts/swagger.json.
Expected red state until T038 (``vault.domain.rules``) and T044
(``scanner_adapter.pipeline``) are implemented.

Interfaces locked here (implement them as written):

1. ``vault.domain.rules`` (pure stdlib, T038):
   * ``PRICE_CACHE_TTL_SECONDS = 1800``
   * ``classify_is_hit(price_dkk: Decimal | None, threshold_dkk: Decimal = Decimal("10.00"), *, is_hit_override: bool | None = None) -> bool``
       - ``price_dkk`` and ``threshold_dkk`` MUST be finite ``Decimal`` values
         (never ``float`` or ``bool``; ``price_dkk`` may be ``None``). Invalid types
         or negative values raise ``ValidationError``.
       - If ``is_hit_override`` is not ``None``, returns ``bool(is_hit_override)``
         (rejecting non-``bool`` with ``ValidationError``).
       - If ``price_dkk is None`` (and no override), returns ``False``.
       - Otherwise returns ``price_dkk >= threshold_dkk`` (``9.99`` -> ``False``,
         ``10.00`` -> ``True``, ``10.01`` -> ``True``).
   * ``is_price_cache_fresh(price_updated_at: datetime | None, now: datetime | None = None, *, ttl_seconds: int = PRICE_CACHE_TTL_SECONDS) -> bool``
       - ``None`` is stale (``False``).
       - Both ``price_updated_at`` and ``now`` (defaults to ``datetime.now(timezone.utc)``)
         must be timezone-aware ``datetime`` instances; naive datetimes or
         ``ttl_seconds <= 0`` raise ``ValidationError``.
       - Fresh iff ``(now - price_updated_at) <= timedelta(seconds=ttl_seconds)``
         (exact 1800 s is fresh; > 1800 s is stale; slight positive DB clock skew is fresh).
   * ``convert_eur_to_dkk(eur_amount: Decimal, rate: Decimal = Decimal("7.46")) -> Decimal``
       - Both arguments must be finite ``Decimal`` instances (never ``float``/``bool``),
         with ``eur_amount >= 0`` and ``rate > 0``; otherwise raises ``ValidationError``.
       - Returns ``(eur_amount * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)``.
   * ``resolve_active_set_code(order_set_code: str | None, override_set_code: str | None = None) -> str``
       - If ``override_set_code`` is not ``None``: sanitizes/trims it, raises
         ``ValidationError`` if blank, returns ``ALL_SETS`` (``"ALL"``) if
         case-insensitively ``"all"``, else returns the trimmed code.
       - Otherwise: if ``order_set_code`` is ``None`` or blank, returns ``ALL_SETS``;
         if case-insensitively ``"all"``, returns ``ALL_SETS``; else returns the
         trimmed ``order_set_code``.
   * ``enforce_set_lock(card_set_code: str, active_set_code: str, *, enforce: bool = True) -> None``
       - Trims both codes; blank ``card_set_code`` or ``active_set_code`` raises
         ``ValidationError``.
       - No-op when ``not enforce`` or ``active_set_code`` is ``"ALL"`` (case-insensitive).
       - Raises ``ConflictError`` (HTTP 409) when ``card_set_code != active_set_code``.

2. ``scanner_adapter.pipeline`` (pure Python stdlib, AGPL-isolated, T044):
   * Constants: ``ALL_SETS = "ALL"``, ``DEWARPED_SIZE = (252, 352)``,
     ``DEFAULT_MIN_SHARPNESS = 100.0``, ``DEFAULT_REQUIRED_FRAMES = 3``,
     ``DEFAULT_MIN_VISUAL_CONFIDENCE = 0.85``.
   * ``PipelineStatus(StrEnum)``:
     ``PAUSED_NO_ACTIVE_BAG``, ``REJECTED_NO_CARD``, ``REJECTED_BLUR``,
     ``PENDING_CONFIRMATION``, ``CONFIRMED``, ``ALREADY_CONFIRMED``,
     ``MANUAL_REQUIRED``.
   * Frozen dataclasses:
     - ``StreamState(active_bag_id: int | None, active_set_code: str = "ALL")``
     - ``CatalogCandidate(univ_kort_id: str, name: str, set_code: str, card_number: str, variant: str = "NORMAL")``
     - ``VisualMatch(univ_kort_id: str, confidence: float)``
     - ``FrameObservation(card_isolated: bool = True, sharpness_score: float = 150.0, dewarped_size: tuple[int, int] = (252, 352), ocr_text: str | None = None, ocr_name: str | None = None, visual_embedding: tuple[float, ...] | None = None)``
     - ``PipelineDecision(status: PipelineStatus, confirmed_univ_kort_id: str | None = None, candidate_univ_kort_id: str | None = None, streak: int = 0, matched_via: str | None = None, manual_candidates: tuple[CatalogCandidate, ...] = (), registration_payload: dict[str, object] | None = None)``
   * Pure helpers:
     - ``is_frame_sharp(sharpness_score: float, min_sharpness: float = DEFAULT_MIN_SHARPNESS) -> bool``
     - ``parse_collector_number(ocr_text: str | None) -> str | None``
       Extracts ``X`` from ``X/Y`` collector numbers (e.g. ``"045/165"`` -> ``"045"``,
       ``"4/165"`` -> ``"004"`` zero-padded to denominator width when both sides are
       digits and ``len(X) < len(Y)``, ``"199/165"`` -> ``"199"``, ``"TG01/TG30"`` ->
       ``"TG01"``); returns ``None`` if no ``X/Y`` collector number is present.
     - ``cosine_similarity(vec_a: Sequence[float], vec_b: Sequence[float]) -> float``
   * ``SetLockedScannerPipeline(catalog_lookup, *, visual_matcher=None, required_frames=3, min_sharpness=100.0, min_visual_confidence=0.85)``
     with ``process_frame(frame: FrameObservation, stream_state: StreamState) -> PipelineDecision``
     and ``reset() -> None``.
"""

from __future__ import annotations

import ast
import importlib
import math
import sys
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import pytest

from vault.domain.errors import ConflictError, ValidationError
from vault.domain.models import ALL_SETS

REPO_ROOT = Path(__file__).resolve().parents[3]
BACKEND_SRC = Path(__file__).resolve().parents[2] / "src"
UTC_NOW = datetime(2026, 12, 2, 12, 0, 0, tzinfo=timezone.utc)


# ---------------------------------------------------------------------------
# Lazy module loaders so T038 and T044 can turn green independently
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def us3_rules():
    from vault.domain import rules

    required = (
        "PRICE_CACHE_TTL_SECONDS",
        "classify_is_hit",
        "is_price_cache_fresh",
        "convert_eur_to_dkk",
        "resolve_active_set_code",
        "enforce_set_lock",
    )
    missing = [name for name in required if not hasattr(rules, name)]
    if missing:
        pytest.fail(f"vault.domain.rules is missing US3 symbols (T038): {missing}")
    return rules


@pytest.fixture(scope="module")
def pipeline_mod():
    for base in (REPO_ROOT, Path(__file__).resolve().parents[2], Path("/")):
        if (base / "scanner_adapter" / "pipeline.py").is_file():
            if str(base) not in sys.path:
                sys.path.insert(0, str(base))
            break
    try:
        return importlib.import_module("scanner_adapter.pipeline")
    except ModuleNotFoundError as exc:
        pytest.fail(f"scanner_adapter.pipeline not implemented yet (T044): {exc}")


# ===========================================================================
# PART 1 — Pure Domain Rules (vault.domain.rules, T038)
# ===========================================================================


# --- Decimal bulk/hit classification (FR-010, Principle IX) ----------------


@pytest.mark.parametrize(
    ("price_dkk", "threshold_dkk", "expected"),
    [
        # Exact boundary triad mandated by T036 around default 10.00 DKK
        (Decimal("9.99"), Decimal("10.00"), False),
        (Decimal("10.00"), Decimal("10.00"), True),
        (Decimal("10.01"), Decimal("10.00"), True),
        # Representative seed catalog prices (Bulbasaur 1.50, Mew ex 25.00, Charizard ex 850.00)
        (Decimal("0.00"), Decimal("10.00"), False),
        (Decimal("1.50"), Decimal("10.00"), False),
        (Decimal("25.00"), Decimal("10.00"), True),
        (Decimal("850.00"), Decimal("10.00"), True),
        # Admin-configured custom threshold (US3 scenario 7)
        (Decimal("24.99"), Decimal("25.00"), False),
        (Decimal("25.00"), Decimal("25.00"), True),
        (Decimal("25.01"), Decimal("25.00"), True),
        # Zero threshold (minimum allowed by DB CHECK and OpenAPI)
        (Decimal("0.00"), Decimal("0.00"), True),
    ],
)
def test_classify_is_hit_decimal_boundaries(us3_rules, price_dkk, threshold_dkk, expected):
    assert us3_rules.classify_is_hit(price_dkk, threshold_dkk) is expected


def test_classify_is_hit_uses_default_10_dkk_threshold(us3_rules):
    assert us3_rules.classify_is_hit(Decimal("9.99")) is False
    assert us3_rules.classify_is_hit(Decimal("10.00")) is True
    assert us3_rules.classify_is_hit(Decimal("10.01")) is True


def test_classify_is_hit_unknown_price_and_manual_override(us3_rules):
    # Unknown price (pricing outage + uncached manual card) defaults to False (bulk)
    assert us3_rules.classify_is_hit(None, Decimal("10.00")) is False
    # Explicit manual override (FR-008) wins in both directions, with or without price
    assert us3_rules.classify_is_hit(None, Decimal("10.00"), is_hit_override=True) is True
    assert us3_rules.classify_is_hit(None, Decimal("10.00"), is_hit_override=False) is False
    assert us3_rules.classify_is_hit(Decimal("2.00"), Decimal("10.00"), is_hit_override=True) is True
    assert us3_rules.classify_is_hit(Decimal("850.00"), Decimal("10.00"), is_hit_override=False) is False


@pytest.mark.parametrize(
    ("bad_price", "bad_threshold"),
    [
        (10.0, Decimal("10.00")),               # binary float forbidden (Principle IX)
        (Decimal("10.00"), 10.0),               # binary float threshold forbidden
        (True, Decimal("10.00")),               # bool is not a price
        ("10.00", Decimal("10.00")),            # unparsed string rejected
        (Decimal("-0.01"), Decimal("10.00")),   # negative price
        (Decimal("10.00"), Decimal("-0.01")),   # negative threshold (spec.md edge case)
        (Decimal("NaN"), Decimal("10.00")),     # non-finite Decimal
        (Decimal("Infinity"), Decimal("10.00")),
    ],
)
def test_classify_is_hit_rejects_floats_negatives_and_non_decimals(
    us3_rules, bad_price, bad_threshold
):
    with pytest.raises(ValidationError):
        us3_rules.classify_is_hit(bad_price, bad_threshold)


# --- 30-minute price cache TTL (FR-009, research.md R4) --------------------


def test_price_cache_ttl_constant_is_30_minutes(us3_rules):
    assert us3_rules.PRICE_CACHE_TTL_SECONDS == 1800


@pytest.mark.parametrize(
    ("delta", "expected"),
    [
        (timedelta(seconds=0), True),
        (timedelta(seconds=1), True),
        (timedelta(seconds=1799), True),
        (timedelta(seconds=1800), True),                        # exact 30m00s boundary is fresh
        (timedelta(seconds=1800, microseconds=1), False),       # just past 30m is stale
        (timedelta(seconds=1801), False),
        (timedelta(hours=2), False),
        (timedelta(milliseconds=-50), True),                    # slight DB NOW() clock skew stays fresh
    ],
)
def test_is_price_cache_fresh_around_30_minute_boundary(us3_rules, delta, expected):
    updated_at = UTC_NOW - delta
    assert us3_rules.is_price_cache_fresh(updated_at, UTC_NOW) is expected


def test_is_price_cache_fresh_treats_null_timestamp_as_stale(us3_rules):
    # Seeded catalog rows start with price_updated_at = NULL
    assert us3_rules.is_price_cache_fresh(None, UTC_NOW) is False


def test_is_price_cache_fresh_handles_non_utc_aware_timezones(us3_rules):
    cph = timezone(timedelta(hours=1))
    # 13:00+01:00 equals 12:00Z -> 29 minutes before 12:29Z (fresh) vs 31 minutes before 12:31Z (stale)
    updated_cph = datetime(2026, 12, 2, 13, 0, 0, tzinfo=cph)
    assert us3_rules.is_price_cache_fresh(updated_cph, UTC_NOW + timedelta(minutes=29)) is True
    assert us3_rules.is_price_cache_fresh(updated_cph, UTC_NOW + timedelta(minutes=31)) is False


def test_is_price_cache_fresh_rejects_naive_datetimes_and_bad_ttl(us3_rules):
    naive = datetime(2026, 12, 2, 12, 0, 0)
    with pytest.raises(ValidationError):
        us3_rules.is_price_cache_fresh(naive, UTC_NOW)
    with pytest.raises(ValidationError):
        us3_rules.is_price_cache_fresh(UTC_NOW, naive)
    with pytest.raises(ValidationError):
        us3_rules.is_price_cache_fresh(UTC_NOW, UTC_NOW, ttl_seconds=0)
    with pytest.raises(ValidationError):
        us3_rules.is_price_cache_fresh(UTC_NOW, UTC_NOW, ttl_seconds=-60)


# --- EUR -> DKK conversion with ROUND_HALF_UP (external-integrations.md §2) -


@pytest.mark.parametrize(
    ("eur", "rate", "expected_dkk"),
    [
        # Canonical Charizard ex example from external-integrations.md §2 & swagger.json:
        # 20.04 * 7.46 = 149.4984 -> 149.50 DKK
        (Decimal("20.04"), Decimal("7.46"), Decimal("149.50")),
        # Zero EUR stays 0.00 with 2 decimal places
        (Decimal("0"), Decimal("7.46"), Decimal("0.00")),
        (Decimal("0.00"), Decimal("7.46"), Decimal("0.00")),
        # Crossing the 10.00 DKK hit threshold: 1.34 * 7.46 = 9.9964 -> 10.00; 1.33 * 7.46 = 9.9218 -> 9.92
        (Decimal("1.34"), Decimal("7.46"), Decimal("10.00")),
        (Decimal("1.33"), Decimal("7.46"), Decimal("9.92")),
        # Half-cent tie-breakers proving ROUND_HALF_UP (not Python's default ROUND_HALF_EVEN):
        # 2.001 * 5.00 = 10.005 -> 10.01 (ROUND_HALF_EVEN would give 10.00)
        (Decimal("2.001"), Decimal("5.00"), Decimal("10.01")),
        # 2.005 * 5.00 = 10.025 -> 10.03 (ROUND_HALF_EVEN would give 10.02)
        (Decimal("2.005"), Decimal("5.00"), Decimal("10.03")),
        # Just below half-way rounds down: 1.00 * 7.444 = 7.444 -> 7.44
        (Decimal("1.00"), Decimal("7.444"), Decimal("7.44")),
    ],
)
def test_convert_eur_to_dkk_exact_decimal_round_half_up(us3_rules, eur, rate, expected_dkk):
    result = us3_rules.convert_eur_to_dkk(eur, rate)
    assert isinstance(result, Decimal)
    assert result == expected_dkk
    assert result.as_tuple().exponent == -2


def test_convert_eur_to_dkk_defaults_to_7_46_rate(us3_rules):
    assert us3_rules.convert_eur_to_dkk(Decimal("20.04")) == Decimal("149.50")


@pytest.mark.parametrize(
    ("bad_eur", "bad_rate"),
    [
        (20.04, Decimal("7.46")),               # float EUR rejected
        (Decimal("20.04"), 7.46),               # float rate rejected
        (True, Decimal("7.46")),                # bool rejected
        ("20.04", Decimal("7.46")),             # str rejected
        (Decimal("-0.01"), Decimal("7.46")),    # negative EUR
        (Decimal("1.00"), Decimal("0")),        # zero rate
        (Decimal("1.00"), Decimal("-7.46")),    # negative rate
        (Decimal("NaN"), Decimal("7.46")),
        (Decimal("1.00"), Decimal("Infinity")),
    ],
)
def test_convert_eur_to_dkk_rejects_invalid_inputs(us3_rules, bad_eur, bad_rate):
    with pytest.raises(ValidationError):
        us3_rules.convert_eur_to_dkk(bad_eur, bad_rate)


# --- Set-lock resolution & enforcement (FR-006, SC-009) --------------------


@pytest.mark.parametrize(
    ("order_set", "override_set", "expected"),
    [
        ("sv3pt5", None, "sv3pt5"),             # auto-prefilled from order
        ("  sv7  ", None, "sv7"),               # whitespace trimmed
        (None, None, ALL_SETS),                 # mixed/unknown order falls back to "ALL"
        ("", None, ALL_SETS),
        ("sv3pt5", "sv7", "sv7"),               # streamer manual override wins
        ("sv3pt5", "ALL", ALL_SETS),            # explicit "All Sets / Auto"
        ("sv3pt5", "all", ALL_SETS),            # case-insensitive "all" -> "ALL"
    ],
)
def test_resolve_active_set_code(us3_rules, order_set, override_set, expected):
    assert us3_rules.resolve_active_set_code(order_set, override_set) == expected


@pytest.mark.parametrize("blank_override", ["", "   ", "\t\n"])
def test_resolve_active_set_code_rejects_blank_explicit_override(us3_rules, blank_override):
    with pytest.raises(ValidationError):
        us3_rules.resolve_active_set_code("sv3pt5", blank_override)


def test_enforce_set_lock_allows_matching_set_all_sets_and_unforced(us3_rules):
    us3_rules.enforce_set_lock("sv3pt5", "sv3pt5")
    us3_rules.enforce_set_lock("sv7", ALL_SETS)
    us3_rules.enforce_set_lock("sv7", "all")
    # Manual registration with enforce_set_lock=False allows cross-set cards
    us3_rules.enforce_set_lock("sv7", "sv3pt5", enforce=False)


def test_enforce_set_lock_rejects_cross_set_card_with_conflict(us3_rules):
    with pytest.raises(ConflictError):
        us3_rules.enforce_set_lock("sv7", "sv3pt5")


@pytest.mark.parametrize(("card_set", "active_set"), [("", "sv3pt5"), ("sv3pt5", "   ")])
def test_enforce_set_lock_rejects_blank_codes(us3_rules, card_set, active_set):
    with pytest.raises(ValidationError):
        us3_rules.enforce_set_lock(card_set, active_set)


# ===========================================================================
# PART 2 — Standalone 4-Step Set-Locked Scanner Pipeline (T044)
# ===========================================================================


@pytest.fixture
def seed_catalog(pipeline_mod):
    """Representative catalog spanning sv3pt5 and sv7 (including Bulbasaur #001 reprint)."""
    C = pipeline_mod.CatalogCandidate
    return (
        C("sv3pt5-001", "Bulbasaur", "sv3pt5", "001", "NORMAL"),
        C("sv3pt5-004", "Charmander", "sv3pt5", "004", "NORMAL"),
        C("sv3pt5-025", "Pikachu", "sv3pt5", "025", "NORMAL"),
        C("sv3pt5-199", "Charizard ex", "sv3pt5", "199", "NORMAL"),
        C("sv7-001", "Bulbasaur", "sv7", "001", "NORMAL"),
        C("sv7-142", "Terapagos ex", "sv7", "142", "NORMAL"),
    )


@pytest.fixture
def recording_lookup(seed_catalog):
    """Fake HTTP ``GET /api/v1/catalog/cards?set_code=...&card_number=...``."""
    calls: list[tuple[str | None, str | None]] = []

    def lookup(set_code: str | None, card_number: str | None):
        calls.append((set_code, card_number))
        return [
            c
            for c in seed_catalog
            if (set_code is None or c.set_code == set_code)
            and (card_number is None or c.card_number == card_number)
        ]

    lookup.calls = calls  # type: ignore[attr-defined]
    return lookup


# --- Step 2 helpers: sharpness gate & collector-number OCR parser ----------


@pytest.mark.parametrize(
    ("score", "expected"),
    [
        (0.0, False),
        (99.9, False),
        (100.0, True),       # exact default threshold boundary
        (100.1, True),
        (250.0, True),
        (float("nan"), False),
    ],
)
def test_is_frame_sharp_boundary(pipeline_mod, score, expected):
    assert pipeline_mod.is_frame_sharp(score) is expected


@pytest.mark.parametrize(
    ("ocr_text", "expected"),
    [
        ("045/165", "045"),
        ("001/165", "001"),
        ("4/165", "004"),                                   # leading zeros restored from denominator width
        ("25/165", "025"),
        ("199/165", "199"),                                 # secret rare above set count
        ("Illus. AKIRA EGAWA  199 / 165 ★", "199"),         # embedded in card footer text
        ("12/99", "12"),                                    # 2-digit set total keeps 2 digits
        ("TG01/TG30", "TG01"),                              # subset prefix preserved
        ("SVIEN095/091", "095"),                            # OCR glued set code onto the number
        ("SV1EN 4/165", "004"),
        (None, None),
        ("", None),
        ("   ", None),
        ("Charizard ex", None),                             # card title alone is not a collector number
        ("BASIC   HP 70", None),                            # header text must not produce false number "70"
        ("©2023 Pokémon", None),                            # copyright year must not match
        ("???/???", None),
    ],
)
def test_parse_collector_number(pipeline_mod, ocr_text, expected):
    assert pipeline_mod.parse_collector_number(ocr_text) == expected


def test_cosine_similarity_properties(pipeline_mod):
    assert math.isclose(pipeline_mod.cosine_similarity((1.0, 0.0, 0.0), (1.0, 0.0, 0.0)), 1.0)
    assert math.isclose(pipeline_mod.cosine_similarity((3.0, 4.0), (6.0, 8.0)), 1.0)
    assert math.isclose(pipeline_mod.cosine_similarity((1.0, 0.0), (0.0, 1.0)), 0.0)
    assert math.isclose(pipeline_mod.cosine_similarity((1.0, 0.0), (-1.0, 0.0)), -1.0)
    assert pipeline_mod.cosine_similarity((0.0, 0.0), (1.0, 2.0)) == 0.0
    with pytest.raises(ValueError):
        pipeline_mod.cosine_similarity((), ())
    with pytest.raises(ValueError):
        pipeline_mod.cosine_similarity((1.0, 2.0), (1.0,))


# --- Step 1: Active bag & set-lock state handling --------------------------


def test_paused_when_no_active_bag_and_makes_no_lookup_calls(pipeline_mod, recording_lookup):
    pipe = pipeline_mod.SetLockedScannerPipeline(recording_lookup)
    state = pipeline_mod.StreamState(active_bag_id=None, active_set_code="sv3pt5")
    frame = pipeline_mod.FrameObservation(sharpness_score=180.0, ocr_text="199/165")

    for _ in range(4):
        decision = pipe.process_frame(frame, state)
        assert decision.status == pipeline_mod.PipelineStatus.PAUSED_NO_ACTIVE_BAG
        assert decision.confirmed_univ_kort_id is None
        assert decision.registration_payload is None

    assert recording_lookup.calls == []


# --- Step 2: Card isolation, 252x352 dewarp & blur rejection (FR-007a) -----


def test_blurry_and_unisolated_frames_are_rejected_without_lookup(pipeline_mod, recording_lookup):
    pipe = pipeline_mod.SetLockedScannerPipeline(recording_lookup)
    state = pipeline_mod.StreamState(active_bag_id=734, active_set_code="sv3pt5")

    no_card = pipeline_mod.FrameObservation(card_isolated=False, sharpness_score=200.0, ocr_text="199/165")
    bad_dewarp = pipeline_mod.FrameObservation(
        card_isolated=True, sharpness_score=200.0, dewarped_size=(200, 300), ocr_text="199/165"
    )
    blurry = pipeline_mod.FrameObservation(card_isolated=True, sharpness_score=65.0, ocr_text="199/165")

    assert pipe.process_frame(no_card, state).status == pipeline_mod.PipelineStatus.REJECTED_NO_CARD
    assert pipe.process_frame(bad_dewarp, state).status == pipeline_mod.PipelineStatus.REJECTED_NO_CARD
    assert pipe.process_frame(blurry, state).status == pipeline_mod.PipelineStatus.REJECTED_BLUR
    assert recording_lookup.calls == []


# --- Step 3 & Step 4: N=3 multi-frame confirmation & strict set lock -------


def test_three_consecutive_sharp_frames_confirm_card_in_locked_set(pipeline_mod, recording_lookup):
    pipe = pipeline_mod.SetLockedScannerPipeline(recording_lookup, required_frames=3)
    state = pipeline_mod.StreamState(active_bag_id=734, active_set_code="sv3pt5")
    frame = pipeline_mod.FrameObservation(sharpness_score=160.0, ocr_text="199/165")

    d1 = pipe.process_frame(frame, state)
    d2 = pipe.process_frame(frame, state)
    d3 = pipe.process_frame(frame, state)

    assert (d1.status, d1.streak, d1.confirmed_univ_kort_id) == (
        pipeline_mod.PipelineStatus.PENDING_CONFIRMATION, 1, None
    )
    assert (d2.status, d2.streak, d2.confirmed_univ_kort_id) == (
        pipeline_mod.PipelineStatus.PENDING_CONFIRMATION, 2, None
    )
    assert d3.status == pipeline_mod.PipelineStatus.CONFIRMED
    assert d3.streak == 3
    assert d3.confirmed_univ_kort_id == "sv3pt5-199"
    assert d3.matched_via == "OCR"
    assert d3.registration_payload == {"univ_kort_id": "sv3pt5-199", "enforce_set_lock": True}
    assert all(call == ("sv3pt5", "199") for call in recording_lookup.calls)


def test_held_card_after_confirmation_does_not_double_register_until_removed(
    pipeline_mod, recording_lookup
):
    pipe = pipeline_mod.SetLockedScannerPipeline(recording_lookup, required_frames=3)
    state = pipeline_mod.StreamState(active_bag_id=734, active_set_code="sv3pt5")
    card_frame = pipeline_mod.FrameObservation(sharpness_score=150.0, ocr_text="199/165")
    empty_frame = pipeline_mod.FrameObservation(card_isolated=False)

    statuses = [pipe.process_frame(card_frame, state).status for _ in range(6)]
    assert statuses == [
        pipeline_mod.PipelineStatus.PENDING_CONFIRMATION,
        pipeline_mod.PipelineStatus.PENDING_CONFIRMATION,
        pipeline_mod.PipelineStatus.CONFIRMED,
        pipeline_mod.PipelineStatus.ALREADY_CONFIRMED,
        pipeline_mod.PipelineStatus.ALREADY_CONFIRMED,
        pipeline_mod.PipelineStatus.ALREADY_CONFIRMED,
    ]

    # Removing the card from camera view clears the latch so a second physical copy can confirm
    assert pipe.process_frame(empty_frame, state).status == pipeline_mod.PipelineStatus.REJECTED_NO_CARD
    second_copy = [pipe.process_frame(card_frame, state).status for _ in range(3)]
    assert second_copy[-1] == pipeline_mod.PipelineStatus.CONFIRMED


def test_inconclusive_frame_keeps_latch_so_held_card_never_double_registers(
    pipeline_mod, recording_lookup
):
    """A MANUAL_REQUIRED frame on a still-isolated card must not clear the duplicate latch."""
    pipe = pipeline_mod.SetLockedScannerPipeline(recording_lookup, required_frames=3)
    state = pipeline_mod.StreamState(active_bag_id=734, active_set_code="sv3pt5")
    card_frame = pipeline_mod.FrameObservation(sharpness_score=150.0, ocr_text="199/165")
    unreadable = pipeline_mod.FrameObservation(sharpness_score=150.0, ocr_text=None)

    statuses = [pipe.process_frame(card_frame, state).status for _ in range(3)]
    assert statuses[-1] == pipeline_mod.PipelineStatus.CONFIRMED

    assert pipe.process_frame(unreadable, state).status == pipeline_mod.PipelineStatus.MANUAL_REQUIRED
    after = [pipe.process_frame(card_frame, state).status for _ in range(4)]
    assert after == [pipeline_mod.PipelineStatus.ALREADY_CONFIRMED] * 4


def test_inconclusive_frame_still_breaks_pending_streak(pipeline_mod, recording_lookup):
    pipe = pipeline_mod.SetLockedScannerPipeline(recording_lookup, required_frames=3)
    state = pipeline_mod.StreamState(active_bag_id=734, active_set_code="sv3pt5")
    card_frame = pipeline_mod.FrameObservation(sharpness_score=150.0, ocr_text="199/165")
    unreadable = pipeline_mod.FrameObservation(sharpness_score=150.0, ocr_text=None)

    assert pipe.process_frame(card_frame, state).streak == 1
    assert pipe.process_frame(card_frame, state).streak == 2
    assert pipe.process_frame(unreadable, state).status == pipeline_mod.PipelineStatus.MANUAL_REQUIRED
    restarted = pipe.process_frame(card_frame, state)
    assert restarted.status == pipeline_mod.PipelineStatus.PENDING_CONFIRMATION
    assert restarted.streak == 1


def test_release_latch_lets_held_card_reconfirm_after_n_fresh_frames(pipeline_mod, recording_lookup):
    pipe = pipeline_mod.SetLockedScannerPipeline(recording_lookup, required_frames=3)
    state = pipeline_mod.StreamState(active_bag_id=734, active_set_code="sv3pt5")
    card_frame = pipeline_mod.FrameObservation(sharpness_score=150.0, ocr_text="199/165")

    assert [pipe.process_frame(card_frame, state).status for _ in range(3)][-1] == (
        pipeline_mod.PipelineStatus.CONFIRMED
    )
    pipe.release_latch()
    assert [pipe.process_frame(card_frame, state).status for _ in range(3)] == [
        pipeline_mod.PipelineStatus.PENDING_CONFIRMATION,
        pipeline_mod.PipelineStatus.PENDING_CONFIRMATION,
        pipeline_mod.PipelineStatus.CONFIRMED,
    ]


def test_blur_or_flicker_resets_multi_frame_streak(pipeline_mod, recording_lookup):
    pipe = pipeline_mod.SetLockedScannerPipeline(recording_lookup, required_frames=3)
    state = pipeline_mod.StreamState(active_bag_id=734, active_set_code="sv3pt5")
    charizard = pipeline_mod.FrameObservation(sharpness_score=150.0, ocr_text="199/165")
    pikachu = pipeline_mod.FrameObservation(sharpness_score=150.0, ocr_text="025/165")
    blurry = pipeline_mod.FrameObservation(sharpness_score=40.0, ocr_text="199/165")

    # 2 sharp frames + 1 blurry frame -> streak resets; 3 fresh sharp frames needed
    assert pipe.process_frame(charizard, state).streak == 1
    assert pipe.process_frame(charizard, state).streak == 2
    assert pipe.process_frame(blurry, state).status == pipeline_mod.PipelineStatus.REJECTED_BLUR
    assert pipe.process_frame(charizard, state).streak == 1
    assert pipe.process_frame(charizard, state).streak == 2

    # Flicker to a different card on frame 3 resets to streak=1 for Pikachu
    flicker = pipe.process_frame(pikachu, state)
    assert flicker.status == pipeline_mod.PipelineStatus.PENDING_CONFIRMATION
    assert flicker.candidate_univ_kort_id == "sv3pt5-025"
    assert flicker.streak == 1


def test_changing_active_bag_or_set_resets_pending_streak(pipeline_mod, recording_lookup):
    pipe = pipeline_mod.SetLockedScannerPipeline(recording_lookup, required_frames=3)
    frame = pipeline_mod.FrameObservation(sharpness_score=150.0, ocr_text="001/165")

    bag_a = pipeline_mod.StreamState(active_bag_id=734, active_set_code="sv3pt5")
    bag_b = pipeline_mod.StreamState(active_bag_id=735, active_set_code="sv3pt5")

    assert pipe.process_frame(frame, bag_a).streak == 1
    assert pipe.process_frame(frame, bag_a).streak == 2
    # Switching bags before the 3rd frame must start fresh at streak=1, never confirm on frame 1 of bag_b
    switched = pipe.process_frame(frame, bag_b)
    assert switched.status == pipeline_mod.PipelineStatus.PENDING_CONFIRMATION
    assert switched.streak == 1


def test_strict_set_lock_blocks_cross_set_reprints_even_from_unfiltered_lookup(
    pipeline_mod, seed_catalog
):
    """SC-009: 0 % cross-set reprints when active_set_code != 'ALL'."""
    # Faulty lookup ignores set_code and returns both sv7-001 and sv3pt5-001 (or sv7-142)
    def unfiltered_lookup(_set_code, card_number):
        return [c for c in seed_catalog if card_number is None or c.card_number == card_number]

    pipe = pipeline_mod.SetLockedScannerPipeline(unfiltered_lookup, required_frames=3)
    locked_151 = pipeline_mod.StreamState(active_bag_id=734, active_set_code="sv3pt5")

    # Bulbasaur #001 exists in BOTH sv3pt5 and sv7 -> locked to sv3pt5 MUST pick sv3pt5-001
    bulba = pipeline_mod.FrameObservation(sharpness_score=160.0, ocr_text="001/165")
    decisions = [pipe.process_frame(bulba, locked_151) for _ in range(3)]
    assert decisions[-1].status == pipeline_mod.PipelineStatus.CONFIRMED
    assert decisions[-1].confirmed_univ_kort_id == "sv3pt5-001"

    # Terapagos ex #142 exists ONLY in sv7 -> under sv3pt5 lock it MUST NEVER return sv7-142
    sv7_only = pipeline_mod.FrameObservation(sharpness_score=160.0, ocr_text="142/142")
    rejected = pipe.process_frame(sv7_only, locked_151)
    assert rejected.status == pipeline_mod.PipelineStatus.MANUAL_REQUIRED
    assert rejected.confirmed_univ_kort_id is None
    assert all(c.set_code == "sv3pt5" for c in rejected.manual_candidates)


def test_all_sets_mode_queries_without_set_filter_and_confirms_unique_card(
    pipeline_mod, recording_lookup
):
    pipe = pipeline_mod.SetLockedScannerPipeline(recording_lookup, required_frames=3)
    state = pipeline_mod.StreamState(active_bag_id=734, active_set_code="ALL")
    frame = pipeline_mod.FrameObservation(sharpness_score=160.0, ocr_text="199/165")

    decisions = [pipe.process_frame(frame, state) for _ in range(3)]
    assert decisions[-1].status == pipeline_mod.PipelineStatus.CONFIRMED
    assert decisions[-1].confirmed_univ_kort_id == "sv3pt5-199"
    assert recording_lookup.calls[0] == (None, "199")


# --- Step 4: Set-restricted visual fallback & manual fallback (FR-007c) ----


def test_visual_fallback_restricted_to_active_set_when_ocr_fails(
    pipeline_mod, recording_lookup
):
    seen_pools: list[tuple[str, ...]] = []

    def visual_matcher(_frame, candidates):
        seen_pools.append(tuple(c.set_code for c in candidates))
        return pipeline_mod.VisualMatch(univ_kort_id="sv3pt5-025", confidence=0.85)

    pipe = pipeline_mod.SetLockedScannerPipeline(
        recording_lookup,
        visual_matcher=visual_matcher,
        required_frames=3,
        min_visual_confidence=0.85,
    )
    state = pipeline_mod.StreamState(active_bag_id=734, active_set_code="sv3pt5")
    # Sharp, isolated card, but glare makes collector-number OCR unreadable
    glare_frame = pipeline_mod.FrameObservation(sharpness_score=175.0, ocr_text="???")

    decisions = [pipe.process_frame(glare_frame, state) for _ in range(3)]
    assert decisions[-1].status == pipeline_mod.PipelineStatus.CONFIRMED
    assert decisions[-1].confirmed_univ_kort_id == "sv3pt5-025"
    assert decisions[-1].matched_via == "VISUAL"
    # Every candidate handed to visual_matcher belonged strictly to sv3pt5 (never sv7)
    assert seen_pools and all(set(pool) == {"sv3pt5"} for pool in seen_pools)


def test_visual_fallback_rejects_low_confidence_and_rogue_cross_set_match(
    pipeline_mod, recording_lookup
):
    state = pipeline_mod.StreamState(active_bag_id=734, active_set_code="sv3pt5")
    glare_frame = pipeline_mod.FrameObservation(sharpness_score=175.0, ocr_text=None)

    # 1) Just below confidence threshold (0.84 < 0.85) -> MANUAL_REQUIRED with sv3pt5 candidates
    low_conf_pipe = pipeline_mod.SetLockedScannerPipeline(
        recording_lookup,
        visual_matcher=lambda _f, _c: pipeline_mod.VisualMatch("sv3pt5-025", confidence=0.84),
        min_visual_confidence=0.85,
    )
    low = low_conf_pipe.process_frame(glare_frame, state)
    assert low.status == pipeline_mod.PipelineStatus.MANUAL_REQUIRED
    assert low.confirmed_univ_kort_id is None
    assert low.manual_candidates and all(c.set_code == "sv3pt5" for c in low.manual_candidates)

    # 2) Rogue visual matcher returning sv7-001 (confidence 0.99) under sv3pt5 lock -> rejected (SC-009)
    rogue_pipe = pipeline_mod.SetLockedScannerPipeline(
        recording_lookup,
        visual_matcher=lambda _f, _c: pipeline_mod.VisualMatch("sv7-001", confidence=0.99),
        min_visual_confidence=0.85,
    )
    rogue = rogue_pipe.process_frame(glare_frame, state)
    assert rogue.status == pipeline_mod.PipelineStatus.MANUAL_REQUIRED
    assert rogue.confirmed_univ_kort_id is None
    assert all(c.set_code == "sv3pt5" for c in rogue.manual_candidates)


def test_all_sets_mode_disambiguates_by_ocr_name_or_requests_manual_choice(
    pipeline_mod, seed_catalog
):
    C = pipeline_mod.CatalogCandidate
    extended = seed_catalog + (C("sv8-001", "Exeggcute", "sv8", "001", "NORMAL"),)

    def lookup(set_code, card_number):
        return [
            c
            for c in extended
            if (set_code is None or c.set_code == set_code)
            and (card_number is None or c.card_number == card_number)
        ]

    pipe = pipeline_mod.SetLockedScannerPipeline(lookup, required_frames=3)
    all_sets = pipeline_mod.StreamState(active_bag_id=734, active_set_code="ALL")

    # Unique OCR name ("Exeggcute") resolves #001 across sets in ALL mode
    exeggcute = pipeline_mod.FrameObservation(
        sharpness_score=165.0, ocr_text="001/191", ocr_name="Exeggcute"
    )
    decisions = [pipe.process_frame(exeggcute, all_sets) for _ in range(3)]
    assert decisions[-1].status == pipeline_mod.PipelineStatus.CONFIRMED
    assert decisions[-1].confirmed_univ_kort_id == "sv8-001"

    # Ambiguous OCR name ("Bulbasaur" exists as #001 in BOTH sv3pt5 and sv7) -> MANUAL_REQUIRED, never guessed
    pipe.reset()
    ambiguous = pipeline_mod.FrameObservation(
        sharpness_score=165.0, ocr_text="001/165", ocr_name="Bulbasaur"
    )
    unsure = pipe.process_frame(ambiguous, all_sets)
    assert unsure.status == pipeline_mod.PipelineStatus.MANUAL_REQUIRED
    assert unsure.confirmed_univ_kort_id is None


def test_pipeline_rejects_invalid_constructor_thresholds(pipeline_mod, recording_lookup):
    with pytest.raises(ValueError):
        pipeline_mod.SetLockedScannerPipeline(recording_lookup, required_frames=0)
    with pytest.raises(ValueError):
        pipeline_mod.SetLockedScannerPipeline(recording_lookup, min_sharpness=0.0)
    with pytest.raises(ValueError):
        pipeline_mod.SetLockedScannerPipeline(recording_lookup, min_visual_confidence=0.0)
    with pytest.raises(ValueError):
        pipeline_mod.SetLockedScannerPipeline(recording_lookup, min_visual_confidence=1.01)


def test_agpl_process_boundary_no_imports_between_backend_and_scanner_adapter(pipeline_mod):
    """ModelsForTasks §3.5 / research.md R3: strict process boundary across backend <-> scanner_adapter."""
    pipeline_path = Path(pipeline_mod.__file__).resolve()
    pipeline_tree = ast.parse(pipeline_path.read_text(encoding="utf-8"), filename=str(pipeline_path))
    stdlib = set(sys.stdlib_module_names)
    for node in ast.walk(pipeline_tree):
        if isinstance(node, ast.Import):
            mods = [a.name.split(".")[0] for a in node.names]
        elif isinstance(node, ast.ImportFrom) and not node.level:
            mods = [(node.module or "").split(".")[0]]
        else:
            continue
        for top in mods:
            assert top in stdlib, f"scanner_adapter/pipeline.py must stay pure stdlib, got {top!r}"

    for py_file in sorted((BACKEND_SRC / "vault").rglob("*.py")):
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [node.module or ""]
            else:
                continue
            for name in names:
                assert not name.startswith(("scanner_adapter", "collectorvision")), (
                    f"{py_file.relative_to(BACKEND_SRC)} must not import {name}"
                )
