"""Production Event System (Wave 1) — Persistent event bus and SSE/WebSocket notification broker.
"""

from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any


class ProductionEventBus:
    def __init__(self, db_path: str | Path = "output/events.db") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _init_db(self) -> None:
        conn = self._get_connection()
        try:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS production_events (
                    id TEXT PRIMARY KEY,
                    event_type TEXT NOT NULL,
                    agent_id TEXT,
                    task_id TEXT,
                    project_id TEXT,
                    artifact TEXT,
                    scene TEXT,
                    track TEXT,
                    status TEXT,
                    summary TEXT NOT NULL,
                    metadata TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """
            )
            conn.commit()
        finally:
            conn.close()

    def emit(
        self,
        event_type: str,
        agent_id: str | None = None,
        task_id: str | None = None,
        project_id: str | None = None,
        artifact: str | None = None,
        scene: str | None = None,
        track: str | None = None,
        status: str | None = None,
        summary: str = "",
        metadata: dict[str, Any] | None = None,
    ) -> str:
        event_id = str(uuid.uuid4())
        meta_json = json.dumps(metadata or {})
        conn = self._get_connection()
        try:
            conn.execute(
                """
                INSERT INTO production_events
                (id, event_type, agent_id, task_id, project_id, artifact, scene, track, status, summary, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    event_id,
                    event_type,
                    agent_id,
                    task_id,
                    project_id,
                    artifact,
                    scene,
                    track,
                    status,
                    summary,
                    meta_json,
                ),
            )
            conn.commit()
        finally:
            conn.close()
        return event_id

    def get_events(
        self,
        project_id: str | None = None,
        agent_id: str | None = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        conn = self._get_connection()
        try:
            query = "SELECT * FROM production_events"
            params: list[Any] = []
            conditions = []
            if project_id:
                conditions.append("project_id = ?")
                params.append(project_id)
            if agent_id:
                conditions.append("agent_id = ?")
                params.append(agent_id)

            if conditions:
                query += " WHERE " + " AND ".join(conditions)

            query += " ORDER BY created_at DESC LIMIT ?;"
            params.append(limit)

            cursor = conn.execute(query, params)
            rows = cursor.fetchall()
            results = []
            for row in rows:
                results.append({
                    "id": row["id"],
                    "event_type": row["event_type"],
                    "agent_id": row["agent_id"],
                    "task_id": row["task_id"],
                    "project_id": row["project_id"],
                    "artifact": row["artifact"],
                    "scene": row["scene"],
                    "track": row["track"],
                    "status": row["status"],
                    "summary": row["summary"],
                    "metadata": json.loads(row["metadata"] or "{}"),
                    "created_at": row["created_at"],
                })
            return results
        finally:
            conn.close()


class ProductionEvent:
    """Production Event Data Class für Kompatibilität mit Tests."""

    def __init__(
        self,
        id: str,
        event_type: str,
        agent_id: str | None = None,
        task_id: str | None = None,
        project_id: str | None = None,
        artifact: str | None = None,
        scene: str | None = None,
        track: str | None = None,
        status: str | None = None,
        summary: str = "",
        metadata: dict[str, Any] | None = None,
        created_at: str | None = None,
    ) -> None:
        self.id = id
        self.event_type = event_type
        self.agent_id = agent_id
        self.task_id = task_id
        self.project_id = project_id
        self.artifact = artifact
        self.scene = scene
        self.track = track
        self.status = status
        self.summary = summary
        self.metadata = metadata or {}
        self.created_at = created_at
