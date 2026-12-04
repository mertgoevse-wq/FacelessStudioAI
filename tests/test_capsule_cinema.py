"""Integration tests for the real Capsule Cinema upstream checkout.

These tests exercise the pinned submodule adapter. They do not pretend that
Capsule's agent skill is a local video generator: generation still requires
the upstream workflows and their configured providers.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from integrations import capsule_upstream

ROOT = Path(__file__).resolve().parents[1]
CAPSULE_ROOT = ROOT / "capsule-cinema"


def test_capsule_submodule_is_pinned_and_licensed():
    status = capsule_upstream.status()
    if not status["available"]:
        pytest.skip("capsule-cinema submodule is not initialized")
    assert status["commit"] == capsule_upstream.PINNED_COMMIT
    assert status["pin_matches"] is True
    assert status["license"] == "Apache-2.0"
    assert status["license_ok"] is True


def test_capsule_packages_are_discovered_from_upstream():
    capsules = capsule_upstream.list_capsules()
    if not (CAPSULE_ROOT / "capsules").is_dir():
        pytest.skip("capsule-cinema submodule is not initialized")
    assert capsules
    names = {item["name"] for item in capsules}
    assert "art_motion" in names
    for item in capsules:
        assert Path(item["path"]).is_dir()


def test_capsule_validator_is_called_and_reports_upstream_verdict():
    target = CAPSULE_ROOT / "capsules" / "art_motion.capsule"
    if not target.is_dir():
        pytest.skip("capsule-cinema submodule is not initialized")
    result = capsule_upstream.validate_capsule(target)
    assert result["validator"].endswith("capsule_package_validate.py")
    assert result["upstream_exit_code"] in (0, 1)
    assert isinstance(result["errors"], list)
    assert isinstance(result["warnings"], list)
    if not result["ok"]:
        # The upstream validator currently exits 1 on its Windows path bug.
        assert result["errors"]
        assert result.get("note")
