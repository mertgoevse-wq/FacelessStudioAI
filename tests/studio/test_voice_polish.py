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


def test_narration_applies_polish_after_synthesis(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    from studio import narration

    target = tmp_path / "take.wav"
    calls: list[Path] = []

    def fake_synthesize(
        _text: str, output: str | Path, *, voice_id: str, rate: int,
    ) -> None:
        with wave.open(str(output), "wb") as handle:
            handle.setnchannels(1)
            handle.setsampwidth(2)
            handle.setframerate(24000)
            handle.writeframes(b"\x00\x00" * 4800)

    monkeypatch.setattr(narration.speech, "synthesize", fake_synthesize)
    monkeypatch.setattr(
        narration.voice_polish,
        "polish_in_place",
        lambda path: calls.append(Path(path)) or True,
    )
    monkeypatch.setenv("FACELESS_VOICE_POLISH", "1")

    engine = narration.synthesize(
        "A short line.", target, voice="piper:en_GB-alan-medium",
    )

    assert engine == "piper"
    assert calls == [target]
