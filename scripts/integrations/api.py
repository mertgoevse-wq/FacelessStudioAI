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
from integrations.rea_upstream import read_video_md, validate_video_md
from integrations.rea_upstream import status as rea_status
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

    @app.get("/api/upstream/videomd/read")
    def read_package(video_id: str):
        if not _safe_id(video_id):
            return JSONResponse({"error": "invalid video id"}, status_code=400)
        package = rea_dir / video_id / "videomd"
        if not (package / "VIDEO.md").is_file():
            return JSONResponse({"error": "not exported"}, status_code=404)
        try:
            return read_video_md(package)
        except (OSError, RuntimeError, ValueError) as exc:
            return JSONResponse({"error": str(exc)}, status_code=422)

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


