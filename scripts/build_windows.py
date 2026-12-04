"""Reproduzierbarer Windows-Build: Portable-EXE, ZIP und Setup-SFX.

Erzeugt ausschließlich lokale, unsignierte Artefakte. Es werden keine
Netzwerkdienste kontaktiert und keine Zertifikate erfunden.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from functools import lru_cache
from importlib import metadata
from pathlib import Path

from packaging.requirements import InvalidRequirement, Requirement
from packaging.utils import canonicalize_name

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from integrations.pins import UPSTREAM_PINS

BUILD = ROOT / "build" / "release"
PACK = BUILD / "pack"
DIST = ROOT / "dist"
RELEASE_DOCS = ROOT / "docs" / "release"
SEVEN_ZIP = Path("C:/Program Files/7-Zip/7z.exe")
SEVEN_SFX = Path("C:/Program Files/7-Zip/7z.sfx")
VERSION = "2.7.0"
BUILD_ONLY_DISTS = {
    "pyinstaller",
    "pyinstaller-hooks-contrib",
    "setuptools",
    "pip",
    "wheel",
    "altgraph",
    "pefile",
    "pywin32-ctypes",
    "pytest",
    "ruff",
}


def run(args: list[str], cwd: Path | None = None, env: dict[str, str] | None = None) -> None:
    print("[build]", " ".join(args[:4]), "…")
    completed = subprocess.run(args, cwd=cwd or ROOT, text=True, check=False, env=env)
    if completed.returncode != 0:
        raise SystemExit(f"Fehlgeschlagen: {args[0]} (Exit {completed.returncode})")


def preflight() -> None:
    """Fail before a long build when the documented toolchain is incomplete."""
    problems: list[str] = []
    if not (ROOT / "desktop_launcher.py").is_file():
        problems.append("desktop_launcher.py fehlt")
    if not shutil.which("ffmpeg"):
        problems.append("ffmpeg nicht im PATH (für die Galerie-Regeneration erforderlich)")
    if not shutil.which("ffprobe"):
        problems.append("ffprobe nicht im PATH")
    if not SEVEN_ZIP.is_file() or not SEVEN_SFX.is_file():
        problems.append("7-Zip inkl. 7z.sfx fehlt (Setup-Build)")
    probe = subprocess.run(
        [sys.executable, "-m", "PyInstaller", "--version"],
        capture_output=True,
        text=True,
        check=False,
    )
    if probe.returncode != 0:
        problems.append("PyInstaller fehlt in der Build-Python-Umgebung")
    if problems:
        raise SystemExit("Build-Preflight fehlgeschlagen:\n- " + "\n- ".join(problems))


def _missing_media(manifest: Path, key: str) -> bool:
    if not manifest.is_file():
        return True
    try:
        data = json.loads(manifest.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return True
    entries = data.get(key)
    if not isinstance(entries, list) or not entries:
        return True
    root = manifest.parent
    for entry in entries:
        if not isinstance(entry, dict):
            return True
        preview = entry.get("preview")
        if preview and not (root / str(preview)).is_file():
            return True
    return False


def ensure_gallery_assets() -> None:
    """Regenerate ignored, deterministic previews for a fresh checkout."""
    env = {
        **os.environ,
        "PYTHONPATH": str(ROOT / "scripts") + os.pathsep + str(ROOT),
        "PYTHONIOENCODING": "utf-8",
    }
    if _missing_media(ROOT / "artifacts" / "effects" / "effects.json", "effects"):
        print("[build] Effekt-Vorschauen fehlen oder sind unvollständig; regeneriere sie.")
        run([sys.executable, str(ROOT / "scripts" / "effects" / "renderer.py")], env=env)
    if _missing_media(ROOT / "artifacts" / "templates" / "templates.json", "templates"):
        print("[build] Template-Vorschauen fehlen oder sind unvollständig; regeneriere sie.")
        run([sys.executable, str(ROOT / "scripts" / "templates" / "renderer.py")], env=env)


def _runtime_roots() -> list[str]:
    roots: list[str] = []
    for raw in (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        roots.append(Requirement(line).name)
    return roots


@lru_cache(maxsize=1)
def runtime_distributions() -> tuple[metadata.Distribution, ...]:
    """Resolve the runtime dependency closure, excluding build/test tooling."""
    pending = _runtime_roots()
    seen: set[str] = set()
    found: list[metadata.Distribution] = []
    while pending:
        name = pending.pop(0)
        try:
            dist = metadata.distribution(name)
        except metadata.PackageNotFoundError:
            continue
        key = canonicalize_name(dist.metadata["Name"])
        if key in seen or key in BUILD_ONLY_DISTS:
            continue
        seen.add(key)
        found.append(dist)
        for raw in dist.requires or []:
            try:
                requirement = Requirement(raw)
            except InvalidRequirement:
                continue
            if requirement.marker is not None and not requirement.marker.evaluate({"extra": ""}):
                continue
            pending.append(requirement.name)
    return tuple(sorted(found, key=lambda dist: canonicalize_name(dist.metadata["Name"])))


def _license_files(dist: metadata.Distribution) -> list[Path]:
    files: list[Path] = []
    for entry in dist.files or []:
        path = Path(str(entry))
        name = path.name.upper()
        if not name.startswith(("LICENSE", "LICENCE", "COPYING", "NOTICE", "COPYRIGHT")):
            continue
        source = Path(dist.locate_file(entry))
        if source.is_file():
            files.append(source)
    return files


def _copy_runtime_licenses(destination: Path) -> dict[str, list[str]]:
    destination.mkdir(parents=True, exist_ok=True)
    copied: dict[str, list[str]] = {}
    for dist in runtime_distributions():
        package = canonicalize_name(dist.metadata["Name"])
        for source in _license_files(dist):
            target_dir = destination / package
            target_dir.mkdir(parents=True, exist_ok=True)
            target = target_dir / source.name
            index = 1
            while target.exists():
                target = target_dir / f"{source.stem}-{index}{source.suffix}"
                index += 1
            shutil.copy2(source, target)
            copied.setdefault(package, []).append(target.relative_to(destination).as_posix())
    return copied


def _license_map(destination: Path) -> dict[str, list[str]]:
    mapped: dict[str, list[str]] = {}
    if not destination.exists():
        return mapped
    for package_dir in destination.iterdir():
        if package_dir.is_dir():
            mapped[package_dir.name] = sorted(
                path.relative_to(destination).as_posix()
                for path in package_dir.iterdir()
                if path.is_file()
            )
    return mapped


def _tracked_files(relative: str) -> list[Path] | None:
    """Return tracked files, or None for a git archive without metadata."""
    if not (ROOT / ".git").exists():
        return None
    completed = subprocess.run(
        ["git", "-C", str(ROOT), "ls-files", "-z", "--", relative],
        capture_output=True,
        text=False,
        check=False,
    )
    if completed.returncode != 0:
        return None
    names = [name for name in completed.stdout.decode("utf-8").split("\0") if name]
    return [ROOT / name for name in names]


def _copy_tracked_tree(relative: str) -> None:
    """Copy only committed files; a project build must not stage ignored media."""
    source = ROOT / relative
    target = PACK / relative
    tracked = _tracked_files(relative)
    if tracked is None:
        if source.exists():
            shutil.copytree(source, target)
        return
    for path in tracked:
        if not path.is_file():
            continue
        destination = PACK / path.relative_to(ROOT)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, destination)


def _copy_gallery(name: str) -> None:
    """Stage only manifests and generated public previews, not local source plates."""
    source = ROOT / "artifacts" / name
    target = PACK / "artifacts" / name
    if not source.exists():
        return
    target.mkdir(parents=True, exist_ok=True)
    for pattern in ("*.json", "*.png", "*.jpg", "*.jpeg", "*.md"):
        for path in source.glob(pattern):
            if path.is_file():
                shutil.copy2(path, target / path.name)
    previews = source / "previews"
    if previews.is_dir():
        shutil.copytree(previews, target / "previews")


def stage() -> None:
    if PACK.exists():
        shutil.rmtree(PACK)
    PACK.mkdir(parents=True)
    shutil.copytree(ROOT / "web", PACK / "web")
    (PACK / "artifacts").mkdir(parents=True)
    for name in ("effects", "templates"):
        _copy_gallery(name)
    for name in ("rea", "productions"):
        _copy_tracked_tree(f"artifacts/{name}")
    if os.environ.get("FACELESS_INCLUDE_PRODUCTION_MEDIA") == "1":
        source = ROOT / "artifacts" / "productions"
        if source.exists():
            shutil.copytree(source, PACK / "artifacts" / "productions", dirs_exist_ok=True)
    champion_dir = ROOT / "training" / "models"
    if champion_dir.exists():
        shutil.copytree(champion_dir, PACK / "training" / "models")
    licenses = PACK / "licenses"
    licenses.mkdir(parents=True, exist_ok=True)
    for name, source in (("rea-video-LICENSE.txt", ROOT / "rea-video" / "LICENSE"),
                         ("capsule-cinema-LICENSE.txt", ROOT / "capsule-cinema" / "LICENSE")):
        if source.is_file():
            shutil.copy2(source, licenses / name)
    _copy_runtime_licenses(licenses)
    (licenses / "README.txt").write_text(
        "Full third-party license texts copied from the installed runtime distributions.\n"
        "The dependency inventory is in SBOM.json and THIRD_PARTY_LICENSES.md.\n",
        encoding="utf-8",
        newline="\n",
    )


def build_portable() -> Path:
    DIST.mkdir(parents=True, exist_ok=True)
    args = [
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
    ]
    for folder in ("web", "artifacts", "training", "licenses"):
        source = PACK / folder
        if source.exists():
            args += ["--add-data", f"{source};{folder}"]
    args += [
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
        "--collect-submodules",
        "videomd",
        str(ROOT / "desktop_launcher.py"),
    ]
    run(args)
    exe = DIST / "FacelessStudioAI-Portable.exe"
    if not exe.exists():
        raise SystemExit("Portable-EXE wurde nicht erzeugt.")
    return exe


def build_zip(exe: Path, extras: list[Path] | None = None) -> Path:
    zip_path = DIST / "FacelessStudioAI-Portable.zip"
    if zip_path.exists():
        zip_path.unlink()
    extra_paths = [path for path in (extras or []) if path.exists()]
    if SEVEN_ZIP.exists():
        run(
            [
                str(SEVEN_ZIP),
                "a",
                "-tzip",
                str(zip_path),
                str(exe),
                str(RELEASE_DOCS),
                *[str(path) for path in extra_paths],
            ]
        )
    else:
        import zipfile

        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.write(exe, exe.name)
            for doc in RELEASE_DOCS.glob("*"):
                archive.write(doc, f"docs/{doc.name}")
            for path in extra_paths:
                if path.is_dir():
                    for child in path.rglob("*"):
                        if child.is_file():
                            archive.write(child, f"{path.name}/{child.relative_to(path).as_posix()}")
                else:
                    archive.write(path, path.name)
    return zip_path


def installer_script() -> str:
    script = (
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
    return script.replace("DisplayVersion /d \"2.7.0\"", f"DisplayVersion /d \"{VERSION}\"")


def build_setup(exe: Path, extras: list[Path] | None = None) -> Path:
    if not SEVEN_ZIP.exists() or not SEVEN_SFX.exists():
        raise SystemExit("7-Zip SFX nicht verfügbar – Setup.exe kann nicht gebaut werden.")
    payload = BUILD / "setup"
    if payload.exists():
        shutil.rmtree(payload)
    payload.mkdir(parents=True)
    shutil.copy2(exe, payload / "FacelessStudioAI.exe")
    for doc in RELEASE_DOCS.glob("*"):
        shutil.copy2(doc, payload / doc.name)
    for extra in extras or []:
        if extra.is_dir():
            shutil.copytree(extra, payload / extra.name)
        elif extra.is_file():
            shutil.copy2(extra, payload / extra.name)

    install = payload / "install.cmd"
    install.write_text(installer_script(), encoding="utf-8")
    config = payload / "config.txt"
    config.write_text(
        ";!@Install@!UTF-8!\r\n"
        'Title="Faceless Studio AI Setup"\r\n'
        f'BeginPrompt="Faceless Studio AI {VERSION} installieren?"\r\n'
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
        "version": VERSION,
        "built_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "signing": "unsigned (kein Code-Signing-Zertifikat vorhanden)",
        "python": sys.version.split()[0],
        "pyinstaller": subprocess.run(
            [sys.executable, "-m", "PyInstaller", "--version"], capture_output=True, text=True, check=False
        ).stdout.strip(),
        "source": _source_state(),
        "upstream_pins": UPSTREAM_PINS,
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


def _source_state() -> dict[str, object]:
    if not (ROOT / ".git").exists():
        # A git archive has no .git; do not walk up into an unrelated parent
        # repository (e.g. a user's home directory repo).
        return {
            "commit": os.environ.get("FACELESS_SOURCE_COMMIT") or None,
            "dirty": None,
            "note": "Kein .git im Build-Root; optional FACELESS_SOURCE_COMMIT gesetzt.",
        }
    top = subprocess.run(
        ["git", "-C", str(ROOT), "rev-parse", "--show-toplevel"],
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip()
    if not top or Path(top).resolve() != ROOT.resolve():
        return {
            "commit": os.environ.get("FACELESS_SOURCE_COMMIT") or None,
            "dirty": None,
            "note": "Build-Root ist kein eigenständiges Git-Repository.",
        }
    commit = subprocess.run(
        ["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True, check=False
    ).stdout.strip()
    dirty = subprocess.run(
        ["git", "-C", str(ROOT), "status", "--porcelain"], capture_output=True, text=True, check=False
    ).stdout.strip()
    return {"commit": commit or None, "dirty": bool(dirty)}


def write_sbom(license_files: dict[str, list[str]]) -> None:
    """Write a runtime-only dependency inventory next to the release artifacts."""
    packages = []
    for dist in runtime_distributions():
        package = canonicalize_name(dist.metadata["Name"])
        license_name = (
            dist.metadata.get("License-Expression")
            or dist.metadata.get("License")
            or "see license files"
        )
        if package == "pypiwin32":
            license_name = "wrapper for pywin32; see pywin32 (PSF)"
        elif str(license_name).strip().upper() in {"", "UNKNOWN", "NONE"}:
            license_name = "see package metadata / license files"
        packages.append(
            {
                "name": dist.metadata["Name"],
                "version": dist.version,
                "license": license_name,
                "license_files": sorted(license_files.get(package, [])),
            }
        )
    sbom = {
        "format": "runtime dependency inventory (not a signed attestation)",
        "product": "Faceless Studio AI",
        "version": VERSION,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "python": sys.version.split()[0],
        "inventory_scope": "runtime dependency closure resolved from requirements.txt",
        "packages": packages,
        "upstream_pins": UPSTREAM_PINS,
    }
    (DIST / "SBOM.json").write_text(json.dumps(sbom, indent=2, ensure_ascii=False), encoding="utf-8")
    notices = [
        "# Third-party notices",
        "",
        "Faceless Studio AI runtime dependencies and pinned upstream components:",
        "",
    ]
    for package in packages:
        notices.append(
            f"- {package['name']} {package['version']} — {package['license']} — "
            f"license files: {', '.join(package['license_files']) or 'not shipped by wheel'}"
        )
    notices += [f"- {name}: {value}" for name, value in UPSTREAM_PINS.items()]
    notices += [
        "",
        "Full runtime license texts are in `licenses/`; upstream rea-video/capsule-cinema",
        "licenses are included when their source checkouts are present. videomd is bundled",
        "and its Apache-2.0 license is copied from the installed distribution.",
        "FFmpeg/FFprobe are not bundled; the launcher requires a separately installed FFmpeg.",
        "",
    ]
    (DIST / "THIRD_PARTY_LICENSES.md").write_text("\n".join(notices), encoding="utf-8", newline="\n")


def main() -> int:
    preflight()
    ensure_gallery_assets()
    stage()
    portable = build_portable()
    license_copy = DIST / "licenses"
    if license_copy.exists():
        shutil.rmtree(license_copy)
    shutil.copytree(PACK / "licenses", license_copy)
    write_sbom(_license_map(license_copy))
    extras = [DIST / "SBOM.json", DIST / "THIRD_PARTY_LICENSES.md", license_copy]
    archive = build_zip(portable, extras)
    setup = build_setup(portable, extras)
    write_manifest([portable, archive, setup])
    print(f"[build] Portable: {portable} ({portable.stat().st_size / 1e6:.1f} MB)")
    print(f"[build] ZIP:      {archive} ({archive.stat().st_size / 1e6:.1f} MB)")
    print(f"[build] Setup:    {setup} ({setup.stat().st_size / 1e6:.1f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
