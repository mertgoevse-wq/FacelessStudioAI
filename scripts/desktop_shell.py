"""Desktop Shell Prototype (Wave 1) — Python-based Windows Desktop application container.
Starts the FastAPI backend, checks health, and opens a native desktop window (pywebview or tkinter browser container).
"""

from __future__ import annotations

import sys
import threading
import time
from pathlib import Path

import uvicorn

# Add scripts to path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

from providers.entry import build_app, resolve_port


def run_backend(port: int):
    app = build_app()
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")


def main():
    port = resolve_port()
    print(f"[START] Starte Faceless Studio AI Desktop Shell auf Port {port}...")

    # Start backend in a background thread
    server_thread = threading.Thread(target=run_backend, args=(port,), daemon=True)
    server_thread.start()

    # Wait for server health
    import urllib.request
    health_url = f"http://127.0.0.1:{port}/api/health"
    for _ in range(30):
        try:
            with urllib.request.urlopen(health_url, timeout=1) as resp:
                if resp.status == 200:
                    print("[OK] Backend erfolgreich gestartet und erreichbar.")
                    break
        except Exception:  # noqa: BLE001
            time.sleep(0.5)
    else:
        print("[ERROR] Fehler: Backend konnte nicht gestartet werden.")
        sys.exit(1)

    url = f"http://127.0.0.1:{port}/"

    # Try pywebview if installed, otherwise tkinter / browser fallback
    try:
        import webview
        print("[INFO] Oeffne natives Desktop-Fenster mit pywebview...")
        webview.create_window("Faceless Studio AI - Hybrid Cinema Studio", url, width=1400, height=900)
        webview.start()
    except ImportError:
        print("[WARN] pywebview nicht installiert. Oeffne Standard-Webbrowser als Desktop-Client...")
        import webbrowser
        webbrowser.open(url)
        print("Druecken Sie STRG+C zum Beenden des Servers.")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("[STOP] Beende Desktop Shell...")


if __name__ == "__main__":
    main()
