"""Desktop-Launcher für Faceless Studio AI.

Startet den lokalen Studio-Server und öffnet ihn als chromloses
Edge-App-Fenster (Windows 11 bringt Edge/WebView2 mit). Kein Claude Code,
kein Freebuff, keine globale Python-Installation nötig.
"""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

from app_paths import data_root  # noqa: E402

import uvicorn  # noqa: E402
from providers.entry import build_app  # noqa: E402

EDGE_CANDIDATES = [
    Path(os.environ.get("PROGRAMFILES(X86)", "C:/Program Files (x86)")) / "Microsoft/Edge/Application/msedge.exe",
    Path(os.environ.get("PROGRAMFILES", "C:/Program Files")) / "Microsoft/Edge/Application/msedge.exe",
    Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft/Edge/Application/msedge.exe",
]


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def wait_until_ready(url: str, timeout: float = 45.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as response:
                if response.status == 200:
                    return True
        except Exception:  # noqa: BLE001 - Serverstart wird erneut geprüft
            time.sleep(0.4)
    return False


def find_edge() -> Path | None:
    for candidate in EDGE_CANDIDATES:
        if candidate and candidate.exists():
            return candidate
    return None


def log(message: str) -> None:
    try:
        target = data_root() / "launcher.log"
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("a", encoding="utf-8") as handle:
            handle.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {message}\n")
    except OSError:
        pass


def main() -> int:
    port = free_port()
    url = f"http://127.0.0.1:{port}/studio/"
    config = uvicorn.Config(build_app(), host="127.0.0.1", port=port, log_level="warning", access_log=False)
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    if not wait_until_ready(f"http://127.0.0.1:{port}/api/health"):
        log("Server nicht bereit")
        return 2
    log(f"Studio läuft auf {url}")

    if os.environ.get("FACELESS_HEADLESS") == "1":
        # Für automatisierte Portable-Smoke-Tests: Server ohne Edge-Fenster.
        while thread.is_alive():
            time.sleep(1)
        return 0

    edge = find_edge()
    if edge is None:
        log("Edge nicht gefunden, öffne Standardbrowser")
        webbrowser.open(url)
        while thread.is_alive():
            time.sleep(1)
        return 0

    profile = data_root() / "edge-profile"
    process = subprocess.Popen(  # noqa: S603 - fester Edge-Pfad, feste Argumente
        [
            str(edge),
            f"--app={url}",
            "--window-size=1500,950",
            f"--user-data-dir={profile}",
            "--no-first-run",
            "--disable-features=msEdgeSplitScreen",
        ],
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    process.wait()
    server.should_exit = True
    thread.join(timeout=5)
    log("Studio-Fenster geschlossen")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
