"""Unit tests for M2D QA Agent.
"""

from __future__ import annotations

import pytest
from scripts.agents.framework import Task
from scripts.agents.qa import QAAgent


def test_qa_agent_quality_gates():
    qa = QAAgent(agent_id="qa_1", role="qa")
    task = Task(task_id="qa_1", agent_id="qa_1", prompt="Run quality gates")

    result = qa.execute(task)
    assert result["status"] == "success"
    assert "gates_passed" in result
    assert result["gates_passed"] is True
