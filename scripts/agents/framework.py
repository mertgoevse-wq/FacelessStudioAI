"""M2D Multi-Agent Production Engine Framework (BaseAgent, Task, ProductionPlan, DependencyManager).
"""

from __future__ import annotations

import uuid
from typing import Any, Callable


class Task:
    def __init__(
        self,
        task_id: str,
        agent_id: str,
        prompt: str,
        dependencies: list[str] | None = None,
        status: str = "pending",
        result: dict[str, Any] | None = None,
    ) -> None:
        self.task_id = task_id
        self.agent_id = agent_id
        self.prompt = prompt
        self.dependencies = dependencies or []
        self.status = status
        self.result = result or {}


class DependencyManager:
    def __init__(self) -> None:
        self.completed_tasks: set[str] = set()

    def mark_completed(self, task_id: str) -> None:
        self.completed_tasks.add(task_id)

    def is_ready(self, task: Task) -> bool:
        return all(dep in self.completed_tasks for dep in task.dependencies)


class ProductionPlan:
    def __init__(self, plan_id: str, prompt: str) -> None:
        self.plan_id = plan_id
        self.prompt = prompt
        self.tasks: dict[str, Task] = {}
        self.dep_manager = DependencyManager()

    def add_task(self, task: Task) -> None:
        self.tasks[task.task_id] = task

    def get_ready_tasks(self) -> list[Task]:
        ready = []
        for task in self.tasks.values():
            if task.status == "pending" and self.dep_manager.is_ready(task):
                ready.append(task)
        return ready

    def complete_task(self, task_id: str, result: dict[str, Any]) -> None:
        if task_id in self.tasks:
            self.tasks[task_id].status = "completed"
            self.tasks[task_id].result = result
            self.dep_manager.mark_completed(task_id)


class BaseAgent:
    def __init__(self, agent_id: str, role: str, capabilities: list[str] | None = None) -> None:
        self.agent_id = agent_id
        self.role = role
        self.capabilities = capabilities or []

    def execute(self, task: Task) -> dict[str, Any]:
        raise NotImplementedError("Subclasses must implement execute()")

    def run(self, task: Task) -> dict[str, Any]:
        return self.execute(task)
