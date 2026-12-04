"""REA-Video Analyzer (M2C) — Parser für VIDEO.md, Style DNA Extractor und Template Matching.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any


def parse_video_md(file_path: str | Path) -> dict[str, Any]:
    path = Path(file_path)
    if not path.exists():
        return {"error": f"VIDEO.md nicht gefunden unter {path}"}

    content = path.read_text(encoding="utf-8")
    lines = content.splitlines()

    result: dict[str, Any] = {
        "title": "",
        "meta": {},
        "style_dna": {},
        "shots": [],
    }

    current_section = None

    for line in lines:
        line_stripped = line.strip()
        if not line_stripped:
            continue

        if line_stripped.startswith("# "):
            result["title"] = line_stripped[2:].strip()
        elif line_stripped.startswith("## "):
            sec_name = line_stripped[3:].strip().lower()
            if "meta" in sec_name:
                current_section = "meta"
            elif "style" in sec_name:
                current_section = "style_dna"
            elif "shot" in sec_name:
                current_section = "shots"
            else:
                current_section = None
        elif line_stripped.startswith("- "):
            item = line_stripped[2:].strip()
            if ":" in item:
                k, v = item.split(":", 1)
                key_clean = k.strip().lower().replace(" ", "_")
                val_clean = v.strip()
                if current_section == "meta":
                    result["meta"][key_clean] = val_clean
                elif current_section == "style_dna":
                    result["style_dna"][key_clean] = val_clean
        elif current_section == "shots" and re.match(r"^\d+\.", line_stripped):
            result["shots"].append(line_stripped)

    return result


def extract_style_dna(parsed_data: dict[str, Any]) -> dict[str, Any]:
    return parsed_data.get("style_dna", {})


def match_template(style_dna: dict[str, Any], templates: list[dict[str, Any]]) -> dict[str, Any] | None:
    if not templates:
        return None

    best_match = None
    max_score = -1

    for tmpl in templates:
        score = 0
        for k, v in style_dna.items():
            if tmpl.get(k) == v:
                score += 1
        if score > max_score:
            max_score = score
            best_match = tmpl

    return best_match if best_match else templates[0]


class ReaVideoAnalyzer:
    """REA-Video Analyzer Klasse für Kompatibilität mit Tests."""

    def __init__(self) -> None:
        pass

    def parse_video_md(self, file_path: str | Path) -> dict[str, Any]:
        return parse_video_md(file_path)

    def extract_style_dna(self, parsed_data: dict[str, Any]) -> dict[str, Any]:
        return extract_style_dna(parsed_data)

    def match_template(self, style_dna: dict[str, Any], templates: list[dict[str, Any]]) -> dict[str, Any] | None:
        return match_template(style_dna, templates)
