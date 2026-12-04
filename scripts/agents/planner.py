"""Planner Agent (M2D) — Breaks down a prompt into a directed task graph (Research, Writer, Director, Editor, QA, Publisher).
"""

from __future__ import annotations

import uuid
from typing import Any
from scripts.agents.framework import BaseAgent, Task, ProductionPlan


class PlannerAgent(BaseAgent):
    def __init__(self, agent_id: str = "planner_01", role: str = "planner") -> None:
        super().__init__(agent_id=agent_id, role=role, capabilities=["planning", "orchestration"])

    def execute(self, task: Task) -> dict[str, Any]:
        plan = self.create_plan(task.prompt)
        return {"status": "success", "plan_id": plan.plan_id, "task_count": len(plan.tasks)}

    def create_plan(self, prompt: str) -> ProductionPlan:
        plan_id = str(uuid.uuid4())
        plan = ProductionPlan(plan_id=plan_id, prompt=prompt)

        # Create standard production pipeline graph
        t_research = Task(task_id=f"research_{plan_id[:6]}", agent_id="researcher", prompt=f"Research topic: {prompt}")
        t_writer = Task(task_id=f"writer_{plan_id[:6]}", agent_id="writer", prompt=f"Write script for: {prompt}", dependencies=[t_research.task_id])
        t_director = Task(task_id=f"director_{plan_id[:6]}", agent_id="director", prompt=f"Create shot list and scene graph for: {prompt}", dependencies=[t_writer.task_id])
        t_editor = Task(task_id=f"editor_{plan_id[:6]}", agent_id="editor", prompt=f"Generate Remotion composition for: {prompt}", dependencies=[t_director.task_id])
        t_qa = Task(task_id=f"qa_{plan_id[:6]}", agent_id="qa", prompt=f"Run quality gates on video output", dependencies=[t_editor.task_id])
        t_publisher = Task(task_id=f"publisher_{plan_id[:6]}", agent_id="publisher", prompt=f"Publish final production package", dependencies=[t_qa.task_id])

        for t in [t_research, t_writer, t_director, t_editor, t_qa, t_publisher]:
            plan.add_task(t)

        return plan
