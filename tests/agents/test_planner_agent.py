"""Unit tests for M2D Planner Agent.
"""

from __future__ import annotations

import pytest
from scripts.agents.planner import PlannerAgent


def test_planner_agent_generates_plan():
    planner = PlannerAgent(agent_id="planner_1", role="planner")
    plan = planner.create_plan("Create an AI video about quantum computing")

    assert plan is not None
    assert plan.plan_id is not None
    assert len(plan.tasks) >= 3

    # Verify tasks include research, writing, directing, and editing
    agent_roles = {t.agent_id for t in plan.tasks.values()}
    assert "researcher" in agent_roles
    assert "writer" in agent_roles
    assert "director" in agent_roles
    assert "editor" in agent_roles
