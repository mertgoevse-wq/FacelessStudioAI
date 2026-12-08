"""Persistenter Studio-Zustand: Medien, Projekte, Timeline, Events und Renders.

Alle Mutationen laufen über SQLite und erzeugen echte Revisionen und Events.
Es gibt keine simulierten Agentenfortschritte: ein Event entsteht nur, wenn
eine Operation tatsächlich ausgeführt wurde.

Medien werden über die lokale Mediathek importiert, mit ffprobe vermessen und
über eine relative ID an Clips gebunden. Der Renderer erhält ausschließlich
aufgelöste lokale Pfade, niemals vom Browser gelieferte Pfade.
"""

from __future__ import annotations

import hashlib
import json
import math
import shutil
import sqlite3
import subprocess
import threading
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import quote

from app_paths import data_root, resource_root
from storage.manager import StorageInsufficient, StorageManager
from studio.renderer import MediaAsset, render_timeline
from timeline.engine import MultitrackTimelineEngine
from version import VERSION

PROJECT_ROOT = resource_root()
DEFAULT_DB_PATH = data_root() / "studio_state.db"
RENDER_DIR = data_root() / "renders"
MEDIA_DIR = data_root() / "media"
PRODUCTIONS_DIR = PROJECT_ROOT / "artifacts" / "productions"

VIDEO_SUFFIXES = {".mp4", ".mov", ".mkv", ".webm", ".m4v", ".avi"}
AUDIO_SUFFIXES = {".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg", ".opus"}
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp"}
ASSET_SUFFIXES = VIDEO_SUFFIXES | AUDIO_SUFFIXES | IMAGE_SUFFIXES
TIMELINE_HISTORY_LIMIT = 50
MIN_CUT_FRAMES = 4
TOO_SHORT_FOR_SHOTS = "The voiceover is too short for the number of shots."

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
CREATE TABLE IF NOT EXISTS timeline_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id TEXT NOT NULL,
    direction TEXT NOT NULL CHECK (direction IN ('undo', 'redo')),
    data TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS timeline_history_project ON timeline_history(project_id, direction, id);
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id TEXT NOT NULL,
    ts TEXT NOT NULL,
    agent TEXT NOT NULL,
    kind TEXT NOT NULL,
    message TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS events_project_cursor ON events(project_id, id);
CREATE TABLE IF NOT EXISTS production_drafts (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    brief TEXT NOT NULL,
    status TEXT NOT NULL,
    current_role TEXT,
    parallel INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    lease_until REAL NOT NULL,
    results TEXT NOT NULL DEFAULT '[]',
    error TEXT,
    narration_text TEXT,
    narration_asset_id TEXT,
    narration_clip_id TEXT,
    narration_created_at TEXT
);
CREATE INDEX IF NOT EXISTS draft_project ON production_drafts(project_id, created_at);
CREATE TABLE IF NOT EXISTS production_runs (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    phase TEXT NOT NULL,
    narration INTEGER NOT NULL,
    draft_id TEXT,
    render_id TEXT,
    error TEXT,
    film_engine TEXT,
    film_look TEXT,
    film_quality TEXT,
    film_seed INTEGER,
    expires_at REAL NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS production_runs_project ON production_runs(project_id, created_at);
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
CREATE TABLE IF NOT EXISTS assets (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    kind TEXT NOT NULL,
    filename TEXT NOT NULL,
    duration_s REAL NOT NULL DEFAULT 0,
    width INTEGER,
    height INTEGER,
    fps REAL,
    has_audio INTEGER NOT NULL DEFAULT 0,
    bytes INTEGER NOT NULL DEFAULT 0,
    sha256 TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""


class StudioNotFound(Exception):
    pass


class StudioConflict(Exception):
    pass


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _fraction(value: str | None) -> float | None:
    if not value or value in {"0/0", "N/A"}:
        return None
    try:
        if "/" in value:
            numerator, denominator = value.split("/", 1)
            if float(denominator) == 0:
                return None
            return float(numerator) / float(denominator)
        return float(value)
    except (TypeError, ValueError):
        return None


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def probe_media(path: Path, original_name: str) -> dict[str, Any]:
    """Measure a local media file with ffprobe. Never guesses duration."""
    completed = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-print_format",
            "json",
            "-show_format",
            "-show_streams",
            str(path),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
        check=False,
    )
    if completed.returncode != 0:
        tail = (completed.stderr or "").strip().splitlines()[-1:] or ["unbekannter Fehler"]
        raise StudioConflict(f"ffprobe konnte „{original_name}“ nicht lesen: {tail[0]}")
    payload = json.loads(completed.stdout or "{}")
    streams = payload.get("streams") or []
    video = next((item for item in streams if item.get("codec_type") == "video"), None)
    audio = next((item for item in streams if item.get("codec_type") == "audio"), None)
    suffix = Path(original_name).suffix.lower()
    kind = "image" if suffix in IMAGE_SUFFIXES else ("video" if video else "audio")
    duration = 0.0
    try:
        duration = float((payload.get("format") or {}).get("duration") or 0.0)
    except (TypeError, ValueError):
        duration = 0.0
    if duration <= 0:
        durations = [
            float(item.get("duration") or 0) for item in streams if item.get("duration")
        ]
        duration = max(durations, default=0.0)
    if kind != "image" and duration <= 0:
        raise StudioConflict(f"„{original_name}“ hat keine messbare Dauer.")
    if kind == "audio" and audio is None:
        raise StudioConflict(f"„{original_name}“ enthält keine Audiospur.")
    return {
        "kind": kind,
        "duration_s": round(duration, 4),
        "width": int(video["width"]) if video and video.get("width") else None,
        "height": int(video["height"]) if video and video.get("height") else None,
        "fps": _fraction((video or {}).get("avg_frame_rate") or (video or {}).get("r_frame_rate")),
        "has_audio": audio is not None,
    }


class StudioService:
    def __init__(
        self,
        db_path: Path | str = DEFAULT_DB_PATH,
        *,
        media_dir: Path | str | None = None,
        render_dir: Path | str | None = None,
        storage: StorageManager | None = None,
    ) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        if storage is None:
            if media_dir is None and render_dir is None:
                storage = StorageManager()
            else:
                media = Path(media_dir) if media_dir else MEDIA_DIR
                renders = Path(render_dir) if render_dir else RENDER_DIR
                storage = StorageManager(
                    root=media.parent,
                    paths={"assets": str(media), "renders": str(renders)},
                )
        self.storage = storage
        self.media_dir = Path(media_dir) if media_dir else storage.path("assets")
        self.media_dir.mkdir(parents=True, exist_ok=True)
        self.render_dir = Path(render_dir) if render_dir else storage.path("renders")
        self.render_dir.mkdir(parents=True, exist_ok=True)
        self._storage_restart_required = False
        self._lock = threading.Lock()
        self._threads: dict[str, threading.Thread] = {}
        with self._connect() as conn:
            conn.executescript(SCHEMA)
            conn.execute("BEGIN IMMEDIATE")
            columns = {row["name"] for row in conn.execute("PRAGMA table_info(production_drafts)")}
            if "parallel" not in columns:
                conn.execute("ALTER TABLE production_drafts ADD COLUMN parallel INTEGER NOT NULL DEFAULT 0")
            for column in ("narration_text", "narration_asset_id", "narration_clip_id", "narration_created_at"):
                if column not in columns:
                    conn.execute(f"ALTER TABLE production_drafts ADD COLUMN {column} TEXT")
            run_columns = {row["name"] for row in conn.execute("PRAGMA table_info(production_runs)")}
            for column, kind in (
                ("film_engine", "TEXT"), ("film_look", "TEXT"),
                ("film_quality", "TEXT"), ("film_seed", "INTEGER"),
            ):
                if column not in run_columns:
                    conn.execute(f"ALTER TABLE production_runs ADD COLUMN {column} {kind}")

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, check_same_thread=False, timeout=10)
        conn.row_factory = sqlite3.Row
        return conn

    # -- Medien -----------------------------------------------------------

    def _asset_row(self, asset_id: str) -> sqlite3.Row:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM assets WHERE id = ?", (asset_id,)).fetchone()
        if row is None:
            raise StudioNotFound(asset_id)
        return row

    @staticmethod
    def _asset_public(row: sqlite3.Row | dict[str, Any]) -> dict[str, Any]:
        data = dict(row)
        return {
            "asset_id": data["id"],
            "name": data["name"],
            "kind": data["kind"],
            "duration_s": data["duration_s"],
            "width": data["width"],
            "height": data["height"],
            "fps": data["fps"],
            "has_audio": bool(data["has_audio"]),
            "bytes": data["bytes"],
            "sha256": data["sha256"],
            "created_at": data["created_at"],
            "url": f"/studio-assets/{quote(data['filename'])}" if data.get("filename") else None,
        }

    def list_assets(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM assets ORDER BY created_at DESC").fetchall()
        return [self._asset_public(row) for row in rows]

    def _asset_usage(self, asset_id: str) -> int:
        usage = 0
        with self._connect() as conn:
            rows = conn.execute("SELECT data FROM timelines").fetchall()
        for row in rows:
            try:
                payload = json.loads(row["data"])
            except (TypeError, json.JSONDecodeError):
                continue
            usage += sum(
                1 for clip in payload.get("clips", []) if clip.get("asset_id") == asset_id
            )
        return usage

    def get_asset(self, asset_id: str) -> dict[str, Any]:
        return self._asset_public(self._asset_row(asset_id))

    def asset_file(self, asset_id: str) -> Path:
        path = (self.media_dir / self._asset_row(asset_id)["filename"]).resolve()
        if not path.is_relative_to(self.media_dir.resolve()) or not path.is_file():
            raise StudioNotFound(asset_id)
        return path

    @property
    def storage_restart_required(self) -> bool:
        return self._storage_restart_required

    def require_storage_restart(self) -> None:
        """Pfadwechsel erst nach Neustart aktiv werden lassen."""
        self._storage_restart_required = True

    def _ensure_storage_ready(self) -> None:
        if self._storage_restart_required:
            raise StudioConflict(
                "Speicherpfade wurden geändert. Server neu starten, bevor "
                "Uploads oder Renderjobs laufen."
            )

    def import_asset(self, uploaded_path: Path | str, original_name: str) -> dict[str, Any]:
        """Move a verified upload into the media library and probe it."""
        self._ensure_storage_ready()
        source = Path(uploaded_path)
        suffix = Path(original_name).suffix.lower()
        if suffix not in ASSET_SUFFIXES:
            raise StudioConflict(
                "Nicht unterstütztes Medienformat. Erlaubt: "
                + ", ".join(sorted(ASSET_SUFFIXES))
            )
        if not source.is_file() or source.stat().st_size == 0:
            raise StudioConflict("Die hochgeladene Datei ist leer.")
        upload_bytes = source.stat().st_size
        preflight = self.storage.preflight(upload_bytes, category="assets")
        if not preflight["ok"]:
            raise StorageInsufficient(
                "Medienimport wegen zu wenig freiem Speicher abgebrochen: "
                + preflight["message"],
                preflight,
            )
        metadata = probe_media(source, original_name)
        asset_id = f"asset_{uuid.uuid4().hex[:12]}"
        filename = f"{asset_id}{suffix}"
        target = self.media_dir / filename
        shutil.move(str(source), target)
        row = {
            "id": asset_id,
            "name": Path(original_name).name[:160] or filename,
            "kind": metadata["kind"],
            "filename": filename,
            "duration_s": metadata["duration_s"],
            "width": metadata["width"],
            "height": metadata["height"],
            "fps": metadata["fps"],
            "has_audio": int(metadata["has_audio"]),
            "bytes": target.stat().st_size,
            "sha256": _sha256(target),
            "created_at": _now(),
        }
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT INTO assets (id, name, kind, filename, duration_s, width, height, fps,"
                " has_audio, bytes, sha256, created_at) VALUES"
                " (:id, :name, :kind, :filename, :duration_s, :width, :height, :fps,"
                " :has_audio, :bytes, :sha256, :created_at)",
                row,
            )
        return self.get_asset(asset_id)

    def delete_asset(self, asset_id: str) -> None:
        row = self._asset_row(asset_id)
        usage = self._asset_usage(asset_id)
        if usage:
            raise StudioConflict(
                f"Asset wird in {usage} Clip(s) verwendet und kann nicht gelöscht werden."
            )
        with self._lock, self._connect() as conn:
            conn.execute("DELETE FROM assets WHERE id = ?", (asset_id,))
        (self.media_dir / row["filename"]).unlink(missing_ok=True)

    def _media_assets(self) -> dict[str, MediaAsset]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM assets").fetchall()
        assets: dict[str, MediaAsset] = {}
        for row in rows:
            path = self.media_dir / row["filename"]
            if not path.is_file():
                continue
            assets[row["id"]] = MediaAsset(
                asset_id=row["id"],
                name=row["name"],
                kind=row["kind"],
                path=path,
                duration_s=float(row["duration_s"]),
                width=row["width"],
                height=row["height"],
                fps=row["fps"],
                has_audio=bool(row["has_audio"]),
            )
        return assets

    def _validate_clip_media(
        self, asset_id: str, source_in_frame: int, duration_frames: int, fps: int
    ) -> None:
        asset = self._asset_row(asset_id)
        if source_in_frame < 0:
            raise StudioConflict("Quell-In-Point darf nicht negativ sein.")
        if asset["kind"] == "image":
            return
        available = math.floor(float(asset["duration_s"]) * fps + 1e-6)
        if source_in_frame + duration_frames > available + 1:
            raise StudioConflict(
                f"Clip überschreitet das Medium: In-Point {source_in_frame} + "
                f"Dauer {duration_frames} > {available} Frames "
                f"({asset['duration_s']} s bei {fps} fps)."
            )

    # -- Projekte ---------------------------------------------------------

    def create_project(
        self, title: str, width: int = 1920, height: int = 1080, fps: int = 30
    ) -> dict[str, Any]:
        title = title.strip() or "Neues Projekt"
        width = max(160, min(int(width), 7680))
        height = max(90, min(int(height), 4320))
        fps = max(1, min(int(fps), 120))
        project_id = f"proj_{uuid.uuid4().hex[:12]}"
        now = _now()
        timeline = MultitrackTimelineEngine(project_id)
        timeline.add_track("video", "V1 — Bild")
        timeline.add_track("audio", "A1 — Ton")
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT INTO projects (id, title, created_at, updated_at, width, height, fps)"
                " VALUES (?,?,?,?,?,?,?)",
                (project_id, title, now, now, width, height, fps),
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

    def update_project(self, project_id: str, changes: dict[str, Any]) -> dict[str, Any]:
        project = self.get_project(project_id)
        fields: list[str] = []
        values: list[Any] = []
        if "title" in changes and str(changes["title"]).strip():
            fields.append("title = ?")
            values.append(str(changes["title"]).strip()[:120])
        for key, minimum, maximum in (("width", 160, 7680), ("height", 90, 4320), ("fps", 1, 120)):
            if key in changes:
                value = int(changes[key])
                if not minimum <= value <= maximum:
                    raise StudioConflict(f"{key} muss zwischen {minimum} und {maximum} liegen.")
                fields.append(f"{key} = ?")
                values.append(value)
        if not fields:
            return project
        values.append(project_id)
        with self._lock, self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            if "fps" in changes:
                row = conn.execute("SELECT fps FROM projects WHERE id = ?", (project_id,)).fetchone()
                if int(changes["fps"]) != row["fps"]:
                    timeline, _ = self._timeline(conn, project_id)
                    if timeline.clips:
                        raise StudioConflict(
                            "Die Bildrate kann nicht geändert werden, solange Clips existieren."
                        )
                    conn.execute("DELETE FROM timeline_history WHERE project_id = ?", (project_id,))
            conn.execute(
                f"UPDATE projects SET {', '.join(fields)}, updated_at = ? WHERE id = ?",
                (*values[:-1], _now(), project_id),
            )
            self._event(conn, project_id, "director", "project", "Projektformat aktualisiert.")
        return self.get_project(project_id)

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
        current = conn.execute(
            "SELECT data FROM timelines WHERE project_id = ? AND revision = ?", (project_id, revision),
        ).fetchone()
        if current is None:
            raise StudioConflict("The sequence changed. Load its latest revision and retry.")
        data = json.dumps(timeline.to_dict(), ensure_ascii=False)
        self._write_timeline(conn, project_id, revision, data, agent, message)
        conn.execute(
            "INSERT INTO timeline_history (project_id, direction, data) VALUES (?, 'undo', ?)",
            (project_id, current["data"]),
        )
        conn.execute("DELETE FROM timeline_history WHERE project_id = ? AND direction = 'redo'", (project_id,))
        conn.execute(
            "DELETE FROM timeline_history WHERE project_id = ? AND direction = 'undo' AND id < ("
            "SELECT id FROM timeline_history WHERE project_id = ? AND direction = 'undo' "
            "ORDER BY id DESC LIMIT 1 OFFSET ?)",
            (project_id, project_id, TIMELINE_HISTORY_LIMIT - 1),
        )

    def _write_timeline(
        self, conn: sqlite3.Connection, project_id: str, revision: int, data: str, agent: str, message: str,
    ) -> None:
        updated = conn.execute(
            "UPDATE timelines SET data = ?, revision = ? WHERE project_id = ? AND revision = ?",
            (data, revision + 1, project_id, revision),
        )
        if updated.rowcount != 1:
            raise StudioConflict("The sequence changed. Load its latest revision and retry.")
        conn.execute("UPDATE projects SET updated_at = ? WHERE id = ?", (_now(), project_id))
        self._event(conn, project_id, agent, "revision", message)

    def restore_timeline(self, project_id: str, direction: str, revision: int) -> dict[str, int]:
        if direction not in {"undo", "redo"}:
            raise StudioConflict("Unknown timeline history direction.")
        opposite = "redo" if direction == "undo" else "undo"
        with self._lock, self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            current = conn.execute(
                "SELECT data, revision FROM timelines WHERE project_id = ?", (project_id,),
            ).fetchone()
            if current is None:
                raise StudioNotFound(project_id)
            if current["revision"] != revision:
                raise StudioConflict("The sequence changed. Load its latest revision and retry.")
            entry = conn.execute(
                "SELECT id, data FROM timeline_history WHERE project_id = ? AND direction = ? "
                "ORDER BY id DESC LIMIT 1",
                (project_id, direction),
            ).fetchone()
            if entry is None:
                raise StudioConflict(f"No timeline edit to {direction}.")
            clips = json.loads(entry["data"]).get("clips", [])
            for asset_id in {clip["asset_id"] for clip in clips}:
                asset = conn.execute("SELECT filename FROM assets WHERE id = ?", (asset_id,)).fetchone()
                if asset is None or not (self.media_dir / asset["filename"]).is_file():
                    raise StudioConflict("This revision refers to missing source media.")
            message = (
                "Timeline-Änderung rückgängig gemacht." if direction == "undo"
                else "Timeline-Änderung wiederhergestellt."
            )
            self._write_timeline(conn, project_id, revision, entry["data"], "editor", message)
            conn.execute("DELETE FROM timeline_history WHERE id = ?", (entry["id"],))
            conn.execute(
                "INSERT INTO timeline_history (project_id, direction, data) VALUES (?, ?, ?)",
                (project_id, opposite, current["data"]),
            )
        return {"revision": revision + 1}

    def _event(self, conn: sqlite3.Connection, project_id: str, agent: str, kind: str, message: str) -> None:
        conn.execute(
            "INSERT INTO events (project_id, ts, agent, kind, message) VALUES (?,?,?,?,?)",
            (project_id, _now(), agent, kind, message),
        )

    # -- Timeline ---------------------------------------------------------

    def timeline(self, project_id: str) -> dict[str, Any]:
        project = self.get_project(project_id)
        with self._connect() as conn:
            conn.execute("BEGIN")
            timeline, revision = self._timeline(conn, project_id)
            history = {
                row["direction"] for row in conn.execute(
                    "SELECT DISTINCT direction FROM timeline_history WHERE project_id = ?", (project_id,),
                )
            }
        assets = {item["asset_id"]: item for item in self.list_assets()}
        clips = []
        for clip in sorted(timeline.clips.values(), key=lambda item: item["start_frame"]):
            resolved = assets.get(clip["asset_id"])
            clips.append(
                {
                    **clip,
                    "asset": resolved,
                    "asset_missing": resolved is None,
                }
            )
        total = timeline.total_frames()
        return {
            "project_id": project_id,
            "revision": revision,
            "history": {"undo": "undo" in history, "redo": "redo" in history},
            "width": project["width"],
            "height": project["height"],
            "fps": project["fps"],
            "tracks": list(timeline.tracks.values()),
            "clips": clips,
            "transitions": sorted(
                timeline.transitions.values(), key=lambda item: item.get("cut_frame", 0)
            ),
            "problems": timeline.validate(),
            "duration_frames": total,
            "render_duration_frames": timeline.render_duration_frames(),
            "duration_s": round(total / project["fps"], 3) if project["fps"] else 0,
            "render_duration_s": round(
                timeline.render_duration_frames() / project["fps"], 3
            ) if project["fps"] else 0,
        }

    def add_track(self, project_id: str, track_type: str, name: str) -> dict[str, Any]:
        with self._lock, self._connect() as conn:
            timeline, revision = self._timeline(conn, project_id)
            try:
                track_id = timeline.add_track(track_type, name)
            except ValueError as exc:
                raise StudioConflict(str(exc)) from exc
            self._save(conn, project_id, timeline, revision, "editor", f"Spur „{name}“ hinzugefügt.")
        return {"track_id": track_id, "revision": revision + 1}

    def add_clip(
        self,
        project_id: str,
        track_id: str,
        asset_id: str,
        start_frame: int,
        duration_frames: int,
        source_in_frame: int = 0,
        gain_db: float = 0.0,
    ) -> dict[str, Any]:
        project = self.get_project(project_id)
        self._validate_clip_media(asset_id, source_in_frame, duration_frames, project["fps"])
        with self._lock, self._connect() as conn:
            timeline, revision = self._timeline(conn, project_id)
            try:
                clip_id = timeline.insert_clip(
                    track_id,
                    asset_id,
                    start_frame,
                    duration_frames,
                    source_in_frame=source_in_frame,
                    gain_db=gain_db,
                )
            except ValueError as exc:
                raise StudioConflict(str(exc)) from exc
            self._save(
                conn, project_id, timeline, revision, "editor",
                f"Clip auf Spur gelegt ({start_frame}–{start_frame + duration_frames} Frames, "
                f"In-Point {source_in_frame}, {gain_db:+.1f} dB).",
            )
        return {"clip_id": clip_id, "revision": revision + 1}

    def place_narration(
        self, project_id: str, asset_id: str, expected_revision: int,
        *, replace_asset_ids: set[str] | None = None, fit_picture: bool = False,
    ) -> dict[str, Any]:
        """Place narration and align a straight-cut Studio picture to it.

        With ``fit_picture`` a storyboard of directly abutting shots without
        transitions is retimed proportionally, so every shot keeps its order
        and relative place while the sequence ends exactly with the voiceover.
        Hand-edited pictures (gaps, stacked video tracks, transitions) and
        motion shots that cannot be stretched keep their cuts, and the
        narration is trimmed to the picture as before. One Undo restores
        picture and audio together; a previous narration take is replaced in
        the same snapshot.
        """
        project = self.get_project(project_id)
        asset = self._asset_row(asset_id)
        if asset["kind"] != "audio":
            raise StudioConflict("Narration needs an imported audio asset.")
        fps = int(project["fps"])
        with self._lock, self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            timeline, revision = self._timeline(conn, project_id)
            if revision != expected_revision:
                raise StudioConflict("The sequence changed. Load its latest revision and retry.")
            asset_frames = math.floor(float(asset["duration_s"]) * fps + 1e-6)
            sequence_frames = timeline.render_duration_frames() or timeline.total_frames()
            fit: dict[str, Any] | None = None
            fit_skipped: str | None = None
            if fit_picture and asset_frames > 0:
                fit, fit_skipped = self._retime_straight_cut(conn, timeline, asset_frames, fps)
                if fit:
                    sequence_frames = asset_frames
            duration = asset_frames if sequence_frames <= 0 else min(asset_frames, sequence_frames)
            if duration <= 0:
                raise StudioConflict("The narration is shorter than one frame at this frame rate.")
            replaced_assets = set(replace_asset_ids or ())
            replaced_assets.discard(asset_id)
            if replaced_assets:
                stale = [
                    clip_id for clip_id, clip in timeline.clips.items()
                    if clip["asset_id"] in replaced_assets
                    and timeline.tracks[clip["track_id"]]["track_type"] == "audio"
                ]
                # Regeneration replaces every earlier take of this draft in
                # the same snapshot, so one Undo restores the previous state.
                for clip_id in stale:
                    timeline.remove_clip(clip_id)

            def free(track: dict[str, Any]) -> bool:
                for clip_id in track["clips"]:
                    clip = timeline.clips.get(clip_id)
                    if clip is None:
                        continue
                    if clip["start_frame"] < duration and clip["start_frame"] + clip["duration_frames"] > 0:
                        return False
                return True

            audio_tracks = [item for item in timeline.tracks.values() if item["track_type"] == "audio"]
            track = next((item for item in audio_tracks if free(item)), None)
            created_track = track is None
            if track is None:
                track_id = timeline.add_track("audio", f"A{len(audio_tracks) + 1} — Narration")
            else:
                track_id = track["track_id"]
            clip_id = timeline.insert_clip(track_id, asset_id, 0, duration)
            sequence_frames = timeline.render_duration_frames() or timeline.total_frames()
            message = (
                f"Narration placed on the audio track (0–{duration} Frames, "
                f"{asset_frames - duration} Frames an den Bildschnitt angepasst)."
            )
            if fit:
                message = (
                    f"Narration placed on the audio track (0–{duration} Frames). Picture retimed "
                    f"from {fit['from_frames']} to {fit['to_frames']} Frames to match the voiceover."
                )
            self._save(conn, project_id, timeline, revision, "narrator", message)
        return {
            "revision": revision + 1,
            "clip_id": clip_id,
            "track_id": track_id,
            "created_track": created_track,
            "duration_frames": duration,
            "trimmed_frames": max(0, asset_frames - duration),
            "sequence_frames": sequence_frames,
            "fit": fit,
            "fit_skipped": fit_skipped,
        }

    def _retime_straight_cut(
        self, conn: sqlite3.Connection, timeline: MultitrackTimelineEngine,
        target_frames: int, fps: int,
    ) -> tuple[dict[str, Any] | None, str | None]:
        """Scale one straight-cut picture to ``target_frames`` without losing a cut.

        Only a single video track whose clips start at frame zero and abut
        exactly is retimed; transitions, gaps and stacked tracks mean the
        picture was edited by hand and stays untouched. Every new shot keeps
        at least ``MIN_CUT_FRAMES`` and video clips may not exceed their source.
        """
        if timeline.transitions:
            return None, "The picture has a transition; its cuts stay untouched."
        video_tracks = {
            track_id for track_id, track in timeline.tracks.items()
            if track["track_type"] == "video"
        }
        used = {clip["track_id"] for clip in timeline.clips.values()}
        picture_tracks = used & video_tracks
        if not picture_tracks:
            return None, None
        if len(picture_tracks) != 1:
            return None, "Only a single straight-cut picture track can follow the voiceover."
        clips = sorted(
            (clip for clip in timeline.clips.values() if clip["track_id"] in video_tracks),
            key=lambda item: item["start_frame"],
        )
        starts: list[int] = []
        cursor = 0
        for clip in clips:
            if clip["start_frame"] != cursor:
                return None, "The picture has gaps or overlaps; its cuts stay untouched."
            starts.append(cursor)
            cursor += clip["duration_frames"]
        total = cursor
        if total == target_frames:
            return None, None
        if total <= 0 or target_frames < len(clips) * MIN_CUT_FRAMES:
            return None, TOO_SHORT_FOR_SHOTS
        cuts = [round(start * target_frames / total) for start in starts] + [target_frames]
        for index in range(1, len(cuts) - 1):
            cuts[index] = max(cuts[index], cuts[index - 1] + 1)
        durations = [cuts[index + 1] - cuts[index] for index in range(len(clips))]
        if min(durations) < MIN_CUT_FRAMES:
            return None, TOO_SHORT_FOR_SHOTS
        for clip, duration in zip(clips, durations, strict=True):
            row = conn.execute(
                "SELECT kind, duration_s FROM assets WHERE id = ?", (clip["asset_id"],),
            ).fetchone()
            if row is None:
                return None, "The picture refers to missing media."
            if row["kind"] != "image":
                available = math.floor(float(row["duration_s"]) * fps + 1e-6)
                if int(clip.get("source_in_frame", 0)) + duration > available:
                    return None, "A motion shot is shorter than its share of the voiceover."
        for index, (clip, duration) in enumerate(zip(clips, durations, strict=True)):
            timeline.move_clip(clip["clip_id"], cuts[index])
            timeline.trim_clip(clip["clip_id"], duration)
        return {"from_frames": total, "to_frames": target_frames}, None

    def place_storyboard(self, project_id: str, expected_revision: int, shots: list[tuple[str, int]]) -> dict[str, int]:
        with self._lock, self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            timeline, revision = self._timeline(conn, project_id)
            data = timeline.to_dict()
            if revision != expected_revision or data["clips"]:
                raise StudioConflict("The sequence changed while building the storyboard.")
            track = next(item for item in data["tracks"] if item["track_type"] == "video")
            start = 0
            for asset_id, duration in shots:
                timeline.insert_clip(track["track_id"], asset_id, start, duration)
                start += duration
            self._save(
                conn, project_id, timeline, revision, "cinematographer",
                f"Placed {len(shots)} storyboard shots from the production draft.",
            )
        return {"revision": revision + 1, "shots": len(shots), "duration_frames": start}

    def update_clip(self, project_id: str, clip_id: str, changes: dict[str, Any]) -> dict[str, Any]:
        project = self.get_project(project_id)
        with self._lock, self._connect() as conn:
            timeline, revision = self._timeline(conn, project_id)
            existing = timeline.get_clip(clip_id)
            source_in = int(changes.get("source_in_frame", existing.get("source_in_frame", 0)))
            duration = int(changes.get("duration_frames", existing["duration_frames"]))
            self._validate_clip_media(existing["asset_id"], source_in, duration, project["fps"])
            try:
                if "start_frame" in changes:
                    timeline.move_clip(clip_id, int(changes["start_frame"]))
                if "duration_frames" in changes:
                    timeline.trim_clip(clip_id, int(changes["duration_frames"]))
                if "source_in_frame" in changes:
                    timeline.set_clip_source_in(clip_id, int(changes["source_in_frame"]))
                if "gain_db" in changes:
                    timeline.set_clip_gain(clip_id, float(changes["gain_db"]))
            except (ValueError, KeyError) as exc:
                raise StudioConflict(str(exc)) from exc
            clip = timeline.get_clip(clip_id)
            self._save(
                conn, project_id, timeline, revision, "editor",
                f"Clip aktualisiert: Start {clip['start_frame']}, Dauer {clip['duration_frames']} Frames, "
                f"In-Point {clip.get('source_in_frame', 0)}, {clip.get('gain_db', 0):+.1f} dB.",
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

    def replace_visual(
        self, project_id: str, clip_id: str, asset_id: str, revision: int, source_in: int, *, agent: str = "editor",
    ) -> dict:
        with self._lock, self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            project = self.get_project(project_id)
            timeline, current = self._timeline(conn, project_id)
            if current != revision:
                raise StudioConflict("The sequence changed. Load its latest revision and retry.")
            if clip_id not in timeline.clips:
                raise StudioNotFound(clip_id)
            clip = timeline.get_clip(clip_id)
            asset = self._asset_row(asset_id)
            if timeline.tracks[clip["track_id"]]["track_type"] != "video" or asset["kind"] not in {"image", "video"}:
                raise StudioConflict("Choose an image or video for a clip on a visual track.")
            if asset["kind"] == "image" and source_in:
                raise StudioConflict("A still image starts at source frame zero.")
            self._validate_clip_media(asset_id, source_in, clip["duration_frames"], project["fps"])
            if clip["asset_id"] == asset_id and clip["source_in_frame"] == source_in:
                return {"clip": clip, "revision": current}
            clip["asset_id"] = asset_id
            clip["source_in_frame"] = source_in
            self._save(conn, project_id, timeline, current, agent, f"Replaced media with {asset['name']}.")
        return {"clip": clip, "revision": current + 1}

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

    def delete_transition(self, project_id: str, transition_id: str) -> dict[str, Any]:
        with self._lock, self._connect() as conn:
            timeline, revision = self._timeline(conn, project_id)
            try:
                timeline.remove_transition(transition_id)
            except ValueError as exc:
                raise StudioConflict(str(exc)) from exc
            self._save(conn, project_id, timeline, revision, "editor", "Übergang entfernt.")
        return {"revision": revision + 1}

    # -- Events / Revisionen ---------------------------------------------

    def events(
        self, project_id: str, since_id: int = 0, limit: int = 100, *, recent: bool = False
    ) -> list[dict[str, Any]]:
        with self._connect() as conn:
            query = (
                "SELECT * FROM events WHERE project_id = ? AND id > ? ORDER BY id DESC LIMIT ?"
                if recent
                else "SELECT * FROM events WHERE project_id = ? AND id > ? ORDER BY id ASC LIMIT ?"
            )
            rows = conn.execute(query, (project_id, since_id, limit)).fetchall()
        if recent:
            rows.reverse()
        return [dict(row) for row in rows]

    def revisions(self, project_id: str) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM events WHERE project_id = ? AND kind = 'revision' ORDER BY id DESC LIMIT 50",
                (project_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    # -- Render -----------------------------------------------------------

    def start_render(self, project_id: str, *, expected_revision: int | None = None) -> dict[str, Any]:
        self._ensure_storage_ready()
        with self._lock, self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            project = self.get_project(project_id)
            timeline, revision = self._timeline(conn, project_id)
            if expected_revision is not None and (expected_revision != revision or not timeline.clips):
                raise StudioConflict("Render requires the latest revision of a nonempty timeline.")
            required = self.storage.estimate_render_bytes(
                width=project["width"], height=project["height"], fps=project["fps"],
                duration_s=timeline.render_duration_frames() / project["fps"],
            )
            preflight = self.storage.preflight(required, category="renders")
            if not preflight["ok"]:
                raise StorageInsufficient(
                    "Render wegen zu wenig freiem Speicher nicht gestartet: " + preflight["message"], preflight,
                )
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
            thread = threading.Thread(
                target=self._render_worker, args=(render_id, project, timeline, revision), daemon=True
            )
            self._threads[render_id] = thread
            thread.start()
        return self.get_render(render_id)

    def _render_worker(
        self, render_id: str, project: dict[str, Any], timeline: MultitrackTimelineEngine, revision: int,
    ) -> None:
        project_id = project["id"]
        try:
            with self._lock, self._connect() as conn:
                conn.execute("UPDATE renders SET status = 'running' WHERE id = ?", (render_id,))
            out = self.render_dir / f"{render_id}.mp4"
            meta = render_timeline(
                timeline,
                self._media_assets(),
                out,
                width=int(project["width"]),
                height=int(project["height"]),
                fps=int(project["fps"]),
                project_meta={"id": project_id, "title": project["title"]},
            )
            meta["timeline_revision"] = revision
            meta["project_updated_at"] = project["updated_at"]
            with self._lock, self._connect() as conn:
                conn.execute(
                    "UPDATE renders SET status = 'done', path = ?, finished_at = ?, meta = ? WHERE id = ?",
                    (meta["path"], _now(), json.dumps(meta, ensure_ascii=False), render_id),
                )
                self._event(
                    conn, project_id, "editor", "render",
                    f"Render abgeschlossen: {meta['duration_s']}s, {meta['clips']} Clips, "
                    f"{meta['transitions']} Dissolve, Audio={meta['audio']}.",
                )
        except Exception as exc:  # noqa: BLE001 - Fehler wird gespeichert und gezeigt
            with self._lock, self._connect() as conn:
                conn.execute(
                    "UPDATE renders SET status = 'failed', error = ?, finished_at = ? WHERE id = ?",
                    (str(exc)[:1000], _now(), render_id),
                )
                self._event(
                    conn, project_id, "editor", "render",
                    f"Render fehlgeschlagen: {type(exc).__name__}",
                )

    def get_render(self, render_id: str) -> dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM renders WHERE id = ?", (render_id,)).fetchone()
        if row is None:
            raise StudioNotFound(render_id)
        data = dict(row)
        data["meta"] = json.loads(data["meta"]) if data.get("meta") else None
        if data.get("path"):
            data["url"] = f"/studio-media/{Path(data['path']).name}"
        poster_file = (data.get("meta") or {}).get("poster_file")
        data["poster_url"] = f"/studio-media/{quote(str(poster_file))}" if poster_file else None
        return data

    def latest_render(self, project_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT id FROM renders WHERE project_id = ? ORDER BY started_at DESC LIMIT 1",
                (project_id,),
            ).fetchone()
        return self.get_render(row["id"]) if row else None

    def recent_render_previews(self) -> list[dict[str, str]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT renders.id, renders.path, projects.title "
                "FROM renders JOIN projects ON projects.id = renders.project_id "
                "WHERE renders.status = 'done' AND renders.path IS NOT NULL "
                "ORDER BY renders.finished_at DESC LIMIT 30"
            ).fetchall()
        return [
            {"id": row["id"], "name": row["title"], "url": f"/studio-media/{quote(Path(row['path']).name)}"}
            for row in rows
            if Path(row["path"]).is_file()
        ]

    # -- Produktionen -----------------------------------------------------

    def productions(self) -> list[dict[str, Any]]:
        manifest = PRODUCTIONS_DIR / "productions.json"
        if not manifest.exists():
            return []
        try:
            payload = json.loads(manifest.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return []
        items = payload if isinstance(payload, list) else payload.get("productions", [])
        result = []
        for item in items:
            quality = item.get("quality") or {}
            raw_path = quality.get("path") or item.get("path") or quality.get("file") or ""
            name = Path(str(raw_path).replace("\\", "/")).name
            media_path = PRODUCTIONS_DIR / name if name else None
            available = bool(media_path and media_path.is_file())
            result.append(
                {
                    **item,
                    "file": name or None,
                    "declared_path": raw_path or None,
                    "duration_s": quality.get("duration_s"),
                    "available": available,
                    "url": f"/production-media/{quote(name)}" if available and name else None,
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
        assets = self.list_assets()
        return {
            "status": "online",
            "version": VERSION,
            "renderer": "ffmpeg-timeline",
            "media_engine": True,
            "projects": len(projects),
            "current_project": projects[0]["id"] if projects else None,
            "providers_total": len(providers),
            "providers_connected": len(connected),
            "runtime": runtime,
            "assets": len(assets),
            "video_assets": sum(1 for item in assets if item["kind"] == "video"),
            "audio_assets": sum(1 for item in assets if item["kind"] == "audio"),
            "storage": self.storage.summary(include_categories=False),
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
            "assets": [
                item
                for asset_id in {
                    clip["asset_id"] for clip in timeline["clips"] if clip.get("asset")
                }
                for item in [next(a for a in self.list_assets() if a["asset_id"] == asset_id)]
            ],
            "exported_at": _now(),
            "note": "Projektmanifest; keine Medieninhalte.",
        }
