"""Automatischer Smoke-Test für die gebaute Portable-EXE.

Startet die EXE mit einem frischen Datenordner und ohne Edge-Fenster, prüft
Health/Runtime/Upstream-Routen, legt ein Projekt mit zwei Clips und einem
12-Frame-Dissolve an und wartet auf einen echten FFmpeg-Render. Der Test
beendet nur den von ihm gestarteten Prozess.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EXE = ROOT / "dist" / "FacelessStudioAI-Portable.exe"


def _request(base: str, method: str, path: str, payload: dict[str, Any] | None = None) -> Any:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(base + path, data=data, headers=headers, method=method)
    with urllib.request.urlopen(request, timeout=30) as response:
        body = response.read()
        if path.endswith(".mp4"):
            return body
        return json.loads(body.decode("utf-8"))


def _wait_for_url(log_path: Path, process: subprocess.Popen[Any], timeout: float = 60) -> str:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"Portable-Prozess endete vorzeitig (Exit {process.returncode}).")
        if log_path.is_file():
            text = log_path.read_text(encoding="utf-8", errors="replace")
            match = re.search(r"Studio läuft auf (http://127\.0\.0\.1:\d+/studio/)", text)
            if match:
                return match.group(1).removesuffix("/studio/")
        time.sleep(0.5)
    raise TimeoutError(f"Server-URL nicht in {log_path} gefunden.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Portable-EXE Real-Smoke")
    parser.add_argument("--exe", default=str(DEFAULT_EXE))
    parser.add_argument("--data-dir", default=None)
    args = parser.parse_args(argv)
    exe = Path(args.exe).resolve()
    if not exe.is_file():
        raise SystemExit(f"Portable-EXE fehlt: {exe}")
    temp_root = Path(args.data_dir).resolve() if args.data_dir else Path(
        tempfile.mkdtemp(prefix="fs_portable_smoke_")
    )
    data_dir = temp_root / "data"
    if data_dir.exists():
        shutil.rmtree(data_dir)
    data_dir.mkdir(parents=True)
    env = {**os.environ, "FACELESS_DATA_DIR": str(data_dir), "FACELESS_HEADLESS": "1"}
    process = subprocess.Popen(
        [str(exe)],
        env=env,
        cwd=str(temp_root),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    base = ""
    try:
        base = _wait_for_url(data_dir / "launcher.log", process)
        health = _request(base, "GET", "/api/health")
        assert health["status"] == "ok"
        effects = _request(base, "GET", "/api/effects")
        templates = _request(base, "GET", "/api/templates")
        runtime = _request(base, "GET", "/api/runtime/config")
        assert runtime["enabled"] is True
        upstream = _request(base, "GET", "/api/upstream/status")
        assert "rea" in upstream and "capsule" in upstream
        productions = _request(base, "GET", "/api/studio/productions")
        for item in productions["productions"]:
            if item["available"]:
                assert item["url"], item
            else:
                assert item["url"] is None, item
                assert item["missing_reason"] == "media_not_packaged", item
        assert productions["available_count"] == sum(
            1 for item in productions["productions"] if item["available"]
        )

        project = _request(base, "POST", "/api/studio/projects", {"title": "Portable Smoke"})
        project_id = project["project"]["id"]
        tracks = _request(
            base, "POST", f"/api/studio/projects/{project_id}/tracks", {"track_type": "video", "name": "V1"}
        )
        track_id = tracks["track_id"]
        first = _request(
            base,
            "POST",
            f"/api/studio/projects/{project_id}/clips",
            {"track_id": track_id, "asset_id": "smoke_a", "start_frame": 0, "duration_frames": 96},
        )
        second = _request(
            base,
            "POST",
            f"/api/studio/projects/{project_id}/clips",
            {"track_id": track_id, "asset_id": "smoke_b", "start_frame": 96, "duration_frames": 96},
        )
        clip_ids = [item["clip_id"] for item in [first, second] if isinstance(item, dict) and "clip_id" in item]
        transition = _request(
            base,
            "POST",
            f"/api/studio/projects/{project_id}/transitions",
            {
                "from_clip": clip_ids[0],
                "to_clip": clip_ids[1],
                "transition_type": "dissolve",
                "duration_frames": 12,
            },
        )
        _request(base, "POST", f"/api/studio/projects/{project_id}/render", {})
        deadline = time.time() + 60
        while time.time() < deadline:
            latest = _request(base, "GET", f"/api/studio/projects/{project_id}/renders/latest")["render"]
            if latest["status"] in {"done", "failed"}:
                break
            time.sleep(1)
        assert latest["status"] == "done", latest
        media = _request(base, "GET", latest["url"])
        assert len(media) > 1000
        print(
            json.dumps(
                {
                    "base_url": base,
                    "health": health["status"],
                    "effects": effects.get("count"),
                    "templates": templates.get("count"),
                    "champion": runtime["champion"]["version"],
                    "workflow": runtime["workflow"],
                    "rea_available": upstream["rea"]["available"],
                    "capsule_available": upstream["capsule"]["available"],
                    "productions": productions["count"],
                    "available_productions": productions["available_count"],
                    "project": project_id,
                    "transition": transition,
                    "render": {"status": latest["status"], "url": latest["url"], "bytes": len(media)},
                    "data_dir": str(data_dir),
                },
                indent=2,
                ensure_ascii=False,
            )
        )
        return 0
    finally:
        # PyInstaller onefile starts a child process; kill only this test tree.
        if os.name == "nt":
            subprocess.run(
                ["taskkill", "/PID", str(process.pid), "/T", "/F"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
        else:
            process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=10)
        if base:
            port = int(base.rsplit(":", 1)[1])
            import socket

            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                sock.settimeout(1)
                closed = sock.connect_ex(("127.0.0.1", port)) != 0
            print(f"[smoke] Port {port} geschlossen: {closed}")


if __name__ == "__main__":
    sys.exit(main())
