"""Original graphics and word-timed open captions for vertical tech explainers."""

from __future__ import annotations

import subprocess
import textwrap
import wave
from difflib import SequenceMatcher
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont
from studio import sound_bed
from studio.film_style import clean_shot

INK = "#F2F9FF"
MUTED = "#9DB4C6"
ACCENTS = ("#6FE1CB", "#FFB77D", "#A9BBFA")
SOUND_DIRECTION = (
    "Local voice in front, with a quiet pulse and a short fade under the explanation."
)


def align_script_words(
    words: list[tuple[float, float, str]],
    script: str,
) -> list[tuple[float, float, str]]:
    """Keep automatic timings and restore spelling when the script matches the speech."""

    def key(word: str) -> str:
        return "".join(
            character for character in word.casefold() if character.isalnum()
        )

    expected = [word for word in script.split() if key(word)]
    matcher = SequenceMatcher(
        None,
        [key(word) for _, _, word in words],
        [key(word) for word in expected],
        autojunk=False,
    )
    if not words or not expected or matcher.ratio() < 0.62:
        return words
    aligned = []
    for tag, start, end, first, last in matcher.get_opcodes():
        replacement = expected[first:last]
        if not replacement:
            continue
        if end - start == len(replacement):
            aligned.extend(
                (begin, finish, word)
                for (begin, finish, _), word in zip(
                    words[start:end], replacement, strict=True
                )
            )
            continue
        lower = words[start][0] if start < len(words) else words[-1][1]
        upper = words[end - 1][1] if end else lower
        if tag == "insert":
            lower = words[start - 1][1] if start else 0.0
            upper = words[start][0] if start < len(words) else lower
        span = (upper - lower) / len(replacement)
        if span >= 0.04:
            aligned.extend(
                (lower + span * index, lower + span * (index + 1), word)
                for index, word in enumerate(replacement)
            )
    return aligned or words


def mix_narration(path: Path) -> None:
    with wave.open(str(path), "rb") as voice:
        seconds = voice.getnframes() / voice.getframerate()
    if not 0.5 <= seconds <= 120:
        return
    with TemporaryDirectory(prefix="studio-tech-mix-", dir=path.parent) as directory:
        bed = Path(directory) / "bed.wav"
        mix = Path(directory) / "mix.wav"
        sound_bed.write(bed, seconds, "product-pulse")
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-nostdin",
                "-y",
                "-i",
                str(path),
                "-i",
                str(bed),
                "-filter_complex",
                "[1:a]volume=-8dB[bed];[0:a][bed]amix=duration=first:normalize=0",
                "-c:a",
                "pcm_s16le",
                str(mix),
            ],
            capture_output=True,
            check=True,
            timeout=60,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        mix.replace(path)


def scene_font(
    size: int, *, bold: bool = False
) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        ("seguisb.ttf", "DejaVuSans-Bold.ttf")
        if bold
        else ("segoeui.ttf", "DejaVuSans.ttf")
    )
    for candidate in candidates:
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def draw_scene(path: Path, text: str, index: int, size: tuple[int, int]) -> None:
    width, height = size
    scale = min(width, height * 9 / 16) / 720
    title_size = round(60 * scale)
    headline = scene_font(max(12, title_size), bold=True)
    body = scene_font(max(9, round(31 * scale)))
    content = [
        part.strip(" .") for part in clean_shot(text).split("|") if part.strip(" .")
    ]
    title, *details = content or ["Workflow"]
    if not details:
        title, _, rest = title.partition(". ")
        details = rest.split(". ") if rest else []
    details = [
        piece.strip() for item in details for piece in item.split("→") if piece.strip()
    ][:3]
    accent = ACCENTS[(index - 1) % len(ACCENTS)]
    card = Image.new("RGB", size, "#091726")
    draw = ImageDraw.Draw(card)
    inset = max(8, round(min(width, height) * 0.11))
    margin = max(14, round(height * 0.15))
    heading = textwrap.wrap(
        textwrap.shorten(title, width=62, placeholder="…"), width=21
    )[:3]
    title_width = max(headline.getlength(line) for line in heading)
    if title_width > width - 2 * inset:
        headline = scene_font(
            max(9, round(title_size * (width - 2 * inset) / title_width)), bold=True
        )
    draw.multiline_text(
        (inset, margin), "\n".join(heading), font=headline, fill=INK, spacing=4
    )
    top = max(round(height * 0.38), margin + (title_size + 8) * len(heading) + 10)
    block_height = max(24, round(min(height * 0.105, (height * 0.75 - top) / 3)))
    for i, label in enumerate(details):
        y = top + i * (block_height + max(6, round(12 * scale)))
        draw.rounded_rectangle(
            (inset, y, width - inset, y + block_height),
            radius=max(4, round(19 * scale)),
            fill="#142D44",
            outline="#37536A",
            width=max(1, round(2 * scale)),
        )
        mark = max(6, round(15 * scale))
        draw.ellipse(
            (
                inset + mark,
                y + block_height / 2 - mark / 2,
                inset + 2 * mark,
                y + block_height / 2 + mark / 2,
            ),
            fill=accent,
        )
        line = textwrap.shorten(label, width=36, placeholder="…")
        while len(line) > 1 and body.getlength(line) > width - 2 * inset - 5 * mark:
            line = line[:-2].rstrip() + "…"
        draw.text(
            (inset + 3 * mark, y + block_height / 2),
            line,
            font=body,
            anchor="lm",
            fill=INK if i == 0 else MUTED,
        )
    draw.line(
        (
            inset,
            margin - max(5, round(25 * scale)),
            width - inset,
            margin - max(5, round(25 * scale)),
        ),
        fill=accent,
        width=max(1, round(3 * scale)),
    )
    card.save(path)


def _ass_time(seconds: float) -> str:
    minutes, centis = divmod(max(0, round(seconds * 100)), 6000)
    hours, minutes = divmod(minutes, 60)
    seconds, centis = divmod(centis, 100)
    return f"{hours}:{minutes:02}:{seconds:02}.{centis:02}"


def social_path(video: Path) -> Path:
    return video.with_name(f"{video.stem}-social.mp4")


def burn_captions(video: Path, words: list[tuple[float, float, str]]) -> bool:
    if not words:
        return False
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 720
PlayResY: 1280
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Captions,Arial,54,&H00FFFFFF,&H00FFFFFF,&H00131C2A,&H88131C2A,-1,0,0,0,100,100,0,0,1,5,0,2,48,48,180,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    words = [
        (start, end, word.translate(str.maketrans("", "", "{}\\")))
        for start, end, word in words
        if word.strip() and end > start
    ]
    if not words:
        return False
    lines = []
    for offset in range(0, len(words), 3):
        group = words[offset : offset + 3]
        for i, (start, end, _) in enumerate(group):
            following = offset + i + 1
            if following < len(words):
                end = min(
                    max(end, words[following][0]),
                    words[following][0] + 0.02,
                    end + 0.16,
                )
            if _ass_time(end) <= _ass_time(start):
                continue
            line = " ".join(
                r"{\1c&H7DB7FF&}" + word + r"{\r}" if j == i else word
                for j, (_, _, word) in enumerate(group)
            )
            lines.append(
                f"Dialogue: 0,{_ass_time(start)},{_ass_time(end)},Captions,,0,0,0,,{line}"
            )
    if not lines:
        return False
    subtitles = video.with_suffix(".ass")
    temporary = video.with_name(f"{video.stem}-social.tmp.mp4")
    subtitles.write_text(header + "\n".join(lines) + "\n", encoding="utf-8")
    try:
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-nostdin",
                "-y",
                "-i",
                video.name,
                "-vf",
                f"ass={subtitles.name}",
                "-c:v",
                "libx264",
                "-crf",
                "19",
                "-preset",
                "veryfast",
                "-c:a",
                "copy",
                "-movflags",
                "+faststart",
                temporary.name,
            ],
            cwd=video.parent,
            capture_output=True,
            check=True,
            timeout=180,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        temporary.replace(social_path(video))
    finally:
        subtitles.unlink(missing_ok=True)
        temporary.unlink(missing_ok=True)
    return True
