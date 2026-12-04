"""Reproduzierbarer Windows-Build: Portable-EXE, ZIP und Setup-SFX.

Erzeugt ausschließlich lokale, unsignierte Artefakte. Es werden keine
Netzwerkdienste kontaktiert und keine Zertifikate erfunden.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build" / "release"
PACK = BUILD / "pack"
DIST = ROOT / "dist"
RELEASE_DOCS = ROOT / "docs" / "release"
SEVEN_ZIP = Path("C:/Program Files/7-Zip/7z.exe")
SEVEN_SFX = Path("C:/Program Files/7-Zip/7z.sfx")


def run(args: list[str], cwd: Path | None = None) -> None:
    print("[build]", " ".join(args[:4]), "…")
    completed = subprocess.run(args, cwd=cwd or ROOT, text=True, check=False)
    if completed.returncode != 0:
        raise SystemExit(f"Fehlgeschlagen: {args[0]} (Exit {completed.returncode})")


def stage() -> None:
    if PACK.exists():
        shutil.rmtree(PACK)
    PACK.mkdir(parents=True)
    shutil.copytree(ROOT / "web", PACK / "web")
    for name in ("effects", "templates", "rea", "productions"):
        source = ROOT / "artifacts" / name
        if source.exists():
            shutil.copytree(source, PACK / "artifacts" / name)


def build_portable() -> Path:
    DIST.mkdir(parents=True, exist_ok=True)
    run(
        [
            sys.executable,
            "-m",
            "PyInstaller",
            "--noconfirm",
            "--clean",
            "--onefile",
            "--noconsole",
            "--name",
            "FacelessStudioAI-Portable",
            "--distpath",
            str(DIST),
            "--workpath",
            str(BUILD / "pyinstaller"),
            "--specpath",
            str(BUILD),
            "--paths",
            str(ROOT / "scripts"),
            "--add-data",
            f"{PACK / 'web'};web",
            "--add-data",
            f"{PACK / 'artifacts'};artifacts",
            "--collect-submodules",
            "uvicorn",
            "--collect-submodules",
            "fastapi",
            "--collect-submodules",
            "pydantic",
            "--hidden-import",
            "uvicorn.logging",
            "--hidden-import",
            "uvicorn.loops.auto",
            "--hidden-import",
            "uvicorn.protocols.http.auto",
            "--hidden-import",
            "uvicorn.protocols.websockets.auto",
            "--hidden-import",
            "uvicorn.lifespan.on",
            str(ROOT / "desktop_launcher.py"),
        ]
    )
    exe = DIST / "FacelessStudioAI-Portable.exe"
    if not exe.exists():
        raise SystemExit("Portable-EXE wurde nicht erzeugt.")
    return exe


def build_zip(exe: Path) -> Path:
    zip_path = DIST / "FacelessStudioAI-Portable.zip"
    if zip_path.exists():
        zip_path.unlink()
    if SEVEN_ZIP.exists():
        run([str(SEVEN_ZIP), "a", "-tzip", str(zip_path), str(exe), str(RELEASE_DOCS)])
    else:
        import zipfile

        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.write(exe, exe.name)
            for doc in RELEASE_DOCS.glob("*"):
                archive.write(doc, f"docs/{doc.name}")
    return zip_path


def installer_script() -> str:
    return (
        "@echo off\r\n"
        "setlocal\r\n"
        "set TARGET=%LOCALAPPDATA%\\Programs\\FacelessStudioAI\r\n"
        'if not exist "%TARGET%" mkdir "%TARGET%"\r\n'
        'copy /Y "%~dp0FacelessStudioAI.exe" "%TARGET%\\FacelessStudioAI.exe" >nul\r\n'
        "powershell -NoProfile -Command \"$s=(New-Object -ComObject WScript.Shell).CreateShortcut("
        "[Environment]::GetFolderPath('Programs')+'\\Faceless Studio AI.lnk');"
        "$s.TargetPath=$env:LOCALAPPDATA+'\\Programs\\FacelessStudioAI\\FacelessStudioAI.exe';"
        "$s.WorkingDirectory=$env:LOCALAPPDATA+'\\Programs\\FacelessStudioAI';$s.Save()\"\r\n"
        "reg add \"HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\FacelessStudioAI\" "
        "/v DisplayName /d \"Faceless Studio AI\" /f >nul\r\n"
        "reg add \"HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\FacelessStudioAI\" "
        "/v DisplayVersion /d \"2.7.0\" /f >nul\r\n"
        "reg add \"HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\FacelessStudioAI\" "
        "/v Publisher /d \"Faceless Studio AI\" /f >nul\r\n"
        'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\FacelessStudioAI" '
        '/v UninstallString /d "cmd /c del ""%LOCALAPPDATA%\\Programs\\FacelessStudioAI\\FacelessStudioAI.exe"" '
        '& del ""%APPDATA%\\Microsoft\\Windows\\Start Menu\\Programs\\Faceless Studio AI.lnk"" '
        '& rmdir ""%LOCALAPPDATA%\\Programs\\FacelessStudioAI""" /f >nul\r\n'
        "reg add \"HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\FacelessStudioAI\" "
        "/v InstallLocation /d \"%LOCALAPPDATA%\\Programs\\FacelessStudioAI\" /f >nul\r\n"
        "echo.\r\n"
        "echo Faceless Studio AI wurde installiert.\r\n"
        "echo Start ueber das Startmenue: Faceless Studio AI\r\n"
        "pause\r\n"
    )


def build_setup(exe: Path) -> Path:
    if not SEVEN_ZIP.exists() or not SEVEN_SFX.exists():
        raise SystemExit("7-Zip SFX nicht verfügbar – Setup.exe kann nicht gebaut werden.")
    payload = BUILD / "setup"
    if payload.exists():
        shutil.rmtree(payload)
    payload.mkdir(parents=True)
    shutil.copy2(exe, payload / "FacelessStudioAI.exe")
    for doc in RELEASE_DOCS.glob("*"):
        shutil.copy2(doc, payload / doc.name)

    install = payload / "install.cmd"
    install.write_text(installer_script(), encoding="utf-8")
    config = payload / "config.txt"
    config.write_text(
        ";!@Install@!UTF-8!\r\n"
        'Title="Faceless Studio AI Setup"\r\n'
        'BeginPrompt="Faceless Studio AI 2.7.0 installieren?"\r\n'
        'RunProgram="install.cmd"\r\n'
        ";!@InstallEnd@!\r\n",
        encoding="utf-8",
    )
    setup = DIST / "FacelessStudioAI-Setup.exe"
    if setup.exists():
        setup.unlink()
    run([str(SEVEN_ZIP), "a", "-sfx" + str(SEVEN_SFX), str(setup), "."], cwd=payload)
    return setup


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_manifest(artifacts: list[Path]) -> None:
    entries = [
        {
            "file": path.name,
            "bytes": path.stat().st_size,
            "sha256": sha256(path),
        }
        for path in artifacts
    ]
    manifest = {
        "product": "Faceless Studio AI",
        "version": "2.7.0",
        "built_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "signing": "unsigned (kein Code-Signing-Zertifikat vorhanden)",
        "python": sys.version.split()[0],
        "pyinstaller": subprocess.run(
            [sys.executable, "-m", "PyInstaller", "--version"], capture_output=True, text=True, check=False
        ).stdout.strip(),
        "artifacts": entries,
    }
    (DIST / "BUILD_MANIFEST.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (DIST / "SHA256SUMS.txt").write_text(
        "\n".join(f"{entry['sha256']}  {entry['file']}" for entry in entries) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def main() -> int:
    if not (ROOT / "desktop_launcher.py").exists():
        raise SystemExit("desktop_launcher.py fehlt.")
    stage()
    portable = build_portable()
    archive = build_zip(portable)
    setup = build_setup(portable)
    write_manifest([portable, archive, setup])
    print(f"[build] Portable: {portable} ({portable.stat().st_size / 1e6:.1f} MB)")
    print(f"[build] ZIP:      {archive} ({archive.stat().st_size / 1e6:.1f} MB)")
    print(f"[build] Setup:    {setup} ({setup.stat().st_size / 1e6:.1f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
