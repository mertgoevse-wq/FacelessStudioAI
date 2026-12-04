"""Upstream-Integrationsrouten für das Studio.

Die Routen sind absichtlich auf bekannte Analyse-IDs beschränkt: Es werden
keine beliebigen Dateisystempfade aus dem Browser akzeptiert.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from integrations.capsule_upstream import list_capsules
from integrations.capsule_upstream import status as capsule_status
from integrations.rea_upstream import status as rea_status
from integrations.rea_upstream import validate_video_md
from integrations.video_md import export_video_md


def _safe_id(video_id: str) -> bool:
    return bool(video_id) and not video_id.startswith(".") and not any(
        marker in video_id for marker in ("/", "\\", "..")
    )


def register_upstream_routes(app: FastAPI, rea_dir: Path) -> None:
    @app.get("/api/upstream/status")
    def upstream_status() -> dict[str, Any]:
        return {
            "rea": rea_status(),
            "capsule": {**capsule_status(), "capsules": list_capsules()},
        }

    @app.post("/api/rea/{video_id}/video-md/export")
    def export_package(video_id: str):
        if not _safe_id(video_id):
            return JSONResponse({"error": "invalid video id"}, status_code=400)
        folder = rea_dir / video_id
        analysis = folder / "analysis.json"
        if not analysis.is_file():
            return JSONResponse({"error": "not found"}, status_code=404)
        try:
            result = export_video_md(analysis, folder / "videomd")
        except (OSError, ValueError) as exc:
            return JSONResponse({"error": str(exc)}, status_code=422)
        return {
            "package": f"{video_id}/videomd",
            "video_md_url": f"/rea-media/{video_id}/videomd/VIDEO.md",
            **result,
        }

    @app.get("/api/rea/{video_id}/video-md/validation")
    def validate_package(video_id: str):
        if not _safe_id(video_id):
            return JSONResponse({"error": "invalid video id"}, status_code=400)
        package = rea_dir / video_id / "videomd"
        if not (package / "VIDEO.md").is_file():
            return JSONResponse({"error": "VIDEO.md-Paket noch nicht exportiert"}, status_code=404)
        try:
            result = validate_video_md(package)
        except (OSError, RuntimeError, ValueError) as exc:
            return JSONResponse({"error": str(exc)}, status_code=422)
        return result

    @app.get("/api/upstream/videomd/read")
    def read_package(path: str):
        """Read a package only under the configured rea directory."""
        candidate = (rea_dir / path).resolve()
        try:
            candidate.relative_to(rea_dir.resolve())
        except ValueError:
            return JSONResponse({"error": "outside rea directory"}, status_code=400)
        if not (candidate / "VIDEO.md").is_file():
            return JSONResponse({"error": "not found"}, status_code=404)
        try:
            import videomd

            card, body = videomd.read_file(candidate / "VIDEO.md")
            timeline_path = candidate / "video" / "timeline.md"
            timeline = []
            if timeline_path.is_file():
                _fm, timeline_body = videomd.read_file(timeline_path)
                timeline = videomd.block(timeline_body, videomd.TIMELINE_BLOCK) or []
        except (OSError, ValueError) as exc:
            return JSONResponse({"error": str(exc)}, status_code=422)
        return {"card": card, "body": body, "timeline": timeline}

    @app.get("/api/rea/{video_id}/video-md/export.json")
    def export_summary(video_id: str):
        # Kept separate from the mutating POST so the browser can inspect an
        # existing export without recreating it.
        if not _safe_id(video_id):
            return JSONResponse({"error": "invalid video id"}, status_code=400)
        package = rea_dir / video_id / "videomd"
        if not (package / "VIDEO.md").is_file():
            return JSONResponse({"error": "not exported"}, status_code=404)
        card: dict[str, Any] = {}
        try:
            import videomd

            card, _ = videomd.read_file(package / "VIDEO.md")
        except ImportError:
            pass
        return {"package": f"{video_id}/videomd", "card": card}
