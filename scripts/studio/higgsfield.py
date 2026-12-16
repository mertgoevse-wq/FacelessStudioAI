"""Open-Higgsfield bridge between the Studio prompt and media providers.

The public Open-Higgsfield studio (``wide-trace/open-higgsfield``) has no
licence file, so this module is a clean-room implementation of its useful
architecture: one generate object ``{model, prompt, media, settings}`` that is
resolved against a catalog with per-model settings. No upstream code was
copied. The camera recipes ``angle``, ``move`` and ``reshoot`` come from the
MIT-licensed ``pyoonpyoon/open-higgsfield`` ComfyUI workflows that the Studio
already pins and offers for download.

Three routes are available:

* **Google Flow** through the signed-in local Chromium. Flow has no agent API,
  so this is UI automation. A credit-spend action still needs the existing
  agent approval.
* **Pollinations** for free still images. No key is read.
* **OmniRoute** media models from the connected catalog. Every call passes the
  same strict zero-cost policy as text inference. Models stay blocked until a
  zero-cost route is proven or the provider is deliberately opted in.

The bridge never selects a paid route automatically.
"""

from __future__ import annotations

import base64
import io
import math
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Literal
from urllib.parse import quote, urlencode

import httpx
from fastapi import FastAPI, Request
from integrations.local_request import local_origin
from PIL import Image
from providers.base import reported_cost
from providers.policy import ProviderCostPolicyError
from pydantic import BaseModel, ConfigDict, Field
from studio import film_style
from studio.service import StudioConflict, StudioService

FLOW_URL = "https://labs.google/fx/tools/flow"
POLLINATIONS_BASE = "https://image.pollinations.ai/prompt"
FLOW_PROMPT_MAX = 6000
POLLINATIONS_PROMPT_MAX = 900

Recipe = Literal["auto", "angle", "move", "reshoot"]
Kind = Literal["image", "video"]

RECIPES: dict[str, dict[str, str]] = {
    "auto": {
        "label": "Auto",
        "camera": "Choose one camera move that fits the shot and hold it for the whole take.",
    },
    "angle": {
        "label": "New angle",
        "camera": (
            "Orbit 30 degrees around the subject to a fresh three-quarter angle. "
            "Lock the lens, keep identity and wardrobe exact, and do not morph geometry."
        ),
    },
    "move": {
        "label": "Camera move",
        "camera": (
            "Slow dolly-in with gentle parallax. One move only, steady speed, "
            "no zoom snap and no cut."
        ),
    },
    "reshoot": {
        "label": "Reshoot",
        "camera": (
            "Crane up and back while the subject stays centred. Reshoot the scene "
            "with stable geometry and one continuous cinematic move."
        ),
    },
}

#: Static routes. ``api_model`` is the value the provider expects, not a label.
STATIC_MODELS: tuple[dict[str, Any], ...] = (
    {
        "id": "flow-omni",
        "label": "Google Flow · Omni 1.2 Flash",
        "kind": "video",
        "provider": "google-flow",
        "route": "flow",
        "api_model": "Omni 1.2 Flash",
        "available": True,
        "cost": "Flow credits · approval required",
        "note": "Signed-in local Chromium. 720p native, 3–8 s per clip.",
        "settings": {
            "aspect": ["9:16", "16:9", "1:1"],
            "duration_s": [3, 4, 5, 6, 8],
            "resolution": "720p native",
        },
    },
    {
        "id": "pollinations-flux",
        "label": "Pollinations · Flux still",
        "kind": "image",
        "provider": "pollinations",
        "route": "pollinations",
        "api_model": "flux",
        "available": True,
        "cost": "free",
        "note": "Free public image endpoint; no key. Output is resized locally.",
        "settings": {"aspect": ["9:16", "16:9", "1:1"], "duration_s": None},
    },
    {
        "id": "pollinations-turbo",
        "label": "Pollinations · Turbo still",
        "kind": "image",
        "provider": "pollinations",
        "route": "pollinations",
        "api_model": "turbo",
        "available": True,
        "cost": "free",
        "note": "Faster, softer still. Useful for a draft or a background plate.",
        "settings": {"aspect": ["9:16", "16:9", "1:1"], "duration_s": None},
    },
)

IMAGE_HINTS = (
    "flux", "sdxl", "stable-diffusion", "stable_diffusion", "imagen", "dall-e",
    "seedream", "recraft", "ideogram", "kolors", "qwen-image", "gpt-image",
    "nano-banana", "image",
)
VIDEO_HINTS = (
    "kling", "veo", "sora", "runway", "pika", "luma", "minimax", "hailuo",
    "seedance", "wan", "ltx", "mochi", "video", "hunyuan-video",
)


def _public(entry: dict[str, Any]) -> dict[str, Any]:
    return {
        key: value
        for key, value in entry.items()
        if key not in {"api_model", "base_url"}
    }


def static_catalog() -> list[dict[str, Any]]:
    return [_public(item) for item in STATIC_MODELS]


def _omniroute_models(service: Any | None) -> list[dict[str, Any]]:
    if service is None:
        return []
    provider = service.store.get_provider("omniroute")
    if provider is None:
        return []
    try:
        rows = service.list_models_view("omniroute")
    except Exception:  # noqa: BLE001 - a catalog read must not break the bridge
        return []
    found: list[dict[str, Any]] = []
    per_kind = {"image": 0, "video": 0}
    for row in rows:
        model_id = str(row.get("model_id") or "").strip()
        if not model_id:
            continue
        lowered = model_id.casefold()
        if any(hint in lowered for hint in VIDEO_HINTS):
            kind: Kind = "video"
        elif any(hint in lowered for hint in IMAGE_HINTS):
            kind = "image"
        else:
            continue
        if per_kind[kind] >= 24:
            continue
        try:
            decision = service.cost_decision("omniroute", model_id, automatic=False)
        except Exception:  # noqa: BLE001, S112 - unknown price is handled below
            continue
        per_kind[kind] += 1
        found.append(
            {
                "id": f"omniroute:{model_id}",
                "label": f"OmniRoute · {model_id}",
                "kind": kind,
                "provider": "omniroute",
                "route": "omniroute",
                "api_model": model_id,
                "available": decision.explicit_allowed,
                "cost": decision.status.value,
                "note": (
                    f"OmniRoute {decision.status.value}: {decision.reason}. "
                    "Catalog entry only until a media job succeeds."
                ),
                "settings": {
                    "aspect": ["9:16", "16:9", "1:1"],
                    "duration_s": [5, 8] if kind == "video" else None,
                },
            }
        )
    return found


def catalog(service: Any | None = None, flow: Any | None = None) -> dict[str, Any]:
    models = static_catalog()
    if flow is not None:
        try:
            status = flow.status()
        except Exception:  # noqa: BLE001 - status is optional context
            status = {}
        for item in models:
            if item["route"] == "flow":
                item["available"] = bool(status.get("running") or status.get("available"))
                item["browser_running"] = bool(status.get("running"))
    models.extend(_omniroute_models(service))
    return {
        "models": models,
        "recipes": [
            {"id": key, "label": value["label"], "camera": value["camera"]}
            for key, value in RECIPES.items()
        ],
        "flow_url": FLOW_URL,
        "policy": "strict-zero-cost; automatic routes are free or local only",
        "note": (
            "Open-Higgsfield composer: one generate object, per-model settings. "
            "Flow is browser automation and needs the Studio agent approval "
            "before it spends credits."
        ),
    }


def _model(service: Any | None, model_id: str, flow: Any | None) -> dict[str, Any]:
    entries = [dict(item) for item in STATIC_MODELS] + _omniroute_models(service)
    for entry in entries:
        if entry["id"] == model_id:
            if entry["route"] == "flow" and flow is not None:
                try:
                    entry["available"] = bool(flow.status().get("available"))
                except Exception:  # noqa: BLE001, S110
                    pass
            return entry
    raise StudioConflict(f"Unknown Open-Higgsfield model: {model_id}")


def _aspect(width: int, height: int) -> str:
    if height > width * 1.15:
        return "9:16"
    if width > height * 1.15:
        return "16:9"
    return "1:1"


def _recipe(index: int, recipe: str) -> str:
    if recipe == "auto":
        return ("angle", "move", "reshoot")[(max(index, 1) - 1) % 3]
    return recipe


def build_plan(
    *,
    prompt: str,
    model_id: str = "flow-omni",
    recipe: str = "auto",
    width: int = 1080,
    height: int = 1920,
    seconds: float = 8.0,
    seed: int = 2026,
    index: int = 1,
    total: int = 1,
    look: str = "noir-stage",
    reference: str | None = None,
    service: Any | None = None,
    flow: Any | None = None,
) -> dict[str, Any]:
    text = " ".join((prompt or "").split())
    if len(text) < 5:
        raise StudioConflict("Enter a prompt of at least five characters.")
    if recipe not in RECIPES:
        raise StudioConflict(f"Unknown camera recipe: {recipe}")
    try:
        film_style.require(look)
    except ValueError as error:
        raise StudioConflict(str(error)) from error
    if not 160 <= width <= 7680 or not 90 <= height <= 4320:
        raise StudioConflict("The requested canvas is outside the Studio bounds.")
    if not 2 <= seconds <= 12:
        raise StudioConflict("A Higgsfield shot must be between 2 and 12 seconds.")
    chosen = _recipe(index, recipe)
    model = _model(service, model_id, flow)
    if model["kind"] == "video" and seconds not in model["settings"]["duration_s"]:
        nearest = min(model["settings"]["duration_s"], key=lambda value: abs(value - seconds))
        seconds = float(nearest)
    spec = film_style.compile_prompt(
        shot=text,
        index=index,
        total=total,
        width=width,
        height=height,
        look_key=look,
        model=str(model["label"]),
    )
    aspect = _aspect(width, height)
    extra = (
        " One still frame, clean edges, no text, no lettering, no watermark."
        if model["kind"] == "image"
        else " One continuous take, no cut, no text overlay, no watermark."
    )
    if reference:
        extra += " Keep the exact subject identity and wardrobe from the reference image."
    body = f"{spec.text} Camera: {RECIPES[chosen]['camera']}{extra}"
    if model["route"] == "flow":
        body = (
            f"Create one {seconds:g}-second {aspect} shot at 720p native. {body}"
        )
    body = body[:FLOW_PROMPT_MAX]
    return {
        "model": model,
        "prompt": body,
        "negative": spec.negative,
        "recipe": chosen,
        "recipe_label": RECIPES[chosen]["label"],
        "camera": RECIPES[chosen]["camera"],
        "settings": {
            "width": width,
            "height": height,
            "aspect": aspect,
            "seconds": seconds,
            "seed": int(seed),
            "look": look,
        },
        "media": [reference] if reference else [],
        "route": {
            "provider": model["provider"],
            "kind": model["kind"],
            "available": bool(model["available"]),
            "cost": model["cost"],
            "note": model["note"],
        },
    }


def pollinations_url(
    prompt: str, *, width: int, height: int, seed: int, model: str,
) -> str:
    params = urlencode(
        {
            "width": width,
            "height": height,
            "seed": int(seed),
            "model": model,
            "nologo": "true",
            "enhance": "false",
        }
    )
    clipped = " ".join((prompt or "").split())[:POLLINATIONS_PROMPT_MAX]
    return f"{POLLINATIONS_BASE}/{quote(clipped, safe='')}?{params}"


def _cover(image: Image.Image, width: int, height: int) -> Image.Image:
    source = image.convert("RGB")
    scale = max(width / source.width, height / source.height)
    resized = source.resize(
        (max(1, math.ceil(source.width * scale)), max(1, math.ceil(source.height * scale))),
        Image.Resampling.LANCZOS,
    )
    left = max(0, (resized.width - width) // 2)
    top = max(0, (resized.height - height) // 2)
    return resized.crop((left, top, left + width, top + height))


def fetch_pollinations(
    prompt: str,
    output: Path,
    *,
    width: int,
    height: int,
    seed: int,
    model: str = "flux",
) -> dict[str, Any]:
    url = pollinations_url(prompt, width=width, height=height, seed=seed, model=model)
    try:
        with httpx.Client(timeout=180.0, follow_redirects=True, trust_env=False) as client:
            response = client.get(url)
            response.raise_for_status()
    except httpx.HTTPError as error:
        raise StudioConflict(f"Pollinations image request failed: {type(error).__name__}") from error
    content_type = response.headers.get("content-type", "").casefold()
    if "image" not in content_type:
        raise StudioConflict("Pollinations returned no image.")
    try:
        with Image.open(io.BytesIO(response.content)) as image:
            plate = _cover(image, width, height)
    except OSError as error:
        raise StudioConflict("Pollinations returned an unreadable image.") from error
    output.parent.mkdir(parents=True, exist_ok=True)
    plate.save(output, "PNG")
    return {
        "provider": "pollinations",
        "model": model,
        "prompt": prompt,
        "url": url,
        "path": str(output),
        "bytes": output.stat().st_size,
        "width": width,
        "height": height,
        "source_bytes": len(response.content),
    }


def _omniroute_client(service: Any) -> httpx.Client:
    provider = service.store.get_provider("omniroute")
    if provider is None:
        raise StudioConflict("Connect OmniRoute in AI Accounts before using its media models.")
    base = str(provider.get("base_url") or "").rstrip("/")
    key = service.vault.get("omniroute") or os.environ.get("OMNIROUTE_API_KEY", "").strip()
    headers = {"Accept": "application/json"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    return httpx.Client(
        base_url=f"{base}/",
        headers=headers,
        timeout=httpx.Timeout(300.0, connect=20.0),
        trust_env=False,
    )


def _guard_omniroute(service: Any, model_id: str) -> None:
    decision = service.cost_decision("omniroute", model_id, automatic=False)
    try:
        service.cost_policy.enforce(decision, automatic=False)
    except ProviderCostPolicyError as error:
        raise StudioConflict(str(error)) from error


def _check_reported_cost(service: Any, model_id: str, payload: dict[str, Any]) -> None:
    usage = payload.get("usage") if isinstance(payload.get("usage"), dict) else {}
    cost = reported_cost(usage) if usage else None
    if cost is None:
        return
    if cost <= 0:
        return
    try:
        service.store.mark_model_observed_cost("omniroute", model_id, cost)
    except Exception:  # noqa: BLE001, S110 - the block is still reported
        pass
    raise StudioConflict(
        f"OmniRoute reported {cost:.6f} USD for {model_id}; the model is now blocked."
    )


def _omniroute_image(
    service: Any, model_id: str, prompt: str, output: Path, *, width: int, height: int,
) -> dict[str, Any]:
    _guard_omniroute(service, model_id)
    payload = {
        "model": model_id,
        "prompt": prompt,
        "size": f"{width}x{height}",
        "n": 1,
        "response_format": "b64_json",
    }
    try:
        with _omniroute_client(service) as client:
            response = client.post("images/generations", json=payload)
            if response.status_code >= 400:
                raise StudioConflict(
                    f"OmniRoute image endpoint returned HTTP {response.status_code}."
                )
            data = response.json()
    except httpx.HTTPError as error:
        raise StudioConflict(f"OmniRoute image request failed: {type(error).__name__}") from error
    _check_reported_cost(service, model_id, data if isinstance(data, dict) else {})
    item = next((entry for entry in (data.get("data") or []) if isinstance(entry, dict)), None)
    if not item:
        raise StudioConflict("OmniRoute returned no image data.")
    if item.get("b64_json"):
        raw = base64.b64decode(str(item["b64_json"]))
    elif item.get("url"):
        try:
            with httpx.Client(timeout=180.0, follow_redirects=True, trust_env=False) as client:
                download = client.get(str(item["url"]))
                download.raise_for_status()
                raw = download.content
        except httpx.HTTPError as error:
            raise StudioConflict("OmniRoute image download failed.") from error
    else:
        raise StudioConflict("OmniRoute returned neither an image nor a URL.")
    try:
        with Image.open(io.BytesIO(raw)) as image:
            plate = _cover(image, width, height)
    except OSError as error:
        raise StudioConflict("OmniRoute returned an unreadable image.") from error
    output.parent.mkdir(parents=True, exist_ok=True)
    plate.save(output, "PNG")
    return {
        "provider": "omniroute",
        "model": model_id,
        "prompt": prompt,
        "path": str(output),
        "bytes": output.stat().st_size,
        "width": width,
        "height": height,
        "source_bytes": len(raw),
    }


def _omniroute_video(
    service: Any, model_id: str, prompt: str, output: Path, *,
    width: int, height: int, seconds: float,
) -> dict[str, Any]:
    """Try the gateway's video endpoint; never invent a finished clip.

    OmniRoute is an OpenAI-compatible gateway, but video generation is not an
    OpenAI standard. A gateway may answer with a file URL, or with a queued
    request id. A queued id is reported as queued because no poll contract is
    documented. The caller sees that state and can use Flow instead.
    """
    _guard_omniroute(service, model_id)
    payload = {
        "model": model_id,
        "prompt": prompt,
        "aspect_ratio": _aspect(width, height),
        "seconds": seconds,
    }
    try:
        with _omniroute_client(service) as client:
            response = client.post("videos/generations", json=payload)
            if response.status_code >= 400:
                raise StudioConflict(
                    f"OmniRoute video endpoint returned HTTP {response.status_code}. "
                    "Use Google Flow for this shot."
                )
            data = response.json()
    except httpx.HTTPError as error:
        raise StudioConflict(f"OmniRoute video request failed: {type(error).__name__}") from error
    _check_reported_cost(service, model_id, data if isinstance(data, dict) else {})
    candidates = []
    for key in ("data", "output"):
        value = data.get(key) if isinstance(data, dict) else None
        if isinstance(value, list):
            candidates.extend(value)
    if isinstance(data, dict) and data.get("url"):
        candidates.append({"url": data["url"]})
    url = next(
        (str(item.get("url")) for item in candidates
         if isinstance(item, dict) and item.get("url")),
        "",
    )
    if not url:
        request_id = data.get("id") if isinstance(data, dict) else None
        raise StudioConflict(
            "OmniRoute accepted the video job"
            + (f" as request {request_id}" if request_id else "")
            + " but returned no file and no documented poll endpoint. Use Google Flow."
        )
    try:
        with httpx.Client(timeout=300.0, follow_redirects=True, trust_env=False) as client:
            download = client.get(url)
            download.raise_for_status()
    except httpx.HTTPError as error:
        raise StudioConflict("OmniRoute video download failed.") from error
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(download.content)
    return {
        "provider": "omniroute",
        "model": model_id,
        "prompt": prompt,
        "path": str(output),
        "bytes": output.stat().st_size,
        "width": width,
        "height": height,
        "status": "downloaded",
    }


def animate_still(
    still: Path,
    output: Path,
    *,
    width: int,
    height: int,
    fps: int,
    seconds: float,
    recipe: str = "auto",
    index: int = 1,
) -> dict[str, Any]:
    if recipe not in RECIPES:
        raise StudioConflict(f"Unknown camera recipe: {recipe}")
    width = max(2, int(width) // 2 * 2)
    height = max(2, int(height) // 2 * 2)
    frames = max(2, round(seconds * fps))
    span = max(1, frames - 1)
    if recipe == "angle":
        zoom = f"1.08+0.04*on/{span}"
        x = f"(iw-iw/zoom)*(0.15+0.70*on/{span})"
        y = "(ih-ih/zoom)*0.42"
    elif recipe == "move":
        zoom = f"1.02+0.14*on/{span}"
        x = "iw/2-iw/zoom/2"
        y = "ih/2-ih/zoom/2"
    elif recipe == "reshoot":
        zoom = f"1.20-0.12*on/{span}"
        x = "iw/2-iw/zoom/2"
        y = f"(ih-ih/zoom)*(0.30-0.12*on/{span})"
    else:
        depth = 0.12 if index % 2 else 0.10
        zoom = f"1.03+{depth}*on/{span}" if index % 2 else f"1.15-{depth}*on/{span}"
        x = "iw/2-iw/zoom/2"
        y = "ih/2-ih/zoom/2"
    graph = (
        f"scale={width * 2}:{height * 2}:flags=lanczos,"
        f"zoompan=z='{zoom}':x='{x}':y='{y}':d={frames}:s={width}x{height}:fps={fps},"
        "eq=contrast=1.03:saturation=1.05,vignette=PI/9,format=yuv420p"
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    command = [
        "ffmpeg", "-v", "error", "-nostdin", "-y", "-i", str(still), "-vf", graph,
        "-frames:v", str(frames), "-an", "-c:v", "libx264", "-preset", "veryfast",
        "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output),
    ]
    result = subprocess.run(
        command, check=False, capture_output=True, timeout=300,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    if result.returncode != 0:
        tail = (result.stderr or b"").decode(errors="replace").strip().splitlines()[-1:]
        raise StudioConflict(
            "The local camera move failed: " + (tail[0] if tail else "unknown FFmpeg error")
        )
    return {
        "path": str(output),
        "frames": frames,
        "fps": fps,
        "seconds": round(frames / fps, 3),
        "recipe": recipe,
        "width": width,
        "height": height,
        "bytes": output.stat().st_size,
    }


def submit_flow(
    flow: Any, prompt: str, *, x: int = 640, y: int = 729, headless: bool = True,
) -> dict[str, Any]:
    if len(prompt) < 5:
        raise StudioConflict("The Flow prompt is too short.")
    if len(prompt) > FLOW_PROMPT_MAX:
        raise StudioConflict("The Flow prompt is limited to 6000 characters.")
    status = flow.status()
    if not status.get("available"):
        raise StudioConflict(str(status.get("reason") or "The Flow browser is not installed."))
    if status.get("running"):
        flow.goto(FLOW_URL, actor="agent", caption="Open Google Flow")
    else:
        flow.start(headless=bool(headless), url=FLOW_URL)
    run_id = flow.start_prompt_run(prompt, x=int(x), y=int(y))
    return {
        "run_id": run_id,
        "prompt": prompt,
        "session": flow.session.snapshot(),
        "note": (
            "Flow is now the active route. The agent waits for credit approval "
            "before it presses Enter."
        ),
    }


def _safe_name(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "-", value).strip("-")[:60] or "higgsfield"


def generate(
    studio: StudioService,
    service: Any | None,
    flow: Any | None,
    *,
    plan: dict[str, Any],
    output_dir: Path | None = None,
) -> dict[str, Any]:
    model = plan["model"]
    route = model["route"]
    if route == "flow":
        raise StudioConflict("Use the Flow route for this model; it needs the browser approval.")
    width = int(plan["settings"]["width"])
    height = int(plan["settings"]["height"])
    seed = int(plan["settings"]["seed"])
    directory = output_dir or (studio.media_dir / ".higgsfield")
    directory.mkdir(parents=True, exist_ok=True)
    extension = "mp4" if model["kind"] == "video" else "png"
    target = directory / f"{_safe_name(model['id'])}-{seed}.{extension}"
    if route == "pollinations":
        if model["kind"] != "image":
            raise StudioConflict("Pollinations is only wired for still images.")
        media = fetch_pollinations(
            plan["prompt"], target, width=width, height=height, seed=seed,
            model=str(model["api_model"]),
        )
    elif route == "omniroute":
        if service is None:
            raise StudioConflict("OmniRoute is not configured in this Studio.")
        if model["kind"] == "image":
            media = _omniroute_image(
                service, str(model["api_model"]), plan["prompt"], target,
                width=width, height=height,
            )
        else:
            media = _omniroute_video(
                service, str(model["api_model"]), plan["prompt"], target,
                width=width, height=height, seconds=float(plan["settings"]["seconds"]),
            )
    else:
        raise StudioConflict(f"Unsupported Open-Higgsfield route: {route}")
    asset = studio.import_asset(media["path"], target.name)
    return {
        "plan": plan,
        "media": media,
        "asset": asset,
        "note": (
            "Imported through the normal Studio media path. "
            f"Cost status: {model['cost']}."
        ),
    }


class PlanRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    prompt: str = Field(min_length=5, max_length=4000)
    model: str = Field(default="flow-omni", max_length=200)
    recipe: Recipe = "auto"
    width: int = Field(default=1080, ge=160, le=7680)
    height: int = Field(default=1920, ge=90, le=4320)
    seconds: float = Field(default=8, ge=2, le=12)
    seed: int = Field(default=2026, ge=0, le=2_147_483_647)
    look: str = Field(default="noir-stage", max_length=40)
    reference: str | None = Field(default=None, max_length=300)
    index: int = Field(default=1, ge=1, le=8)
    total: int = Field(default=1, ge=1, le=8)


class FlowRequest(PlanRequest):
    x: int = Field(default=640, ge=0, le=5000)
    y: int = Field(default=729, ge=0, le=5000)
    headless: bool = True


class StoryboardRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    revision: int = Field(ge=1)
    shots: list[str] = Field(min_length=1, max_length=8)
    model: str = Field(default="pollinations-flux", max_length=200)
    recipe: Recipe = "auto"
    seconds: float = Field(default=8, ge=2, le=12)
    seed: int = Field(default=2026, ge=0, le=2_147_483_647)
    look: str = Field(default="noir-stage", max_length=40)


def _plan_from(
    body: PlanRequest, service: Any | None, flow: Any | None,
) -> dict[str, Any]:
    plan = build_plan(
        prompt=body.prompt, model_id=body.model, recipe=body.recipe,
        width=body.width, height=body.height, seconds=body.seconds,
        seed=body.seed, index=body.index, total=body.total, look=body.look,
        reference=body.reference, service=service, flow=flow,
    )
    return plan


def register_higgsfield_routes(
    app: FastAPI,
    *,
    studio: StudioService,
    flow: Any | None = None,
    provider_service: Any | None = None,
) -> None:
    @app.get("/api/studio/higgsfield/catalog")
    def higgsfield_catalog(request: Request) -> dict[str, Any]:
        local_origin(request)
        return catalog(provider_service, flow)

    @app.post("/api/studio/higgsfield/plan")
    def higgsfield_plan(body: PlanRequest, request: Request) -> dict[str, Any]:
        local_origin(request, json_post=True)
        return {
            "plan": _plan_from(body, provider_service, flow),
            "catalog": catalog(provider_service, flow),
        }

    @app.post("/api/studio/higgsfield/flow")
    def higgsfield_flow(body: FlowRequest, request: Request) -> dict[str, Any]:
        local_origin(request, json_post=True)
        if flow is None:
            raise StudioConflict("The Google Flow browser is not configured.")
        plan = _plan_from(body, provider_service, flow)
        if plan["model"]["route"] != "flow":
            raise StudioConflict("Choose the Google Flow model for this route.")
        result = submit_flow(
            flow, plan["prompt"], x=body.x, y=body.y, headless=body.headless,
        )
        return {"plan": plan, **result}

    @app.post("/api/studio/higgsfield/generate")
    def higgsfield_generate(body: PlanRequest, request: Request) -> dict[str, Any]:
        local_origin(request, json_post=True)
        plan = _plan_from(body, provider_service, flow)
        return generate(
            studio, provider_service, flow, plan=plan,
        )

    @app.post("/api/studio/projects/{project_id}/higgsfield/storyboard")
    def higgsfield_storyboard(
        project_id: str, body: StoryboardRequest, request: Request,
    ) -> dict[str, Any]:
        local_origin(request, json_post=True)
        project = studio.get_project(project_id)
        timeline = studio.timeline(project_id)
        if timeline["revision"] != body.revision or timeline["clips"]:
            raise StudioConflict("Open an empty sequence at its latest revision.")
        if len(body.shots) > 8:
            raise StudioConflict("A Higgsfield storyboard is limited to eight shots.")
        assets: list[tuple[str, int]] = []
        provenance: list[dict[str, Any]] = []
        directory = Path(tempfile.mkdtemp(prefix="higgsfield-storyboard-"))
        try:
            for index, shot in enumerate(body.shots, 1):
                plan = build_plan(
                    prompt=shot, model_id=body.model, recipe=body.recipe,
                    width=project["width"], height=project["height"],
                    seconds=body.seconds, seed=body.seed + index, index=index,
                    total=len(body.shots), look=body.look,
                    service=provider_service, flow=flow,
                )
                if plan["model"]["route"] == "flow":
                    raise StudioConflict(
                        "Flow shots need the live browser and its approval; "
                        "use Pollinations or OmniRoute for a storyboard, or send "
                        "each shot through the Flow route."
                    )
                image = directory / f"shot-{index:02}.png"
                if plan["model"]["route"] == "pollinations":
                    media = fetch_pollinations(
                        plan["prompt"], image,
                        width=project["width"], height=project["height"],
                        seed=int(plan["settings"]["seed"]),
                        model=str(plan["model"]["api_model"]),
                    )
                else:
                    if provider_service is None:
                        raise StudioConflict("OmniRoute is not configured.")
                    if plan["model"]["kind"] != "image":
                        raise StudioConflict(
                            "A storyboard needs image models. Generate video clips one by one."
                        )
                    media = _omniroute_image(
                        provider_service, str(plan["model"]["api_model"]),
                        plan["prompt"], image,
                        width=project["width"], height=project["height"],
                    )
                clip = directory / f"shot-{index:02}.mp4"
                moved = animate_still(
                    image, clip, width=project["width"], height=project["height"],
                    fps=project["fps"], seconds=body.seconds,
                    recipe=plan["recipe"], index=index,
                )
                asset = studio.import_asset(clip, clip.name)
                assets.append((asset["asset_id"], moved["frames"]))
                provenance.append(
                    {
                        "shot": index,
                        "prompt": plan["prompt"],
                        "recipe": plan["recipe"],
                        "model": plan["model"]["id"],
                        "provider": plan["model"]["provider"],
                        "source": media.get("url") or media.get("path"),
                        "seconds": moved["seconds"],
                    }
                )
            placed = studio.place_storyboard(project_id, body.revision, assets)
        except Exception:
            for asset_id, _ in assets:
                try:
                    studio.delete_asset(asset_id)
                except Exception:  # noqa: BLE001, S110 - cleanup must not hide the cause
                    pass
            raise
        finally:
            shutil.rmtree(directory, ignore_errors=True)
        return {
            **placed,
            "provenance": provenance,
            "note": (
                "Open-Higgsfield recipes generated the stills and the local camera "
                "moves. Flow was not used in this storyboard."
            ),
        }
