"""Style DNA Compiler (Wave 2) — Compiles raw reference analysis into versioned Style DNA artifacts and Remotion templates.
"""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any


class StyleCompiler:
    def __init__(self, output_dir: str | Path = "output/styles") -> None:
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def compile_style_dna(self, analysis: dict[str, Any], template_name: str = "CinematicTechPresenter") -> dict[str, Any]:
        artifact_id = str(uuid.uuid4())
        raw_dna = analysis.get("style_dna", {})

        compiled_dna = {
            "id": artifact_id,
            "title": analysis.get("title", "Untitled Reference"),
            "target_template": template_name,
            "status": "compiled",
            "dna": {
                "palette": raw_dna.get("palette", "#0f172a, #3b82f6, #ffffff"),
                "contrast": raw_dna.get("contrast", "high"),
                "lighting": raw_dna.get("lighting", "cinematic"),
                "camera_movement": raw_dna.get("motion_signature", "smooth-zoom"),
                "typography": raw_dna.get("font", "Inter"),
                "bpm": int(raw_dna.get("bpm", 120)),
                "caption_style": "kinetic-word-highlight",
            },
            "production_rules": {
                "max_shot_duration_seconds": 4.5,
                "preferred_transition": "smooth-dissolve",
                "audio_ducking_enabled": True
            }
        }

        output_path = self.output_dir / f"style_dna_{artifact_id[:8]}.json"
        output_path.write_text(json.dumps(compiled_dna, indent=2), encoding="utf-8")
        return compiled_dna
