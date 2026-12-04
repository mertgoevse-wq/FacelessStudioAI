"""Tests für Gym-Runner, Dataset-Registry und Champion-Challenger."""

from __future__ import annotations

import json

import pytest
from gym import champion as champ
from gym.dataset import build_dataset, demonstration_key, split_for
from gym.runner import run_session
from gym.tasks import TASKS, TASKS_BY_ID


def _demo(task_id="T01", passed=True, action=None, task="Projekt anlegen"):
    return {
        "task": task,
        "task_id": task_id,
        "task_family": "timeline",
        "action": action or {"tool": "timeline.trim_clip", "arguments": {"duration_frames": 120}},
        "verification": {"passed": passed},
        "reward": 1.0 if passed else 0.0,
    }


def test_gym_has_twelve_distinct_tasks():
    assert len(TASKS) == 12
    assert len({task.task_id for task in TASKS}) == 12


def test_verified_strategy_recovers_injected_faults():
    direct = run_session(strategy="direct", task_ids=["T09", "T12"], persist=False)
    verified = run_session(strategy="verified", task_ids=["T09", "T12"], persist=False)

    assert direct["success_count"] == 0
    assert verified["success_count"] == 2
    assert TASKS_BY_ID["T09"].faulty is True


def test_verified_strategy_keeps_all_tasks_green():
    summary = run_session(strategy="verified", persist=False)

    assert summary["success_rate"] == 1.0, [
        (r["task_id"], r["error_class"]) for r in summary["results"] if not r["success"]
    ]


def test_dataset_rejects_failed_and_duplicate_demonstrations(tmp_path):
    demos = [_demo(), _demo(), _demo(passed=False)]
    registry = build_dataset(demos, root=tmp_path)

    assert registry["counts"]["validated"] == 1
    assert registry["counts"]["rejected"] == 2
    assert registry["rejection_reasons"]["duplicate"] == 1
    assert registry["rejection_reasons"]["verification_failed"] == 1


def test_dataset_split_is_stable_and_leak_free(tmp_path):
    demos = [_demo(task_id=f"T{i:02d}", task=f"Aufgabe {i}") for i in range(1, 13)]
    demos += [_demo(task_id="T03", task="Andere Formulierung")]  # zweite Demo derselben Task
    registry = build_dataset(demos, root=tmp_path)

    assert registry["counts"]["validated"] + registry["counts"]["rejected"] == len(demos)
    assert split_for("T03") == split_for("T03")
    for split in ("train", "val", "holdout"):
        path = tmp_path / "validated" / f"{split}.jsonl"
        for line in path.read_text(encoding="utf-8").splitlines():
            assert json.loads(line)["task_id"] not in {
                json.loads(other)["task_id"]
                for other_split in {"train", "val", "holdout"} - {split}
                for other in (tmp_path / "validated" / f"{other_split}.jsonl").read_text(encoding="utf-8").splitlines()
                if other.strip()
            }


def test_demonstration_key_is_stable_for_whitespace_variants():
    assert demonstration_key(_demo(task="  Projekt   anlegen ")) == demonstration_key(_demo(task="projekt anlegen"))


def test_champion_promotes_better_challenger_and_rolls_back(tmp_path):
    champion = champ.load_champion(tmp_path)
    challenger = {
        "success_rate": 1.0,
        "average_attempts": 1.2,
        "by_family": {"timeline": {"total": 6, "success": 6}},
    }

    decision = champ.decide(champion["metrics"], challenger)
    assert decision["accepted"] is True

    promoted = champ.promote("verified", challenger, root=tmp_path)
    assert promoted["version"] == 1
    assert champ.load_champion(tmp_path)["strategy"] == "verified"

    restored = champ.rollback(root=tmp_path)
    assert restored["version"] == 0
    assert champ.load_champion(tmp_path)["strategy"] == "direct"
    audit = (tmp_path / "audit.jsonl").read_text(encoding="utf-8").splitlines()
    assert [json.loads(line)["action"] for line in audit] == ["promote", "rollback"]


def test_champion_rejects_equal_or_worse_challenger():
    champion_metrics = {"success_rate": 0.9, "average_attempts": 1.1, "by_family": {"audio": {"total": 2, "success": 2}}}

    assert champ.decide(champion_metrics, {"success_rate": 0.9, "average_attempts": 1.1})["accepted"] is False
    regression = {"success_rate": 0.99, "average_attempts": 1.1, "by_family": {"audio": {"total": 2, "success": 1}}}
    decision = champ.decide(champion_metrics, regression)
    assert decision["accepted"] is False
    assert any("Regression" in reason for reason in decision["reasons"])


def test_champion_rollback_without_history_raises(tmp_path):
    with pytest.raises(RuntimeError):
        champ.rollback(root=tmp_path)
