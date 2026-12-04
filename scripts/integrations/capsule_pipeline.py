"""Capsule Cinema Pipeline (M2C.6) — Reference -> Analysis -> Remake -> Capsule -> Production.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from scripts.integrations.rea_video_analyzer import ReaVideoAnalyzer


class CapsuleCinemaPipeline:
    def __init__(self, output_dir: str | Path = "output/capsule") -> None:
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.analyzer = ReaVideoAnalyzer()

    def analyze_reference(self, video_md_path: str | Path) -> dict[str, Any]:
        return self.analyzer.parse_video_md(video_md_path)

    def create_capsule(self, dna: dict[str, Any], template_name: str = "TechShowcase") -> Path:
        capsule_data = {
            "template": template_name,
            "style_dna": dna,
            "status": "ready_for_production",
        }
        capsule_path = self.output_dir / "capsule.json"
        capsule_path.write_text(json.dumps(capsule_data, indent=2), encoding="utf-8")
        return capsule_path
