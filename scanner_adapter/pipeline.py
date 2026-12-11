"""Pure Python-stdlib 4-step set-locked card recognition pipeline (T044).

Implements ``FR-007a``–``FR-007c`` and ``SC-009`` without any imports from
``vault``/``backend`` or third-party CV/OCR packages at module level:

1. **Step 1 — Active Set Lock**: Pauses when ``active_bag_id`` is ``None`` and
   resets transient frame state whenever ``(active_bag_id, active_set_code)``
   changes.
2. **Step 2 — Card Isolation, Dewarp & Blur Rejection (FR-007a)**: Rejects
   frames where no card contour is isolated, the perspective-dewarped size does
   not match ``252x352`` px, or Laplacian sharpness is below threshold.
3. **Step 3 — Collector-Number OCR & Set-Filtered Lookup (FR-007b)**: Parses
   ``X/Y`` collector numbers (restoring stripped leading zeros from denominator
   width) and queries catalog candidates strictly bounded by ``active_set_code``
   (unless ``"ALL"``).
4. **Step 4 — Multi-Frame Confirmation & Set-Restricted Fallback (FR-007c)**:
   Requires ``N`` (default ``3``) consecutive sharp, identical identifications
   before emitting ``CONFIRMED`` (latching ``ALREADY_CONFIRMED`` until card
   removal or change), and falls back to set-restricted visual matching or
   ``MANUAL_REQUIRED`` with set-filtered ``manual_candidates``.
"""

from __future__ import annotations

import math
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from enum import StrEnum

ALL_SETS: str = "ALL"
ENERGY_SET_CODE: str = "ENERGY"  # basic Energy cards pass every set lock (mirrors backend rules)


def _in_locked_set(candidate_set: str, effective_set: str) -> bool:
    return candidate_set == effective_set or candidate_set.upper() == ENERGY_SET_CODE
DEWARPED_SIZE: tuple[int, int] = (252, 352)
DEFAULT_MIN_SHARPNESS: float = 100.0
DEFAULT_REQUIRED_FRAMES: int = 3
DEFAULT_MIN_VISUAL_CONFIDENCE: float = 0.85

# Matches collector numbers like "045/165", "4/165", "199 / 165", "TG01/TG30",
# while avoiding plain integers ("HP 70"), copyright years, or multi-slash dates.
_COLLECTOR_NUMBER_RE = re.compile(
    r"(?<![\w/])([A-Za-z]{0,4}[0-9]{1,4}[A-Za-z]?)\s*/\s*([A-Za-z]{0,4}[0-9]{1,4}[A-Za-z]?)(?![\w/])"
)
# Fallback: OCR often glues the set code onto the number ("SVI EN 095/091" ->
# "SVIEN095/091"); accept plain digit/digit directly after a letter.
_GLUED_COLLECTOR_NUMBER_RE = re.compile(r"[A-Za-z]([0-9]{1,4})\s*/\s*([0-9]{1,4})(?![\w/])")

# Basic Energy cards in Scarlet & Violet (SVE) and Mega Evolution (MEE) print a
# set code + 1..8 number without a "/Y" denominator (e.g. "SVE EN 002", "MEE 005").
_BASIC_ENERGY_FOOTER_RE = re.compile(
    r"(?<![A-Za-z])(?:SVE|MEE)\s*(?:[A-Z]{2}\s*)?0*([1-8])(?![0-9/])",
    re.IGNORECASE,
)

# Header text on Basic Energy cards (e.g. "Basic Grass Energy", "Fairy Energy").
_BASIC_ENERGY_TYPES: tuple[str, ...] = (
    "grass",
    "fire",
    "water",
    "lightning",
    "psychic",
    "fighting",
    "darkness",
    "metal",
    "fairy",
)
_BASIC_ENERGY_HEADER_RE = re.compile(
    r"(?<![A-Za-z])(?:basic\s+)?(" + "|".join(_BASIC_ENERGY_TYPES) + r")\s+energy(?![A-Za-z])",
    re.IGNORECASE,
)
# Markers that unambiguously identify a Pokémon, Trainer, or Special Energy card,
# used to prevent a glared normal card from falling into Basic Energy visual/header matching.
_NON_BASIC_ENERGY_HEADER_RE = re.compile(
    r"(?<![A-Za-z])(?:hp|trainer|supporter|item|stadium|tool|special|stage\s*[12]|vmax|vstar|gx|ex)(?![A-Za-z])",
    re.IGNORECASE,
)


class PipelineStatus(StrEnum):
    """Deterministic per-frame decision states of the 4-step scanner pipeline."""

    PAUSED_NO_ACTIVE_BAG = "PAUSED_NO_ACTIVE_BAG"
    REJECTED_NO_CARD = "REJECTED_NO_CARD"
    REJECTED_BLUR = "REJECTED_BLUR"
    PENDING_CONFIRMATION = "PENDING_CONFIRMATION"
    CONFIRMED = "CONFIRMED"
    ALREADY_CONFIRMED = "ALREADY_CONFIRMED"
    MANUAL_REQUIRED = "MANUAL_REQUIRED"


@dataclass(frozen=True)
class StreamState:
    """Server-persisted active streaming bag and set lock from ``GET /api/v1/stream/state``."""

    active_bag_id: int | None
    active_set_code: str = ALL_SETS


@dataclass(frozen=True)
class CatalogCandidate:
    """Minimal catalog entry returned by ``GET /api/v1/catalog/cards``."""

    univ_kort_id: str
    name: str
    set_code: str
    card_number: str
    variant: str = "NORMAL"
    image_url: str | None = None


@dataclass(frozen=True)
class VisualMatch:
    """Candidate match score from the optional visual similarity fallback."""

    univ_kort_id: str
    confidence: float


@dataclass(frozen=True)
class FrameObservation:
    """Extracted CV/OCR observation for a single camera frame."""

    card_isolated: bool = True
    sharpness_score: float = 150.0
    dewarped_size: tuple[int, int] = DEWARPED_SIZE
    ocr_text: str | None = None
    ocr_name: str | None = None
    visual_embedding: tuple[float, ...] | None = None


@dataclass(frozen=True)
class PipelineDecision:
    """Deterministic decision produced for one processed ``FrameObservation``."""

    status: PipelineStatus
    confirmed_univ_kort_id: str | None = None
    candidate_univ_kort_id: str | None = None
    streak: int = 0
    matched_via: str | None = None
    manual_candidates: tuple[CatalogCandidate, ...] = ()
    registration_payload: dict[str, object] | None = None


def is_frame_sharp(
    sharpness_score: float,
    min_sharpness: float = DEFAULT_MIN_SHARPNESS,
) -> bool:
    """Return ``True`` iff ``sharpness_score`` is finite and ``>= min_sharpness``."""
    if isinstance(sharpness_score, bool) or isinstance(min_sharpness, bool):
        return False
    if not isinstance(sharpness_score, (int, float)) or not isinstance(min_sharpness, (int, float)):
        return False
    score = float(sharpness_score)
    threshold = float(min_sharpness)
    if not (math.isfinite(score) and math.isfinite(threshold)):
        return False
    return score >= threshold


def parse_collector_number(ocr_text: str | None) -> str | None:
    """Extract normalized card number ``X`` from an ``X/Y`` collector-number string.

    When both ``X`` and ``Y`` consist solely of ASCII digits and ``len(X) < len(Y)``,
    leading zeros are restored to ``len(Y)`` (e.g. ``"4/165"`` -> ``"004"``).
    Subset prefixes (e.g. ``"TG01/TG30"`` -> ``"TG01"``) and secret rares above
    the denominator width (e.g. ``"199/165"`` -> ``"199"``) are preserved.
    """
    if ocr_text is None or not isinstance(ocr_text, str):
        return None
    text = ocr_text.strip()
    if not text:
        return None

    matches = _COLLECTOR_NUMBER_RE.findall(text) or _GLUED_COLLECTOR_NUMBER_RE.findall(text)
    if not matches:
        return None

    numerator, denominator = matches[-1]
    if (
        numerator.isascii()
        and numerator.isdigit()
        and denominator.isascii()
        and denominator.isdigit()
    ):
        if len(numerator) < len(denominator):
            return numerator.zfill(len(denominator))
        return numerator
    return numerator


def parse_basic_energy_number(ocr_text: str | None) -> str | None:
    """Extract zero-padded number ``"001"``..``"008"`` from an ``SVE``/``MEE`` Basic Energy footer.

    Returns ``None`` if ``ocr_text`` already contains an ``X/Y`` collector number or
    does not match a Basic Energy footer code.
    """
    if ocr_text is None or not isinstance(ocr_text, str):
        return None
    text = ocr_text.strip()
    if not text or parse_collector_number(text) is not None:
        return None
    match = _BASIC_ENERGY_FOOTER_RE.search(text)
    if match is None:
        return None
    return match.group(1).zfill(3)


def parse_basic_energy_type(ocr_name: str | None) -> str | None:
    """Extract the Basic Energy type (e.g. ``"fire"``) from header OCR text.

    Returns ``None`` for Pokémon, Trainer, or Special Energy headers.
    """
    if ocr_name is None or not isinstance(ocr_name, str):
        return None
    text = ocr_name.strip()
    if not text or _NON_BASIC_ENERGY_HEADER_RE.search(text):
        return None
    match = _BASIC_ENERGY_HEADER_RE.search(text)
    if match is None:
        return None
    return match.group(1).casefold()


def is_non_energy_header(ocr_name: str | None) -> bool:
    """Return ``True`` when header OCR clearly indicates a Pokémon, Trainer, or Special Energy card."""
    if ocr_name is None or not isinstance(ocr_name, str):
        return False
    return _NON_BASIC_ENERGY_HEADER_RE.search(ocr_name) is not None


def cosine_similarity(vec_a: Sequence[float], vec_b: Sequence[float]) -> float:
    """Compute cosine similarity in ``[-1.0, 1.0]`` for two equal-length vectors.

    Returns ``0.0`` when either vector has zero Euclidean norm.
    Raises ``ValueError`` on empty vectors, length mismatch, or non-finite values.
    """
    if len(vec_a) == 0 or len(vec_a) != len(vec_b):
        raise ValueError("Vectors must be non-empty and have identical length.")

    dot = 0.0
    norm_a_sq = 0.0
    norm_b_sq = 0.0
    for raw_a, raw_b in zip(vec_a, vec_b):
        if isinstance(raw_a, bool) or isinstance(raw_b, bool):
            raise ValueError("Vector elements must be numeric, not bool.")
        a = float(raw_a)
        b = float(raw_b)
        if not (math.isfinite(a) and math.isfinite(b)):
            raise ValueError("Vector elements must be finite numbers.")
        dot += a * b
        norm_a_sq += a * a
        norm_b_sq += b * b

    if norm_a_sq == 0.0 or norm_b_sq == 0.0:
        return 0.0

    similarity = dot / (math.sqrt(norm_a_sq) * math.sqrt(norm_b_sq))
    return max(-1.0, min(1.0, similarity))


CatalogLookupFn = Callable[[str | None, str | None], Sequence[CatalogCandidate]]
VisualMatcherFn = Callable[[FrameObservation, Sequence[CatalogCandidate]], VisualMatch | None]


class SetLockedScannerPipeline:
    """Stateful 4-step set-locked card recognition pipeline (FR-007a–FR-007c)."""

    def __init__(
        self,
        catalog_lookup: CatalogLookupFn,
        *,
        visual_matcher: VisualMatcherFn | None = None,
        required_frames: int = DEFAULT_REQUIRED_FRAMES,
        min_sharpness: float = DEFAULT_MIN_SHARPNESS,
        min_visual_confidence: float = DEFAULT_MIN_VISUAL_CONFIDENCE,
        grace_frames: int = 0,
    ) -> None:
        if not callable(catalog_lookup):
            raise ValueError("catalog_lookup must be callable.")
        if visual_matcher is not None and not callable(visual_matcher):
            raise ValueError("visual_matcher must be callable when provided.")
        if isinstance(required_frames, bool) or not isinstance(required_frames, int) or required_frames < 1:
            raise ValueError("required_frames must be an integer >= 1.")
        if isinstance(grace_frames, bool) or not isinstance(grace_frames, int) or grace_frames < 0:
            raise ValueError("grace_frames must be an integer >= 0.")
        if (
            isinstance(min_sharpness, bool)
            or not isinstance(min_sharpness, (int, float))
            or not math.isfinite(float(min_sharpness))
            or float(min_sharpness) <= 0.0
        ):
            raise ValueError("min_sharpness must be a finite float > 0.0.")
        if (
            isinstance(min_visual_confidence, bool)
            or not isinstance(min_visual_confidence, (int, float))
            or not math.isfinite(float(min_visual_confidence))
            or float(min_visual_confidence) <= 0.0
            or float(min_visual_confidence) > 1.0
        ):
            raise ValueError("min_visual_confidence must be in (0.0, 1.0].")

        self._catalog_lookup: CatalogLookupFn = catalog_lookup
        self._visual_matcher: VisualMatcherFn | None = visual_matcher
        self._required_frames: int = required_frames
        self._min_sharpness: float = float(min_sharpness)
        self._min_visual_confidence: float = float(min_visual_confidence)
        self._grace_frames: int = grace_frames

        self._last_stream_key: tuple[int | None, str] | None = None
        self._candidate_id: str | None = None
        self._candidate_via: str | None = None
        self._streak: int = 0
        self._grace_misses: int = 0
        self._latched_univ_kort_id: str | None = None
        self._energy_pool_cache: tuple[CatalogCandidate, ...] | None = None

    def reset(self) -> None:
        """Clear pending multi-frame streak and post-confirmation card latch."""
        self._clear_streak()
        self._latched_univ_kort_id = None

    def release_latch(self) -> None:
        """Clear the post-confirmation latch and pending streak so the card in view
        can be confirmed again, e.g. after its registration failed transiently."""
        self._clear_streak()
        self._latched_univ_kort_id = None

    def _clear_streak(self) -> None:
        self._candidate_id = None
        self._candidate_via = None
        self._streak = 0
        self._grace_misses = 0

    def _on_transient_miss(self) -> None:
        """Tolerate up to ``_grace_frames`` consecutive blur/OCR glitches before resetting."""
        if self._streak == 0:
            return
        self._grace_misses += 1
        if self._grace_misses > self._grace_frames:
            self._clear_streak()

    @staticmethod
    def _normalize_set_code(active_set_code: str | None) -> tuple[str | None, str]:
        """Return ``(effective_set_filter, stream_key_set_code)``."""
        cleaned = (active_set_code or "").strip()
        if not cleaned or cleaned.upper() == ALL_SETS:
            return None, ALL_SETS
        return cleaned, cleaned

    @staticmethod
    def _filter_to_set(
        candidates: Sequence[CatalogCandidate],
        effective_set: str | None,
    ) -> tuple[CatalogCandidate, ...]:
        """Enforce strict client-side set lock even if ``catalog_lookup`` was unfiltered."""
        if effective_set is None:
            return tuple(candidates)
        return tuple(c for c in candidates if _in_locked_set(c.set_code, effective_set))

    def _try_visual_match(
        self,
        frame: FrameObservation,
        pool: tuple[CatalogCandidate, ...],
        effective_set: str | None,
    ) -> CatalogCandidate | None:
        if self._visual_matcher is None or not pool:
            return None
        match = self._visual_matcher(frame, pool)
        if match is None:
            return None
        if (
            isinstance(match.confidence, bool)
            or not isinstance(match.confidence, (int, float))
            or not math.isfinite(float(match.confidence))
            or float(match.confidence) < self._min_visual_confidence
        ):
            return None

        allowed = {c.univ_kort_id: c for c in pool}
        candidate = allowed.get(match.univ_kort_id)
        if candidate is None:
            return None
        if effective_set is not None and not _in_locked_set(candidate.set_code, effective_set):
            return None
        return candidate

    def _get_energy_candidates(self) -> tuple[CatalogCandidate, ...]:
        """Return Basic Energy catalog candidates (cached once non-empty)."""
        if self._energy_pool_cache is not None:
            return self._energy_pool_cache
        raw = self._catalog_lookup(ENERGY_SET_CODE, None)
        energy = tuple(c for c in raw if c.set_code.upper() == ENERGY_SET_CODE)
        if energy:
            self._energy_pool_cache = energy
        return energy

    def _try_basic_energy_ocr(self, frame: FrameObservation) -> CatalogCandidate | None:
        """Identify a Basic Energy card via ``SVE``/``MEE`` footer code or header type name."""
        energy_num = parse_basic_energy_number(frame.ocr_text)
        energy_type = parse_basic_energy_type(frame.ocr_name)
        if energy_num is None and energy_type is None:
            return None

        energy_pool = self._get_energy_candidates()
        if not energy_pool:
            return None

        by_num = (
            tuple(c for c in energy_pool if c.card_number == energy_num)
            if energy_num is not None
            else ()
        )
        by_type = (
            tuple(
                c
                for c in energy_pool
                if parse_basic_energy_type(c.name) == energy_type
            )
            if energy_type is not None
            else ()
        )

        if energy_num is not None and energy_type is not None:
            overlap = tuple(c for c in by_num if c in by_type)
            return overlap[0] if len(overlap) == 1 else None
        if len(by_num) == 1:
            return by_num[0]
        if len(by_type) == 1:
            return by_type[0]
        return None

    def _identify_card(
        self,
        frame: FrameObservation,
        effective_set: str | None,
    ) -> tuple[CatalogCandidate | None, str | None, tuple[CatalogCandidate, ...]]:
        """Run Step 3 (collector-number OCR + set filter) and Step 4 fallback."""
        card_number = parse_collector_number(frame.ocr_text)
        if card_number is not None:
            ocr_candidates = self._filter_to_set(
                self._catalog_lookup(effective_set, card_number),
                effective_set,
            )
            if len(ocr_candidates) == 1:
                return ocr_candidates[0], "OCR", ()

            if len(ocr_candidates) > 1:
                narrowed = ocr_candidates
                if frame.ocr_name and frame.ocr_name.strip():
                    target_name = frame.ocr_name.strip().casefold()
                    by_name = tuple(
                        c for c in ocr_candidates if c.name.strip().casefold() == target_name
                    )
                    if len(by_name) == 1:
                        return by_name[0], "OCR", ()
                    if len(by_name) > 1:
                        narrowed = by_name

                visual_hit = self._try_visual_match(frame, narrowed, effective_set)
                if visual_hit is not None:
                    return visual_hit, "VISUAL", ()
                return None, None, narrowed

        # Step 3b (Option A): Basic Energy cards have no X/Y collector number;
        # match via SVE/MEE footer code or "Basic <Type> Energy" header text.
        if card_number is None:
            energy_ocr_hit = self._try_basic_energy_ocr(frame)
            if energy_ocr_hit is not None:
                return energy_ocr_hit, "OCR", ()

        # OCR failed to parse a collector number or yielded 0 matches in the locked set:
        # restrict visual & manual fallback strictly to candidates in effective_set.
        set_pool = self._filter_to_set(
            self._catalog_lookup(effective_set, None),
            effective_set,
        )
        non_energy_header = is_non_energy_header(frame.ocr_name)
        visual_pool = (
            tuple(c for c in set_pool if c.set_code.upper() != ENERGY_SET_CODE)
            if non_energy_header
            else set_pool
        )
        visual_hit = self._try_visual_match(frame, visual_pool, effective_set)
        if visual_hit is not None:
            return visual_hit, "VISUAL", ()

        # Step 4b (Option B): visual fallback against the 9 Basic Energy cards
        # (covers SWSH/SM era Energy cards with no number or type name in text),
        # guarded so cards with Pokémon/Trainer headers are never misclassified.
        if (
            card_number is None
            and effective_set is not None
            and self._visual_matcher is not None
            and not non_energy_header
        ):
            energy_pool = self._get_energy_candidates()
            if energy_pool:
                energy_visual_hit = self._try_visual_match(frame, energy_pool, effective_set)
                if energy_visual_hit is not None:
                    return energy_visual_hit, "VISUAL", ()

        return None, None, set_pool

    def process_frame(
        self,
        frame: FrameObservation,
        stream_state: StreamState,
    ) -> PipelineDecision:
        """Evaluate a single frame through Steps 1–4 of the set-locked pipeline."""
        # Step 1: Active bag & set-lock check
        if stream_state.active_bag_id is None:
            self.reset()
            self._last_stream_key = None
            return PipelineDecision(status=PipelineStatus.PAUSED_NO_ACTIVE_BAG)

        effective_set, set_key = self._normalize_set_code(stream_state.active_set_code)
        current_stream_key = (stream_state.active_bag_id, set_key)
        if self._last_stream_key != current_stream_key:
            self.reset()
            self._last_stream_key = current_stream_key

        # Step 2: Card isolation, 252x352 perspective dewarp & blur rejection (FR-007a)
        if not frame.card_isolated or tuple(frame.dewarped_size) != DEWARPED_SIZE:
            self.reset()
            return PipelineDecision(status=PipelineStatus.REJECTED_NO_CARD)

        if not is_frame_sharp(frame.sharpness_score, self._min_sharpness):
            self._on_transient_miss()
            return PipelineDecision(
                status=PipelineStatus.REJECTED_BLUR,
                candidate_univ_kort_id=self._candidate_id,
                streak=self._streak,
            )

        # Step 3 & Step 4 fallback: OCR lookup + set-restricted visual/manual fallback
        candidate, matched_via, manual_candidates = self._identify_card(frame, effective_set)
        if candidate is None:
            # Inconclusive recognition of a still-isolated card only breaks the pending
            # streak (after grace_frames misses); the duplicate latch survives until card
            # removal, a different candidate, a stream change, or an explicit reset().
            self._on_transient_miss()
            return PipelineDecision(
                status=PipelineStatus.MANUAL_REQUIRED,
                candidate_univ_kort_id=self._candidate_id,
                streak=self._streak,
                manual_candidates=manual_candidates,
            )

        # Duplicate latch: holding an already-confirmed card does not double-register
        if self._latched_univ_kort_id == candidate.univ_kort_id:
            return PipelineDecision(
                status=PipelineStatus.ALREADY_CONFIRMED,
                confirmed_univ_kort_id=None,
                candidate_univ_kort_id=candidate.univ_kort_id,
                streak=self._required_frames,
                matched_via=matched_via,
            )

        if self._latched_univ_kort_id is not None:
            self._latched_univ_kort_id = None

        # Step 4: Multi-frame streak confirmation (FR-007c)
        self._grace_misses = 0
        if self._candidate_id == candidate.univ_kort_id:
            self._streak += 1
        else:
            self._candidate_id = candidate.univ_kort_id
            self._streak = 1
        self._candidate_via = matched_via

        if self._streak >= self._required_frames:
            self._latched_univ_kort_id = candidate.univ_kort_id
            return PipelineDecision(
                status=PipelineStatus.CONFIRMED,
                confirmed_univ_kort_id=candidate.univ_kort_id,
                candidate_univ_kort_id=candidate.univ_kort_id,
                streak=self._streak,
                matched_via=matched_via,
                registration_payload={
                    "univ_kort_id": candidate.univ_kort_id,
                    "enforce_set_lock": True,
                },
            )

        return PipelineDecision(
            status=PipelineStatus.PENDING_CONFIRMATION,
            confirmed_univ_kort_id=None,
            candidate_univ_kort_id=candidate.univ_kort_id,
            streak=self._streak,
            matched_via=matched_via,
        )
