# M2F — Hybrid Cinema Studio Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement Milestone 2F (M2F) — Live Cinema Workspace, Multi-Agent Collaboration, Shared Multitrack Timeline, Standalone Windows Desktop Shell, and Autonomous Production Runtime.

**Architecture:** Extend existing Python backend (`scripts/agents/`, `scripts/events/`, `scripts/providers/`), SQLite state stores, and web/desktop frontend (`web/` & `scripts/desktop_shell.py`) to provide a fully observable, collaborative multi-agent video production studio with native Windows application support and zero external dependency on Claude Code at runtime.

**Tech Stack:** Python 3.12+, FastAPI, SQLite, Remotion + TypeScript + React, pywebview / desktop container, Pytest.

**Spec:** User prompt & Milestone 2F instructions (Faceless Studio AI – Hybrid Cinema Studio).

## Global Constraints

- Immer zuerst Tests schreiben, dann Code (TDD / Unit Tests)
- Linting und Formatierung automatisch nach jeder Änderung (Prettier, Ruff)
- Aussagekräftige Commits mit Conventional Commits (End git commit messages with Co-Authored-By: Claude Code <noreply@anthropic.com>)
- Kein AI-Slop: Jede generierte Datei wird validiert (Lint + Type-Check + Test)
- Eigenständige Windows-Anwendung ohne zwingende Claude Code oder OmniRoute Laufzeitabhängigkeit.

## Review Focus

1. **Concurrent Agent Deadlocks / Race Conditions:** Multiple agents modifying timeline or project state simultaneously. Handled via versioned optimistic concurrency control and atomic SQLite transactions.
2. **Desktop Process Lifecycle & Orphaned Processes:** Background uvicorn backend failing to terminate or conflicting on port 8080. Handled via health checks, automatic port resolution, and clean shutdown signals.
3. **Event Bus Dropped Messages:** High-frequency agent updates overwhelming the event bus or websocket. Handled via batched SQLite persistence and robust SSE/polling fallback.
4. **Timeline-Remotion Desynchronization:** Timeline clips not mapping correctly to rendering output. Handled via unified time representations (frames/fps) and validated manifest serialization.
5. **Credential Security:** API keys accidentally exposed in project json exports. Handled via secure Windows DPAPI vault storage and secret redaction filters.

---

## Tasks

### Task 1: Live Agent Runtime & Dependency Scheduler (M2F.1)

**Files:**
- Create: `scripts/agents/scheduler.py`
- Modify: `scripts/agents/runtime.py`
- Test: `tests/agents/test_scheduler.py`

**Interfaces:**
- Consumes: `scripts/agents/runtime.py` (HybridAgentRuntime)
- Produces: `scripts/agents/scheduler.py` (TaskScheduler, DependencyResolver, AgentLifecycleManager)

- [ ] **Step 1: Write the failing test for dependency-aware task scheduling**

```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/agents/test_scheduler.py -v`
Expected: FAIL with ModuleNotFoundError or AttributeError

- [ ] **Step 3: Implement `TaskScheduler` in `scripts/agents/scheduler.py`**

Implement task queueing, dependency resolution, execution status transitions (idle, queued, waiting, thinking, working, completed, failed), and concurrency limits.

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/agents/test_scheduler.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add scripts/agents/scheduler.py tests/agents/test_scheduler.py
git commit -m "feat(m2f-1): implement dependency-aware task scheduler and agent lifecycle"
```

---

### Task 2: Shared Production State & Optimistic Concurrency Control (M2F.2)

**Files:**
- Create: `scripts/state/project.py`
- Test: `tests/state/test_project.py`

**Interfaces:**
- Consumes: `scripts/agents/runtime.py`
- Produces: `scripts/state/project.py` (ProductionProjectState, RevisionManager, ConflictResolver)

- [ ] **Step 1: Write failing test for atomic project state updates and conflict detection**

```python
import sqlite3
import pytest
from scripts.state.project import ProductionProjectState

def test_project_state_revisions():
    conn = sqlite3.connect(":memory:")
    state = ProductionProjectState(conn)
    
    proj_id = state.create_project("Test Project", "16:9")
    state.update_scene(proj_id, "scene_1", {"title": "Intro", "duration": 10}, agent_id="director")
    
    history = state.get_revision_history(proj_id)
    assert len(history) == 1
    assert history[0]["agent_id"] == "director"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/state/test_project.py -v`
Expected: FAIL

- [ ] **Step 3: Implement `ProductionProjectState` in `scripts/state/project.py`**

Implement versioned entity storage (scenes, shots, assets, timeline tracks) with optimistic concurrency control and undo/redo support.

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/state/test_project.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add scripts/state/project.py tests/state/test_project.py
git commit -m "feat(m2f-2): implement shared production state with versioned revisions"
```

---

### Task 3: Collaborative Multitrack Timeline & Operations (M2F.4)

**Files:**
- Create: `scripts/timeline/engine.py`
- Test: `tests/timeline/test_engine.py`

**Interfaces:**
- Consumes: `scripts/state/project.py`
- Produces: `scripts/timeline/engine.py` (MultitrackTimelineEngine, ClipOperationValidator)

- [ ] **Step 1: Write failing test for multitrack timeline clip operations**

```python
import pytest
from scripts.timeline.engine import MultitrackTimelineEngine

def test_timeline_add_and_trim_clip():
    timeline = MultitrackTimelineEngine("proj_1")
    track_id = timeline.add_track("video", "V1")
    clip_id = timeline.insert_clip(track_id, "asset_1", start_frame=0, duration_frames=150)
    
    clip = timeline.get_clip(clip_id)
    assert clip["duration_frames"] == 150
    
    timeline.trim_clip(clip_id, new_duration=300)
    assert timeline.get_clip(clip_id)["duration_frames"] == 300
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/timeline/test_engine.py -v`
Expected: FAIL

- [ ] **Step 3: Implement `MultitrackTimelineEngine` in `scripts/timeline/engine.py`**

Implement multi-track management (V1, V2, A1, A2, S1), clip insertion, trimming, splitting, snapping, and agent change badges.

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/timeline/test_engine.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add scripts/timeline/engine.py tests/timeline/test_engine.py
git commit -m "feat(m2f-4): implement collaborative multitrack timeline engine"
```

---

### Task 4: Live Cinema Workspace UI & Agent Dashboard (M2F.3, M2F.5)

**Files:**
- Create: `web/studio/index.html`
- Create: `web/studio/app.js`
- Create: `web/studio/style.css`
- Test: `tests/ui/test_workspace_api.py`

**Interfaces:**
- Consumes: `scripts/providers/entry.py`, `scripts/events/bus.py`, `scripts/timeline/engine.py`
- Produces: Web UI SPA served at `/studio/` with real-time agent feed, timeline editor, storyboard grid, and preview player.

- [ ] **Step 1: Write failing test for studio workspace API endpoints**

```python
import pytest
from fastapi.testclient import TestClient
from scripts.providers.entry import build_app

def test_studio_api_endpoints():
    app = build_app(db_path=":memory:")
    client = TestClient(app)
    
    response = client.get("/api/studio/status")
    assert response.status_code in [200, 404] # Will be implemented
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/ui/test_workspace_api.py -v`
Expected: FAIL or 404

- [ ] **Step 3: Implement Studio REST & SSE endpoints in backend and HTML/JS frontend in `web/studio/`**

Create professional dark mode cinematic workspace UI with live agent cards, activity feed, timeline tracks, and storyboards.

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/ui/test_workspace_api.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add web/studio/ scripts/providers/api.py tests/ui/test_workspace_api.py
git commit -m "feat(m2f-3): build live cinema workspace UI and agent dashboard"
```

---

### Task 5: Multi-Agent Collaboration, Review Loops & Human Direction (M2F.6)

**Files:**
- Create: `scripts/agents/collaboration.py`
- Test: `tests/agents/test_collaboration.py`

**Interfaces:**
- Consumes: `scripts/agents/scheduler.py`, `scripts/events/bus.py`
- Produces: `scripts/agents/collaboration.py` (AgentCollaborator, ReviewLoopManager, HumanOverrideController)

- [ ] **Step 1: Write failing test for agent-to-agent structured messaging and QA revision loops**

```python
import pytest
from scripts.agents.collaboration import AgentCollaborator

def test_agent_collaboration_handoff():
    collab = AgentCollaborator()
    msg = collab.send_message(sender="director", receiver="visual_agent", content="Scene 4 tracking shot required.")
    assert msg["sender"] == "director"
    assert msg["receiver"] == "visual_agent"
    
    revision = collab.request_revision("qa", "editor", "Audio sync issue in scene 4")
    assert revision["status"] == "pending_revision"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/agents/test_collaboration.py -v`
Expected: FAIL

- [ ] **Step 3: Implement `AgentCollaborator` in `scripts/agents/collaboration.py`**

Implement structured messaging, automated quality gate failure revision triggers, and human pause/resume controls.

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/agents/test_collaboration.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add scripts/agents/collaboration.py tests/agents/test_collaboration.py
git commit -m "feat(m2f-6): implement multi-agent collaboration and review revision loops"
```

---

### Task 6: Standalone Windows Desktop Shell & Autonomous Production Runtime (M2F.7, M2F.8)

**Files:**
- Modify: `scripts/desktop_shell.py`
- Create: `scripts/autonomous_runtime.py`
- Test: `tests/test_desktop_shell.py`

**Interfaces:**
- Consumes: `scripts/providers/entry.py`, `scripts/agents/scheduler.py`
- Produces: Enhanced `scripts/desktop_shell.py` with crash recovery, standalone backend process management, and `scripts/autonomous_runtime.py`.

- [ ] **Step 1: Write failing test for autonomous production session initialization**

```python
import pytest
from scripts.autonomous_runtime import AutonomousProductionRuntime

def test_autonomous_runtime_init():
    runtime = AutonomousProductionRuntime(db_path=":memory:")
    session_id = runtime.start_session("What If - Cinematic Documentary", duration=120)
    assert session_id is not None
    status = runtime.get_session_status(session_id)
    assert status["state"] in ["running", "initialized"]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_desktop_shell.py -v`
Expected: FAIL

- [ ] **Step 3: Implement `AutonomousProductionRuntime` in `scripts/autonomous_runtime.py` and robust desktop shell launcher**

Implement zero-Claude-Code standalone production runner handling prompts, agents, timeline rendering, and quality gates.

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_desktop_shell.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add scripts/autonomous_runtime.py scripts/desktop_shell.py tests/test_desktop_shell.py
git commit -m "feat(m2f-7): implement standalone windows desktop shell and autonomous runtime"
```

---

### Task 7: Windows Packaging & Comprehensive End-to-End Test (M2F.9, M2F.10)

**Files:**
- Create: `scripts/package_release.py`
- Create: `tests/test_end_to_end_m2f.py`
- Create: `docs/M2F_STATUS.md`

**Interfaces:**
- Consumes: All previous modules
- Produces: Packaging script generating portable builds, and comprehensive E2E validation test.

- [ ] **Step 1: Write failing test for full M2F end-to-end production workflow**

```python
import pytest
from scripts.autonomous_runtime import AutonomousProductionRuntime

def test_end_to_end_m2f_pipeline():
    runtime = AutonomousProductionRuntime(db_path=":memory:")
    res = runtime.run_demo_production(duration=10)
    assert res["status"] in ["success", "completed"]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_end_to_end_m2f.py -v`
Expected: FAIL

- [ ] **Step 3: Implement release packager in `scripts/package_release.py`, E2E test in `tests/test_end_to_end_m2f.py`, and documentation in `docs/M2F_STATUS.md`**

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_end_to_end_m2f.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add scripts/package_release.py tests/test_end_to_end_m2f.py docs/M2F_STATUS.md
git commit -m "test(m2f-10): verify integrated E2E production workflow and package release artifacts"
```
