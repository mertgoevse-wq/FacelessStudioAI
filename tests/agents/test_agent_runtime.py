"""Tests für die Persistent Hybrid Agent Runtime (M2C).
"""

from __future__ import annotations

import sqlite3
import pytest
from pathlib import Path

from agents.runtime import HybridAgentRuntime


@pytest.fixture
def db_conn():
    conn = sqlite3.connect(":memory:")
    yield conn
    conn.close()


def test_agent_runtime_initialization(db_conn):
    runtime = HybridAgentRuntime(db_conn)
    runtime.register_agent("planner-1", "Planner", ["task_decomposition", "json_schema"])

    status = runtime.get_agent("planner-1")
    assert status is not None
    assert status["role"] == "Planner"
    assert "task_decomposition" in status["capabilities"]


def test_agent_task_execution(db_conn):
    runtime = HybridAgentRuntime(db_conn)
    runtime.register_agent("writer-1", "Writer", ["content_generation"])

    execution_id = runtime.start_task("task-001", "writer-1", "Write a script intro")
    assert execution_id is not None

    task_status = runtime.get_task_status(execution_id)
    assert task_status["status"] == "running"
    assert task_status["prompt"] == "Write a script intro"

    runtime.update_task_status(execution_id, "completed", {"output": "Welcome to Faceless Studio"})

    completed_status = runtime.get_task_status(execution_id)
    assert completed_status["status"] == "completed"
    assert completed_status["result"]["output"] == "Welcome to Faceless Studio"

    tasks = runtime.list_tasks()
    assert len(tasks) == 1
    assert tasks[0]["task_id"] == "task-001"
