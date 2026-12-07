"""Exercise the local ComfyUI integration without a live model or network."""
import io
import uuid
from pathlib import Path

import httpx
from fastapi import FastAPI
from fastapi.testclient import TestClient
from PIL import Image
from studio.comfy import register_comfy_routes, workflow
from studio.service import StudioConflict


def test_workflow_uses_only_local_builtin_nodes():
    graph = workflow("blue mountains", "model.safetensors", 42)
    assert {node["class_type"] for node in graph.values()} == {
        "CheckpointLoaderSimple", "EmptyLatentImage", "CLIPTextEncode", "KSampler", "VAEDecode", "SaveImage"
    }
    assert graph["6"]["inputs"]["text"] == "blue mountains"


def test_image_route_queues_and_imports_local_output(tmp_path, monkeypatch):
    prompt_id = str(uuid.uuid4())
    image = io.BytesIO()
    Image.new("RGB", (8, 8), "blue").save(image, format="PNG")
    calls = []

    def handler(request):
        calls.append(request)
        if request.url.path == "/object_info/CheckpointLoaderSimple":
            return httpx.Response(200, json={"CheckpointLoaderSimple": {"input": {"required": {"ckpt_name": [["test.safetensors"]]}}}})
        if request.url.path == "/prompt":
            return httpx.Response(200, json={"prompt_id": prompt_id})
        if request.url.path == "/history/" + prompt_id:
            return httpx.Response(200, json={prompt_id: {"outputs": {"9": {"images": [{"filename": "out.png", "subfolder": "", "type": "output"}]}}}})
        if request.url.path == "/view":
            return httpx.Response(200, content=image.getvalue())
        return httpx.Response(404)

    original_client = httpx.Client
    monkeypatch.setattr("studio.comfy.httpx.Client", lambda **kwargs: original_client(transport=httpx.MockTransport(handler)))

    class Studio:
        media_dir = tmp_path
        def import_asset(self, path, name):
            assert Path(path).read_bytes() == image.getvalue()
            return {"name": name, "kind": "image"}

    app = FastAPI()
    @app.exception_handler(StudioConflict)
    async def conflict(request, exc):
        from fastapi.responses import JSONResponse
        return JSONResponse({"detail": str(exc)}, status_code=409)
    register_comfy_routes(app, Studio())
    client = TestClient(app, base_url="http://127.0.0.1:8137")
    assert client.get("/api/studio/comfy/checkpoints").json()["checkpoints"] == ["test.safetensors"]
    response = client.post("/api/studio/comfy/image", json={"prompt": "blue mountains", "checkpoint": "test.safetensors"})
    assert response.status_code == 201
    assert response.json()["asset"]["kind"] == "image"
    assert all(request.url.host == "127.0.0.1" for request in calls)
    assert client.post("/api/studio/comfy/image", json={"prompt": "blue mountains", "checkpoint": "missing"}).status_code == 409
