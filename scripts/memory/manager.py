"""Memory Manager (M2A.7 / M2J) — SQLite persistence, entities, relations, and vector storage.
"""

from __future__ import annotations

import json
import sqlite3
import uuid
from pathlib import Path
from typing import Any


class MemoryManager:
    def __init__(self, db_path: str | Path = "output/memory.db") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _init_db(self) -> None:
        schema_path = Path(__file__).parent / "schema.sql"
        if schema_path.exists():
            schema_sql = schema_path.read_text(encoding="utf-8")
            conn = self._get_connection()
            try:
                conn.executescript(schema_sql)
                conn.commit()
            finally:
                conn.close()

    def add_entity(self, name: str, entity_type: str, metadata: dict[Any, Any] | None = None) -> str:
        entity_id = str(uuid.uuid4())
        meta_json = json.dumps(metadata or {})
        conn = self._get_connection()
        try:
            conn.execute(
                "INSERT INTO entities (id, name, entity_type, metadata) VALUES (?, ?, ?, ?);",
                (entity_id, name, entity_type, meta_json),
            )
            conn.commit()
        finally:
            conn.close()
        return entity_id

    def get_entity(self, entity_id: str) -> dict[str, Any] | None:
        conn = self._get_connection()
        try:
            cursor = conn.execute("SELECT id, name, entity_type, metadata, created_at, updated_at FROM entities WHERE id = ?;", (entity_id,))
            row = cursor.fetchone()
            if not row:
                return None
            return {
                "id": row["id"],
                "name": row["name"],
                "entity_type": row["entity_type"],
                "metadata": json.loads(row["metadata"] or "{}"),
                "created_at": row["created_at"],
                "updated_at": row["updated_at"],
            }
        finally:
            conn.close()

    def add_relation(self, source_id: str, target_id: str, relation_type: str, weight: float = 1.0, metadata: dict[Any, Any] | None = None) -> str:
        relation_id = str(uuid.uuid4())
        meta_json = json.dumps(metadata or {})
        conn = self._get_connection()
        try:
            conn.execute(
                "INSERT INTO relations (id, source_id, target_id, relation_type, weight, metadata) VALUES (?, ?, ?, ?, ?, ?);",
                (relation_id, source_id, target_id, relation_type, weight, meta_json),
            )
            conn.commit()
        finally:
            conn.close()
        return relation_id

    def get_relations(self, source_id: str) -> list[dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                "SELECT id, source_id, target_id, relation_type, weight, metadata, created_at FROM relations WHERE source_id = ?;",
                (source_id,),
            )
            rows = cursor.fetchall()
            results = []
            for row in rows:
                results.append({
                    "id": row["id"],
                    "source_id": row["source_id"],
                    "target_id": row["target_id"],
                    "relation_type": row["relation_type"],
                    "weight": row["weight"],
                    "metadata": json.loads(row["metadata"] or "{}"),
                    "created_at": row["created_at"],
                })
            return results
        finally:
            conn.close()
