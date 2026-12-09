"""Turn a saved shot plan into editable local storyboard stills."""

from __future__ import annotations

import re
import subprocess
import textwrap
from contextlib import suppress
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Literal

from PIL import Image, ImageDraw, ImageFont
from studio.service import StudioConflict, StudioNotFound, StudioService
from studio.tech_explainer import draw_scene

SHOT = re.compile(
    r"^\s*(?:[-*]\s+)?(?:\*\*)?(?:shot\s+|szene\s+|einstellung\s+)?\d{1,2}[.):\-—–\s]+",
    re.IGNORECASE,
)
SECONDS_RANGE = re.compile(
    r"(?<![\d:])(\d{1,2}(?:[.,]\d+)?)\s*((?:seconds?|sekunden?|secs?|sek\.?|s))?\s*[-–—]\s*"
    r"(\d{1,2}(?:[.,]\d+)?)\s*(?:seconds?|sekunden?|secs?|sek\.?|s)\b",
    re.IGNORECASE,
)
SECONDS = re.compile(r"(?<![\d:])(\d{1,2}(?:[.,]\d+)?)\s*(?:seconds?|sekunden?|secs?|sek\.?|s)\b", re.IGNORECASE)
TIMECODE_RANGE = re.compile(r"\b(\d{1,2}):(\d{2})\s*[-–—]\s*(\d{1,2}):(\d{2})\b")
COLORS = ("#70D5CC", "#F5BE86", "#A9BBFA", "#EBADC8")
StoryboardStyle = Literal[
    "cards", "illustrated", "motion", "comfy", "code", "ltx", "wan", "open-generative", "tech",
]


def storyboard_shots(plan: str) -> list[tuple[str, float]]:
    entries: list[str] = []
    for line in plan.splitlines():
        if match := SHOT.match(line):
            entries.append(line[match.end():].strip())
        elif entries and line.strip():
            entries[-1] += " " + line.strip()
    if not entries:
        entries = [p.strip() for p in re.split(r"\n\s*\n", plan) if p.strip()]
    shots = []
    for entry in entries[:8]:
        clean = " ".join(entry.replace("**", "").replace("`", "").split())
        if clean:
            timing = clean[:120]
            span_seconds = SECONDS_RANGE.search(timing)
            duration = SECONDS.search(timing)
            timecodes = TIMECODE_RANGE.search(timing)
            seconds = 4.0
            span = None
            if span_seconds:
                start_text, start_unit, end_text = span_seconds.groups()
                if span_seconds.start() == 0 or start_unit or "." in start_text or "," in start_text:
                    start = float(start_text.replace(",", "."))
                    end = float(end_text.replace(",", "."))
                    if end > start:
                        span = end - start
            if span is not None:
                seconds = span
            elif duration:
                seconds = float(duration[1].replace(",", "."))
            elif timecodes:
                start_m, start_s, end_m, end_s = map(int, timecodes.groups())
                span = 60 * (end_m - start_m) + end_s - start_s
                if 0 < span and 0 <= start_s < 60 and 0 <= end_s < 60:
                    seconds = float(span)
            shots.append((clean, min(12, max(2, seconds))))
    return shots


def _preview_size(canvas: tuple[int, int]) -> tuple[int, int]:
    width, height = canvas
    scale = 1080 / max(width, height)
    return max(80, round(width * scale)), max(80, round(height * scale))


def _draw_card(path: Path, text: str, index: int, total: int, size: tuple[int, int]) -> None:
    width, height = size
    accent = COLORS[(index - 1) % len(COLORS)]
    card = Image.new("RGB", (width, height), "#101922")
    draw = ImageDraw.Draw(card)
    size = min(width, height)
    inset = max(8, round(size * .09))
    title = ImageFont.load_default(size=max(10, round(size * .09)))
    content = ImageFont.load_default(size=max(9, round(size * .047)))
    draw.rectangle((0, 0, width - 1, max(3, inset // 7)), fill=accent)
    draw.text((inset, inset), f"SHOT {index:02} / {total:02}", font=title, fill=accent)
    top = inset + title.size * 2
    available = max(10, width - 2 * inset)
    cols = max(8, int(available / content.getlength("M")))
    max_lines = max(1, (height - top - inset) // (content.size + 5))
    body = textwrap.shorten(text, width=cols * max_lines, placeholder="…")
    lines = textwrap.wrap(body, width=cols)[:max_lines]
    draw.multiline_text((inset, top), "\n".join(lines), font=content, fill="#F2F5F7", spacing=5)
    card.save(path)


def _animate_still(still: Path, output: Path, size: tuple[int, int], frames: int, fps: int, index: int) -> None:
    width, height = (max(2, value // 2 * 2) for value in size)
    span = max(1, frames - 1)
    zoom = f"1.03+0.12*on/{span}" if index % 2 else f"1.15-0.12*on/{span}"
    graph = (
        f"scale={width * 2}:{height * 2}:flags=lanczos,"
        f"zoompan=z='{zoom}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={frames}:s={width}x{height}:fps={fps}"
    )
    try:
        subprocess.run(
            [
                "ffmpeg", "-v", "error", "-nostdin", "-y", "-i", str(still), "-vf", graph,
                "-frames:v", str(frames), "-an", "-c:v", "libx264", "-preset", "veryfast",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output),
            ],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True, timeout=120,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except (OSError, subprocess.SubprocessError) as error:
        raise StudioConflict(f"Could not animate shot {index:02} with the local FFmpeg renderer.") from error


def build_storyboard(
    studio: StudioService,
    project: dict,
    shot_plan: str,
    revision: int,
    *,
    style: StoryboardStyle = "cards",
    brief: str = "",
) -> dict:
    if style == "comfy":
        raise StudioConflict("ComfyUI storyboards need the local ComfyUI service.")
    shots = storyboard_shots(shot_plan)
    if not shots:
        raise StudioConflict("The draft has no saved shot plan.")
    project_id = project["id"]
    timeline = studio.timeline(project_id)
    if timeline["revision"] != revision or timeline["clips"]:
        raise StudioConflict("Open an empty sequence at its latest revision to build a storyboard.")
    size = _preview_size((project["width"], project["height"]))
    if style == "motion":
        size = tuple(max(80, round(value * 2 / 3)) for value in size)
    fps = project["fps"]
    assets = []
    try:
        with TemporaryDirectory(prefix="studio-storyboard-") as directory:
            for index, (text, duration) in enumerate(shots, 1):
                frames = round(duration * fps)
                if style == "tech":
                    image = Path(directory) / f"Tech artwork {index:02}.png"
                    draw_scene(image, text, index, size)
                elif style in {"illustrated", "motion"}:
                    from studio.shot_visuals import generate_shot_visual

                    image = Path(directory) / f"Illustrated shot {index:02}.png"
                    generate_shot_visual(text, size, f"{brief}\0{index}\0{text}", image)
                else:
                    image = Path(directory) / f"Storyboard shot {index:02}.png"
                    _draw_card(image, text, index, len(shots), size)
                media = image
                if style in {"motion", "tech"}:
                    name = "Tech scene" if style == "tech" else "Animated shot"
                    media = Path(directory) / f"{name} {index:02}.mp4"
                    source_frames = frames + 2 * fps if style == "tech" else frames
                    _animate_still(image, media, size, source_frames, fps, index)
                asset = studio.import_asset(media, media.name)
                assets.append((asset["asset_id"], frames))
        return studio.place_storyboard(project_id, revision, assets)
    except Exception:
        for asset_id, _ in assets:
            with suppress(StudioConflict, StudioNotFound, OSError):
                studio.delete_asset(asset_id)
        raise
