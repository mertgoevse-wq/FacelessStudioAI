"""Local-only ComfyUI image generation through its HTTP API.

The Studio talks only to a loopback ComfyUI server (``127.0.0.1:8188`` by
default). It lists installed checkpoints and submits one fixed graph made from
ComfyUI's built-in nodes. No custom node, API node or client-supplied workflow
is accepted, so this integration cannot be used to reach paid services through
a paired local server.

Generation runs in a background thread and is polled through the job routes, so
the Crew panel and local agents can follow a slow CPU render without holding an
HTTP connection open. A blocking route remains for simple clients.
"""

from __future__ import annotations

import io
import json
import os
import re
import subprocess
import tempfile
import threading
import time
import uuid
from collections.abc import Callable
from contextlib import closing, suppress
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import httpx
from fastapi import FastAPI, Request
from integrations.local_request import local_origin
from PIL import Image
from pydantic import BaseModel, ConfigDict, Field
from studio.service import StudioConflict, StudioNotFound, StudioService, _now
from studio.storyboard import _animate_still, _preview_size, storyboard_shots

DEFAULT_BASE = "http://127.0.0.1:8188"
MAX_PROMPT_CHARS = 2000
MAX_IMAGE_BYTES = 25 * 1024 * 1024
MAX_STEPS = 60
MAX_ACTIVE_JOBS = 4
#: Largest project edge Studio accepts; generation clamps below this.
PROJECT_MAX_EDGE = 7680
GENERATION_MAX_EDGE = 768
CHECKPOINT_ERROR = "Select an installed ComfyUI checkpoint."
NEGATIVE_PROMPT = "blurry, distorted, watermark, text, logo, extra limbs, deformed"
IMAGE_SUFFIXES = {".png": ".png", ".jpg": ".jpg", ".jpeg": ".jpg", ".webp": ".webp"}
LOOPBACK_HOSTS = {"127.0.0.1", "localhost"}
JOB_KEEP = 60


class ImageRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    prompt: str = Field(min_length=5, max_length=MAX_PROMPT_CHARS)
    checkpoint: str = Field(min_length=1, max_length=255)
    width: int = Field(default=512, ge=64, le=PROJECT_MAX_EDGE)
    height: int = Field(default=512, ge=64, le=PROJECT_MAX_EDGE)
    steps: int = Field(default=20, ge=1, le=MAX_STEPS)
    seed: int | None = Field(default=None, ge=0, le=2**32 - 1)


def _now_monotonic() -> float:
    return time.monotonic()


def base_url(value: str | None = None) -> str:
    """Return a canonical loopback ComfyUI origin or reject anything else."""
    raw = (value or os.environ.get("FACELESS_COMFY_URL") or DEFAULT_BASE).strip()
    parts = urlsplit(raw)
    try:
        port = parts.port or 8188
    except ValueError as error:
        raise StudioConflict("ComfyUI must be a loopback HTTP URL such as http://127.0.0.1:8188.") from error
    if (
        parts.scheme != "http" or parts.hostname not in LOOPBACK_HOSTS or parts.username
        or parts.password or parts.path not in ("", "/") or parts.query or parts.fragment
    ):
        raise StudioConflict("ComfyUI must be a loopback HTTP URL such as http://127.0.0.1:8188.")
    return f"http://127.0.0.1:{port}"


def _valid_checkpoint(name: str) -> bool:
    if not name or len(name) > 255 or name.startswith(("/", "\\")) or ".." in name.replace("\\", "/").split("/"):
        return False
    return not any(ord(character) < 32 for character in name)


def canvas_size(width: int, height: int, longest: int = GENERATION_MAX_EDGE) -> tuple[int, int]:
    """Fit a project canvas into a CPU-friendly, latent-compatible size.

    Never upscales, keeps both edges on the 8-pixel latent grid, caps the
    longest edge at ``longest`` and floors the short edge at 64. A canvas
    narrower than 1:12 is therefore widened to the minimum edge.
    """
    if min(width, height) < 1:
        raise StudioConflict("The project canvas is invalid.")
    scale = min(1.0, longest / max(width, height))
    fit = [max(64, round(value * scale / 8) * 8) for value in (width, height)]
    return fit[0], fit[1]


def workflow(
    prompt: str, checkpoint: str, seed: int, *,
    width: int = 512, height: int = 512, steps: int = 20,
) -> dict[str, Any]:
    """Build the one supported graph from ComfyUI's built-in nodes only."""
    return {
        "4": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": checkpoint}},
        "5": {"class_type": "EmptyLatentImage", "inputs": {"width": width, "height": height, "batch_size": 1}},
        "6": {"class_type": "CLIPTextEncode", "inputs": {"text": prompt, "clip": ["4", 1]}},
        "7": {"class_type": "CLIPTextEncode", "inputs": {"text": NEGATIVE_PROMPT, "clip": ["4", 1]}},
        "3": {"class_type": "KSampler", "inputs": {
            "seed": seed, "steps": steps, "cfg": 7.0, "sampler_name": "euler",
            "scheduler": "normal", "denoise": 1.0, "model": ["4", 0],
            "positive": ["6", 0], "negative": ["7", 0], "latent_image": ["5", 0],
        }},
        "8": {"class_type": "VAEDecode", "inputs": {"samples": ["3", 0], "vae": ["4", 2]}},
        "9": {"class_type": "SaveImage", "inputs": {"filename_prefix": "FacelessStudio", "images": ["8", 0]}},
    }


def _desktop_path() -> Path | None:
    candidates = []
    for variable, tail in (
        ("ProgramFiles", ("Comfy Desktop", "Comfy Desktop.exe")),
        ("ProgramFiles(x86)", ("Comfy Desktop", "Comfy Desktop.exe")),
        ("LOCALAPPDATA", ("Programs", "Comfy Desktop", "Comfy Desktop.exe")),
    ):
        if root := os.environ.get(variable):
            candidates.append(Path(root).joinpath(*tail))
    return next((path for path in candidates if path.is_file()), None)


def _desktop_bases() -> list[Path]:
    """Read the base paths the installed Comfy Desktop has recorded."""
    bases: list[Path] = []
    appdata = os.environ.get("APPDATA")
    if not appdata:
        return bases
    roots = [Path(appdata) / "comfyui-desktop-2", Path(appdata) / "Comfy Desktop"]
    with suppress(OSError):
        roots.extend(
            path for path in Path(appdata).iterdir()
            if path.is_dir() and "comfy" in path.name.lower()
        )
    for root in dict.fromkeys(roots):
        for name in ("installations.json", "config.json"):
            config = root / name
            if not config.is_file():
                continue
            try:
                data = json.loads(config.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue

            def walk(node: Any) -> None:
                if isinstance(node, dict):
                    for key, value in node.items():
                        if isinstance(value, str) and key.lower() in {
                            "basepath", "installpath", "comfyuipath", "installlocation",
                        }:
                            path = Path(value)
                            if path.is_dir():
                                bases.append(path)
                        else:
                            walk(value)
                elif isinstance(node, list):
                    for item in node:
                        walk(item)

            walk(data)
    return bases


def _models_dir() -> Path | None:
    configured = os.environ.get("FACELESS_COMFY_MODELS")
    candidates: list[Path] = [Path(configured)] if configured else []
    for base in _desktop_bases():
        candidates.extend((base / "models" / "checkpoints", base / "ComfyUI" / "models" / "checkpoints"))
    home = Path(os.environ.get("USERPROFILE") or Path.home())
    candidates.extend((
        home / "Documents" / "ComfyUI" / "models" / "checkpoints",
        home / "ComfyUI" / "models" / "checkpoints",
    ))
    return next((path for path in candidates if path.is_dir()), candidates[0] if configured else None)


def _local_models(directory: Path | None) -> list[str]:
    if directory is None or not directory.is_dir():
        return []
    with suppress(OSError):
        return sorted(
            path.name for path in directory.iterdir()
            if path.is_file() and path.suffix.lower() in {".safetensors", ".ckpt", ".pt"}
        )[:50]
    return []


def _checkpoints(client: httpx.Client) -> list[str]:
    try:
        data = client.get("/object_info/CheckpointLoaderSimple").raise_for_status().json()
        choices = data["CheckpointLoaderSimple"]["input"]["required"]["ckpt_name"][0]
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as error:
        raise StudioConflict("ComfyUI is unavailable or cannot list checkpoints.") from error
    if not isinstance(choices, list) or not all(isinstance(item, str) for item in choices):
        raise StudioConflict("ComfyUI returned an invalid checkpoint list.")
    return [item for item in choices if _valid_checkpoint(item)]


@dataclass
class ComfyJob:
    id: str
    prompt: str
    checkpoint: str
    width: int
    height: int
    steps: int
    seed: int
    label: str
    project_id: str | None
    created_at: str = field(default_factory=_now)
    phase: str = "queued"
    stage: str = "queued"
    prompt_id: str | None = None
    asset: dict[str, Any] | None = None
    error: str | None = None
    started_at: str | None = None
    finished_at: str | None = None
    elapsed_s: float | None = None

    def public(self) -> dict[str, Any]:
        return {
            "id": self.id, "label": self.label, "phase": self.phase, "stage": self.stage,
            "checkpoint": self.checkpoint, "width": self.width, "height": self.height,
            "steps": self.steps, "seed": self.seed, "prompt_id": self.prompt_id,
            "asset": self.asset, "error": self.error, "created_at": self.created_at,
            "started_at": self.started_at, "finished_at": self.finished_at,
            "elapsed_s": self.elapsed_s, "project_id": self.project_id,
        }


class ComfyService:
    """One loopback ComfyUI client shared by the routes, agents and production."""

    def __init__(
        self, studio: StudioService, *, base: str | None = None,
        transport: httpx.BaseTransport | None = None, sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.studio = studio
        self.base = base_url(base)
        self.transport = transport
        self._sleep = sleep
        self._jobs: dict[str, ComfyJob] = {}
        self._storyboards: set[str] = set()
        self._lock = threading.Lock()

    # -- HTTP -------------------------------------------------------------

    def _client(self, timeout: float = 5) -> httpx.Client:
        options: dict[str, Any] = {
            "base_url": self.base, "timeout": timeout,
            "trust_env": False, "follow_redirects": False,
        }
        if self.transport is not None:
            options["transport"] = self.transport
        return httpx.Client(**options)

    def _checkpoints(self, client: httpx.Client) -> list[str]:
        return _checkpoints(client)

    # -- Status -----------------------------------------------------------

    def status(self) -> dict[str, Any]:
        desktop = _desktop_path()
        models_dir = _models_dir()
        report: dict[str, Any] = {
            "base": self.base,
            "reachable": False,
            "version": None,
            "device": None,
            "checkpoints": [],
            "queue": {"running": 0, "pending": 0},
            "desktop_installed": desktop is not None,
            "desktop_launch": desktop is not None and self.base == DEFAULT_BASE,
            "desktop_path": str(desktop) if desktop else None,
            "models_dir": str(models_dir) if models_dir else None,
            "local_models": _local_models(models_dir),
            "hint": "",
        }
        try:
            with self._client(2) as client:
                stats = client.get("/system_stats").raise_for_status().json()
                system = stats.get("system") if isinstance(stats, dict) else None
                devices = stats.get("devices") if isinstance(stats, dict) else None
                if isinstance(system, dict):
                    report["version"] = system.get("comfyui_version") or system.get("python_version")
                if isinstance(devices, list) and devices and isinstance(devices[0], dict):
                    report["device"] = devices[0].get("name")
                report["reachable"] = True
                try:
                    report["checkpoints"] = self._checkpoints(client)
                except StudioConflict:
                    report["checkpoints"] = []
                try:
                    queue = client.get("/queue").raise_for_status().json()
                    if isinstance(queue, dict):
                        report["queue"] = {
                            "running": len(queue.get("queue_running") or []),
                            "pending": len(queue.get("queue_pending") or []),
                        }
                except (httpx.HTTPError, ValueError):
                    pass
        except (httpx.HTTPError, ValueError):
            report["reachable"] = False
        if report["reachable"]:
            if report["checkpoints"]:
                report["hint"] = (
                    f"ComfyUI is ready on {self.base} with "
                    f"{len(report['checkpoints'])} checkpoint(s)."
                )
            else:
                report["hint"] = (
                    "ComfyUI is running but reports no checkpoint. Put a compatible "
                    ".safetensors model into its checkpoints folder and check again."
                )
        elif desktop is not None and self.base == DEFAULT_BASE:
            report["hint"] = (
                "ComfyUI Desktop is installed but its server is not reachable. "
                "Start Comfy Desktop and wait until its local server reports ready."
            )
        else:
            report["hint"] = (
                f"ComfyUI is not reachable on {self.base}. Start a ComfyUI server on "
                "that loopback address, then check again."
            )
        return report

    def require_ready(self, checkpoint: str | None) -> dict[str, Any]:
        """Fail fast before a long automatic production is queued."""
        report = self.status()
        if not report["reachable"]:
            raise StudioConflict(report["hint"] or "ComfyUI is not reachable.")
        if not checkpoint or checkpoint not in report["checkpoints"]:
            raise StudioConflict(CHECKPOINT_ERROR)
        return report

    def launch(self) -> dict[str, Any]:
        """Start the installed Comfy Desktop after an explicit user action."""
        report = self.status()
        if report["reachable"]:
            return {**report, "launched": False, "already_running": True}
        if self.base != DEFAULT_BASE:
            raise StudioConflict(
                "Comfy Desktop starts its own server, but this Studio expects "
                f"{self.base}. Start a ComfyUI server on that address or set "
                "FACELESS_COMFY_URL=http://127.0.0.1:8188."
            )
        executable = _desktop_path()
        if executable is None:
            raise StudioConflict(
                "ComfyUI Desktop is not installed. Start any local ComfyUI server on "
                f"{self.base} instead."
            )
        flags = 0
        for name in ("DETACHED_PROCESS", "CREATE_NEW_PROCESS_GROUP"):
            flags |= getattr(subprocess, name, 0)
        try:
            subprocess.Popen(
                [str(executable)], cwd=str(executable.parent),
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                creationflags=flags,
            )
        except OSError as error:
            raise StudioConflict(f"ComfyUI Desktop could not be started ({type(error).__name__}).") from error
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            current = self.status()
            if current["reachable"]:
                return {**current, "launched": True, "already_running": False}
            self._sleep(1)
        raise StudioConflict(
            "ComfyUI Desktop was started but its local server did not answer within 20 seconds. "
            "Finish its setup window, then check again."
        )

    # -- Generation -------------------------------------------------------

    def _queue_stage(self, client: httpx.Client, prompt_id: str) -> str:
        try:
            queue = client.get("/queue").raise_for_status().json()
        except (httpx.HTTPError, ValueError):
            return "running"
        running = queue.get("queue_running") or []
        pending = queue.get("queue_pending") or []
        if any(isinstance(item, list) and len(item) > 1 and item[1] == prompt_id for item in running):
            return "running"
        if any(isinstance(item, list) and len(item) > 1 and item[1] == prompt_id for item in pending):
            return "queued"
        return "running"

    def _download(self, client: httpx.Client, image: dict[str, Any]) -> tuple[bytes, str]:
        if image.get("type") != "output" or not isinstance(image.get("filename"), str):
            raise StudioConflict("ComfyUI returned an invalid image reference.")
        with client.stream(
            "GET", "/view",
            params={
                "filename": image["filename"],
                "subfolder": image.get("subfolder", ""),
                "type": "output",
            },
        ) as response:
            response.raise_for_status()
            chunks: list[bytes] = []
            total = 0
            for chunk in response.iter_bytes():
                total += len(chunk)
                if total > MAX_IMAGE_BYTES:
                    raise StudioConflict("ComfyUI image exceeds 25 MB.")
                chunks.append(chunk)
        data = b"".join(chunks)
        try:
            probe = Image.open(io.BytesIO(data))
            probe.verify()
            suffix = IMAGE_SUFFIXES.get(f".{str(probe.format or '').lower()}")
        except Exception as error:
            raise StudioConflict("ComfyUI returned a file that is not a readable image.") from error
        if suffix is None:
            raise StudioConflict("ComfyUI returned an unsupported image format.")
        return data, suffix

    def _run(
        self, request: ImageRequest, *, label: str, project_id: str | None,
        stage: Callable[[str], None], timeout: float,
    ) -> dict[str, Any]:
        prompt = request.prompt.strip()
        if len(prompt) < 5:
            raise StudioConflict("Enter an image prompt before generating.")
        if not _valid_checkpoint(request.checkpoint):
            raise StudioConflict(CHECKPOINT_ERROR)
        width, height = canvas_size(request.width, request.height)
        seed = request.seed if request.seed is not None else uuid.uuid4().int % (2**32)
        started = _now_monotonic()
        prompt_id: str | None = None
        with self._client(30) as client:
            checkpoints = self._checkpoints(client)
            if request.checkpoint not in checkpoints:
                raise StudioConflict(CHECKPOINT_ERROR)
            try:
                queued = client.post("/prompt", json={
                    "prompt": workflow(
                        prompt, request.checkpoint, seed,
                        width=width, height=height, steps=request.steps,
                    ),
                    "client_id": uuid.uuid4().hex,
                }).raise_for_status().json()
                prompt_id = queued["prompt_id"]
                uuid.UUID(prompt_id)
            except (httpx.HTTPError, KeyError, TypeError, ValueError) as error:
                raise StudioConflict(
                    "ComfyUI rejected the image request. Check its local console and the selected checkpoint."
                ) from error
            if project_id:
                self._event(project_id, "comfy_stage", f"ComfyUI queued {label} ({prompt_id[:8]}).")
            deadline = started + timeout
            last_stage = ""
            while _now_monotonic() < deadline:
                try:
                    history = client.get("/history/" + prompt_id).raise_for_status().json().get(prompt_id)
                except (httpx.HTTPError, ValueError) as error:
                    raise StudioConflict("ComfyUI stopped answering while generating.") from error
                if history:
                    status = history.get("status") or {}
                    if status.get("status_str") == "error":
                        raise StudioConflict(
                            "ComfyUI reported a generation error. Check its local console "
                            "(usually a missing model or unsupported size)."
                        )
                    images = (history.get("outputs") or {}).get("9", {}).get("images", [])
                    if images:
                        data, suffix = self._download(client, images[0])
                        stamp = _now()[11:19].replace(":", "")
                        safe_label = "".join(
                            character for character in label if character.isalnum() or character in " -_"
                        ).strip() or "image"
                        with tempfile.NamedTemporaryFile(
                            suffix=suffix, dir=self.studio.media_dir, delete=False,
                        ) as handle:
                            path = Path(handle.name)
                            handle.write(data)
                        try:
                            asset = self.studio.import_asset(
                                path, f"ComfyUI {safe_label} {stamp}{suffix}",
                            )
                        finally:
                            path.unlink(missing_ok=True)
                        elapsed = round(_now_monotonic() - started, 2)
                        return {
                            "asset": asset, "prompt_id": prompt_id, "checkpoint": request.checkpoint,
                            "width": width, "height": height, "steps": request.steps,
                            "seed": seed, "elapsed_s": elapsed, "label": label,
                        }
                    if status.get("completed"):
                        raise StudioConflict("ComfyUI finished without producing an image.")
                else:
                    current = self._queue_stage(client, prompt_id)
                    if current != last_stage:
                        last_stage = current
                        stage(current)
                self._sleep(1)
        raise StudioConflict(
            "ComfyUI timed out. Its queued job may still be running; check the ComfyUI window."
        )

    def generate(
        self, *, prompt: str, checkpoint: str, width: int = 512, height: int = 512,
        steps: int = 20, seed: int | None = None, label: str = "image",
        project_id: str | None = None, timeout: float = 900,
        stage: Callable[[str], None] | None = None,
    ) -> dict[str, Any]:
        request = ImageRequest(
            prompt=prompt, checkpoint=checkpoint, width=width, height=height,
            steps=steps, seed=seed,
        )
        result = self._run(
            request, label=label, project_id=project_id,
            stage=stage or (lambda _stage: None), timeout=timeout,
        )
        if project_id:
            self._event(
                project_id, "comfy_image",
                f"ComfyUI image imported: {result['asset']['name']} ({result['elapsed_s']:.1f} s).",
            )
        return result

    # -- Jobs -------------------------------------------------------------

    def submit(
        self, *, prompt: str, checkpoint: str, width: int = 512, height: int = 512,
        steps: int = 20, seed: int | None = None, label: str = "image",
        project_id: str | None = None,
    ) -> dict[str, Any]:
        request = ImageRequest(
            prompt=prompt, checkpoint=checkpoint, width=width, height=height,
            steps=steps, seed=seed,
        )
        seed_value = seed if seed is not None else uuid.uuid4().int % (2**32)
        actual_width, actual_height = canvas_size(request.width, request.height)
        job = ComfyJob(
            id=uuid.uuid4().hex, prompt=request.prompt.strip(), checkpoint=request.checkpoint,
            width=actual_width, height=actual_height, steps=request.steps, seed=seed_value,
            label=label, project_id=project_id,
        )
        with self._lock:
            active = sum(1 for item in self._jobs.values() if item.phase in {"queued", "running"})
            if active >= MAX_ACTIVE_JOBS:
                raise StudioConflict(
                    f"ComfyUI already has {MAX_ACTIVE_JOBS} active Studio jobs. "
                    "Wait for one to finish, then try again."
                )
            self._prune()
            self._jobs[job.id] = job
        threading.Thread(
            target=self._work, args=(job,), name=f"comfy-{job.id[:8]}", daemon=True,
        ).start()
        return job.public()

    def _work(self, job: ComfyJob) -> None:
        job.phase = "running"
        job.started_at = _now()
        started = _now_monotonic()
        if job.project_id:
            self._event(job.project_id, "comfy_stage", f"ComfyUI started {job.label}.")
        try:
            request = ImageRequest(
                prompt=job.prompt, checkpoint=job.checkpoint, width=job.width,
                height=job.height, steps=job.steps, seed=job.seed,
            )
            result = self._run(
                request, label=job.label, project_id=job.project_id,
                stage=lambda stage: setattr(job, "stage", stage), timeout=900,
            )
            job.asset = result["asset"]
            job.prompt_id = result["prompt_id"]
            job.width = result["width"]
            job.height = result["height"]
            job.finished_at = _now()
            job.elapsed_s = round(_now_monotonic() - started, 2)
            job.stage = "done"
            job.phase = "done"
            if job.project_id:
                self._event(
                    job.project_id, "comfy_image",
                    f"ComfyUI image imported: {result['asset']['name']} ({result['elapsed_s']:.1f} s).",
                )
        except StudioConflict as error:
            job.error = str(error)
            job.finished_at = _now()
            job.elapsed_s = round(_now_monotonic() - started, 2)
            job.stage = "failed"
            job.phase = "failed"
            if job.project_id:
                self._event(job.project_id, "comfy_failed", f"ComfyUI {job.label} failed: {job.error}")
        except Exception as error:  # noqa: BLE001 - a background job must reach a terminal state
            job.error = f"ComfyUI generation stopped after an internal error ({type(error).__name__})."
            job.finished_at = _now()
            job.elapsed_s = round(_now_monotonic() - started, 2)
            job.stage = "failed"
            job.phase = "failed"
            if job.project_id:
                self._event(job.project_id, "comfy_failed", f"ComfyUI {job.label} failed.")

    def _prune(self) -> None:
        """Keep only the most recent finished jobs; active jobs are counted separately."""
        finished = sorted(
            (job for job in self._jobs.values() if job.phase in {"done", "failed", "cancelled"}),
            key=lambda item: item.created_at,
        )
        for job in finished[:max(0, len(finished) - JOB_KEEP)]:
            self._jobs.pop(job.id, None)

    def job(self, job_id: str) -> dict[str, Any]:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                raise StudioNotFound(job_id)
            return job.public()

    def jobs(self, project_id: str | None = None) -> list[dict[str, Any]]:
        with self._lock:
            values = [
                job.public() for job in self._jobs.values()
                if project_id is None or job.project_id == project_id
            ]
        return sorted(values, key=lambda item: item["created_at"], reverse=True)

    # -- Storyboard -------------------------------------------------------

    def shot_prompt(self, brief: str, text: str, index: int, total: int, width: int, height: int) -> str:
        aspect = "vertical" if height > width else "horizontal" if width > height else "square"
        clean = re.sub(
            r"\b\d+(?:[.,]\d+)?\s*(?:seconds?|secs?|sekunden?)\b", " ",
            text.replace("**", ""), flags=re.IGNORECASE,
        )
        clean = " ".join(clean.split())
        return (
            f"Cinematic film still, shot {index} of {total}. {clean[:600]}. "
            f"Story direction: {brief[:500]}. {aspect} composition, coherent natural "
            "colours, believable lighting, no text, no watermark, no logo."
        )[:MAX_PROMPT_CHARS]

    def storyboard(
        self, project_id: str, shot_plan: str, revision: int, *,
        brief: str, checkpoint: str, steps: int = 20, animate: bool = True,
        label_prefix: str = "shot", timeout: float = 900, total_timeout: float = 1500,
    ) -> dict[str, Any]:
        """Generate one ComfyUI image per shot and place them on an empty timeline."""
        project = self.studio.get_project(project_id)
        timeline = self.studio.timeline(project_id)
        if timeline["revision"] != revision or timeline["clips"]:
            raise StudioConflict("Open an empty sequence at its latest revision to build a storyboard.")
        shots = storyboard_shots(shot_plan)
        if not shots:
            raise StudioConflict("The draft has no saved shot plan.")
        if not checkpoint:
            raise StudioConflict(CHECKPOINT_ERROR)
        size = _preview_size((project["width"], project["height"]))
        width, height = canvas_size(size[0], size[1])
        fps = project["fps"]
        with self._lock:
            if project_id in self._storyboards:
                raise StudioConflict("A ComfyUI storyboard is already running for this project.")
            self._storyboards.add(project_id)
        imported: list[str] = []
        assets: list[tuple[str, int]] = []
        images: list[str] = []
        warnings: list[str] = []
        animated_shots = 0
        deadline = _now_monotonic() + total_timeout
        self._event(project_id, "comfy_stage", f"ComfyUI storyboard started for {len(shots)} shot(s).")
        try:
            with tempfile.TemporaryDirectory(prefix="studio-comfy-") as directory:
                for index, (text, duration) in enumerate(shots, 1):
                    if _now_monotonic() >= deadline:
                        raise StudioConflict(
                            "ComfyUI did not finish the storyboard within its local time budget. "
                            "The timeline is unchanged; use fewer shots, fewer steps or a faster checkpoint."
                        )
                    remaining = max(30.0, min(timeout, deadline - _now_monotonic()))
                    self._event(project_id, "comfy_stage", f"ComfyUI is generating shot {index} of {len(shots)}.")
                    result = self.generate(
                        prompt=self.shot_prompt(
                            brief, text, index, len(shots), width, height,
                        ),
                        checkpoint=checkpoint, width=width, height=height, steps=steps,
                        label=f"{label_prefix} {index:02}", project_id=project_id,
                        timeout=remaining,
                    )
                    image_asset = result["asset"]
                    imported.append(image_asset["asset_id"])
                    images.append(image_asset["asset_id"])
                    frames = round(duration * fps)
                    media = self.studio.asset_file(image_asset["asset_id"])
                    clip_asset = image_asset
                    if animate:
                        output = Path(directory) / f"ComfyUI shot {index:02}.mp4"
                        try:
                            _animate_still(media, output, (width, height), frames, fps, index)
                            clip_asset = self.studio.import_asset(
                                output, f"ComfyUI motion {index:02}.mp4",
                            )
                            imported.append(clip_asset["asset_id"])
                            animated_shots += 1
                        except StudioConflict as error:
                            warnings.append(f"Shot {index:02} kept as a still: {error}")
                            self._event(
                                project_id, "comfy_stage",
                                f"Shot {index:02} kept as a still because FFmpeg could not animate it.",
                            )
                    assets.append((clip_asset["asset_id"], frames))
                placed = self.studio.place_storyboard(project_id, revision, assets)
            self._event(
                project_id, "comfy_image",
                f"ComfyUI storyboard placed {len(assets)} shot(s) from {len(images)} generated image(s).",
            )
            return {
                **placed, "images": images, "warnings": warnings, "animated_shots": animated_shots,
                "width": width, "height": height, "checkpoint": checkpoint,
            }
        except Exception:
            for asset_id in imported:
                with suppress(StudioConflict, StudioNotFound, OSError):
                    self.studio.delete_asset(asset_id)
            raise
        finally:
            with self._lock:
                self._storyboards.discard(project_id)

    # -- Events -----------------------------------------------------------

    def _event(self, project_id: str, kind: str, message: str) -> None:
        with suppress(Exception), closing(self.studio._connect()) as conn, conn:
            self.studio._event(conn, project_id, "comfyui", kind, message)


def register_comfy_routes(app: FastAPI, comfy: ComfyService) -> None:
    @app.get("/api/studio/comfy/status")
    def status(request: Request) -> dict[str, Any]:
        local_origin(request)
        return {"comfy": comfy.status()}

    @app.get("/api/studio/comfy/checkpoints")
    def list_checkpoints(request: Request) -> dict[str, Any]:
        local_origin(request)
        report = comfy.status()
        if not report["reachable"]:
            raise StudioConflict(
                "ComfyUI is unavailable. Check that its local server is running on "
                + comfy.base + "."
            )
        return {"checkpoints": report["checkpoints"]}

    @app.post("/api/studio/comfy/launch")
    def launch(request: Request) -> dict[str, Any]:
        local_origin(request, json_post=True)
        return {"comfy": comfy.launch()}

    @app.post("/api/studio/comfy/jobs", status_code=202)
    def create_job(body: ImageRequest, request: Request) -> dict[str, Any]:
        local_origin(request, json_post=True)
        return {"job": comfy.submit(
            prompt=body.prompt, checkpoint=body.checkpoint, width=body.width,
            height=body.height, steps=body.steps, seed=body.seed, label="image",
        )}

    @app.get("/api/studio/comfy/jobs")
    def list_jobs(request: Request, project_id: str | None = None) -> dict[str, Any]:
        local_origin(request)
        return {"jobs": comfy.jobs(project_id)}

    @app.get("/api/studio/comfy/jobs/{job_id}")
    def get_job(job_id: str, request: Request) -> dict[str, Any]:
        local_origin(request)
        return {"job": comfy.job(job_id)}

    @app.post("/api/studio/comfy/image", status_code=201)
    def create_image(body: ImageRequest, request: Request) -> dict[str, Any]:
        local_origin(request, json_post=True)
        result = comfy.generate(
            prompt=body.prompt, checkpoint=body.checkpoint, width=body.width,
            height=body.height, steps=body.steps, seed=body.seed, label="image",
        )
        return {"asset": result["asset"], "prompt_id": result["prompt_id"]}
