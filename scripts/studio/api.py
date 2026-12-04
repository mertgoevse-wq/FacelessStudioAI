"""HTTP-Routen des Studios (Projekte, Timeline, Events, Renders)."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from studio.service import StudioConflict, StudioNotFound, StudioService


class ProjectRequest(BaseModel):
    title: str = Field(default="Neues Projekt", max_length=120)


class TrackRequest(BaseModel):
    track_type: str = "video"
    name: str = "V1"


class ClipRequest(BaseModel):
    track_id: str
    asset_id: str = Field(min_length=1, max_length=160)
    start_frame: int = 0
    duration_frames: int = 120


class ClipUpdate(BaseModel):
    asset_id: str | None = Field(default=None, min_length=1, max_length=160)
    start_frame: int | None = None
    duration_frames: int | None = None
    gain_db: float | None = None


class SplitRequest(BaseModel):
    at_frame: int


class TransitionRequest(BaseModel):
    from_clip: str
    to_clip: str
    transition_type: str = "dissolve"
    duration_frames: int = 12


def register_studio_routes(
    app: FastAPI,
    service: StudioService,
    provider_service: Any | None = None,
    provider_runtime: Any | None = None,
) -> None:
    @app.exception_handler(StudioNotFound)
    async def _not_found(request: Request, exc: StudioNotFound) -> JSONResponse:
        return JSONResponse({"error": "not_found", "id": str(exc)}, status_code=404)

    @app.exception_handler(StudioConflict)
    async def _conflict(request: Request, exc: StudioConflict) -> JSONResponse:
        return JSONResponse({"error": "conflict", "detail": str(exc)}, status_code=409)

    @app.get("/api/studio/status")
    def status() -> dict[str, Any]:
        return service.status(provider_service, provider_runtime)

    @app.get("/api/studio/projects")
    def list_projects() -> dict[str, Any]:
        return {"projects": service.list_projects()}

    @app.post("/api/studio/projects")
    def create_project(body: ProjectRequest) -> dict[str, Any]:
        return {"project": service.create_project(body.title)}

    @app.get("/api/studio/projects/{project_id}")
    def get_project(project_id: str) -> dict[str, Any]:
        return {"project": service.get_project(project_id)}

    @app.get("/api/studio/projects/{project_id}/timeline")
    def timeline(project_id: str) -> dict[str, Any]:
        return service.timeline(project_id)

    @app.post("/api/studio/projects/{project_id}/tracks")
    def add_track(project_id: str, body: TrackRequest) -> dict[str, Any]:
        return service.add_track(project_id, body.track_type, body.name)

    @app.post("/api/studio/projects/{project_id}/clips")
    def add_clip(project_id: str, body: ClipRequest) -> dict[str, Any]:
        return service.add_clip(
            project_id, body.track_id, body.asset_id, body.start_frame, body.duration_frames
        )

    @app.patch("/api/studio/projects/{project_id}/clips/{clip_id}")
    def update_clip(project_id: str, clip_id: str, body: ClipUpdate) -> dict[str, Any]:
        changes = {key: value for key, value in body.model_dump().items() if value is not None}
        if not changes:
            return {"clip": service.timeline(project_id)["clips"], "revision": 0}
        return service.update_clip(project_id, clip_id, changes)

    @app.post("/api/studio/projects/{project_id}/clips/{clip_id}/split")
    def split_clip(project_id: str, clip_id: str, body: SplitRequest) -> dict[str, Any]:
        return service.split_clip(project_id, clip_id, body.at_frame)

    @app.delete("/api/studio/projects/{project_id}/clips/{clip_id}")
    def delete_clip(project_id: str, clip_id: str) -> dict[str, Any]:
        return service.delete_clip(project_id, clip_id)

    @app.post("/api/studio/projects/{project_id}/transitions")
    def add_transition(project_id: str, body: TransitionRequest) -> dict[str, Any]:
        return service.add_transition(
            project_id, body.from_clip, body.to_clip, body.transition_type, body.duration_frames
        )

    @app.get("/api/studio/projects/{project_id}/events")
    def events(project_id: str, since_id: int = 0) -> dict[str, Any]:
        return {"events": service.events(project_id, since_id)}

    @app.get("/api/studio/projects/{project_id}/revisions")
    def revisions(project_id: str) -> dict[str, Any]:
        return {"revisions": service.revisions(project_id)}

    @app.post("/api/studio/projects/{project_id}/render")
    def start_render(project_id: str) -> dict[str, Any]:
        return {"render": service.start_render(project_id)}

    @app.get("/api/studio/projects/{project_id}/renders/latest")
    def latest_render(project_id: str) -> dict[str, Any]:
        render = service.latest_render(project_id)
        return {"render": render}

    @app.get("/api/studio/renders/{render_id}")
    def get_render(render_id: str) -> dict[str, Any]:
        return {"render": service.get_render(render_id)}

    @app.get("/api/studio/projects/{project_id}/manifest")
    def manifest(project_id: str) -> dict[str, Any]:
        return service.manifest(project_id)

    @app.get("/api/studio/productions")
    def productions() -> dict[str, Any]:
        items = service.productions()
        return {
            "count": len(items),
            "available_count": sum(1 for item in items if item.get("available")),
            "productions": items,
        }
