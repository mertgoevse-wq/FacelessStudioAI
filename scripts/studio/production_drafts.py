"""Project-scoped preproduction through the existing zero-cost model router."""

from __future__ import annotations

import json
import logging
import threading
import time
import uuid
from contextlib import closing
from typing import Any

from fastapi import FastAPI, Request
from integrations.local_request import local_origin
from providers.base import ProviderError, reported_cost
from providers.runtime import ProviderRuntime
from pydantic import BaseModel, Field
from studio.service import StudioConflict, StudioService, _now

ACTIVE = {"queued", "running", "cancelling"}
LEASE_SECONDS = 900
LOGGER = logging.getLogger(__name__)
TASKS = (
    ("writer", (
        "Write a concise opening hook and a timed voiceover or title-card script. "
        "Use the requested language or the language of the brief. Do not invent product claims."
    )),
    ("cinematographer", (
        "Use the writer's script to draft a numbered shot plan. Give each shot a duration, "
        "framing, movement, lighting, and the practical asset or reference it needs."
    )),
    ("qa", (
        "Review the script and shot plan against the brief. Flag unsupported claims, mismatched timing, "
        "continuity risks and missing production assets. Give concrete correction notes."
    )),
)


class Brief(BaseModel):
    brief: str = Field(min_length=5, max_length=4000)


class ProductionDrafts:
    def __init__(self, studio: StudioService, runtime: ProviderRuntime) -> None:
        self.studio = studio
        self.runtime = runtime

    @staticmethod
    def _public(row: Any) -> dict[str, Any]:
        data = dict(row)
        data.pop("lease_until", None)
        data["results"] = json.loads(data["results"])
        return data

    def _expire(self, conn: Any, row: Any) -> None:
        if row["status"] in ACTIVE and row["lease_until"] <= time.time():
            conn.execute(
                "UPDATE production_drafts SET status = 'failed', updated_at = ?, current_role = NULL, "
                "error = ? WHERE id = ?",
                (_now(), "The draft was interrupted. Start a new draft to retry.", row["id"]),
            )
            self.studio._event(
                conn, row["project_id"], "producer", "draft_failed", "Production draft expired.",
            )

    def latest(self, project_id: str) -> dict[str, Any] | None:
        self.studio.get_project(project_id)
        with closing(self.studio._connect()) as conn, conn:
            row = conn.execute(
                "SELECT * FROM production_drafts WHERE project_id = ? ORDER BY created_at DESC LIMIT 1",
                (project_id,),
            ).fetchone()
            if row is None:
                return None
            if row["status"] in ACTIVE and row["lease_until"] <= time.time():
                conn.execute("BEGIN IMMEDIATE")
                row = conn.execute("SELECT * FROM production_drafts WHERE id = ?", (row["id"],)).fetchone()
                self._expire(conn, row)
                row = conn.execute("SELECT * FROM production_drafts WHERE id = ?", (row["id"],)).fetchone()
            return self._public(row)

    def start(self, project_id: str, brief: str) -> dict[str, Any]:
        project = self.studio.get_project(project_id)
        if len(brief.strip()) < 5:
            raise StudioConflict("Enter a production brief before starting a draft.")
        if not self.runtime.has_free_route():
            raise StudioConflict("Select a free or local text model in the Provider Hub first.")
        draft_id = uuid.uuid4().hex
        now = _now()
        with closing(self.studio._connect()) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            latest = conn.execute(
                "SELECT * FROM production_drafts WHERE project_id = ? ORDER BY created_at DESC LIMIT 1",
                (project_id,),
            ).fetchone()
            if latest is not None and latest["status"] in ACTIVE:
                if latest["lease_until"] > time.time():
                    raise StudioConflict("A production draft is already running for this sequence.")
                self._expire(conn, latest)
            conn.execute(
                "INSERT INTO production_drafts (id, project_id, brief, status, created_at, updated_at, lease_until) "
                "VALUES (?, ?, ?, 'queued', ?, ?, ?)",
                (draft_id, project_id, brief.strip(), now, now, time.time() + LEASE_SECONDS),
            )
            self.studio._event(conn, project_id, "producer", "draft_queued", "Production draft queued.")
            draft = self._public(conn.execute(
                "SELECT * FROM production_drafts WHERE id = ?", (draft_id,),
            ).fetchone())
        threading.Thread(
            target=self._run, args=(draft_id, project, brief.strip()),
            name=f"draft-{draft_id[:8]}", daemon=True,
        ).start()
        return draft

    def _update(
        self, draft_id: str, project_id: str, *, status: str, role: str, kind: str, message: str,
        results: list[dict[str, Any]], error: str | None = None,
    ) -> bool:
        with closing(self.studio._connect()) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            current = conn.execute(
                "SELECT status, lease_until FROM production_drafts WHERE id = ?", (draft_id,),
            ).fetchone()
            if current["status"] not in ACTIVE or current["lease_until"] <= time.time():
                return False
            if current["status"] == "cancelling":
                status, kind, message, error = "cancelled", "draft_cancelled", "Production draft stopped.", None
            conn.execute(
                "UPDATE production_drafts SET status = ?, current_role = ?, updated_at = ?, lease_until = ?, "
                "results = ?, error = ? WHERE id = ?",
                (status, role if status == "running" else None, _now(), time.time() + LEASE_SECONDS,
                 json.dumps(results, ensure_ascii=False), error, draft_id),
            )
            self.studio._event(conn, project_id, role, kind, message)
            return status == "running"

    def _run(self, draft_id: str, project: dict[str, Any], brief: str) -> None:
        project_id = project["id"]
        results: list[dict[str, Any]] = []
        role = "producer"
        try:
            for role, instruction in TASKS:
                if not self._update(
                    draft_id, project_id, status="running", role=role, kind="draft_task_started",
                    message=f"{role.capitalize()} · requesting a draft from the free model router.", results=results,
                ):
                    return
                prompt = (
                    f"{instruction}\nSequence canvas: {project['width']}×{project['height']}, {project['fps']} fps."
                    f"\nKeep the deliverable under 230 words. Output only the deliverable."
                    f"\nProduction brief:\n{brief}"
                )
                for completed in results:
                    prompt += f"\n\n{completed['role']} draft:\n{completed['text']}"
                started = _now()
                response = self.runtime.chat(prompt, max_tokens=4096)
                output = response["text"].strip()
                provider_id = response["routing"]["provider_id"]
                if not output or response.get("finish_reason") == "length":
                    reason = "token limit" if response.get("finish_reason") == "length" else "empty response"
                    self._update(
                        draft_id, project_id, status="failed", role=role, kind="draft_failed",
                        message=f"{role.capitalize()} · {provider_id} / {response['model_id']} · {reason}.",
                        results=results, error="The provider returned an incomplete draft. Try another free text model.",
                    )
                    return
                result = {
                    "role": role, "text": output, "provider_id": provider_id,
                    "model_id": response["model_id"], "resolved_model": response.get("resolved_model"),
                    "started_at": started, "finished_at": _now(), "latency_ms": response.get("latency_ms"),
                    "reported_cost_usd": reported_cost(response.get("usage")),
                }
                if not self._update(
                    draft_id, project_id, status="running", role=role, kind="draft_task_done",
                    message=f"{role.capitalize()} saved a draft · {provider_id} / {response['model_id']}.",
                    results=[*results, result],
                ):
                    return
                results.append(result)
            self._update(
                draft_id, project_id, status="done", role="producer", kind="draft_done",
                message="Script, shot plan and review are ready.", results=results,
            )
        except ProviderError as error:
            self._update(
                draft_id, project_id, status="failed", role=role, kind="draft_failed",
                message=f"{role.capitalize()} · provider request failed ({type(error).__name__}).",
                results=results, error="The provider could not finish this task. Check the Provider Hub and retry.",
            )
        except Exception as error:  # noqa: BLE001 - prevent a stuck run without logging prompts
            LOGGER.error("Production draft %s failed: %s", draft_id, type(error).__name__)
            self._update(
                draft_id, project_id, status="failed", role=role, kind="draft_failed",
                message="Production draft stopped after an internal error.", results=results,
                error="The studio could not complete this draft.",
            )

    def cancel(self, project_id: str, draft_id: str) -> dict[str, Any]:
        with closing(self.studio._connect()) as conn, conn:
            changed = conn.execute(
                "UPDATE production_drafts SET status = 'cancelling', updated_at = ? "
                "WHERE id = ? AND project_id = ? AND status IN ('queued', 'running')",
                (_now(), draft_id, project_id),
            )
            if changed.rowcount:
                self.studio._event(
                    conn, project_id, "producer", "draft_cancelling",
                    "Stop requested. The current provider request may finish.",
                )
            row = conn.execute(
                "SELECT * FROM production_drafts WHERE id = ? AND project_id = ?", (draft_id, project_id),
            ).fetchone()
            if row is None:
                raise StudioConflict("Production draft not found for this sequence.")
            return self._public(row)


def register_draft_routes(app: FastAPI, drafts: ProductionDrafts) -> None:
    @app.get("/api/studio/projects/{project_id}/production-draft")
    def latest(project_id: str, request: Request) -> dict[str, Any]:
        local_origin(request)
        return {"draft": drafts.latest(project_id)}

    @app.post("/api/studio/projects/{project_id}/production-draft", status_code=202)
    def start(project_id: str, body: Brief, request: Request) -> dict[str, Any]:
        local_origin(request, json_post=True)
        return {"draft": drafts.start(project_id, body.brief)}

    @app.post("/api/studio/projects/{project_id}/production-draft/{draft_id}/cancel")
    def cancel(project_id: str, draft_id: str, request: Request) -> dict[str, Any]:
        local_origin(request, json_post=True)
        return {"draft": drafts.cancel(project_id, draft_id)}
