#!/usr/bin/env python3
"""Generate and import the media required by ``studio_ui_check.py``.

The generator uses only FFmpeg and the running Studio HTTP API; it does not
read a preview data directory or any private media. Run it against an isolated
server whose data directory is disposable.

Example::

    FACELESS_DATA_DIR="$(pwd)/.tmp/qa_data" ... start server on 8137
    python scripts/qa/make_fixtures.py --base http://127.0.0.1:8137
    python scripts/qa/studio_ui_check.py --base http://127.0.0.1:8137 \
        --out .tmp/qa --media .tmp/qa_fixtures/fixture_red.mp4
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

DEFAULT_BASE = "http://127.0.0.1:8137"
DEFAULT_WORK = Path(".tmp/qa_fixtures")

VIDEOS = (
    ("fixture_red.mp4", "red"),
    ("fixture_blue.mp4", "blue"),
    ("fixture_green.mp4", "green"),
)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default=DEFAULT_BASE, help="running Studio base URL")
    parser.add_argument("--work", default=str(DEFAULT_WORK), help="fixture directory")
    parser.add_argument("--ffmpeg", default="ffmpeg", help="FFmpeg executable")
    return parser.parse_args(argv)


def require_ffmpeg(ffmpeg: str) -> None:
    if shutil.which(ffmpeg) is None:
        raise SystemExit(
            f"error: {ffmpeg!r} not found on PATH; install FFmpeg before generating fixtures."
        )


def run_ffmpeg(ffmpeg: str, args: list[str]) -> None:
    command = [ffmpeg, "-y", "-loglevel", "error", *args]
    result = subprocess.run(command, check=False, capture_output=True, text=True)
    if result.returncode != 0:
        raise SystemExit(
            "error: FFmpeg failed:\n" + (result.stderr.strip() or result.stdout.strip())
        )


def make_files(ffmpeg: str, work: Path) -> list[Path]:
    work.mkdir(parents=True, exist_ok=True)
    files: list[Path] = []
    for name, color in VIDEOS:
        target = work / name
        run_ffmpeg(
            ffmpeg,
            [
                "-f",
                "lavfi",
                "-i",
                f"color=c={color}:s=320x180:d=2:r=30",
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                str(target),
            ],
        )
        files.append(target)
    audio = work / "fixture_tone.m4a"
    run_ffmpeg(
        ffmpeg,
        [
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:duration=3:sample_rate=48000",
            "-c:a",
            "aac",
            str(audio),
        ],
    )
    files.append(audio)
    return files


def upload(base: str, path: Path) -> dict[str, Any]:
    url = f"{base.rstrip('/')}/api/studio/assets?filename={quote(path.name)}"
    request = Request(
        url,
        data=path.read_bytes(),
        method="POST",
        headers={
            "Content-Type": "audio/mp4" if path.suffix == ".m4a" else "video/mp4",
            "Content-Length": str(path.stat().st_size),
        },
    )
    try:
        with urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, TimeoutError) as exc:
        raise SystemExit(f"error: upload of {path.name} failed: {exc}") from exc


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    require_ffmpeg(args.ffmpeg)
    try:
        with urlopen(args.base.rstrip("/") + "/api/health", timeout=5) as response:
            health = json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, TimeoutError) as exc:
        raise SystemExit(
            f"error: Studio is not reachable at {args.base}: {exc}"
        ) from exc
    if health.get("status") != "ok":
        raise SystemExit(f"error: unexpected Studio health response: {health!r}")

    paths = make_files(args.ffmpeg, Path(args.work))
    uploaded = [upload(args.base, path) for path in paths]
    result = {
        "base": args.base,
        "work": str(Path(args.work)),
        "health": health,
        "uploaded": [
            {
                "file": path.name,
                "asset_id": payload["asset"]["asset_id"],
                "kind": payload["asset"]["kind"],
                "duration_s": payload["asset"]["duration_s"],
            }
            for path, payload in zip(paths, uploaded)
        ],
    }
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
