"""One-prompt production over the existing draft, media and render services."""

from __future__ import annotations

import threading
import time
import uuid
from contextlib import closing
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from integrations.chatgpt_account import ChatGPTAccounts, OAuthError, PlanPrompt
from integrations.local_request import local_origin
from providers.base import ProviderError
from pydantic import BaseModel, ConfigDict, Field
from storage.manager import StorageInsufficient
from studio.production_drafts import ACTIVE as ACTIVE_DRAFTS
from studio.production_drafts import ProductionDrafts
from studio.service import StudioConflict, _now

TERMINAL = {"done", "failed", "cancelled"}
LEASE_SECONDS = 1800


class ProductionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    brief: str = Field(min_length=5, max_length=4000)
    revision: int = Field(ge=1)
    narration: bool = True
    chatgpt_writer: str | None = Field(default=None, max_length=120, pattern=r"^[a-zA-Z0-9._-]+$")
    input_mode: Literal["brief", "script"] = "brief"
    image_style: Literal["motion", "illustrated", "cards", "comfy"] = "motion"
    comfy_checkpoint: str | None = Field(default=None, max_length=255)
    comfy_steps: int = Field(default=20, ge=1, le=60)
    comfy_animate: bool = True


class ProductionRuns:
    def __init__(self, drafts: ProductionDrafts, accounts: ChatGPTAccounts | None = None) -> None:
        self.drafts = drafts
        self.studio = drafts.studio
        self.accounts = accounts

    def latest(self, project_id: str) -> dict | None:
        self.studio.get_project(project_id)
        with closing(self.studio._connect()) as conn, conn:
            row = conn.execute(
                "SELECT * FROM production_runs WHERE project_id = ? ORDER BY created_at DESC LIMIT 1",
                (project_id,),
            ).fetchone()
            if row is None:
                return None
            result = dict(row)
            result["narration"] = bool(result["narration"])
            expires_at = result.pop("expires_at")
            if result["phase"] not in TERMINAL and expires_at <= time.time():
                error = "The production window expired. Check the timeline before starting again."
                conn.execute("UPDATE production_runs SET phase = 'failed', error = ? WHERE id = ?", (error, row["id"]))
                result.update(phase="failed", error=error)
        if result["render_id"]:
            render = self.studio.get_render(result["render_id"])
            result["video_url"] = render.get("url")
            result["duration_s"] = (render["meta"] or {}).get("duration_s")
        return result

    def start(self, project_id: str, body: ProductionRequest) -> dict:
        self.studio.get_project(project_id)
        brief = body.brief.strip()
        if len(brief) < 5:
            raise StudioConflict("Enter a production brief before starting.")
        if not self.drafts.runtime.has_free_route():
            raise StudioConflict("Connect a free or local text model in AI Accounts first.")
        if body.chatgpt_writer:
            active = self.accounts.status()["active"] if self.accounts else None
            if not active or not active["plan_permission"]:
                raise StudioConflict("Enable ChatGPT plan access in AI Accounts before using its writer.")
        if body.image_style == "comfy":
            if self.drafts.comfy is None:
                raise StudioConflict("Local ComfyUI image generation is not configured in this Studio.")
            self.drafts.comfy.require_ready(body.comfy_checkpoint)
        run_id = uuid.uuid4().hex
        with closing(self.studio._connect()) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            timeline, revision = self.studio._timeline(conn, project_id)
            if timeline.clips or revision != body.revision:
                raise StudioConflict("One-prompt production needs an empty sequence at its latest revision.")
            if conn.execute(
                "SELECT 1 FROM production_drafts WHERE project_id = ? AND lease_until > ? "
                "AND status IN ('queued','running','cancelling')",
                (project_id, time.time()),
            ).fetchone():
                raise StudioConflict("Stop or finish the existing production draft first.")
            if conn.execute(
                "SELECT 1 FROM production_runs WHERE project_id = ? AND expires_at > ? "
                "AND phase NOT IN ('done','failed','cancelled')",
                (project_id, time.time()),
            ).fetchone():
                raise StudioConflict("Production is already running on this sequence.")
            conn.execute(
                "INSERT INTO production_runs (id, project_id, phase, narration, expires_at, created_at) "
                "VALUES (?, ?, 'queued', ?, ?, ?)",
                (run_id, project_id, body.narration, time.time() + LEASE_SECONDS, _now()),
            )
        threading.Thread(
            target=self._worker,
            args=(
                run_id, project_id, brief, revision, body.narration, body.chatgpt_writer,
                body.input_mode, body.image_style, body.comfy_checkpoint, body.comfy_steps,
                body.comfy_animate,
            ),
            name=f"studio-production-{run_id[:8]}", daemon=True,
        ).start()
        return self.latest(project_id)

    def _phase(
        self, run_id: str, project_id: str, phase: str, message: str, *,
        draft_id: str | None = None, render_id: str | None = None, error: str | None = None,
    ) -> None:
        with closing(self.studio._connect()) as conn, conn:
            changed = conn.execute(
                "UPDATE production_runs SET phase = ?, draft_id = COALESCE(?, draft_id), "
                "render_id = COALESCE(?, render_id), error = ? WHERE id = ? "
                "AND phase NOT IN ('done','failed','cancelled')",
                (phase, draft_id, render_id, error, run_id),
            )
            if changed.rowcount:
                self.studio._event(conn, project_id, "producer", "production_stage", message)

    def _plan_writer(self, model: str, prompt: str) -> dict:
        assert self.accounts is not None
        try:
            answer = self.accounts.prompt(PlanPrompt(model=model, prompt=prompt), output_limit=768)
        except (HTTPException, OAuthError) as error:
            raise ProviderError("The chosen ChatGPT plan writer was unavailable.") from error
        return {
            "text": answer["text"], "model_id": answer["model"], "resolved_model": answer["model"],
            "usage": answer["usage"], "latency_ms": answer["latency_ms"],
            "cost_status": "chatgpt_plan", "cost_evidence": "Opted-in ChatGPT plan allowance",
            "routing": {"provider_id": "chatgpt_plan", "role_applied": True, "role_fallback": False},
        }

    def _worker(
        self, run_id: str, project_id: str, brief: str, revision: int, narration: bool, plan_model: str | None,
        input_mode: str = "brief", image_style: str = "motion",
        comfy_checkpoint: str | None = None, comfy_steps: int = 20, comfy_animate: bool = True,
    ) -> None:
        deadline = time.monotonic() + LEASE_SECONDS
        try:
            writer = (lambda prompt: self._plan_writer(plan_model, prompt)) if plan_model else None
            crew_brief = brief if input_mode == "brief" else (
                "The following is the user's supplied narration script. Plan visuals and sound around it; "
                "do not replace its intended spoken words.\n\n" + brief
            )
            draft = self.drafts.start(project_id, crew_brief, parallel=True, writer=writer)
            draft_id = draft["id"]
            self._phase(run_id, project_id, "crew", "The production crew is preparing the film.", draft_id=draft_id)
            while time.monotonic() < deadline:
                draft = self.drafts.latest(project_id)
                if draft is None or draft["id"] != draft_id:
                    raise StudioConflict("The draft changed during production.")
                if draft["status"] not in ACTIVE_DRAFTS:
                    break
                time.sleep(0.5)
            if draft["status"] == "cancelled":
                self._phase(run_id, project_id, "cancelled", "Production stopped during the crew draft.")
                return
            if draft["status"] != "done":
                raise StudioConflict(draft.get("error") or "The crew did not complete its draft.")

            if image_style == "comfy":
                self._phase(
                    run_id, project_id, "motion",
                    "Generating one ComfyUI image per shot locally; the first image can take minutes.",
                )
            elif image_style == "cards":
                self._phase(run_id, project_id, "motion", "Placing editable shot cards locally.")
            else:
                self._phase(run_id, project_id, "motion", "Generating illustrated motion shots locally.")
            placed = self.drafts.storyboard(
                project_id, draft_id, revision, style=image_style,
                comfy_checkpoint=comfy_checkpoint, comfy_steps=comfy_steps,
                comfy_animate=comfy_animate,
            )
            revision = placed["revision"]
            if placed.get("warnings"):
                self._phase(
                    run_id, project_id, "motion",
                    "ComfyUI kept some shots as stills: " + "; ".join(placed["warnings"])[:300],
                )
            if narration:
                self._phase(run_id, project_id, "narration", "Creating and placing local narration.")
                placed = self.drafts.narration(
                    project_id, draft_id, revision=revision, **({"text": brief} if input_mode == "script" else {}),
                )
                revision = placed["revision"]
                if placed.get("fit"):
                    self._phase(
                        run_id, project_id, "narration",
                        f"Picture retimed from {placed['fit']['from_frames']} to "
                        f"{placed['fit']['to_frames']} frames to match the voiceover.",
                    )
                if placed["trimmed_frames"]:
                    raise StudioConflict(
                        f"Narration exceeds the picture by {placed['trimmed_frames']} frames and was trimmed. "
                        "The timeline is saved: extend the picture or shorten the narration, then render manually."
                    )
            render = self.studio.start_render(project_id, expected_revision=revision)
            render_id = render["id"]
            self._phase(run_id, project_id, "render", "Rendering the assembled film.", render_id=render_id)
            while time.monotonic() < deadline:
                render = self.studio.get_render(render_id)
                if render["status"] in {"done", "failed"}:
                    break
                time.sleep(0.5)
            if render["status"] != "done":
                raise StudioConflict("The assembled timeline is saved. The final render did not complete.")
            self._phase(run_id, project_id, "done", "One-prompt production completed.")
        except (StudioConflict, StorageInsufficient) as error:
            self._phase(run_id, project_id, "failed", "Automatic production stopped.", error=str(error))
        except Exception:  # noqa: BLE001 - a failed worker must leave a durable terminal state
            self._phase(run_id, project_id, "failed", "Automatic production stopped.", error="Studio could not complete this stage.")


def register_production_routes(app: FastAPI, runs: ProductionRuns) -> None:
    @app.get("/api/studio/projects/{project_id}/production-run")
    def latest(project_id: str, request: Request) -> dict:
        local_origin(request)
        return {"run": runs.latest(project_id)}

    @app.post("/api/studio/projects/{project_id}/production-run", status_code=202)
    def start(project_id: str, body: ProductionRequest, request: Request) -> dict:
        local_origin(request, json_post=True)
        return {"run": runs.start(project_id, body)}
