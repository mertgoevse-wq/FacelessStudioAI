"""Turn a saved shot plan into editable local storyboard stills."""

from __future__ import annotations

import re
import textwrap
from contextlib import suppress
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont
from studio.service import StudioConflict, StudioNotFound, StudioService

SHOT = re.compile(r"^\s*(?:\*\*)?(?:shot\s+|szene\s+|einstellung\s+)?\d{1,2}[.):\-—–\s]+", re.IGNORECASE)
SECONDS = re.compile(r"(?<![\d:])(\d{1,2}(?:[.,]\d+)?)\s*(?:seconds?|sekunden?|secs?|sek\.?|s)\b", re.IGNORECASE)
COLORS = ("#70D5CC", "#F5BE86", "#A9BBFA", "#EBADC8")


def _shots(plan: str) -> list[tuple[str, float]]:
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
            duration = SECONDS.search(clean[:120])
            seconds = float(duration[1].replace(",", ".")) if duration else 4
            shots.append((clean, min(12, max(2, seconds))))
    return shots


def _draw_card(path: Path, text: str, index: int, total: int, canvas: tuple[int, int]) -> None:
    width, height = canvas
    scale = 1080 / max(width, height)
    width, height = max(80, round(width * scale)), max(80, round(height * scale))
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


def build_storyboard(studio: StudioService, project: dict, shot_plan: str, revision: int) -> dict:
    shots = _shots(shot_plan)
    if not shots:
        raise StudioConflict("The draft has no saved shot plan.")
    project_id = project["id"]
    timeline = studio.timeline(project_id)
    if timeline["revision"] != revision or timeline["clips"]:
        raise StudioConflict("Open an empty sequence at its latest revision to build a storyboard.")
    canvas = project["width"], project["height"]
    assets = []
    try:
        with TemporaryDirectory(prefix="studio-storyboard-") as directory:
            for index, (text, duration) in enumerate(shots, 1):
                image = Path(directory) / f"Storyboard shot {index:02}.png"
                _draw_card(image, text, index, len(shots), canvas)
                asset = studio.import_asset(image, image.name)
                assets.append((asset["asset_id"], round(duration * project["fps"])))
        return studio.place_storyboard(project_id, revision, assets)
    except Exception:
        for asset_id, _ in assets:
            with suppress(StudioConflict, StudioNotFound, OSError):
                studio.delete_asset(asset_id)
        raise
