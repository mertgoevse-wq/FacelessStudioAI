"""Tests für den REA-Video VIDEO.md Analyzer und Style DNA Extractor (M2C).
"""

from __future__ import annotations

from pathlib import Path

from scripts.integrations.rea_video_analyzer import (
    extract_style_dna,
    match_template,
    parse_video_md,
)


def test_parse_video_md_valid(tmp_path: Path):
    video_md_content = """# Video Projekt: Test Cinema

## Meta
- Resolution: 1080x1920
- FPS: 30
- Duration: 60s

## Style DNA
- Primary Color: #1A1A1A
- Secondary Color: #00FFCC
- Typography: Inter
- Motion Signature: Kinetic Bounce
- Audio DNA: Lo-Fi Ambient

## Shots
1. Intro (0-6s): Title animation
2. Body (6-54s): Code display
3. Outro (54-60s): Call to action
"""
    file_path = tmp_path / "VIDEO.md"
    file_path.write_text(video_md_content, encoding="utf-8")

    result = parse_video_md(file_path)
    assert result["title"] == "Video Projekt: Test Cinema"
    assert result["meta"]["resolution"] == "1080x1920"
    assert result["style_dna"]["typography"] == "Inter"
    assert len(result["shots"]) == 3


def test_extract_style_dna():
    parsed = {
        "style_dna": {
            "primary_color": "#FF0000",
            "typography": "Roboto",
            "motion_signature": "Smooth Fade",
        }
    }
    dna = extract_style_dna(parsed)
    assert dna["primary_color"] == "#FF0000"
    assert dna["typography"] == "Roboto"


def test_match_template():
    style_dna = {
        "typography": "Inter",
        "motion_signature": "Kinetic Bounce",
    }
    templates = [
        {"name": "StandardTemplate", "typography": "Arial", "motion_signature": "Linear"},
        {"name": "CinematicDynamic", "typography": "Inter", "motion_signature": "Kinetic Bounce"},
    ]
    best_match = match_template(style_dna, templates)
    assert best_match["name"] == "CinematicDynamic"
