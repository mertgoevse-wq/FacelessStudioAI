"""Renderer für echte Effekt-Vorschauen.

Erzeugt eine deterministische Quell-Platte und rendert jeden Effekt mit der
Filterkette aus :mod:`effects.library` zu einer MP4-Vorschau sowie einem
Vorher/Nachher-Vergleich. Es werden ausschließlich tatsächlich gerenderte
Dateien in das Manifest geschrieben.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from effects.library import EFFECTS, Effect, build_filter, video_effects

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ARTIFACT_DIR = PROJECT_ROOT / "artifacts" / "effects"
SOURCE_PLATE = ARTIFACT_DIR / "source_plate.mp4"
WIDTH = 720
HEIGHT = 1280
FPS = 24
PREVIEW_SECONDS = 3.0
FRAME_TIME = 1.2

SOURCE_INPUT = (
    "gradients=s=720x1280:c0=0x04070d:c1=0x0d2b4a:c2=0x04070d:nb_colors=3:"
    "speed=0.05:d=6"
)

SOURCE_FILTER = (
    "drawbox=x='-240+t*300':y=0:w=220:h=ih:color=white@0.04:t=fill,"
    "drawbox=x=(iw-300)/2:y=ih*0.36:w=300:h=440:color=0x0b1220@0.95:t=fill,"
    "drawbox=x=(iw-300)/2:y=ih*0.36:w=300:h=440:color=0x4cc9f0@0.9:t=3,"
    "drawbox=x=(iw-150)/2:y=ih*0.36+54:w=150:h=6:color=0x4cc9f0@0.85:t=fill,"
    "drawbox=x=(iw-90)/2:y=ih*0.36+96:w=90:h=90:color=0x4cc9f0@0.18:t=fill,"
    "drawtext=fontfile='C\\:/Windows/Fonts/arialbd.ttf':text='FACELESS':"
    "fontcolor=white:fontsize=64:x=(w-text_w)/2:y=h*0.72,"
    "drawtext=fontfile='C\\:/Windows/Fonts/arial.ttf':text='STUDIO AI':"
    "fontcolor=0x9fb4c7:fontsize=28:x=(w-text_w)/2:y=h*0.79"
)


class FfmpegError(RuntimeError):
    """FFmpeg ist fehlgeschlagen; die letzten Zeilen bleiben erhalten."""


def _run(args: list[str], *, timeout: int = 300) -> subprocess.CompletedProcess[str]:
    completed = subprocess.run(
        args,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=False,
    )
    if completed.returncode != 0:
        tail = (completed.stderr or "").strip().splitlines()[-6:]
        raise FfmpegError(f"{Path(args[0]).name} Exit {completed.returncode}: " + " | ".join(tail))
    return completed


def build_source(force: bool = False) -> Path:
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    if SOURCE_PLATE.exists() and not force:
        return SOURCE_PLATE
    _run(
        [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            SOURCE_INPUT,
            "-vf",
            SOURCE_FILTER,
            "-r",
            "24",
            "-t",
            "6",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "18",
            "-pix_fmt",
            "yuv420p",
            str(SOURCE_PLATE),
        ]
    )
    return SOURCE_PLATE


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _extract_frame(source: Path, out: Path, at: float) -> None:
    _run(
        [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-ss",
            f"{at:.3f}",
            "-i",
            str(source),
            "-frames:v",
            "1",
            "-vf",
            f"scale={WIDTH}:{HEIGHT}",
            str(out),
        ]
    )


def render_effect(
    effect: Effect,
    *,
    out_dir: Path | None = None,
    source: Path | None = None,
) -> dict[str, Any]:
    """Rendert eine Vorschau und liefert den Manifest-Eintrag."""
    out_dir = out_dir or ARTIFACT_DIR / "previews"
    out_dir.mkdir(parents=True, exist_ok=True)
    source = source or build_source()

    before = out_dir / f"{effect.effect_id}_before.png"
    after = out_dir / f"{effect.effect_id}_after.png"
    compare = out_dir / f"{effect.effect_id}_compare.png"
    preview = out_dir / f"{effect.effect_id}.mp4"

    _extract_frame(source, before, FRAME_TIME)

    if effect.audio:
        audio_out = out_dir / f"{effect.effect_id}.m4a"
        _run(
            [
                "ffmpeg",
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-f",
                "lavfi",
                "-i",
                "sine=frequency=220:sample_rate=48000:duration=4",
                "-af",
                "volume=0.25,loudnorm=I=-14:TP=-1:LRA=11",
                "-c:a",
                "aac",
                "-b:a",
                "128k",
                str(audio_out),
            ]
        )
        loudness = measure_loudness(audio_out)
        return {
            **effect.to_dict(),
            "preview": _relative(audio_out),
            "media": "audio",
            "loudness_lufs": loudness,
            "rendered_at": datetime.now(UTC).isoformat(),
            "renderer": "ffmpeg",
        }

    filter_chain = build_filter(
        effect.effect_id,
        effect.defaults(),
        width=WIDTH,
        height=HEIGHT,
        fps=FPS,
        duration=PREVIEW_SECONDS,
    )
    _run(
        [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(source),
            "-t",
            f"{PREVIEW_SECONDS}",
            "-vf",
            filter_chain,
            "-an",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "20",
            "-pix_fmt",
            "yuv420p",
            "-r",
            str(FPS),
            "-movflags",
            "+faststart",
            str(preview),
        ]
    )
    _extract_frame(preview, after, FRAME_TIME)
    _run(
        [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(before),
            "-i",
            str(after),
            "-filter_complex",
            "hstack=inputs=2",
            str(compare),
        ]
    )
    return {
        **effect.to_dict(),
        "preview": _relative(preview),
        "before": _relative(before),
        "after": _relative(after),
        "compare": _relative(compare),
        "media": "video",
        "duration_s": PREVIEW_SECONDS,
        "resolution": f"{WIDTH}x{HEIGHT}",
        "fps": FPS,
        "renderer": "ffmpeg",
        "filter_chain": filter_chain,
        "bytes": preview.stat().st_size,
        "rendered_at": datetime.now(UTC).isoformat(),
    }


def measure_loudness(path: Path) -> float | None:
    completed = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(path), "-af", "ebur128", "-f", "null", "-"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    matches = re.findall(r"I:\s+(-?\d+(?:\.\d+)?)\s+LUFS", completed.stderr or "")
    return float(matches[-1]) if matches else None


def _relative(path: Path) -> str:
    try:
        return path.resolve().relative_to(ARTIFACT_DIR.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def render_all(*, force: bool = False) -> list[dict[str, Any]]:
    source = build_source(force=force)
    entries: list[dict[str, Any]] = []
    for effect in video_effects():
        entries.append(render_effect(effect, source=source))
    for effect in (e for e in EFFECTS.values() if e.audio):
        entries.append(render_effect(effect, source=source))
    return entries


def write_manifest(entries: list[dict[str, Any]]) -> Path:
    manifest = {
        "generated_at": datetime.now(UTC).isoformat(),
        "renderer": "ffmpeg",
        "source_plate": {
            "path": _relative(SOURCE_PLATE),
            "sha256": _sha256(SOURCE_PLATE) if SOURCE_PLATE.exists() else None,
            "resolution": f"{WIDTH}x{HEIGHT}",
            "fps": FPS,
        },
        "count": len(entries),
        "effects": entries,
    }
    path = ARTIFACT_DIR / "effects.json"
    path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Effekt-Vorschauen tatsächlich rendern")
    parser.add_argument("--force", action="store_true", help="Quell-Platte neu erzeugen")
    parser.add_argument("--only", nargs="*", default=None, help="Nur diese Effekt-IDs")
    args = parser.parse_args(argv)

    source = build_source(force=args.force)
    selected = (
        [EFFECTS[effect_id] for effect_id in args.only] if args.only else list(EFFECTS.values())
    )
    entries: list[dict[str, Any]] = []
    failures: list[str] = []
    for effect in selected:
        try:
            entry = render_effect(effect, source=source)
        except FfmpegError as exc:
            failures.append(f"{effect.effect_id}: {exc}")
            print(f"[fx] FEHLER {effect.effect_id}: {exc}", flush=True)
            continue
        entries.append(entry)
        print(f"[fx] OK {effect.effect_id:24s} {entry.get('preview')}", flush=True)

    if not args.only:
        write_manifest(entries)
        print(f"\nManifest: {ARTIFACT_DIR / 'effects.json'} ({len(entries)} Effekte)")
    if failures:
        print(f"\n{len(failures)} Fehler:")
        for failure in failures:
            print(f"  - {failure}")
        return 1
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
