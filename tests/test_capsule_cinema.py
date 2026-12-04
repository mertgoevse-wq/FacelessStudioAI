"""Unit tests for Capsule Cinema Pipeline (M2C.6).
"""

from __future__ import annotations

from pathlib import Path
import pytest

from scripts.integrations.rea_video_analyzer import ReaVideoAnalyzer
# We will implement CapsuleCinemaPipeline in scripts/integrations/capsule_pipeline.py
from scripts.integrations.capsule_pipeline import CapsuleCinemaPipeline


def test_capsule_pipeline_flow(tmp_path: Path):
    # Setup test VIDEO.md
    video_md = tmp_path / "VIDEO.md"
    video_md.write_text(
        "# Video Reference\n\n- Palette: #ff0000, #00ff00\n- Font: Inter\n- BPM: 120\n",
        encoding="utf-8",
    )

    output_dir = tmp_path / "output"
    pipeline = CapsuleCinemaPipeline(output_dir=output_dir)

    # Run pipeline stage 1: analysis
    dna = pipeline.analyze_reference(video_md)
    assert dna is not None
    assert "palette" in dna or "font" in dna or len(dna) > 0

    # Run pipeline stage 2: template matching & capsule creation
    capsule_path = pipeline.create_capsule(dna, template_name="TechShowcase")
    assert capsule_path.exists()
    assert "capsule.json" in capsule_path.name
