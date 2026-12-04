"""Tests für die Quality Gates (Milestone 2 / M2A.5).
"""

from __future__ import annotations

import pytest
from pathlib import Path
from scripts.quality.gates import QualityGateEngine, QualityReport


def test_quality_gate_engine_passing_metrics():
    engine = QualityGateEngine()
    metrics = {
        "clip_score": 0.88,
        "vmf_score": 96.5,
        "loudness_lufs": -14.2,
        "true_peak_db": -1.5,
        "sync_offset_ms": 15.0,
        "has_captions": True,
        "resolution": (1080, 1920),
        "fps": 30.0,
    }
    report = engine.evaluate(metrics)
    assert report.passed is True
    assert len(report.failures) == 0


def test_quality_gate_engine_failing_metrics():
    engine = QualityGateEngine()
    metrics = {
        "clip_score": 0.70,  # Zu niedrig (Ziel >= 0.85)
        "vmf_score": 85.0,   # Zu niedrig (Ziel >= 95)
        "loudness_lufs": -18.0, # Zu leise
        "true_peak_db": 0.5,   # Zu hoch / Clipping
        "sync_offset_ms": 60.0, # Zu hoher Sync-Offset
        "has_captions": False,
        "resolution": (720, 1280),
        "fps": 24.0,
    }
    report = engine.evaluate(metrics)
    assert report.passed is False
    assert len(report.failures) > 0
    assert any("CLIP" in f for f in report.failures)
    assert any("VMAF" in f for f in report.failures)
    assert any("Loudness" in f for f in report.failures)
