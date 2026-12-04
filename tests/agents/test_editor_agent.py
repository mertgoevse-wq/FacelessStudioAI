"""Unit tests for M2D Editor Agent.
"""

from __future__ import annotations

import pytest
from scripts.agents.framework import Task
from scripts.agents.editor import EditorAgent


def test_editor_agent_composition():
    editor = EditorAgent(agent_id="editor_1", role="editor")
    task = Task(task_id="e_1", agent_id="editor_1", prompt="Generate Remotion composition")

    result = editor.execute(task)
    assert result["status"] == "success"
    assert "composition_path" in result or "manifest" in result
