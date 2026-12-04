"""Tests für das Baseline Audit Skript (Milestone 2 / M2A.4).
"""

from __future__ import annotations

from pathlib import Path

from scripts.quality.baseline_audit import audit_video


def test_audit_video_not_found(tmp_path: Path):
    non_existent = tmp_path / "non_existent.mp4"
    res = audit_video(non_existent)
    assert "error" in res
    assert "nicht gefunden" in res["error"]
