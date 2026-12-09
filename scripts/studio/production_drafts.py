"""Project-scoped preproduction through the existing zero-cost model router."""

from __future__ import annotations

import json
import logging
import os
import tempfile
import threading
import time
import uuid
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import closing, suppress
from pathlib import Path
from typing import Any, Literal

from fastapi import FastAPI, Request
from integrations.local_request import local_origin
from providers.base import ProviderError, reported_cost
from providers.runtime import ProviderRuntime
from pydantic import BaseModel, Field
from studio import (
    chatterbox_voice,
    code_film,
    film_style,
    github_presenter,
    open_generative,
    tech_explainer,
)
from studio import narration as narration_service
from studio.comfy import ComfyService
from studio.comfy_video import ComfyVideoService
from studio.narration import (
    DEFAULT_RATE,
    MAX_NARRATION_CHARS,
    NarrationError,
    clean_script,
    narrator_text,
)
from studio.service import StudioConflict, StudioNotFound, StudioService, _now
from studio.storyboard import StoryboardStyle, build_storyboard, storyboard_shots

ACTIVE = {"queued", "running", "cancelling"}
LEASE_SECONDS = 900
LOGGER = logging.getLogger(__name__)
CrewWriter = Callable[[str], dict[str, Any]]
TASKS = (
    ("writer", (
        "Write a concise opening hook and a timed voiceover or title-card script. "
        "Put only spoken words on a separate line beginning Voiceover:. "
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

#: Optional crew mode. Independent craft tasks start together, then the
#: dependent shot plan and sound pass share the writers' context, and QA
#: reviews the assembled result. The persisted result order stays stable.
PARALLEL_GROUPS = (
    (
        ("writer", TASKS[0][1]),
        ("researcher", (
            "Research the audience, format conventions and three concrete visual "
            "references for the brief. Return concise, practical notes and do not "
            "invent product claims or availability."
        )),
    ),
    (
        ("cinematographer", TASKS[1][1]),
        ("sound", (
            "Draft a sound and music direction: ambience, voice treatment, "
            "music energy curve and three mix notes. Keep it practical for a "
            "short vertical video and do not claim copyrighted tracks."
        )),
    ),
    (("qa", TASKS[2][1]),),
)


class Brief(BaseModel):
    brief: str = Field(min_length=5, max_length=4000)
    parallel: bool = False


class FlowHandoffRequest(BaseModel):
    brief: str = Field(min_length=5, max_length=4000)
    format: str = Field(default="9:16", pattern=r"^(9:16|16:9|1:1)$")


class StoryboardRequest(BaseModel):
    revision: int = Field(ge=1)
    style: StoryboardStyle = "cards"
    comfy_checkpoint: str | None = Field(default=None, max_length=255)
    comfy_steps: int = Field(default=20, ge=1, le=60)
    comfy_animate: bool = True
    film_look: film_style.LookKey = "paper-diorama"
    film_quality: Literal["preview", "standard", "final"] = "preview"


class NarrationRequest(BaseModel):
    revision: int = Field(ge=1)
    text: str = Field(default="", max_length=MAX_NARRATION_CHARS)
    voice: str | None = Field(default=None, max_length=120)
    rate: int = Field(default=DEFAULT_RATE, ge=80, le=320)


class ProductionDrafts:
    def __init__(
        self, studio: StudioService, runtime: ProviderRuntime,
        *, narrator: Callable[..., str | None] | None = None,
        comfy: ComfyService | None = None,
        video: ComfyVideoService | None = None,
    ) -> None:
        self.studio = studio
        self.runtime = runtime
        self.narrator = narrator or narration_service.synthesize
        self.comfy = comfy
        self.video = video

    @staticmethod
    def _public(row: Any) -> dict[str, Any]:
        data = dict(row)
        data.pop("lease_until", None)
        data["results"] = json.loads(data["results"])
        data["narration"] = {
            "text": data.pop("narration_text", None) or narrator_text(data),
            "asset_id": data.pop("narration_asset_id", None),
            "clip_id": data.pop("narration_clip_id", None),
            "created_at": data.pop("narration_created_at", None),
        }
        completed = {item["role"] for item in data["results"]}
        data["parallel"] = bool(data["parallel"] or completed.intersection({"researcher", "sound"}))
        groups = PARALLEL_GROUPS if data["parallel"] else tuple((task,) for task in TASKS)
        current_role = data["current_role"]
        active = data["status"] in {"running", "cancelling"}
        data["crew"] = [
            {
                "role": role,
                "status": (
                    "done" if role in completed
                    else "running" if active and current_role == group[0][0]
                    else "waiting" if data["status"] in ACTIVE
                    else "stopped"
                ),
            }
            for group in groups for role, _ in group
        ]
        return data

    @staticmethod
    def _failure_detail(role: str, error: ProviderError) -> str:
        """A short, secret-free description of a failed role request."""
        status = getattr(error, "status_code", None)
        attempted = getattr(error, "attempted", None) or []
        targets = ", ".join(
            f"{item.get('provider_id')}/{item.get('model')}"
            for item in attempted
            if isinstance(item, dict)
        )
        detail = f"{role}: {type(error).__name__}"
        if status:
            detail += f" HTTP {status}"
        if targets:
            detail += f" · tried {targets}"
        return detail[:500]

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
            payload = self._public(row)
        return self._sync_narration_clip(project_id, payload)

    def _sync_narration_clip(self, project_id: str, draft: dict[str, Any]) -> dict[str, Any]:
        """Expose the clip only while the latest take is on the timeline.

        Undo can restore an earlier take or remove the latest one. The draft
        keeps the latest take's asset and text, but a clip id that no longer
        exists would be misleading; derive it from the timeline instead.
        """
        asset_id = draft["narration"].get("asset_id")
        if not asset_id:
            return draft
        clips = [
            clip["clip_id"] for clip in self.studio.timeline(project_id)["clips"]
            if clip["asset_id"] == asset_id
        ]
        draft["narration"]["clip_id"] = clips[0] if clips else None
        return draft

    def start(
        self, project_id: str, brief: str, *, parallel: bool = False, writer: CrewWriter | None = None,
        tech: bool = False, github: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        project = self.studio.get_project(project_id)
        if len(brief.strip()) < 5:
            raise StudioConflict("Enter a production brief before starting a draft.")
        fixture = os.environ.get("FACELESS_FIXTURE_CREW") == "1"
        if not fixture and github is None and not self.runtime.has_free_route():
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
                "INSERT INTO production_drafts (id, project_id, brief, status, created_at, updated_at, lease_until, parallel) "
                "VALUES (?, ?, ?, 'queued', ?, ?, ?, ?)",
                (draft_id, project_id, brief.strip(), now, now, time.time() + LEASE_SECONDS, parallel),
            )
            self.studio._event(conn, project_id, "producer", "draft_queued", "Production draft queued.")
            draft = self._public(conn.execute(
                "SELECT * FROM production_drafts WHERE id = ?", (draft_id,),
            ).fetchone())
        threading.Thread(
            target=self._run, args=(draft_id, project, brief.strip(), parallel, writer, tech, github),
            name=f"draft-{draft_id[:8]}", daemon=True,
        ).start()
        return draft

    def _update(
        self, draft_id: str, project_id: str, *, status: str, role: str, kind: str, message: str,
        results: list[dict[str, Any]], error: str | None = None, group_role: str | None = None,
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
                (status, (group_role or role) if status == "running" else None, _now(), time.time() + LEASE_SECONDS,
                 json.dumps(results, ensure_ascii=False), error, draft_id),
            )
            self.studio._event(conn, project_id, role, kind, message)
            return status == "running"

    def _run_fixture(self, draft_id: str, project_id: str, brief: str) -> None:
        """Deterministic five-role crew for the HTTP/UI fixture production."""
        if os.environ.get("FACELESS_FIXTURE_FAIL") == "1":
            self._update(
                draft_id, project_id, status="failed", role="writer", kind="draft_failed",
                message="Fixture crew stopped on purpose.", results=[],
                error="Fixture failure requested by FACELESS_FIXTURE_FAIL.",
            )
            return
        results = [
            {
                "role": "writer",
                "text": (
                    "Voiceover: Eine kleine Idee. Ein ruhiger Ort. Papier, Licht und eine Geschichte, "
                    "die man behalten möchte. Faceless Studio macht daraus einen Film, noch heute."
                ),
            },
            {
                "role": "researcher",
                "text": "Paper craft, warm window light and tactile miniature sets; avoid glossy 3D and generic neon.",
            },
            {
                "role": "cinematographer",
                "text": (
                    "Shot 01: A paper lighthouse on a quiet coast at dusk. 3.5 seconds.\n"
                    "Shot 02: A miniature paper city street with one warm window. 3.5 seconds.\n"
                    "Shot 03: A felt forest clearing with a small glowing box. 3.5 seconds."
                ),
            },
            {
                "role": "sound",
                "text": "Warm room tone, a single soft bell and restrained acoustic pulse under the voice.",
            },
            {
                "role": "qa",
                "text": "PASS: no product claims, legible at mobile size, one visual language across all shots.",
            },
        ]
        saved: list[dict[str, Any]] = []
        for result in results:
            saved.append(result)
            if not self._update(
                draft_id, project_id, status="running", role=result["role"],
                kind="draft_task_done", message=f"{result['role'].capitalize()} fixture result saved.",
                results=saved,
            ):
                return
        self._update(
            draft_id, project_id, status="done", role="producer", kind="draft_done",
            message="Fixture crew completed the ad.", results=results,
        )

    def _run(
        self, draft_id: str, project: dict[str, Any], brief: str, parallel: bool = False,
        writer: CrewWriter | None = None, tech: bool = False, github: dict[str, str] | None = None,
    ) -> None:
        if os.environ.get("FACELESS_FIXTURE_CREW") == "1":
            self._run_fixture(draft_id, project["id"], brief)
            return
        if parallel:
            self._run_parallel(draft_id, project, brief, writer, tech, github)
            return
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
                response = self.runtime.chat(prompt, role=role, max_tokens=4096)
                try:
                    result = self._task_result(role, response, started)
                except ProviderError as error:
                    self._update(
                        draft_id, project_id, status="failed", role=role, kind="draft_failed",
                        message=f"{role.capitalize()} · provider returned an incomplete draft.",
                        results=results, error=str(error),
                    )
                    return
                if not self._update(
                    draft_id, project_id, status="running", role=role, kind="draft_task_done",
                    message=f"{role.capitalize()} saved a draft · {result['provider_id']} / {result['model_id']}.",
                    results=[*results, result],
                ):
                    return
                results.append(result)
            self._update(
                draft_id, project_id, status="done", role="producer", kind="draft_done",
                message="Script, shot plan and review are ready.", results=results,
            )
        except ProviderError as error:
            detail = self._failure_detail(role, error)
            self._update(
                draft_id, project_id, status="failed", role=role, kind="draft_failed",
                message=f"{role.capitalize()} · provider request failed ({type(error).__name__}).",
                results=results, error=detail,
            )
        except Exception as error:  # noqa: BLE001 - prevent a stuck run without logging prompts
            LOGGER.error("Production draft %s failed: %s", draft_id, type(error).__name__)
            self._update(
                draft_id, project_id, status="failed", role=role, kind="draft_failed",
                message="Production draft stopped after an internal error.", results=results,
                error="The studio could not complete this draft.",
            )

    def _execute_task(
        self, role: str, instruction: str, project: dict[str, Any], brief: str,
        context: list[dict[str, Any]], writer: CrewWriter | None = None, tech: bool = False,
        github: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        if tech and role == "sound":
            return {
                "role": role, "text": tech_explainer.SOUND_DIRECTION, "provider_id": "local",
                "model_id": "FFmpeg / product-pulse", "cost_status": "local",
                "started_at": _now(), "finished_at": _now(),
            }
        if github and role != "writer":
            return self._local_github_result(role, github, context)
        if tech and role == "cinematographer":
            instruction = (
                "Plan 6–8 vertical motion-graphic screens to match the voiceover. "
                "Start each line with the format 'Shot 1: 6s | Short headline | Task → Fallback → Resume'. "
                "Use only short viewer-facing labels in the brief's language. "
                "Exclude camera directions, asset notes, interface branding and invented metrics."
            )
        prompt = (
            f"{instruction}\nSequence canvas: {project['width']}×{project['height']}, {project['fps']} fps."
            f"\nKeep the deliverable under 230 words. Output only the deliverable."
            f"\nProduction brief:\n{brief}"
        )
        for completed in context:
            prompt += f"\n\n{completed['role']} draft:\n{completed['text']}"
        started = _now()
        if github and not writer and not self.runtime.has_free_route():
            return self._local_github_result(role, github, context)
        try:
            response = writer(prompt) if role == "writer" and writer else self.runtime.chat(
                prompt, role=role, max_tokens=4096,
            )
            result = self._task_result(role, response, started)
            if github:
                spoken = narrator_text({"results": [result]})
                if not github_presenter.usable_voiceover(spoken):
                    return self._local_github_result(role, github, context)
                result["text"] = f"Voiceover: {spoken}"
            return result
        except ProviderError:
            if github is None:
                raise
            return self._local_github_result(role, github, context)

    @staticmethod
    def _local_github_result(role: str, repo: dict[str, str], context: list[dict[str, Any]]) -> dict[str, Any]:
        return {
            "role": role, "text": github_presenter.local_role_text(role, repo, context),
            "provider_id": "local", "model_id": "GitHub metadata", "cost_status": "local",
            "started_at": _now(), "finished_at": _now(),
        }

    @staticmethod
    def _task_result(role: str, response: dict[str, Any], started: str) -> dict[str, Any]:
        """Build one persisted role result from a provider response."""
        output = response["text"].strip()
        if not output or response.get("finish_reason") == "length":
            reason = "token limit" if response.get("finish_reason") == "length" else "empty response"
            raise ProviderError(f"{role} returned an incomplete draft ({reason}).")
        routing = response.get("routing") or {}
        return {
            "role": role, "text": output,
            "provider_id": routing["provider_id"],
            "model_id": response["model_id"],
            "resolved_model": response.get("resolved_model"),
            "role_applied": bool(routing.get("role_applied")),
            "role_fallback": bool(routing.get("role_fallback")),
            "routing_targets": routing.get("targets", []),
            "cost_status": response.get("cost_status"),
            "cost_evidence": response.get("cost_evidence"),
            "started_at": started, "finished_at": _now(),
            "latency_ms": response.get("latency_ms"),
            "reported_cost_usd": reported_cost(response.get("usage")),
        }

    def _run_parallel(
        self, draft_id: str, project: dict[str, Any], brief: str, writer: CrewWriter | None = None,
        tech: bool = False, github: dict[str, str] | None = None,
    ) -> None:
        project_id = project["id"]
        results: list[dict[str, Any]] = []
        role = "producer"
        try:
            for group in PARALLEL_GROUPS:
                context = list(results)
                if not self._update(
                    draft_id, project_id, status="running", role=group[0][0],
                    kind="draft_task_started",
                    message=f"{', '.join(item[0] for item in group)} · working together.",
                    results=results,
                ):
                    return
                # Emit explicit start events for the other crew members so the
                # live workspace shows the concurrent work instead of one bar.
                with closing(self.studio._connect()) as conn, conn:
                    for item_role, _instruction in group[1:]:
                        self.studio._event(
                            conn, project_id, item_role, "draft_task_started",
                            f"{item_role.capitalize()} started in parallel.",
                        )
                completed: dict[str, dict[str, Any]] = {}
                failures: dict[str, Exception] = {}
                with ThreadPoolExecutor(max_workers=len(group)) as pool:
                    futures = {
                        pool.submit(
                            self._execute_task, item_role, instruction, project, brief, context, writer, tech, github,
                        ): item_role
                        for item_role, instruction in group
                    }
                    for future in as_completed(futures):
                        item_role = futures[future]
                        role = item_role
                        try:
                            completed[item_role] = future.result()
                        except Exception as error:  # noqa: BLE001
                            failures[item_role] = error
                            continue
                        saved = [completed[key] for key, _ in group if key in completed]
                        if not self._update(
                            draft_id, project_id, status="running", role=item_role, group_role=group[0][0],
                            kind="draft_task_done", message=f"{item_role.capitalize()} saved a draft.",
                            results=[*results, *saved],
                        ):
                            return
                results.extend(completed[key] for key, _ in group if key in completed)
                if failures:
                    role = next(key for key, _ in group if key in failures)
                    error = failures[role]
                    detail = (
                        self._failure_detail(role, error) if isinstance(error, ProviderError)
                        else "The studio could not complete this crew task."
                    )
                    self._update(
                        draft_id, project_id, status="failed", role=role, kind="draft_failed",
                        message=f"{role.capitalize()} · task failed ({type(error).__name__}).",
                        results=results, error=detail,
                    )
                    return
            self._update(
                draft_id, project_id, status="done", role="producer", kind="draft_done",
                message="Script, research, shot plan, sound and review are ready.",
                results=results,
            )
        except Exception as error:  # noqa: BLE001 - never leave a persistent run stuck
            LOGGER.error("Parallel draft %s failed: %s", draft_id, type(error).__name__)
            self._update(
                draft_id, project_id, status="failed", role=role, kind="draft_failed",
                message="Parallel production draft stopped after an internal error.",
                results=results, error="The studio could not complete this draft.",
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

    def narration(
        self, project_id: str, draft_id: str, *, text: str = "", revision: int,
        voice: str | None = None, rate: int = DEFAULT_RATE,
        tech: bool = False,
    ) -> dict[str, Any]:
        """Synthesize edited narrator text locally and place it on the timeline.

        The WAV is produced on this machine by an installed neural voice or by
        Windows SAPI and enters the timeline through the normal media import
        (ffprobe metadata, asset row, revision-checked placement, one undo
        snapshot). No provider is called.
        """
        draft = self.latest(project_id)
        if not draft or draft["id"] != draft_id or draft["status"] != "done":
            raise StudioConflict("Narration requires the latest completed production draft.")
        script = clean_script(text) or draft["narration"]["text"]
        if len(script) < 3:
            raise StudioConflict("Enter narrator text before generating audio.")
        if len(script) > MAX_NARRATION_CHARS:
            raise StudioConflict(f"Narrator text is limited to {MAX_NARRATION_CHARS} characters.")
        with tempfile.NamedTemporaryFile(
            prefix="fs_narration_", suffix=".wav", dir=self.studio.media_dir, delete=False,
        ) as handle:
            output = Path(handle.name)
        asset: dict[str, Any] | None = None
        try:
            try:
                engine = self.narrator(script, output, voice=voice, rate=rate) or "local"
            except NarrationError as error:
                raise StudioConflict(str(error)) from error
            if not output.is_file() or output.stat().st_size <= 1024:
                raise StudioConflict("Local narration produced no usable audio on this machine.")
            if tech:
                tech_explainer.mix_narration(output)
            stamp = _now()[11:23].replace(":", "").replace(".", "")
            asset = self.studio.import_asset(output, f"Narration {draft_id[:8]} {stamp}.wav")
        finally:
            output.unlink(missing_ok=True)
        prefix = f"Narration {draft_id[:8]}"
        previous_assets = {
            item["asset_id"] for item in self.studio.list_assets()
            if item["kind"] == "audio" and item["name"].startswith(prefix)
        }
        previous_assets.discard(asset["asset_id"])
        try:
            placement = self.studio.place_narration(
                project_id, asset["asset_id"], revision,
                replace_asset_ids=previous_assets, fit_picture=True,
            )
        except Exception:
            with suppress(StudioConflict, StudioNotFound, OSError):
                self.studio.delete_asset(asset["asset_id"])
            raise
        with closing(self.studio._connect()) as conn, conn:
            conn.execute(
                "UPDATE production_drafts SET narration_text = ?, narration_asset_id = ?, "
                "narration_clip_id = ?, narration_created_at = ? WHERE id = ?",
                (script, asset["asset_id"], placement["clip_id"], _now(), draft_id),
            )
            kind = {"piper": "neural", "chatterbox": "Chatterbox", "sapi": "SAPI"}.get(engine)
            self.studio._event(
                conn, project_id, "narrator", "narration_ready",
                f"Local{(' ' + kind) if kind else ''} narration placed on the "
                f"audio track ({placement['duration_frames']} frames).",
            )
        return {
            "text": script, "asset": asset, "engine": engine,
            **placement, "draft": self.latest(project_id),
        }

    def storyboard(
        self, project_id: str, draft_id: str, revision: int, *, style: StoryboardStyle = "cards",
        comfy_checkpoint: str | None = None, comfy_steps: int = 20, comfy_animate: bool = True,
        film_look: str = "paper-diorama", film_quality: str = "preview",
        on_event: Callable[[str, str], None] | None = None,
    ) -> dict[str, Any]:
        draft = self.latest(project_id)
        if not draft or draft["id"] != draft_id or draft["status"] != "done":
            raise StudioConflict("The storyboard requires the latest completed production draft.")
        shot_plan = next((item["text"] for item in draft["results"] if item["role"] == "cinematographer"), "")
        project = self.studio.get_project(project_id)
        if style in {"code", "ltx", "wan", "open-generative"}:
            try:
                film_style.require(film_look)
            except ValueError as error:
                raise StudioConflict(str(error)) from error
        if style == "comfy":
            if self.comfy is None:
                raise StudioConflict("Local ComfyUI image generation is not configured in this Studio.")
            result = self.comfy.storyboard(
                project_id, shot_plan, revision, brief=draft["brief"],
                checkpoint=comfy_checkpoint or "", steps=comfy_steps, animate=comfy_animate,
            )
        elif style == "code":
            result = code_film.render_storyboard(
                self.studio, project_id, shot_plan, revision,
                width=project["width"], height=project["height"], fps=project["fps"],
                look=film_look, quality_key=film_quality, seed=2026,
                palette=list(film_style.look(film_look)["palette"]), on_event=on_event,
            )
        elif style in {"ltx", "wan"}:
            if self.video is None:
                raise StudioConflict("Local ComfyUI video generation is not configured in this Studio.")
            result = self.video.storyboard(
                project_id, shot_plan, revision, engine=style,
                width=project["width"], height=project["height"], fps=project["fps"],
                look_key=film_look, seed=2026,
            )
        elif style == "open-generative":
            result = open_generative.render_storyboard(
                self.studio, project_id, shot_plan, revision,
                width=project["width"], height=project["height"], fps=project["fps"],
                look_key=film_look, seed=2026, on_event=on_event,
            )
        else:
            result = build_storyboard(
                self.studio, project, shot_plan, revision, style=style, brief=draft["brief"],
            )
        if style in {"code", "ltx", "wan", "open-generative"}:
            result["provenance"] = {
                "engine": style,
                "look": film_look,
                "quality": film_quality if style == "code" else None,
                "seed": 2026,
            }
        return result

    def flow_shots(self, project_id: str, draft_id: str) -> dict:
        draft = self.latest(project_id)
        if not draft or draft["id"] != draft_id or draft["status"] != "done":
            raise StudioConflict("Prepare a completed crew draft before exporting individual Flow prompts.")
        project = self.studio.get_project(project_id)
        aspect = project["width"] / project["height"]
        format_name = "9:16" if aspect < .85 else "16:9" if aspect > 1.17 else "1:1"
        plan = next((item["text"] for item in draft["results"] if item["role"] == "cinematographer"), "")
        shots = [
            {
                "number": index,
                "target_seconds": duration,
                "prompt": (
                    f"Create one cinematic shot in Google Flow. Target {duration:g} seconds, {format_name}. "
                    "Use the same subject, wardrobe and visual palette as the other shots in this production. "
                    "Use the provided reference character or ingredient if available. "
                    "Keep the camera direction and key action explicit. Avoid unrequested typography or logos.\n\n"
                    f"Production brief:\n{draft['brief']}\n\nShot {index}:\n{text}"
                ),
            }
            for index, (text, duration) in enumerate(storyboard_shots(plan), 1)
        ]
        return {
            "mode": "assisted",
            "url": "https://flow.google.com/",
            "format": format_name,
            "shots": shots,
        }


def register_draft_routes(app: FastAPI, drafts: ProductionDrafts) -> None:
    @app.get("/api/studio/narration/voices")
    def narration_voices(request: Request) -> dict:
        local_origin(request)
        try:
            voices = narration_service.available_voices()
        except NarrationError as error:
            raise StudioConflict(str(error)) from error
        neural = any(item.get("engine") in {"piper", "chatterbox"} for item in voices)
        return {
            "voices": voices,
            "neural": neural,
            "engines": {
                "piper": {
                    "available": any(item.get("engine") == "piper" for item in voices),
                    "voice_count": sum(item.get("engine") == "piper" for item in voices),
                },
                "chatterbox": chatterbox_voice.status(),
            },
        }

    @app.get("/api/studio/projects/{project_id}/production-draft")
    def latest(project_id: str, request: Request) -> dict[str, Any]:
        local_origin(request)
        return {"draft": drafts.latest(project_id)}

    @app.post("/api/studio/projects/{project_id}/production-draft", status_code=202)
    def start(project_id: str, body: Brief, request: Request) -> dict[str, Any]:
        local_origin(request, json_post=True)
        return {"draft": drafts.start(project_id, body.brief, parallel=body.parallel)}

    @app.post("/api/studio/projects/{project_id}/production-draft/{draft_id}/cancel")
    def cancel(project_id: str, draft_id: str, request: Request) -> dict[str, Any]:
        local_origin(request, json_post=True)
        return {"draft": drafts.cancel(project_id, draft_id)}

    @app.post("/api/studio/projects/{project_id}/production-draft/{draft_id}/narration", status_code=201)
    def narration(project_id: str, draft_id: str, body: NarrationRequest, request: Request) -> dict[str, Any]:
        local_origin(request, json_post=True)
        return drafts.narration(
            project_id, draft_id, text=body.text, revision=body.revision,
            voice=body.voice, rate=body.rate,
        )

    @app.post("/api/studio/projects/{project_id}/production-draft/{draft_id}/storyboard", status_code=201)
    def storyboard(project_id: str, draft_id: str, body: StoryboardRequest, request: Request) -> dict[str, Any]:
        local_origin(request, json_post=True)
        return drafts.storyboard(
            project_id, draft_id, body.revision, style=body.style,
            comfy_checkpoint=body.comfy_checkpoint, comfy_steps=body.comfy_steps,
            comfy_animate=body.comfy_animate, film_look=body.film_look,
            film_quality=body.film_quality,
        )

    @app.get("/api/studio/projects/{project_id}/production-draft/{draft_id}/flow-shots")
    def flow_shots(project_id: str, draft_id: str, request: Request) -> dict:
        local_origin(request)
        return drafts.flow_shots(project_id, draft_id)

    @app.post("/api/studio/google-flow/handoff")
    def google_flow_handoff(body: FlowHandoffRequest, request: Request) -> dict[str, Any]:
        """Prepare a prompt for Google Flow; never pretend to automate an account."""
        local_origin(request, json_post=True)
        prompt = (
            "Create a short cinematic video in Google Flow. "
            f"Aspect ratio: {body.format}. "
            "Use a consistent subject, controlled camera movement, natural sound "
            "and one clear title card. Keep every shot legible on mobile. "
            "Do not invent product claims, prices or statistics; no logos, "
            "watermarks or unreadable microcopy.\n\n"
            f"Production brief:\n{body.brief.strip()}"
        )
        return {
            "mode": "assisted",
            "status": "manual_handoff",
            "url": "https://labs.google/fx/tools/flow",
            "prompt": prompt,
            "note": (
                "Google Flow has no documented agent API. Studio prepares the prompt "
                "and opens Flow; the user signs in and runs the generation manually."
            ),
        }
