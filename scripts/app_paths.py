"""Pfadauflösung für Entwicklung und gefrorene Windows-Builds.

Ressourcen (web/, artifacts/) liegen im PyInstaller-Bundle, veränderliche
Daten (SQLite, Renders) im Benutzerprofil.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def resource_root() -> Path:
    override = os.environ.get("FACELESS_RESOURCE_DIR")
    if override:
        return Path(override)
    if is_frozen():
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).resolve().parents[1]


def data_root() -> Path:
    override = os.environ.get("FACELESS_DATA_DIR")
    if override:
        return Path(override)
    if is_frozen():
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
        return base / "FacelessStudioAI"
    return resource_root() / "data"


def ensure_data_dir() -> Path:
    root = data_root()
    root.mkdir(parents=True, exist_ok=True)
    return root
