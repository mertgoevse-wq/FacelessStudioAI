"""Loopback-only tool discovery, execution and project event streams."""

from __future__ import annotations

import asyncio
import time
import uuid
from collections.abc import AsyncIterator
from contextlib import closing
from dataclasses import dataclass
from typing import Any, Literal

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from integrations.local_request import local_origin
from providers.base import ProviderError
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator
from studio.comfy import PROJECT_MAX_EDGE, ComfyService
from studio.film_style import LookKey
from studio.narration import DEFAULT_RATE, MAX_NARRATION_CHARS
from studio.production_drafts import ProductionDrafts
from studio.production_run import ProductionRequest, ProductionRuns
from studio.service import StudioConflict, StudioService
from studio.storyboard import StoryboardStyle

CALL_TIMEOUT = 10
STREAM_POLL_INTERVAL = 0.75
STREAM_HEARTBEAT = 15


class NoArguments(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Cursor(NoArguments):
    since_id: int = Field(default=0, ge=0, le=2**63 - 1)


class FindEvent(NoArguments):
    event_id: int = Field(ge=1, le=2**63 - 1)


class ProjectEvent(BaseModel):
    id: int
    project_id: str
    ts: str
    agent: str
    kind: str
    message: str


class Track(BaseModel):
    track_id: str
    name: str
    track_type: str


class Clip(BaseModel):
    clip_id: str
    track_id: str
    asset_id: str
    start_frame: int
    duration_frames: int
    source_in_frame: int
    asset_missing: bool


class ProjectState(BaseModel):
    project_id: str
    title: str
    width: int
    height: int
    fps: int
    revision: int
    duration_frames: int
    render_duration_frames: int
    clip_count: int
    tracks: list[Track]
    clips: list[Clip]
    problems: list[str]


class Observation(BaseModel):
    events: list[ProjectEvent]
    next_cursor: int


class ActionEvidence(BaseModel):
    event: ProjectEvent | None


class DraftStatusRequest(NoArguments):
    pass


class StartDraft(NoArguments):
    brief: str = Field(min_length=5, max_length=4000)
    parallel: bool = True


class ModelTurn(NoArguments):
    prompt: str = Field(min_length=1, max_length=600)
    role: str | None = Field(default=None, pattern=r"^[a-z_]{2,40}$")
    provider_id: str | None = Field(default=None, pattern=r"^[a-z0-9_]{2,40}$")
    max_tokens: int = Field(default=512, ge=1, le=2048)

    @model_validator(mode="after")
    def _one_route(self) -> ModelTurn:
        if self.provider_id and self.role:
            raise ValueError("Use either role or provider_id, not both.")
        return self


class StopDraft(NoArguments):
    draft_id: str = Field(pattern=r"^[0-9a-f]{32}$")


class PlaceStoryboard(StopDraft):
    revision: int = Field(ge=1)
    style: StoryboardStyle = "cards"
    comfy_checkpoint: str | None = Field(default=None, max_length=255)
    comfy_steps: int = Field(default=20, ge=1, le=60)
    comfy_animate: bool = True
    film_look: LookKey = "paper-diorama"
    film_quality: Literal["preview", "standard", "final"] = "preview"


class ComfyStatusRequest(NoArguments):
    pass


class ComfyImageRequest(NoArguments):
    prompt: str = Field(min_length=5, max_length=2000)
    checkpoint: str = Field(min_length=1, max_length=255)
    width: int = Field(default=512, ge=64, le=PROJECT_MAX_EDGE)
    height: int = Field(default=512, ge=64, le=PROJECT_MAX_EDGE)
    steps: int = Field(default=20, ge=1, le=60)


class ComfyStoryboard(StopDraft):
    revision: int = Field(ge=1)
    checkpoint: str = Field(min_length=1, max_length=255)
    steps: int = Field(default=20, ge=1, le=60)
    animate: bool = True


class ComfyQueue(BaseModel):
    running: int = 0
    pending: int = 0


class ComfyStatusResult(BaseModel):
    reachable: bool
    base: str
    version: str | None = None
    device: str | None = None
    checkpoints: list[str]
    queue: ComfyQueue
    desktop_installed: bool
    desktop_path: str | None = None
    models_dir: str | None = None
    local_models: list[str]
    hint: str


class ComfyImageResult(BaseModel):
    asset: dict[str, Any]
    prompt_id: str
    checkpoint: str
    width: int
    height: int
    steps: int
    seed: int
    elapsed_s: float
    label: str


class CrewMember(BaseModel):
    role: str
    status: str


class CrewResult(BaseModel):
    role: str
    provider_id: str
    model_id: str
    text: str


class NarrationState(BaseModel):
    text: str
    asset_id: str | None = None
    clip_id: str | None = None
    created_at: str | None = None


class DraftState(BaseModel):
    id: str
    status: str
    crew: list[CrewMember]
    results: list[CrewResult]
    error: str | None
    narration: NarrationState | None = None


class DraftObservation(BaseModel):
    draft: DraftState | None


class NarrateDraft(NoArguments):
    draft_id: str = Field(pattern=r"^[0-9a-f]{32}$")
    revision: int = Field(ge=1)
    text: str = Field(default="", max_length=MAX_NARRATION_CHARS)
    voice: str | None = Field(default=None, max_length=120)
    rate: int = Field(default=DEFAULT_RATE, ge=80, le=320)


class NarrationResult(BaseModel):
    text: str
    engine: str = "local"
    asset: dict[str, Any]
    clip_id: str
    track_id: str
    created_track: bool = False
    revision: int
    duration_frames: int
    trimmed_frames: int
    sequence_frames: int
    fit: dict[str, Any] | None = None
    fit_skipped: str | None = None
    draft: DraftState


class ModelTurnResult(BaseModel):
    text: str
    provider_id: str
    model_id: str
    resolved_model: str | None = None
    role: str | None = None
    role_applied: bool = False
    cost_status: str | None = None
    latency_ms: float | None = None


class StoryboardPlacement(BaseModel):
    revision: int
    shots: int
    duration_frames: int
    images: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    animated_shots: int | None = None
    width: int | None = None
    height: int | None = None
    checkpoint: str | None = None


class StartRender(NoArguments):
    revision: int = Field(ge=1)


class RenderStatusRequest(NoArguments):
    pass


class ProductionStatusRequest(NoArguments):
    pass


class ProductionState(BaseModel):
    id: str
    phase: str
    narration: bool
    draft_id: str | None
    render_id: str | None
    error: str | None
    video_url: str | None = None
    duration_s: float | None = None
    film_engine: str | None = None
    film_look: str | None = None
    film_quality: str | None = None
    film_seed: int | None = None
    qc: dict[str, Any] | None = None


class ProductionObservation(BaseModel):
    run: ProductionState | None


class ReplaceVisual(NoArguments):
    clip_id: str = Field(min_length=1, max_length=80)
    asset_id: str = Field(pattern=r"^asset_[0-9a-f]{12}$")
    revision: int = Field(ge=1)
    source_in_frame: int = Field(default=0, ge=0)


class ReplacedClip(BaseModel):
    clip: Clip
    revision: int


class RenderState(BaseModel):
    id: str
    status: str
    url: str | None = None
    error: str | None = None


class RenderObservation(BaseModel):
    render: RenderState | None


class ToolCall(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=80)
    arguments: dict[str, Any] = Field(default_factory=dict)


@dataclass(frozen=True)
class Tool:
    description: str
    input: type[BaseModel]
    output: type[BaseModel]
    mutates: bool = False


TOOLS = {
    "studio.get_state": Tool("Read the current sequence and media timeline.", NoArguments, ProjectState),
    "studio.observe": Tool("Read up to 100 recorded project events after an event cursor.", Cursor, Observation),
    "studio.verify_action": Tool("Verify that an immutable event ID belongs to this project.", FindEvent, ActionEvidence),
}
PRODUCTION_TOOLS = {
    "studio.draft_status": Tool("Read the latest crew, states and saved results.", DraftStatusRequest, DraftObservation),
    "studio.start_draft": Tool("Start preproduction using free or local text models.", StartDraft, DraftObservation, True),
    "studio.narrate_draft": Tool(
        "Generate local narration (neural voice or Windows SAPI) from editable draft text and place it on the audio track.",
        NarrateDraft, NarrationResult, True,
    ),
    "studio.model_turn": Tool(
        "Run one short prompt through the configured free or local model route, "
        "optionally pinned to one provider.",
        ModelTurn, ModelTurnResult, True,
    ),
    "studio.stop_draft": Tool("Stop the specified crew after its in-flight operations.", StopDraft, DraftObservation, True),
    "studio.place_storyboard": Tool(
        "Place shot cards, offline illustrations, ComfyUI images, code-film shots, or LTX/Wan "
        "shots from a completed draft on an empty timeline.",
        PlaceStoryboard, StoryboardPlacement, True,
    ),
    "studio.start_render": Tool("Queue a local render for the given timeline revision.", StartRender, RenderObservation, True),
    "studio.render_status": Tool("Read the latest local render and its preview URL.", RenderStatusRequest, RenderObservation),
    "studio.replace_visual": Tool("Replace a clip's visual source while keeping its timing.", ReplaceVisual, ReplacedClip, True),
}
ONE_PROMPT_TOOLS = {
    "studio.produce_video": Tool(
        "Start a local MP4 from one brief and an empty sequence. image_style=comfy uses "
        "a local ComfyUI checkpoint, code renders the code-based film locally, and ltx/wan "
        "need their ComfyUI models. film_look selects one of five shared looks.",
        ProductionRequest, ProductionObservation, True,
    ),
    "studio.production_status": Tool(
        "Read the current one-prompt production stage and finished video URL.",
        ProductionStatusRequest, ProductionObservation,
    ),
}
COMFY_TOOLS = {
    "studio.comfy_status": Tool(
        "Read the local ComfyUI server, installed checkpoints and queue without submitting work.",
        ComfyStatusRequest, ComfyStatusResult,
    ),
    "studio.comfy_image": Tool(
        "Generate one image with the local ComfyUI checkpoint and import it into the media bin.",
        ComfyImageRequest, ComfyImageResult, True,
    ),
}
COMFY_STORYBOARD_TOOL = {
    "studio.comfy_storyboard": Tool(
        "Generate one ComfyUI image per shot from the latest completed draft and place "
        "the animated or still shots on an empty timeline.",
        ComfyStoryboard, StoryboardPlacement, True,
    ),
}


def _model_turn(
    studio: StudioService, drafts: ProductionDrafts, project_id: str, arguments: ModelTurn,
) -> ModelTurnResult:
    try:
        if arguments.provider_id:
            response = drafts.runtime.chat(
                arguments.prompt, provider_ids=[arguments.provider_id],
                max_tokens=arguments.max_tokens,
            )
        else:
            response = drafts.runtime.chat(
                arguments.prompt, role=arguments.role, max_tokens=arguments.max_tokens,
            )
    except ProviderError as error:
        raise StudioConflict(f"Model turn failed: {type(error).__name__}.") from error
    if response.get("finish_reason") == "length":
        raise StudioConflict("The model route stopped at its token limit before finishing.")
    text = str(response.get("text") or "").strip()
    if not text:
        raise StudioConflict("The model route returned an empty answer.")
    routing = response.get("routing") or {}
    provider_id = str(routing.get("provider_id") or "unknown")
    model_id = str(response.get("model_id") or "unknown")
    with closing(studio._connect()) as conn, conn:
        studio._event(conn, project_id, "agent", "model_turn", f"Model turn via {provider_id} / {model_id}.")
    return ModelTurnResult(
        text=text,
        provider_id=provider_id,
        model_id=model_id,
        resolved_model=response.get("resolved_model"),
        role=None if arguments.provider_id else arguments.role,
        role_applied=bool(routing.get("role_applied")),
        cost_status=response.get("cost_status"),
        latency_ms=response.get("latency_ms"),
    )


def _call(
    studio: StudioService, project_id: str, arguments: BaseModel, drafts: ProductionDrafts | None,
    runs: ProductionRuns | None, comfy: ComfyService | None = None,
) -> BaseModel:
    project = studio.get_project(project_id)
    if comfy is not None:
        if isinstance(arguments, ComfyStatusRequest):
            return ComfyStatusResult.model_validate(comfy.status())
        if isinstance(arguments, ComfyImageRequest):
            return ComfyImageResult.model_validate(comfy.generate(
                prompt=arguments.prompt, checkpoint=arguments.checkpoint,
                width=arguments.width, height=arguments.height, steps=arguments.steps,
                label="agent", project_id=project_id,
            ))
        if isinstance(arguments, ComfyStoryboard) and drafts is not None:
            return StoryboardPlacement.model_validate(drafts.storyboard(
                project_id, arguments.draft_id, arguments.revision, style="comfy",
                comfy_checkpoint=arguments.checkpoint, comfy_steps=arguments.steps,
                comfy_animate=arguments.animate,
            ))
    if runs is not None:
        if isinstance(arguments, ProductionRequest):
            return ProductionObservation.model_validate({"run": runs.start(project_id, arguments)})
        if isinstance(arguments, ProductionStatusRequest):
            return ProductionObservation.model_validate({"run": runs.latest(project_id)})
    if isinstance(arguments, Cursor):
        events = studio.events(project_id, arguments.since_id)
        next_cursor = events[-1]["id"] if events else arguments.since_id
        return Observation.model_validate({"events": events, "next_cursor": next_cursor})
    if isinstance(arguments, FindEvent):
        events = studio.events(project_id, arguments.event_id - 1, limit=1)
        event = events[0] if events and events[0]["id"] == arguments.event_id else None
        return ActionEvidence.model_validate({"event": event})
    if isinstance(arguments, StartRender):
        return RenderObservation.model_validate({"render": studio.start_render(project_id, expected_revision=arguments.revision)})
    if isinstance(arguments, RenderStatusRequest):
        return RenderObservation.model_validate({"render": studio.latest_render(project_id)})
    if isinstance(arguments, ReplaceVisual):
        swapped = studio.replace_visual(
            project_id, arguments.clip_id, arguments.asset_id, arguments.revision, arguments.source_in_frame,
            agent="agent",
        )
        return ReplacedClip.model_validate({**swapped, "clip": {**swapped["clip"], "asset_missing": False}})
    if drafts is not None:
        if isinstance(arguments, DraftStatusRequest):
            return DraftObservation.model_validate({"draft": drafts.latest(project_id)})
        if isinstance(arguments, StartDraft):
            draft = drafts.start(project_id, arguments.brief, parallel=arguments.parallel)
            return DraftObservation.model_validate({"draft": draft})
        if isinstance(arguments, ModelTurn):
            return _model_turn(studio, drafts, project_id, arguments)
        if isinstance(arguments, NarrateDraft):
            return NarrationResult.model_validate(drafts.narration(
                project_id, arguments.draft_id, text=arguments.text,
                revision=arguments.revision, voice=arguments.voice, rate=arguments.rate,
            ))
        if isinstance(arguments, PlaceStoryboard):
            return StoryboardPlacement.model_validate(drafts.storyboard(
                project_id, arguments.draft_id, arguments.revision, style=arguments.style,
                comfy_checkpoint=arguments.comfy_checkpoint, comfy_steps=arguments.comfy_steps,
                comfy_animate=arguments.comfy_animate, film_look=arguments.film_look,
                film_quality=arguments.film_quality,
            ))
        if isinstance(arguments, StopDraft):
            return DraftObservation.model_validate({"draft": drafts.cancel(project_id, arguments.draft_id)})
    timeline = studio.timeline(project_id)
    return ProjectState.model_validate({
        **timeline, "title": project["title"], "clip_count": len(timeline["clips"]),
    })


async def event_stream(
    studio: StudioService, request: Request, project_id: str, cursor: int | None,
) -> AsyncIterator[str]:
    records = await asyncio.to_thread(studio.events, project_id, cursor or 0, recent=cursor is None)
    watermark = cursor or 0
    next_heartbeat = time.monotonic() + STREAM_HEARTBEAT
    while not await request.is_disconnected():
        for event in records:
            watermark = event["id"]
            payload = ProjectEvent.model_validate(event).model_dump_json()
            yield f"id: {watermark}\nevent: project-event\ndata: {payload}\n\n"
            next_heartbeat = time.monotonic() + STREAM_HEARTBEAT
        if time.monotonic() >= next_heartbeat:
            yield ": heartbeat\n\n"
            next_heartbeat = time.monotonic() + STREAM_HEARTBEAT
        if len(records) < 100:
            await asyncio.sleep(STREAM_POLL_INTERVAL)
        records = await asyncio.to_thread(studio.events, project_id, watermark)


def register_control_routes(
    app: FastAPI, studio: StudioService, drafts: ProductionDrafts | None = None,
    runs: ProductionRuns | None = None, comfy: ComfyService | None = None,
) -> None:
    tools = {**TOOLS, **PRODUCTION_TOOLS} if drafts is not None else TOOLS
    if runs is not None:
        tools = {**tools, **ONE_PROMPT_TOOLS}
    if comfy is not None:
        tools = {**tools, **COMFY_TOOLS}
        if drafts is not None:
            tools = {**tools, **COMFY_STORYBOARD_TOOL}
    @app.get("/api/studio/control/tools")
    def list_tools(request: Request) -> dict[str, Any]:
        local_origin(request)
        return {
            "version": 1,
            "tools": [{
                "name": name, "description": tool.description,
                "permission": "project:write" if tool.mutates else "project:read",
                "preconditions": ["existing project"],
                "timeout_seconds": None if tool.mutates else CALL_TIMEOUT, "mutates": tool.mutates,
                "input_schema": tool.input.model_json_schema(),
                "output_schema": tool.output.model_json_schema(),
            } for name, tool in tools.items()],
        }

    @app.post("/api/studio/projects/{project_id}/control/call")
    async def call(project_id: str, body: ToolCall, request: Request) -> dict[str, Any]:
        local_origin(request, json_post=True)
        tool = tools.get(body.name)
        if tool is None:
            raise HTTPException(404, "Unknown Studio tool.")
        try:
            arguments = tool.input.model_validate(body.arguments)
        except ValidationError as error:
            raise HTTPException(422, error.errors(
                include_url=False, include_context=False, include_input=False,
            )) from error
        started = time.monotonic()
        operation = asyncio.to_thread(_call, studio, project_id, arguments, drafts, runs, comfy)
        try:
            result = await operation if tool.mutates else await asyncio.wait_for(operation, CALL_TIMEOUT)
        except TimeoutError as error:
            raise HTTPException(504, "Studio read exceeded its deadline.") from error
        return {
            "tool": body.name,
            "receipt": {
                "request_id": uuid.uuid4().hex,
                "project_id": project_id,
                "elapsed_ms": round((time.monotonic() - started) * 1000, 3),
            },
            "result": result.model_dump(),
        }

    @app.get("/api/studio/projects/{project_id}/event-stream")
    async def stream(
        project_id: str, request: Request,
        since_id: int | None = Query(default=None, ge=0, le=2**63 - 1),
    ) -> StreamingResponse:
        local_origin(request)
        await asyncio.to_thread(studio.get_project, project_id)
        last_id = request.headers.get("last-event-id")
        if last_id is not None:
            try:
                since_id = int(last_id)
            except ValueError as error:
                raise HTTPException(400, "Invalid project event cursor.") from error
            if not 0 <= since_id <= 2**63 - 1:
                raise HTTPException(400, "Invalid project event cursor.")
        return StreamingResponse(
            event_stream(studio, request, project_id, since_id),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
        )
