from __future__ import annotations

import wave

import numpy as np
from studio.sound_bed import PROFILES, available, build, write


def test_sound_profiles_are_listed() -> None:
    ids = {item["id"] for item in available()}
    assert {"felt-paper", "room-tone", "product-pulse"} <= ids
    assert all(item["description"] for item in available())


def test_bed_is_quiet_stereo_at_48_khz(tmp_path) -> None:
    target = tmp_path / "bed.wav"
    report = write(target, 2.0, "felt-paper")
    assert report["bytes"] > 1000
    with wave.open(str(target), "rb") as handle:
        assert handle.getframerate() == 48000
        assert handle.getnchannels() == 2
        assert handle.getsampwidth() == 2
        frames = np.frombuffer(handle.readframes(handle.getnframes()), dtype="<i2")
    peak = float(np.max(np.abs(frames))) / 32767
    assert peak <= 0.105
    assert len(frames) == 2 * 48000 * 2


def test_unknown_profile_is_rejected() -> None:
    try:
        build(1.0, "not-a-profile")
    except ValueError as error:
        assert "Unknown sound profile" in str(error)
    else:
        raise AssertionError("unknown profile was accepted")
    assert "not-a-profile" not in PROFILES
