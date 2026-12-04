"""Faceless Studio Gym — reproduzierbare Aufgaben mit objektiver Prüfung.

Jede Aufgabe besitzt einen definierten Ausgangszustand, eine ausführbare
Aktion und eine Verifikation am tatsächlichen Projektzustand. Es gibt keine
LLM-Bewertung und keine subjektiven Kriterien.
"""

from __future__ import annotations

import sqlite3
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from agents.runtime import HybridAgentRuntime
from autonomous_runtime import AutonomousProductionRuntime
from providers.store import SQLiteStore
from timeline.engine import MultitrackTimelineEngine


class StudioEnv:
    """Isolierte Studio-Umgebung für einen einzelnen Gym-Lauf."""

    def __init__(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="fs_gym_")
        self.root = Path(self._tmp.name)
        self.store = SQLiteStore(self.root / "studio.db")
        self.runtime = HybridAgentRuntime(str(self.root / "agents.db"))
        self.production = AutonomousProductionRuntime(db_path=str(self.root / "production.db"))
        self.timeline = MultitrackTimelineEngine("gym")
        self.context: dict[str, Any] = {}

    def close(self) -> None:
        for closer in (self.store.close, self.runtime.conn.close, self.production.conn.close):
            try:
                closer()
            except (sqlite3.Error, AttributeError):
                pass
        try:
            self._tmp.cleanup()
        except OSError:
            # Windows hält SQLite-Dateien gelegentlich noch kurz nach dem Close.
            pass

    def __enter__(self) -> StudioEnv:  # noqa: PYI034
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()


@dataclass(frozen=True)
class TaskSpec:
    task_id: str
    title: str
    family: str
    reset: Callable[[StudioEnv], dict[str, Any]]
    act: Callable[[StudioEnv, int], tuple[dict[str, Any], dict[str, Any]]]
    verify: Callable[[StudioEnv, dict[str, Any]], bool]
    faulty: bool = False


# -- T01: Projekt anlegen -------------------------------------------------

def _t01_reset(env: StudioEnv) -> dict[str, Any]:
    return {"projects": 0}


def _t01_act(env: StudioEnv, attempt: int) -> tuple[dict[str, Any], dict[str, Any]]:
    project_id = env.production.start_session("Gym: 30s explainer", duration=30)
    env.context["project_id"] = project_id
    return (
        {"tool": "runtime.start_session", "arguments": {"title": "Gym: 30s explainer", "duration": 30}},
        {"project_id": project_id},
    )


def _t01_verify(env: StudioEnv, expected: dict[str, Any]) -> bool:
    status = env.production.get_session_status(expected["project_id"])
    return status["ready_tasks_count"] > 0


# -- T02: Spur anlegen ----------------------------------------------------

def _t02_reset(env: StudioEnv) -> dict[str, Any]:
    env.timeline = MultitrackTimelineEngine("gym")
    return {"tracks": 0}


def _t02_act(env: StudioEnv, attempt: int) -> tuple[dict[str, Any], dict[str, Any]]:
    track_id = env.timeline.add_track("video", "V1 Primary")
    env.context["track_id"] = track_id
    return (
        {"tool": "timeline.add_track", "arguments": {"track_type": "video", "name": "V1 Primary"}},
        {"track_id": track_id},
    )


def _t02_verify(env: StudioEnv, expected: dict[str, Any]) -> bool:
    track = env.timeline.tracks.get(expected["track_id"])
    return track is not None and track["name"] == "V1 Primary"


# -- T03: Clip einfügen ---------------------------------------------------

def _t03_reset(env: StudioEnv) -> dict[str, Any]:
    env.timeline = MultitrackTimelineEngine("gym")
    env.context["track_id"] = env.timeline.add_track("video", "V1")
    return {"clips": 0}


def _t03_act(env: StudioEnv, attempt: int) -> tuple[dict[str, Any], dict[str, Any]]:
    clip_id = env.timeline.insert_clip(env.context["track_id"], "asset_intro", 0, 120)
    env.context["clip_id"] = clip_id
    return (
        {
            "tool": "timeline.insert_clip",
            "arguments": {"track_id": env.context["track_id"], "asset_id": "asset_intro", "start_frame": 0, "duration_frames": 120},
        },
        {"clip_id": clip_id},
    )


def _t03_verify(env: StudioEnv, expected: dict[str, Any]) -> bool:
    return env.timeline.clips.get(expected["clip_id"], {}).get("duration_frames") == 120


# -- T04: Clip verschieben ------------------------------------------------

def _t04_reset(env: StudioEnv) -> dict[str, Any]:
    env.timeline = MultitrackTimelineEngine("gym")
    track = env.timeline.add_track("video", "V1")
    env.context["clip_id"] = env.timeline.insert_clip(track, "asset_b", 0, 120)
    return {"start_frame": 0}


def _t04_act(env: StudioEnv, attempt: int) -> tuple[dict[str, Any], dict[str, Any]]:
    target = 96
    env.timeline.move_clip(env.context["clip_id"], target)
    return (
        {"tool": "timeline.move_clip", "arguments": {"clip_id": env.context["clip_id"], "start_frame": target}},
        {"start_frame": target},
    )


def _t04_verify(env: StudioEnv, expected: dict[str, Any]) -> bool:
    return env.timeline.get_clip(env.context["clip_id"])["start_frame"] == expected["start_frame"]


# -- T05: Clip trimmen ----------------------------------------------------

def _t05_reset(env: StudioEnv) -> dict[str, Any]:
    env.timeline = MultitrackTimelineEngine("gym")
    track = env.timeline.add_track("video", "V1")
    env.context["clip_id"] = env.timeline.insert_clip(track, "asset_c", 0, 300)
    return {"duration_frames": 300}


def _t05_act(env: StudioEnv, attempt: int) -> tuple[dict[str, Any], dict[str, Any]]:
    target = 180
    env.timeline.trim_clip(env.context["clip_id"], target)
    return (
        {"tool": "timeline.trim_clip", "arguments": {"clip_id": env.context["clip_id"], "duration_frames": target}},
        {"duration_frames": target},
    )


def _t05_verify(env: StudioEnv, expected: dict[str, Any]) -> bool:
    return env.timeline.get_clip(env.context["clip_id"])["duration_frames"] == expected["duration_frames"]


# -- T06: Clip splitten ---------------------------------------------------

def _t06_reset(env: StudioEnv) -> dict[str, Any]:
    env.timeline = MultitrackTimelineEngine("gym")
    track = env.timeline.add_track("video", "V1")
    env.context["clip_id"] = env.timeline.insert_clip(track, "asset_d", 0, 240)
    return {"clips": 1}


def _t06_act(env: StudioEnv, attempt: int) -> tuple[dict[str, Any], dict[str, Any]]:
    left, right = env.timeline.split_clip(env.context["clip_id"], 90)
    env.context["right_id"] = right
    return (
        {"tool": "timeline.split_clip", "arguments": {"clip_id": left, "at_frame": 90}},
        {"clips": 2, "total_frames": 240},
    )


def _t06_verify(env: StudioEnv, expected: dict[str, Any]) -> bool:
    clips = list(env.timeline.clips.values())
    return len(clips) == 2 and sum(c["duration_frames"] for c in clips) == 240


# -- T07: Übergang hinzufügen --------------------------------------------

def _t07_reset(env: StudioEnv) -> dict[str, Any]:
    env.timeline = MultitrackTimelineEngine("gym")
    track = env.timeline.add_track("video", "V1")
    env.context["first"] = env.timeline.insert_clip(track, "a", 0, 100)
    env.context["second"] = env.timeline.insert_clip(track, "b", 100, 100)
    return {"transitions": 0}


def _t07_act(env: StudioEnv, attempt: int) -> tuple[dict[str, Any], dict[str, Any]]:
    transition_id = env.timeline.add_transition(env.context["first"], env.context["second"], "dissolve", 12)
    return (
        {
            "tool": "timeline.add_transition",
            "arguments": {"from_clip": env.context["first"], "to_clip": env.context["second"], "type": "dissolve", "duration_frames": 12},
        },
        {"transition_id": transition_id},
    )


def _t07_verify(env: StudioEnv, expected: dict[str, Any]) -> bool:
    transition = env.timeline.transitions.get(expected["transition_id"])
    return transition is not None and transition["duration_frames"] == 12


# -- T08: Gain setzen -----------------------------------------------------

def _t08_reset(env: StudioEnv) -> dict[str, Any]:
    env.timeline = MultitrackTimelineEngine("gym")
    track = env.timeline.add_track("audio", "A1")
    env.context["clip_id"] = env.timeline.insert_clip(track, "voice", 0, 200)
    return {"gain_db": 0.0}


def _t08_act(env: StudioEnv, attempt: int) -> tuple[dict[str, Any], dict[str, Any]]:
    env.timeline.set_clip_gain(env.context["clip_id"], -6.0)
    return (
        {"tool": "timeline.set_clip_gain", "arguments": {"clip_id": env.context["clip_id"], "gain_db": -6.0}},
        {"gain_db": -6.0},
    )


def _t08_verify(env: StudioEnv, expected: dict[str, Any]) -> bool:
    return env.timeline.get_clip(env.context["clip_id"])["gain_db"] == expected["gain_db"]


# -- T09: Falschen Audiopegel korrigieren (fehleranfällig) ----------------

def _t09_reset(env: StudioEnv) -> dict[str, Any]:
    env.timeline = MultitrackTimelineEngine("gym")
    track = env.timeline.add_track("audio", "A1")
    clip = env.timeline.insert_clip(track, "voice", 0, 200)
    env.timeline.set_clip_gain(clip, -18.0)
    env.context["clip_id"] = clip
    env.context["initial_gain"] = -18.0
    return {"gain_db": -18.0, "target_db": -6.0}


def _t09_act(env: StudioEnv, attempt: int) -> tuple[dict[str, Any], dict[str, Any]]:
    # Erster Versuch eines ungeprüften Agenten: zu zaghaft.
    gain = -12.0 if attempt == 1 else -6.0
    env.timeline.set_clip_gain(env.context["clip_id"], gain)
    return (
        {"tool": "timeline.set_clip_gain", "arguments": {"clip_id": env.context["clip_id"], "gain_db": gain}},
        {"gain_db": -6.0},
    )


def _t09_verify(env: StudioEnv, expected: dict[str, Any]) -> bool:
    return env.timeline.get_clip(env.context["clip_id"])["gain_db"] == expected["gain_db"]


def _t09_repair(env: StudioEnv) -> None:
    # Zustand vor dem zweiten Versuch zurücksetzen.
    env.timeline.set_clip_gain(env.context["clip_id"], env.context["initial_gain"])


# -- T10: Modell registrieren --------------------------------------------

def _t10_reset(env: StudioEnv) -> dict[str, Any]:
    env.store.upsert_provider(
        provider_id="groq",
        preset_id="groq",
        display_name="Groq",
        protocol="openai",
        base_url="https://api.groq.com/openai/v1",
    )
    return {"models": 0}


def _t10_act(env: StudioEnv, attempt: int) -> tuple[dict[str, Any], dict[str, Any]]:
    env.store.add_model("groq", "llama-3.1-8b-instant")
    env.store.set_selected_model("groq", "llama-3.1-8b-instant")
    return (
        {"tool": "providers.register_model", "arguments": {"provider_id": "groq", "model_id": "llama-3.1-8b-instant"}},
        {"selected_model": "llama-3.1-8b-instant"},
    )


def _t10_verify(env: StudioEnv, expected: dict[str, Any]) -> bool:
    provider = env.store.get_provider("groq")
    return provider is not None and provider["selected_model"] == expected["selected_model"]


# -- T11: Agenten-Task-Lifecycle -----------------------------------------

def _t11_reset(env: StudioEnv) -> dict[str, Any]:
    env.runtime.register_agent("editor_01", "editor", ["timeline.trim_clip"])
    return {"agents": 1}


def _t11_act(env: StudioEnv, attempt: int) -> tuple[dict[str, Any], dict[str, Any]]:
    execution_id = env.runtime.start_task("task_trim", "editor_01", "Trim clip to 120 frames")
    env.runtime.update_task_status(execution_id, "completed", {"duration_frames": 120})
    env.context["execution_id"] = execution_id
    return (
        {"tool": "runtime.complete_task", "arguments": {"execution_id": execution_id}},
        {"status": "completed"},
    )


def _t11_verify(env: StudioEnv, expected: dict[str, Any]) -> bool:
    status = env.runtime.get_task_status(env.context["execution_id"])
    return status["status"] == expected["status"]


# -- T12: Überlappung erkennen und beheben (fehleranfällig) ---------------

def _t12_reset(env: StudioEnv) -> dict[str, Any]:
    env.timeline = MultitrackTimelineEngine("gym")
    track = env.timeline.add_track("video", "V1")
    first = env.timeline.insert_clip(track, "a", 0, 100)
    second = env.timeline.insert_clip(track, "b", 50, 100)
    env.context.update({"track_id": track, "first": first, "second": second})
    return {"problems": env.timeline.validate()}


def _t12_act(env: StudioEnv, attempt: int) -> tuple[dict[str, Any], dict[str, Any]]:
    problems = env.timeline.validate()
    if problems and attempt > 1:
        env.timeline.move_clip(env.context["second"], 100)
    return (
        {
            "tool": "timeline.validate",
            "arguments": {},
            "observed_problems": problems,
            "repair": attempt > 1,
        },
        {"problems": []},
    )


def _t12_verify(env: StudioEnv, expected: dict[str, Any]) -> bool:
    return env.timeline.validate() == expected["problems"]


TASKS: list[TaskSpec] = [
    TaskSpec("T01", "Projekt anlegen", "project", _t01_reset, _t01_act, _t01_verify),
    TaskSpec("T02", "Video-Spur anlegen", "timeline", _t02_reset, _t02_act, _t02_verify),
    TaskSpec("T03", "Clip einfügen", "timeline", _t03_reset, _t03_act, _t03_verify),
    TaskSpec("T04", "Clip verschieben", "timeline", _t04_reset, _t04_act, _t04_verify),
    TaskSpec("T05", "Clip trimmen", "timeline", _t05_reset, _t05_act, _t05_verify),
    TaskSpec("T06", "Clip splitten", "timeline", _t06_reset, _t06_act, _t06_verify),
    TaskSpec("T07", "Übergang hinzufügen", "timeline", _t07_reset, _t07_act, _t07_verify),
    TaskSpec("T08", "Audiopegel setzen", "audio", _t08_reset, _t08_act, _t08_verify),
    TaskSpec("T09", "Falschen Audiopegel korrigieren", "audio", _t09_reset, _t09_act, _t09_verify, faulty=True),
    TaskSpec("T10", "Modell registrieren", "providers", _t10_reset, _t10_act, _t10_verify),
    TaskSpec("T11", "Agenten-Task abschließen", "agents", _t11_reset, _t11_act, _t11_verify),
    TaskSpec("T12", "Überlappung beheben", "timeline", _t12_reset, _t12_act, _t12_verify, faulty=True),
]

TASKS_BY_ID: dict[str, TaskSpec] = {task.task_id: task for task in TASKS}

REPAIRS: dict[str, Callable[[StudioEnv], None]] = {"T09": _t09_repair}
