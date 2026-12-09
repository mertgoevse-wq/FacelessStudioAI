"""Small original ambience beds for the local film stack.

The sound directions already exist in the prompt templates. This module turns
the quiet, material-led ones into deterministic WAV beds, so a film does not
fall back to a generic music loop or an empty track. The beds are synthesized
from sine partials and shaped noise; no sample library, model or cloud call is
involved.
"""

from __future__ import annotations

import argparse
import math
import wave
from pathlib import Path

import numpy as np

SAMPLE_RATE = 48000
PROFILES = {
    "felt-paper": {
        "root_hz": 130.81,
        "partials": ((1, 1.0), (2, 0.10), (3, 0.04)),
        "shimmer_hz": (392.0, 587.33),
        "noise": 0.020,
        "decay": 0.32,
        "description": "Felt piano C3, quiet crotales and paper room tone.",
    },
    "room-tone": {
        "root_hz": 98.0,
        "partials": ((1, 0.7), (2, 0.05)),
        "shimmer_hz": (196.0,),
        "noise": 0.030,
        "decay": 0.18,
        "description": "Low room tone with a soft high shelf.",
    },
    "product-pulse": {
        "root_hz": 65.41,
        "partials": ((1, 1.0), (2, 0.18), (4, 0.06)),
        "shimmer_hz": (523.25,),
        "noise": 0.012,
        "decay": 0.55,
        "description": "Restrained low pulse for a product end card.",
    },
}


def available() -> list[dict[str, str]]:
    return [{"id": key, "description": value["description"]} for key, value in PROFILES.items()]


def _envelope(t: np.ndarray, seconds: float) -> np.ndarray:
    attack = np.clip(t / 0.35, 0.0, 1.0)
    release = np.clip((seconds - t) / max(0.4, seconds * 0.18), 0.0, 1.0)
    return attack * release


def build(seconds: float, profile: str = "felt-paper") -> np.ndarray:
    """Return a stereo float32 bed with a quiet, deterministic peak."""
    if profile not in PROFILES:
        raise ValueError(f"Unknown sound profile: {profile}")
    if not 0.5 <= seconds <= 120:
        raise ValueError("A sound bed must be between 0.5 and 120 seconds.")
    spec = PROFILES[profile]
    count = round(seconds * SAMPLE_RATE)
    t = np.arange(count, dtype=np.float64) / SAMPLE_RATE
    envelope = _envelope(t, seconds)
    tone = np.zeros(count, dtype=np.float64)
    for multiple, amplitude in spec["partials"]:
        tone += amplitude * np.sin(2 * math.pi * spec["root_hz"] * multiple * t)
    for index, frequency in enumerate(spec["shimmer_hz"]):
        swell = np.clip((t - 0.6 - index * 0.35) / 1.6, 0.0, 1.0)
        tone += 0.14 * swell * np.sin(2 * math.pi * frequency * t)
    tone *= np.exp(-spec["decay"] * t) * envelope

    rng = np.random.default_rng(2026)
    noise = rng.normal(0.0, 1.0, count)
    smooth = np.zeros(count, dtype=np.float64)
    for index in range(1, count):
        smooth[index] = 0.985 * smooth[index - 1] + 0.015 * noise[index]
    # Two short paper lifts keep the bed tactile without becoming a rhythm.
    for start in (0.15, max(0.6, seconds * 0.42)):
        gate = np.clip((t - start) / 0.35, 0.0, 1.0) * np.clip((start + 0.8 - t) / 0.35, 0.0, 1.0)
        tone += spec["noise"] * gate * smooth

    stereo = np.stack([tone, np.roll(tone, int(0.004 * SAMPLE_RATE))], axis=1)
    peak = float(np.max(np.abs(stereo))) or 1.0
    stereo = stereo / peak * 10 ** (-20 / 20)
    return stereo.astype(np.float32)


def write(path: Path | str, seconds: float, profile: str = "felt-paper") -> dict:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    audio = build(seconds, profile)
    pcm = np.clip(audio, -1.0, 1.0)
    pcm = (pcm * 32767).astype("<i2")
    with wave.open(str(target), "wb") as handle:
        handle.setnchannels(2)
        handle.setsampwidth(2)
        handle.setframerate(SAMPLE_RATE)
        handle.writeframes(pcm.tobytes())
    return {
        "path": str(target),
        "profile": profile,
        "seconds": round(seconds, 3),
        "sample_rate": SAMPLE_RATE,
        "channels": 2,
        "peak_dbfs": -20.0,
        "bytes": target.stat().st_size,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--seconds", type=float, default=10.0)
    parser.add_argument("--profile", default="felt-paper", choices=sorted(PROFILES))
    args = parser.parse_args()
    print(write(args.out, args.seconds, args.profile))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
