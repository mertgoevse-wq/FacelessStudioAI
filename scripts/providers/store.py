"""SQLite-Persistenz für nicht-geheime Provider-Daten.

Enthält ausschließlich Konfiguration, Modell-Metadaten, Einstellungen und
Ereignisprotokolle. API-Keys werden hier niemals im Klartext abgelegt —
dafür ist :mod:`providers.credentials` zuständig.
"""

from __future__ import annotations

import json
import sqlite3
import threading
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

_SCHEMA = """
CREATE TABLE IF NOT EXISTS providers (
    provider_id    TEXT PRIMARY KEY,
    preset_id      TEXT NOT NULL,
    display_name   TEXT NOT NULL,
    protocol       TEXT NOT NULL,
    base_url       TEXT NOT NULL,
    auth_style     TEXT NOT NULL DEFAULT 'bearer',
    extra          TEXT NOT NULL DEFAULT '{}',
    enabled        INTEGER NOT NULL DEFAULT 1,
    selected_model TEXT,
    created_at     TEXT NOT NULL,
    updated_at     TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS provider_models (
    provider_id  TEXT NOT NULL,
    model_id     TEXT NOT NULL,
    capabilities TEXT NOT NULL DEFAULT '{}',
    metadata     TEXT NOT NULL DEFAULT '{}',
    capability_evidence TEXT NOT NULL DEFAULT '{}',
    discovered_at TEXT NOT NULL,
    PRIMARY KEY (provider_id, model_id)
);

CREATE TABLE IF NOT EXISTS model_roles (
    provider_id TEXT NOT NULL,
    model_id    TEXT NOT NULL,
    role        TEXT NOT NULL,
    source      TEXT NOT NULL DEFAULT 'metadata',
    updated_at  TEXT NOT NULL,
    PRIMARY KEY (provider_id, model_id, role)
);

CREATE INDEX IF NOT EXISTS model_roles_role ON model_roles(role, provider_id, model_id);

CREATE TABLE IF NOT EXISTS credentials (
    provider_id TEXT PRIMARY KEY,
    ciphertext  BLOB NOT NULL,
    hint        TEXT NOT NULL,
    updated_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS settings (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS events (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    provider_id TEXT,
    kind        TEXT NOT NULL,
    message     TEXT NOT NULL,
    created_at  TEXT NOT NULL
);
"""


def _now() -> str:
    return datetime.now(UTC).isoformat()


class SQLiteStore:
    """Kapselt alle nicht-geheimen Studio-Einstellungen in einer SQLite-DB.

    Jeder Thread erhält eine eigene SQLite-Verbindung. Der Produktions-Worker
    startet mehrere Rollen gleichzeitig; eine geteilte Verbindung führte dort
    zu ``sqlite3.InterfaceError``. Das Schema wird einmal auf der
    Initialisierungsverbindung angelegt.
    """

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._local = threading.local()
        self._connection.executescript(_SCHEMA)
        self._migrate()
        self._connection.commit()

    @property
    def _connection(self) -> sqlite3.Connection:
        connection = getattr(self._local, "connection", None)
        if connection is None:
            connection = sqlite3.connect(
                str(self.db_path), check_same_thread=False, timeout=30
            )
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA busy_timeout = 30000")
            self._local.connection = connection
        return connection

    def _migrate(self) -> None:
        """Ergänzt Spalten in bestehenden Datenbanken ohne Datenverlust."""
        columns = {
            row["name"]
            for row in self._connection.execute(
                "PRAGMA table_info(provider_models)"
            ).fetchall()
        }
        if "capability_evidence" not in columns:
            self._connection.execute(
                "ALTER TABLE provider_models ADD COLUMN "
                "capability_evidence TEXT NOT NULL DEFAULT '{}'"
            )

    def close(self) -> None:
        connection = getattr(self._local, "connection", None)
        if connection is not None:
            connection.close()
            del self._local.connection

    # -- Provider ---------------------------------------------------------

    def upsert_provider(
        self,
        *,
        provider_id: str,
        preset_id: str,
        display_name: str,
        protocol: str,
        base_url: str,
        auth_style: str = "bearer",
        extra: dict[str, Any] | None = None,
    ) -> None:
        now = _now()
        extra_json = json.dumps(extra or {}, ensure_ascii=False)
        existing = self.get_provider(provider_id)
        if existing is None:
            self._connection.execute(
                """INSERT INTO providers
                   (provider_id, preset_id, display_name, protocol, base_url,
                    auth_style, extra, enabled, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?, ?)""",
                (provider_id, preset_id, display_name, protocol, base_url,
                 auth_style, extra_json, now, now),
            )
        else:
            self._connection.execute(
                """UPDATE providers
                   SET preset_id = ?, display_name = ?, protocol = ?, base_url = ?,
                       auth_style = ?, extra = ?, updated_at = ?
                   WHERE provider_id = ?""",
                (preset_id, display_name, protocol, base_url, auth_style,
                 extra_json, now, provider_id),
            )
        self._connection.commit()

    def get_provider(self, provider_id: str) -> dict[str, Any] | None:
        row = self._connection.execute(
            "SELECT * FROM providers WHERE provider_id = ?", (provider_id,)
        ).fetchone()
        return self._provider_row_to_dict(row) if row else None

    def list_providers(self) -> list[dict[str, Any]]:
        rows = self._connection.execute(
            "SELECT * FROM providers ORDER BY display_name"
        ).fetchall()
        return [self._provider_row_to_dict(row) for row in rows]

    def set_enabled(self, provider_id: str, enabled: bool) -> None:
        self._connection.execute(
            "UPDATE providers SET enabled = ?, updated_at = ? WHERE provider_id = ?",
            (1 if enabled else 0, _now(), provider_id),
        )
        self._connection.commit()

    def set_selected_model(self, provider_id: str, model_id: str | None) -> None:
        self._connection.execute(
            "UPDATE providers SET selected_model = ?, updated_at = ? WHERE provider_id = ?",
            (model_id, _now(), provider_id),
        )
        self._connection.commit()

    def delete_provider(self, provider_id: str) -> None:
        self._connection.execute("DELETE FROM provider_models WHERE provider_id = ?", (provider_id,))
        self._connection.execute("DELETE FROM model_roles WHERE provider_id = ?", (provider_id,))
        self._connection.execute("DELETE FROM credentials WHERE provider_id = ?", (provider_id,))
        self._connection.execute("DELETE FROM providers WHERE provider_id = ?", (provider_id,))
        self._connection.commit()

    @staticmethod
    def _provider_row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
        data = dict(row)
        data["extra"] = json.loads(data.get("extra") or "{}")
        data["enabled"] = bool(data.get("enabled"))
        return data

    # -- Modelle ----------------------------------------------------------

    def replace_models(self, provider_id: str, models: list[dict[str, Any]]) -> None:
        now = _now()
        previous = {
            row["model_id"]: row for row in self.list_models(provider_id)
        }
        with self._connection:
            self._connection.execute(
                "DELETE FROM provider_models WHERE provider_id = ?", (provider_id,)
            )
            for model in models:
                model_id = model["model_id"]
                old = previous.get(model_id) or {}
                # Discovery is not a capability test. Preserve verified and
                # failed results across a catalog refresh; new models start
                # unverified.
                capabilities = json.dumps(
                    old.get("capabilities") or model.get("capabilities") or {},
                    ensure_ascii=False,
                )
                evidence = json.dumps(
                    old.get("capability_evidence") or {}, ensure_ascii=False
                )
                # A catalog refresh must not erase a real billing observation.
                # Pricing metadata is provider-supplied; observed costs are our
                # own evidence and win across discovery/restart.
                old_metadata = old.get("metadata")
                new_metadata = dict(model.get("metadata") or {})
                if isinstance(old_metadata, dict):
                    for cost_key in (
                        "observed_cost_usd",
                        "observed_cost_at",
                    ):
                        if cost_key in old_metadata:
                            new_metadata[cost_key] = old_metadata[cost_key]
                payload = {
                    k: v
                    for k, v in model.items()
                    if k not in ("model_id", "capabilities")
                }
                payload["metadata"] = new_metadata
                metadata = json.dumps(payload, ensure_ascii=False)
                self._connection.execute(
                    """INSERT OR REPLACE INTO provider_models
                       (provider_id, model_id, capabilities, metadata,
                        capability_evidence, discovered_at)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (provider_id, model_id, capabilities, metadata, evidence, now),
                )

    def add_model(self, provider_id: str, model_id: str) -> None:
        """Fügt ein einzelnes Modell hinzu, ohne den übrigen Katalog zu löschen."""
        self._connection.execute(
            """INSERT OR REPLACE INTO provider_models
               (provider_id, model_id, capabilities, metadata,
                capability_evidence, discovered_at)
               VALUES (?, ?, ?, '{}', '{}', ?)""",
            (provider_id, model_id, json.dumps({"text": "unverified"}), _now()),
        )
        self._connection.commit()

    def list_models(self, provider_id: str) -> list[dict[str, Any]]:
        rows = self._connection.execute(
            "SELECT * FROM provider_models WHERE provider_id = ? ORDER BY model_id",
            (provider_id,),
        ).fetchall()
        return [self._model_row_to_dict(row) for row in rows]

    # -- Rollen -----------------------------------------------------------

    def replace_model_roles(
        self, provider_id: str, assignments: list[tuple[str, str, str]]
    ) -> None:
        """Ersetzt die Rollenzuordnung eines Providers atomar.

        ``assignments`` enthält ``(model_id, role, source)``. Die Rollen
        entstehen ausschließlich aus Katalog-Metadaten; sie sind keine
        Aussage über Kosten oder tatsächliche Inferenzfähigkeit.
        """
        now = _now()
        with self._connection:
            self._connection.execute(
                "DELETE FROM model_roles WHERE provider_id = ?", (provider_id,)
            )
            self._connection.executemany(
                """INSERT OR REPLACE INTO model_roles
                   (provider_id, model_id, role, source, updated_at)
                   VALUES (?, ?, ?, ?, ?)""",
                [
                    (provider_id, model_id, role, source, now)
                    for model_id, role, source in assignments
                ],
            )

    def list_model_roles(
        self, provider_id: str, role: str | None = None, limit: int = 200
    ) -> list[dict[str, Any]]:
        if role:
            rows = self._connection.execute(
                "SELECT provider_id, model_id, role, source, updated_at "
                "FROM model_roles WHERE provider_id = ? AND role = ? "
                "ORDER BY model_id LIMIT ?",
                (provider_id, role, limit),
            ).fetchall()
        else:
            rows = self._connection.execute(
                "SELECT provider_id, model_id, role, source, updated_at "
                "FROM model_roles WHERE provider_id = ? "
                "ORDER BY role, model_id LIMIT ?",
                (provider_id, limit),
            ).fetchall()
        return [dict(row) for row in rows]

    def list_role_candidates(self, role: str, limit: int = 200) -> list[dict[str, Any]]:
        """Rollenkandidaten über alle aktiven Provider, ausgewähltes Modell zuerst."""
        rows = self._connection.execute(
            """SELECT r.provider_id, r.model_id, r.role, r.source, p.display_name,
                      p.selected_model
               FROM model_roles r
               JOIN providers p ON p.provider_id = r.provider_id
               WHERE r.role = ? AND p.enabled = 1
               ORDER BY CASE WHEN p.selected_model = r.model_id THEN 0 ELSE 1 END,
                        p.provider_id, r.model_id
               LIMIT ?""",
            (role, max(1, min(limit, 500))),
        ).fetchall()
        return [dict(row) for row in rows]

    def role_counts(self, provider_id: str) -> dict[str, int]:
        rows = self._connection.execute(
            "SELECT role, COUNT(*) AS count FROM model_roles "
            "WHERE provider_id = ? GROUP BY role ORDER BY role",
            (provider_id,),
        ).fetchall()
        return {row["role"]: row["count"] for row in rows}

    def role_matrix(self) -> list[dict[str, Any]]:
        rows = self._connection.execute(
            """SELECT r.provider_id, p.display_name, r.role, COUNT(*) AS count
               FROM model_roles r
               LEFT JOIN providers p ON p.provider_id = r.provider_id
               GROUP BY r.provider_id, r.role
               ORDER BY p.display_name, r.role"""
        ).fetchall()
        return [dict(row) for row in rows]

    def get_model(self, provider_id: str, model_id: str) -> dict[str, Any] | None:
        row = self._connection.execute(
            "SELECT * FROM provider_models WHERE provider_id = ? AND model_id = ?",
            (provider_id, model_id),
        ).fetchone()
        return self._model_row_to_dict(row) if row else None

    def mark_model_observed_cost(
        self, provider_id: str, model_id: str, cost_usd: float
    ) -> None:
        """Persistiert eine tatsächlich gemeldete Kostenbeobachtung.

        Ein Nullpreis in Discovery-Metadaten ist eine Anbieterangabe. Meldet
        die Antwort trotzdem Kosten, gewinnt dieser reale Beleg und das Modell
        wird für die strikte 0-EUR-Policy kostenpflichtig.
        """
        row = self._connection.execute(
            "SELECT metadata FROM provider_models "
            "WHERE provider_id = ? AND model_id = ?",
            (provider_id, model_id),
        ).fetchone()
        if row is None:
            raise KeyError(f"Unbekanntes Modell: {provider_id}/{model_id}")
        data = json.loads(row["metadata"] or "{}")
        metadata = dict(data.get("metadata") or {})
        metadata["observed_cost_usd"] = float(cost_usd)
        metadata["observed_cost_at"] = _now()
        data["metadata"] = metadata
        self._connection.execute(
            "UPDATE provider_models SET metadata = ? "
            "WHERE provider_id = ? AND model_id = ?",
            (
                json.dumps(data, ensure_ascii=False),
                provider_id,
                model_id,
            ),
        )
        self._connection.commit()

    def set_model_capability(
        self,
        provider_id: str,
        model_id: str,
        capability: str,
        status: str,
        detail: str = "",
    ) -> None:
        model = self.get_model(provider_id, model_id)
        if model is None:
            raise KeyError(f"Unbekanntes Modell: {provider_id}/{model_id}")
        capabilities = model["capabilities"]
        capabilities[capability] = status
        evidence = dict(model.get("capability_evidence") or {})
        evidence[capability] = {
            "status": status,
            "checked_at": _now(),
            "detail": (detail or "")[:500],
        }
        self._connection.execute(
            "UPDATE provider_models SET capabilities = ?, capability_evidence = ? "
            "WHERE provider_id = ? AND model_id = ?",
            (
                json.dumps(capabilities, ensure_ascii=False),
                json.dumps(evidence, ensure_ascii=False),
                provider_id,
                model_id,
            ),
        )
        self._connection.commit()

    @staticmethod
    def _model_row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
        data = json.loads(row["metadata"])
        data["model_id"] = row["model_id"]
        data["capabilities"] = json.loads(row["capabilities"] or "{}")
        data["capability_evidence"] = json.loads(
            row["capability_evidence"] or "{}"
        )
        data["discovered_at"] = row["discovered_at"]
        return data

    # -- Einstellungen ----------------------------------------------------

    def set_setting(self, key: str, value: str) -> None:
        self._connection.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )
        self._connection.commit()

    def get_setting(self, key: str, default: str | None = None) -> str | None:
        row = self._connection.execute(
            "SELECT value FROM settings WHERE key = ?", (key,)
        ).fetchone()
        return row["value"] if row else default

    # -- Ereignisse -------------------------------------------------------

    def append_event(self, provider_id: str | None, kind: str, message: str) -> None:
        self._connection.execute(
            "INSERT INTO events (provider_id, kind, message, created_at) VALUES (?, ?, ?, ?)",
            (provider_id, kind, message, _now()),
        )
        self._connection.commit()

    def list_events(self, provider_id: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
        if provider_id is None:
            rows = self._connection.execute(
                "SELECT * FROM events ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        else:
            rows = self._connection.execute(
                "SELECT * FROM events WHERE provider_id = ? ORDER BY id DESC LIMIT ?",
                (provider_id, limit),
            ).fetchall()
        return [dict(row) for row in rows]
