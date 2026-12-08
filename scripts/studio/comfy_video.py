"""LTX-Video and Wan2.1 text-to-video through a loopback ComfyUI server.

Only ComfyUI's built-in nodes are used. No custom node, API node, cloud node
or client-supplied graph is accepted, so this path cannot reach a paid
service through a paired local server. The models themselves are not shipped:
the status call names exactly which file is missing, and generation refuses
before queueing anything if the local install cannot satisfy the graph.
"""

from __future__ import annotations

import threading
import time
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx
from fastapi import FastAPI, Request
from integrations.local_request import local_origin
from pydantic import BaseModel, ConfigDict, Field
from studio import code_film
from studio.comfy import ComfyService
from studio.film_style import catalog as look_catalog
from studio.film_style import compile_prompt, look
from studio.service import StudioConflict, StudioNotFound, StudioService
from studio.storyboard import storyboard_shots

MAX_PROMPT_CHARS = 2000
MAX_VIDEO_BYTES = 300 * 1024 * 1024
MAX_FRAMES = 121
MAX_SHOTS = 8
POLL_SECONDS = 1.0
LTX_CLASSES = (
    "CheckpointLoaderSimple", "CLIPTextEncode", "EmptyLTXVLatentVideo",
    "LTXVConditioning", "KSampler", "VAEDecode", "CreateVideo", "SaveVideo",
)
WAN_CLASSES = (
    "UNETLoader", "CLIPLoader", "VAELoader", "CLIPTextEncode",
    "WanImageToVideo", "KSampler", "VAEDecode", "CreateVideo", "SaveVideo",
)
VIDEO_SUFFIXES = {".mp4": ".mp4", ".webm": ".webm", ".mov": ".mov", ".mkv": ".mkv"}
MEDIA_SUFFIXES = set(VIDEO_SUFFIXES)


# -- graphs -----------------------------------------------------------------

def ltx_workflow(
    *, prompt: str, negative: str, checkpoint: str, width: int, height: int,
    frames: int, fps: int, seed: int, steps: int = 30, cfg: float = 3.0,
) -> dict[str, Any]:
    return {
        "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": checkpoint}},
        "2": {"class_type": "CLIPTextEncode", "inputs": {"text": prompt[:MAX_PROMPT_CHARS], "clip": ["1", 1]}},
        "3": {"class_type": "CLIPTextEncode", "inputs": {"text": negative[:MAX_PROMPT_CHARS], "clip": ["1", 1]}},
        "4": {"class_type": "EmptyLTXVLatentVideo", "inputs": {
            "width": width, "height": height, "length": frames, "batch_size": 1,
        }},
        "5": {"class_type": "LTXVConditioning", "inputs": {
            "positive": ["2", 0], "negative": ["3", 0], "frame_rate": float(fps),
        }},
        "6": {"class_type": "KSampler", "inputs": {
            "seed": seed, "steps": steps, "cfg": cfg, "sampler_name": "euler",
            "scheduler": "normal", "denoise": 1.0, "model": ["1", 0],
            "positive": ["5", 0], "negative": ["5", 1], "latent_image": ["4", 0],
        }},
        "7": {"class_type": "VAEDecode", "inputs": {"samples": ["6", 0], "vae": ["1", 2]}},
        "8": {"class_type": "CreateVideo", "inputs": {"images": ["7", 0], "fps": float(fps)}},
        "9": {"class_type": "SaveVideo", "inputs": {
            "video": ["8", 0], "filename_prefix": "FacelessStudio/ltx",
            "format": "mp4", "codec": "h264",
        }},
    }


def wan_workflow(
    *, prompt: str, negative: str, unet: str, clip: str, vae: str,
    width: int, height: int, frames: int, fps: int, seed: int,
    steps: int = 30, cfg: float = 5.0,
) -> dict[str, Any]:
    return {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": unet, "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": clip, "type": "wan"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": vae}},
        "4": {"class_type": "CLIPTextEncode", "inputs": {"text": prompt[:MAX_PROMPT_CHARS], "clip": ["2", 0]}},
        "5": {"class_type": "CLIPTextEncode", "inputs": {"text": negative[:MAX_PROMPT_CHARS], "clip": ["2", 0]}},
        "6": {"class_type": "WanImageToVideo", "inputs": {
            "positive": ["4", 0], "negative": ["5", 0], "vae": ["3", 0],
            "width": width, "height": height, "length": frames, "batch_size": 1,
        }},
        "7": {"class_type": "KSampler", "inputs": {
            "seed": seed, "steps": steps, "cfg": cfg, "sampler_name": "uni_pc",
            "scheduler": "simple", "denoise": 1.0, "model": ["1", 0],
            "positive": ["6", 0], "negative": ["6", 1], "latent_image": ["6", 2],
        }},
        "8": {"class_type": "VAEDecode", "inputs": {"samples": ["7", 0], "vae": ["3", 0]}},
        "9": {"class_type": "CreateVideo", "inputs": {"images": ["8", 0], "fps": float(fps)}},
        "10": {"class_type": "SaveVideo", "inputs": {
            "video": ["9", 0], "filename_prefix": "FacelessStudio/wan",
            "format": "mp4", "codec": "h264",
        }},
    }


def frame_count(seconds: float, fps: int, step: int) -> int:
    """Latent-safe length: ComfyUI video latents want ``step * n + 1`` frames."""
    wanted = max(9, min(MAX_FRAMES, round(max(1.0, seconds) * max(2, fps))))
    return min(MAX_FRAMES, ((wanted - 1) // step) * step + 1)


def video_canvas(width: int, height: int, edge: int = 768, multiple: int = 32) -> tuple[int, int]:
    scale = min(1.0, edge / max(width, height))
    return tuple(max(multiple, round(value * scale / multiple) * multiple) for value in (width, height))


# -- ComfyUI catalogue -------------------------------------------------------

def _options(info: dict[str, Any], node: str, field: str) -> list[str]:
    try:
        values = info[node]["input"]["required"][field][0]
    except (KeyError, IndexError, TypeError):
        return []
    return [value for value in values if isinstance(value, str)]


def parse_catalog(info: dict[str, Any]) -> dict[str, Any]:
    checkpoints = _options(info, "CheckpointLoaderSimple", "ckpt_name")
    unets = _options(info, "UNETLoader", "unet_name")
    clips = _options(info, "CLIPLoader", "clip_name")
    vaes = _options(info, "VAELoader", "vae_name")
    ltx_checkpoints = [
        name for name in checkpoints
        if "ltx" in name.lower() and name.lower().endswith(".safetensors")
    ]
    wan_unets = [name for name in unets if "wan" in name.lower() and "2." in name]
    wan_clips = [name for name in clips if "umt5" in name.lower() or "wan" in name.lower()]
    wan_vaes = [name for name in vaes if "wan" in name.lower() and "vae" in name.lower()]
    missing_ltx = [node for node in LTX_CLASSES if node not in info]
    missing_wan = [node for node in WAN_CLASSES if node not in info]
    return {
        "ltx": {
            "available": not missing_ltx and bool(ltx_checkpoints),
            "models": ltx_checkpoints,
            "missing_nodes": missing_ltx,
            "reason": (
                f"ComfyUI is missing nodes: {', '.join(missing_ltx)}."
                if missing_ltx else
                "Install an LTX-Video checkpoint in ComfyUI/models/checkpoints."
                if not ltx_checkpoints else ""
            ),
        },
        "wan": {
            "available": not missing_wan and bool(wan_unets and wan_clips and wan_vaes),
            "models": wan_unets,
            "unets": wan_unets,
            "text_encoders": wan_clips,
            "vaes": wan_vaes,
            "missing_nodes": missing_wan,
            "reason": (
                f"ComfyUI is missing nodes: {', '.join(missing_wan)}."
                if missing_wan else
                "Install a Wan2.1 UNET, the umt5 text encoder and the Wan VAE in ComfyUI."
                if not (wan_unets and wan_clips and wan_vaes) else ""
            ),
        },
    }


def _find_media(value: Any) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    if isinstance(value, dict):
        filename = value.get("filename")
        if isinstance(filename, str) and Path(filename).suffix.lower() in MEDIA_SUFFIXES:
            found.append(value)
        else:
            for child in value.values():
                found.extend(_find_media(child))
    elif isinstance(value, list):
        for child in value:
            found.extend(_find_media(child))
    return found


class ComfyVideoService:
    def __init__(
        self, studio: StudioService, comfy: ComfyService, *,
        transport: httpx.BaseTransport | None = None, sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.studio = studio
        self.comfy = comfy
        self.transport = transport
        self._sleep = sleep
        self._lock = threading.Lock()
        self._active: set[str] = set()

    def _client(self, timeout: float = 10) -> httpx.Client:
        options: dict[str, Any] = {
            "base_url": self.comfy.base, "timeout": timeout,
            "trust_env": False, "follow_redirects": False,
        }
        if self.transport is not None:
            options["transport"] = self.transport
        return httpx.Client(**options)

    def catalog(self) -> dict[str, Any]:
        try:
            with self._client() as client:
                info = client.get("/object_info").raise_for_status().json()
        except (httpx.HTTPError, ValueError) as error:
            raise StudioConflict(
                "ComfyUI is not reachable. Start its local server to use LTX-Video or Wan2.1."
            ) from error
        return parse_catalog(info)

    def status(self) -> list[dict[str, Any]]:
        engines = [code_film.status()]
        try:
            catalog = self.catalog()
            reachable = True
        except StudioConflict as error:
            catalog = {}
            reachable = False
            reason = str(error)
        for key, label in (("ltx", "LTX-Video (local ComfyUI)"), ("wan", "Wan2.1 (local ComfyUI)")):
            item = catalog.get(key, {})
            available = bool(item.get("available"))
            engines.append({
                "id": key,
                "label": label,
                "available": available,
                "reason": "" if available else (item.get("reason") if reachable else reason),
                "models": item.get("models", []),
                "comfy": self.comfy.base,
                "license": "Model licence ships with the checkpoint",
            })
        return engines

    def require(self, engine: str) -> dict[str, Any]:
        status = next((item for item in self.status() if item["id"] == engine), None)
        if not status or not status["available"]:
            raise StudioConflict(
                (status or {}).get("reason") or f"{engine} is not available in this Studio."
            )
        return status

    # -- generation ----------------------------------------------------------

    def _download(self, client: httpx.Client, media: dict[str, Any]) -> tuple[bytes, str]:
        filename = media.get("filename")
        if not isinstance(filename, str) or Path(filename).suffix.lower() not in VIDEO_SUFFIXES:
            raise StudioConflict("ComfyUI returned an unsupported video file.")
        with client.stream("GET", "/view", params={
            "filename": filename, "subfolder": media.get("subfolder", ""), "type": "output",
        }) as response:
            response.raise_for_status()
            chunks: list[bytes] = []
            total = 0
            for chunk in response.iter_bytes():
                total += len(chunk)
                if total > MAX_VIDEO_BYTES:
                    raise StudioConflict("ComfyUI video exceeds 300 MB.")
                chunks.append(chunk)
        return b"".join(chunks), VIDEO_SUFFIXES[Path(filename).suffix.lower()]

    def generate(
        self, *, engine: str, prompt: str, negative: str, width: int, height: int,
        seconds: float, fps: int, label: str = "video", project_id: str | None = None,
        seed: int | None = None, timeout: float = 1800,
    ) -> dict[str, Any]:
        status = self.require(engine)
        if not prompt.strip():
            raise StudioConflict("The shot prompt is empty.")
        seed_value = seed if seed is not None else uuid.uuid4().int % (2**32)
        if engine == "ltx":
            model = status["models"][0]
            w, h = video_canvas(width, height, 768, 32)
            graph = ltx_workflow(
                prompt=prompt, negative=negative, checkpoint=model, width=w, height=h,
                frames=frame_count(seconds, fps, 8), fps=fps, seed=seed_value,
            )
        else:
            # The status message already names missing files when incomplete.
            with self._client() as client:
                info = client.get("/object_info").raise_for_status().json()
            parsed = parse_catalog(info)
            wan = parsed["wan"]
            w, h = video_canvas(width, height, 720, 16)
            graph = wan_workflow(
                prompt=prompt, negative=negative,
                unet=wan["unets"][0], clip=wan["text_encoders"][0], vae=wan["vaes"][0],
                width=w, height=h, frames=frame_count(seconds, fps, 4), fps=fps,
                seed=seed_value,
            )
        started = time.monotonic()
        with self._client(30) as client:
            try:
                queued = client.post("/prompt", json={
                    "prompt": graph, "client_id": uuid.uuid4().hex,
                }).raise_for_status().json()
                prompt_id = queued["prompt_id"]
                uuid.UUID(prompt_id)
            except (httpx.HTTPError, KeyError, TypeError, ValueError) as error:
                raise StudioConflict(
                    f"ComfyUI rejected the {engine.upper()} request. "
                    "Check its console for a missing model or unsupported size."
                ) from error
            if project_id:
                self._event(project_id, "film_stage", f"{engine.upper()} queued {label} ({prompt_id[:8]}).")
            deadline = started + timeout
            while time.monotonic() < deadline:
                try:
                    history = client.get("/history/" + prompt_id).raise_for_status().json().get(prompt_id)
                except (httpx.HTTPError, ValueError) as error:
                    raise StudioConflict("ComfyUI stopped answering while generating video.") from error
                if history:
                    state = history.get("status") or {}
                    if state.get("status_str") == "error":
                        raise StudioConflict(
                            f"ComfyUI reported a {engine.upper()} error. Its console names the "
                            "missing model or unsupported setting."
                        )
                    media = _find_media(history.get("outputs") or {})
                    if media:
                        data, suffix = self._download(client, media[0])
                        stamp = time.strftime("%H%M%S", time.gmtime())
                        safe = "".join(
                            character for character in label if character.isalnum() or character in " -_"
                        ).strip() or "video"
                        path = self.studio.media_dir / f"ComfyVideo-{uuid.uuid4().hex[:8]}{suffix}"
                        path.write_bytes(data)
                        try:
                            asset = self.studio.import_asset(path, f"{engine.upper()} {safe} {stamp}{suffix}")
                        finally:
                            path.unlink(missing_ok=True)
                        elapsed = round(time.monotonic() - started, 2)
                        if project_id:
                            self._event(
                                project_id, "film_stage",
                                f"{engine.upper()} video imported: {asset['name']} ({elapsed:.1f} s).",
                            )
                        return {
                            "asset": asset, "prompt_id": prompt_id, "engine": engine,
                            "width": w, "height": h, "seed": seed_value, "elapsed_s": elapsed,
                        }
                    if state.get("completed"):
                        raise StudioConflict(f"ComfyUI finished {engine.upper()} without a video file.")
                self._sleep(POLL_SECONDS)
        raise StudioConflict(
            f"ComfyUI timed out on {engine.upper()}. The queued job may still be running; "
            "check the ComfyUI window."
        )

    def storyboard(
        self, project_id: str, shot_plan: str, revision: int, *, engine: str,
        width: int, height: int, fps: int, look_key: str = "paper-diorama",
        seed: int = 2026, timeout: float = 1800,
    ) -> dict[str, Any]:
        snapshots = self.status()
        selected = next((item for item in snapshots if item["id"] == engine), None)
        if not selected or not selected["available"]:
            raise StudioConflict((selected or {}).get("reason") or f"{engine} is unavailable.")
        shots = storyboard_shots(shot_plan)[:MAX_SHOTS]
        if not shots:
            raise StudioConflict("The draft has no saved shot plan.")
        timeline = self.studio.timeline(project_id)
        if timeline["revision"] != revision or timeline["clips"]:
            raise StudioConflict("Open an empty sequence at its latest revision to build the film.")
        with self._lock:
            if project_id in self._active:
                raise StudioConflict(f"A {engine.upper()} film is already running for this project.")
            self._active.add(project_id)
        imported: list[str] = []
        placed: list[tuple[str, int]] = []
        assets: list[dict[str, Any]] = []
        try:
            for index, (text, duration) in enumerate(shots, 1):
                prompt = compile_prompt(
                    shot=text, index=index, total=len(shots), width=width, height=height,
                    look_key=look_key, model=engine,
                )
                self._event(
                    project_id, "film_stage",
                    f"{engine.upper()} generates shot {index} of {len(shots)} "
                    f"with the {look(look_key)['label']} look.",
                )
                result = self.generate(
                    engine=engine, prompt=prompt.text, negative=prompt.negative,
                    width=width, height=height, seconds=duration, fps=fps,
                    label=f"shot {index:02d}", project_id=project_id, seed=seed + index,
                    timeout=timeout,
                )
                asset = result["asset"]
                imported.append(asset["asset_id"])
                available = float(asset.get("duration_s") or 0)
                frames = min(round(duration * fps), max(2, round(available * fps)))
                placed.append((asset["asset_id"], frames))
                assets.append({
                    "asset_id": asset["asset_id"], "frames": frames,
                    "prompt": prompt.text, "negative": prompt.negative,
                })
            placed_result = self.studio.place_storyboard(project_id, revision, placed)
            self._event(project_id, "film_stage", f"{engine.upper()} placed {len(placed)} shot(s).")
            return {
                **placed_result, "engine": engine, "look": look_key,
                "assets": assets, "width": width, "height": height,
            }
        except Exception:
            for asset_id in imported:
                try:
                    self.studio.delete_asset(asset_id)
                except (StudioConflict, StudioNotFound, OSError):
                    pass
            raise
        finally:
            with self._lock:
                self._active.discard(project_id)

    def _event(self, project_id: str, kind: str, message: str) -> None:
        from contextlib import closing, suppress
        with suppress(Exception), closing(self.studio._connect()) as conn, conn:
            self.studio._event(conn, project_id, "film_engine", kind, message)


class FilmGenerateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    engine: str = Field(pattern=r"^(ltx|wan)$")
    prompt: str = Field(min_length=5, max_length=MAX_PROMPT_CHARS)
    negative: str = Field(default="", max_length=MAX_PROMPT_CHARS)
    width: int = Field(default=768, ge=64, le=7680)
    height: int = Field(default=768, ge=64, le=4320)
    seconds: float = Field(default=4.0, ge=1.0, le=12.0)
    seed: int | None = Field(default=None, ge=0, le=2**32 - 1)


def register_film_routes(app: FastAPI, video: ComfyVideoService) -> None:
    @app.get("/api/studio/film/engines")
    def engines(request: Request) -> dict[str, Any]:
        local_origin(request)
        return {"engines": video.status(), "looks": look_catalog()}

    @app.post("/api/studio/film/generate", status_code=201)
    def generate(body: FilmGenerateRequest, request: Request) -> dict[str, Any]:
        local_origin(request, json_post=True)
        result = video.generate(
            engine=body.engine, prompt=body.prompt, negative=body.negative,
            width=body.width, height=body.height, seconds=body.seconds,
            fps=24, seed=body.seed,
        )
        return {"asset": result["asset"], "prompt_id": result["prompt_id"], "elapsed_s": result["elapsed_s"]}
