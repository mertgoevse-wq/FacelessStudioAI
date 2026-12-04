"""Persistent Hybrid Agent Runtime (M2C) für Multi-Agenten-Workflows.
"""

from __future__ import annotations

import json
import sqlite3
import uuid
from typing import Any


class HybridAgentRuntime:
    """Verwaltet Agenten, Rollen, Aufgaben und deren persistente Ausführung in SQLite."""

    def __init__(self, conn: sqlite3.Connection | str) -> None:
        if isinstance(conn, str):
            self.conn = sqlite3.connect(conn, check_same_thread=False)
            self.conn.row_factory = sqlite3.Row
        else:
            self.conn = conn
            self.conn.row_factory = sqlite3.Row
        self._init_db()

    def _init_db(self) -> None:
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS agents (
                agent_id TEXT PRIMARY KEY,
                role TEXT NOT NULL,
                capabilities TEXT NOT NULL,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS agent_tasks (
                execution_id TEXT PRIMARY KEY,
                task_id TEXT NOT NULL,
                agent_id TEXT NOT NULL,
                prompt TEXT NOT NULL,
                status TEXT NOT NULL,
                result TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        self.conn.commit()

    def register_agent(self, agent_id: str, role: str, capabilities: list[str]) -> None:
        self.conn.execute(
            """
            INSERT OR REPLACE INTO agents (agent_id, role, capabilities, updated_at)
            VALUES (?, ?, ?, CURRENT_TIMESTAMP)
            """,
            (agent_id, role, json.dumps(capabilities)),
        )
        self.conn.commit()

    def get_agent(self, agent_id: str) -> dict[str, Any] | None:
        cursor = self.conn.cursor()
        cursor.execute("SELECT agent_id, role, capabilities, updated_at FROM agents WHERE agent_id = ?", (agent_id,))
        row = cursor.fetchone()
        if not row:
            return None
        return {
            "agent_id": row[0],
            "role": row[1],
            "capabilities": json.loads(row[2]),
            "updated_at": row[3],
        }

    def start_task(self, task_id: str, agent_id: str, prompt: str) -> str:
        execution_id = str(uuid.uuid4())
        self.conn.execute(
            """
            INSERT INTO agent_tasks (execution_id, task_id, agent_id, prompt, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, 'running', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            """,
            (execution_id, task_id, agent_id, prompt),
        )
        self.conn.commit()
        return execution_id

    def update_task_status(self, execution_id: str, status: str, result: dict[str, Any] | None = None) -> None:
        result_json = json.dumps(result) if result is not None else None
        self.conn.execute(
            """
            UPDATE agent_tasks
            SET status = ?, result = ?, updated_at = CURRENT_TIMESTAMP
            WHERE execution_id = ?
            """,
            (status, result_json, execution_id),
        )
        self.conn.commit()

    def get_task_status(self, execution_id: str) -> dict[str, Any]:
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT execution_id, task_id, agent_id, prompt, status, result, created_at, updated_at FROM agent_tasks WHERE execution_id = ?",
            (execution_id,),
        )
        row = cursor.fetchone()
        if not row:
            raise ValueError(f"Ungültige Execution ID: {execution_id}")
        return {
            "execution_id": row[0],
            "task_id": row[1],
            "agent_id": row[2],
            "prompt": row[3],
            "status": row[4],
            "result": json.loads(row[5]) if row[5] else None,
            "created_at": row[6],
            "updated_at": row[7],
        }

    def list_tasks(self) -> list[dict[str, Any]]:
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT execution_id, task_id, agent_id, prompt, status, result, created_at, updated_at FROM agent_tasks"
        )
        rows = cursor.fetchall()
        tasks = []
        for row in rows:
            tasks.append(
                {
                    "execution_id": row[0],
                    "task_id": row[1],
                    "agent_id": row[2],
                    "prompt": row[3],
                    "status": row[4],
                    "result": json.loads(row[5]) if row[5] else None,
                    "created_at": row[6],
                    "updated_at": row[7],
                }
            )
        return tasks
