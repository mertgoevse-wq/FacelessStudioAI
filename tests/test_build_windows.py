"""Tests für den Windows-Build ohne tatsächlichen PyInstaller-Lauf."""

from __future__ import annotations

import build_windows


def test_uninstaller_uses_a_real_install_path():
    script = build_windows.installer_script()
    line = next(item for item in script.splitlines() if "UninstallString" in item)

    assert "%TARGET%" not in line
    assert r"%LOCALAPPDATA%\Programs\FacelessStudioAI\FacelessStudioAI.exe" in line
    assert 'rmdir ""%LOCALAPPDATA%\\Programs\\FacelessStudioAI""' in line
    assert "InstallLocation" in script
