"""Warm-room polish for local neural narration.

Piper is intelligible but dry. A short room reflection, a gentle presence
lift and a soft de-esser make a take sit in a scene instead of sounding like
a clean read in an anechoic room. The chain stays deterministic and runs in
FFmpeg on this machine. It never downloads a voice or calls a provider.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

#: Dry level 0.88, one 23 ms reflection at 3 %, then a limiter and -16 LUFS.
CHAIN = (
    "highpass=f=90,"
    "equalizer=f=280:t=q:w=1.0:g=-1.0,"
    "equalizer=f=3000:t=q:w=1.0:g=0.8,"
    "equalizer=f=7200:t=q:w=1.0:g=-1.2,"
    "acompressor=threshold=-18dB:ratio=2:attack=10:release=200,"
    "aecho=0.88:0.9:23:0.03,"
    "alimiter=limit=0.95,"
    "loudnorm=I=-16:TP=-1.5:LRA=9,"
    "aresample=48000"
)


def polish(source: str | Path, target: str | Path | None = None) -> bool:
    """Write a polished mono WAV. Return False when FFmpeg is unavailable."""
    ffmpeg = shutil.which("ffmpeg")
    origin = Path(source)
    destination = Path(target) if target is not None else origin
    if not ffmpeg or not origin.is_file():
        return False
    if destination == origin:
        with tempfile.NamedTemporaryFile(
            prefix="fs_polish_", suffix=".wav", dir=origin.parent, delete=False,
        ) as handle:
            temporary = Path(handle.name)
        try:
            return polish(origin, temporary) and _replace(temporary, origin)
        finally:
            temporary.unlink(missing_ok=True)
    result = subprocess.run(
        [
            ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
            "-i", str(origin), "-af", CHAIN, "-ar", "48000", "-ac", "1",
            "-c:a", "pcm_s16le", str(destination),
        ],
        capture_output=True, text=True, timeout=120, check=False,
    )
    return result.returncode == 0 and destination.is_file() and destination.stat().st_size > 1024


def _replace(source: Path, target: Path) -> bool:
    try:
        os.replace(source, target)
    except OSError:
        return False
    return True


def polish_in_place(path: str | Path) -> bool:
    """Polish a WAV in place; keep the original when FFmpeg is unavailable."""
    return polish(path)
