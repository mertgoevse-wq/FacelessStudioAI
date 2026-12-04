"""Timeline-Karten-Renderer.

Rendert die tatsächliche Struktur einer Projekt-Timeline als MP4: pro
Video-Clip eine beschriftete Karte auf dunklem Grund, in der Dauer der
Timeline. Das ist ausdrücklich **kein** cineastischer Export und keine
KI-Generierung, sondern ein schneller Struktur-Preview (stumm).
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

from timeline.engine import MultitrackTimelineEngine

WIDTH = 1280
HEIGHT = 720
FPS = 30


def _escape(text: str) -> str:
    return (
        text.replace("\\", "\\\\")
        .replace(":", "\\:")
        .replace("'", "")
        .replace("%", " pct")
        .replace(",", " ")
    )


def _run(args: list[str], timeout: int = 600) -> subprocess.CompletedProcess[str]:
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
        raise RuntimeError(f"Render fehlgeschlagen (Exit {completed.returncode}): " + " | ".join(tail))
    return completed


def transition_marker_filters(timeline: MultitrackTimelineEngine) -> list[str]:
    """Marker für Übergänge; bewusst kein Blend im stummen Karten-Preview."""
    filters: list[str] = []
    for transition in timeline.transitions.values():
        target = timeline.clips.get(transition["to_clip"])
        if target is None:
            continue
        boundary = target["start_frame"] / FPS
        duration = transition["duration_frames"] / FPS
        start = max(0.0, boundary - duration / 2)
        end = boundary + duration / 2
        enable = f"between(t,{start:.3f},{end:.3f})"
        filters.append(
            f"drawbox=x=80:y=120:w=iw-160:h=4:color=0xf4a261@0.9:t=fill:enable='{enable}'"
        )
        label = _escape(f"{transition['type'].upper()} {transition['duration_frames']}F")
        filters.append(
            "drawtext=fontfile='C\\:/Windows/Fonts/consola.ttf':"
            f"text='{label}':fontcolor=0xf4a261:fontsize=18:x=90:y=90:enable='{enable}'"
        )
    return filters


def render_timeline(timeline: MultitrackTimelineEngine, out_path: Path) -> dict[str, Any]:
    video_tracks = [t for t in timeline.tracks.values() if t["track_type"] == "video"]
    video_clips = [c for c in timeline.clips.values() if c["track_id"] in {t["track_id"] for t in video_tracks}]
    total_frames = max(
        (clip["start_frame"] + clip["duration_frames"] for clip in timeline.clips.values()),
        default=FPS * 3,
    )
    seconds = max(total_frames / FPS, 1.0)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    filters = ["drawbox=x=0:y=0:w=iw:h=ih:color=0x05080f@1:t=fill"]
    for clip in sorted(video_clips, key=lambda c: c["start_frame"]):
        start = clip["start_frame"] / FPS
        end = (clip["start_frame"] + clip["duration_frames"]) / FPS
        enable = f"between(t,{start:.3f},{end:.3f})"
        filters.append(
            f"drawbox=x=80:y=200:w=iw-160:h=300:color=0x0e1c2c@1:t=fill:enable='{enable}'"
        )
        filters.append(
            f"drawbox=x=80:y=200:w=iw-160:h=2:color=0x4cc9f0@0.8:t=fill:enable='{enable}'"
        )
        label = _escape(str(clip["asset_id"]))
        filters.append(
            "drawtext=fontfile='C\\:/Windows/Fonts/arialbd.ttf':"
            f"text='{label}':fontcolor=white:fontsize=46:x=(w-text_w)/2:y=290:"
            f"enable='{enable}'"
        )
        filters.append(
            "drawtext=fontfile='C\\:/Windows/Fonts/consola.ttf':"
            f"text='CLIP {clip['start_frame']}-{clip['start_frame'] + clip['duration_frames']} F · {clip['duration_frames'] / FPS:.2f} S':"
            f"fontcolor=0x9fb4c7:fontsize=20:x=(w-text_w)/2:y=360:enable='{enable}'"
        )

    filters.extend(transition_marker_filters(timeline))

    filters.append(
        "drawtext=fontfile='C\\:/Windows/Fonts/consola.ttf':"
        "text='FACELESS STUDIO AI · TIMELINE KARTEN-PREVIEW (STUMM)':fontcolor=0x5f7085:fontsize=16:x=40:y=h-50"
    )

    filter_chain = ",".join(filters)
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
            f"color=c=0x05080f:s={WIDTH}x{HEIGHT}:r={FPS}:d={seconds:.3f}",
            "-vf",
            filter_chain,
            "-an",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "23",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(out_path),
        ]
    )
    probe = _run(
        ["ffprobe", "-v", "error", "-print_format", "json", "-show_format", str(out_path)]
    )
    data = json.loads(probe.stdout)
    return {
        "path": out_path.as_posix(),
        "duration_s": round(float(data["format"]["duration"]), 3),
        "size_bytes": int(data["format"]["size"]),
        "width": WIDTH,
        "height": HEIGHT,
        "fps": FPS,
        "clips": len(video_clips),
        "audio": False,
        "note": "Stummer Struktur-Preview der Timeline (Karten), keine KI-Generierung.",
    }
