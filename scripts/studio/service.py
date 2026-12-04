"""Persistenter Studio-Zustand: Projekte, Timeline, Events und Renders.

Alle Mutationen laufen über SQLite und erzeugen echte Revisionen und Events.
Es gibt keine simulierten Agentenfortschritte: ein Event entsteht nur, wenn
eine Operation tatsächlich ausgeführt wurde.
"""

from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app_paths import data_root, resource_root
from studio.renderer import render_timeline
from timeline.engine import MultitrackTimelineEngine

PROJECT_ROOT = resource_root()
DEFAULT_DB_PATH = data_root() / "studio_state.db"
RENDER_DIR = data_root() / "renders"
PRODUCTIONS_DIR = PROJECT_ROOT / "artifacts" / "productions"

SCHEMA = """
CREATE TABLE IF NOT EXISTS projects (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    width INTEGER NOT NULL DEFAULT 1920,
    height INTEGER NOT NULL DEFAULT 1080,
    fps INTEGER NOT NULL DEFAULT 30
);
CREATE TABLE IF NOT EXISTS timelines (
    project_id TEXT PRIMARY KEY,
    data TEXT NOT NULL,
    revision INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id TEXT NOT NULL,
    ts TEXT NOT NULL,
    agent TEXT NOT NULL,
    kind TEXT NOT NULL,
    message TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS renders (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    status TEXT NOT NULL,
    path TEXT,
    error TEXT,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    meta TEXT
);
"""


class StudioNotFound(Exception):
    pass


class StudioConflict(Exception):
    pass


def _now() -> str:
    return datetime.now(UTC).isoformat()


class StudioService:
    def __init__(self, db_path: Path | str = DEFAULT_DB_PATH) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._threads: dict[str, threading.Thread] = {}
        with self._connect() as conn:
            conn.executescript(SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, check_same_thread=False, timeout=10)
        conn.row_factory = sqlite3.Row
        return conn

    # -- Projekte ---------------------------------------------------------

    def create_project(self, title: str) -> dict[str, Any]:
        title = title.strip() or "Neues Projekt"
        project_id = f"proj_{uuid.uuid4().hex[:12]}"
        now = _now()
        timeline = MultitrackTimelineEngine(project_id)
        timeline.add_track("video", "V1 — Video")
        timeline.add_track("audio", "A1 — Voiceover")
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT INTO projects (id, title, created_at, updated_at) VALUES (?,?,?,?)",
                (project_id, title, now, now),
            )
            conn.execute(
                "INSERT INTO timelines (project_id, data, revision) VALUES (?,?,1)",
                (project_id, json.dumps(timeline.to_dict(), ensure_ascii=False)),
            )
            self._event(conn, project_id, "director", "project", f"Projekt „{title}“ angelegt.")
        return self.get_project(project_id)

    def get_project(self, project_id: str) -> dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
            if row is None:
                raise StudioNotFound(project_id)
            revision = conn.execute(
                "SELECT revision FROM timelines WHERE project_id = ?", (project_id,)
            ).fetchone()
        project = dict(row)
        project["revision"] = revision["revision"] if revision else 1
        return project

    def list_projects(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM projects ORDER BY updated_at DESC").fetchall()
        return [dict(row) for row in rows]

    def _timeline(self, conn: sqlite3.Connection, project_id: str) -> tuple[MultitrackTimelineEngine, int]:
        row = conn.execute("SELECT data, revision FROM timelines WHERE project_id = ?", (project_id,)).fetchone()
        if row is None:
            raise StudioNotFound(project_id)
        return MultitrackTimelineEngine.from_dict(project_id, json.loads(row["data"])), int(row["revision"])

    def _save(
        self,
        conn: sqlite3.Connection,
        project_id: str,
        timeline: MultitrackTimelineEngine,
        revision: int,
        agent: str,
        message: str,
    ) -> None:
        now = _now()
        conn.execute(
            "UPDATE timelines SET data = ?, revision = ? WHERE project_id = ?",
            (json.dumps(timeline.to_dict(), ensure_ascii=False), revision + 1, project_id),
        )
        conn.execute("UPDATE projects SET updated_at = ? WHERE id = ?", (now, project_id))
        self._event(conn, project_id, agent, "revision", message)

    def _event(self, conn: sqlite3.Connection, project_id: str, agent: str, kind: str, message: str) -> None:
        conn.execute(
            "INSERT INTO events (project_id, ts, agent, kind, message) VALUES (?,?,?,?,?)",
            (project_id, _now(), agent, kind, message),
        )

    # -- Timeline ---------------------------------------------------------

    def timeline(self, project_id: str) -> dict[str, Any]:
        with self._connect() as conn:
            timeline, revision = self._timeline(conn, project_id)
        return {
            "project_id": project_id,
            "revision": revision,
            "tracks": list(timeline.tracks.values()),
            "clips": sorted(timeline.clips.values(), key=lambda c: c["start_frame"]),
            "transitions": list(timeline.transitions.values()),
            "problems": timeline.validate(),
            "duration_frames": max(
                (c["start_frame"] + c["duration_frames"] for c in timeline.clips.values()), default=0
            ),
        }

    def add_track(self, project_id: str, track_type: str, name: str) -> dict[str, Any]:
        with self._lock, self._connect() as conn:
            timeline, revision = self._timeline(conn, project_id)
            track_id = timeline.add_track(track_type, name)
            self._save(conn, project_id, timeline, revision, "editor", f"Spur „{name}“ hinzugefügt.")
        return {"track_id": track_id, "revision": revision + 1}

    def add_clip(
        self,
        project_id: str,
        track_id: str,
        asset_id: str,
        start_frame: int,
        duration_frames: int,
    ) -> dict[str, Any]:
        with self._lock, self._connect() as conn:
            timeline, revision = self._timeline(conn, project_id)
            try:
                clip_id = timeline.insert_clip(track_id, asset_id, start_frame, duration_frames)
            except ValueError as exc:
                raise StudioConflict(str(exc)) from exc
            self._save(
                conn, project_id, timeline, revision, "editor",
                f"Clip „{asset_id}“ auf Spur gelegt ({start_frame}–{start_frame + duration_frames}).",
            )
        return {"clip_id": clip_id, "revision": revision + 1}

    def update_clip(self, project_id: str, clip_id: str, changes: dict[str, Any]) -> dict[str, Any]:
        with self._lock, self._connect() as conn:
            timeline, revision = self._timeline(conn, project_id)
            try:
                if "start_frame" in changes:
                    timeline.move_clip(clip_id, int(changes["start_frame"]))
                if "duration_frames" in changes:
                    timeline.trim_clip(clip_id, int(changes["duration_frames"]))
                if "gain_db" in changes:
                    timeline.set_clip_gain(clip_id, float(changes["gain_db"]))
                if "asset_id" in changes:
                    timeline.rename_clip(clip_id, str(changes["asset_id"]))
            except (ValueError, KeyError) as exc:
                raise StudioConflict(str(exc)) from exc
            clip = timeline.get_clip(clip_id)
            self._save(
                conn, project_id, timeline, revision, "editor",
                f"Clip aktualisiert: Start {clip['start_frame']}, Dauer {clip['duration_frames']} Frames.",
            )
        return {"clip": clip, "revision": revision + 1}

    def split_clip(self, project_id: str, clip_id: str, at_frame: int) -> dict[str, Any]:
        with self._lock, self._connect() as conn:
            timeline, revision = self._timeline(conn, project_id)
            try:
                left, right = timeline.split_clip(clip_id, at_frame)
            except ValueError as exc:
                raise StudioConflict(str(exc)) from exc
            self._save(conn, project_id, timeline, revision, "editor", f"Clip bei Frame {at_frame} geteilt.")
        return {"left": left, "right": right, "revision": revision + 1}

    def delete_clip(self, project_id: str, clip_id: str) -> dict[str, Any]:
        with self._lock, self._connect() as conn:
            timeline, revision = self._timeline(conn, project_id)
            try:
                timeline.remove_clip(clip_id)
            except (ValueError, KeyError) as exc:
                raise StudioConflict(str(exc)) from exc
            self._save(conn, project_id, timeline, revision, "editor", "Clip entfernt.")
        return {"revision": revision + 1}

    def add_transition(
        self, project_id: str, from_clip: str, to_clip: str, transition_type: str, duration_frames: int
    ) -> dict[str, Any]:
        with self._lock, self._connect() as conn:
            timeline, revision = self._timeline(conn, project_id)
            try:
                transition_id = timeline.add_transition(
                    from_clip, to_clip, transition_type, duration_frames
                )
            except ValueError as exc:
                raise StudioConflict(str(exc)) from exc
            self._save(
                conn, project_id, timeline, revision, "editor",
                f"Übergang {transition_type} ({duration_frames} Frames) hinzugefügt.",
            )
        return {"transition_id": transition_id, "revision": revision + 1}

    # -- Events / Revisionen ---------------------------------------------

    def events(self, project_id: str, since_id: int = 0, limit: int = 100) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM events WHERE project_id = ? AND id > ? ORDER BY id ASC LIMIT ?",
                (project_id, since_id, limit),
            ).fetchall()
        return [dict(row) for row in rows]

    def revisions(self, project_id: str) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM events WHERE project_id = ? AND kind = 'revision' ORDER BY id DESC LIMIT 50",
                (project_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    # -- Render -----------------------------------------------------------

    def start_render(self, project_id: str) -> dict[str, Any]:
        self.get_project(project_id)
        with self._lock, self._connect() as conn:
            running = conn.execute(
                "SELECT id FROM renders WHERE project_id = ? AND status IN ('queued','running')",
                (project_id,),
            ).fetchone()
            if running is not None:
                raise StudioConflict("Für dieses Projekt läuft bereits ein Render.")
            render_id = f"render_{uuid.uuid4().hex[:10]}"
            conn.execute(
                "INSERT INTO renders (id, project_id, status, started_at) VALUES (?,?,?,?)",
                (render_id, project_id, "queued", _now()),
            )
            self._event(conn, project_id, "editor", "render", "Timeline-Render in Warteschlange gestellt.")
            thread = threading.Thread(target=self._render_worker, args=(render_id, project_id), daemon=True)
            self._threads[render_id] = thread
            thread.start()
        return self.get_render(render_id)

    def _render_worker(self, render_id: str, project_id: str) -> None:
        try:
            with self._lock, self._connect() as conn:
                conn.execute("UPDATE renders SET status = 'running' WHERE id = ?", (render_id,))
                timeline, _ = self._timeline(conn, project_id)
            out = RENDER_DIR / f"{render_id}.mp4"
            meta = render_timeline(timeline, out)
            with self._lock, self._connect() as conn:
                conn.execute(
                    "UPDATE renders SET status = 'done', path = ?, finished_at = ?, meta = ? WHERE id = ?",
                    (meta["path"], _now(), json.dumps(meta, ensure_ascii=False), render_id),
                )
                self._event(
                    conn, project_id, "editor", "render",
                    f"Render abgeschlossen: {meta['duration_s']}s, {meta['clips']} Clips.",
                )
        except Exception as exc:  # noqa: BLE001 - Fehler wird gespeichert und gezeigt
            with self._lock, self._connect() as conn:
                conn.execute(
                    "UPDATE renders SET status = 'failed', error = ?, finished_at = ? WHERE id = ?",
                    (str(exc)[:500], _now(), render_id),
                )
                self._event(conn, project_id, "editor", "render", f"Render fehlgeschlagen: {type(exc).__name__}")

    def get_render(self, render_id: str) -> dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM renders WHERE id = ?", (render_id,)).fetchone()
        if row is None:
            raise StudioNotFound(render_id)
        data = dict(row)
        data["meta"] = json.loads(data["meta"]) if data.get("meta") else None
        if data.get("path"):
            data["url"] = f"/studio-media/{Path(data['path']).name}"
        return data

    def latest_render(self, project_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT id FROM renders WHERE project_id = ? ORDER BY started_at DESC LIMIT 1",
                (project_id,),
            ).fetchone()
        return self.get_render(row["id"]) if row else None

    # -- Produktionen -----------------------------------------------------

    def productions(self) -> list[dict[str, Any]]:
        manifest = PRODUCTIONS_DIR / "productions.json"
        if not manifest.exists():
            return []
        items = json.loads(manifest.read_text(encoding="utf-8"))
        result = []
        for item in items if isinstance(items, list) else items.get("productions", []):
            quality = item.get("quality") or {}
            raw_path = quality.get("path") or item.get("path") or quality.get("file") or ""
            name = Path(str(raw_path)).name
            media_path = PRODUCTIONS_DIR / name if name else None
            available = bool(media_path and media_path.is_file())
            result.append(
                {
                    **item,
                    "file": name or None,
                    "duration_s": quality.get("duration_s"),
                    "available": available,
                    "url": f"/production-media/{name}" if available else None,
                    "missing_reason": None if available else "media_not_packaged",
                }
            )
        return result

    # -- Status -----------------------------------------------------------

    def status(
        self, provider_service: Any | None = None, provider_runtime: Any | None = None
    ) -> dict[str, Any]:
        projects = self.list_projects()
        providers: list[dict[str, Any]] = []
        if provider_service is not None:
            try:
                providers = provider_service.list_providers()
            except Exception:  # noqa: BLE001 - Status darf die UI nicht blockieren
                providers = []
        connected = [
            p
            for p in providers
            if p.get("has_credential")
            or (p.get("auth_status") or "").lower() in {"connected", "authenticated", "ok"}
        ]
        runtime = None
        if provider_runtime is not None:
            runtime = {
                "enabled": True,
                "champion": {
                    key: provider_runtime.champion.get(key)
                    for key in ("version", "strategy", "source", "created_at")
                },
                "workflow": dict(provider_runtime.workflow),
            }
        return {
            "status": "online",
            "version": "2.7.0",
            "projects": len(projects),
            "current_project": projects[0]["id"] if projects else None,
            "providers_total": len(providers),
            "providers_connected": len(connected),
            "runtime": runtime,
            "agents": [
                {"id": "director", "name": "Director", "role": "Planung & Projektstruktur"},
                {"id": "writer", "name": "Writer", "role": "Skript & Narration"},
                {"id": "editor", "name": "Editor", "role": "Timeline & Schnitt"},
                {"id": "qa", "name": "QA", "role": "Validierung & Render-Check"},
            ],
            "productions": len(self.productions()),
        }

    def manifest(self, project_id: str) -> dict[str, Any]:
        project = self.get_project(project_id)
        timeline = self.timeline(project_id)
        return {
            "project": project,
            "timeline": timeline,
            "exported_at": _now(),
            "note": "Projektmanifest; keine Medieninhalte.",
        }
