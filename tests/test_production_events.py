"""Unit tests for Production Event System (Wave 1).
"""

from __future__ import annotations

from pathlib import Path
import pytest

from scripts.events.bus import ProductionEventBus, ProductionEvent


def test_event_bus_publishing(tmp_path: Path):
    db_path = tmp_path / "events.db"
    bus = ProductionEventBus(db_path=db_path)

    event_id = bus.emit(
        event_type="agent.started",
        agent_id="agent-001",
        task_id="task-001",
        project_id="proj-001",
        summary="Agent Director started planning",
    )

    assert event_id is not None
    events = bus.get_events(project_id="proj-001")
    assert len(events) == 1
    assert events[0]["event_type"] == "agent.started"
    assert events[0]["agent_id"] == "agent-001"
    assert events[0]["summary"] == "Agent Director started planning"
