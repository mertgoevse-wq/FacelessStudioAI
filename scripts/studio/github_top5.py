"""A 60-second English GitHub Top-5 episode with Sascha.

The visuals are generated through the Open-Higgsfield bridge: one prompt per
shot, Pollinations stills resolved by the catalog, and the open-higgsfield
``angle``, ``move`` and ``reshoot`` camera recipes rendered locally with
FFmpeg. Sascha is the same reusable presenter as the German GitHub short, and
the voice is a local English Piper voice. No Flow credit is spent here.

The episode is assembled from seven shots. The narration is synthesized first,
its measured length sets the picture length, and all shots share one look so
the result plays as one continuous film.
"""

# ruff: noqa: I001

from __future__ import annotations

import argparse
import hashlib
import html
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
import wave
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PIL import Image, ImageDraw

from studio import github_presenter, higgsfield, openwhispr, sound_bed
from studio.narration import synthesize
from studio.tech_explainer import scene_font

TOP5_VOICE = github_presenter.HOST_EN_VOICE
DEFAULT_RATE = 195
NUMBERS = ("one", "two", "three", "four", "five", "six", "seven", "eight")
ACCENTS = ((111, 225, 203), (255, 183, 125), (169, 187, 250))
INK = (242, 249, 255)
MUTED = (186, 205, 218)

#: Safe one-line paraphrases for repositories that the episode already knows.
#: Any other repository uses its public GitHub description, attributed.
KNOWN_LINES = {
    "magnitudedev/magnitude": (
        "It spreads AI models across the GPU, RAM, and SSD so they run on "
        "everyday computers."
    ),
    "BitterSecurity/Decepticon": (
        "GitHub describes it as an autonomous red-team agent for security testing."
    ),
    "unslothai/unsloth": (
        "It is a local interface to run and train language and diffusion models."
    ),
    "hindsightai/hindsight": (
        "It gives AI agents a memory that learns from each task."
    ),
    "ruvnet/ruflo": (
        "It coordinates multi-agent swarms and autonomous workflows."
    ),
}

DISPLAY = {
    "magnitudedev/magnitude": "Magnitude",
    "BitterSecurity/Decepticon": "Decepticon",
    "unslothai/unsloth": "Unsloth",
    "hindsightai/hindsight": "Hindsight",
    "ruvnet/ruflo": "Ruflo",
}

VISUALS = {
    "magnitudedev/magnitude": (
        "A glowing Rust inference engine spreading light across GPU, RAM and SSD "
        "layers, copper circuit traces, dark teal studio, cinematic macro, "
        "vertical composition, no text, no watermark."
    ),
    "BitterSecurity/Decepticon": (
        "A dark red-team command centre with a digital agent silhouette, terminal "
        "panels, locked network nodes and red warning light, cinematic, vertical "
        "composition, no text, no watermark."
    ),
    "unslothai/unsloth": (
        "A local AI workstation running language and diffusion models, open "
        "notebooks, glowing model cards and a warm desk lamp, dark studio, "
        "vertical composition, no text, no watermark."
    ),
    "hindsightai/hindsight": (
        "A luminous memory lattice inside an AI agent, connected nodes storing "
        "past tasks, cyan and violet light, dark studio, vertical composition, "
        "no text, no watermark."
    ),
    "ruvnet/ruflo": (
        "A swarm of small glowing agents orbiting a central orchestrator, vector "
        "links and workflow cards, deep blue studio, vertical composition, "
        "no text, no watermark."
    ),
}


def _clean(text: str) -> str:
    value = re.sub(r"[^\x20-\x7E\u00A0-\u024F\u2010-\u2027]", "", text or "")
    return " ".join(value.split())


def _short_description(repo: dict[str, Any]) -> str:
    description = _clean(str(repo.get("description") or ""))
    if description:
        sentence = re.split(r"(?<=[.!?])\s+", description)[0].rstrip(" .")
        return sentence[:150]
    return "The README explains the project and its setup"


def _display_name(repo: dict[str, Any]) -> str:
    return DISPLAY.get(str(repo.get("slug")), str(repo["slug"]).split("/")[-1])


def _voice_line(repo: dict[str, Any]) -> str:
    known = KNOWN_LINES.get(str(repo.get("slug")))
    if known:
        return known
    description = _short_description(repo)
    return f"GitHub describes it as {description[0].lower() + description[1:]}."


def top5_script(repos: list[dict[str, Any]]) -> str:
    """A plain, attributed English read of about 150 words."""
    if not repos:
        raise ValueError("The episode needs at least one repository.")
    lines = [
        (
            "Five repositories are climbing GitHub today. Here is what each one "
            "does in about ten seconds."
        )
    ]
    for index, repo in enumerate(repos[:5], 1):
        name = _display_name(repo)
        language = str(repo.get("language") or "")
        prefix = f"Number {NUMBERS[index - 1]}: {name}"
        if language and language != "Unspecified":
            prefix += f", written in {language}"
        lines.append(f"{prefix}. {_voice_line(repo)}")
    lines.extend(
        (
            (
                "My must-have: open the README example before you star a repository. "
                "That tells you faster than the star count whether it fits your project."
            ),
            "Five repositories, one minute. Follow for tomorrow's list.",
        )
    )
    return "\n\n".join(lines)


def _visual_prompt(repo: dict[str, Any], index: int) -> str:
    known = VISUALS.get(str(repo.get("slug")))
    if known:
        return known
    language = str(repo.get("language") or "software")
    description = _short_description(repo)
    return (
        f"A cinematic 3D editorial illustration for a {language} open-source "
        f"project about {description[0].lower() + description[1:]}. Dark teal "
        "studio, one amber accent, floating code panels, vertical composition, "
        "no text, no watermark."
    )


def shot_specs(
    repos: list[dict[str, Any]], *, date_label: str | None = None,
) -> list[dict[str, Any]]:
    """Seven shots: hook, five repositories, must-have outro."""
    date_label = date_label or datetime.now().strftime("%B %d, %Y").replace(" 0", " ")
    shots: list[dict[str, Any]] = [
        {
            "title": "TOP 5 GITHUB REPOS",
            "subtitle": f"Daily open-source picks · {date_label}",
            "prompt": (
                "A dark tech studio desk with five glowing glass repository cards "
                "rising above a keyboard, teal rim light, one amber accent, "
                "cinematic depth, vertical composition, no text, no watermark."
            ),
            "recipe": "move",
            "source": "GitHub Trending",
        }
    ]
    recipes = ("angle", "move", "reshoot", "angle", "move")
    for index, repo in enumerate(repos[:5], 1):
        language = str(repo.get("language") or "Unspecified")
        detail = _short_description(repo)
        shots.append(
            {
                "title": _display_name(repo).upper(),
                "subtitle": f"{detail} · {language}",
                "prompt": _visual_prompt(repo, index),
                "recipe": recipes[(index - 1) % len(recipes)],
                "source": str(repo["url"]),
            }
        )
    shots.append(
        {
            "title": "MUST-HAVE",
            "subtitle": "Open the README example before you star a repo",
            "prompt": (
                "Five glowing repository cards settle into a neat row above a "
                "keyboard, a cursor clicks a star, dark teal studio, cinematic "
                "depth, vertical composition, no text, no watermark."
            ),
            "recipe": "move",
            "source": "GitHub Trending",
        }
    )
    return shots


def _cover(image: Image.Image, width: int, height: int) -> Image.Image:
    source = image.convert("RGB")
    scale = max(width / source.width, height / source.height)
    resized = source.resize(
        (max(1, math.ceil(source.width * scale)), max(1, math.ceil(source.height * scale))),
        Image.Resampling.LANCZOS,
    )
    left = max(0, (resized.width - width) // 2)
    top = max(0, (resized.height - height) // 2)
    return resized.crop((left, top, left + width, top + height))


def _lines(
    draw: ImageDraw.ImageDraw, text: str, font: Any, max_width: int, max_lines: int,
) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if not current or draw.textlength(candidate, font=font) <= max_width:
            current = candidate
        else:
            lines.append(current)
            current = word
        if len(lines) >= max_lines:
            break
    if current and len(lines) < max_lines:
        lines.append(current)
    if len(lines) == max_lines and words:
        joined = " ".join(lines)
        original = " ".join(words)
        if len(joined) < len(original) - 3:
            while lines and draw.textlength(lines[-1] + "…", font=font) > max_width:
                lines[-1] = lines[-1][:-2].rstrip()
            lines[-1] = lines[-1].rstrip(" .") + "…"
    return lines


def label_still(
    still: Path,
    output: Path,
    *,
    title: str,
    subtitle: str,
    source: str,
    index: int,
    total: int,
    width: int,
    height: int,
) -> Path:
    """Add a readable title card above the presenter area."""
    with Image.open(still) as built:
        canvas = _cover(built, width, height)
    scale = width / 720
    title_font = scene_font(max(12, round(58 * scale)), bold=True)
    body_font = scene_font(max(10, round(27 * scale)))
    small_font = scene_font(max(9, round(20 * scale)))
    accent = ACCENTS[(max(1, index) - 1) % len(ACCENTS)]
    margin = max(18, round(34 * scale))
    panel_bottom = round(height * 0.395)
    overlay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    draw.rectangle((0, 0, width, panel_bottom), fill=(6, 15, 22, 218))
    draw.rectangle((0, panel_bottom - 4, width, panel_bottom), fill=(*accent, 255))
    canvas = Image.alpha_composite(canvas.convert("RGBA"), overlay).convert("RGB")
    draw = ImageDraw.Draw(canvas)
    marker = "GITHUB TOP 5" if index in (1, total) else f"REPO {index - 1:02} / {total - 2:02}"
    draw.text((margin, margin), marker, font=small_font, fill=accent)
    title_lines = _lines(draw, title, title_font, width - 2 * margin, 2)
    top = margin + round(32 * scale)
    draw.multiline_text(
        (margin, top), "\n".join(title_lines), font=title_font, fill=INK, spacing=2,
    )
    top += (len(title_lines) * round(62 * scale)) + round(8 * scale)
    subtitle_lines = _lines(draw, subtitle, body_font, width - 2 * margin, 3)
    draw.multiline_text(
        (margin, top), "\n".join(subtitle_lines), font=body_font, fill=MUTED, spacing=3,
    )
    source_line = _lines(draw, source, small_font, width - 2 * margin, 1)
    if source_line:
        draw.text(
            (margin, panel_bottom - round(34 * scale)), source_line[0],
            font=small_font, fill=(*accent,),
        )
    output.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(output, "PNG")
    return output


def _run(command: list[str], *, cwd: Path | None = None, timeout: float = 600) -> None:
    result = subprocess.run(
        command, check=False, cwd=cwd, capture_output=True, timeout=timeout,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    if result.returncode != 0:
        tail = (result.stderr or b"").decode(errors="replace").strip().splitlines()[-1:]
        raise RuntimeError(tail[0] if tail else "FFmpeg failed.")


def _wav_seconds(path: Path) -> float:
    with wave.open(str(path), "rb") as recording:
        return recording.getnframes() / recording.getframerate()


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _probe(path: Path) -> dict[str, Any]:
    result = subprocess.run(
        [
            "ffprobe", "-v", "error", "-print_format", "json",
            "-show_format", "-show_streams", str(path),
        ],
        check=False, capture_output=True, text=True, encoding="utf-8",
        errors="replace", timeout=60,
    )
    if result.returncode != 0:
        raise RuntimeError("ffprobe could not read the finished film.")
    payload = json.loads(result.stdout or "{}")
    video = next(
        (item for item in payload.get("streams") or [] if item.get("codec_type") == "video"),
        {},
    )
    audio = next(
        (item for item in payload.get("streams") or [] if item.get("codec_type") == "audio"),
        {},
    )
    fps = video.get("avg_frame_rate") or "0/1"
    numerator, _, denominator = str(fps).partition("/")
    rate = float(numerator) / float(denominator or 1) if float(denominator or 1) else 0.0
    return {
        "duration_s": round(float((payload.get("format") or {}).get("duration") or 0), 3),
        "bytes": path.stat().st_size,
        "sha256": _sha256(path),
        "width": video.get("width"),
        "height": video.get("height"),
        "fps": round(rate, 3),
        "video_codec": video.get("codec_name"),
        "audio_codec": audio.get("codec_name"),
        "audio_channels": audio.get("channels"),
        "audio_sample_rate": audio.get("sample_rate"),
    }


def _caption_time(seconds: float) -> str:
    minutes, millis = divmod(round(max(0, seconds) * 1000), 60_000)
    hours, minutes = divmod(minutes, 60)
    seconds, millis = divmod(millis, 1000)
    return f"{hours:02}:{minutes:02}:{seconds:02}.{millis:03}"


def _write_vtt(out: Path, script: str, voice_seconds: float) -> Path | None:
    cues: list[tuple[float, float, str]] = []
    try:
        report = openwhispr.transcribe_timed(out)
        for start, end, text in report.get("segments", []):
            line = " ".join(str(text).split())
            if line and end > start:
                cues.append((max(0.0, start), end, line))
    except Exception:  # noqa: BLE001 - captions are optional and local
        cues = []
    if not cues:
        sentences = [part.strip() for part in re.split(r"(?<=[.!?])\s+", script) if part.strip()]
        total_words = max(1, sum(len(item.split()) for item in sentences))
        cursor = 0.35
        for sentence in sentences:
            span = max(1.1, len(sentence.split()) / total_words * max(1.0, voice_seconds))
            cues.append((cursor, cursor + span, sentence))
            cursor += span
    if not cues:
        return None
    target = out.with_suffix(".vtt")
    body = [
        "WEBVTT",
        "",
    ]
    for start, end, text in cues:
        body.extend(
            (
                f"{_caption_time(start)} --> {_caption_time(end)}",
                html.escape(text),
                "",
            )
        )
    target.write_text("\n".join(body).rstrip() + "\n", encoding="utf-8")
    return target


def produce(
    out: Path,
    *,
    repos: list[dict[str, Any]] | None = None,
    voice: str = TOP5_VOICE,
    rate: int = DEFAULT_RATE,
    width: int = 720,
    height: int = 1280,
    fps: int = 24,
    workdir: Path | None = None,
) -> dict[str, Any]:
    if repos is None:
        print("[top5] reading GitHub Trending", flush=True)
        repos = github_presenter.repositories(5)
    if len(repos) < 5:
        raise ValueError("The episode needs five public repositories.")
    script = top5_script(repos)
    specs = shot_specs(repos)
    if len(specs) != 7:
        raise ValueError("The episode expects seven shots.")
    base = Path(workdir) if workdir else Path(tempfile.mkdtemp(prefix="github-top5-"))
    base.mkdir(parents=True, exist_ok=True)
    print(f"[top5] work directory: {base}", flush=True)
    voice_path = base / "voice.wav"
    print(f"[top5] local English voice: {voice}", flush=True)
    synthesize(script, voice_path, voice=voice, rate=rate)
    voice_seconds = _wav_seconds(voice_path)
    target_seconds = max(58.0, voice_seconds + 0.4)
    per_shot = target_seconds / len(specs)
    print(
        f"[top5] voice {voice_seconds:.2f} s -> picture {target_seconds:.2f} s "
        f"({per_shot:.2f} s per shot)",
        flush=True,
    )
    shots: list[dict[str, Any]] = []
    clips: list[Path] = []
    for index, spec in enumerate(specs, 1):
        plan = higgsfield.build_plan(
            prompt=spec["prompt"], model_id="pollinations-flux",
            recipe=spec["recipe"], width=width, height=height,
            seconds=per_shot, seed=2026 + index, index=index, total=len(specs),
            look="noir-stage",
        )
        image = base / f"shot-{index:02}.png"
        print(f"[top5] shot {index}/7 still: {spec['title']}", flush=True)
        media = higgsfield.fetch_pollinations(
            plan["prompt"], image, width=width, height=height,
            seed=int(plan["settings"]["seed"]), model="flux",
        )
        labelled = base / f"shot-{index:02}-labelled.png"
        label_still(
            image, labelled, title=spec["title"], subtitle=spec["subtitle"],
            source=spec["source"], index=index, total=len(specs),
            width=width, height=height,
        )
        clip = base / f"shot-{index:02}.mp4"
        moved = higgsfield.animate_still(
            labelled, clip, width=width, height=height, fps=fps,
            seconds=per_shot, recipe=spec["recipe"], index=index,
        )
        clips.append(clip)
        shots.append(
            {
                "index": index,
                "title": spec["title"],
                "subtitle": spec["subtitle"],
                "recipe": plan["recipe"],
                "prompt": plan["prompt"],
                "image_url": media["url"],
                "image_bytes": media["bytes"],
                "seconds": moved["seconds"],
                "source": spec["source"],
            }
        )
    concat = base / "shots.txt"
    concat.write_text(
        "".join(f"file '{clip.name}'\n" for clip in clips), encoding="utf-8",
    )
    picture = base / "picture.mp4"
    print("[top5] cutting the seven shots into one picture", flush=True)
    _run(
        [
            "ffmpeg", "-v", "error", "-nostdin", "-y", "-f", "concat", "-safe", "0",
            "-i", concat.name, "-an", "-c:v", "libx264", "-preset", "veryfast",
            "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            picture.name,
        ],
        cwd=base,
    )
    bed = base / "bed.wav"
    sound_bed.write(bed, target_seconds, "product-pulse")
    mix = base / "mix.wav"
    print("[top5] mixing the local voice and the quiet bed", flush=True)
    _run(
        [
            "ffmpeg", "-v", "error", "-nostdin", "-y", "-i", str(voice_path),
            "-i", str(bed), "-filter_complex",
            (
                "[0:a]aformat=sample_rates=48000:channel_layouts=stereo,"
                f"apad=whole_dur={target_seconds}[voice];"
                "[1:a]aformat=sample_rates=48000:channel_layouts=stereo,"
                "volume=-20dB[bed];"
                "[voice][bed]amix=inputs=2:duration=longest:normalize=0,"
                "loudnorm=I=-16:TP=-1.5:LRA=11[a]"
            ),
            "-map", "[a]", "-t", f"{target_seconds:.3f}", "-ar", "48000",
            "-ac", "2", str(mix),
        ],
    )
    combined = base / "combined.mp4"
    _run(
        [
            "ffmpeg", "-v", "error", "-nostdin", "-y", "-i", str(picture),
            "-i", str(mix), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
            str(combined),
        ],
    )
    print("[top5] compositing the Sascha presenter", flush=True)
    presented = github_presenter.render_host(combined, width, height)
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(presented, out)
    print(f"[top5] film written: {out}", flush=True)
    probe = _probe(out)
    vtt = _write_vtt(out, script, voice_seconds)
    contact = out.with_suffix(".contact.png")
    _run(
        [
            "ffmpeg", "-v", "error", "-nostdin", "-y", "-i", str(out), "-vf",
            f"fps=1/{max(1.0, probe['duration_s'] / 5):.3f},scale=270:-1,tile=2x2",
            "-frames:v", "1", "-vsync", "0", str(contact),
        ],
    )
    evidence = {
        "generated_at": datetime.now(UTC).isoformat(),
        "engine": (
            "Open-Higgsfield bridge: Pollinations stills, local angle/move/reshoot "
            "camera recipes, Sascha presenter"
        ),
        "repos": repos,
        "script": script,
        "word_count": len(script.split()),
        "voice": {"id": voice, "rate": rate, "duration_s": round(voice_seconds, 3)},
        "target_duration_s": round(target_seconds, 3),
        "shots": shots,
        "video": {"path": str(out), **probe},
        "captions": str(vtt) if vtt else None,
        "contact_sheet": str(contact),
        "flow_note": (
            "Google Flow is wired through the same bridge, but this run used the "
            "free Pollinations route and spent no Flow credits."
        ),
        "limitations": [
            "The five repository cards are generative stills animated locally, not hosted video clips.",
            "No human viewing or listening review was performed.",
            "The GitHub Trending snapshot is live and can differ on another day.",
            "OmniRoute media models remain blocked until a zero-cost media route is proven.",
        ],
    }
    target = out.with_suffix(".evidence.json")
    target.write_text(json.dumps(evidence, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[top5] evidence: {target}", flush=True)
    if vtt:
        print(f"[top5] captions: {vtt}", flush=True)
    return evidence


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out",
        default="artifacts/productions/github-top5-sascha-2026-12-10.mp4",
    )
    parser.add_argument("--repos", help="JSON snapshot from github_presenter.repositories")
    parser.add_argument("--workdir", default=".tmp/github-top5-build")
    parser.add_argument("--voice", default=TOP5_VOICE)
    parser.add_argument("--rate", type=int, default=DEFAULT_RATE)
    args = parser.parse_args()
    repos = None
    if args.repos:
        repos = json.loads(Path(args.repos).read_text(encoding="utf-8"))
    evidence = produce(
        Path(args.out), repos=repos, voice=args.voice, rate=args.rate,
        workdir=Path(args.workdir),
    )
    print(
        json.dumps(
            {
                "video": evidence["video"],
                "voice": evidence["voice"],
                "word_count": evidence["word_count"],
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
