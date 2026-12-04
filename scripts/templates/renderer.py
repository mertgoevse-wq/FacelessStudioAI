"""Renderer für die Template-Galerie.

Rendert jede Vorlage als echte MP4-Vorschau inklusive Thumbnail und schreibt
ein Manifest mit Format, Dauer, Palette und Renderer. Es werden keine
Fremdvideos als angeblich eigene Vorschau eingetragen.
"""

from __future__ import annotations

import argparse
import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from templates.registry import TEMPLATES, TemplateSpec, build_filter

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ARTIFACT_DIR = PROJECT_ROOT / "artifacts" / "templates"

GRADIENTS: dict[str, str] = {
    "cinematic_documentary": "0x0a0704:0x3a2a18:0x0a0704",
    "what_if_science": "0x02040a:0x0a1b3a:0x02040a",
    "product_commercial": "0x05080f:0x0e2a47:0x05080f",
    "kinetic_typography": "0x0b0b0f:0x1a1a22:0x0b0b0f",
    "tech_launch": "0x03060b:0x0b1b2b:0x03060b",
    "infographic_explainer": "0x070b12:0x111c2b:0x070b12",
}

PREVIEW_COPY: dict[str, tuple[str, str]] = {
    "cinematic_documentary": ("THE SLOWING EARTH", "A CINEMATIC INVESTIGATION"),
    "what_if_science": ("THE EARTH SLOWED DOWN?", "DAY LENGTH  +00:00:42"),
    "product_commercial": ("AURA ONE", "Silence, engineered."),
    "kinetic_typography": ("MAKE", "IT"),
    "tech_launch": ("NOVA ENGINE", "RELEASE 3.0"),
    "infographic_explainer": ("THE NUMBERS", "78%"),
}


class RenderError(RuntimeError):
    pass


def _run(args: list[str], timeout: int = 300) -> None:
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
        raise RenderError(f"Exit {completed.returncode}: " + " | ".join(tail))


def render_template(spec: TemplateSpec, *, out_dir: Path | None = None) -> dict[str, Any]:
    out_dir = out_dir or ARTIFACT_DIR / "previews"
    out_dir.mkdir(parents=True, exist_ok=True)
    title, subtitle = PREVIEW_COPY[spec.template_id]
    colors = GRADIENTS[spec.template_id]
    source = (
        f"gradients=s={spec.width}x{spec.height}:c0={colors.split(':')[0]}:"
        f"c1={colors.split(':')[1]}:c2={colors.split(':')[2]}:nb_colors=3:"
        f"speed=0.04:d={spec.duration_s}"
    )
    chain = build_filter(spec.template_id, duration=spec.duration_s, title=title, subtitle=subtitle)
    preview = out_dir / f"{spec.template_id}.mp4"
    thumbnail = out_dir / f"{spec.template_id}.png"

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
            source,
            "-vf",
            chain,
            "-t",
            str(spec.duration_s),
            "-r",
            "24",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "20",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(preview),
        ]
    )
    _run(
        [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-ss",
            str(spec.duration_s * 0.75),
            "-i",
            str(preview),
            "-frames:v",
            "1",
            str(thumbnail),
        ]
    )
    return {
        **spec.to_dict(),
        "preview": f"previews/{preview.name}",
        "thumbnail": f"previews/{thumbnail.name}",
        "renderer": "ffmpeg",
        "provider_requirements": [],
        "cost_note": "keine externen Kosten (lokal gerendert)",
        "license": "Eigenproduktion Faceless Studio AI",
        "version": "1.0.0",
        "bytes": preview.stat().st_size,
        "rendered_at": datetime.now(UTC).isoformat(),
    }


def build_contact_sheet(entries: list[dict[str, Any]]) -> Path | None:
    if not entries:
        return None
    thumbs = [ARTIFACT_DIR / entry["thumbnail"] for entry in entries]
    if not all(path.exists() for path in thumbs):
        return None
    args = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"]
    for thumb in thumbs:
        args += ["-i", str(thumb)]
    scaled = "".join(f"[{i}:v]scale=480:270,setsar=1[v{i}];" for i in range(len(thumbs)))
    layout = ["0_0", "480_0", "960_0", "0_270", "480_270", "960_270"]
    labels = "".join(f"[v{i}]" for i in range(len(thumbs)))
    filter_complex = scaled + labels + f"xstack=inputs={len(thumbs)}:layout={'|'.join(layout[:len(thumbs)])}[out]"
    out = ARTIFACT_DIR / "contact_sheet.png"
    args += ["-filter_complex", filter_complex, "-map", "[out]", "-frames:v", "1", str(out)]
    _run(args)
    return out


def write_manifest(entries: list[dict[str, Any]]) -> Path:
    manifest = {
        "generated_at": datetime.now(UTC).isoformat(),
        "count": len(entries),
        "note": "Alle Vorschauen sind lokal mit FFmpeg gerenderte Motion Graphics.",
        "templates": entries,
    }
    path = ARTIFACT_DIR / "templates.json"
    path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Template-Vorschauen rendern")
    parser.add_argument("--only", nargs="*", default=None)
    args = parser.parse_args(argv)
    selected = (
        [TEMPLATES[tid] for tid in args.only] if args.only else list(TEMPLATES.values())
    )
    entries: list[dict[str, Any]] = []
    failures: list[str] = []
    for spec in selected:
        try:
            entry = render_template(spec)
        except RenderError as exc:
            failures.append(f"{spec.template_id}: {exc}")
            print(f"[tpl] FEHLER {spec.template_id}: {exc}", flush=True)
            continue
        entries.append(entry)
        print(f"[tpl] OK {spec.template_id:26s} {entry['preview']}", flush=True)

    if not args.only:
        sheet = build_contact_sheet(entries)
        if sheet:
            print(f"[tpl] Kontaktbogen: {sheet}")
        write_manifest(entries)
        print(f"\nManifest: {ARTIFACT_DIR / 'templates.json'} ({len(entries)} Vorlagen)")
    if failures:
        return 1
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
