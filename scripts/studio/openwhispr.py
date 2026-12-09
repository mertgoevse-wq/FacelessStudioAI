"""OpenWhispr-compatible local dictation endpoint.

OpenWhispr's public API is a paid cloud service and its desktop app does not
expose a documented local HTTP API. This adapter therefore reports the desktop
install and uses the already-pinned faster-whisper runtime for local files.
No model is downloaded automatically: point ``FACELESS_WHISPER_MODEL`` at a
model directory (or leave it empty and use the status endpoint to see why
dictation is unavailable).
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Annotated, Any

from app_paths import data_root
from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from integrations.local_request import local_origin

API_BASE = "https://api.openwhispr.com/api/v1"


def _desktop_executable() -> str:
    candidates = [
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "OpenWhispr" / "OpenWhispr.exe",
        Path(os.environ.get("ProgramFiles", "")) / "OpenWhispr" / "OpenWhispr.exe",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    return ""


REQUIRED_MODEL_FILES = ("model.bin", "config.json", "tokenizer.json")


def _valid_model(path: Path) -> Path | None:
    path = path.expanduser()
    if not path.is_dir():
        return None
    return path if all((path / name).is_file() for name in REQUIRED_MODEL_FILES) else None


def model_path() -> Path | None:
    """Find a local faster-whisper model without downloading anything.

    ``FACELESS_WHISPER_MODEL`` wins. Otherwise the bundled ``models/whisper-*``
    folders are checked, so a model dropped next to the app enables dictation
    without an extra environment variable.
    """
    raw = os.environ.get("FACELESS_WHISPER_MODEL", "").strip()
    if raw:
        configured = _valid_model(Path(raw))
        if configured is not None:
            return configured
    from app_paths import resource_root

    models = resource_root() / "models"
    if not models.is_dir():
        return None
    for path in sorted(models.glob("whisper-*")):
        found = _valid_model(path)
        if found is not None:
            return found
    return None


def status() -> dict[str, Any]:
    desktop = _desktop_executable()
    try:
        import faster_whisper  # noqa: F401
        package = True
    except Exception:  # noqa: BLE001
        package = False
    model = model_path()
    available = bool(package and model)
    if available:
        reason = ""
    elif not package:
        reason = "faster-whisper is not installed."
    else:
        reason = "Set FACELESS_WHISPER_MODEL to a local faster-whisper model directory."
    return {
        "id": "openwhispr",
        "label": "OpenWhispr-compatible dictation",
        "available": available,
        "reason": reason,
        "desktop_installed": bool(desktop),
        "desktop_executable": desktop,
        "cloud_api": API_BASE,
        "cloud_configured": bool(os.environ.get("OPENWHISPR_API_KEY", "").strip()),
        "local_model": str(model) if model else "",
        "license": "OpenWhispr MIT; local whisper model licences vary",
    }


def transcribe(path: Path, *, language: str | None = None) -> dict[str, Any]:
    result = transcribe_timed(path, language=language)
    return {
        "text": " ".join(text for _, _, text in result["segments"]),
        "language": result["language"], "duration_s": result["duration_s"],
    }


def transcribe_timed(
    path: Path, *, language: str | None = None, word_timestamps: bool = False,
) -> dict[str, Any]:
    """Return timed speech segments from the existing local Whisper model."""
    model = model_path()
    if model is None:
        raise ValueError(status()["reason"])
    try:
        from faster_whisper import WhisperModel
    except Exception as error:
        raise ValueError("faster-whisper is not installed.") from error
    engine = WhisperModel(str(model), device="cpu", compute_type="int8")
    segments, info = engine.transcribe(
        str(path), language=language or None, vad_filter=True, word_timestamps=word_timestamps,
    )
    timed = list(segments)
    return {
        "segments": [(segment.start, segment.end, segment.text.strip()) for segment in timed],
        "words": [(word.start, word.end, word.word.strip()) for segment in timed for word in segment.words]
        if word_timestamps else [],
        "language": info.language, "duration_s": round(info.duration, 2),
    }


def _safe_media_path(raw: str) -> Path:
    path = Path(raw).expanduser().resolve()
    root = (data_root() / "media").resolve()
    if root not in path.parents:
        raise ValueError("Dictation files must live in the Studio media folder.")
    if not path.is_file():
        raise ValueError("The dictation file does not exist.")
    return path


def register_dictation_routes(app: FastAPI) -> None:
    @app.get("/api/studio/dictation/status")
    def dictation_status(request: Request) -> dict[str, Any]:
        local_origin(request)
        return {"engine": status()}

    @app.post("/api/studio/dictation/transcribe-upload")
    async def dictation_upload(
        request: Request, file: Annotated[UploadFile, File()],
    ) -> dict[str, Any]:
        local_origin(request)
        if not status()["available"]:
            raise HTTPException(status_code=409, detail=status()["reason"])
        payload = await file.read(25 * 1024 * 1024 + 1)
        if len(payload) > 25 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="Dictation audio must stay under 25 MB.")
        suffix = Path(file.filename or "dictation.webm").suffix or ".webm"
        media = data_root() / "media"
        media.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(
            dir=media, prefix="dictation_", suffix=suffix, delete=False,
        ) as handle:
            handle.write(payload)
            path = Path(handle.name)
        try:
            return {"dictation": transcribe(path)}
        except ValueError as error:
            raise HTTPException(status_code=409, detail=str(error)) from error
        finally:
            path.unlink(missing_ok=True)

    @app.post("/api/studio/dictation/transcribe")
    def dictation_transcribe(body: dict[str, Any], request: Request) -> dict[str, Any]:
        local_origin(request, json_post=True)
        if not status()["available"]:
            raise HTTPException(status_code=409, detail=status()["reason"])
        try:
            path = _safe_media_path(str(body.get("path", "")))
            return {"dictation": transcribe(path, language=body.get("language"))}
        except ValueError as error:
            raise HTTPException(status_code=409, detail=str(error)) from error
