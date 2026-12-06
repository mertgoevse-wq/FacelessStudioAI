"""Run the pinned rea-video pipeline on an imported Studio video."""

from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import threading
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

from app_paths import is_frozen
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from integrations.local_request import local_origin
from integrations.rea_upstream import (
    PINNED_COMMIT,
    commit,
    upstream_root,
    validate_video_md,
)
from storage.manager import StorageInsufficient
from studio.service import StudioConflict, StudioService

ASSET_ID = re.compile(r"asset_[0-9a-f]{12}")
REPORT_FILE = re.compile(r"[a-zA-Z0-9_./-]+")
REPORT_HEADERS = {
    "Content-Security-Policy": "sandbox; default-src 'none'; img-src 'self' data:; style-src 'unsafe-inline'",
    "Referrer-Policy": "no-referrer",
    "X-Content-Type-Options": "nosniff",
}
CHILD = """
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from rea_video.pipeline import decompose
decompose(Path(sys.argv[2]), Path(sys.argv[3]), use_vlm=False, whole_vlm=False,
          ocr=False, asr=False, speakers=False, stems=False, memory=False,
          survey=False, moments=False, lang='en', workers=1)
"""


class ReferenceStudio:
    def __init__(self, studio: StudioService) -> None:
        self.studio = studio
        self.root = studio.storage.path("exports") / "reference-analyses"
        self.lock = threading.Lock()
        self.current: str | None = None
        self.failure: str | None = None

    @staticmethod
    def availability() -> dict:
        if is_frozen():
            return {"available": False, "reason": "Upstream-Analyse benötigt aktuell den Studio-Quellcheckout."}
        if commit() != PINNED_COMMIT or not (upstream_root() / "rea_video" / "pipeline.py").is_file():
            return {"available": False, "reason": "Gepinnten rea-video-Checkout initialisieren."}
        if not all(importlib.util.find_spec(name) for name in ("cv2", "PIL", "videomd")):
            return {"available": False, "reason": "requirements-rea.txt in der Studio-Umgebung installieren."}
        if not all(shutil.which(exe) for exe in ("ffmpeg", "ffprobe")):
            return {"available": False, "reason": "FFmpeg und FFprobe werden im PATH benötigt."}
        return {"available": True, "commit": PINNED_COMMIT}

    def folder(self, asset_id: str) -> Path:
        if not ASSET_ID.fullmatch(asset_id):
            raise HTTPException(404, "Referenz nicht gefunden.")
        return self.root / asset_id

    def status(self, asset_id: str) -> dict:
        folder = self.folder(asset_id)
        if (folder / "reference.json").is_file():
            return {"status": "ready", "reference": json.loads((folder / "reference.json").read_text(encoding="utf-8"))}
        with self.lock:
            if self.current == asset_id:
                return {"status": "failed" if self.failure else "running", "error": self.failure}
        return {"status": "missing"}

    def start(self, asset_id: str) -> dict:
        folder = self.folder(asset_id)
        asset = self.studio.get_asset(asset_id)
        if asset["kind"] != "video":
            raise StudioConflict("Eine REA-Referenz muss ein Video sein.")
        source = self.studio.asset_file(asset_id)
        if (folder / "reference.json").is_file():
            return self.status(asset_id)
        readiness = self.availability()
        if not readiness["available"]:
            raise HTTPException(503, readiness["reason"])
        self.studio._ensure_storage_ready()
        estimated_bytes = max(64 * 1024**2, int(asset["bytes"]) * 3)
        space = self.studio.storage.preflight(estimated_bytes, category="exports")
        if not space["ok"]:
            raise StorageInsufficient("Zu wenig Speicher für die REA-Analyse.", space)
        with self.lock:
            if (folder / "reference.json").is_file():
                return {"status": "ready"}
            if self.current is not None and self.failure is None:
                if self.current == asset_id:
                    return {"status": "running"}
                raise StudioConflict("Eine REA-Analyse läuft bereits.")
            self.current, self.failure = asset_id, None
        threading.Thread(
            target=self._run, args=(asset, source, folder), daemon=True, name="rea-reference",
        ).start()
        return {"status": "running"}

    def _run(self, asset: dict, source: Path, folder: Path) -> None:
        try:
            self.root.mkdir(parents=True, exist_ok=True)
            with TemporaryDirectory(prefix=".analysis-", dir=self.root) as scratch:
                work = Path(scratch)
                out = work / "output"
                keep = {"PATH", "PATHEXT", "SYSTEMROOT", "WINDIR", "COMSPEC"}
                env = {name: value for name, value in os.environ.items() if name.upper() in keep}
                env.update(HOME=scratch, USERPROFILE=scratch, TEMP=scratch, TMP=scratch, PYTHONUTF8="1")
                subprocess.run(
                    [sys.executable, "-c", CHILD, str(upstream_root()), str(source), str(out)],
                    cwd=work, env=env, timeout=600, check=True,
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                validation = validate_video_md(out)
                if not validation["ok"]:
                    raise ValueError("Invalid upstream VIDEO.md")
                data = json.loads((out / "breakdown.json").read_text(encoding="utf-8"))
                reference = {
                    "asset": asset,
                    "commit": PINNED_COMMIT,
                    "summary": data["summary"],
                    "shots": [
                        {key: shot[key] for key in ("id", "index", "start", "end", "duration", "base", "motion", "aspects", "assets")}
                        for shot in data["shots"]
                    ],
                    "audio": data["audio"],
                    "production_plan": data.get("production_plan"),
                    "validation": {"ok": True, "validator": validation["validator"]},
                }
                with ZipFile(out / "reference.zip", "w", ZIP_DEFLATED) as package:
                    data["source"]["path"] = data["source"]["filename"]
                    package.writestr("breakdown.json", json.dumps(data, ensure_ascii=False))
                    scenes_path = out / "frames" / "scenes.json"
                    if scenes_path.is_file():
                        scenes = json.loads(scenes_path.read_text(encoding="utf-8"))
                        scenes["video"] = data["source"]["filename"]
                        scenes_path.write_text(json.dumps(scenes, ensure_ascii=False), encoding="utf-8")
                    for filename in ("VIDEO.md", "storyboard.jpg", "audio.png"):
                        if (out / filename).is_file():
                            package.write(out / filename, filename)
                    for directory in ("video", "shots", "frames", "packaging", "sfx"):
                        for artifact in sorted((out / directory).rglob("*")):
                            if artifact.is_file():
                                package.write(artifact, artifact.relative_to(out).as_posix())
                (out / "reference.json").write_text(json.dumps(reference, ensure_ascii=False), encoding="utf-8")
                out.rename(folder)
        except subprocess.TimeoutExpired:
            with self.lock:
                self.failure = "Die lokale REA-Analyse hat das Zeitlimit erreicht."
        except (OSError, ValueError, RuntimeError, KeyError, subprocess.SubprocessError):
            with self.lock:
                self.failure = "rea-video konnte kein gültiges Referenzpaket erstellen."
        else:
            with self.lock:
                self.current = None


def register_reference_routes(app: FastAPI, references: ReferenceStudio) -> None:
    @app.get("/api/rea/reference-engine")
    def availability(request: Request) -> dict:
        local_origin(request)
        return references.availability()

    @app.get("/api/rea/references/{asset_id}")
    def status(asset_id: str, request: Request) -> dict:
        local_origin(request)
        return references.status(asset_id)

    @app.post("/api/rea/references/{asset_id}", status_code=202)
    def start(asset_id: str, request: Request) -> dict:
        local_origin(request, json_post=True)
        return references.start(asset_id)

    @app.get("/api/rea/references/{asset_id}/files/{filename:path}")
    def file(asset_id: str, filename: str, request: Request) -> FileResponse:
        local_origin(request)
        folder = references.folder(asset_id).resolve()
        path = (folder / filename).resolve()
        if (
            not REPORT_FILE.fullmatch(filename) or not path.is_relative_to(folder)
            or not (folder / "reference.json").is_file() or not path.is_file()
            or (filename not in {"report.html", "reference.zip"} and path.suffix not in {".jpg", ".jpeg", ".png", ".md"})
        ):
            raise HTTPException(404, "Datei nicht gefunden.")
        name = f"{asset_id}-VIDEO-md.zip" if filename == "reference.zip" else None
        return FileResponse(path, headers=REPORT_HEADERS, filename=name)
