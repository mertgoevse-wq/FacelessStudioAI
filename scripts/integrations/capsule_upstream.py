"""Adapter für das gepinnte Upstream-Projekt Capsule Cinema.

Capsule Cinema ist eine Agenten-/Skill-Sammlung mit eigenen Python-Skripten,
kein importierbares Paket. Der Adapter ruft deshalb ausschließlich die
dokumentierten Upstream-Skripte als Subprozess auf und verändert den
Upstream-Code nicht. Fehlt das Submodule, meldet der Status das ehrlich.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

from integrations.pins import CAPSULE_COMMIT, CAPSULE_URL

PROJECT_ROOT = Path(__file__).resolve().parents[2]
UPSTREAM_URL = CAPSULE_URL
PINNED_COMMIT = CAPSULE_COMMIT
EXPECTED_LICENSE = "Apache-2.0"


def upstream_root() -> Path:
    configured = os.environ.get("FACELESS_CAPSULE_ROOT")
    return Path(configured).expanduser().resolve() if configured else PROJECT_ROOT / "capsule-cinema"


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
    available = root.is_dir() and (root / "scripts" / "capsule_package_validate.py").is_file()
    return {
        "name": "capsule-cinema",
        "url": UPSTREAM_URL,
        "pinned_commit": PINNED_COMMIT,
        "commit": current,
        "pin_matches": current == PINNED_COMMIT,
        "license": license_name(),
        "license_expected": EXPECTED_LICENSE,
        "license_ok": license_name() == EXPECTED_LICENSE,
        "path": str(root),
        "available": available,
        "validator_available": (root / "scripts" / "capsule_package_validate.py").is_file(),
        "note": (
            "Gepinntes Git-Submodule. Validierung über das Upstream-Skript; "
            "kein Kopieren oder Verändern von Capsule-Code."
            if available
            else "Submodule nicht initialisiert. `git submodule update --init capsule-cinema` ausführen."
        ),
    }


def list_capsules() -> list[dict[str, Any]]:
    root = upstream_root() / "capsules"
    if not root.is_dir():
        return []
    return [
        {"name": item.name.removesuffix(".capsule"), "path": str(item)}
        for item in sorted(root.glob("*.capsule"))
        if item.is_dir()
    ]


def validate_capsule(capsule: str | Path, timeout: int = 120) -> dict[str, Any]:
    """Run capsule-cinema's own package validator and return its JSON verdict."""
    root = upstream_root()
    script = root / "scripts" / "capsule_package_validate.py"
    if not script.is_file():
        raise FileNotFoundError("Capsule-Cinema-Submodule oder Validator fehlt.")
    target = Path(capsule).expanduser().resolve()
    if not target.is_dir():
        raise FileNotFoundError(f"Capsule-Verzeichnis fehlt: {target}")
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join(
        [str(root / "lib"), env.get("PYTHONPATH", "")]
    ).strip(os.pathsep)
    env["PYTHONIOENCODING"] = "utf-8"
    shim = Path(__file__).with_name("capsule_validate_shim.py")
    use_shim = os.name == "nt" and shim.is_file()
    command = (
        [sys.executable, str(shim), "--root", str(root), "--json", str(target)]
        if use_shim
        else [sys.executable, str(script), "--json", str(target)]
    )
    completed = subprocess.run(
        command,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        env=env,
        check=False,
    )
    raw = (completed.stdout or "").strip()
    payload: dict[str, Any]
    try:
        payload = json.loads(raw) if raw else {}
    except json.JSONDecodeError:
        payload = {}
    ok = bool(payload.get("ok")) if payload else False
    result = {
        "ok": ok and completed.returncode == 0,
        "upstream_exit_code": completed.returncode,
        "errors": payload.get("errors", []),
        "warnings": payload.get("warnings", []),
        "capsule": str(target),
        "validator": "capsule-cinema/scripts/capsule_package_validate.py",
        "path_shim": "windows-read-order" if use_shim else None,
    }
    if completed.returncode != 0 and not result["errors"] and not payload:
        result["errors"] = [((completed.stderr or "").strip().splitlines() or ["Validator fehlgeschlagen"])[-1]]
    if not result["ok"]:
        note = "Upstream-Validator meldet Fehler; das ist ein Upstream-Befund, kein Studio-PASS."
        if os.name == "nt":
            note += (
                " Auf Windows normalisiert der Studio-Shim die read_order-Pfade; "
                "verbleibende Fehler stammen aus dem Upstream-Paket."
            )
        result["note"] = note
    elif payload.get("warnings"):
        result["note"] = (
            "Upstream-Validator besteht ohne Fehler, meldet aber Warnungen; "
            "der strikte Lauf ohne --warnings-ok bleibt NOT PASS."
        )
    return result
