"""Tests für die Autonome Produktions-Runtime (M2F.7, M2F.8)."""

from __future__ import annotations

import pytest
from scripts.autonomous_runtime import AutonomousProductionRuntime


def test_autonomous_production_flow():
    runtime = AutonomousProductionRuntime(db_path=":memory:")
    proj_id = runtime.start_session("Test Cinematic Project")
    assert proj_id is not None

    status = runtime.get_session_status(proj_id)
    assert status["project_id"] == proj_id
    assert status["ready_tasks_count"] > 0

    result = runtime.run_demo_production(duration=5)
    assert result["status"] == "completed"
    assert result["project_id"] is not None
