"""Tatsächliche Videoproduktionen — deterministisch gerendert, ehrlich benannt.

Erzeugt zwei vollständige Produktionen:

* ``commercial`` — 18s Premium-Produktwerbung, 1080x1920, mit synthetisiertem
  Ambient-Bett und harten Schnitten/Überblendungen.
* ``what_if`` — ca. 2 Minuten vertikale Wissenschafts-Doku mit lokaler
  Offline-Narration (lokale neurale Stimme, sonst Windows SAPI) und
  prozeduralen Visuals.

Wichtig: Die Visuals sind gerenderte Motion Graphics, **keine** KI-Video-
generierung. Das wird im Manifest und in den Qualitätsdaten ausdrücklich
vermerkt.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = PROJECT_ROOT / "artifacts" / "productions"
FONT_BOLD = "'C\\:/Windows/Fonts/arialbd.ttf'"
FONT_REGULAR = "'C\\:/Windows/Fonts/arial.ttf'"
FONT_MONO = "'C\\:/Windows/Fonts/consola.ttf'"
WIDTH, HEIGHT, FPS = 1080, 1920, 24


class RenderError(RuntimeError):
    pass


def _esc(text: str) -> str:
    return text.replace("'", "\u2019").replace(":", "\\:").replace("%", " pct")


def _run(args: list[str], timeout: int = 900) -> subprocess.CompletedProcess[str]:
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
        tail = (completed.stderr or "").strip().splitlines()[-8:]
        raise RenderError(f"Exit {completed.returncode}: " + " | ".join(tail))
    return completed


def _probe(path: Path) -> dict[str, Any]:
    completed = _run(
        [
            "ffprobe",
            "-v",
            "error",
            "-print_format",
            "json",
            "-show_format",
            "-show_streams",
            str(path),
        ]
    )
    return json.loads(completed.stdout)


def _duration(path: Path) -> float:
    return float(_probe(path)["format"]["duration"])


@dataclass
class Chapter:
    title: str
    subtitle: str
    seconds: float
    visual: str = "space"
    palette: tuple[str, str, str] = ("0x02040a", "0x0a1b3a", "0x02040a")
    narration: str = ""
    metric_label: str = ""
    metric_value: str = ""


#: Inhalt der Wissenschafts-Doku. Bewusst vorsichtig formuliert: Größenordnungen
#: sind modellhafte Beispiele, keine Messbehauptungen.
WHAT_IF_CHAPTERS: list[Chapter] = [
    Chapter(
        title="WHAT IF THE EARTH SLOWED DOWN?",
        subtitle="A thought experiment in five parts",
        seconds=0,
        visual="space",
        narration=(
            "Imagine the Earth began to slow. Not in an instant, but by a few "
            "milliseconds every century. At first, nobody would notice."
        ),
        metric_label="DAY LENGTH",
        metric_value="+0.001 s",
    ),
    Chapter(
        title="1 · THE MECHANISM",
        subtitle="Angular momentum does not disappear",
        seconds=0,
        visual="orbit",
        palette=("0x03060b", "0x132a4a", "0x03060b"),
        narration=(
            "Earth's rotation carries angular momentum. To slow it, that momentum "
            "must go somewhere: into the Moon's orbit, into the oceans, into the atmosphere."
        ),
        metric_label="TRANSFER",
        metric_value="MOON +0.0038 m/yr",
    ),
    Chapter(
        title="2 · THE TIDES",
        subtitle="The ocean leads, the crust follows",
        seconds=0,
        visual="wave",
        palette=("0x02070c", "0x0b2b3a", "0x02070c"),
        narration=(
            "The Moon raises two tidal bulges. Friction drags them ahead of the "
            "Moon, and that misalignment brakes the planet. The day grows longer."
        ),
        metric_label="BRAKING",
        metric_value="~1.7 ms / century",
    ),
    Chapter(
        title="3 · THE WEATHER",
        subtitle="A slower spin reshapes the circulation",
        seconds=0,
        visual="bars",
        palette=("0x05070f", "0x1b2f4a", "0x05070f"),
        narration=(
            "A slower planet changes the Coriolis force. Storm systems, jet streams "
            "and the great desert belts would reorganise over centuries."
        ),
        metric_label="CORIOLIS",
        metric_value="PROPORTIONAL TO SPIN",
    ),
    Chapter(
        title="4 · THE OCEANS",
        subtitle="Water redistributes toward the poles",
        seconds=0,
        visual="orbit",
        palette=("0x03080d", "0x103a4a", "0x03080d"),
        narration=(
            "With a longer day, the equator bulges less. Ocean basins relax, and "
            "coastlines shift. The map of the world would quietly redraw itself."
        ),
        metric_label="EQUATORIAL BULGE",
        metric_value="GEOMETRY, NOT OPINION",
    ),
    Chapter(
        title="5 · THE LONG VIEW",
        subtitle="Every day is a little longer than the last",
        seconds=0,
        visual="timeline",
        palette=("0x0a0704", "0x3a2a18", "0x0a0704"),
        narration=(
            "None of this is science fiction. The day already lengthens. "
            "The question is not whether the Earth slows, but how we would notice."
        ),
        metric_label="GEOLOGIC RECORD",
        metric_value="TIDAL RHYTHMITES",
    ),
    Chapter(
        title="THE SLOWING EARTH",
        subtitle="Rendered with Faceless Studio AI",
        seconds=0,
        visual="space",
        narration=(
            "This film was rendered locally with procedural motion graphics and "
            "offline narration. No generated footage was used."
        ),
        metric_label="PIPELINE",
        metric_value="FFMPEG · SAPI · LOCAL",
    ),
]


def _background(palette: tuple[str, str, str], seconds: float) -> str:
    c0, c1, c2 = palette
    return (
        f"gradients=s={WIDTH}x{HEIGHT}:c0={c0}:c1={c1}:c2={c2}:nb_colors=3:"
        f"speed=0.03:d={seconds}"
    )


def _visual_chain(chapter: Chapter, seconds: float) -> str:
    title = _esc(chapter.title)
    subtitle = _esc(chapter.subtitle)
    metric_label = _esc(chapter.metric_label)
    metric_value = _esc(chapter.metric_value)
    parts: list[str] = []

    if chapter.visual == "space":
        parts += [
            ("drawtext=fontfile='C\\:/Windows/Fonts/arial.ttf':text='●':"
            "fontcolor=0x123a5e@0.5:fontsize=560:x=(w-text_w)/2:y=(h-text_h)/2,"),
            ("drawtext=fontfile='C\\:/Windows/Fonts/arial.ttf':text='●':"
            "fontcolor=0x2f6f9f:fontsize=380:x=(w-text_w)/2:y=(h-text_h)/2,"),
            ("drawtext=fontfile='C\\:/Windows/Fonts/arial.ttf':text='●':"
            "fontcolor=0x7fc4ff:fontsize=260:x=(w-text_w)/2:y=(h-text_h)/2,"),
            "drawbox=x=(iw-620)/2:y=ih*0.5:w=620:h=2:color=0x9fd3ff@0.4:t=fill,",
        ]
    elif chapter.visual == "orbit":
        parts += [
            "drawbox=x=(iw-520)/2:y=ih*0.34:w=520:h=520:color=0x9fd3ff@0.10:t=fill,",
            ("drawtext=fontfile='C\\:/Windows/Fonts/arial.ttf':text='●':"
            "fontcolor=0x7fc4ff:fontsize=210:x=(w-text_w)/2:y=h*0.40,"),
            "drawbox=x=120:y=ih*0.34:h=2:w=iw-240:color=0x2f6f9f@0.35:t=fill,",
            "drawbox=x=120:y=ih*0.61:w=iw-240:h=2:color=0x2f6f9f@0.25:t=fill,",
            "drawtext=fontfile='C\\:/Windows/Fonts/arial.ttf':text='●':fontcolor=0x9fd3ff@0.8:fontsize=70:x=w-260:y=h*0.40,",
        ]
    elif chapter.visual == "wave":
        bars = []
        for index in range(14):
            height = 40 + int(160 * abs(math.sin(index * 0.7)))
            bars.append(
                f"drawbox=x={120 + index * 62}:y={int(HEIGHT * 0.62) - height}:w=38:"
                f"h={height}:color=0x4cc9f0@{0.25 + 0.04 * index:.2f}:t=fill"
            )
        parts += [",".join(bars)]
    elif chapter.visual == "bars":
        parts += [
            "drawbox=x=120:y=ih*0.40:w=iw-240:h=26:color=0x1b2f4a:t=fill,",
            "drawbox=x=120:y=ih*0.40:w='(iw-240)*0.72':h=26:color=0x4cc9f0:t=fill,",
            "drawbox=x=120:y=ih*0.47:w=iw-240:h=26:color=0x1b2f4a:t=fill,",
            "drawbox=x=120:y=ih*0.47:w='(iw-240)*0.48':h=26:color=0xf4a261:t=fill,",
            "drawbox=x=120:y=ih*0.54:w=iw-240:h=26:color=0x1b2f4a:t=fill,",
            "drawbox=x=120:y=ih*0.54:w='(iw-240)*0.29':h=26:color=0x94a3b8:t=fill,",
        ]
    elif chapter.visual == "stage":
        parts += [
            "drawbox=x=0:y=ih*0.70:w=iw:h=ih*0.30:color=0x0e2a47@0.22:t=fill,",
            "drawbox=x=0:y=ih*0.70:w=iw:h=2:color=white@0.07:t=fill,",
            "drawbox=x=(iw-360)/2:y=ih*0.32:w=360:h=520:color=0x0b1220@0.95:t=fill,",
            "drawbox=x=(iw-360)/2:y=ih*0.32:w=360:h=520:color=0x4cc9f0@0.4:t=2,",
            "drawbox=x=(iw-240)/2:y=ih*0.32+60:w=240:h=6:color=0x4cc9f0@0.6:t=fill,",
            "drawbox=x=(iw-120)/2:y=ih*0.32+120:w=120:h=120:color=0x4cc9f0@0.12:t=fill,",
        ]
    elif chapter.visual == "timeline":
        parts += [
            "drawbox=x=110:y=ih*0.52:w=iw-220:h=3:color=0xf4a261@0.8:t=fill,",
            "drawbox=x=110:y=ih*0.52-8:w=3:h=20:color=0xf4a261:t=fill,",
            "drawbox=x=iw-113:y=ih*0.52-8:w=3:h=20:color=0xf4a261:t=fill,",
            "drawbox=x=(iw-3)/2:y=ih*0.52-14:w=3:h=30:color=white@0.9:t=fill,",
        ]

    # Titel und Untertitel liegen immer oben, Messwerte unten.
    parts += [
        (f"drawtext=fontfile={FONT_BOLD}:text='{title}':fontcolor=white:fontsize=52:"
        "x=(w-text_w)/2:y=h*0.10:alpha='min(1,t/0.8)',"),
        (f"drawtext=fontfile={FONT_REGULAR}:text='{subtitle}':fontcolor=0xd6e2ee@0.8:"
        "fontsize=26:x=(w-text_w)/2:y=h*0.10+72:alpha='min(1,max(0,(t-0.5)/0.8))',"),
        "drawbox=x=110:y=ih*0.80:w=iw-220:h=1:color=white@0.18:t=fill,",
        (f"drawtext=fontfile={FONT_MONO}:text='{metric_label}':fontcolor=0x9fb4c7:"
        "fontsize=20:x=110:y=h*0.82,"),
        (f"drawtext=fontfile={FONT_BOLD}:text='{metric_value}':fontcolor=0x4cc9f0:"
        "fontsize=34:x=110:y=h*0.845,"),
        (f"drawtext=fontfile={FONT_MONO}:text='FACELESS STUDIO AI':"
        "fontcolor=0x64748b:fontsize=18:x=110:y=h*0.93"),
    ]
    return ",".join(part.rstrip(",") for part in parts)


def _render_chapter(chapter: Chapter, path: Path, seconds: float) -> None:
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
            _background(chapter.palette, seconds),
            "-vf",
            _visual_chain(chapter, seconds),
            "-t",
            f"{seconds:.3f}",
            "-r",
            str(FPS),
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "21",
            "-pix_fmt",
            "yuv420p",
            str(path),
        ]
    )


def _concat(paths: list[Path], out: Path, workdir: Path) -> None:
    listing = workdir / "concat.txt"
    listing.write_text(
        "\n".join(f"file '{path.as_posix()}'" for path in paths), encoding="utf-8"
    )
    _run(
        [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(listing),
            "-c",
            "copy",
            str(out),
        ]
    )


def _ambient(duration: float, out: Path) -> None:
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
            f"sine=frequency=110:sample_rate=48000:duration={duration:.2f}",
            "-f",
            "lavfi",
            "-i",
            f"sine=frequency=164.81:sample_rate=48000:duration={duration:.2f}",
            "-f",
            "lavfi",
            "-i",
            f"anoisesrc=color=pink:sample_rate=48000:duration={duration:.2f}:amplitude=0.05",
            "-filter_complex",
            ("[0:a]volume=0.10[a0];[1:a]volume=0.07[a1];[2:a]lowpass=f=900,volume=0.05[a2];"
            "[a0][a1][a2]amix=inputs=3:duration=longest,"
            f"afade=t=in:d=2,afade=t=out:st={max(0.0, duration - 4):.2f}:d=4,"
            "loudnorm=I=-20:TP=-3:LRA=11[a]"),
            "-map",
            "[a]",
            "-c:a",
            "pcm_s16le",
            str(out),
        ]
    )


def _narration(text: str, out: Path) -> bool:
    """Use the Studio's SAPI helper so both narration paths behave alike."""
    scripts_dir = str(Path(__file__).resolve().parents[1])
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    try:
        from studio.narration import NarrationError, synthesize

        synthesize(text, out, rate=155)
        return True
    except (ImportError, NarrationError, OSError):
        # TTS ist optional, die Produktion funktioniert ohne.
        return False
    except Exception:  # noqa: BLE001 - SAPI-Fehler dürfen den Film nicht stoppen
        return False


def render_what_if(seconds_target: float = 120.0) -> dict[str, Any]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    final = OUT_DIR / "what_if_slow_earth.mp4"
    work = Path(tempfile.mkdtemp(prefix="fs_whatif_"))
    video_parts: list[Path] = []
    audio_parts: list[Path] = []
    chapters_meta: list[dict[str, Any]] = []
    starts: list[float] = []
    cursor = 0.0

    prepared: list[tuple[Path, bool, float]] = []
    for index, chapter in enumerate(WHAT_IF_CHAPTERS):
        narration_path = work / f"narr_{index}.wav"
        has_narration = _narration(chapter.narration, narration_path)
        speech = _duration(narration_path) if has_narration else 0.0
        prepared.append((narration_path, has_narration, speech))

    # Kapiteldauern: Sprechzeit plus Luft, danach gleichmäßig auf das
    # Zielformat auffüllen, damit der Film tatsächlich ~120 s erreicht.
    durations = [
        max(6.0, speech + 2.0) if has_narration else max(6.0, chapter.seconds or 8.0)
        for chapter, (_, has_narration, speech) in zip(WHAT_IF_CHAPTERS, prepared, strict=True)
    ]
    base_total = sum(durations)
    if base_total < seconds_target:
        extra = (seconds_target - base_total) / len(durations)
        durations = [round(value + extra, 3) for value in durations]

    for index, (chapter, (narration_path, has_narration, _speech)) in enumerate(
        zip(WHAT_IF_CHAPTERS, prepared, strict=True)
    ):
        seconds = durations[index]
        video_path = work / f"scene_{index}.mp4"
        _render_chapter(chapter, video_path, seconds)
        video_parts.append(video_path)

        if has_narration:
            padded = work / f"narr_pad_{index}.wav"
            _run(
                [
                    "ffmpeg",
                    "-y",
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-i",
                    str(narration_path),
                    "-af",
                    f"aresample=48000,apad=whole_dur={seconds:.3f},atrim=0:{seconds:.3f}",
                    str(padded),
                ]
            )
            audio_parts.append(padded)
        else:
            silent = work / f"silence_{index}.wav"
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
                    f"anullsrc=r=48000:cl=stereo:d={seconds:.2f}",
                    str(silent),
                ]
            )
            audio_parts.append(silent)

        chapters_meta.append(
            {
                "title": chapter.title,
                "start_s": round(cursor, 2),
                "duration_s": round(seconds, 2),
                "narration": has_narration,
                "visual": chapter.visual,
            }
        )
        starts.append(cursor)
        cursor += seconds

    silent_video = work / "video.mp4"
    _concat(video_parts, silent_video, work)
    total = _duration(silent_video)

    narration_track = work / "narration.wav"
    listing = work / "audio.txt"
    listing.write_text(
        "\n".join(f"file '{path.as_posix()}'" for path in audio_parts), encoding="utf-8"
    )
    _run(
        [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(listing),
            "-ar",
            "48000",
            "-ac",
            "2",
            str(narration_track),
        ]
    )
    bed = work / "bed.wav"
    _ambient(total, bed)
    mixed = work / "mix.wav"
    _run(
        [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(narration_track),
            "-i",
            str(bed),
            "-filter_complex",
            ("[0:a]volume=1.0[voice];[1:a]volume=0.55[bed];"
            "[voice][bed]amix=inputs=2:duration=longest,"
            "loudnorm=I=-16:TP=-1.5:LRA=11[a]"),
            "-map",
            "[a]",
            str(mixed),
        ]
    )
    _run(
        [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(silent_video),
            "-i",
            str(mixed),
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-shortest",
            "-movflags",
            "+faststart",
            str(final),
        ]
    )
    return _production_manifest(
        "what_if_slow_earth",
        final,
        chapters=chapters_meta,
        narration_engine="pyttsx3 / Windows SAPI",
        note="Prozedurale Motion Graphics mit Offline-Narration; keine KI-Videogenerierung.",
    )


def render_commercial() -> dict[str, Any]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    final = OUT_DIR / "aura_one_commercial.mp4"
    work = Path(tempfile.mkdtemp(prefix="fs_comm_"))
    scenes = [
        Chapter(
            title="AURA ONE",
            subtitle="Silence, engineered.",
            seconds=5.0,
            visual="stage",
            palette=("0x05080f", "0x0e2a47", "0x05080f"),
        ),
        Chapter(
            title="TITANIUM SHELL",
            subtitle="42 grams. Cold to the touch.",
            seconds=4.5,
            visual="orbit",
            palette=("0x070a10", "0x22303f", "0x070a10"),
        ),
        Chapter(
            title="ADAPTIVE SILENCE",
            subtitle="A 38 dB noise floor, measured.",
            seconds=4.5,
            visual="wave",
            palette=("0x03070c", "0x0b2b3a", "0x03070c"),
        ),
        Chapter(
            title="RESERVE 2027",
            subtitle="faceless.studio / aura",
            seconds=4.5,
            visual="stage",
            palette=("0x0a0704", "0x3a2a18", "0x0a0704"),
        ),
    ]
    parts: list[Path] = []
    for index, scene in enumerate(scenes):
        path = work / f"scene_{index}.mp4"
        _render_chapter(scene, path, scene.seconds)
        parts.append(path)

    transition = 0.6
    args = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"]
    for path in parts:
        args += ["-i", str(path)]
    chain = ""
    previous = "[0:v]"
    offset = 0.0
    for index in range(1, len(parts)):
        offset += scenes[index - 1].seconds - transition
        label = f"[x{index}]"
        chain += (
            f"{previous}[{index}:v]xfade=transition=fade:duration={transition}:"
            f"offset={offset:.2f}{label};"
        )
        previous = label
    video_only = work / "commercial_video.mp4"
    args += ["-filter_complex", chain.rstrip(";"), "-map", previous, "-c:v", "libx264",
             "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", str(video_only)]
    _run(args)

    total = _duration(video_only)
    bed = work / "bed.wav"
    _ambient(total, bed)
    _run(
        [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(video_only),
            "-i",
            str(bed),
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-shortest",
            "-movflags",
            "+faststart",
            str(final),
        ]
    )
    return _production_manifest(
        "aura_one_commercial",
        final,
        note="Prozedurale Produktgrafik mit synthetisiertem Ambient-Bett; keine KI-Videogenerierung.",
    )


def quality_report(path: Path) -> dict[str, Any]:
    """Objektive Messwerte: Auflösung, Dauer, Loudness, schwarze Frames, Szenen."""
    probe = _probe(path)
    video = next(s for s in probe["streams"] if s["codec_type"] == "video")
    audio = next((s for s in probe["streams"] if s["codec_type"] == "audio"), None)
    loudness = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(path), "-af", "ebur128", "-f", "null", "-"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    matches = re.findall(r"I:\s+(-?\d+(?:\.\d+)?)\s+LUFS", loudness.stderr or "")
    black = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(path), "-vf", "blackdetect=d=0.4:pix_th=0.06", "-f", "null", "-"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    black_count = len(re.findall(r"black_start:", black.stderr or ""))
    scenes = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(path), "-vf", "select='gt(scene,0.2)',showinfo", "-f", "null", "-"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    scene_times = [float(t) for t in re.findall(r"pts_time:(\d+(?:\.\d+)?)", scenes.stderr or "")]
    return {
        "file": path.name,
        "path": str(path.relative_to(PROJECT_ROOT).as_posix()),
        "duration_s": round(float(probe["format"]["duration"]), 3),
        "size_bytes": path.stat().st_size,
        "width": video.get("width"),
        "height": video.get("height"),
        "fps": video.get("r_frame_rate"),
        "video_codec": video.get("codec_name"),
        "audio_codec": audio.get("codec_name") if audio else None,
        "integrated_loudness_lufs": float(matches[-1]) if matches else None,
        "black_segments": black_count,
        "scene_changes": len(scene_times),
        "scene_change_times": scene_times[:20],
    }


def _production_manifest(
    production_id: str,
    path: Path,
    *,
    chapters: list[dict[str, Any]] | None = None,
    narration_engine: str = "none",
    note: str,
) -> dict[str, Any]:
    quality = quality_report(path)
    entry = {
        "production_id": production_id,
        "created_at": datetime.now(UTC).isoformat(),
        "renderer": "ffmpeg",
        "visual_source": "procedural motion graphics",
        "ai_video_generation": False,
        "narration_engine": narration_engine,
        "providers_used": [],
        "external_cost_eur": 0.0,
        "note": note,
        "quality": quality,
        "chapters": chapters or [],
    }
    manifest_path = OUT_DIR / "productions.json"
    existing: list[dict[str, Any]] = []
    if manifest_path.exists():
        try:
            existing = json.loads(manifest_path.read_text(encoding="utf-8")).get("productions", [])
        except json.JSONDecodeError:
            existing = []
    existing = [item for item in existing if item.get("production_id") != production_id]
    existing.append(entry)
    manifest_path.write_text(
        json.dumps(
            {
                "generated_at": datetime.now(UTC).isoformat(),
                "count": len(existing),
                "productions": existing,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return entry


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Videoproduktionen rendern")
    parser.add_argument("which", choices=["commercial", "what_if", "all"])
    args = parser.parse_args(argv)
    results = []
    if args.which in {"commercial", "all"}:
        results.append(render_commercial())
        print("[prod] commercial fertig", flush=True)
    if args.which in {"what_if", "all"}:
        results.append(render_what_if())
        print("[prod] what_if fertig", flush=True)
    print(json.dumps([r["quality"] for r in results], indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
