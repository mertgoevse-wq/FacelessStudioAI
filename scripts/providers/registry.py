"""Capability Registry für Modellfähigkeiten und Metadaten.
"""

from __future__ import annotations

import sqlite3
import json
from typing import Any


class CapabilityRegistry:
    """Verwaltet und speichert Modellfähigkeiten, Protokolle und Metadaten in SQLite."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn
        self._init_db()

    def _init_db(self) -> None:
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS model_capabilities (
                provider TEXT NOT NULL,
                account TEXT NOT NULL,
                model_id TEXT NOT NULL,
                protocol TEXT NOT NULL,
                is_local INTEGER NOT NULL,
                capabilities TEXT NOT NULL,
                context_capacity INTEGER,
                metadata TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (provider, account, model_id)
            )
            """
        )
        self.conn.commit()

    def register_model(
        self,
        *,
        provider: str,
        account: str,
        model_id: str,
        protocol: str,
        is_local: bool,
        capabilities: dict[str, Any],
        context_capacity: int | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        self.conn.execute(
            """
            INSERT OR REPLACE INTO model_capabilities
            (provider, account, model_id, protocol, is_local, capabilities, context_capacity, metadata, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            """,
            (
                provider,
                account,
                model_id,
                protocol,
                1 if is_local else 0,
                json.dumps(capabilities),
                context_capacity,
                json.dumps(metadata or {}),
            ),
        )
        self.conn.commit()

    def list_models(self) -> list[dict[str, Any]]:
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT provider, account, model_id, protocol, is_local, capabilities, context_capacity, metadata FROM model_capabilities"
        )
        rows = cursor.fetchall()
        models = []
        for r in rows:
            models.append(
                {
                    "provider": r[0],
                    "account": r[1],
                    "model_id": r[2],
                    "protocol": r[3],
                    "is_local": bool(r[4]),
                    "capabilities": json.loads(r[5]),
                    "context_capacity": r[6],
                    "metadata": json.loads(r[7]),
                }
            )
        return models
