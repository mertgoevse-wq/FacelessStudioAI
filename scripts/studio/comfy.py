"""Local-only ComfyUI image generation using its standard built-in nodes."""
from __future__ import annotations

import tempfile
import time
import uuid
from pathlib import Path

import httpx
from fastapi import FastAPI, Request
from integrations.local_request import local_origin
from pydantic import BaseModel, ConfigDict, Field
from studio.service import StudioConflict, StudioService

BASE = "http://127.0.0.1:8188"


class ImageRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    prompt: str = Field(min_length=5, max_length=2000)
    checkpoint: str = Field(min_length=1, max_length=255)


def checkpoints(client: httpx.Client) -> list[str]:
    try:
        data = client.get(BASE + "/object_info/CheckpointLoaderSimple").raise_for_status().json()
        choices = data["CheckpointLoaderSimple"]["input"]["required"]["ckpt_name"][0]
        if not isinstance(choices, list) or not all(isinstance(item, str) for item in choices):
            raise ValueError("Invalid checkpoint list")
        return choices
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as error:
        raise StudioConflict("ComfyUI is unavailable at 127.0.0.1:8188 or cannot list checkpoints.") from error


def workflow(prompt: str, checkpoint: str, seed: int) -> dict:
    # Only built-in local nodes; no external API or custom workflow is accepted.
    return {
        "4": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": checkpoint}},
        "5": {"class_type": "EmptyLatentImage", "inputs": {"width": 512, "height": 512, "batch_size": 1}},
        "6": {"class_type": "CLIPTextEncode", "inputs": {"text": prompt, "clip": ["4", 1]}},
        "7": {"class_type": "CLIPTextEncode", "inputs": {"text": "blurry, distorted, watermark, text", "clip": ["4", 1]}},
        "3": {"class_type": "KSampler", "inputs": {"seed": seed, "steps": 20, "cfg": 7.0, "sampler_name": "euler", "scheduler": "normal", "denoise": 1.0, "model": ["4", 0], "positive": ["6", 0], "negative": ["7", 0], "latent_image": ["5", 0]}},
        "8": {"class_type": "VAEDecode", "inputs": {"samples": ["3", 0], "vae": ["4", 2]}},
        "9": {"class_type": "SaveImage", "inputs": {"filename_prefix": "FacelessStudio", "images": ["8", 0]}},
    }


def register_comfy_routes(app: FastAPI, studio: StudioService) -> None:
    @app.get("/api/studio/comfy/checkpoints")
    def list_checkpoints(request: Request) -> dict:
        local_origin(request)
        with httpx.Client(timeout=5, trust_env=False, follow_redirects=False) as client:
            return {"checkpoints": checkpoints(client)}

    @app.post("/api/studio/comfy/image", status_code=201)
    def create_image(body: ImageRequest, request: Request) -> dict:
        local_origin(request, json_post=True)
        with httpx.Client(timeout=20, trust_env=False, follow_redirects=False) as client:
            if body.checkpoint not in checkpoints(client):
                raise StudioConflict("Select an installed ComfyUI checkpoint.")
            try:
                queued = client.post(BASE + "/prompt", json={"prompt": workflow(body.prompt.strip(), body.checkpoint, uuid.uuid4().int % (2**32))}).raise_for_status().json()
                prompt_id = queued["prompt_id"]
                uuid.UUID(prompt_id)
                deadline = time.monotonic() + 600
                while time.monotonic() < deadline:
                    history = client.get(BASE + "/history/" + prompt_id).raise_for_status().json().get(prompt_id)
                    if history:
                        if history.get("status", {}).get("status_str") == "error":
                            raise StudioConflict("ComfyUI reported a generation error. Check its local console.")
                        images = history.get("outputs", {}).get("9", {}).get("images", [])
                        if images:
                            image = images[0]
                            if image.get("type") != "output" or not isinstance(image.get("filename"), str):
                                raise StudioConflict("ComfyUI returned an invalid image reference.")
                            response = client.get(BASE + "/view", params={"filename": image["filename"], "subfolder": image.get("subfolder", ""), "type": "output"}).raise_for_status()
                            if len(response.content) > 25 * 1024 * 1024:
                                raise StudioConflict("ComfyUI image exceeds 25 MB.")
                            with tempfile.NamedTemporaryFile(suffix=".png", dir=studio.media_dir, delete=False) as handle:
                                path = Path(handle.name)
                                handle.write(response.content)
                            try:
                                return {"asset": studio.import_asset(path, "ComfyUI image.png"), "prompt_id": prompt_id}
                            finally:
                                path.unlink(missing_ok=True)
                        if history.get("status", {}).get("completed"):
                            raise StudioConflict("ComfyUI finished without producing an image.")
                    time.sleep(1)
                raise StudioConflict("ComfyUI timed out; its queued job may still be running.")
            except (httpx.HTTPError, KeyError, ValueError, TypeError) as error:
                raise StudioConflict("ComfyUI request failed; check the server and model. A queued job may still be running.") from error
