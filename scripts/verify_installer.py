"""Verify the Windows setup/uninstall cycle without touching a real install.

The setup is launched with redirected install directory, Start-menu directory
and HKCU uninstall key. The test then reads the registry entry, runs the real
uninstaller, and checks that every artifact is gone.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from version import VERSION

DEFAULT_SETUP = ROOT / "dist" / "FacelessStudioAI-Setup.exe"


def _wait_for(predicate, timeout: float = 60.0, interval: float = 0.5) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if predicate():
            return True
        time.sleep(interval)
    return False


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _registry_parts(provider_path: str) -> tuple[int, str]:
    import winreg

    normalized = provider_path.strip()
    if normalized.upper().startswith("HKCU:\\"):
        return winreg.HKEY_CURRENT_USER, normalized[6:]
    if normalized.upper().startswith("HKCU\\"):
        return winreg.HKEY_CURRENT_USER, normalized[5:]
    raise ValueError(f"Only HKCU test keys are supported: {provider_path}")


def _read_registry(provider_path: str) -> dict[str, Any]:
    import winreg

    root, subkey = _registry_parts(provider_path)
    values: dict[str, Any] = {}
    with winreg.OpenKey(root, subkey, 0, winreg.KEY_READ) as key:
        index = 0
        while True:
            try:
                name, value, _kind = winreg.EnumValue(key, index)
            except OSError:
                break
            values[name] = value
            index += 1
    return values


def _delete_test_tree(provider_path: str) -> None:
    """Remove the unique test key and, when empty, its test-only parent."""
    import winreg

    root, subkey = _registry_parts(provider_path)
    try:
        winreg.DeleteKey(root, subkey)
    except OSError:
        pass
    parent = subkey.rsplit("\\", 1)[0]
    if parent.endswith("FacelessStudioAI-Test"):
        try:
            winreg.DeleteKey(root, parent)
        except OSError:
            pass


def _run(args: list[str], env: dict[str, str], timeout: float) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        args,
        env=env,
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=False,
    )


def verify(setup: Path, work_root: Path | None = None, keep: bool = False) -> dict[str, Any]:
    if os.name != "nt":
        raise SystemExit("verify_installer.py requires Windows.")
    if not setup.is_file():
        raise SystemExit(f"Setup fehlt: {setup}")
    temp_root = Path(work_root).resolve() if work_root else Path(
        tempfile.mkdtemp(prefix="fs_installer_verify_")
    )
    temp_root.mkdir(parents=True, exist_ok=True)
    install_dir = temp_root / "install"
    start_menu = temp_root / "startmenu"
    registry_key = rf"HKCU:\Software\FacelessStudioAI-Test\{uuid.uuid4().hex}"
    env = {
        **os.environ,
        "FACELESS_INSTALL_DIR": str(install_dir),
        "FACELESS_REGISTRY_KEY": registry_key,
        "FACELESS_START_MENU_DIR": str(start_menu),
        "FACELESS_SILENT": "1",
    }
    checks: dict[str, bool] = {}
    process_output = ""
    try:
        # Windows installer detection triggers UAC on names containing
        # "setup"/"install". Run the identical bundle under a neutral name so
        # the isolated cycle never needs elevation.
        launch_copy = temp_root / "faceless_bundle.exe"
        shutil.copy2(setup, launch_copy)
        setup_run = _run([str(launch_copy)], env, timeout=240)
        process_output = (setup_run.stdout or "") + (setup_run.stderr or "")
        checks["setup_exit_zero"] = setup_run.returncode == 0
        checks["setup_installed_exe"] = _wait_for(
            lambda: (install_dir / "FacelessStudioAI.exe").is_file(), timeout=60
        )
        exe = install_dir / "FacelessStudioAI.exe"
        checks["exe_nonempty"] = exe.is_file() and exe.stat().st_size > 1_000_000
        checks["uninstaller_installed"] = (install_dir / "uninstall.cmd").is_file()
        checks["licenses_installed"] = (
            (install_dir / "licenses").is_dir()
            and any((install_dir / "licenses").rglob("LICENSE*"))
        )
        checks["sbom_installed"] = (install_dir / "SBOM.json").is_file()
        checks["version_file"] = (
            (install_dir / "version.txt").is_file()
            and (install_dir / "version.txt").read_text(encoding="utf-8").strip() == VERSION
        )
        checks["shortcut_created"] = (start_menu / "Faceless Studio AI.lnk").is_file()

        registry: dict[str, Any] = {}
        try:
            registry = _read_registry(registry_key)
        except OSError as error:
            process_output += f"\nregistry read failed: {error}"
        checks["registry_display_name"] = registry.get("DisplayName") == "Faceless Studio AI"
        checks["registry_version"] = registry.get("DisplayVersion") == VERSION
        checks["registry_install_location"] = (
            str(registry.get("InstallLocation", "")).casefold()
            == str(install_dir).casefold()
        )
        checks["registry_uninstall_string"] = "uninstall.cmd" in str(
            registry.get("UninstallString", "")
        )

        if checks["uninstaller_installed"]:
            uninstall_run = _run(
                ["cmd.exe", "/c", str(install_dir / "uninstall.cmd")],
                env,
                timeout=120,
            )
            process_output += (uninstall_run.stdout or "") + (uninstall_run.stderr or "")
            checks["uninstall_exit_zero"] = uninstall_run.returncode == 0

        checks["install_dir_removed"] = _wait_for(
            lambda: not install_dir.exists(), timeout=30
        )
        checks["shortcut_removed"] = _wait_for(
            lambda: not (start_menu / "Faceless Studio AI.lnk").exists(), timeout=30
        )

        def registry_gone() -> bool:
            try:
                _read_registry(registry_key)
                return False
            except OSError:
                return True

        checks["registry_removed"] = _wait_for(registry_gone, timeout=30)
    finally:
        _delete_test_tree(registry_key)
        if not keep:
            shutil.rmtree(temp_root, ignore_errors=True)

    result = {
        "ok": all(checks.values()),
        "setup": str(setup),
        "setup_sha256": _sha256(setup),
        "version": VERSION,
        "isolated_install_dir": str(install_dir),
        "isolated_registry_key": registry_key,
        "checks": checks,
        "output_tail": process_output.strip().splitlines()[-12:],
    }
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Isolierter Setup-/Uninstaller-Zyklus")
    parser.add_argument("--setup", default=str(DEFAULT_SETUP))
    parser.add_argument("--work-dir", default=None)
    parser.add_argument("--keep", action="store_true")
    args = parser.parse_args(argv)
    result = verify(Path(args.setup).resolve(), Path(args.work_dir) if args.work_dir else None, args.keep)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
