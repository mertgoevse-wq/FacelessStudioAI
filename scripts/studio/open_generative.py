"""Local Open Generative AI / Wan2GP bridge.

The upstream app is MIT, but its video generation either uses MuAPI (paid,
server-side API key) or a local Wan2GP MCP server on CUDA/ROCm. This module
implements the documented WanGP MCP v1 handshake, job polling and gallery
download, so a real local endpoint can produce shots. It never falls back to a
paid cloud route and never downloads model weights.
"""

from __future__ import annotations

import json
import os
import threading
import time
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any, Self
from urllib.parse import urljoin, urlparse

import httpx
from fastapi import FastAPI, Request
from integrations.local_request import local_origin
from studio.film_style import compile_prompt, look
from studio.service import StudioConflict, StudioNotFound, StudioService
from studio.storyboard import storyboard_shots

PROTOCOL_VERSION = "2025-06-18"
DEFAULT_MCP = "http://127.0.0.1:7866/mcp"
MODEL_TYPE = "t2v_1.3B"
MAX_SHOTS = 6
_ACTIVE: set[str] = set()
_ACTIVE_LOCK = threading.Lock()


class OpenGenerativeError(StudioConflict):
    """The local Wan2GP endpoint could not complete a generation."""


def endpoint() -> str:
    return os.environ.get("FACELESS_OPEN_GENERATIVE_MCP", DEFAULT_MCP).strip()


def _normalize(url: str) -> str:
    value = (url or "").strip().rstrip("/")
    if not value:
        return DEFAULT_MCP
    return value if value.endswith("/mcp") else f"{value}/mcp"


def _parse(text: str, content_type: str, message_id: int) -> dict[str, Any] | None:
    if "text/event-stream" in content_type:
        for line in text.splitlines():
            if not line.startswith("data:"):
                continue
            try:
                message = json.loads(line[5:].strip())
            except ValueError:
                continue
            if message.get("id") == message_id:
                return message
        return None
    try:
        message = json.loads(text)
    except ValueError:
        return None
    return message if message.get("id") == message_id else None


class McpClient:
    """Minimal synchronous MCP client for the WanGP API-v1 contract."""

    def __init__(self, url: str | None = None, *, timeout: float = 30) -> None:
        self.url = _normalize(url or endpoint())
        self.timeout = timeout
        self.session_id: str | None = None
        self._id = 0
        self._initialized = False
        self._client = httpx.Client(timeout=timeout)

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_args: object) -> None:
        self.close()

    def _rpc(self, method: str, params: dict[str, Any], *, notify: bool = False) -> Any:
        body: dict[str, Any] = {"jsonrpc": "2.0", "method": method, "params": params}
        if not notify:
            self._id += 1
            body["id"] = self._id
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "MCP-Protocol-Version": PROTOCOL_VERSION,
        }
        if self.session_id:
            headers["Mcp-Session-Id"] = self.session_id
        try:
            response = self._client.post(self.url, json=body, headers=headers)
        except httpx.HTTPError as error:
            raise OpenGenerativeError(f"Local Wan2GP MCP is unreachable at {self.url}.") from error
        self.session_id = response.headers.get("mcp-session-id") or self.session_id
        if not response.is_success:
            raise OpenGenerativeError(
                f"Local Wan2GP MCP returned HTTP {response.status_code}: {response.text[:160]}"
            )
        if notify:
            return None
        message = _parse(response.text, response.headers.get("content-type", ""), body["id"])
        if message is None:
            raise OpenGenerativeError(f"Local Wan2GP MCP returned no response to {method}.")
        if message.get("error"):
            detail = message["error"].get("message") or json.dumps(message["error"])
            raise OpenGenerativeError(f"Local Wan2GP MCP error: {detail[:240]}")
        return message.get("result")

    def initialize(self) -> dict[str, Any]:
        if self._initialized:
            return {}
        result = self._rpc("initialize", {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {},
            "clientInfo": {"name": "faceless-studio", "version": "1"},
        })
        self._rpc("notifications/initialized", {}, notify=True)
        self._initialized = True
        return result or {}

    def tools(self) -> list[str]:
        self.initialize()
        result = self._rpc("tools/list", {})
        return [str(tool.get("name", "")) for tool in (result or {}).get("tools", []) if tool]

    def call(self, name: str, arguments: dict[str, Any]) -> Any:
        self.initialize()
        result = self._rpc("tools/call", {"name": name, "arguments": arguments})
        if not isinstance(result, dict):
            raise OpenGenerativeError(f"Wan2GP tool {name} returned an invalid result.")
        payload = result.get("structuredContent")
        if payload is None:
            payload = "\n".join(
                str(item.get("text", "")) for item in result.get("content", []) if isinstance(item, dict)
            )
        if result.get("isError"):
            raise OpenGenerativeError(f"Wan2GP tool {name} failed: {str(payload)[:240]}")
        if isinstance(payload, str):
            try:
                return json.loads(payload)
            except ValueError:
                return payload
        return payload

    def probe(self) -> dict[str, Any]:
        result = self.initialize()
        tools = set(self.tools())
        missing = {"wangp_generate", "wangp_get_job"} - tools
        if missing:
            raise OpenGenerativeError(
                "The local MCP endpoint lacks WanGP generation tools "
                f"({', '.join(sorted(missing))}); start WanGP with --mcp-api-version 1."
            )
        info = result.get("serverInfo") or {}
        return {
            "server": info.get("name") or "WanGP",
            "version": info.get("version") or "unknown",
            "tools": sorted(tools),
        }

    def availability(self) -> dict[str, Any]:
        try:
            return self.call("wangp_get_model_availability", {"model_type": MODEL_TYPE})
        except OpenGenerativeError:
            return {"status": "unknown"}

    def download(self, media_id: str) -> tuple[bytes, str]:
        slot = self.call("wangp_create_gallery_download", {"media_id": media_id})
        if not isinstance(slot, dict) or not slot.get("download_url"):
            raise OpenGenerativeError("Wan2GP did not return a gallery download URL.")
        origin = f"{urlparse(self.url).scheme}://{urlparse(self.url).netloc}"
        url = urljoin(origin + "/", str(slot["download_url"]))
        try:
            response = httpx.get(url, timeout=max(60, self.timeout))
            response.raise_for_status()
        except httpx.HTTPError as error:
            raise OpenGenerativeError("Wan2GP generated a clip but its download failed.") from error
        suffix = Path(str(slot.get("filename") or "shot.mp4")).suffix or ".mp4"
        return response.content, suffix

    def generate(
        self,
        *,
        prompt: str,
        negative: str,
        width: int,
        height: int,
        seconds: float,
        fps: int,
        seed: int,
        on_progress: Callable[[str], None] | None = None,
    ) -> tuple[bytes, str, str]:
        settings = {
            "model_type": MODEL_TYPE,
            "prompt": prompt,
            "negative_prompt": negative,
            "resolution": _resolution(width, height),
            "video_length": _frames(seconds, fps),
            "seed": seed,
        }
        job = self.call("wangp_generate", {"source": settings, "wait": False, "event_limit": 0})
        if not isinstance(job, dict) or not job.get("job_id"):
            raise OpenGenerativeError("Wan2GP did not return a job id.")
        job_id = str(job["job_id"])
        if on_progress:
            on_progress(f"Wan2GP job {job_id[:8]} queued at {settings['resolution']}.")
        deadline = time.monotonic() + 1800
        snapshot = job
        while not snapshot.get("done"):
            if time.monotonic() >= deadline:
                raise OpenGenerativeError("Wan2GP generation exceeded its local time window.")
            time.sleep(2)
            snapshot = self.call("wangp_get_job", {"job_id": job_id, "event_limit": 20})
            if not isinstance(snapshot, dict):
                raise OpenGenerativeError("Wan2GP returned an invalid job snapshot.")
            events = snapshot.get("events") or []
            if on_progress and events:
                latest = events[-1]
                data = latest.get("data") or {}
                if isinstance(data.get("progress"), (int, float)):
                    on_progress(
                        f"Wan2GP {data.get('status') or data.get('phase') or 'working'} "
                        f"{data['progress']}%."
                    )
        result = snapshot.get("result") or {}
        if result.get("cancelled"):
            raise OpenGenerativeError("Wan2GP generation was cancelled.")
        if not result.get("success"):
            errors = "; ".join(
                str(item.get("message") or item) for item in result.get("errors", [])
            )
            raise OpenGenerativeError(f"Wan2GP generation failed{(': ' + errors) if errors else '.'}")
        items = result.get("gallery_items") or []
        if not items or not items[0].get("media_id"):
            raise OpenGenerativeError("Wan2GP finished without a gallery item.")
        data, suffix = self.download(str(items[0]["media_id"]))
        return data, suffix, job_id


def _resolution(width: int, height: int) -> str:
    aspect = width / max(1, height)
    if aspect < 0.8:
        return "480x832"
    if aspect > 1.25:
        return "832x480"
    return "720x720"


def _frames(seconds: float, fps: int) -> int:
    # Wan 1.3B is trained around 16 fps and 4n+1 frame windows.
    value = max(17, min(81, round(seconds * min(16, max(8, fps)))))
    return value - ((value - 1) % 4)


def status() -> dict[str, Any]:
    base = {
        "id": "open-generative",
        "label": "Open Generative AI (local Wan2GP)",
        "available": False,
        "paid_cloud": False,
        "license": "MIT (upstream); WanGP model licences vary",
        "endpoint": endpoint(),
    }
    try:
        with McpClient(timeout=2) as client:
            info = client.probe()
            availability = client.availability()
    except Exception as error:  # noqa: BLE001 - optional local daemon
        base["reason"] = (
            f"No working local Wan2GP MCP endpoint at {endpoint()} "
            f"({type(error).__name__}). Start WanGP or use the code-film engine."
        )
        return base
    state = str(availability.get("status") or "").lower()
    available = state in {"available", "installed"} or availability.get("available") is True
    base.update({
        "available": available,
        "reason": (
            "" if available else
            f"Wan2GP model {MODEL_TYPE} is not confirmed available (status: {state or 'unknown'})."
        ),
        "server": info["server"],
        "version": info["version"],
        "tools": info["tools"],
        "model_type": MODEL_TYPE,
        "model_status": availability.get("status") or "unknown",
    })
    return base


def render_storyboard(
    studio: StudioService,
    project_id: str,
    shot_plan: str,
    revision: int,
    *,
    width: int,
    height: int,
    fps: int,
    look_key: str = "paper-diorama",
    seed: int = 2026,
    on_event: Callable[[str, str], None] | None = None,
) -> dict[str, Any]:
    report = status()
    if not report["available"]:
        raise OpenGenerativeError(report["reason"] or "Local Wan2GP is unavailable.")
    shots = storyboard_shots(shot_plan)[:MAX_SHOTS]
    if not shots:
        raise StudioConflict("The draft has no saved shot plan.")
    timeline = studio.timeline(project_id)
    if timeline["revision"] != revision or timeline["clips"]:
        raise StudioConflict("Open an empty sequence at its latest revision to build the film.")
    with _ACTIVE_LOCK:
        if project_id in _ACTIVE:
            raise StudioConflict("A Wan2GP film is already rendering for this project.")
        _ACTIVE.add(project_id)
    imported: list[str] = []
    placed: list[tuple[str, int]] = []
    assets: list[dict[str, Any]] = []
    event = on_event or (lambda _kind, _message: None)
    try:
        with McpClient() as client:
            for index, (text, duration) in enumerate(shots, 1):
                prompt = compile_prompt(
                    shot=text, index=index, total=len(shots), width=width, height=height,
                    look_key=look_key, model=f"Wan2GP {MODEL_TYPE}",
                )
                event(
                    "film_stage",
                    f"Wan2GP generates shot {index} of {len(shots)} with "
                    f"the {look(look_key)['label']} look.",
                )
                data, suffix, job_id = client.generate(
                    prompt=prompt.text, negative=prompt.negative,
                    width=width, height=height, seconds=duration, fps=fps, seed=seed + index,
                    on_progress=lambda message: event("film_stage", message),
                )
                target = studio.media_dir / f"WanGP-{uuid.uuid4().hex[:8]}{suffix}"
                target.write_bytes(data)
                try:
                    asset = studio.import_asset(target, f"Wan2GP shot {index:02d}{suffix}")
                finally:
                    target.unlink(missing_ok=True)
                imported.append(asset["asset_id"])
                available = float(asset.get("duration_s") or 0)
                frames = min(round(duration * fps), max(2, round(available * fps)))
                placed.append((asset["asset_id"], frames))
                assets.append({
                    "asset_id": asset["asset_id"], "frames": frames,
                    "prompt": prompt.text, "negative": prompt.negative, "job_id": job_id,
                })
        result = studio.place_storyboard(project_id, revision, placed)
        return {
            **result, "engine": "open-generative", "look": look_key,
            "assets": assets, "width": width, "height": height,
        }
    except Exception:
        for asset_id in imported:
            try:
                studio.delete_asset(asset_id)
            except (StudioConflict, StudioNotFound, OSError):
                pass
        raise
    finally:
        with _ACTIVE_LOCK:
            _ACTIVE.discard(project_id)


def register_open_generative_routes(app: FastAPI) -> None:
    @app.get("/api/studio/open-generative/status")
    def open_generative_status(request: Request) -> dict[str, Any]:
        local_origin(request)
        return {"engine": status()}
