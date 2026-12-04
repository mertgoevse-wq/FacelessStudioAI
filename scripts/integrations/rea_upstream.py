"""Adapter für das gepinnte Upstream-Projekt rea-video.

Der Adapter importiert keine fremde Analyse-Logik nach. Er prüft den lokalen
Submodule-Checkout, liest echte VIDEO.md-Pakete mit ``videomd`` und stellt den
Status für die Runtime bereit. Fehlt das Submodule, bleibt das Studio
startfähig und meldet die Integration ausdrücklich als nicht verfügbar.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
UPSTREAM_URL = "https://github.com/JuneYaooo/rea-video"
PINNED_COMMIT = "601e82b76234690de3101fcf8d43d01956cea1e3"
EXPECTED_LICENSE = "Apache-2.0"
VIDEOMD_VERSION = "1.2.0"


def upstream_root() -> Path:
    configured = os.environ.get("FACELESS_REA_ROOT")
    return Path(configured).expanduser().resolve() if configured else PROJECT_ROOT / "rea-video"


def _git(path: Path, *args: str) -> str | None:
    try:
        completed = subprocess.run(
            ["git", "-C", str(path), *args],
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return completed.stdout.strip() if completed.returncode == 0 else None


def commit() -> str | None:
    return _git(upstream_root(), "rev-parse", "HEAD")


def license_name() -> str | None:
    path = upstream_root() / "LICENSE"
    if not path.is_file():
        return None
    text = path.read_text(encoding="utf-8", errors="replace")[:4000]
    if "Apache License" in text and "Version 2.0" in text:
        return "Apache-2.0"
    return "unknown"


def status() -> dict[str, Any]:
    root = upstream_root()
    current = commit()
    available = root.is_dir() and (root / "rea_video").is_dir()
    return {
        "name": "rea-video",
        "url": UPSTREAM_URL,
        "pinned_commit": PINNED_COMMIT,
        "commit": current,
        "pin_matches": current == PINNED_COMMIT,
        "license": license_name(),
        "license_expected": EXPECTED_LICENSE,
        "license_ok": license_name() == EXPECTED_LICENSE,
        "path": str(root),
        "available": available,
        "videomd_version": VIDEOMD_VERSION,
        "note": (
            "Gepinntes Git-Submodule. Analyse bleibt Upstream-CLI; das Studio "
            "liest und validiert deren VIDEO.md-Pakete."
            if available
            else "Submodule nicht initialisiert. `git submodule update --init rea-video` ausführen."
        ),
    }


def _safe_package(root: str | Path) -> Path:
    package = Path(root).expanduser().resolve()
    if not package.is_dir():
        raise FileNotFoundError(f"VIDEO.md-Paketverzeichnis fehlt: {package}")
    if not (package / "VIDEO.md").is_file():
        raise FileNotFoundError(f"VIDEO.md fehlt in {package}")
    return package


def validate_video_md(package: str | Path) -> dict[str, Any]:
    """Validate a real VIDEO.md package with the upstream ``videomd`` reader."""
    try:
        import videomd
    except ImportError as exc:  # pragma: no cover - installation guard
        raise RuntimeError("videomd ist nicht installiert (requirements.txt).") from exc

    root = _safe_package(package)
    errors = videomd.check(root)
    card, _body = videomd.read_file(root / "VIDEO.md")
    return {
        "ok": not errors,
        "errors": errors,
        "package": str(root),
        "validator": {"name": "videomd", "version": getattr(videomd, "VERSION", "1")},
        "card": card,
    }


def read_video_md(package: str | Path) -> dict[str, Any]:
    """Read card, timeline and shots through the upstream reader."""
    try:
        import videomd
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("videomd ist nicht installiert (requirements.txt).") from exc

    root = _safe_package(package)
    card, body = videomd.read_file(root / "VIDEO.md")
    timeline_path = root / "video" / "timeline.md"
    timeline = []
    if timeline_path.is_file():
        _fm, timeline_body = videomd.read_file(timeline_path)
        timeline = videomd.block(timeline_body, videomd.TIMELINE_BLOCK) or []
    return {
        "card": card,
        "body": body,
        "timeline": timeline,
        "errors": videomd.check(root),
    }


def load_analysis(path: str | Path) -> dict[str, Any]:
    """Load a native analysis JSON (used by the VIDEO.md exporter)."""
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or "shots" not in payload:
        raise ValueError("Analyse-JSON enthält keine Shots.")
    return payload
