from __future__ import annotations

import math
import shutil
import wave
from pathlib import Path

import pytest
from studio import voice_polish


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="FFmpeg is not installed")
def test_polish_keeps_a_readable_wav(tmp_path: Path) -> None:
    source = tmp_path / "dry.wav"
    frames = bytearray()
    for index in range(24000):
        value = int(8000 * math.sin(2 * math.pi * 220 * index / 24000))
        frames += int(value).to_bytes(2, "little", signed=True)
    with wave.open(str(source), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(24000)
        handle.writeframes(bytes(frames))

    assert voice_polish.polish_in_place(source) is True
    with wave.open(str(source), "rb") as handle:
        duration = handle.getnframes() / handle.getframerate()
        assert handle.getnchannels() == 1
        assert handle.getframerate() == 48000
    assert 0.8 <= duration <= 1.3
    assert source.stat().st_size > 1024


def test_missing_input_is_reported(tmp_path: Path) -> None:
    assert voice_polish.polish(tmp_path / "missing.wav") is False
