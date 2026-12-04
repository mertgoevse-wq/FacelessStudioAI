import sqlite3
import pytest
from scripts.agents.runtime import HybridAgentRuntime
from scripts.agents.scheduler import TaskScheduler

def test_scheduler_dependencies():
    conn = sqlite3.connect(":memory:")
    runtime = HybridAgentRuntime(conn)
    scheduler = TaskScheduler(runtime)

    t1 = scheduler.add_task("task_1", "planner", "Plan video", dependencies=[])
    t2 = scheduler.add_task("task_2", "writer", "Write script", dependencies=["task_1"])

    ready = scheduler.get_ready_tasks()
    assert len(ready) == 1
    assert ready[0]["task_id"] == "task_1"

    # Complete t1
    scheduler.update_task_status(t1, "completed")

    ready_after = scheduler.get_ready_tasks()
    assert len(ready_after) == 1
    assert ready_after[0]["task_id"] == "task_2"
