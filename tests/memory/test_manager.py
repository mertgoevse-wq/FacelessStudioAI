"""Unit tests for Memory Manager and SQLite-Vec schema (M2A.7).
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from scripts.memory.manager import MemoryManager


def test_memory_manager_init(tmp_path: Path):
    db_path = tmp_path / "memory_test.db"
    manager = MemoryManager(db_path=db_path)
    assert manager is not None
    assert db_path.exists()

    # Verify entities table exists
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='entities';")
    assert cursor.fetchone() is not None
    conn.close()


def test_add_and_get_entity(tmp_path: Path):
    db_path = tmp_path / "memory_test.db"
    manager = MemoryManager(db_path=db_path)

    entity_id = manager.add_entity("Project Alpha", "project", {"status": "active"})
    assert entity_id is not None

    entity = manager.get_entity(entity_id)
    assert entity is not None
    assert entity["name"] == "Project Alpha"
    assert entity["entity_type"] == "project"
    assert entity["metadata"]["status"] == "active"


def test_add_relation(tmp_path: Path):
    db_path = tmp_path / "memory_test.db"
    manager = MemoryManager(db_path=db_path)

    id1 = manager.add_entity("Agent A", "agent", {})
    id2 = manager.add_entity("Tool B", "tool", {})

    manager.add_relation(id1, id2, "uses", 1.0)
    relations = manager.get_relations(id1)
    assert len(relations) == 1
    assert relations[0]["target_id"] == id2
    assert relations[0]["relation_type"] == "uses"
