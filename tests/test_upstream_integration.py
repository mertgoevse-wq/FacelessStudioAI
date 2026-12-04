"""Real rea-video and VIDEO.md integration tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from integrations.video_md import export_video_md

from integrations import rea_upstream

ROOT = Path(__file__).resolve().parents[1]


def test_rea_submodule_is_pinned_and_licensed():
    status = rea_upstream.status()
    if not status["available"]:
        pytest.skip("rea-video submodule is not initialized")
    assert status["commit"] == rea_upstream.PINNED_COMMIT
    assert status["pin_matches"] is True
    assert status["license"] == "Apache-2.0"
    assert status["license_ok"] is True


def test_upstream_rea_video_package_validates_with_videomd():
    package = ROOT / "rea-video" / "out" / "dual_role"
    if not package.is_dir():
        pytest.skip("rea-video fixtures are not initialized")
    result = rea_upstream.validate_video_md(package)
    assert result["ok"] is True, result["errors"]
    assert result["validator"]["name"] == "videomd"
    assert result["card"]["shots"] >= 1


def test_native_analysis_exports_a_conforming_video_md_package(tmp_path: Path):
    analysis = ROOT / "artifacts" / "rea" / "aura_one_commercial" / "analysis.json"
    if not analysis.is_file():
        pytest.skip("native analysis fixture is missing")
    result = export_video_md(analysis, tmp_path / "package")
    assert result["validation"]["ok"] is True, result["validation"]["errors"]
    assert (tmp_path / "package" / "VIDEO.md").is_file()
    assert (tmp_path / "package" / "video" / "timeline.md").is_file()
    assert result["shots"] >= 1


def test_invalid_package_reports_real_validator_errors(tmp_path: Path):
    package = tmp_path / "bad"
    package.mkdir()
    (package / "VIDEO.md").write_text("# no front matter\n", encoding="utf-8")
    result = rea_upstream.validate_video_md(package)
    assert result["ok"] is False
    assert result["errors"]
    assert any("front matter" in error for error in result["errors"])
