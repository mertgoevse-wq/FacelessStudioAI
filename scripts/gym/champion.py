"""Champion-Challenger-Evaluation mit expliziten Akzeptanzkriterien.

Der Champion ist eine reine Konfiguration (Strategie + Messwerte), kein
Modellgewicht. Änderungen an ausführbarem Code sind ausdrücklich nicht Teil
dieses Mechanismus.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
MODEL_ROOT = PROJECT_ROOT / "training" / "models"
MIN_SUCCESS_DELTA = 0.05
MAX_ATTEMPT_REGRESSION = 0.5

DEFAULT_CHAMPION: dict[str, Any] = {
    "version": 0,
    "strategy": "direct",
    "metrics": {"success_rate": 0.0, "average_attempts": 0.0, "by_family": {}},
    "source": "baseline",
    "created_at": "2026-12-04T00:00:00+00:00",
}


def load_champion(root: Path | None = None) -> dict[str, Any]:
    root = root or MODEL_ROOT
    path = root / "champion.json"
    if not path.exists():
        return dict(DEFAULT_CHAMPION)
    return json.loads(path.read_text(encoding="utf-8"))


def decide(
    champion_metrics: dict[str, Any],
    challenger_metrics: dict[str, Any],
    *,
    min_delta: float = MIN_SUCCESS_DELTA,
) -> dict[str, Any]:
    reasons: list[str] = []
    champion_rate = float(champion_metrics.get("success_rate", 0.0))
    challenger_rate = float(challenger_metrics.get("success_rate", 0.0))
    if challenger_rate < champion_rate + min_delta:
        reasons.append(
            f"Erfolgsrate {challenger_rate:.3f} < {champion_rate:.3f} + {min_delta:.2f}"
        )
    attempts = float(challenger_metrics.get("average_attempts", 0.0))
    baseline_attempts = float(champion_metrics.get("average_attempts", 0.0))
    if baseline_attempts and attempts > baseline_attempts + MAX_ATTEMPT_REGRESSION:
        reasons.append(
            f"Versuche {attempts:.2f} > {baseline_attempts:.2f} + {MAX_ATTEMPT_REGRESSION}"
        )
    champion_families = champion_metrics.get("by_family") or {}
    for family, stats in (challenger_metrics.get("by_family") or {}).items():
        base = champion_families.get(family)
        if not base or not base.get("total"):
            continue
        base_rate = base["success"] / base["total"]
        new_rate = stats["success"] / max(stats["total"], 1)
        if new_rate < base_rate:
            reasons.append(f"Regression in Familie {family}: {new_rate:.2f} < {base_rate:.2f}")
    return {"accepted": not reasons, "reasons": reasons}


def promote(
    strategy: str,
    metrics: dict[str, Any],
    *,
    root: Path | None = None,
    note: str = "",
) -> dict[str, Any]:
    root = root or MODEL_ROOT
    root.mkdir(parents=True, exist_ok=True)
    previous = load_champion(root)
    champion = {
        "version": int(previous.get("version", 0)) + 1,
        "strategy": strategy,
        "metrics": metrics,
        "source": "challenger",
        "note": note,
        "created_at": datetime.now(UTC).isoformat(),
        "previous": previous,
    }
    (root / "champion.json").write_text(json.dumps(champion, indent=2, ensure_ascii=False), encoding="utf-8")
    _audit(root, {"action": "promote", "from": previous.get("version"), "to": champion["version"]})
    return champion


def rollback(*, root: Path | None = None) -> dict[str, Any]:
    root = root or MODEL_ROOT
    current = load_champion(root)
    previous = current.get("previous")
    if not previous:
        raise RuntimeError("Kein vorheriger Champion vorhanden.")
    (root / "champion.json").write_text(json.dumps(previous, indent=2, ensure_ascii=False), encoding="utf-8")
    _audit(root, {"action": "rollback", "from": current.get("version"), "to": previous.get("version")})
    return previous


def _audit(root: Path, entry: dict[str, Any]) -> None:
    payload = {**entry, "at": datetime.now(UTC).isoformat()}
    with (root / "audit.jsonl").open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=False) + "\n")
