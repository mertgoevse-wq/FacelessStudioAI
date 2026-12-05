"""Automatischer Smoke-Test für die gebaute Portable-EXE.

Erzeugt echte Testmedien mit FFmpeg, importiert sie über die Upload-Route,
baut eine Sequenz mit einem visuellen Dissolve und einem Audio-Gain, rendert
und prüft danach Pixel, Dauer, Tonspur und Poster des Ergebnisses.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EXE = ROOT / "dist" / "FacelessStudioAI-Portable.exe"


def _request(
    base: str,
    method: str,
    path: str,
    payload: dict[str, Any] | None = None,
) -> Any:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(base + path, data=data, headers=headers, method=method)
    with urllib.request.urlopen(request, timeout=30) as response:
        body = response.read()
        if path.endswith((".mp4", ".jpg", ".jpeg", ".png")):
            return body
        return json.loads(body.decode("utf-8"))


def _upload(base: str, path: Path, content_type: str) -> dict[str, Any]:
    data = path.read_bytes()
    filename = urllib.parse.quote(path.name)
    request = urllib.request.Request(
        base + f"/api/studio/assets?filename={filename}",
        data=data,
        headers={"Content-Type": content_type, "Accept": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.loads(response.read().decode("utf-8"))["asset"]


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


def _ffmpeg(*args: str, timeout: float = 60) -> str:
    completed = subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=False,
    )
    if completed.returncode != 0:
        raise RuntimeError(completed.stderr.strip() or f"ffmpeg exit {completed.returncode}")
    return completed.stdout


def _make_media(folder: Path) -> dict[str, Path]:
    folder.mkdir(parents=True, exist_ok=True)
    red = folder / "smoke_red.mp4"
    blue = folder / "smoke_blue.mp4"
    tone = folder / "smoke_tone.m4a"
    _ffmpeg(
        "-f", "lavfi", "-i", "color=c=red:s=320x180:r=30:d=2",
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(red),
    )
    _ffmpeg(
        "-f", "lavfi", "-i", "color=c=blue:s=320x180:r=30:d=2",
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(blue),
    )
    _ffmpeg(
        "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=5",
        "-c:a", "aac", "-b:a", "96k", str(tone),
    )
    return {"red": red, "blue": blue, "tone": tone}


def _frame_rgb(video: Path, timestamp: float) -> tuple[int, int, int]:
    completed = subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-ss", f"{timestamp:.3f}",
            "-i", str(video), "-frames:v", "1", "-vf", "scale=1:1",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
        ],
        capture_output=True,
        timeout=30,
        check=False,
    )
    if completed.returncode != 0 or len(completed.stdout) < 3:
        raise RuntimeError(completed.stderr.decode("utf-8", "replace").strip() or "frame decode failed")
    return tuple(completed.stdout[:3])  # type: ignore[return-value]


def _audio_stream(video: Path) -> str:
    completed = subprocess.run(
        [
            "ffprobe", "-v", "error", "-select_streams", "a:0",
            "-show_entries", "stream=codec_name", "-of", "default=nw=1:nk=1", str(video),
        ],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    return completed.stdout.strip() if completed.returncode == 0 else ""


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
    media = _make_media(temp_root / "media")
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
        assert health["version"] == "2.8.0", health
        assert health["renderer"] == "ffmpeg-timeline", health
        assert health["media"] is True, health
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

        red = _upload(base, media["red"], "video/mp4")
        blue = _upload(base, media["blue"], "video/mp4")
        tone = _upload(base, media["tone"], "audio/mp4")
        assert red["kind"] == "video" and red["width"] == 320 and red["duration_s"] == 2.0
        assert tone["kind"] == "audio"

        project = _request(
            base, "POST", "/api/studio/projects",
            {"title": "Portable Smoke", "width": 320, "height": 180, "fps": 30},
        )
        project_id = project["project"]["id"]
        timeline = _request(base, "GET", f"/api/studio/projects/{project_id}/timeline")
        video_track = next(item["track_id"] for item in timeline["tracks"] if item["track_type"] == "video")
        audio_track = next(item["track_id"] for item in timeline["tracks"] if item["track_type"] == "audio")
        first = _request(
            base,
            "POST",
            f"/api/studio/projects/{project_id}/clips",
            {"track_id": video_track, "asset_id": red["asset_id"], "start_frame": 0, "duration_frames": 60},
        )
        second = _request(
            base,
            "POST",
            f"/api/studio/projects/{project_id}/clips",
            {"track_id": video_track, "asset_id": blue["asset_id"], "start_frame": 60, "duration_frames": 60},
        )
        transition = _request(
            base,
            "POST",
            f"/api/studio/projects/{project_id}/transitions",
            {
                "from_clip": first["clip_id"],
                "to_clip": second["clip_id"],
                "transition_type": "dissolve",
                "duration_frames": 12,
            },
        )
        audio_clip = _request(
            base,
            "POST",
            f"/api/studio/projects/{project_id}/clips",
            {"track_id": audio_track, "asset_id": tone["asset_id"], "start_frame": 0, "duration_frames": 108},
        )
        patched = _request(
            base,
            "PATCH",
            f"/api/studio/projects/{project_id}/clips/{audio_clip['clip_id']}",
            {"gain_db": -6.0},
        )
        assert patched["clip"]["gain_db"] == -6.0

        _request(base, "POST", f"/api/studio/projects/{project_id}/render", {})
        deadline = time.time() + 180
        latest: dict[str, Any] = {}
        while time.time() < deadline:
            latest = _request(base, "GET", f"/api/studio/projects/{project_id}/renders/latest")["render"]
            if latest["status"] in {"done", "failed"}:
                break
            time.sleep(1)
        assert latest.get("status") == "done", latest
        assert latest["url"], latest
        poster_bytes = _request(base, "GET", latest["poster_url"]) if latest.get("poster_url") else b""
        media_bytes = _request(base, "GET", latest["url"])
        render_path = temp_root / "render.mp4"
        render_path.write_bytes(media_bytes)
        meta = latest.get("meta") or {}
        assert meta.get("transitions") == 1, meta
        assert meta.get("collapsed_frames") == 12, meta
        assert meta.get("audio") is True, meta
        assert abs(float(meta.get("duration_s", 0)) - 3.6) < 0.15, meta
        assert len(media_bytes) > 1000
        assert len(poster_bytes) > 1000
        audio_codec = _audio_stream(render_path)
        assert audio_codec, "Render hat keine Tonspur."
        dissolve_rgb = _frame_rgb(render_path, 1.8)
        assert dissolve_rgb[0] > 50 and dissolve_rgb[2] > 50 and dissolve_rgb[1] < 80, dissolve_rgb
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
                    "assets": {"video": [red["asset_id"], blue["asset_id"]], "audio": tone["asset_id"]},
                    "project": project_id,
                    "transition": transition,
                    "audio_gain_db": patched["clip"]["gain_db"],
                    "render": {
                        "status": latest["status"],
                        "url": latest["url"],
                        "bytes": len(media_bytes),
                        "poster_bytes": len(poster_bytes),
                        "duration_s": meta.get("duration_s"),
                        "transitions": meta.get("transitions"),
                        "dissolve_frames": meta.get("collapsed_frames"),
                        "dissolve_rgb_at_1_8s": dissolve_rgb,
                        "audio_codec": audio_codec,
                    },
                    "data_dir": str(data_dir),
                },
                indent=2,
                ensure_ascii=False,
            )
        )
        return 0
    finally:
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
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                sock.settimeout(1)
                closed = sock.connect_ex(("127.0.0.1", port)) != 0
            print(f"[smoke] Port {port} geschlossen: {closed}")


if __name__ == "__main__":
    sys.exit(main())
