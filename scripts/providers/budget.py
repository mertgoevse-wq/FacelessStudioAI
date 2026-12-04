"""Budget Manager für hierarchische Budgets und atomare Reservierungen.
"""

from __future__ import annotations

import sqlite3
import uuid
from typing import Any


class BudgetManager:
    """Verwaltet Budgets und atomare Kostenreservierungen in SQLite."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn
        self._init_db()

    def _init_db(self) -> None:
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS budgets (
                scope TEXT PRIMARY KEY,
                limit_usd REAL NOT NULL,
                spent_usd REAL DEFAULT 0.0,
                reserved_usd REAL DEFAULT 0.0
            )
            """
        )
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS budget_reservations (
                reservation_id TEXT PRIMARY KEY,
                scope TEXT NOT NULL,
                estimated_usd REAL NOT NULL,
                status TEXT NOT NULL
            )
            """
        )
        self.conn.commit()

    def set_budget(self, scope: str, limit_usd: float) -> None:
        self.conn.execute(
            """
            INSERT INTO budgets (scope, limit_usd, spent_usd, reserved_usd)
            VALUES (?, ?, 0.0, 0.0)
            ON CONFLICT(scope) DO UPDATE SET limit_usd = excluded.limit_usd
            """,
            (scope, limit_usd),
        )
        self.conn.commit()

    def get_status(self, scope: str) -> dict[str, float]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT limit_usd, spent_usd, reserved_usd FROM budgets WHERE scope = ?", (scope,))
        row = cursor.fetchone()
        if not row:
            return {"limit_usd": 0.0, "spent_usd": 0.0, "reserved_usd": 0.0}
        return {"limit_usd": row[0], "spent_usd": row[1], "reserved_usd": row[2]}

    def reserve(self, scope: str, estimated_usd: float) -> str:
        reservation_id = str(uuid.uuid4())
        self.conn.execute(
            """
            UPDATE budgets SET reserved_usd = reserved_usd + ? WHERE scope = ?
            """,
            (estimated_usd, scope),
        )
        self.conn.execute(
            """
            INSERT INTO budget_reservations (reservation_id, scope, estimated_usd, status)
            VALUES (?, ?, ?, 'reserved')
            """,
            (reservation_id, scope, estimated_usd),
        )
        self.conn.commit()
        return reservation_id

    def commit(self, reservation_id: str, actual_usd: float) -> None:
        cursor = self.conn.cursor()
        cursor.execute("SELECT scope, estimated_usd FROM budget_reservations WHERE reservation_id = ? AND status = 'reserved'", (reservation_id,))
        row = cursor.fetchone()
        if not row:
            raise ValueError(f"Ungültige oder bereits abgeschlossene Reservierung: {reservation_id}")
        scope, estimated_usd = row[0], row[1]

        self.conn.execute(
            """
            UPDATE budgets SET reserved_usd = reserved_usd - ?, spent_usd = spent_usd + ? WHERE scope = ?
            """,
            (estimated_usd, actual_usd, scope),
        )
        self.conn.execute(
            """
            UPDATE budget_reservations SET status = 'committed' WHERE reservation_id = ?
            """,
            (reservation_id,),
        )
        self.conn.commit()
