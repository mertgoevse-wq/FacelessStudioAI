"""Dependency-aware Task Scheduler and Lifecycle Manager for Hybrid Agent Runtime (M2F.1).
"""

from __future__ import annotations

import json
import sqlite3
from typing import Any


class TaskScheduler:
    """Verwaltet Task-Abhängigkeiten, Ausführungsreihenfolge und Lifecycle für Agenten-Tasks."""

    def __init__(self, runtime: Any) -> None:
        self.runtime = runtime
        self.conn = runtime.conn
        self._init_scheduler_db()

    def _init_scheduler_db(self) -> None:
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS agent_task_dependencies (
                execution_id TEXT NOT NULL,
                depends_on_execution_id TEXT NOT NULL,
                PRIMARY KEY (execution_id, depends_on_execution_id)
            );
            """
        )
        self.conn.commit()

    def add_task(
        self,
        task_id: str,
        role: str,
        prompt: str,
        dependencies: list[str] | None = None,
    ) -> str:
        """Fügt einen Task hinzu und verknüpft optionale Abhängigkeiten."""
        # Registriere Agent falls noch nicht geschehen
        agent_id = f"agent_{role}"
        self.runtime.register_agent(agent_id, role, ["general"])

        execution_id = self.runtime.start_task(task_id, agent_id, prompt)
        # Status initial auf 'queued' setzen
        self.runtime.update_task_status(execution_id, "queued")

        if dependencies:
            cursor = self.conn.cursor()
            for dep_task_id in dependencies:
                # Finde execution_id für dep_task_id
                cursor.execute(
                    "SELECT execution_id FROM agent_tasks WHERE task_id = ? ORDER BY created_at DESC LIMIT 1",
                    (dep_task_id,),
                )
                row = cursor.fetchone()
                if row:
                    dep_exec_id = row[0]
                    self.conn.execute(
                        """
                        INSERT OR IGNORE INTO agent_task_dependencies (execution_id, depends_on_execution_id)
                        VALUES (?, ?)
                        """,
                        (execution_id, dep_exec_id),
                    )
            self.conn.commit()
        return execution_id

    def update_task_status(self, execution_id: str, status: str, result: dict[str, Any] | None = None) -> None:
        self.runtime.update_task_status(execution_id, status, result)

    def get_ready_tasks(self) -> list[dict[str, Any]]:
        """Gibt alle Tasks zurück, deren Status 'queued' ist und deren Abhängigkeiten alle 'completed' sind."""
        cursor = self.conn.cursor()
        # Hole alle queued tasks
        cursor.execute(
            "SELECT execution_id, task_id, agent_id, prompt, status, result, created_at, updated_at FROM agent_tasks WHERE status = 'queued'"
        )
        queued_rows = cursor.fetchall()
        ready = []
        for row in queued_rows:
            exec_id = row[0]
            # Prüfe ob alle dependencies completed sind
            cursor.execute(
                """
                SELECT t.status FROM agent_task_dependencies d
                JOIN agent_tasks t ON d.depends_on_execution_id = t.execution_id
                WHERE d.execution_id = ?
                """,
                (exec_id,),
            )
            dep_statuses = [dep_row[0] for dep_row in cursor.fetchall()]
            if not dep_statuses or all(s == "completed" for s in dep_statuses):
                ready.append({
                    "execution_id": row[0],
                    "task_id": row[1],
                    "agent_id": row[2],
                    "prompt": row[3],
                    "status": row[4],
                    "result": json.loads(row[5]) if row[5] else None,
                    "created_at": row[6],
                    "updated_at": row[7],
                })
        return ready

    def get_task_graph(self) -> list[dict[str, Any]]:
        return self.runtime.list_tasks()

    def complete_task(self, task_id: str) -> None:
        """Markiert einen Task als completed."""
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT execution_id FROM agent_tasks WHERE task_id = ? ORDER BY created_at DESC LIMIT 1",
            (task_id,),
        )
        row = cursor.fetchone()
        if row:
            execution_id = row[0]
            self.runtime.update_task_status(execution_id, "completed")
