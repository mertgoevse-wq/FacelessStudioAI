"""Tests for the Windows packaging scripts, without running PyInstaller."""

from __future__ import annotations

from pathlib import Path

import build_windows
import version

PACKAGING = Path(build_windows.__file__).resolve().parents[1] / "packaging" / "windows"


def test_build_version_is_central():
    assert build_windows.VERSION == version.VERSION
    assert build_windows.CODENAME == version.CODENAME


def test_installer_is_a_real_env_aware_script():
    script = build_windows.installer_script()

    assert script == (PACKAGING / "install.cmd").read_text(encoding="utf-8")
    assert "FACELESS_INSTALL_DIR" in script
    assert "FACELESS_REGISTRY_KEY" in script
    assert "FACELESS_START_MENU_DIR" in script
    assert "FACELESS_SILENT" in script
    assert "install.ps1" in script
    assert "if not \"%FACELESS_SILENT%\"==\"1\" pause" in script


def test_installer_writes_an_honest_uninstall_entry():
    script = (PACKAGING / "install.ps1").read_text(encoding="utf-8")

    assert "UninstallString" in script
    assert "QuietUninstallString" in script
    assert "uninstall.cmd" in script
    assert "DisplayVersion" in script
    assert "$version" in script
    assert "NoModify" in script
    assert "NoRepair" in script
    assert "licenses" in script
    assert "SBOM.json" in script


def test_uninstaller_removes_key_shortcut_and_directory():
    script = (PACKAGING / "uninstall.ps1").read_text(encoding="utf-8")

    assert "Remove-Item -Path $registryKey" in script
    assert "Faceless Studio AI.lnk" in script
    assert "Remove-Item -LiteralPath $installDir" in script
    assert "refusing to guess what to delete" in script


def test_uninstaller_runs_from_a_detached_temp_copy():
    script = (PACKAGING / "uninstall.cmd").read_text(encoding="utf-8")
    ps1 = (PACKAGING / "uninstall.ps1").read_text(encoding="utf-8")

    assert "%TEMP%\\faceless_uninstall_" in script
    assert "copy /Y" in script
    assert 'start "" /b cmd.exe /c' in script
    assert "FACELESS_INSTALL_DIR" in script
    assert "FACELESS_UNINSTALL_TMPDIR" in script
    assert "FACELESS_UNINSTALL_SCRIPT" in script
    assert "Start-Process -FilePath 'cmd.exe'" in ps1
    assert "rmdir /s /q" in ps1


def test_zip_does_not_shell_out_to_absolute_7zip():
    source = Path(build_windows.__file__).read_text(encoding="utf-8")
    body = source.split("def build_zip", 1)[1].split("def installer_script", 1)[0]

    assert "zipfile" in body
    assert "SEVEN_ZIP" not in body
    assert "RELEASE_DOCS" in body


def test_media_safe_staging_never_copies_video_or_audio(tmp_path):
    source = tmp_path / "source"
    target = tmp_path / "target"
    source.mkdir()
    (source / "manifest.json").write_text("{}", encoding="utf-8")
    (source / "preview.png").write_bytes(b"png")
    (source / "plate.mp4").write_bytes(b"video")
    (source / "room.wav").write_bytes(b"audio")
    (source / ".cache").mkdir()
    (source / ".cache" / "ignored.json").write_text("{}", encoding="utf-8")

    build_windows._copy_media_safe_tree(source, target)

    assert (target / "manifest.json").is_file()
    assert (target / "preview.png").is_file()
    assert not (target / "plate.mp4").exists()
    assert not (target / "room.wav").exists()
    assert not (target / ".cache" / "ignored.json").exists()
