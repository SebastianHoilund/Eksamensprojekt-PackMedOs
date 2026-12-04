"""Optional local MJPEG live preview for the Streamer UI (Phase 13, D3).

Pure standard library (``http.server`` + ``threading``): the webcam loop in
``collectorvision_adapter.py`` pushes JPEG frames (already annotated with the
card box and streak status) and pipeline status into a ``PreviewState``; a
``PreviewServer`` serves them to the browser:

  * ``GET /stream.mjpg`` — ``multipart/x-mixed-replace`` MJPEG stream for an ``<img>``
  * ``GET /status``      — JSON with pipeline status, streak and stream lock

Security: the server binds to the loopback interface only and sends CORS
headers only to ``http://localhost:<port>`` / ``http://127.0.0.1:<port>``
origins (the Docker-hosted frontend on the same machine). It never talks to the
backend and the backend never imports this module (AGPL-3.0 process boundary).
"""

from __future__ import annotations

import json
import re
import threading
import time
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

DEFAULT_PREVIEW_PORT = 8090
PREVIEW_HOST = "127.0.0.1"
MJPEG_BOUNDARY = "frame"
_ALLOWED_ORIGIN = re.compile(r"^http://(localhost|127\.0\.0\.1)(:\d{1,5})?$")
_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost"})


def is_allowed_origin(origin: str | None) -> bool:
    """Only same-machine browser origins may read ``/status`` cross-origin."""
    return bool(origin) and _ALLOWED_ORIGIN.match(origin) is not None


def mjpeg_part(jpeg: bytes) -> bytes:
    """One part of a ``multipart/x-mixed-replace; boundary=frame`` body."""
    if not isinstance(jpeg, (bytes, bytearray)) or not jpeg:
        raise ValueError("jpeg must be non-empty bytes")
    header = (
        f"--{MJPEG_BOUNDARY}\r\n"
        "Content-Type: image/jpeg\r\n"
        f"Content-Length: {len(jpeg)}\r\n\r\n"
    ).encode("ascii")
    return header + bytes(jpeg) + b"\r\n"


def build_status_payload(
    *,
    status: str,
    streak: int,
    required_frames: int,
    active_bag_id: int | None,
    active_set_code: str,
    candidate_univ_kort_id: str | None = None,
    last_registered: str | None = None,
    message: str | None = None,
) -> dict[str, Any]:
    """JSON-safe status for ``/status`` (and the on-frame overlay text)."""
    return {
        "status": status,
        "streak": max(0, int(streak)),
        "required_frames": int(required_frames),
        "active_bag_id": active_bag_id,
        "active_set_code": active_set_code,
        "candidate_univ_kort_id": candidate_univ_kort_id,
        "last_registered": last_registered,
        "message": message,
    }


def overlay_label(payload: dict[str, Any]) -> str:
    """Short text drawn on the preview frame, e.g. ``PENDING_CONFIRMATION 2/3 · sv3pt5``."""
    text = f"{payload['status']} {payload['streak']}/{payload['required_frames']}"
    if payload.get("candidate_univ_kort_id"):
        text += f" {payload['candidate_univ_kort_id']}"
    return f"{text} | set {payload['active_set_code']}"


@dataclass
class PreviewState:
    """Latest frame + status shared between the camera loop and HTTP threads."""

    _frame: bytes | None = None
    _frame_seq: int = 0
    _status: dict[str, Any] = field(default_factory=lambda: build_status_payload(
        status="STARTING", streak=0, required_frames=0,
        active_bag_id=None, active_set_code="ALL",
    ))
    _updated_at: float = 0.0
    _cond: threading.Condition = field(default_factory=threading.Condition)

    def publish(self, jpeg: bytes | None, status: dict[str, Any]) -> None:
        with self._cond:
            if jpeg:
                self._frame = bytes(jpeg)
                self._frame_seq += 1
            self._status = dict(status)
            self._updated_at = time.time()
            self._cond.notify_all()

    def status(self) -> dict[str, Any]:
        with self._cond:
            return {
                **self._status,
                "frame_seq": self._frame_seq,
                "updated_at": self._updated_at or None,
            }

    def wait_for_frame(self, after_seq: int, timeout: float = 1.0) -> tuple[int, bytes | None]:
        """Block until a frame newer than ``after_seq`` exists (or ``timeout``)."""
        with self._cond:
            self._cond.wait_for(lambda: self._frame_seq > after_seq, timeout=timeout)
            return self._frame_seq, self._frame


class _PreviewHandler(BaseHTTPRequestHandler):
    server: _PreviewHttpServer  # type: ignore[assignment]
    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002 - stdlib signature
        return  # keep the scanner console readable

    def _cors(self) -> None:
        origin = self.headers.get("Origin")
        if is_allowed_origin(origin):
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")

    def do_OPTIONS(self) -> None:  # noqa: N802 - stdlib naming
        self.send_response(204)
        self._cors()
        self.send_header("Access-Control-Allow-Methods", "GET")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802 - stdlib naming
        path = self.path.split("?", 1)[0]
        if path == "/status":
            body = json.dumps(self.server.state.status()).encode("utf-8")
            self.send_response(200)
            self._cors()
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if path == "/stream.mjpg":
            self._stream()
            return
        body = b'{"error":"not found"}'
        self.send_response(404)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _stream(self) -> None:
        self.close_connection = True
        self.send_response(200)
        self._cors()
        self.send_header("Content-Type", f"multipart/x-mixed-replace; boundary={MJPEG_BOUNDARY}")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        seq = 0
        state = self.server.state
        try:
            while not self.server.stopping.is_set():
                seq, frame = state.wait_for_frame(seq, timeout=1.0)
                if frame is None:
                    continue
                self.wfile.write(mjpeg_part(frame))
                self.wfile.flush()
                if self.server.max_parts is not None:
                    self.server.max_parts -= 1
                    if self.server.max_parts <= 0:
                        return
        except (BrokenPipeError, ConnectionResetError):
            return  # browser closed the <img>


class _PreviewHttpServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address: tuple[str, int], state: PreviewState) -> None:
        super().__init__(address, _PreviewHandler)
        self.state = state
        self.stopping = threading.Event()
        self.max_parts: int | None = None  # tests only: end a stream after N parts


class PreviewServer:
    """Background MJPEG/status server on the loopback interface."""

    def __init__(
        self,
        state: PreviewState,
        port: int = DEFAULT_PREVIEW_PORT,
        host: str = PREVIEW_HOST,
    ) -> None:
        if host not in _LOOPBACK_HOSTS:
            raise ValueError("The preview server only binds to the loopback interface")
        if isinstance(port, bool) or not isinstance(port, int) or not 0 <= port <= 65535:
            raise ValueError("port must be an integer in 0..65535")
        self.state = state
        self._address = (host, port)
        self._httpd: _PreviewHttpServer | None = None
        self._thread: threading.Thread | None = None

    @property
    def port(self) -> int:
        if self._httpd is None:
            raise RuntimeError("Preview server is not running")
        return int(self._httpd.server_address[1])

    @property
    def url(self) -> str:
        return f"http://localhost:{self.port}/stream.mjpg"

    def start(self) -> PreviewServer:
        self._httpd = _PreviewHttpServer(self._address, self.state)
        self._thread = threading.Thread(
            target=self._httpd.serve_forever, name="mjpeg-preview", daemon=True
        )
        self._thread.start()
        return self

    def stop(self) -> None:
        if self._httpd is not None:
            self._httpd.stopping.set()
            self._httpd.shutdown()
            self._httpd.server_close()
            self._httpd = None

    def __enter__(self) -> PreviewServer:
        return self.start()

    def __exit__(self, *exc: object) -> None:
        self.stop()
