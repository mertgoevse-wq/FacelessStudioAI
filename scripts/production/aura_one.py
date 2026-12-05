"""Prepare the four AURA ONE shots and score for import into a Studio timeline."""

from __future__ import annotations

import argparse
import subprocess
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
FPS = 24
RATE = 48_000
SHOTS = (
    ("01-earbud", 72, 2.12, 1.91, 0.63, 0.51, False),
    ("02-case", 72, 1.97, 1.82, 0.47, 0.78, False),
    ("03-reveal", 120, 1.30, 1.10, 0.50, 0.63, False),
    ("04-aura-one", 120, 1.07, 1.02, 0.50, 0.52, True),
)


def render_shot(source: Path, output: Path, shot: tuple) -> None:
    name, frames, zoom_from, zoom_to, x, y, title = shot
    phase = f"(on/{frames - 1})"
    ease = f"({phase}*{phase}*(3-2*{phase}))"
    zoom = f"{zoom_from}+({zoom_to}-{zoom_from})*{ease}"
    pieces = [
        "scale=2160:3840:force_original_aspect_ratio=increase:flags=lanczos,crop=2160:3840",
        (f"zoompan=z='{zoom}':x='iw*{x}-iw/zoom/2':y='ih*{y}-ih/zoom/2':"
         f"d={frames}:s=1080x1920:fps={FPS}"),
        "setsar=1",
    ]
    if name == "01-earbud":
        pieces.append("fade=t=in:st=0:d=0.65")
    if title:
        pieces.append(
            "drawtext=fontfile='C\\:/Windows/Fonts/segoeuil.ttf':text='A U R A   O N E':"
            "fontsize=82:fontcolor=0xecedf0:x=(w-text_w)/2:y=h*0.215:alpha='min(1,t/0.75)'"
        )
    subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-n", "-i", str(source),
            "-vf", ",".join(pieces), "-frames:v", str(frames), "-an", "-c:v", "libx264",
            "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            str(output),
        ],
        check=True,
    )


def render_score(output: Path, duration: float) -> None:
    count = round(duration * RATE)
    time = np.arange(count, dtype=np.float64) / RATE
    stereo = np.zeros((count, 2))
    for channel, detune in enumerate((-0.15, 0.18)):
        for frequency, gain, speed in ((55.0, 0.09, 0.19), (82.41, 0.04, 0.27), (110.0, 0.018, 0.33)):
            drift = 0.35 * np.sin(2 * np.pi * speed * time)
            stereo[:, channel] += gain * np.sin(2 * np.pi * (frequency + detune) * time + drift)
        for at, frequency in ((0.75, 329.63), (3.0, 220), (6.0, 440), (11.0, 659.25)):
            since = np.maximum(0, time - at - channel * 0.028)
            decay = (1 - np.exp(-since * 18)) * np.exp(-since * 1.5)
            stereo[:, channel] += 0.055 * decay * (
                np.sin(2 * np.pi * frequency * since) + 0.18 * np.sin(4 * np.pi * frequency * since)
            )
    envelope = np.minimum(time / 1.1, 1) * np.clip((duration - time) / 2.2, 0, 1)
    samples = (np.clip(stereo * envelope[:, None], -1, 1) * 32_767).astype("<i2")
    with wave.open(str(output), "wb") as track:
        track.setnchannels(2)
        track.setsampwidth(2)
        track.setframerate(RATE)
        track.writeframes(samples.tobytes())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--source", type=Path, default=ROOT / "assets" / "graphics" / "aura_one_hero.png")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    shot_paths = [args.out / f"{shot[0]}.mp4" for shot in SHOTS]
    score = args.out / "05-aura-score.wav"
    existing = [path for path in [*shot_paths, score] if path.exists()]
    if existing:
        parser.error(f"Choose an output directory without existing AURA assets: {existing[0]}")
    for shot, path in zip(SHOTS, shot_paths, strict=True):
        render_shot(args.source, path, shot)
    render_score(score, sum(shot[1] for shot in SHOTS) / FPS)


if __name__ == "__main__":
    main()
