"""Unit tests for Style DNA Compiler (Wave 2).
"""

from __future__ import annotations

from pathlib import Path
import pytest

from scripts.integrations.rea_video_analyzer import ReaVideoAnalyzer
from scripts.integrations.style_compiler import StyleCompiler


def test_style_dna_compiler_generation(tmp_path: Path):
    compiler = StyleCompiler(output_dir=tmp_path / "styles")

    analysis_data = {
        "title": "Test Reference Video",
        "style_dna": {
            "palette": "#0f172a, #3b82f6, #ffffff",
            "font": "Inter",
            "bpm": "120",
            "motion_signature": "smooth-slide",
            "lighting": "cinematic"
        }
    }

    style_artifact = compiler.compile_style_dna(analysis_data)
    assert style_artifact is not None
    assert style_artifact["status"] == "compiled"
    assert "palette" in style_artifact["dna"]
    assert style_artifact["dna"]["typography"] == "Inter"
