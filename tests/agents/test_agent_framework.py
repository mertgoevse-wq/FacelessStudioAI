"""Unit tests for M2D Multi-Agent Production Engine Framework (BaseAgent, Task, ProductionPlan, Dependencies).
"""

from __future__ import annotations

import pytest
from scripts.agents.framework import BaseAgent, Task, ProductionPlan, DependencyManager


def test_task_creation_and_dependencies():
    task1 = Task(task_id="research_1", agent_id="researcher", prompt="Research AI video models")
    task2 = Task(task_id="writer_1", agent_id="writer", prompt="Write script based on research", dependencies=["research_1"])

    assert task1.task_id == "research_1"
    assert "research_1" in task2.dependencies
    assert task2.status == "pending"


def test_production_plan_dependency_resolution():
    plan = ProductionPlan(plan_id="plan_001", prompt="Create tech review video")
    t1 = Task(task_id="t1", agent_id="researcher", prompt="Gather facts")
    t2 = Task(task_id="t2", agent_id="writer", prompt="Write script", dependencies=["t1"])
    t3 = Task(task_id="t3", agent_id="director", prompt="Plan shots", dependencies=["t2"])

    plan.add_task(t3)
    plan.add_task(t1)
    plan.add_task(t2)

    ready_tasks = plan.get_ready_tasks()
    assert len(ready_tasks) == 1
    assert ready_tasks[0].task_id == "t1"

    plan.complete_task("t1", {"result": "facts gathered"})
    ready_tasks = plan.get_ready_tasks()
    assert len(ready_tasks) == 1
    assert ready_tasks[0].task_id == "t2"


def test_base_agent_execution():
    class DummyAgent(BaseAgent):
        def execute(self, task: Task) -> dict[str, Any]:
            return {"status": "success", "output": f"Processed: {task.prompt}"}

    agent = DummyAgent(agent_id="dummy_1", role="tester", capabilities=["testing"])
    task = Task(task_id="task_test", agent_id="dummy_1", prompt="Hello agent")

    result = agent.run(task)
    assert result["status"] == "success"
    assert "Processed: Hello agent" in result["output"]
