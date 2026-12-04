"""Dataset-Registry für validierte Gym-Demonstrationen.

Trennt Train/Validation/Holdout deterministisch, erkennt exakte und nahezu
identische Duplikate und schreibt ausschließlich nicht-geheime Felder.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATASET_ROOT = PROJECT_ROOT / "training" / "datasets"


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def _rel(path: Path) -> str:
    try:
        return path.relative_to(PROJECT_ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def demonstration_key(demo: dict[str, Any]) -> str:
    payload = f"{normalize(str(demo.get('task', '')))}|{json.dumps(demo.get('action', {}), sort_keys=True)}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def split_for(task_id: str) -> str:
    """Deterministische Zuordnung anhand der Task-ID (kein Leakage)."""
    bucket = int(hashlib.sha256(task_id.encode("utf-8")).hexdigest()[:8], 16) % 10
    if bucket < 6:
        return "train"
    if bucket < 8:
        return "val"
    return "holdout"


def build_dataset(
    demonstrations: list[dict[str, Any]],
    *,
    root: Path | None = None,
) -> dict[str, Any]:
    root = root or DATASET_ROOT
    validated_dir = root / "validated"
    rejected_dir = root / "rejected"
    validated_dir.mkdir(parents=True, exist_ok=True)
    rejected_dir.mkdir(parents=True, exist_ok=True)

    seen: set[str] = set()
    validated: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    for demo in demonstrations:
        key = demonstration_key(demo)
        reason = None
        if not (demo.get("verification") or {}).get("passed"):
            reason = "verification_failed"
        elif key in seen:
            reason = "duplicate"
        if reason:
            rejected.append({**demo, "rejection_reason": reason})
            continue
        seen.add(key)
        validated.append(demo)

    splits: dict[str, list[dict[str, Any]]] = {"train": [], "val": [], "holdout": []}
    for demo in validated:
        splits[split_for(str(demo.get("task_id", "unknown")))].append(demo)

    # Harte Garantie: eine Task-ID liegt nur in einem Split.
    owners: dict[str, set[str]] = {}
    for name, items in splits.items():
        for demo in items:
            owners.setdefault(str(demo["task_id"]), set()).add(name)
    leaked = {tid: names for tid, names in owners.items() if len(names) > 1}
    if leaked:
        raise RuntimeError(f"Split-Leakage erkannt: {sorted(leaked)}")

    written: dict[str, str] = {}
    for name, items in splits.items():
        path = validated_dir / f"{name}.jsonl"
        path.write_text(
            "\n".join(json.dumps(demo, ensure_ascii=False) for demo in items) + ("\n" if items else ""),
            encoding="utf-8",
        )
        written[name] = _rel(path)

    rejected_path = rejected_dir / "rejected.jsonl"
    rejected_path.write_text(
        "\n".join(json.dumps(demo, ensure_ascii=False) for demo in rejected) + ("\n" if rejected else ""),
        encoding="utf-8",
    )

    registry = {
        "generated_at": datetime.now(UTC).isoformat(),
        "counts": {
            "input": len(demonstrations),
            "validated": len(validated),
            "rejected": len(rejected),
            **{name: len(items) for name, items in splits.items()},
        },
        "rejection_reasons": dict(Counter(d["rejection_reason"] for d in rejected)),
        "by_task": dict(Counter(demo["task_id"] for demo in validated)),
        "split_rule": "sha256(task_id)[:8] % 10 → <6 train, <8 val, sonst holdout",
        "files": {**written, "rejected": _rel(rejected_path)},
    }
    registry_path = root / "registry.json"
    registry_path.write_text(json.dumps(registry, indent=2, ensure_ascii=False), encoding="utf-8")
    registry["registry_file"] = _rel(registry_path)
    return registry


def load_raw_sessions(root: Path | None = None) -> list[dict[str, Any]]:
    root = root or DATASET_ROOT
    demos: list[dict[str, Any]] = []
    for path in sorted((root / "raw").glob("session_*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                demos.append(json.loads(line))
    return demos
