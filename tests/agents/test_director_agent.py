"""Unit tests for M2D Director Agent.
"""

from __future__ import annotations

import pytest
from scripts.agents.framework import Task
from scripts.agents.director import DirectorAgent


def test_director_agent_shot_list():
    director = DirectorAgent(agent_id="director_1", role="director")
    task = Task(task_id="d_1", agent_id="director_1", prompt="Quantum Computing video")

    result = director.execute(task)
    assert result["status"] == "success"
    assert "shot_list" in result
    assert len(result["shot_list"]) > 0
    assert "style_applied" in result
