"""Gym-Runner: führt Aufgaben aus und sammelt verifizierte Demonstrationen."""

from __future__ import annotations

import argparse
import json
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from gym.tasks import REPAIRS, TASKS, TASKS_BY_ID, StudioEnv, TaskSpec

PROJECT_ROOT = Path(__file__).resolve().parents[2]
TRAINING_DIR = PROJECT_ROOT / "training"

#: Strategien unterscheiden sich ausschließlich in der Anzahl erlaubter
#: Versuche. ``direct`` = ein Versuch ohne Nachkontrolle, ``verified`` =
#: Verifikation mit einer Reparatur- und Wiederholungsrunde.
STRATEGIES: dict[str, int] = {"direct": 1, "verified": 2}


def run_task(task: TaskSpec, strategy: str) -> dict[str, Any]:
    max_attempts = STRATEGIES[strategy]
    started = time.perf_counter()
    demonstrations: list[dict[str, Any]] = []
    success = False
    error_class: str | None = None
    attempts = 0

    with StudioEnv() as env:
        observation = task.reset(env)
        for attempt in range(1, max_attempts + 1):
            attempts = attempt
            action: dict[str, Any] = {}
            expected: dict[str, Any] = {}
            error_class = None
            try:
                action, expected = task.act(env, attempt)
                passed = task.verify(env, expected)
            except Exception as exc:  # noqa: BLE001 - Fehlerklasse wird dokumentiert
                passed = False
                error_class = f"exception:{type(exc).__name__}"
            if not passed and error_class is None:
                error_class = "verification_failed"
            demonstrations.append(
                {
                    "task": task.title,
                    "task_id": task.task_id,
                    "task_family": task.family,
                    "strategy": strategy,
                    "attempt": attempt,
                    "observation": observation,
                    "action": action,
                    "expected_result": expected,
                    "verification": {"passed": passed},
                    "reward": 1.0 if passed else 0.0,
                    "error_class": error_class,
                    "fault_injected": task.faulty and attempt == 1,
                    "recorded_at": datetime.now(UTC).isoformat(),
                }
            )
            if passed:
                success = True
                break
            if attempt < max_attempts:
                repair = REPAIRS.get(task.task_id)
                if repair is not None:
                    repair(env)

    return {
        "task_id": task.task_id,
        "title": task.title,
        "family": task.family,
        "strategy": strategy,
        "success": success,
        "attempts": attempts,
        "error_class": error_class,
        "duration_ms": round((time.perf_counter() - started) * 1000, 1),
        "demonstrations": demonstrations,
    }


def run_session(
    *,
    strategy: str = "verified",
    task_ids: list[str] | None = None,
    persist: bool = True,
) -> dict[str, Any]:
    if strategy not in STRATEGIES:
        raise ValueError(f"Unbekannte Strategie: {strategy}")
    tasks = [TASKS_BY_ID[tid] for tid in task_ids] if task_ids else list(TASKS)
    started = datetime.now(UTC)
    results = [run_task(task, strategy) for task in tasks]
    demonstrations = [demo for result in results for demo in result["demonstrations"]]
    by_family: dict[str, dict[str, int]] = {}
    for result in results:
        family = by_family.setdefault(result["family"], {"total": 0, "success": 0})
        family["total"] += 1
        family["success"] += int(result["success"])

    summary = {
        "session_id": f"{started:%Y%m%dT%H%M%SZ}-{strategy}",
        "strategy": strategy,
        "started_at": started.isoformat(),
        "task_count": len(results),
        "success_count": sum(1 for r in results if r["success"]),
        "success_rate": round(sum(1 for r in results if r["success"]) / max(len(results), 1), 4),
        "average_attempts": round(sum(r["attempts"] for r in results) / max(len(results), 1), 3),
        "bytes_to_verify": len(demonstrations),
        "by_family": by_family,
        "results": [{k: v for k, v in r.items() if k != "demonstrations"} for r in results],
    }

    if persist:
        raw_dir = TRAINING_DIR / "datasets" / "raw"
        report_dir = TRAINING_DIR / "reports"
        raw_dir.mkdir(parents=True, exist_ok=True)
        report_dir.mkdir(parents=True, exist_ok=True)
        demo_path = raw_dir / f"session_{summary['session_id']}.jsonl"
        demo_path.write_text(
            "\n".join(json.dumps(demo, ensure_ascii=False) for demo in demonstrations) + "\n",
            encoding="utf-8",
        )
        report_path = report_dir / f"session_{summary['session_id']}.json"
        report_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
        summary["demonstration_file"] = str(demo_path.relative_to(PROJECT_ROOT).as_posix())
        summary["report_file"] = str(report_path.relative_to(PROJECT_ROOT).as_posix())

    summary["demonstrations"] = demonstrations
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Faceless Studio Gym ausführen")
    parser.add_argument("--strategy", default="verified", choices=sorted(STRATEGIES))
    parser.add_argument("--tasks", nargs="*", default=None)
    args = parser.parse_args(argv)
    summary = run_session(strategy=args.strategy, task_ids=args.tasks)
    print(
        f"[gym] {summary['session_id']}: {summary['success_count']}/{summary['task_count']} "
        f"erfolgreich, {summary['average_attempts']} Versuche/Aufgabe"
    )
    for result in summary["results"]:
        marker = "OK  " if result["success"] else "FAIL"
        print(f"  {marker} {result['task_id']} {result['title']} ({result['error_class'] or 'verified'})")
    if "report_file" in summary:
        print(f"Report: {summary['report_file']}")
    return 0 if summary["success_rate"] >= 0.9 else 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
