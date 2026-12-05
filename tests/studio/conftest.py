"""Shared real-media fixtures for studio tests.

Media is generated locally with FFmpeg; no external download and no model.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest


def _run(args: list[str]) -> None:
    completed = subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args],
        capture_output=True,
        text=True,
        check=False,
    )
    if completed.returncode != 0:
        raise RuntimeError(completed.stderr)


@pytest.fixture(scope="session")
def generated_media(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Path]:
    if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
        pytest.skip("FFmpeg/ffprobe sind für Medien-Tests erforderlich.")
    root = tmp_path_factory.mktemp("studio_media")
    red = root / "red.mp4"
    blue = root / "blue.mp4"
    red_blue = root / "red_blue.mp4"
    tone = root / "tone.m4a"
    still = root / "green.png"
    _run(["-f", "lavfi", "-i", "color=c=red:s=320x180:d=2:r=30", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(red)])
    _run(["-f", "lavfi", "-i", "color=c=blue:s=320x180:d=2:r=30", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(blue)])
    _run(
        [
            "-f", "lavfi", "-i", "color=c=red:s=320x180:d=1:r=30",
            "-f", "lavfi", "-i", "color=c=blue:s=320x180:d=1:r=30",
            "-filter_complex", "[0:v][1:v]concat=n=2:v=1:a=0",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", str(red_blue),
        ]
    )
    _run(["-f", "lavfi", "-i", "sine=frequency=440:duration=3:sample_rate=48000", "-c:a", "aac", str(tone)])
    _run(["-f", "lavfi", "-i", "color=c=green:s=320x180", "-frames:v", "1", str(still)])
    return {"red": red, "blue": blue, "red_blue": red_blue, "tone": tone, "still": still}
