"""HTTP-Routen des Studios (Medien, Projekte, Timeline, Events, Renders)."""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any, Literal

from fastapi import FastAPI, Query, Request
from fastapi.responses import JSONResponse
from integrations.local_request import local_origin
from pydantic import BaseModel, Field
from storage.manager import GIB, StorageError, StorageInsufficient
from studio.service import StudioConflict, StudioNotFound, StudioService

MAX_UPLOAD_BYTES = 4 * 1024 * 1024 * 1024


class ProjectRequest(BaseModel):
    title: str = Field(default="Neues Projekt", max_length=120)
    width: int = Field(default=1920, ge=160, le=7680)
    height: int = Field(default=1080, ge=90, le=4320)
    fps: int = Field(default=30, ge=1, le=120)


class ProjectUpdate(BaseModel):
    title: str | None = Field(default=None, max_length=120)
    width: int | None = Field(default=None, ge=160, le=7680)
    height: int | None = Field(default=None, ge=90, le=4320)
    fps: int | None = Field(default=None, ge=1, le=120)


class TrackRequest(BaseModel):
    track_type: str = "video"
    name: str = "V1"


class ClipRequest(BaseModel):
    track_id: str
    asset_id: str = Field(min_length=1, max_length=160)
    start_frame: int = 0
    duration_frames: int = 120
    source_in_frame: int = 0
    gain_db: float = 0.0


class ClipUpdate(BaseModel):
    start_frame: int | None = None
    duration_frames: int | None = None
    source_in_frame: int | None = None
    gain_db: float | None = None


class SplitRequest(BaseModel):
    at_frame: int


class ReplaceVisualRequest(BaseModel):
    asset_id: str = Field(pattern=r"^asset_[0-9a-f]{12}$")
    revision: int = Field(ge=1)
    source_in_frame: int = Field(default=0, ge=0)


class HistoryRequest(BaseModel):
    direction: Literal["undo", "redo"]
    revision: int = Field(ge=1)


class TransitionRequest(BaseModel):
    from_clip: str
    to_clip: str
    transition_type: str = "dissolve"
    duration_frames: int = 12


class StorageUpdateRequest(BaseModel):
    root: str | None = None
    paths: dict[str, str] | None = None
    min_free_gb: float | None = Field(default=None, ge=0)
    cache_limit_gb: float | None = Field(default=None, gt=0)
    temp_max_age_hours: int | None = Field(default=None, ge=1)


class StorageCleanupRequest(BaseModel):
    categories: list[str] = Field(default_factory=lambda: ["previews", "temp"])
    max_age_hours: float | None = Field(default=None, ge=0)


class StoragePreflightRequest(BaseModel):
    required_bytes: int = Field(ge=0)
    reserve_bytes: int | None = Field(default=None, ge=0)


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

    @app.exception_handler(StorageInsufficient)
    async def _storage_insufficient(request: Request, exc: StorageInsufficient) -> JSONResponse:
        return JSONResponse(
            {
                "error": "insufficient_storage",
                "detail": str(exc),
                "storage": exc.report,
            },
            status_code=507,
        )

    @app.exception_handler(StorageError)
    async def _storage_invalid(request: Request, exc: StorageError) -> JSONResponse:
        return JSONResponse(
            {"error": "invalid_storage", "detail": str(exc)}, status_code=422
        )

    @app.get("/api/studio/storage")
    def storage() -> dict[str, Any]:
        return service.storage.summary()

    @app.patch("/api/studio/storage")
    def update_storage(body: StorageUpdateRequest) -> dict[str, Any]:
        result = service.storage.update(
            root=body.root,
            paths=body.paths,
            min_free_bytes=(
                round(body.min_free_gb * GIB)
                if body.min_free_gb is not None
                else None
            ),
            cache_limit_bytes=(
                round(body.cache_limit_gb * GIB)
                if body.cache_limit_gb is not None
                else None
            ),
            temp_max_age_hours=body.temp_max_age_hours,
        )
        if result["restart_required"]:
            service.require_storage_restart()
        return result

    @app.post("/api/studio/storage/cleanup")
    def cleanup_storage(body: StorageCleanupRequest) -> dict[str, Any]:
        return service.storage.cleanup(
            body.categories, max_age_hours=body.max_age_hours
        )

    @app.post("/api/studio/storage/preflight")
    def storage_preflight(body: StoragePreflightRequest) -> dict[str, Any]:
        return service.storage.preflight(
            body.required_bytes, reserve_bytes=body.reserve_bytes
        )

    @app.get("/api/studio/status")
    def status() -> dict[str, Any]:
        return service.status(provider_service, provider_runtime)

    # -- Medien -----------------------------------------------------------

    @app.get("/api/studio/assets")
    def list_assets() -> dict[str, Any]:
        items = service.list_assets()
        return {"count": len(items), "assets": items}

    @app.post("/api/studio/assets")
    async def upload_asset(
        request: Request, filename: str = Query(min_length=1, max_length=240)
    ) -> dict[str, Any]:
        if service.storage_restart_required:
            return JSONResponse(
                {
                    "error": "storage_restart_required",
                    "detail": "Speicherpfade wurden geändert. Server neu starten, "
                    "bevor Uploads laufen.",
                },
                status_code=409,
            )
        declared = request.headers.get("content-length")
        if declared is None:
            # Ohne Länge ist keine Vorabprüfung des Ziels möglich. Ein
            # ungebremster Chunked-Upload könnte die Platte füllen, bevor die
            # Größe bekannt ist.
            return JSONResponse(
                {
                    "error": "length_required",
                    "detail": "Uploads benötigen einen Content-Length-Header, "
                    "damit der Speicherplatz vor dem Streamen geprüft werden kann.",
                },
                status_code=411,
            )
        try:
            declared_bytes = int(declared)
        except ValueError:
            declared_bytes = 0
        if declared_bytes > MAX_UPLOAD_BYTES:
            return JSONResponse({"error": "file_too_large"}, status_code=413)
        if declared_bytes > 0:
            report = service.storage.preflight(declared_bytes, category="assets")
            if not report["ok"]:
                return JSONResponse(
                    {
                        "error": "insufficient_storage",
                        "detail": "Upload wegen zu wenig freiem Speicher abgelehnt: "
                        + report["message"],
                        "storage": report,
                    },
                    status_code=507,
                )
        suffix = Path(filename).suffix.lower()
        upload_path: Path | None = None
        try:
            # Der Temp-Upload liegt im Ziel-Dateisystem, damit der anschließende
            # Move ein Rename bleibt und nicht den doppelten Platz braucht.
            with tempfile.NamedTemporaryFile(
                prefix="fs_upload_", suffix=suffix, dir=service.media_dir, delete=False
            ) as handle:
                upload_path = Path(handle.name)
                written = 0
                async for chunk in request.stream():
                    if not chunk:
                        continue
                    written += len(chunk)
                    if written > MAX_UPLOAD_BYTES:
                        raise StudioConflict("Datei überschreitet das Upload-Limit von 4 GiB.")
                    if written > declared_bytes:
                        raise StudioConflict(
                            "Upload überschreitet die angekündigte Content-Length; "
                            "die Speicherprüfung wäre ungültig."
                        )
                    handle.write(chunk)
            asset = service.import_asset(upload_path, filename)
        except Exception:
            if upload_path is not None:
                upload_path.unlink(missing_ok=True)
            raise
        return {"asset": asset}

    @app.delete("/api/studio/assets/{asset_id}")
    def delete_asset(asset_id: str) -> dict[str, Any]:
        service.delete_asset(asset_id)
        return {"deleted": asset_id}

    # -- Projekte ---------------------------------------------------------

    @app.get("/api/studio/projects")
    def list_projects() -> dict[str, Any]:
        return {"projects": service.list_projects()}

    @app.post("/api/studio/projects")
    def create_project(body: ProjectRequest) -> dict[str, Any]:
        return {
            "project": service.create_project(
                body.title, width=body.width, height=body.height, fps=body.fps
            )
        }

    @app.get("/api/studio/projects/{project_id}")
    def get_project(project_id: str) -> dict[str, Any]:
        return {"project": service.get_project(project_id)}

    @app.patch("/api/studio/projects/{project_id}")
    def update_project(project_id: str, body: ProjectUpdate) -> dict[str, Any]:
        changes = {key: value for key, value in body.model_dump().items() if value is not None}
        return {"project": service.update_project(project_id, changes)}

    @app.get("/api/studio/projects/{project_id}/timeline")
    def timeline(project_id: str) -> dict[str, Any]:
        return service.timeline(project_id)

    @app.post("/api/studio/projects/{project_id}/timeline/history")
    def history(project_id: str, body: HistoryRequest) -> dict[str, int]:
        return service.restore_timeline(project_id, body.direction, body.revision)

    @app.post("/api/studio/projects/{project_id}/tracks")
    def add_track(project_id: str, body: TrackRequest) -> dict[str, Any]:
        return service.add_track(project_id, body.track_type, body.name)

    @app.post("/api/studio/projects/{project_id}/clips")
    def add_clip(project_id: str, body: ClipRequest) -> dict[str, Any]:
        return service.add_clip(
            project_id,
            body.track_id,
            body.asset_id,
            body.start_frame,
            body.duration_frames,
            source_in_frame=body.source_in_frame,
            gain_db=body.gain_db,
        )

    @app.patch("/api/studio/projects/{project_id}/clips/{clip_id}")
    def update_clip(project_id: str, clip_id: str, body: ClipUpdate) -> dict[str, Any]:
        changes = {key: value for key, value in body.model_dump().items() if value is not None}
        if not changes:
            return {"clip": None, "revision": service.timeline(project_id)["revision"]}
        return service.update_clip(project_id, clip_id, changes)

    @app.post("/api/studio/projects/{project_id}/clips/{clip_id}/split")
    def split_clip(project_id: str, clip_id: str, body: SplitRequest) -> dict[str, Any]:
        return service.split_clip(project_id, clip_id, body.at_frame)

    @app.post("/api/studio/projects/{project_id}/clips/{clip_id}/replace-media")
    def replace_media(project_id: str, clip_id: str, body: ReplaceVisualRequest, request: Request) -> dict[str, Any]:
        local_origin(request, json_post=True)
        return service.replace_visual(project_id, clip_id, body.asset_id, body.revision, body.source_in_frame)

    @app.delete("/api/studio/projects/{project_id}/clips/{clip_id}")
    def delete_clip(project_id: str, clip_id: str) -> dict[str, Any]:
        return service.delete_clip(project_id, clip_id)

    @app.post("/api/studio/projects/{project_id}/transitions")
    def add_transition(project_id: str, body: TransitionRequest) -> dict[str, Any]:
        return service.add_transition(
            project_id, body.from_clip, body.to_clip, body.transition_type, body.duration_frames
        )

    @app.delete("/api/studio/projects/{project_id}/transitions/{transition_id}")
    def delete_transition(project_id: str, transition_id: str) -> dict[str, Any]:
        return service.delete_transition(project_id, transition_id)

    @app.get("/api/studio/projects/{project_id}/events")
    def events(project_id: str, since_id: int = 0, recent: bool = False) -> dict[str, Any]:
        return {"events": service.events(project_id, since_id, recent=recent)}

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

    @app.get("/api/studio/render-previews")
    def render_previews() -> dict[str, Any]:
        return {"renders": service.recent_render_previews()}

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
