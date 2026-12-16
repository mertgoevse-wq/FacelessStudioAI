"""Visible agent session for the Studio cockpit.

The Flow browser is a real Chromium window. This module records what it does:
each action gets a caption, a before/after screenshot and a row in a timeline.
It also owns the run mode (agent, paused, you), approvals, the replay data and
the desktop recording metadata. No model provider is called here.

The session is local-only. Screenshots and the recording live under
``data/agent-sessions`` and are served through loopback-only routes.
"""

from __future__ import annotations

import json
import os
import re
import threading
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import quote

from app_paths import data_root
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from integrations.local_request import local_origin
from pydantic import BaseModel, Field

MAX_EVENTS = 300
MAX_TEXT = 700
APPROVAL_TIMEOUT_S = 600.0
_SECRET_PATTERNS = (
    re.compile(r"(?i)\bsk-[a-z0-9_-]{8,}"),
    re.compile(r"(?i)\bBearer\s+[a-z0-9._~+/=-]{12,}"),
    re.compile(r"\bAIza[0-9A-Za-z_-]{20,}"),
    re.compile(r"\bghp_[0-9A-Za-z]{20,}"),
    re.compile(r"(?i)\b(password|passwd|secret|api[_-]?key)\s*[:=]\s*\S+"),
)


def _redact(value: str) -> str:
    text = str(value)
    for pattern in _SECRET_PATTERNS:
        text = pattern.sub("[redacted]", text)
    return text


def _redact_value(value: Any) -> Any:
    if isinstance(value, str):
        return _redact(value)
    if isinstance(value, dict):
        return {key: _redact_value(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_redact_value(item) for item in value]
    return value


class AgentStop(Exception):
    """The human paused, took over or stopped the run."""


class AgentBusy(Exception):
    """Another agent run is already active."""


@dataclass
class Approval:
    id: str
    kind: str
    caption: str
    details: dict[str, Any]
    event: threading.Event = field(default_factory=threading.Event)
    approved: bool | None = None


class AgentSession:
    """One visible run. Thread-safe because the browser worker and HTTP routes share it."""

    def __init__(self, root: Path | None = None) -> None:
        stamp = time.strftime("%Y%m%d-%H%M%S")
        self.id = f"{stamp}-{uuid.uuid4().hex[:6]}"
        base = Path(root) if root is not None else data_root() / "agent-sessions"
        self.root = base / self.id
        self.shots = self.root / "shots"
        self._lock = threading.RLock()
        self._shot_seq = 0
        self._next_id = 1
        self.events: list[dict[str, Any]] = []
        self.mode = "agent"
        self.running = False
        self.run_id = ""
        self.prompt = ""
        self.started_at = time.time()
        self.recording = False
        self.video = ""
        self.observed: dict[str, Any] = {
            "url": "", "title": "", "progress": None, "credits": None,
            "excerpt": "", "prompt": "", "ts": None,
        }
        self.pending: dict[str, Approval] = {}
        self.stop_event = threading.Event()

    # -- paths -------------------------------------------------------------

    def _ensure_dirs(self) -> None:
        self.shots.mkdir(parents=True, exist_ok=True)

    def _persist(self) -> None:
        try:
            self._ensure_dirs()
            payload = {
                "id": self.id,
                "mode": self.mode,
                "running": self.running,
                "run_id": self.run_id,
                "prompt": self.prompt,
                "started_at": self.started_at,
                "recording": self.recording,
                "video": self.video,
                "observed": self.observed,
                "events": self.events[-MAX_EVENTS:],
            }
            target = self.root / "session.json"
            temporary = self.root / "session.json.tmp"
            temporary.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8",
            )
            os.replace(temporary, target)
        except OSError:
            pass

    # -- events ------------------------------------------------------------

    def event(
        self,
        kind: str,
        caption: str,
        *,
        actor: str = "agent",
        target: str = "",
        x: float | None = None,
        y: float | None = None,
        text: str = "",
        status: str = "done",
        before: str | None = None,
        after: str | None = None,
        meta: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        with self._lock:
            item = {
                "id": self._next_id,
                "ts": round(time.time(), 3),
                "kind": kind,
                "caption": _redact(caption)[:240],
                "actor": actor,
                "target": _redact(target)[:300],
                "x": x,
                "y": y,
                "text": _redact(text)[:MAX_TEXT],
                "status": status,
                "before": before,
                "after": after,
                "meta": _redact_value(meta or {}),
            }
            self._next_id += 1
            self.events.append(item)
            if len(self.events) > MAX_EVENTS:
                old = self.events.pop(0)
                for key in ("before", "after"):
                    name = old.get(key)
                    if name:
                        (self.shots / Path(name).name).unlink(missing_ok=True)
            self._persist()
            return dict(item)

    def capture(self, page: Any, tag: str) -> str | None:
        """Save a page screenshot for the timeline. Never raise into the action."""
        try:
            self._ensure_dirs()
            with self._lock:
                self._shot_seq += 1
                seq = self._shot_seq
            safe = "".join(ch for ch in tag if ch.isalnum() or ch in "-_") or "shot"
            name = f"{seq:04d}-{safe}.png"
            page.screenshot(path=str(self.shots / name), type="png")
            return name
        except Exception:  # noqa: BLE001 - a missing shot must not stop the click
            return None

    def shot_url(self, name: str | None) -> str | None:
        if not name:
            return None
        return f"/api/studio/agent/session/shot/{quote(Path(name).name)}"

    def _public_event(self, item: dict[str, Any]) -> dict[str, Any]:
        data = dict(item)
        data["before_url"] = self.shot_url(data.get("before"))
        data["after_url"] = self.shot_url(data.get("after"))
        return data

    def snapshot(self, since: int = 0) -> dict[str, Any]:
        with self._lock:
            events = [self._public_event(item) for item in self.events if item["id"] > since]
            pending = [
                {
                    "id": item.id,
                    "kind": item.kind,
                    "caption": item.caption,
                    "details": item.details,
                }
                for item in self.pending.values()
            ]
            return {
                "id": self.id,
                "mode": self.mode,
                "running": self.running,
                "run_id": self.run_id,
                "prompt": self.prompt,
                "started_at": self.started_at,
                "recording": self.recording,
                "video": self.video,
                "video_url": (
                    "/api/studio/agent/session/video" if self.video else None
                ),
                "observed": dict(self.observed),
                "pending": pending,
                "cursor": self._next_id - 1,
                "events": events,
                "event_count": len(self.events),
            }

    def summary(self) -> dict[str, Any]:
        with self._lock:
            return {
                "id": self.id,
                "mode": self.mode,
                "running": self.running,
                "recording": self.recording,
                "video_url": (
                    "/api/studio/agent/session/video" if self.video else None
                ),
                "event_count": len(self.events),
                "last": (
                    self._public_event(self.events[-1]) if self.events else None
                ),
                "observed": dict(self.observed),
                "pending": len(self.pending),
            }

    # -- run state ---------------------------------------------------------

    def set_mode(self, action: str) -> str:
        if action == "pause":
            self.mode = "paused"
            self.event("control", "Run paused", actor="system", status="paused")
        elif action in {"resume", "handback"}:
            if self.stop_event.is_set():
                raise AgentStop("The session is stopped. Start the browser again.")
            self.mode = "agent"
            self.event(
                "control",
                "Agent has control" if action == "handback" else "Run resumed",
                actor="system",
            )
        elif action == "takeover":
            self.mode = "human"
            self.event("control", "You have control", actor="you")
        elif action == "stop":
            self.stop()
        else:
            raise AgentStop("Unknown agent control action.")
        self._persist()
        return self.mode

    def stop(self) -> None:
        self.mode = "stopped"
        self.stop_event.set()
        self.running = False
        for approval in list(self.pending.values()):
            approval.approved = False
            approval.event.set()
        self.pending.clear()
        self.event("stop", "Session stopped", actor="system", status="stopped")

    def browser_started(self, *, recording: bool = False) -> None:
        """A fresh visible browser can run again after a stop."""
        with self._lock:
            self.stop_event.clear()
            self.mode = "agent"
            self.recording = recording
            self.started_at = time.time()
            self.event(
                "start", "Visible Flow browser started", actor="system",
                status="running", meta={"recording": recording},
            )

    def gate(self) -> None:
        """Block while paused or under human control; stop only on a global stop."""
        while True:
            if self.stop_event.is_set():
                raise AgentStop("The session is stopped.")
            if self.mode in {"paused", "human"}:
                time.sleep(0.08)
                continue
            return

    def begin_run(self, prompt: str) -> str:
        if self.stop_event.is_set():
            raise AgentBusy("The session is stopped. Start the browser again.")
        with self._lock:
            if self.running:
                raise AgentBusy("Another agent run is active.")
            self.running = True
            self.run_id = uuid.uuid4().hex[:10]
            self.prompt = _redact(prompt)
            self.mode = "agent"
            self.event(
                "run", "Agent run started", actor="system", status="running",
                text=prompt[:220], meta={"run_id": self.run_id},
            )
            return self.run_id

    def end_run(self, status: str, error: str = "") -> None:
        with self._lock:
            self.running = False
            self.event(
                "run",
                "Agent run finished" if status == "done" else f"Agent run {status}",
                actor="system",
                status=status,
                text=error[:MAX_TEXT],
                meta={"run_id": self.run_id},
            )

    # -- approvals ---------------------------------------------------------

    def request_approval(
        self, kind: str, caption: str, details: dict[str, Any],
    ) -> None:
        if self.stop_event.is_set():
            raise AgentStop("The session is stopped.")
        approval = Approval(
            id=uuid.uuid4().hex[:10], kind=kind, caption=_redact(caption),
            details=_redact_value(details),
        )
        with self._lock:
            self.pending[approval.id] = approval
        self.event(
            "approval", caption, actor="system", status="pending",
            meta={"approval_id": approval.id, "kind": kind, **details},
        )
        try:
            deadline = time.time() + APPROVAL_TIMEOUT_S
            while not approval.event.wait(0.2):
                if self.stop_event.is_set():
                    approval.approved = False
                    break
                if time.time() > deadline:
                    approval.approved = False
                    break
        finally:
            with self._lock:
                self.pending.pop(approval.id, None)
        self.event(
            "approval",
            "Approved" if approval.approved else "Denied",
            actor="system",
            status="approved" if approval.approved else "denied",
            meta={"approval_id": approval.id, "kind": kind},
        )
        if not approval.approved:
            raise AgentStop("The action was not approved.")

    def resolve_approval(self, approval_id: str, approve: bool) -> bool:
        with self._lock:
            approval = self.pending.get(approval_id)
        if approval is None:
            return False
        approval.approved = bool(approve)
        approval.event.set()
        return True

    # -- observation -------------------------------------------------------

    def set_observed(self, info: dict[str, Any]) -> None:
        with self._lock:
            self.observed = {
                "url": _redact(info.get("url", ""))[:500],
                "title": _redact(info.get("title", ""))[:240],
                "progress": info.get("progress"),
                "credits": info.get("credits"),
                "excerpt": _redact(info.get("excerpt", ""))[:900],
                "prompt": _redact(info.get("prompt", ""))[:1500],
                "ts": round(time.time(), 3),
            }
            self._persist()

    def set_video(self, name: str) -> None:
        with self._lock:
            self.video = Path(name).name
            self.recording = False
            self._persist()

    def set_recording(self, active: bool) -> None:
        with self._lock:
            self.recording = active
            self._persist()

    # -- routes ------------------------------------------------------------

    def shot_path(self, name: str) -> Path | None:
        candidate = self.shots / Path(name).name
        if candidate.parent != self.shots or not candidate.is_file():
            return None
        return candidate

    def video_path(self) -> Path | None:
        if not self.video:
            return None
        candidate = self.root / Path(self.video).name
        return candidate if candidate.is_file() else None


class AgentControlRequest(BaseModel):
    action: str = Field(pattern=r"^(pause|resume|takeover|handback|stop)$")


class AgentApprovalRequest(BaseModel):
    id: str = Field(min_length=4, max_length=40)
    approve: bool


class AgentRunRequest(BaseModel):
    prompt: str = Field(min_length=5, max_length=6000)
    x: int = Field(default=640, ge=0, le=5000)
    y: int = Field(default=729, ge=0, le=5000)


def register_agent_routes(app: FastAPI, flow: Any) -> None:
    """Expose the session, controls, approvals, replay and run endpoints."""

    @app.get("/api/studio/agent/session")
    def agent_session(request: Request, since: int = 0) -> dict[str, Any]:
        local_origin(request)
        return {"session": flow.session.snapshot(since=max(0, since))}

    @app.get("/api/studio/agent/session/events")
    def agent_events(request: Request, since: int = 0) -> dict[str, Any]:
        local_origin(request)
        snapshot = flow.session.snapshot(since=max(0, since))
        return {
            "events": snapshot["events"],
            "cursor": snapshot["cursor"],
            "session": {
                "mode": snapshot["mode"],
                "running": snapshot["running"],
                "pending": snapshot["pending"],
            },
        }

    @app.post("/api/studio/agent/session/control")
    def agent_control(body: AgentControlRequest, request: Request) -> dict[str, Any]:
        local_origin(request, json_post=True)
        try:
            flow.session.set_mode(body.action)
        except AgentStop as error:
            raise HTTPException(409, str(error)) from error
        if body.action == "stop":
            try:
                flow.close()
            except Exception:  # noqa: BLE001 - the session is already stopped
                pass
        return {"session": flow.session.snapshot()}

    @app.post("/api/studio/agent/session/approval")
    def agent_approval(body: AgentApprovalRequest, request: Request) -> dict[str, Any]:
        local_origin(request, json_post=True)
        if not flow.session.resolve_approval(body.id, body.approve):
            raise HTTPException(404, "Approval is no longer pending.")
        return {"session": flow.session.snapshot()}

    @app.get("/api/studio/agent/session/shot/{name}")
    def agent_shot(name: str, request: Request) -> FileResponse:
        local_origin(request)
        path = flow.session.shot_path(name)
        if path is None:
            raise HTTPException(404, "Screenshot not found.")
        return FileResponse(path, media_type="image/png", headers={"Cache-Control": "no-store"})

    @app.get("/api/studio/agent/session/video")
    def agent_video(request: Request) -> FileResponse:
        local_origin(request)
        path = flow.session.video_path()
        if path is None:
            raise HTTPException(404, "No recording is ready.")
        media = "video/mp4" if path.suffix.lower() == ".mp4" else "video/webm"
        return FileResponse(path, media_type=media, filename=path.name)

    @app.get("/api/studio/agent/session/audit")
    def agent_audit(request: Request) -> JSONResponse:
        local_origin(request)
        snapshot = flow.session.snapshot()
        return JSONResponse(
            {"session": snapshot, "generated_at": time.time()},
            headers={"Content-Disposition": 'attachment; filename="agent-session.json"'},
        )

    @app.get("/api/studio/agent/observe")
    def agent_observe(request: Request) -> dict[str, Any]:
        local_origin(request)
        try:
            return {"observed": flow.observe()}
        except Exception as error:  # noqa: BLE001 - returned to the cockpit
            raise HTTPException(409, str(error)[:240]) from error

    @app.post("/api/studio/agent/run")
    def agent_run(body: AgentRunRequest, request: Request) -> dict[str, Any]:
        local_origin(request, json_post=True)
        try:
            flow.start_prompt_run(body.prompt, x=body.x, y=body.y)
        except AgentBusy as error:
            raise HTTPException(409, str(error)) from error
        return {"session": flow.session.snapshot()}

    @app.post("/api/studio/agent/download")
    def agent_download(request: Request) -> dict[str, Any]:
        local_origin(request, json_post=True)
        try:
            flow.start_download_run()
        except AgentBusy as error:
            raise HTTPException(409, str(error)) from error
        return {"session": flow.session.snapshot()}
