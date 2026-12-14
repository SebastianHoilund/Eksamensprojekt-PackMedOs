#!/usr/bin/env python3
"""Standalone HTTP REST client & CLI for the 4-step set-locked scanner pipeline.

License & Process Boundary (Anti-Corruption Layer):
    ``HanClinto/CollectorVision`` is licensed under **GNU AGPL-3.0**. To keep the
    FastAPI backend free of AGPL-3.0 network copyleft and avoid USB webcam
    passthrough issues in Docker Desktop, all camera capture, corner detection,
    perspective dewarping, OCR, and visual embedding run exclusively in this
    standalone local client process and talk to ``backend`` strictly over HTTP
    REST using Python's standard library (``urllib.request``):

      * ``POST /api/v1/auth/tokens``
      * ``GET  /api/v1/stream/state``
      * ``GET  /api/v1/catalog/cards``
      * ``POST /api/v1/stream/cards``

Optional live preview (Phase 13, D3): with ``--camera 0 --preview-port 8090`` a
loopback-only MJPEG server (``scanner_adapter/preview_server.py``) serves the
annotated webcam image at ``http://localhost:8090/stream.mjpg`` and the pipeline
status at ``http://localhost:8090/status`` for the Streamer UI.

Examples (from ``quickstart.md`` §4 Scenario 4):
    python3 scanner_adapter/collectorvision_adapter.py --simulate sv3pt5-199 --frames 3
    python3 scanner_adapter/collectorvision_adapter.py --simulate sv7-001 --frames 3
    python3 scanner_adapter/collectorvision_adapter.py --simulate sv3pt5-199 --blur
    python3 scanner_adapter/collectorvision_adapter.py --simulate sv3pt5-199 --frames 1
"""

from __future__ import annotations

import argparse
import importlib
import io
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TextIO

# Ensure canonical package import works whether invoked via
# `python3 scanner_adapter/collectorvision_adapter.py` or `-m scanner_adapter.collectorvision_adapter`.
_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from scanner_adapter.pipeline import (  # noqa: E402
    ALL_SETS,
    DEFAULT_MIN_SHARPNESS,
    DEFAULT_MIN_VISUAL_CONFIDENCE,
    DEFAULT_REQUIRED_FRAMES,
    DEWARPED_SIZE,
    ENERGY_SET_CODE,
    CatalogCandidate,
    FrameObservation,
    PipelineDecision,
    PipelineStatus,
    SetLockedScannerPipeline,
    StreamState,
    VisualMatch,
    cosine_similarity,
    parse_basic_energy_number,
    parse_collector_number,
)
from scanner_adapter.preview_server import (  # noqa: E402
    DEFAULT_PREVIEW_PORT,
    PreviewServer,
    PreviewState,
    build_status_payload,
    overlay_label,
)

DEFAULT_BASE_URL = "http://localhost:8000"
DEFAULT_HTTP_TIMEOUT_SECONDS = 5.0
DEFAULT_ENERGY_CACHE_DIR = Path.home() / ".cache" / "pmo-scanner" / "energy_refs"
DEFAULT_PREVIEW_FPS = 30.0
PREVIEW_MAX_WIDTH = 960
LIVE_DEFAULT_REQUIRED_FRAMES = 2
LIVE_DEFAULT_MIN_SHARPNESS = 40.0
LIVE_DEFAULT_GRACE_FRAMES = 2
LIVE_DEFAULT_POLL_INTERVAL = 0.05
SIMULATED_SHARP_SCORE = 165.0
SIMULATED_BLUR_SCORE = 35.0
_UNSET = object()

# OCR runs on a separate warp of the card at its real pixel size in the camera frame
# (up to OCR_MAX_DEWARP_SCALE x DEWARPED_SIZE): at DEWARPED_SIZE the collector number
# is only ~5 px tall, too small to read reliably on busy artwork.
OCR_MAX_DEWARP_SCALE = 3.0
DEFAULT_CAMERA_RESOLUTION = (1920, 1080)
OCR_FOOTER_TOP = 0.82   # footer strip (collector number) = bottom 18% of the card
OCR_HEADER_BOTTOM = 0.18
_OCR_PAD_PX = 12
_SEPARATOR_LOOKALIKES = str.maketrans({"|": "/", "\\": "/", "／": "/"})


# ---------------------------------------------------------------------------
# Exceptions & DTOs
# ---------------------------------------------------------------------------


class ScannerClientError(Exception):
    """Base error raised by the standalone HTTP scanner client."""


class VaultConnectionError(ScannerClientError):
    """Raised when the backend HTTP server cannot be reached."""


class VaultApiError(ScannerClientError):
    """Raised when the backend returns a non-2xx HTTP status code."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        details: dict[str, object] | None = None,
    ) -> None:
        super().__init__(f"HTTP {status_code} [{code}]: {message}")
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details


@dataclass(frozen=True)
class SimulatedCardTarget:
    """Normalized representation of a ``--simulate`` CLI target."""

    raw_target: str
    ocr_text: str
    explicit_univ_kort_id: str | None = None
    explicit_set_code: str | None = None


@dataclass(frozen=True)
class SimulationRunResult:
    """Structured summary of a deterministic ``--simulate`` run."""

    stream_state: StreamState
    decisions: tuple[PipelineDecision, ...]
    registered_cards: tuple[dict[str, object], ...]
    conflict_error: VaultApiError | None = None

    @property
    def final_status(self) -> PipelineStatus | None:
        return self.decisions[-1].status if self.decisions else None


# ---------------------------------------------------------------------------
# Pure-stdlib .env loader
# ---------------------------------------------------------------------------


def load_dotenv_values(env_path: Path | None = None) -> dict[str, str]:
    """Parse ``KEY=VALUE`` pairs from a ``.env`` file using only Python stdlib."""
    candidates: list[Path] = []
    if env_path is not None:
        candidates.append(env_path)
    else:
        candidates.extend([Path.cwd() / ".env", _REPO_ROOT / ".env"])

    target_file: Path | None = None
    for candidate in candidates:
        if candidate.is_file():
            target_file = candidate
            break

    if target_file is None:
        return {}

    parsed: dict[str, str] = {}
    for raw_line in target_file.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export ") :].strip()
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if not key:
            continue
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        parsed[key] = value
    return parsed


def resolve_setting(
    cli_value: str | None,
    env_key: str,
    dotenv_values: dict[str, str],
    default: str | None = None,
) -> str | None:
    """Resolve configuration in priority order: CLI arg -> OS env -> .env -> default."""
    if cli_value is not None and cli_value.strip():
        return cli_value.strip()
    os_val = os.environ.get(env_key)
    if os_val is not None and os_val.strip():
        return os_val.strip()
    dotenv_val = dotenv_values.get(env_key)
    if dotenv_val is not None and dotenv_val.strip():
        return dotenv_val.strip()
    return default


# ---------------------------------------------------------------------------
# Pure-stdlib HTTP REST Client (urllib.request)
# ---------------------------------------------------------------------------


OpenerFn = Callable[[urllib.request.Request, float], object]


def _default_urlopen(request: urllib.request.Request, timeout: float) -> object:
    return urllib.request.urlopen(request, timeout=timeout)  # noqa: S310


class VaultHttpClient:
    """Minimal pure-stdlib HTTP client for the Digital Card Vault REST API."""

    def __init__(
        self,
        base_url: str = DEFAULT_BASE_URL,
        *,
        token: str | None = None,
        timeout: float = DEFAULT_HTTP_TIMEOUT_SECONDS,
        urlopen_fn: OpenerFn = _default_urlopen,
    ) -> None:
        cleaned_base = base_url.strip().rstrip("/")
        if not cleaned_base.startswith(("http://", "https://")):
            raise ValueError(f"base_url must start with http:// or https://, got {base_url!r}")
        if timeout <= 0:
            raise ValueError("timeout must be > 0.")
        self.base_url: str = cleaned_base
        self.token: str | None = token.strip() if token and token.strip() else None
        self.timeout: float = float(timeout)
        self._urlopen: OpenerFn = urlopen_fn

    def _request_json(
        self,
        method: str,
        path: str,
        *,
        query: dict[str, str] | None = None,
        payload: dict[str, object] | None = None,
        require_auth: bool = True,
    ) -> object:
        url = f"{self.base_url}{path}"
        if query:
            encoded = urllib.parse.urlencode(query)
            url = f"{url}?{encoded}"

        headers: dict[str, str] = {"Accept": "application/json"}
        if require_auth:
            if not self.token:
                raise ScannerClientError(
                    "Missing Bearer JWT token. Provide --token or ADMIN_EMAIL/ADMIN_PASSWORD."
                )
            headers["Authorization"] = f"Bearer {self.token}"

        body_bytes: bytes | None = None
        if payload is not None:
            body_bytes = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"

        req = urllib.request.Request(url=url, data=body_bytes, headers=headers, method=method)
        try:
            response = self._urlopen(req, self.timeout)
            with response as resp:  # type: ignore[attr-defined]
                raw = resp.read().decode("utf-8")
                return json.loads(raw) if raw.strip() else {}
        except urllib.error.HTTPError as exc:
            raw_err = ""
            try:
                raw_err = exc.read().decode("utf-8", errors="replace")
            finally:
                exc.close()
            code = f"HTTP_{exc.code}"
            message = exc.reason or "HTTP error"
            details: dict[str, object] | None = None
            if raw_err.strip():
                try:
                    parsed_err = json.loads(raw_err)
                    if isinstance(parsed_err, dict) and isinstance(parsed_err.get("error"), dict):
                        err_obj = parsed_err["error"]
                        code = str(err_obj.get("code") or code)
                        message = str(err_obj.get("message") or message)
                        raw_details = err_obj.get("details")
                        if isinstance(raw_details, dict):
                            details = raw_details
                    elif isinstance(parsed_err, dict) and "detail" in parsed_err:
                        message = str(parsed_err["detail"])
                except json.JSONDecodeError:
                    message = raw_err.strip()
            raise VaultApiError(exc.code, code, message, details) from exc
        except urllib.error.URLError as exc:
            raise VaultConnectionError(
                f"Cannot reach backend at {self.base_url}: {exc.reason}"
            ) from exc

    def authenticate(self, email: str, password: str) -> str:
        """Issue a stateless ADMIN JWT via ``POST /api/v1/auth/tokens``."""
        data = self._request_json(
            "POST",
            "/api/v1/auth/tokens",
            payload={"email": email, "password": password},
            require_auth=False,
        )
        if not isinstance(data, dict) or not isinstance(data.get("access_token"), str):
            raise ScannerClientError("POST /api/v1/auth/tokens response missing 'access_token'.")
        self.token = data["access_token"]
        return self.token

    def get_stream_state(self) -> StreamState:
        """Fetch active streaming bag & set lock via ``GET /api/v1/stream/state``."""
        data = self._request_json("GET", "/api/v1/stream/state")
        if not isinstance(data, dict):
            raise ScannerClientError("Unexpected response shape from GET /api/v1/stream/state.")
        raw_bag_id = data.get("active_bag_id")
        active_bag_id = int(raw_bag_id) if isinstance(raw_bag_id, int) and not isinstance(raw_bag_id, bool) else None
        active_set_code = str(data.get("active_set_code") or ALL_SETS)
        return StreamState(active_bag_id=active_bag_id, active_set_code=active_set_code)

    def lookup_catalog(
        self,
        set_code: str | None = None,
        card_number: str | None = None,
    ) -> list[CatalogCandidate]:
        """Query ``GET /api/v1/catalog/cards`` with optional set and collector-number filters."""
        query: dict[str, str] = {}
        if set_code is not None and set_code.strip() and set_code.strip().upper() != ALL_SETS:
            query["set_code"] = set_code.strip()
        if card_number is not None and card_number.strip():
            query["card_number"] = card_number.strip()

        data = self._request_json("GET", "/api/v1/catalog/cards", query=query or None)
        if not isinstance(data, list):
            raise ScannerClientError("Unexpected response shape from GET /api/v1/catalog/cards.")

        results: list[CatalogCandidate] = []
        for row in data:
            if not isinstance(row, dict):
                continue
            results.append(
                CatalogCandidate(
                    univ_kort_id=str(row["univ_kort_id"]),
                    name=str(row["name"]),
                    set_code=str(row["set_code"]),
                    card_number=str(row["card_number"]),
                    variant=str(row.get("variant") or "NORMAL"),
                    image_url=str(row["image_url"]) if row.get("image_url") else None,
                )
            )
        return results

    def register_stream_card(self, registration_payload: dict[str, object]) -> dict[str, object]:
        """Register a confirmed card into the server's active bag via ``POST /api/v1/stream/cards``."""
        data = self._request_json("POST", "/api/v1/stream/cards", payload=registration_payload)
        if not isinstance(data, dict):
            raise ScannerClientError("Unexpected response shape from POST /api/v1/stream/cards.")
        return data


# ---------------------------------------------------------------------------
# Simulation mode (--simulate)
# ---------------------------------------------------------------------------


def parse_simulation_target(raw_target: str) -> SimulatedCardTarget:
    """Parse ``--simulate`` input (e.g. ``sv3pt5-199``, ``sv7-001``, ``045/165``)."""
    cleaned = raw_target.strip()
    if not cleaned:
        raise ValueError("--simulate target must not be blank.")

    if "/" in cleaned:
        return SimulatedCardTarget(raw_target=cleaned, ocr_text=cleaned)

    if "-" in cleaned:
        set_part, num_part = cleaned.rsplit("-", 1)
        set_part = set_part.strip()
        num_part = num_part.strip()
        if not set_part or not num_part:
            raise ValueError(f"Invalid <set_code>-<card_number> target: {raw_target!r}")
        return SimulatedCardTarget(
            raw_target=cleaned,
            ocr_text=f"{num_part}/{num_part}",
            explicit_univ_kort_id=f"{set_part}-{num_part}",
            explicit_set_code=set_part,
        )

    return SimulatedCardTarget(raw_target=cleaned, ocr_text=f"{cleaned}/{cleaned}")


def run_simulation(
    client: VaultHttpClient,
    simulate_target: str,
    *,
    frames: int = DEFAULT_REQUIRED_FRAMES,
    blur: bool = False,
    required_frames: int = DEFAULT_REQUIRED_FRAMES,
    min_sharpness: float = DEFAULT_MIN_SHARPNESS,
    min_visual_confidence: float = DEFAULT_MIN_VISUAL_CONFIDENCE,
    out: TextIO = sys.stdout,
) -> SimulationRunResult:
    """Execute ``--simulate`` through all 4 steps against ``VaultHttpClient``."""
    if isinstance(frames, bool) or not isinstance(frames, int) or frames < 1:
        raise ValueError("--frames must be an integer >= 1.")

    target = parse_simulation_target(simulate_target)
    stream_state = client.get_stream_state()
    print(
        f"[STEP 1] Stream state: active_bag_id={stream_state.active_bag_id}, "
        f"active_set_code={stream_state.active_set_code!r}",
        file=out,
    )

    def simulated_catalog_lookup(
        set_code: str | None,
        card_number: str | None,
    ) -> Sequence[CatalogCandidate]:
        candidates = client.lookup_catalog(set_code=set_code, card_number=card_number)
        # When simulating a specific physical card `<set>-<num>` (e.g. `sv7-001`)
        # under a set-locked OCR query (`card_number` present), prevent a reprint
        # in a different set (e.g. `sv3pt5-001`) from pretending to be `sv7-001`.
        if (
            card_number is not None
            and target.explicit_univ_kort_id is not None
            and set_code is not None
        ):
            return [c for c in candidates if c.univ_kort_id == target.explicit_univ_kort_id]
        return candidates

    def simulated_visual_matcher(
        _frame: FrameObservation,
        pool: Sequence[CatalogCandidate],
    ) -> VisualMatch | None:
        if target.explicit_univ_kort_id is None:
            return None
        for candidate in pool:
            if candidate.univ_kort_id == target.explicit_univ_kort_id:
                return VisualMatch(univ_kort_id=candidate.univ_kort_id, confidence=0.98)
        return None

    pipeline = SetLockedScannerPipeline(
        simulated_catalog_lookup,
        visual_matcher=simulated_visual_matcher if target.explicit_univ_kort_id else None,
        required_frames=required_frames,
        min_sharpness=min_sharpness,
        min_visual_confidence=min_visual_confidence,
    )

    frame_obs = FrameObservation(
        card_isolated=True,
        sharpness_score=SIMULATED_BLUR_SCORE if blur else SIMULATED_SHARP_SCORE,
        dewarped_size=DEWARPED_SIZE,
        ocr_text=target.ocr_text,
    )

    decisions: list[PipelineDecision] = []
    registered_cards: list[dict[str, object]] = []
    conflict_error: VaultApiError | None = None

    for idx in range(1, frames + 1):
        decision = pipeline.process_frame(frame_obs, stream_state)
        decisions.append(decision)
        print(
            f"[FRAME {idx}/{frames}] status={decision.status.value} "
            f"candidate={decision.candidate_univ_kort_id} "
            f"streak={decision.streak}/{required_frames}",
            file=out,
        )

        if decision.status == PipelineStatus.CONFIRMED and decision.registration_payload is not None:
            try:
                created = client.register_stream_card(decision.registration_payload)
                registered_cards.append(created)
                print(
                    f"[REGISTERED] unik_kort_id={created.get('unik_kort_id')} "
                    f"univ_kort_id={created.get('univ_kort_id')} "
                    f"inventar_id={created.get('inventar_id')} "
                    f"is_hit={created.get('is_hit')} "
                    f"status={created.get('status')}",
                    file=out,
                )
            except VaultApiError as exc:
                if exc.status_code == 409:
                    conflict_error = exc
                    print(
                        f"[CONFLICT 409] Server rejected registration ({exc.code}): {exc.message}",
                        file=out,
                    )
                    break
                raise

    final_status = decisions[-1].status.value if decisions else "NONE"
    print(
        f"[SUMMARY] target={target.raw_target!r} final_status={final_status} "
        f"registered_count={len(registered_cards)}",
        file=out,
    )
    return SimulationRunResult(
        stream_state=stream_state,
        decisions=tuple(decisions),
        registered_cards=tuple(registered_cards),
        conflict_error=conflict_error,
    )


# ---------------------------------------------------------------------------
# Optional Live CollectorVision (GNU AGPL-3.0) Host Adapter Hook
# ---------------------------------------------------------------------------


COLLECTOR_VISION_MODULE = "collector_vision"
# Missing modules that legitimately disable CollectorVision (package itself or its
# optional ONNX runtime); any other ModuleNotFoundError is a broken install and is raised.
_OPTIONAL_CV_MODULES = frozenset({COLLECTOR_VISION_MODULE, "onnxruntime"})

DEFAULT_REGISTRATION_ATTEMPTS = 3
DEFAULT_REGISTRATION_BACKOFF_SECONDS = 0.5


def footer_ocr_variants(cv2: object, np: object, crop: object) -> list[tuple[str, object]]:
    """Preprocessed versions of the footer strip, tried in order until one yields ``X/Y``.

    * ``raw``: the colour crop as-is (cheap, works on plain white/yellow borders).
    * ``dark_text``: per-pixel max of B,G,R. Saturated backgrounds become bright
      while black text stays dark, so black numbers on coloured art separate cleanly.
    * ``outlined``: keeps only dark pixels lying next to near-white pixels, i.e.
      black text drawn with a thin white outline over artwork (full-art/ex cards),
      rendered as black-on-white with the artwork removed.
    * ``light_text``: inverted per-pixel min, for white numbers on dark/coloured art.
    """
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(4, 8))  # type: ignore[attr-defined]
    scale = max(1.0, crop.shape[1] / DEWARPED_SIZE[0])  # type: ignore[attr-defined]
    radius = max(2, int(round(4 * scale)))  # outline + half a stroke, in pixels
    mx = crop.max(axis=2)  # type: ignore[attr-defined]
    mn = crop.min(axis=2)  # type: ignore[attr-defined]

    white = ((mn > 160) & ((mx.astype("int16") - mn) < 70)).astype("uint8") * 255
    kernel = cv2.getStructuringElement(  # type: ignore[attr-defined]
        cv2.MORPH_ELLIPSE, (2 * radius + 1, 2 * radius + 1)  # type: ignore[attr-defined]
    )
    near_white = cv2.dilate(white, kernel) > 0  # type: ignore[attr-defined]
    outlined = np.full(mx.shape, 255, dtype="uint8")  # type: ignore[attr-defined]
    outlined[(mx < 120) & near_white] = 0

    variants: list[tuple[str, object]] = [
        ("raw", crop),
        ("dark_text", clahe.apply(mx)),  # type: ignore[attr-defined]
        ("outlined", outlined),
        ("light_text", clahe.apply(255 - mn)),  # type: ignore[attr-defined]
    ]
    padded: list[tuple[str, object]] = []
    for name, image in variants:
        if image.ndim == 2:  # type: ignore[attr-defined]
            image = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)  # type: ignore[attr-defined]
        image = cv2.copyMakeBorder(  # type: ignore[attr-defined]
            image, _OCR_PAD_PX, _OCR_PAD_PX, _OCR_PAD_PX, _OCR_PAD_PX,
            cv2.BORDER_CONSTANT, value=(255, 255, 255),  # type: ignore[attr-defined]
        )
        padded.append((name, image))
    return padded


def _ocr_result_text(result: object) -> str | None:
    text = " ".join(item[1] for item in (result or []) if len(item) >= 2)  # type: ignore[union-attr]
    return text.translate(_SEPARATOR_LOOKALIKES) or None


def detection_to_pixel_corners(
    detection: object,
    width: int,
    height: int,
) -> list[tuple[float, float]] | None:
    """Convert a CollectorVision ``DetectionResult`` into 4 pixel-space ``(x, y)`` corners.

    ``NeuralCornerDetector.detect()`` returns a ``DetectionResult`` whose ``corners``
    are a ``(4, 2)`` array normalized to ``[0, 1]`` relative to the frame width/height.
    Returns ``None`` when ``card_present`` is false or no 4 corners are available.
    """
    if not getattr(detection, "card_present", False):
        return None
    raw = getattr(detection, "corners", None)
    if raw is None:
        return None
    points = [tuple(point) for point in raw]
    if len(points) != 4 or any(len(point) != 2 for point in points):
        return None
    return [(float(x) * width, float(y) * height) for x, y in points]


def is_transient_registration_error(exc: ScannerClientError) -> bool:
    """``True`` for failures worth retrying: unreachable backend, 408, 429 or any 5xx."""
    if isinstance(exc, VaultConnectionError):
        return True
    if isinstance(exc, VaultApiError):
        return exc.status_code in (408, 429) or exc.status_code >= 500
    return False


def register_confirmed_card(
    client: VaultHttpClient,
    pipeline: SetLockedScannerPipeline,
    registration_payload: dict[str, object],
    *,
    max_attempts: int = DEFAULT_REGISTRATION_ATTEMPTS,
    backoff_seconds: float = DEFAULT_REGISTRATION_BACKOFF_SECONDS,
    sleep_fn: Callable[[float], None] = time.sleep,
    out: TextIO = sys.stdout,
) -> dict[str, object] | None:
    """POST a confirmed card, retrying transient failures with exponential backoff.

    * Success: returns the created card item; the pipeline latch stays set.
    * Permanent rejection (e.g. ``409`` set-lock conflict, other ``4xx``): the latch
      stays set so the same card in view is not re-posted on every frame.
    * Transient failures still failing after ``max_attempts``: the latch is released so
      the card is re-confirmed (``N`` fresh frames) and retried while it stays in view,
      instead of being silently lost.
    """
    if max_attempts < 1:
        raise ValueError("max_attempts must be >= 1.")
    for attempt in range(1, max_attempts + 1):
        try:
            created = client.register_stream_card(registration_payload)
        except (VaultApiError, VaultConnectionError) as exc:
            if not is_transient_registration_error(exc):
                status = exc.status_code if isinstance(exc, VaultApiError) else "?"
                code = exc.code if isinstance(exc, VaultApiError) else type(exc).__name__
                detail = exc.message if isinstance(exc, VaultApiError) else str(exc)
                print(f"[REJECTED {status}] {code}: {detail}", file=out)
                return None
            if attempt < max_attempts:
                delay = max(0.0, backoff_seconds) * (2 ** (attempt - 1))
                print(
                    f"[RETRY {attempt}/{max_attempts}] Registration failed ({exc}); "
                    f"retrying in {delay:.2f}s",
                    file=out,
                )
                sleep_fn(delay)
                continue
            pipeline.release_latch()
            print(
                f"[FAILED] Registration failed after {max_attempts} attempts ({exc}); "
                "card will be re-confirmed and retried while it stays in view.",
                file=out,
            )
            return None
        print(
            f"[REGISTERED] {created.get('univ_kort_id')} -> bag #{created.get('inventar_id')} "
            f"(is_hit={created.get('is_hit')})",
            file=out,
        )
        return created
    return None


class CollectorVisionLiveAdapter:
    """Optional host-only webcam adapter wrapping ``HanClinto/CollectorVision``.

    Loaded lazily at runtime ONLY when ``--camera`` is passed so ``scanner_adapter``
    has zero third-party module-level dependencies and the backend stays strictly
    isolated across an HTTP REST process boundary (GNU AGPL-3.0 compliance).
    """

    def __init__(
        self,
        camera_index: int = 0,
        reference_embeddings: dict[str, tuple[float, ...]] | None = None,
        camera_resolution: tuple[int, int] | None = DEFAULT_CAMERA_RESOLUTION,
    ) -> None:
        self.camera_index = camera_index
        self.camera_resolution = camera_resolution
        self.reference_embeddings = reference_embeddings or {}
        self._cv2: object | None = None
        self._cap: object | None = None
        self._corner_detector: object | None = None
        self._embedder: object | None = None
        self._ocr_engine: object | None = None
        self.last_frame: object | None = None    # raw BGR frame (preview only)
        self.last_corners: object | None = None  # ordered card corners or None
        self.last_ocr_dewarped: object | None = None  # high-res warp used for OCR
        self.ocr_debug_dir: Path | None = None   # dump footer variants when no number is read
        self._ocr_debug_count = 0

    def open(self) -> None:
        try:
            cv2 = importlib.import_module("cv2")
        except ModuleNotFoundError as exc:
            raise ScannerClientError(
                "Live camera mode requires 'opencv-python' on the host machine. "
                "Use '--simulate <univ_kort_id>' for headless/Docker testing."
            ) from exc

        self._cv2 = cv2
        try:
            # Import name is ``collector_vision``; the pip distribution is ``collectorvision``.
            cv_mod = importlib.import_module(COLLECTOR_VISION_MODULE)
        except ModuleNotFoundError as exc:
            if exc.name not in _OPTIONAL_CV_MODULES:
                raise
            print(
                f"[WARN] CollectorVision unavailable ({exc.name!r} not installed); falling back to "
                "OpenCV contour detection without visual embeddings.",
                file=sys.stderr,
            )
            self._corner_detector = None
            self._embedder = None
        else:
            self._corner_detector = cv_mod.NeuralCornerDetector()
            self._embedder = cv_mod.NeuralEmbedder()

        try:
            rapidocr = importlib.import_module("rapidocr_onnxruntime")
            self._ocr_engine = rapidocr.RapidOCR()
        except ModuleNotFoundError:
            self._ocr_engine = None

        cap = cv2.VideoCapture(self.camera_index)
        if not cap.isOpened():
            raise ScannerClientError(f"Could not open webcam index {self.camera_index}.")
        if hasattr(cap, "set") and hasattr(cv2, "CAP_PROP_BUFFERSIZE"):
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        if self.camera_resolution is not None and hasattr(cap, "set"):
            # Webcams default to 640x480, leaving the collector number only a few pixels
            # tall; the driver picks the nearest supported mode to the one requested.
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.camera_resolution[0])
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.camera_resolution[1])
        self._cap = cap

    def frame_size_label(self) -> str:
        """Actual capture resolution reported by the driver, e.g. ``"1920x1080"``."""
        cv2 = self._cv2
        if self._cap is None or cv2 is None or not hasattr(self._cap, "get"):
            return "unknown resolution"
        width = int(self._cap.get(cv2.CAP_PROP_FRAME_WIDTH))  # type: ignore[attr-defined]
        height = int(self._cap.get(cv2.CAP_PROP_FRAME_HEIGHT))  # type: ignore[attr-defined]
        return f"{width}x{height}"

    def close(self) -> None:
        if self._cap is not None:
            self._cap.release()  # type: ignore[attr-defined]
            self._cap = None

    def read_frame(self) -> object | None:
        """Grab one raw BGR frame from the open camera (non-blocking w.r.t. OCR/CV)."""
        if self._cv2 is None or self._cap is None:
            raise ScannerClientError("Camera is not open.")
        ok, frame = self._cap.read()  # type: ignore[attr-defined]
        self.last_frame = frame if ok else None
        return frame if ok and frame is not None else None

    def analyze_frame(self, frame: object | None) -> FrameObservation:
        """Run corner detection, dewarp, sharpness, OCR, and embedding on a BGR frame."""
        if self._cv2 is None:
            raise ScannerClientError("Camera is not open.")
        cv2 = self._cv2
        self.last_corners = None
        if frame is None:
            return FrameObservation(card_isolated=False)

        dewarped = self._isolate_and_dewarp(cv2, frame)
        if dewarped is None:
            return FrameObservation(card_isolated=False)

        gray = cv2.cvtColor(dewarped, cv2.COLOR_BGR2GRAY)  # type: ignore[attr-defined]
        sharpness = float(cv2.Laplacian(gray, cv2.CV_64F).var())  # type: ignore[attr-defined]

        ocr_source = self.last_ocr_dewarped if self.last_ocr_dewarped is not None else dewarped
        ocr_text, ocr_name = self._extract_ocr(ocr_source)
        embedding: tuple[float, ...] | None = None
        if self._embedder is not None:
            embedding = self._embed_dewarped(cv2, dewarped)

        return FrameObservation(
            card_isolated=True,
            sharpness_score=sharpness,
            dewarped_size=(int(dewarped.shape[1]), int(dewarped.shape[0])),
            ocr_text=ocr_text,
            ocr_name=ocr_name,
            visual_embedding=embedding,
        )

    def read_observation(self) -> FrameObservation:
        return self.analyze_frame(self.read_frame())

    def match_embedding(
        self,
        frame: FrameObservation,
        candidates: Sequence[CatalogCandidate],
    ) -> VisualMatch | None:
        """Cosine-similarity matcher restricted strictly to ``candidates``."""
        if frame.visual_embedding is None or not self.reference_embeddings:
            return None
        best_id: str | None = None
        best_score = -1.0
        for candidate in candidates:
            ref = self.reference_embeddings.get(candidate.univ_kort_id)
            if ref is None or len(ref) != len(frame.visual_embedding):
                continue
            score = cosine_similarity(frame.visual_embedding, ref)
            if score > best_score:
                best_score = score
                best_id = candidate.univ_kort_id
        if best_id is None:
            return None
        return VisualMatch(univ_kort_id=best_id, confidence=best_score)

    def _embed_dewarped(self, cv2: object, dewarped: object) -> tuple[float, ...]:
        """Embed the BGR NumPy crop as the RGB PIL image ``NeuralEmbedder.embed`` expects."""
        pil_image_mod = importlib.import_module("PIL.Image")
        rgb = cv2.cvtColor(dewarped, cv2.COLOR_BGR2RGB)  # type: ignore[attr-defined]
        raw_vec = self._embedder.embed(pil_image_mod.fromarray(rgb))  # type: ignore[union-attr]
        return tuple(float(x) for x in raw_vec)

    def _isolate_and_dewarp(self, cv2: object, frame: object) -> object | None:
        np = importlib.import_module("numpy")
        self.last_ocr_dewarped = None
        corners = None
        if self._corner_detector is not None:
            detection = self._corner_detector.detect(frame)
            height, width = frame.shape[:2]  # type: ignore[attr-defined]
            corners = detection_to_pixel_corners(detection, width, height)
            if corners is None:
                # The neural detector saw no card: trust it rather than contour-guessing.
                return None
        else:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)  # type: ignore[attr-defined]
            blurred = cv2.GaussianBlur(gray, (5, 5), 0)  # type: ignore[attr-defined]
            edges = cv2.Canny(blurred, 50, 150)  # type: ignore[attr-defined]
            contours, _ = cv2.findContours(  # type: ignore[attr-defined]
                edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE  # type: ignore[attr-defined]
            )
            for contour in sorted(contours, key=cv2.contourArea, reverse=True)[:5]:  # type: ignore[attr-defined]
                if cv2.contourArea(contour) < 5000:  # type: ignore[attr-defined]
                    break
                peri = cv2.arcLength(contour, True)  # type: ignore[attr-defined]
                approx = cv2.approxPolyDP(contour, 0.02 * peri, True)  # type: ignore[attr-defined]
                if len(approx) == 4:
                    corners = approx.reshape(4, 2)
                    break

        if corners is None:
            return None

        pts = np.array(corners, dtype="float32")
        s = pts.sum(axis=1)
        diff = np.diff(pts, axis=1)
        ordered = np.zeros((4, 2), dtype="float32")
        ordered[0] = pts[np.argmin(s)]
        ordered[2] = pts[np.argmax(s)]
        ordered[1] = pts[np.argmin(diff)]
        ordered[3] = pts[np.argmax(diff)]
        self.last_corners = ordered

        w, h = DEWARPED_SIZE
        dst = np.array([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]], dtype="float32")
        matrix = cv2.getPerspectiveTransform(ordered, dst)  # type: ignore[attr-defined]

        card_h_px = max(
            float(np.linalg.norm(ordered[3] - ordered[0])),
            float(np.linalg.norm(ordered[2] - ordered[1])),
        )
        ocr_scale = min(OCR_MAX_DEWARP_SCALE, card_h_px / h)
        if self._ocr_engine is not None and ocr_scale > 1.25:
            hi_w, hi_h = int(round(w * ocr_scale)), int(round(h * ocr_scale))
            dst_hi = np.array(
                [[0, 0], [hi_w - 1, 0], [hi_w - 1, hi_h - 1], [0, hi_h - 1]], dtype="float32"
            )
            matrix_hi = cv2.getPerspectiveTransform(ordered, dst_hi)  # type: ignore[attr-defined]
            self.last_ocr_dewarped = cv2.warpPerspective(  # type: ignore[attr-defined]
                frame, matrix_hi, (hi_w, hi_h), flags=cv2.INTER_LINEAR  # type: ignore[attr-defined]
            )
        return cv2.warpPerspective(frame, matrix, (w, h))  # type: ignore[attr-defined]

    def render_preview_jpeg(
        self,
        payload: dict[str, object],
        *,
        frame: object | None = None,
        corners: object = _UNSET,
    ) -> bytes | None:
        """Annotated JPEG of ``frame`` (or the last captured frame): card box
        (green = confirmed, yellow = pending, red = otherwise) and the status line."""
        cv2 = self._cv2
        source = self.last_frame if frame is None else frame
        if cv2 is None or source is None:
            return None
        np = importlib.import_module("numpy")
        height, width = source.shape[:2]  # type: ignore[attr-defined]
        scale = 1.0
        if width > PREVIEW_MAX_WIDTH:
            scale = PREVIEW_MAX_WIDTH / float(width)
            out_frame = cv2.resize(  # type: ignore[attr-defined]
                source,
                (PREVIEW_MAX_WIDTH, max(1, int(round(height * scale)))),
                interpolation=cv2.INTER_LINEAR,  # type: ignore[attr-defined]
            )
        else:
            out_frame = source.copy()  # type: ignore[attr-defined]
        status = str(payload.get("status"))
        color = (
            (0, 200, 0) if status in {"CONFIRMED", "ALREADY_CONFIRMED"}
            else (0, 210, 255) if status == "PENDING_CONFIRMATION"
            else (0, 0, 230)
        )
        draw_corners = self.last_corners if corners is _UNSET else corners
        if draw_corners is not None:
            pts = np.array(draw_corners, dtype="float32")
            if scale != 1.0:
                pts = pts * scale
            pts_i = pts.astype("int32").reshape((-1, 1, 2))
            cv2.polylines(out_frame, [pts_i], True, color, 3)  # type: ignore[attr-defined]
        cv2.rectangle(out_frame, (0, 0), (out_frame.shape[1], 34), (0, 0, 0), -1)  # type: ignore[attr-defined]
        cv2.putText(  # type: ignore[attr-defined]
            out_frame, overlay_label(payload), (10, 23),
            cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2,  # type: ignore[attr-defined]
        )
        ok, encoded = cv2.imencode(".jpg", out_frame, [cv2.IMWRITE_JPEG_QUALITY, 70])  # type: ignore[attr-defined]
        return encoded.tobytes() if ok else None

    def _extract_ocr(self, dewarped: object) -> tuple[str | None, str | None]:
        if self._ocr_engine is None:
            return None, None
        cv2 = self._cv2
        np = importlib.import_module("numpy")
        h, w = dewarped.shape[:2]  # type: ignore[attr-defined]
        footer_crop = dewarped[int(h * OCR_FOOTER_TOP) : h, 0:w]  # type: ignore[index]
        header_crop = dewarped[0 : int(h * OCR_HEADER_BOTTOM), 0:w]  # type: ignore[index]

        footer_text: str | None = None
        tried: list[tuple[str, object, str | None]] = []
        for name, variant in footer_ocr_variants(cv2, np, footer_crop):
            text = _ocr_result_text(self._ocr_engine(variant)[0])  # type: ignore[misc]
            tried.append((name, variant, text))
            if footer_text is None:
                footer_text = text  # keep the raw read as fallback
            if parse_collector_number(text) is not None or parse_basic_energy_number(text) is not None:
                footer_text = text
                break
        else:
            self._dump_ocr_debug(tried)

        header_res, _ = self._ocr_engine(header_crop)  # type: ignore[misc]
        return footer_text, _ocr_result_text(header_res)

    def _dump_ocr_debug(self, tried: Sequence[tuple[str, object, str | None]]) -> None:
        """Save footer variants that produced no collector number (``--ocr-debug-dir``)."""
        if self.ocr_debug_dir is None or self._cv2 is None or self._ocr_debug_count >= 200:
            return
        self._ocr_debug_count += 1
        self.ocr_debug_dir.mkdir(parents=True, exist_ok=True)
        stamp = f"{int(time.time() * 1000)}"
        with (self.ocr_debug_dir / "ocr_log.txt").open("a", encoding="utf-8") as log:
            for name, image, text in tried:
                filename = f"{stamp}_{name}.png"
                self._cv2.imwrite(str(self.ocr_debug_dir / filename), image)  # type: ignore[attr-defined]
                log.write(f"{filename}\t{text!r}\n")


def load_energy_reference_embeddings(
    client: VaultHttpClient,
    adapter: CollectorVisionLiveAdapter,
    *,
    cache_dir: Path | None = DEFAULT_ENERGY_CACHE_DIR,
    timeout: float = DEFAULT_HTTP_TIMEOUT_SECONDS,
    urlopen_fn: OpenerFn = _default_urlopen,
    out: TextIO = sys.stdout,
) -> dict[str, tuple[float, ...]]:
    """Pre-compute (and disk-cache) visual embeddings for the Basic Energy catalog cards.

    Runs once at ``--camera`` startup when CollectorVision's ``NeuralEmbedder`` is
    available. Degrades gracefully when offline or when individual images fail so
    normal scanning is never blocked.
    """
    if adapter._embedder is None:
        return {}
    try:
        pil_image_mod = importlib.import_module("PIL.Image")
    except ModuleNotFoundError:
        return {}
    try:
        energy_cards = client.lookup_catalog(set_code=ENERGY_SET_CODE)
    except ScannerClientError as exc:
        print(f"[WARN] Could not fetch Basic Energy catalog for visual refs: {exc}", file=out)
        return {}
    if not energy_cards:
        return {}

    loaded: dict[str, tuple[float, ...]] = {}
    for card in energy_cards:
        safe_name = re.sub(r"[^A-Za-z0-9_.-]", "_", card.univ_kort_id)
        cache_file = (cache_dir / f"{safe_name}.png") if cache_dir is not None else None
        raw_bytes: bytes | None = None
        if cache_file is not None and cache_file.is_file():
            try:
                raw_bytes = cache_file.read_bytes()
            except OSError:
                raw_bytes = None
        if raw_bytes is None and card.image_url:
            try:
                req = urllib.request.Request(
                    url=card.image_url,
                    headers={"User-Agent": "PackMedOs-Scanner/1.0"},
                )
                with urlopen_fn(req, timeout) as resp:  # type: ignore[attr-defined]
                    raw_bytes = resp.read()
                if raw_bytes and cache_file is not None:
                    try:
                        cache_file.parent.mkdir(parents=True, exist_ok=True)
                        cache_file.write_bytes(raw_bytes)
                    except OSError:
                        pass
            except Exception as exc:  # noqa: BLE001 - network/SSL/offline fallback
                print(
                    f"[WARN] Skipping visual ref for {card.univ_kort_id} ({exc})",
                    file=out,
                )
                continue
        if not raw_bytes:
            continue
        try:
            with pil_image_mod.open(io.BytesIO(raw_bytes)) as img:  # type: ignore[attr-defined]
                rgb_img = img.convert("RGB").resize(DEWARPED_SIZE)
                raw_vec = adapter._embedder.embed(rgb_img)  # type: ignore[union-attr]
            loaded[card.univ_kort_id] = tuple(float(x) for x in raw_vec)
        except Exception as exc:  # noqa: BLE001 - corrupt image / embedder error
            print(f"[WARN] Could not embed visual ref for {card.univ_kort_id}: {exc}", file=out)

    if loaded:
        adapter.reference_embeddings.update(loaded)
        print(
            f"[LIVE] Loaded {len(loaded)}/{len(energy_cards)} Basic Energy visual reference embeddings.",
            file=out,
        )
    return loaded


def run_live_camera_loop(
    client: VaultHttpClient,
    *,
    camera_index: int = 0,
    max_frames: int | None = None,
    poll_interval: float = LIVE_DEFAULT_POLL_INTERVAL,
    required_frames: int = LIVE_DEFAULT_REQUIRED_FRAMES,
    min_sharpness: float = LIVE_DEFAULT_MIN_SHARPNESS,
    min_visual_confidence: float = DEFAULT_MIN_VISUAL_CONFIDENCE,
    grace_frames: int = LIVE_DEFAULT_GRACE_FRAMES,
    preview_port: int | None = None,
    preview_fps: float = DEFAULT_PREVIEW_FPS,
    ocr_debug_dir: Path | None = None,
    camera_resolution: tuple[int, int] | None = DEFAULT_CAMERA_RESOLUTION,
    out: TextIO = sys.stdout,
) -> int:
    """Continuously capture frames from a host webcam and register confirmed cards.

    Camera capture and MJPEG preview run on a dedicated background thread at
    ``preview_fps`` (draining the camera buffer continuously for low latency),
    while the scanner/OCR pipeline runs independently at its own pace on the
    latest captured frame.
    """
    adapter = CollectorVisionLiveAdapter(
        camera_index=camera_index, camera_resolution=camera_resolution
    )
    adapter.ocr_debug_dir = ocr_debug_dir
    adapter.open()
    load_energy_reference_embeddings(client, adapter, out=out)
    preview_state: PreviewState | None = None
    preview: PreviewServer | None = None
    if preview_port is not None:
        preview_state = PreviewState()
        preview = PreviewServer(preview_state, port=preview_port).start()
        print(
            f"[PREVIEW] Live preview on {preview.url} (status: /status, target {preview_fps:.0f} fps)",
            file=out,
        )
    last_registered: str | None = None
    pipeline = SetLockedScannerPipeline(
        client.lookup_catalog,
        visual_matcher=adapter.match_embedding,
        required_frames=required_frames,
        min_sharpness=min_sharpness,
        min_visual_confidence=min_visual_confidence,
        grace_frames=grace_frames,
    )
    print(
        f"[LIVE] CollectorVision host process started on camera #{camera_index} "
        f"({adapter.frame_size_label()}) -> {client.base_url}",
        file=out,
    )

    state_lock = threading.Lock()
    stop_event = threading.Event()
    latest_frame: object | None = None
    latest_frame_seq = 0
    overlay_corners: object | None = None
    overlay_payload: dict[str, object] = build_status_payload(
        status="STARTING",
        streak=0,
        required_frames=required_frames,
        active_bag_id=None,
        active_set_code="ALL",
    )
    preview_interval = (1.0 / preview_fps) if preview_fps > 0 else 0.0

    def _capture_loop() -> None:
        nonlocal latest_frame, latest_frame_seq
        last_preview_at = 0.0
        while not stop_event.is_set():
            frame = adapter.read_frame()
            if frame is None:
                time.sleep(0.01)
                continue
            with state_lock:
                latest_frame = frame
                latest_frame_seq += 1
                corners = overlay_corners
                payload = overlay_payload
            if preview_state is not None:
                now = time.monotonic()
                if preview_interval <= 0.0 or (now - last_preview_at) >= preview_interval:
                    jpeg = adapter.render_preview_jpeg(payload, frame=frame, corners=corners)
                    if jpeg is not None:
                        preview_state.publish(jpeg, payload)
                    last_preview_at = now

    capture_thread = threading.Thread(target=_capture_loop, name="camera-capture", daemon=True)
    capture_thread.start()

    processed = 0
    last_scanned_seq = 0
    try:
        while max_frames is None or processed < max_frames:
            with state_lock:
                seq = latest_frame_seq
                frame = latest_frame
            if frame is None or seq == last_scanned_seq:
                time.sleep(0.005)
                continue
            last_scanned_seq = seq
            processed += 1

            stream_state = client.get_stream_state()
            if stream_state.active_bag_id is None:
                observation = FrameObservation(card_isolated=False)
                corners = None
            else:
                observation = adapter.analyze_frame(frame)
                corners = adapter.last_corners
            decision = pipeline.process_frame(observation, stream_state)

            if decision.status == PipelineStatus.CONFIRMED and decision.registration_payload:
                created = register_confirmed_card(
                    client, pipeline, decision.registration_payload, out=out
                )
                if created:
                    last_registered = str(created.get("univ_kort_id"))
            payload = build_status_payload(
                status=decision.status.value,
                streak=decision.streak,
                required_frames=required_frames,
                active_bag_id=stream_state.active_bag_id,
                active_set_code=stream_state.active_set_code,
                candidate_univ_kort_id=decision.candidate_univ_kort_id,
                last_registered=last_registered,
            )
            with state_lock:
                overlay_corners = corners
                overlay_payload = payload
            if preview_state is not None:
                preview_state.publish(None, payload)
            if poll_interval > 0:
                time.sleep(poll_interval)
    except KeyboardInterrupt:
        print("\n[LIVE] Stopped by user.", file=out)
    finally:
        stop_event.set()
        capture_thread.join(timeout=2.0)
        if preview is not None:
            preview.stop()
        adapter.close()
    return 0


# ---------------------------------------------------------------------------
# CLI Entry Point
# ---------------------------------------------------------------------------


def _parse_resolution(raw: str) -> tuple[int, int]:
    try:
        width, height = (int(part) for part in raw.lower().split("x"))
    except ValueError:
        raise argparse.ArgumentTypeError(f"expected WxH, e.g. 1920x1080, got {raw!r}") from None
    if width <= 0 or height <= 0:
        raise argparse.ArgumentTypeError(f"resolution must be positive, got {raw!r}")
    return width, height


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="collectorvision_adapter.py",
        description=(
            "Standalone 4-step set-locked Pokémon TCG scanner client "
            "(AGPL-3.0 process-isolated HTTP adapter for Pack Med Os Digital Card Vault)."
        ),
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--simulate",
        metavar="CARD_OR_OCR",
        help=(
            "Deterministic headless simulation target, e.g. 'sv3pt5-199', "
            "'sv7-001', or collector number '045/165'."
        ),
    )
    mode.add_argument(
        "--camera",
        type=int,
        metavar="INDEX",
        help="Run live webcam loop on host camera index (e.g. 0) via CollectorVision.",
    )

    parser.add_argument(
        "--frames",
        type=int,
        default=None,
        help=(
            f"Number of frames to feed in --simulate mode (default: {DEFAULT_REQUIRED_FRAMES}), "
            "or optional frame cap in --camera mode."
        ),
    )
    parser.add_argument(
        "--blur",
        action="store_true",
        help="Simulate blurry camera frames below the sharpness threshold (--simulate mode).",
    )
    parser.add_argument(
        "--base-url",
        default=None,
        help=f"Vault backend base URL (default: {DEFAULT_BASE_URL} or VAULT_BASE_URL).",
    )
    parser.add_argument(
        "--token",
        default=None,
        help="Explicit ADMIN Bearer JWT (otherwise logs in via ADMIN_EMAIL / ADMIN_PASSWORD).",
    )
    parser.add_argument(
        "--email",
        default=None,
        help="ADMIN email for POST /api/v1/auth/tokens (defaults to ADMIN_EMAIL in env/.env).",
    )
    parser.add_argument(
        "--password",
        default=None,
        help="ADMIN password for POST /api/v1/auth/tokens (defaults to ADMIN_PASSWORD in env/.env).",
    )
    parser.add_argument(
        "--env-file",
        type=Path,
        default=None,
        help="Optional path to .env file for ADMIN_EMAIL / ADMIN_PASSWORD discovery.",
    )
    parser.add_argument(
        "--required-frames",
        type=int,
        default=None,
        help=(
            f"Consecutive matching sharp frames required to confirm "
            f"(default: {LIVE_DEFAULT_REQUIRED_FRAMES} in --camera mode, {DEFAULT_REQUIRED_FRAMES} in --simulate mode)."
        ),
    )
    parser.add_argument(
        "--min-sharpness",
        type=float,
        default=None,
        help=(
            f"Minimum Laplacian sharpness score threshold "
            f"(default: {LIVE_DEFAULT_MIN_SHARPNESS} in --camera mode, {DEFAULT_MIN_SHARPNESS} in --simulate mode)."
        ),
    )
    parser.add_argument(
        "--grace-frames",
        type=int,
        default=LIVE_DEFAULT_GRACE_FRAMES,
        help=(
            "Consecutive blurry/unreadable frames tolerated in --camera mode without resetting streak "
            f"(default: {LIVE_DEFAULT_GRACE_FRAMES})."
        ),
    )
    parser.add_argument(
        "--min-visual-confidence",
        type=float,
        default=DEFAULT_MIN_VISUAL_CONFIDENCE,
        help=(
            "Minimum visual fallback cosine confidence in (0.0, 1.0] "
            f"(default: {DEFAULT_MIN_VISUAL_CONFIDENCE})."
        ),
    )
    parser.add_argument(
        "--poll-interval",
        type=float,
        default=LIVE_DEFAULT_POLL_INTERVAL,
        help=f"Frame polling interval in seconds for --camera mode (default: {LIVE_DEFAULT_POLL_INTERVAL}).",
    )
    parser.add_argument(
        "--preview-port",
        type=int,
        default=None,
        metavar="PORT",
        help=(
            "Serve a loopback-only MJPEG live preview for the Streamer UI on this port "
            f"(e.g. {DEFAULT_PREVIEW_PORT}); --camera mode only."
        ),
    )
    parser.add_argument(
        "--preview-fps",
        type=float,
        default=DEFAULT_PREVIEW_FPS,
        metavar="FPS",
        help=(
            "Target MJPEG preview framerate in --camera mode, independent of OCR speed "
            f"(default: {DEFAULT_PREVIEW_FPS:.0f})."
        ),
    )
    parser.add_argument(
        "--camera-resolution",
        type=_parse_resolution,
        default=DEFAULT_CAMERA_RESOLUTION,
        metavar="WxH",
        help=(
            "Capture resolution to request from the webcam in --camera mode; higher keeps the "
            "collector number readable (default: 1920x1080)."
        ),
    )
    parser.add_argument(
        "--ocr-debug-dir",
        type=Path,
        default=None,
        metavar="DIR",
        help=(
            "In --camera mode, save the footer OCR crops (and what OCR read) for frames where "
            "no collector number was found; useful for tuning hard-to-read cards."
        ),
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=DEFAULT_HTTP_TIMEOUT_SECONDS,
        help=f"HTTP request timeout in seconds (default: {DEFAULT_HTTP_TIMEOUT_SECONDS}).",
    )
    return parser


def main(
    argv: Sequence[str] | None = None,
    *,
    urlopen_fn: OpenerFn = _default_urlopen,
    out: TextIO = sys.stdout,
    err: TextIO = sys.stderr,
) -> int:
    """CLI entrypoint returning ``0`` on clean execution and non-zero on error."""
    parser = build_arg_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    if args.preview_port is not None:
        if args.camera is None:
            parser.error("--preview-port requires --camera")
        if not 1 <= args.preview_port <= 65535:
            parser.error("--preview-port must be between 1 and 65535")

    dotenv_vals = load_dotenv_values(args.env_file)
    base_url = resolve_setting(args.base_url, "VAULT_BASE_URL", dotenv_vals, DEFAULT_BASE_URL)
    token = resolve_setting(args.token, "VAULT_API_TOKEN", dotenv_vals, None)
    email = resolve_setting(args.email, "ADMIN_EMAIL", dotenv_vals, None)
    password = resolve_setting(args.password, "ADMIN_PASSWORD", dotenv_vals, None)

    try:
        client = VaultHttpClient(
            base_url=base_url or DEFAULT_BASE_URL,
            token=token,
            timeout=args.timeout,
            urlopen_fn=urlopen_fn,
        )
        if not client.token:
            if not email or not password:
                print(
                    "[ERROR] Missing authentication: supply --token or set ADMIN_EMAIL and "
                    "ADMIN_PASSWORD (via CLI flags, environment variables, or .env).",
                    file=err,
                )
                return 2
            client.authenticate(email, password)

        if args.simulate is not None:
            sim_required = args.required_frames if args.required_frames is not None else DEFAULT_REQUIRED_FRAMES
            sim_sharpness = args.min_sharpness if args.min_sharpness is not None else DEFAULT_MIN_SHARPNESS
            sim_frames = args.frames if args.frames is not None else sim_required
            result = run_simulation(
                client,
                args.simulate,
                frames=sim_frames,
                blur=args.blur,
                required_frames=sim_required,
                min_sharpness=sim_sharpness,
                min_visual_confidence=args.min_visual_confidence,
                out=out,
            )
            return 1 if result.conflict_error is not None else 0

        return run_live_camera_loop(
            client,
            camera_index=args.camera,
            max_frames=args.frames,
            poll_interval=args.poll_interval,
            required_frames=(
                args.required_frames if args.required_frames is not None else LIVE_DEFAULT_REQUIRED_FRAMES
            ),
            min_sharpness=(
                args.min_sharpness if args.min_sharpness is not None else LIVE_DEFAULT_MIN_SHARPNESS
            ),
            min_visual_confidence=args.min_visual_confidence,
            grace_frames=args.grace_frames,
            preview_port=args.preview_port,
            preview_fps=args.preview_fps,
            ocr_debug_dir=args.ocr_debug_dir,
            camera_resolution=args.camera_resolution,
            out=out,
        )
    except OSError as exc:  # e.g. preview port already in use
        print(f"[ERROR] {exc}", file=err)
        return 1
    except (ValueError, ScannerClientError) as exc:
        print(f"[ERROR] {exc}", file=err)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
