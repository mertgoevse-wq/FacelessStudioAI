"""Kontrollierter Verbesserungszyklus: Champion vs. Challenger.

Führt beide Strategien auf denselben Aufgaben aus, vergleicht die realen
Ergebnisse, baut das validierte Dataset und übernimmt den Challenger nur bei
erfüllten Akzeptanzkriterien. Jede Promotion wird auditiert.
"""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from gym import champion as champ
from gym.dataset import build_dataset, load_raw_sessions
from gym.runner import run_session

PROJECT_ROOT = Path(__file__).resolve().parents[2]
REPORT_DIR = PROJECT_ROOT / "training" / "reports"


def run_cycle(*, challenger: str = "verified", incumbent: str = "direct") -> dict[str, Any]:
    incumbent_result = run_session(strategy=incumbent)
    challenger_result = run_session(strategy=challenger)
    dataset = build_dataset(load_raw_sessions())

    current = champ.load_champion()
    incumbent_metrics = {
        "success_rate": incumbent_result["success_rate"],
        "average_attempts": incumbent_result["average_attempts"],
        "by_family": incumbent_result["by_family"],
    }
    challenger_metrics = {
        "success_rate": challenger_result["success_rate"],
        "average_attempts": challenger_result["average_attempts"],
        "by_family": challenger_result["by_family"],
    }
    decision = champ.decide(current["metrics"] or incumbent_metrics, challenger_metrics)
    promoted = None
    if decision["accepted"]:
        promoted = champ.promote(
            challenger,
            challenger_metrics,
            note=f"{challenger} vs {incumbent}: {decision['reasons'] or 'accepted'}",
        )

    report = {
        "generated_at": datetime.now(UTC).isoformat(),
        "incumbent": {"strategy": incumbent, "metrics": incumbent_metrics, "session": incumbent_result["session_id"]},
        "challenger": {"strategy": challenger, "metrics": challenger_metrics, "session": challenger_result["session_id"]},
        "previous_champion_version": current.get("version"),
        "decision": decision,
        "promoted": promoted,
        "dataset": dataset,
        "demonstration_files": [
            incumbent_result.get("demonstration_file"),
            challenger_result.get("demonstration_file"),
        ],
    }
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    path = REPORT_DIR / f"improvement_{datetime.now(UTC):%Y%m%dT%H%M%SZ}.json"
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    report["report_file"] = path.relative_to(PROJECT_ROOT).as_posix()
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Champion-Challenger-Zyklus")
    parser.add_argument("--challenger", default="verified")
    parser.add_argument("--incumbent", default="direct")
    args = parser.parse_args(argv)
    report = run_cycle(challenger=args.challenger, incumbent=args.incumbent)
    print(
        f"[cycle] {args.incumbent}: {report['incumbent']['metrics']['success_rate']:.2%} | "
        f"{args.challenger}: {report['challenger']['metrics']['success_rate']:.2%}"
    )
    print(f"[cycle] Entscheidung: {'angenommen' if report['decision']['accepted'] else 'abgelehnt'} "
          f"{report['decision']['reasons'] or ''}")
    if report["promoted"]:
        print(f"[cycle] Champion v{report['promoted']['version']} = {report['promoted']['strategy']}")
    print(f"[cycle] Dataset: {report['dataset']['counts']}")
    print(f"Report: {report['report_file']}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
