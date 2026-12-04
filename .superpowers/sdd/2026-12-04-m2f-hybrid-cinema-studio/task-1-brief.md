# Task 1 Brief: Live Agent Runtime & Dependency Scheduler (M2F.1)

**Goal:** Implement dependency-aware task scheduling and agent lifecycle management (`TaskScheduler`, `DependencyResolver`, `AgentLifecycleManager`) in `scripts/agents/scheduler.py` and integrate with `scripts/agents/runtime.py`.

**Files:**
- Create: `scripts/agents/scheduler.py`
- Modify: `scripts/agents/runtime.py`
- Test: `tests/agents/test_scheduler.py`

**Requirements (TDD):**
1. Write failing test in `tests/agents/test_scheduler.py`:
   - Test that tasks with dependencies are correctly ordered and only returned by `get_ready_tasks()` when their dependencies are completed.
2. Implement `TaskScheduler` in `scripts/agents/scheduler.py`:
   - Methods: `add_task(task_id, role, prompt, dependencies=[])`, `get_ready_tasks()`, `update_task_status(task_id, status)`, `get_task_graph()`.
   - SQLite persistence or runtime memory backed by `HybridAgentRuntime`.
3. Run pytest and ensure tests pass cleanly.
4. Lint and format code (Prettier, Ruff).
5. Commit with conventional commit message (`feat(m2f-1): implement dependency-aware task scheduler and agent lifecycle`).

**Global Constraints:**
- Immer zuerst Tests schreiben, dann Code (TDD)
- Linting und Formatierung automatisch nach jeder Änderung (Ruff)
- Aussagekräftige Commits mit Conventional Commits
- End git commit messages with Co-Authored-By: Claude Code <noreply@anthropic.com>
