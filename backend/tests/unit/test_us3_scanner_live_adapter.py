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


# ---------------------------------------------------------------------------
# Basic Energy recognition (Option A: OCR + Option B: Visual embeddings)
# ---------------------------------------------------------------------------


def _energy_and_set_catalog(pipeline_mod):
    C = pipeline_mod.CatalogCandidate
    return (
        C("sv3pt5-001", "Bulbasaur", "sv3pt5", "001", "NORMAL"),
        C("sv3pt5-207", "Basic Psychic Energy", "sv3pt5", "207", "HYPER"),
        C("sve-001", "Basic Grass Energy", "ENERGY", "001", "NORMAL", "https://example.test/sve1.png"),
        C("sve-002", "Basic Fire Energy", "ENERGY", "002", "NORMAL", "https://example.test/sve2.png"),
        C("sve-003", "Basic Water Energy", "ENERGY", "003", "NORMAL", "https://example.test/sve3.png"),
        C("sve-005", "Basic Psychic Energy", "ENERGY", "005", "NORMAL", "https://example.test/sve5.png"),
        C("sm1-172", "Fairy Energy", "ENERGY", "172", "NORMAL", "https://example.test/sm172.png"),
    )


def _strict_catalog_lookup(catalog):
    def lookup(set_code, card_number):
        return [
            c
            for c in catalog
            if (set_code is None or c.set_code.upper() == set_code.upper())
            and (card_number is None or c.card_number == card_number)
        ]

    return lookup


@pytest.mark.parametrize(
    ("ocr_text", "expected"),
    [
        ("SVE EN 001", "001"),
        ("SVE EN 002", "002"),
        ("SVEEN8", "008"),
        ("MEE EN 005", "005"),
        ("MEE 7", "007"),
        ("001/165", None),
        ("SVE EN 009", None),
        ("HP 70", None),
        (None, None),
    ],
)
def test_parse_basic_energy_number(adapter_mod, ocr_text, expected):
    pipeline_mod = importlib.import_module("scanner_adapter.pipeline")
    assert pipeline_mod.parse_basic_energy_number(ocr_text) == expected


@pytest.mark.parametrize(
    ("ocr_name", "expected"),
    [
        ("Basic Grass Energy", "grass"),
        ("Basic Fire Energy", "fire"),
        ("Fairy Energy", "fairy"),
        ("Energy Sticker", None),
        ("Jet Energy", None),
        ("Basic Psychic Energy Trainer", None),
        ("Charizard ex HP 330", None),
        ("ENERGY", None),
        (None, None),
    ],
)
def test_parse_basic_energy_type(adapter_mod, ocr_name, expected):
    pipeline_mod = importlib.import_module("scanner_adapter.pipeline")
    assert pipeline_mod.parse_basic_energy_type(ocr_name) == expected


def test_option_a_basic_energy_ocr_confirms_under_set_lock_without_colliding_with_set_cards(
    adapter_mod,
):
    pipeline_mod = importlib.import_module("scanner_adapter.pipeline")
    catalog = _energy_and_set_catalog(pipeline_mod)
    pipe = pipeline_mod.SetLockedScannerPipeline(_strict_catalog_lookup(catalog), required_frames=2)
    locked = pipeline_mod.StreamState(active_bag_id=734, active_set_code="sv3pt5")

    # 1) Scarlet & Violet Basic Fire Energy (SVE EN 002, no "/Y") confirms sve-002
    sv_fire = pipeline_mod.FrameObservation(
        sharpness_score=150.0, ocr_text="SVE EN 002", ocr_name="Basic Fire Energy"
    )
    decisions = [pipe.process_frame(sv_fire, locked) for _ in range(2)]
    assert decisions[-1].status == pipeline_mod.PipelineStatus.CONFIRMED
    assert decisions[-1].confirmed_univ_kort_id == "sve-002"
    assert decisions[-1].matched_via == "OCR"
    assert decisions[-1].registration_payload == {"univ_kort_id": "sve-002", "enforce_set_lock": True}

    # 2) Fairy Energy matched via header text alone when no footer number exists
    pipe.reset()
    fairy = pipeline_mod.FrameObservation(
        sharpness_score=150.0, ocr_text=None, ocr_name="Fairy Energy"
    )
    assert [pipe.process_frame(fairy, locked) for _ in range(2)][-1].confirmed_univ_kort_id == "sm1-172"

    # 3) Normal set card #001 (Bulbasaur 001/165) NEVER collides with sve-001
    pipe.reset()
    bulba = pipeline_mod.FrameObservation(sharpness_score=150.0, ocr_text="001/165", ocr_name="Bulbasaur")
    assert [pipe.process_frame(bulba, locked) for _ in range(2)][-1].confirmed_univ_kort_id == "sv3pt5-001"

    # 4) Gold Hyper Rare Basic Psychic Energy (207/165) matches sv3pt5-207, NOT sve-005
    pipe.reset()
    gold = pipeline_mod.FrameObservation(
        sharpness_score=150.0, ocr_text="207/165", ocr_name="Basic Psychic Energy"
    )
    assert [pipe.process_frame(gold, locked) for _ in range(2)][-1].confirmed_univ_kort_id == "sv3pt5-207"


def test_option_b_energy_visual_fallback_and_non_energy_header_guard(adapter_mod):
    pipeline_mod = importlib.import_module("scanner_adapter.pipeline")
    catalog = _energy_and_set_catalog(pipeline_mod)

    adapter = adapter_mod.CollectorVisionLiveAdapter(
        reference_embeddings={
            "sve-001": (1.0, 0.0, 0.0),
            "sve-003": (0.0, 1.0, 0.0),
        }
    )
    pipe = pipeline_mod.SetLockedScannerPipeline(
        _strict_catalog_lookup(catalog),
        visual_matcher=adapter.match_embedding,
        required_frames=2,
        min_visual_confidence=0.85,
    )
    locked = pipeline_mod.StreamState(active_bag_id=734, active_set_code="sv3pt5")

    # SWSH-style Basic Water Energy: no footer number, header only says "ENERGY" -> visual match!
    swsh_water = pipeline_mod.FrameObservation(
        sharpness_score=150.0,
        ocr_text=None,
        ocr_name="ENERGY",
        visual_embedding=(0.0, 0.99, 0.05),
    )
    decisions = [pipe.process_frame(swsh_water, locked) for _ in range(2)]
    assert decisions[-1].status == pipeline_mod.PipelineStatus.CONFIRMED
    assert decisions[-1].confirmed_univ_kort_id == "sve-003"
    assert decisions[-1].matched_via == "VISUAL"

    # Glared Grass Pokémon (ocr_text=None, header has "HP 70") must NEVER match Basic Grass Energy
    pipe.reset()
    glared_pokemon = pipeline_mod.FrameObservation(
        sharpness_score=150.0,
        ocr_text=None,
        ocr_name="Bulbasaur HP 70",
        visual_embedding=(1.0, 0.0, 0.0),
    )
    blocked_locked = pipe.process_frame(glared_pokemon, locked)
    assert blocked_locked.status == pipeline_mod.PipelineStatus.MANUAL_REQUIRED
    assert blocked_locked.confirmed_univ_kort_id is None

    # Guard also applies in ALL-sets mode
    all_sets = pipeline_mod.StreamState(active_bag_id=734, active_set_code="ALL")
    blocked_all = pipe.process_frame(glared_pokemon, all_sets)
    assert blocked_all.status == pipeline_mod.PipelineStatus.MANUAL_REQUIRED


def test_load_energy_reference_embeddings_downloads_caches_and_degrades_gracefully(
    adapter_mod, monkeypatch, tmp_path
):
    pipeline_mod = importlib.import_module("scanner_adapter.pipeline")
    energy_cards = [
        pipeline_mod.CatalogCandidate(
            "sve-001", "Basic Grass Energy", "ENERGY", "001", "NORMAL", "https://example.test/sve1.png"
        ),
        pipeline_mod.CatalogCandidate(
            "sve-002", "Basic Fire Energy", "ENERGY", "002", "NORMAL", "https://example.test/sve2.png"
        ),
    ]

    class FakeClient:
        def lookup_catalog(self, set_code=None, card_number=None):
            assert set_code == "ENERGY"
            return energy_cards

    class FakeImage:
        def __init__(self, payload):
            self.payload = payload

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def convert(self, mode):
            assert mode == "RGB"
            return self

        def resize(self, size):
            assert size == adapter_mod.DEWARPED_SIZE
            return self

    pil_mod = types.ModuleType("PIL.Image")
    pil_mod.open = lambda buf: FakeImage(buf.read())
    monkeypatch.setitem(sys.modules, "PIL.Image", pil_mod)

    class FakeEmbedder:
        def embed(self, img):
            return [1.0, 0.0] if img.payload == b"grass-png" else [0.0, 1.0]

    downloads: list[str] = []

    class FakeResp:
        def __init__(self, data):
            self._data = data

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def read(self):
            return self._data

    def fake_urlopen(req, timeout):
        downloads.append(req.full_url)
        return FakeResp(b"grass-png" if "sve1" in req.full_url else b"fire-png")

    adapter = adapter_mod.CollectorVisionLiveAdapter()
    adapter._embedder = FakeEmbedder()
    out = io.StringIO()

    first = adapter_mod.load_energy_reference_embeddings(
        FakeClient(), adapter, cache_dir=tmp_path, urlopen_fn=fake_urlopen, out=out
    )
    assert first == {"sve-001": (1.0, 0.0), "sve-002": (0.0, 1.0)}
    assert adapter.reference_embeddings == first
    assert len(downloads) == 2
    assert (tmp_path / "sve-001.png").is_file()
    assert "Loaded 2/2 Basic Energy" in out.getvalue()

    # Second run loads from disk cache with 0 network calls
    adapter2 = adapter_mod.CollectorVisionLiveAdapter()
    adapter2._embedder = FakeEmbedder()
    downloads.clear()
    second = adapter_mod.load_energy_reference_embeddings(
        FakeClient(), adapter2, cache_dir=tmp_path, urlopen_fn=fake_urlopen, out=io.StringIO()
    )
    assert second == first
    assert downloads == []

    # Offline failure degrades gracefully without raising
    adapter3 = adapter_mod.CollectorVisionLiveAdapter()
    adapter3._embedder = FakeEmbedder()

    def failing_urlopen(req, timeout):
        raise OSError("network unreachable")

    offline = adapter_mod.load_energy_reference_embeddings(
        FakeClient(),
        adapter3,
        cache_dir=tmp_path / "empty_cache",
        urlopen_fn=failing_urlopen,
        out=io.StringIO(),
    )
    assert offline == {}
