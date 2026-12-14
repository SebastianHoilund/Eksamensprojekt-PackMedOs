"""Pack Med Os – Lokal TkInter GUI-launcher til Docker-system og kortscanner.

Starter og stopper Docker Compose-stakken samt den lokale kortscanner
(``scanner_adapter/collectorvision_adapter.py``) fra ét simpelt vindue med
kamera-valg, hurtiglinks til :8080/:8081, foldbare avancerede indstillinger
og foldbar live-log.

Bruger udelukkende Python-standardbiblioteket (``tkinter``, ``subprocess``,
``threading``, ``urllib.request``) og respekterer AGPL-3.0-procesgrænsen
(``backend/`` importerer aldrig ``scanner_adapter/``).

Kør direkte via ``start_packmedos.bat`` i repo-roden eller:
    python scanner_adapter/launcher.py
"""

from __future__ import annotations

from collections.abc import Callable
import json
import os
from pathlib import Path
import queue
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import urllib.error
import urllib.request
import webbrowser

REPO_ROOT = Path(__file__).resolve().parent.parent
ADAPTER_SCRIPT = REPO_ROOT / "scanner_adapter" / "collectorvision_adapter.py"
ENV_FILE = REPO_ROOT / ".env"

FRONTEND_URL = "http://localhost:8080"
SWAGGER_URL = "http://localhost:8081"
SHOP_URL = "http://localhost:8080/shop.html"
DEFAULT_BACKEND_URL = "http://localhost:8000"
DEFAULT_PREVIEW_PORT = "8090"
DEFAULT_RESOLUTION = "1920x1080"
DEFAULT_REQUIRED_FRAMES = "3"
DEFAULT_MIN_SHARPNESS = "100.0"

MAX_LOG_LINES = 1000
_SUBPROCESS_FLAGS = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0


def find_scanner_python() -> Path:
    """Locate the scanner virtual environment Python, falling back to current Python."""
    override = os.environ.get("PMO_SCANNER_PYTHON", "").strip()
    if override:
        candidate = Path(override)
        if candidate.is_file():
            return candidate

    candidates = [
        Path.home() / ".venvs" / "pmo-scanner" / "Scripts" / "python.exe",
        Path.home() / ".venvs" / "pmo-scanner" / "bin" / "python",
        REPO_ROOT / ".venv" / "Scripts" / "python.exe",
        REPO_ROOT / ".venv" / "bin" / "python",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate

    return Path(sys.executable)


def parse_camera_index(label: str) -> int:
    """Extract leading integer camera index from a combobox label like '0 – Kamera #0'."""
    token = label.strip().split(" ", 1)[0].split("–", 1)[0].split("-", 1)[0].strip()
    return int(token)


def probe_cameras(python_exe: Path, max_index: int = 5) -> tuple[list[tuple[int, str]], str | None]:
    """Probe available webcam indices via OpenCV inside the scanner Python environment.

    Returns ``(cameras, error_message)`` where ``cameras`` is a list of
    ``(index, description)`` tuples.
    """
    probe_code = (
        "import json, os, sys\n"
        "try:\n"
        "    import cv2\n"
        "except ImportError:\n"
        "    print(json.dumps({'error': 'opencv-python er ikke installeret i scanner-miljøet'}))\n"
        "    sys.exit(0)\n"
        "try:\n"
        "    cv2.utils.logging.setLogLevel(cv2.utils.logging.LOG_LEVEL_SILENT)\n"
        "except Exception:\n"
        "    pass\n"
        "backend = cv2.CAP_DSHOW if os.name == 'nt' else cv2.CAP_ANY\n"
        "found = []\n"
        f"for idx in range({int(max_index) + 1}):\n"
        "    cap = cv2.VideoCapture(idx, backend)\n"
        "    if cap.isOpened():\n"
        "        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)\n"
        "        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)\n"
        "        res = f'{w}x{h}' if w > 0 and h > 0 else 'tilgængelig'\n"
        "        found.append([idx, f'{idx} – Kamera #{idx} ({res})'])\n"
        "        cap.release()\n"
        "print(json.dumps({'cameras': found}))\n"
    )
    try:
        proc = subprocess.run(
            [str(python_exe), "-c", probe_code],
            capture_output=True,
            text=True,
            timeout=15,
            creationflags=_SUBPROCESS_FLAGS,
        )
    except Exception as exc:
        return [], f"Kunne ikke søge efter kameraer: {exc}"

    raw = (proc.stdout or "").strip().splitlines()
    if not raw:
        err = (proc.stderr or "").strip() or "Intet svar fra kamera-søgning."
        return [], err

    try:
        data = json.loads(raw[-1])
    except json.JSONDecodeError:
        return [], f"Uventet svar fra kamera-søgning: {raw[-1]}"

    if "error" in data:
        return [], str(data["error"])

    cameras = [(int(idx), str(desc)) for idx, desc in data.get("cameras", [])]
    return cameras, None


def check_backend_health(base_url: str, timeout: float = 1.5) -> bool:
    """Return True if the Pack Med Os backend health endpoint answers HTTP 200."""
    url = f"{base_url.rstrip('/')}/api/v1/health"
    req = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status == 200
    except (urllib.error.URLError, TimeoutError, OSError):
        return False


def check_docker_running() -> tuple[bool, int]:
    """Return ``(is_running, running_container_count)`` for this Compose project."""
    try:
        proc = subprocess.run(
            ["docker", "compose", "ps", "--status", "running", "-q"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            timeout=5,
            creationflags=_SUBPROCESS_FLAGS,
        )
        if proc.returncode != 0:
            return False, 0
        lines = [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]
        return len(lines) > 0, len(lines)
    except Exception:
        return False, 0


class CollapsibleSection(ttk.Frame):
    """A dropdown-like collapsible panel with a clickable header."""

    def __init__(self, parent: tk.Widget, title: str, *, expanded: bool = False) -> None:
        super().__init__(parent)
        self._title = title
        self._expanded = expanded

        self._header_btn = ttk.Button(
            self,
            text=self._label(),
            command=self.toggle,
            style="Toggle.TButton",
        )
        self._header_btn.pack(fill="x")

        self.body = ttk.Frame(self, padding=(10, 8, 10, 8))
        if self._expanded:
            self.body.pack(fill="both", expand=True)

    def _label(self) -> str:
        arrow = "▾" if self._expanded else "▸"
        return f"{arrow}  {self._title}"

    def toggle(self) -> None:
        self.set_expanded(not self._expanded)

    def set_expanded(self, expanded: bool) -> None:
        if self._expanded == expanded:
            return
        self._expanded = expanded
        self._header_btn.configure(text=self._label())
        if self._expanded:
            self.body.pack(fill="both", expand=True)
        else:
            self.body.pack_forget()


class ShutdownDialog(tk.Toplevel):
    """Modal dialog asking which running components to stop when closing the GUI."""

    def __init__(
        self,
        parent: tk.Tk,
        *,
        scanner_running: bool,
        docker_running: bool,
    ) -> None:
        super().__init__(parent)
        self.title("Luk Pack Med Os ned")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self.confirmed = False
        self.stop_scanner_var = tk.BooleanVar(value=scanner_running)
        self.stop_docker_var = tk.BooleanVar(value=False)

        container = ttk.Frame(self, padding=16)
        container.pack(fill="both", expand=True)

        if scanner_running and docker_running:
            msg = "Både kortscanneren og Docker-systemet kører.\nVælg hvilke dele der skal lukkes ned:"
        else:
            msg = "Docker-systemet kører stadig i baggrunden.\nVil du stoppe Docker før vinduet lukkes?"

        ttk.Label(container, text=msg, justify="left").pack(anchor="w", pady=(0, 12))

        if scanner_running:
            ttk.Checkbutton(
                container,
                text="Stop kortscanneren",
                variable=self.stop_scanner_var,
            ).pack(anchor="w", pady=2)

        if docker_running:
            ttk.Checkbutton(
                container,
                text="Stop Docker-systemet (docker compose down)",
                variable=self.stop_docker_var,
            ).pack(anchor="w", pady=2)

        btn_row = ttk.Frame(container)
        btn_row.pack(fill="x", pady=(14, 0))

        ttk.Button(btn_row, text="Annullér", command=self._on_cancel).pack(side="right")
        ttk.Button(
            btn_row,
            text="Luk ned & afslut",
            command=self._on_confirm,
            style="Primary.TButton",
        ).pack(side="right", padx=(0, 8))

        self.protocol("WM_DELETE_WINDOW", self._on_cancel)
        self.update_idletasks()
        x = parent.winfo_rootx() + max((parent.winfo_width() - self.winfo_width()) // 2, 20)
        y = parent.winfo_rooty() + max((parent.winfo_height() - self.winfo_height()) // 2, 20)
        self.geometry(f"+{x}+{y}")

    def _on_confirm(self) -> None:
        self.confirmed = True
        self.destroy()

    def _on_cancel(self) -> None:
        self.confirmed = False
        self.destroy()


class PackMedOsLauncher(tk.Tk):
    """Main TkInter control panel for Pack Med Os Docker stack & local card scanner."""

    def __init__(self) -> None:
        super().__init__()
        self.title("Pack Med Os – Kontrolpanel")
        self.minsize(560, 420)
        self.geometry("600x480")

        self._log_queue: queue.Queue[str] = queue.Queue()
        self._scanner_proc: subprocess.Popen[str] | None = None
        self._active_camera_index: int | None = None
        self._docker_running = False
        self._backend_healthy = False
        self._docker_busy = False
        self._closing = False

        # Form variables
        self.camera_var = tk.StringVar(value="0 – Kamera #0")
        self.preview_port_var = tk.StringVar(value=DEFAULT_PREVIEW_PORT)
        self.resolution_var = tk.StringVar(value=DEFAULT_RESOLUTION)
        self.required_frames_var = tk.StringVar(value=DEFAULT_REQUIRED_FRAMES)
        self.min_sharpness_var = tk.StringVar(value=DEFAULT_MIN_SHARPNESS)
        self.backend_url_var = tk.StringVar(value=DEFAULT_BACKEND_URL)
        self.python_path_var = tk.StringVar(value=str(find_scanner_python()))

        self._setup_styles()
        self._build_ui()

        self.protocol("WM_DELETE_WINDOW", self._on_window_close)

        self._enqueue_log(f"[INFO] Projektmappe: {REPO_ROOT}")
        self._enqueue_log(f"[INFO] Scanner Python: {self.python_path_var.get()}")
        if not ENV_FILE.is_file():
            self._enqueue_log("[WARN] .env ikke fundet i projektroden — kopiér .env.example til .env før opstart.")

        self._drain_log_queue()
        self._schedule_status_poll(initial=True)

    # ------------------------------------------------------------------ UI --

    def _setup_styles(self) -> None:
        style = ttk.Style(self)
        try:
            style.theme_use("vista" if os.name == "nt" else "clam")
        except tk.TclError:
            pass

        style.configure("Title.TLabel", font=("Segoe UI", 14, "bold"))
        style.configure("Subtitle.TLabel", font=("Segoe UI", 9), foreground="#555555")
        style.configure("Section.TLabelframe.Label", font=("Segoe UI", 10, "bold"))
        style.configure("Primary.TButton", font=("Segoe UI", 10, "bold"), padding=(12, 6))
        style.configure("Toggle.TButton", anchor="w", padding=(8, 4))
        style.configure("StatusOk.TLabel", foreground="#1b7f37", font=("Segoe UI", 9, "bold"))
        style.configure("StatusWarn.TLabel", foreground="#b25e09", font=("Segoe UI", 9, "bold"))
        style.configure("StatusOff.TLabel", foreground="#666666", font=("Segoe UI", 9))

    def _build_ui(self) -> None:
        outer = ttk.Frame(self, padding=14)
        outer.pack(fill="both", expand=True)

        # Header + Master "Start alt" button
        header = ttk.Frame(outer)
        header.pack(fill="x", pady=(0, 10))

        title_col = ttk.Frame(header)
        title_col.pack(side="left", fill="x", expand=True)
        ttk.Label(title_col, text="Pack Med Os – Kontrolpanel", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            title_col,
            text="Start Docker-system og lokal kortscanner med ét klik",
            style="Subtitle.TLabel",
        ).pack(anchor="w")

        self.start_all_btn = ttk.Button(
            header,
            text="▶ Start alt",
            style="Primary.TButton",
            command=self._on_start_all,
        )
        self.start_all_btn.pack(side="right", padx=(10, 0))

        # Quick browser links
        links_row = ttk.Frame(outer)
        links_row.pack(fill="x", pady=(0, 10))
        ttk.Button(
            links_row,
            text="Åbn Frontend (:8080)",
            command=lambda: webbrowser.open(FRONTEND_URL),
        ).pack(side="left", padx=(0, 6))
        ttk.Button(
            links_row,
            text="Swagger UI (:8081)",
            command=lambda: webbrowser.open(SWAGGER_URL),
        ).pack(side="left", padx=(0, 6))
        ttk.Button(
            links_row,
            text="Demo-shop (:8080/shop.html)",
            command=lambda: webbrowser.open(SHOP_URL),
        ).pack(side="left")

        # Section 1: Docker Compose
        docker_frame = ttk.LabelFrame(
            outer, text="Docker-system", padding=(10, 8), style="Section.TLabelframe"
        )
        docker_frame.pack(fill="x", pady=(0, 10))

        docker_row = ttk.Frame(docker_frame)
        docker_row.pack(fill="x")

        self.docker_status_lbl = ttk.Label(
            docker_row, text="○ Tjekker Docker-status...", style="StatusOff.TLabel"
        )
        self.docker_status_lbl.pack(side="left", fill="x", expand=True)

        self.docker_stop_btn = ttk.Button(
            docker_row, text="Stop Docker", command=self._on_stop_docker
        )
        self.docker_stop_btn.pack(side="right")

        self.docker_start_btn = ttk.Button(
            docker_row, text="Start Docker", command=self._on_start_docker
        )
        self.docker_start_btn.pack(side="right", padx=(0, 6))

        # Section 2: Kortscanner & Kamera
        scanner_frame = ttk.LabelFrame(
            outer, text="Kortscanner & Kamera", padding=(10, 8), style="Section.TLabelframe"
        )
        scanner_frame.pack(fill="x", pady=(0, 10))

        cam_row = ttk.Frame(scanner_frame)
        cam_row.pack(fill="x", pady=(0, 8))

        ttk.Label(cam_row, text="Kamera:").pack(side="left", padx=(0, 8))
        self.camera_combo = ttk.Combobox(
            cam_row,
            textvariable=self.camera_var,
            values=["0 – Kamera #0", "1 – Kamera #1", "2 – Kamera #2", "3 – Kamera #3"],
            width=30,
        )
        self.camera_combo.pack(side="left", fill="x", expand=True, padx=(0, 6))
        self.camera_combo.bind("<<ComboboxSelected>>", self._on_camera_changed)

        self.find_cam_btn = ttk.Button(
            cam_row, text="Find kameraer", command=self._on_find_cameras
        )
        self.find_cam_btn.pack(side="right")

        scan_ctrl_row = ttk.Frame(scanner_frame)
        scan_ctrl_row.pack(fill="x")

        self.scanner_status_lbl = ttk.Label(
            scan_ctrl_row, text="○ Stoppet", style="StatusOff.TLabel"
        )
        self.scanner_status_lbl.pack(side="left", fill="x", expand=True)

        self.scanner_stop_btn = ttk.Button(
            scan_ctrl_row,
            text="Stop scanner",
            command=self._on_stop_scanner,
            state="disabled",
        )
        self.scanner_stop_btn.pack(side="right")

        self.scanner_start_btn = ttk.Button(
            scan_ctrl_row, text="Start scanner", command=self._on_start_scanner
        )
        self.scanner_start_btn.pack(side="right", padx=(0, 6))

        # Section 3: Collapsible Advanced Settings
        self.adv_section = CollapsibleSection(outer, "Avancerede indstillinger", expanded=False)
        self.adv_section.pack(fill="x", pady=(0, 6))

        adv = self.adv_section.body
        adv.columnconfigure(1, weight=1)
        adv.columnconfigure(3, weight=1)

        ttk.Label(adv, text="Preview-port:").grid(row=0, column=0, sticky="w", padx=(0, 6), pady=3)
        ttk.Entry(adv, textvariable=self.preview_port_var, width=12).grid(
            row=0, column=1, sticky="ew", padx=(0, 14), pady=3
        )

        ttk.Label(adv, text="Opløsning:").grid(row=0, column=2, sticky="w", padx=(0, 6), pady=3)
        ttk.Combobox(
            adv,
            textvariable=self.resolution_var,
            values=["1920x1080", "1280x720", "640x480"],
            width=14,
        ).grid(row=0, column=3, sticky="ew", pady=3)

        ttk.Label(adv, text="Required frames:").grid(row=1, column=0, sticky="w", padx=(0, 6), pady=3)
        ttk.Entry(adv, textvariable=self.required_frames_var, width=12).grid(
            row=1, column=1, sticky="ew", padx=(0, 14), pady=3
        )

        ttk.Label(adv, text="Min sharpness:").grid(row=1, column=2, sticky="w", padx=(0, 6), pady=3)
        ttk.Entry(adv, textvariable=self.min_sharpness_var, width=14).grid(
            row=1, column=3, sticky="ew", pady=3
        )

        ttk.Label(adv, text="Backend URL:").grid(row=2, column=0, sticky="w", padx=(0, 6), pady=3)
        ttk.Entry(adv, textvariable=self.backend_url_var).grid(
            row=2, column=1, columnspan=3, sticky="ew", pady=3
        )

        ttk.Label(adv, text="Scanner Python:").grid(row=3, column=0, sticky="w", padx=(0, 6), pady=3)
        py_row = ttk.Frame(adv)
        py_row.grid(row=3, column=1, columnspan=3, sticky="ew", pady=3)
        ttk.Entry(py_row, textvariable=self.python_path_var).pack(side="left", fill="x", expand=True)
        ttk.Button(py_row, text="Vælg...", width=8, command=self._on_browse_python).pack(
            side="right", padx=(6, 0)
        )

        # Section 4: Collapsible Live Log
        self.log_section = CollapsibleSection(outer, "Live log (Docker & Scanner)", expanded=False)
        self.log_section.pack(fill="both", expand=True)

        log_toolbar = ttk.Frame(self.log_section.body)
        log_toolbar.pack(fill="x", pady=(0, 4))
        ttk.Button(log_toolbar, text="Ryd log", command=self._clear_log).pack(side="right")

        log_wrap = ttk.Frame(self.log_section.body)
        log_wrap.pack(fill="both", expand=True)

        self.log_text = tk.Text(
            log_wrap,
            height=10,
            wrap="word",
            state="disabled",
            bg="#15171c",
            fg="#e4e7ec",
            font=("Consolas", 9),
            relief="flat",
            padx=6,
            pady=4,
        )
        log_scroll = ttk.Scrollbar(log_wrap, orient="vertical", command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=log_scroll.set)
        self.log_text.pack(side="left", fill="both", expand=True)
        log_scroll.pack(side="right", fill="y")

    # ------------------------------------------------------------ Logging --

    def _enqueue_log(self, line: str) -> None:
        self._log_queue.put(line.rstrip("\r\n"))

    def _drain_log_queue(self) -> None:
        if self._closing:
            return
        lines: list[str] = []
        while True:
            try:
                lines.append(self._log_queue.get_nowait())
            except queue.Empty:
                break

        if lines:
            self.log_text.configure(state="normal")
            for ln in lines:
                self.log_text.insert("end", ln + "\n")
            line_count = int(self.log_text.index("end-1c").split(".")[0])
            if line_count > MAX_LOG_LINES:
                self.log_text.delete("1.0", f"{line_count - MAX_LOG_LINES}.0")
            self.log_text.see("end")
            self.log_text.configure(state="disabled")

        self.after(120, self._drain_log_queue)

    def _clear_log(self) -> None:
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")

    # ------------------------------------------------------------- Status --

    def _is_scanner_running(self) -> bool:
        return self._scanner_proc is not None and self._scanner_proc.poll() is None

    def _update_ui_state(self) -> None:
        if self._closing:
            return

        # Docker status
        if self._docker_busy:
            self.docker_status_lbl.configure(text="● Arbejder...", style="StatusWarn.TLabel")
            self.docker_start_btn.configure(state="disabled")
            self.docker_stop_btn.configure(state="disabled")
        elif self._docker_running and self._backend_healthy:
            self.docker_status_lbl.configure(
                text="● Kører (Backend klar på :8000)", style="StatusOk.TLabel"
            )
            self.docker_start_btn.configure(state="disabled")
            self.docker_stop_btn.configure(state="normal")
        elif self._docker_running:
            self.docker_status_lbl.configure(
                text="● Starter containere...", style="StatusWarn.TLabel"
            )
            self.docker_start_btn.configure(state="disabled")
            self.docker_stop_btn.configure(state="normal")
        else:
            self.docker_status_lbl.configure(text="○ Stoppet", style="StatusOff.TLabel")
            self.docker_start_btn.configure(state="normal")
            self.docker_stop_btn.configure(state="disabled")

        # Scanner status
        if self._is_scanner_running():
            cam_txt = f"Kamera #{self._active_camera_index}" if self._active_camera_index is not None else "aktiv"
            port = self.preview_port_var.get().strip() or DEFAULT_PREVIEW_PORT
            self.scanner_status_lbl.configure(
                text=f"● Kører ({cam_txt} · preview :{port})", style="StatusOk.TLabel"
            )
            self.scanner_start_btn.configure(state="disabled")
            self.scanner_stop_btn.configure(state="normal")
        else:
            self.scanner_status_lbl.configure(text="○ Stoppet", style="StatusOff.TLabel")
            self.scanner_start_btn.configure(state="normal")
            self.scanner_stop_btn.configure(state="disabled")

        # Master button
        if self._docker_busy or (self._docker_running and self._backend_healthy and self._is_scanner_running()):
            self.start_all_btn.configure(state="disabled")
        else:
            self.start_all_btn.configure(state="normal")

    def _schedule_status_poll(self, *, initial: bool = False) -> None:
        if self._closing:
            return

        def worker() -> None:
            running, _ = check_docker_running()
            healthy = check_backend_health(self.backend_url_var.get().strip() or DEFAULT_BACKEND_URL) if running else False
            self._docker_running = running
            self._backend_healthy = healthy
            if not self._closing:
                self.after(0, self._update_ui_state)
                self.after(4000, self._schedule_status_poll)

        delay = 100 if initial else 0
        self.after(delay, lambda: threading.Thread(target=worker, daemon=True).start())

    # ------------------------------------------------------------ Actions --

    def _on_browse_python(self) -> None:
        selected = filedialog.askopenfilename(
            title="Vælg Python i scanner-miljøet",
            filetypes=[("Python", "python.exe python"), ("Alle filer", "*.*")],
        )
        if selected:
            self.python_path_var.set(selected)
            self._enqueue_log(f"[INFO] Scanner Python sat til: {selected}")

    def _on_find_cameras(self) -> None:
        if self._is_scanner_running():
            messagebox.showinfo(
                "Scanner kører",
                "Stop kortscanneren først, hvis du vil søge efter alle kameraer (det aktive kamera er låst af scanneren).",
            )
            return

        self.find_cam_btn.configure(state="disabled", text="Søger...")
        py_exe = Path(self.python_path_var.get().strip())

        def worker() -> None:
            self._enqueue_log("[CAM] Søger efter tilsluttede kameraer (indeks 0–5)...")
            cameras, err = probe_cameras(py_exe, max_index=5)

            def finish() -> None:
                self.find_cam_btn.configure(state="normal", text="Find kameraer")
                if err:
                    self._enqueue_log(f"[CAM][WARN] {err}")
                    messagebox.showwarning("Kamera-søgning", err)
                    return
                if not cameras:
                    self._enqueue_log("[CAM] Ingen kameraer fundet (tjek USB og Windows kamera-tilladelser).")
                    messagebox.showinfo(
                        "Ingen kameraer fundet",
                        "Ingen kameraer svarede på indeks 0–5.\nTjek at kameraet er tilsluttet og ikke bruges af OBS/Teams.",
                    )
                    return

                labels = [desc for _, desc in cameras]
                self.camera_combo.configure(values=labels)
                self.camera_var.set(labels[0])
                self._enqueue_log(f"[CAM] Fandt {len(cameras)} kamera(er): {', '.join(labels)}")

            if not self._closing:
                self.after(0, finish)

        threading.Thread(target=worker, daemon=True).start()

    def _on_camera_changed(self, _event: object) -> None:
        if not self._is_scanner_running():
            return
        try:
            new_idx = parse_camera_index(self.camera_var.get())
        except ValueError:
            return
        if new_idx == self._active_camera_index:
            return

        self._enqueue_log(f"[SCANNER] Skifter kamera til #{new_idx}...")
        self._stop_scanner_process(wait=True)
        self._on_start_scanner()

    def _run_docker_command(self, args: list[str], *, on_done: Callable[[bool], None] | None = None) -> None:
        self._docker_busy = True
        self._update_ui_state()

        def worker() -> None:
            cmd = ["docker", "compose", *args]
            self._enqueue_log(f"[DOCKER] Kører: {' '.join(cmd)}")
            ok = False
            try:
                proc = subprocess.Popen(
                    cmd,
                    cwd=str(REPO_ROOT),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    creationflags=_SUBPROCESS_FLAGS,
                )
                assert proc.stdout is not None
                for line in proc.stdout:
                    self._enqueue_log(f"[DOCKER] {line}")
                rc = proc.wait()
                ok = rc == 0
                if not ok:
                    self._enqueue_log(f"[DOCKER][ERROR] Kommando afsluttede med kode {rc}.")
            except FileNotFoundError:
                self._enqueue_log("[DOCKER][ERROR] 'docker' blev ikke fundet. Er Docker Desktop installeret og startet?")
            except Exception as exc:
                self._enqueue_log(f"[DOCKER][ERROR] {exc}")

            running, _ = check_docker_running()
            healthy = check_backend_health(self.backend_url_var.get().strip() or DEFAULT_BACKEND_URL) if running else False
            self._docker_running = running
            self._backend_healthy = healthy
            self._docker_busy = False

            def finish() -> None:
                self._update_ui_state()
                if on_done:
                    on_done(ok)

            if not self._closing:
                self.after(0, finish)

        threading.Thread(target=worker, daemon=True).start()

    def _on_start_docker(self) -> None:
        self._run_docker_command(["up", "-d"])

    def _on_stop_docker(self) -> None:
        self._run_docker_command(["down"])

    def _on_start_all(self) -> None:
        def after_docker(ok: bool) -> None:
            if not ok:
                messagebox.showerror(
                    "Docker-fejl",
                    "Docker-systemet kunne ikke starte. Åbn 'Live log' for detaljer og tjek at Docker Desktop kører.",
                )
                return

            self._enqueue_log("[INFO] Venter på at backend svarer på /api/v1/health...")

            def wait_health() -> None:
                base_url = self.backend_url_var.get().strip() or DEFAULT_BACKEND_URL
                deadline = time.monotonic() + 45.0
                ready = False
                while time.monotonic() < deadline and not self._closing:
                    if check_backend_health(base_url):
                        ready = True
                        break
                    time.sleep(1.0)
                self._backend_healthy = ready

                def start_scanner_step() -> None:
                    self._update_ui_state()
                    if not ready:
                        self._enqueue_log("[WARN] Backend svarede ikke inden for 45 sek. Starter scanner alligevel...")
                    if not self._is_scanner_running():
                        self._on_start_scanner()

                if not self._closing:
                    self.after(0, start_scanner_step)

            threading.Thread(target=wait_health, daemon=True).start()

        if self._docker_running and self._backend_healthy:
            if not self._is_scanner_running():
                self._on_start_scanner()
        else:
            self._run_docker_command(["up", "-d"], on_done=after_docker)

    def _build_scanner_command(self) -> tuple[list[str], int] | None:
        py_exe = Path(self.python_path_var.get().strip())
        if not py_exe.is_file():
            messagebox.showerror(
                "Python ikke fundet",
                f"Kunne ikke finde Python på:\n{py_exe}\n\nRet stien under 'Avancerede indstillinger'.",
            )
            return None

        try:
            cam_idx = parse_camera_index(self.camera_var.get())
        except ValueError:
            messagebox.showerror("Ugyldigt kamera", "Angiv et gyldigt kameranummer (fx 0 eller 1).")
            return None

        port = self.preview_port_var.get().strip() or DEFAULT_PREVIEW_PORT
        if not port.isdigit():
            messagebox.showerror("Ugyldig port", "Preview-port skal være et heltal (fx 8090).")
            return None

        cmd = [
            str(py_exe),
            "-u",
            str(ADAPTER_SCRIPT),
            "--camera",
            str(cam_idx),
            "--preview-port",
            port,
            "--base-url",
            self.backend_url_var.get().strip() or DEFAULT_BACKEND_URL,
            "--camera-resolution",
            self.resolution_var.get().strip() or DEFAULT_RESOLUTION,
            "--required-frames",
            self.required_frames_var.get().strip() or DEFAULT_REQUIRED_FRAMES,
            "--min-sharpness",
            self.min_sharpness_var.get().strip() or DEFAULT_MIN_SHARPNESS,
        ]
        if ENV_FILE.is_file():
            cmd.extend(["--env-file", str(ENV_FILE)])
        return cmd, cam_idx

    def _on_start_scanner(self) -> None:
        if self._is_scanner_running():
            return
        built = self._build_scanner_command()
        if built is None:
            return
        cmd, cam_idx = built

        self._enqueue_log(f"[SCANNER] Starter kamera #{cam_idx}...")
        try:
            proc = subprocess.Popen(
                cmd,
                cwd=str(REPO_ROOT),
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                creationflags=_SUBPROCESS_FLAGS,
            )
        except Exception as exc:
            self._enqueue_log(f"[SCANNER][ERROR] Kunne ikke starte scanner: {exc}")
            messagebox.showerror("Scanner-fejl", f"Kunne ikke starte kortscanneren:\n{exc}")
            return

        self._scanner_proc = proc
        self._active_camera_index = cam_idx
        self._update_ui_state()

        def reader() -> None:
            assert proc.stdout is not None
            for line in proc.stdout:
                self._enqueue_log(f"[SCANNER] {line}")
            rc = proc.wait()
            self._enqueue_log(f"[SCANNER] Stoppet (afslutningskode {rc}).")
            if self._scanner_proc is proc:
                self._scanner_proc = None
                self._active_camera_index = None
            if not self._closing:
                self.after(0, self._update_ui_state)

        threading.Thread(target=reader, daemon=True).start()

    def _stop_scanner_process(self, *, wait: bool = False) -> None:
        proc = self._scanner_proc
        if proc is None or proc.poll() is not None:
            self._scanner_proc = None
            self._active_camera_index = None
            return

        self._enqueue_log("[SCANNER] Stopper kortscanner...")
        try:
            proc.terminate()
            if wait:
                try:
                    proc.wait(timeout=4)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=2)
        except Exception as exc:
            self._enqueue_log(f"[SCANNER][WARN] Fejl ved stop: {exc}")

        if wait:
            self._scanner_proc = None
            self._active_camera_index = None

    def _on_stop_scanner(self) -> None:
        def worker() -> None:
            self._stop_scanner_process(wait=True)
            if not self._closing:
                self.after(0, self._update_ui_state)

        threading.Thread(target=worker, daemon=True).start()

    # ----------------------------------------------------------- Shutdown --

    def _on_window_close(self) -> None:
        scanner_running = self._is_scanner_running()
        docker_running = self._docker_running

        if docker_running:
            dialog = ShutdownDialog(
                self,
                scanner_running=scanner_running,
                docker_running=docker_running,
            )
            self.wait_window(dialog)
            if not dialog.confirmed:
                return
            stop_scanner = dialog.stop_scanner_var.get()
            stop_docker = dialog.stop_docker_var.get()
        else:
            stop_scanner = scanner_running
            stop_docker = False

        self._closing = True
        if stop_scanner:
            self._stop_scanner_process(wait=True)

        if stop_docker:
            try:
                subprocess.run(
                    ["docker", "compose", "down"],
                    cwd=str(REPO_ROOT),
                    capture_output=True,
                    timeout=30,
                    creationflags=_SUBPROCESS_FLAGS,
                )
            except Exception:
                pass

        self.destroy()


def main() -> None:
    app = PackMedOsLauncher()
    app.mainloop()


if __name__ == "__main__":
    main()
