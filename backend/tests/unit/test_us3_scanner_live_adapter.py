"""US3 unit tests for the host-only live scanner adapter (``scanner_adapter/collectorvision_adapter.py``).

Covers the CollectorVision integration contract and registration failure handling:

* the published package is imported as ``collector_vision`` (pip name ``collectorvision``);
* ``NeuralCornerDetector.detect()`` returns a ``DetectionResult`` whose ``corners`` are
  normalized ``[0, 1]`` and must be scaled to pixels (and gated on ``card_present``);
* ``NeuralEmbedder.embed()`` receives an RGB PIL image, never a BGR NumPy array;
* transient registration failures are retried with backoff and, if still failing,
  release the pipeline latch so the held card is re-confirmed instead of being lost;
  permanent rejections (e.g. ``409``) keep the latch.

No OpenCV / NumPy / Pillow / CollectorVision installation is needed: fakes are injected
via ``sys.modules`` so the backend container stays free of AGPL/CV dependencies.
"""

from __future__ import annotations

import importlib
import io
import sys
import types
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture(scope="module")
def adapter_mod():
    for base in (REPO_ROOT, Path(__file__).resolve().parents[2], Path("/")):
        if (base / "scanner_adapter" / "collectorvision_adapter.py").is_file():
            if str(base) not in sys.path:
                sys.path.insert(0, str(base))
            break
    try:
        return importlib.import_module("scanner_adapter.collectorvision_adapter")
    except ModuleNotFoundError as exc:
        pytest.fail(f"scanner_adapter.collectorvision_adapter not importable: {exc}")


@pytest.fixture
def pipeline_and_frames(adapter_mod):
    pipeline_mod = importlib.import_module("scanner_adapter.pipeline")
    card = pipeline_mod.CatalogCandidate("sv3pt5-199", "Charizard ex", "sv3pt5", "199")

    def lookup(set_code, card_number):
        return [card] if card_number in (None, "199") else []

    pipe = pipeline_mod.SetLockedScannerPipeline(lookup, required_frames=3)
    state = pipeline_mod.StreamState(active_bag_id=734, active_set_code="sv3pt5")
    frame = pipeline_mod.FrameObservation(sharpness_score=150.0, ocr_text="199/165")
    return pipeline_mod, pipe, state, frame


# ---------------------------------------------------------------------------
# Fakes
# ---------------------------------------------------------------------------


class _FakeCapture:
    def __init__(self, index):
        self.index = index

    def isOpened(self):  # noqa: N802 - mirrors OpenCV API
        return True

    def release(self):
        pass


def _fake_cv2():
    mod = types.ModuleType("cv2")
    mod.VideoCapture = _FakeCapture
    mod.COLOR_BGR2RGB = "BGR2RGB"
    mod.cvtColor = lambda image, code: ("converted", code, image)
    return mod


class _FakeDetection:
    def __init__(self, corners, card_present=True):
        self.corners = corners
        self.card_present = card_present


class _RecordingClient:
    """Fake ``VaultHttpClient`` whose ``register_stream_card`` replays scripted outcomes."""

    def __init__(self, outcomes):
        self.outcomes = list(outcomes)
        self.payloads: list[dict] = []

    def register_stream_card(self, payload):
        self.payloads.append(payload)
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


CREATED = {"univ_kort_id": "sv3pt5-199", "inventar_id": 734, "is_hit": True}
PAYLOAD = {"univ_kort_id": "sv3pt5-199", "enforce_set_lock": True}


# ---------------------------------------------------------------------------
# CollectorVision import, detection and embedding contract
# ---------------------------------------------------------------------------


def test_open_imports_published_collector_vision_package(adapter_mod, monkeypatch):
    cv_pkg = types.ModuleType("collector_vision")
    cv_pkg.NeuralCornerDetector = lambda: "detector"
    cv_pkg.NeuralEmbedder = lambda: "embedder"
    monkeypatch.setitem(sys.modules, "cv2", _fake_cv2())
    monkeypatch.setitem(sys.modules, "collector_vision", cv_pkg)
    monkeypatch.setitem(sys.modules, "rapidocr_onnxruntime", None)

    adapter = adapter_mod.CollectorVisionLiveAdapter(camera_index=0)
    adapter.open()

    assert adapter_mod.COLLECTOR_VISION_MODULE == "collector_vision"
    assert adapter._corner_detector == "detector"
    assert adapter._embedder == "embedder"


def test_open_warns_and_falls_back_when_collector_vision_missing(adapter_mod, monkeypatch, capsys):
    monkeypatch.setitem(sys.modules, "cv2", _fake_cv2())
    monkeypatch.setitem(sys.modules, "collector_vision", None)
    monkeypatch.setitem(sys.modules, "rapidocr_onnxruntime", None)

    adapter = adapter_mod.CollectorVisionLiveAdapter(camera_index=0)
    adapter.open()

    assert adapter._corner_detector is None
    assert adapter._embedder is None
    assert "collector_vision" in capsys.readouterr().err


def test_open_does_not_swallow_unrelated_missing_modules(adapter_mod, monkeypatch):
    monkeypatch.setitem(sys.modules, "cv2", _fake_cv2())
    monkeypatch.setitem(sys.modules, "rapidocr_onnxruntime", None)

    real_import = importlib.import_module

    def fake_import(name, package=None):
        if name == "collector_vision":
            raise ModuleNotFoundError("No module named 'some_internal_dep'", name="some_internal_dep")
        return real_import(name, package)

    monkeypatch.setattr(adapter_mod.importlib, "import_module", fake_import)
    with pytest.raises(ModuleNotFoundError):
        adapter_mod.CollectorVisionLiveAdapter(camera_index=0).open()


def test_detection_to_pixel_corners_scales_normalized_corners(adapter_mod):
    detection = _FakeDetection([(0.1, 0.2), (0.9, 0.2), (0.9, 0.8), (0.1, 0.8)])
    corners = adapter_mod.detection_to_pixel_corners(detection, 640, 480)
    assert len(corners) == 4
    flat = [value for point in corners for value in point]
    assert flat == pytest.approx([64.0, 96.0, 576.0, 96.0, 576.0, 384.0, 64.0, 384.0])


@pytest.mark.parametrize(
    "detection",
    [
        _FakeDetection([(0.1, 0.2), (0.9, 0.2), (0.9, 0.8), (0.1, 0.8)], card_present=False),
        _FakeDetection(None),
        _FakeDetection([(0.1, 0.2), (0.9, 0.2), (0.9, 0.8)]),
        object(),
    ],
)
def test_detection_to_pixel_corners_rejects_absent_or_malformed_detections(adapter_mod, detection):
    assert adapter_mod.detection_to_pixel_corners(detection, 640, 480) is None


def test_embedder_receives_rgb_pil_image_not_bgr_array(adapter_mod, monkeypatch):
    received = []

    class FakeEmbedder:
        def embed(self, image):
            received.append(image)
            return [0.25, 0.5, 0.75]

    pil_image = types.ModuleType("PIL.Image")
    pil_image.fromarray = lambda array: ("PIL", array)
    monkeypatch.setitem(sys.modules, "PIL.Image", pil_image)

    adapter = adapter_mod.CollectorVisionLiveAdapter()
    adapter._embedder = FakeEmbedder()
    embedding = adapter._embed_dewarped(_fake_cv2(), "bgr-crop")

    assert received == [("PIL", ("converted", "BGR2RGB", "bgr-crop"))]
    assert embedding == (0.25, 0.5, 0.75)


def test_live_dewarp_uses_detection_result_with_real_opencv(adapter_mod):
    np = pytest.importorskip("numpy")
    cv2 = pytest.importorskip("cv2")

    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    cv2.rectangle(frame, (200, 60), (440, 420), (255, 255, 255), thickness=-1)

    class Detector:
        def __init__(self, present):
            self.present = present

        def detect(self, image):
            assert image is frame
            return _FakeDetection(
                np.array([[200 / 640, 60 / 480], [440 / 640, 60 / 480],
                          [440 / 640, 420 / 480], [200 / 640, 420 / 480]], dtype="float32"),
                card_present=self.present,
            )

    adapter = adapter_mod.CollectorVisionLiveAdapter()
    adapter._corner_detector = Detector(present=True)
    dewarped = adapter._isolate_and_dewarp(cv2, frame)
    assert dewarped is not None
    assert (dewarped.shape[1], dewarped.shape[0]) == adapter_mod.DEWARPED_SIZE
    assert dewarped.mean() > 200  # the white card fills the dewarped crop

    adapter._corner_detector = Detector(present=False)
    assert adapter._isolate_and_dewarp(cv2, frame) is None


# ---------------------------------------------------------------------------
# Registration retry / latch policy
# ---------------------------------------------------------------------------


def test_registration_success_keeps_latch(adapter_mod, pipeline_and_frames):
    pipeline_mod, pipe, state, frame = pipeline_and_frames
    assert [pipe.process_frame(frame, state).status for _ in range(3)][-1] == "CONFIRMED"
    client = _RecordingClient([CREATED])
    sleeps: list[float] = []

    created = adapter_mod.register_confirmed_card(
        client, pipe, PAYLOAD, sleep_fn=sleeps.append, out=io.StringIO()
    )

    assert created == CREATED
    assert sleeps == []
    assert pipe.process_frame(frame, state).status == pipeline_mod.PipelineStatus.ALREADY_CONFIRMED


@pytest.mark.parametrize("status_code", [500, 502, 503, 408, 429])
def test_transient_api_error_is_retried_with_backoff(adapter_mod, pipeline_and_frames, status_code):
    _, pipe, _, _ = pipeline_and_frames
    client = _RecordingClient([
        adapter_mod.VaultApiError(status_code, "UPSTREAM", "temporarily unavailable"),
        CREATED,
    ])
    sleeps: list[float] = []

    created = adapter_mod.register_confirmed_card(
        client, pipe, PAYLOAD, backoff_seconds=0.5, sleep_fn=sleeps.append, out=io.StringIO()
    )

    assert created == CREATED
    assert len(client.payloads) == 2
    assert sleeps == [0.5]


def test_exhausted_transient_failures_release_latch_so_card_is_retried(
    adapter_mod, pipeline_and_frames
):
    pipeline_mod, pipe, state, frame = pipeline_and_frames
    assert [pipe.process_frame(frame, state).status for _ in range(3)][-1] == "CONFIRMED"
    client = _RecordingClient([adapter_mod.VaultConnectionError("backend down")] * 3)
    sleeps: list[float] = []
    out = io.StringIO()

    created = adapter_mod.register_confirmed_card(
        client, pipe, PAYLOAD, max_attempts=3, backoff_seconds=0.5, sleep_fn=sleeps.append, out=out
    )

    assert created is None
    assert len(client.payloads) == 3
    assert sleeps == [0.5, 1.0]
    assert "[FAILED]" in out.getvalue()
    # Latch released: the held card re-confirms over N fresh frames instead of ALREADY_CONFIRMED forever
    assert [pipe.process_frame(frame, state).status for _ in range(3)] == [
        pipeline_mod.PipelineStatus.PENDING_CONFIRMATION,
        pipeline_mod.PipelineStatus.PENDING_CONFIRMATION,
        pipeline_mod.PipelineStatus.CONFIRMED,
    ]


@pytest.mark.parametrize("status_code", [409, 400, 404, 422])
def test_permanent_rejection_is_not_retried_and_keeps_latch(
    adapter_mod, pipeline_and_frames, status_code
):
    pipeline_mod, pipe, state, frame = pipeline_and_frames
    assert [pipe.process_frame(frame, state).status for _ in range(3)][-1] == "CONFIRMED"
    client = _RecordingClient([adapter_mod.VaultApiError(status_code, "SET_LOCK", "wrong set")])
    sleeps: list[float] = []
    out = io.StringIO()

    created = adapter_mod.register_confirmed_card(
        client, pipe, PAYLOAD, sleep_fn=sleeps.append, out=out
    )

    assert created is None
    assert len(client.payloads) == 1
    assert sleeps == []
    assert f"[REJECTED {status_code}]" in out.getvalue()
    assert pipe.process_frame(frame, state).status == pipeline_mod.PipelineStatus.ALREADY_CONFIRMED


def test_register_confirmed_card_rejects_non_positive_attempts(adapter_mod, pipeline_and_frames):
    _, pipe, _, _ = pipeline_and_frames
    with pytest.raises(ValueError):
        adapter_mod.register_confirmed_card(_RecordingClient([]), pipe, PAYLOAD, max_attempts=0)
