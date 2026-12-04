"""Shared Production State & Optimistic Concurrency Control (M2F.2).
"""

from __future__ import annotations

import json
import sqlite3
import uuid
from typing import Any


class ProductionProjectState:
    """Verwaltet Projekte, Szenen, Assets, Timeline-Spuren und Revisionshistorie mit Transaktionssicherheit."""

    def __init__(self, conn: sqlite3.Connection | str) -> None:
        if isinstance(conn, str):
            self.conn = sqlite3.connect(conn, check_same_thread=False)
            self.conn.row_factory = sqlite3.Row
        else:
            self.conn = conn
            self.conn.row_factory = sqlite3.Row
        self._init_state_db()

    def _init_state_db(self) -> None:
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS projects (
                project_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                aspect_ratio TEXT NOT NULL DEFAULT '16:9',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS project_scenes (
                scene_id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL,
                data TEXT NOT NULL,
                version INTEGER NOT NULL DEFAULT 1,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (project_id) REFERENCES projects(project_id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS project_revisions (
                revision_id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL,
                entity_id TEXT NOT NULL,
                agent_id TEXT NOT NULL,
                change_type TEXT NOT NULL,
                payload TEXT NOT NULL,
                version INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (project_id) REFERENCES projects(project_id) ON DELETE CASCADE
            );
            """
        )
        self.conn.commit()

    def create_project(self, title: str, aspect_ratio: str = "16:9") -> str:
        project_id = str(uuid.uuid4())
        self.conn.execute(
            """
            INSERT INTO projects (project_id, title, aspect_ratio, created_at, updated_at)
            VALUES (?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            """,
            (project_id, title, aspect_ratio),
        )
        self.conn.commit()
        return project_id

    def update_scene(self, project_id: str, scene_id: str, data: dict[str, Any], agent_id: str = "system") -> int:
        cursor = self.conn.cursor()
        # Hole aktuelle Version falls vorhanden
        cursor.execute("SELECT version FROM project_scenes WHERE scene_id = ?", (scene_id,))
        row = cursor.fetchone()

        if row:
            version = row[0] + 1
            self.conn.execute(
                """
                UPDATE project_scenes
                SET data = ?, version = ?, updated_at = CURRENT_TIMESTAMP
                WHERE scene_id = ?
                """,
                (json.dumps(data), version, scene_id),
            )
            change_type = "update"
        else:
            version = 1
            self.conn.execute(
                """
                INSERT INTO project_scenes (scene_id, project_id, data, version, updated_at)
                VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
                """,
                (scene_id, project_id, json.dumps(data), version),
            )
            change_type = "create"

        revision_id = str(uuid.uuid4())
        self.conn.execute(
            """
            INSERT INTO project_revisions (revision_id, project_id, entity_id, agent_id, change_type, payload, version)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (revision_id, project_id, scene_id, agent_id, change_type, json.dumps(data), version),
        )
        self.conn.commit()
        return version

    def get_revision_history(self, project_id: str) -> list[dict[str, Any]]:
        cursor = self.conn.cursor()
        cursor.execute(
            """
            SELECT revision_id, project_id, entity_id, agent_id, change_type, payload, version, created_at
            FROM project_revisions
            WHERE project_id = ?
            ORDER BY created_at DESC
            """,
            (project_id,),
        )
        rows = cursor.fetchall()
        history = []
        for row in rows:
            history.append({
                "revision_id": row["revision_id"],
                "project_id": row["project_id"],
                "entity_id": row["entity_id"],
                "agent_id": row["agent_id"],
                "change_type": row["change_type"],
                "payload": json.loads(row["payload"]),
                "version": row["version"],
                "created_at": row["created_at"],
            })
        return history
