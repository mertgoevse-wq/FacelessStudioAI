"""Exercise the local ComfyUI integration without a live model or network."""

from __future__ import annotations

import io
import json
import threading
import time
import uuid
from pathlib import Path

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from PIL import Image
from studio.comfy import ComfyService, base_url, register_comfy_routes, workflow
from studio.control import register_control_routes
from studio.production_drafts import ProductionDrafts, register_draft_routes
from studio.production_run import ProductionRuns, register_production_routes
from studio.service import StudioConflict, StudioService


def png_bytes(color: str = "blue", size: tuple[int, int] = (320, 180)) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", size, color).save(buffer, format="PNG")
    return buffer.getvalue()


class FakeComfy:
    """A small ComfyUI HTTP double backed by MockTransport."""

    def __init__(self, *, checkpoints=("test.safetensors",), fail_after: int | None = None) -> None:
        self.checkpoints = list(checkpoints)
        self.fail_after = fail_after
        self.prompts: list[dict] = []
        self.calls: list[tuple[str, str]] = []
        self.ids: dict[str, int] = {}
        self.reads: dict[str, int] = {}
        self.last_size = (320, 180)
        self.reachable = True

    def handler(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path
        self.calls.append((request.method, path))
        if not self.reachable:
            return httpx.Response(503, json={"error": "offline"})
        if path == "/system_stats":
            return httpx.Response(200, json={
                "system": {"comfyui_version": "0.9.1", "python_version": "3.13.0"},
                "devices": [{"name": "CPU", "type": "cpu"}],
            })
        if path == "/object_info/CheckpointLoaderSimple":
            return httpx.Response(200, json={
                "CheckpointLoaderSimple": {"input": {"required": {"ckpt_name": [self.checkpoints]}}},
            })
        if path == "/queue":
            running = next(iter(self.ids), "queued")
            return httpx.Response(200, json={
                "queue_running": [[1, running, {}, {}, []]], "queue_pending": [],
            })
        if path == "/prompt":
            payload = json.loads(request.content)
            self.prompts.append(payload)
            latent = payload["prompt"]["5"]["inputs"]
            self.last_size = (latent["width"], latent["height"])
            prompt_id = str(uuid.uuid4())
            self.ids[prompt_id] = len(self.prompts)
            self.reads[prompt_id] = 0
            return httpx.Response(200, json={"prompt_id": prompt_id})
        if path.startswith("/history/"):
            prompt_id = path.removeprefix("/history/")
            self.reads[prompt_id] = self.reads.get(prompt_id, 0) + 1
            if self.reads[prompt_id] < 2:
                return httpx.Response(200, json={})
            number = self.ids.get(prompt_id, 0)
            if self.fail_after is not None and number > self.fail_after:
                return httpx.Response(200, json={
                    prompt_id: {"status": {"status_str": "error", "completed": False}},
                })
            return httpx.Response(200, json={
                prompt_id: {
                    "status": {"status_str": "success", "completed": True},
                    "outputs": {"9": {"images": [{
                        "filename": "out.png", "subfolder": "", "type": "output",
                    }]}},
                },
            })
        if path == "/view":
            return httpx.Response(200, content=png_bytes(size=self.last_size))
        return httpx.Response(404)


class Runtime:
    def has_free_route(self):
        return True

    def chat(self, prompt, *, role=None, max_tokens):
        text = "1. 4 seconds — A lantern on a windowsill.\n2. 6 seconds — Rain drifts across the glass."
        if role == "writer":
            text = "Voiceover: A quiet lamp holds the evening."
        return {
            "text": text, "model_id": "test/free", "resolved_model": "test/actual",
            "routing": {
                "provider_id": "fixture", "role": role, "role_applied": bool(role),
                "role_fallback": False, "targets": [{"provider_id": "fixture", "model": "test/free"}],
            },
            "usage": {"cost": 0}, "latency_ms": 1, "finish_reason": "stop",
        }


def build(tmp_path, fake: FakeComfy):
    studio = StudioService(
        tmp_path / "studio.db", media_dir=tmp_path / "media", render_dir=tmp_path / "renders",
    )
    comfy = ComfyService(
        studio, transport=httpx.MockTransport(fake.handler), sleep=lambda _seconds: None,
    )
    app = FastAPI()
    from studio.api import register_studio_routes

    register_studio_routes(app, studio)
    drafts = ProductionDrafts(studio, Runtime(), comfy=comfy)
    runs = ProductionRuns(drafts)
    register_control_routes(app, studio, drafts, runs, comfy)
    register_draft_routes(app, drafts)
    register_comfy_routes(app, comfy)
    register_production_routes(app, runs)
    project = studio.create_project("Comfy QA")["id"]
    studio.update_project(project, {"width": 320, "height": 180, "fps": 12})
    return TestClient(app, base_url="http://127.0.0.1:8137"), studio, project, comfy, drafts


def wait_job(client: TestClient, job_id: str) -> dict:
    for _ in range(200):
        job = client.get(f"/api/studio/comfy/jobs/{job_id}").json()["job"]
        if job["phase"] in {"done", "failed"}:
            return job
        time.sleep(0.02)
    raise AssertionError("ComfyUI job did not settle")


def start_draft(client: TestClient, project: str) -> dict:
    response = client.post(
        f"/api/studio/projects/{project}/production-draft",
        json={"brief": "A quiet lantern film for the evening.", "parallel": False},
    )
    assert response.status_code == 202, response.text
    return wait_draft(client, project)


def wait_draft(client: TestClient, project: str) -> dict:
    path = f"/api/studio/projects/{project}/production-draft"
    for _ in range(300):
        draft = client.get(path).json()["draft"]
        if draft["status"] in {"done", "failed", "cancelled"}:
            return draft
        time.sleep(0.02)
    raise AssertionError("Draft did not settle")


def test_workflow_uses_only_local_builtin_nodes():
    graph = workflow("blue mountains", "model.safetensors", 42, width=768, height=432, steps=12)
    assert {node["class_type"] for node in graph.values()} == {
        "CheckpointLoaderSimple", "EmptyLatentImage", "CLIPTextEncode", "KSampler",
        "VAEDecode", "SaveImage",
    }
    assert graph["6"]["inputs"]["text"] == "blue mountains"
    assert "8" in graph and graph["5"]["inputs"]["width"] == 768
    assert not any("api" in node["class_type"].lower() for node in graph.values())


@pytest.mark.parametrize("value", [
    "https://example.com:8188", "http://192.168.1.20:8188", "http://127.0.0.1:8188/workflow",
    "http://user:pass@127.0.0.1:8188", "file:///C:/comfy",
])
def test_remote_or_unsafe_comfy_origins_are_rejected(value):
    with pytest.raises(StudioConflict):
        base_url(value)


def test_loopback_origin_is_canonicalised(monkeypatch):
    assert base_url("http://localhost:8190") == "http://127.0.0.1:8190"
    monkeypatch.setenv("FACELESS_COMFY_URL", "http://127.0.0.1:8191")
    assert base_url() == "http://127.0.0.1:8191"


def test_status_reports_server_checkpoints_and_queue(tmp_path):
    fake = FakeComfy(checkpoints=("sd.safetensors", "sdxl.safetensors"))
    client, _studio, _project, _comfy, _drafts = build(tmp_path, fake)

    report = client.get("/api/studio/comfy/status").json()["comfy"]

    assert report["reachable"] is True
    assert report["version"] == "0.9.1"
    assert report["device"] == "CPU"
    assert report["checkpoints"] == ["sd.safetensors", "sdxl.safetensors"]
    assert report["queue"] == {"running": 1, "pending": 0}
    assert "ready" in report["hint"]


def test_status_explains_an_unreachable_server(tmp_path):
    fake = FakeComfy()
    fake.reachable = False
    client, _studio, _project, _comfy, _drafts = build(tmp_path, fake)

    report = client.get("/api/studio/comfy/status").json()["comfy"]

    assert report["reachable"] is False
    assert report["checkpoints"] == []
    assert report["hint"]


def test_blocking_image_route_imports_a_validated_output(tmp_path):
    fake = FakeComfy()
    client, studio, _project, _comfy, _drafts = build(tmp_path, fake)

    response = client.post("/api/studio/comfy/image", json={
        "prompt": "blue mountains at dusk", "checkpoint": "test.safetensors",
        "width": 320, "height": 180, "steps": 8,
    })

    assert response.status_code == 201
    asset = response.json()["asset"]
    assert asset["kind"] == "image"
    assert asset["asset_id"] in {item["asset_id"] for item in studio.list_assets()}
    submitted = fake.prompts[0]["prompt"]
    assert submitted["5"]["inputs"]["width"] == 320
    assert submitted["3"]["inputs"]["steps"] == 8
    assert fake.prompts[0]["client_id"]


def test_job_route_reports_progress_and_finishes_with_an_asset(tmp_path):
    fake = FakeComfy()
    client, studio, _project, _comfy, _drafts = build(tmp_path, fake)

    response = client.post("/api/studio/comfy/jobs", json={
        "prompt": "a lantern on a windowsill", "checkpoint": "test.safetensors",
        "width": 320, "height": 180, "steps": 6,
    })

    assert response.status_code == 202
    job = wait_job(client, response.json()["job"]["id"])
    assert job["phase"] == "done", job
    assert job["asset"]["kind"] == "image"
    assert job["steps"] == 6 and [job["width"], job["height"]] == [320, 176]
    assert [job["asset"]["width"], job["asset"]["height"]] == [320, 176]
    assert job["elapsed_s"] is not None
    assert studio.list_assets()


def test_project_canvas_is_clamped_to_a_generated_image(tmp_path):
    fake = FakeComfy()
    client, studio, _project, _comfy, _drafts = build(tmp_path, fake)

    response = client.post("/api/studio/comfy/jobs", json={
        "prompt": "a tall lantern poster", "checkpoint": "test.safetensors",
        "width": 1080, "height": 1920, "steps": 2,
    })

    assert response.status_code == 202, response.text
    queued = response.json()["job"]
    assert [queued["width"], queued["height"]] == [432, 768]
    job = wait_job(client, queued["id"])
    assert job["phase"] == "done", job
    assert [job["width"], job["height"]] == [432, 768]
    assert [job["asset"]["width"], job["asset"]["height"]] == [432, 768]
    assert fake.prompts[0]["prompt"]["5"]["inputs"]["width"] == 432
    assert studio.list_assets()


def test_wide_project_canvas_is_accepted_and_clamped(tmp_path):
    fake = FakeComfy()
    client, _studio, _project, _comfy, _drafts = build(tmp_path, fake)

    response = client.post("/api/studio/comfy/jobs", json={
        "prompt": "a wide lantern panorama", "checkpoint": "test.safetensors",
        "width": 7680, "height": 1080, "steps": 1,
    })

    assert response.status_code == 202, response.text
    queued = response.json()["job"]
    assert [queued["width"], queued["height"]] == [768, 112]
    assert fake.prompts[0]["prompt"]["5"]["inputs"]["width"] == 768


def test_active_job_cap_rejects_extra_work(tmp_path):
    studio = StudioService(
        tmp_path / "studio.db", media_dir=tmp_path / "media", render_dir=tmp_path / "renders",
    )
    comfy = ComfyService(studio, transport=httpx.MockTransport(lambda _request: httpx.Response(503)))
    comfy._work = lambda _job: None

    for _ in range(4):
        comfy.submit(prompt="a lantern", checkpoint="test.safetensors", steps=1)
    with pytest.raises(StudioConflict, match="active Studio jobs"):
        comfy.submit(prompt="a lantern", checkpoint="test.safetensors", steps=1)
    next(iter(comfy._jobs.values())).phase = "done"
    comfy.submit(prompt="a lantern", checkpoint="test.safetensors", steps=1)


def test_launch_refuses_a_custom_comfy_port(tmp_path):
    studio = StudioService(
        tmp_path / "studio.db", media_dir=tmp_path / "media", render_dir=tmp_path / "renders",
    )
    comfy = ComfyService(
        studio, base="http://127.0.0.1:8199",
        transport=httpx.MockTransport(lambda _request: httpx.Response(503)),
    )

    assert comfy.status()["desktop_launch"] is False
    with pytest.raises(StudioConflict, match="Comfy Desktop starts"):
        comfy.launch()


def test_invalid_checkpoint_is_rejected_before_queueing(tmp_path):
    fake = FakeComfy()
    client, _studio, _project, _comfy, _drafts = build(tmp_path, fake)

    response = client.post("/api/studio/comfy/image", json={
        "prompt": "blue mountains at dusk", "checkpoint": "missing.safetensors",
    })

    assert response.status_code == 409
    assert fake.prompts == []


def test_comfy_storyboard_generates_one_image_per_shot(tmp_path):
    fake = FakeComfy()
    client, _studio, project, _comfy, _drafts = build(tmp_path, fake)
    draft = start_draft(client, project)
    assert draft["status"] == "done"
    timeline = client.get(f"/api/studio/projects/{project}/timeline").json()

    response = client.post(
        f"/api/studio/projects/{project}/production-draft/{draft['id']}/storyboard",
        json={
            "revision": timeline["revision"], "style": "comfy",
            "comfy_checkpoint": "test.safetensors", "comfy_steps": 5,
            "comfy_animate": False,
        },
    )

    assert response.status_code == 201, response.text
    placed = response.json()
    assert placed["shots"] == 2
    assert placed["duration_frames"] == 120
    assert placed["images"] and len(placed["images"]) == 2
    assert placed["warnings"] == []
    timeline = client.get(f"/api/studio/projects/{project}/timeline").json()
    assert len(timeline["clips"]) == 2
    assert all(clip["asset"]["kind"] == "image" for clip in timeline["clips"])
    assert [clip["duration_frames"] for clip in timeline["clips"]] == [48, 72]
    assert len(fake.prompts) == 2
    assert all(
        "Cinematic film still" in request["prompt"]["6"]["inputs"]["text"]
        for request in fake.prompts
    )
    events = client.get(f"/api/studio/projects/{project}/events").json()["events"]
    assert sum(event["kind"] == "comfy_image" for event in events) >= 3


def test_comfy_storyboard_refuses_a_nonempty_timeline_before_generating(tmp_path):
    fake = FakeComfy()
    client, studio, project, _comfy, _drafts = build(tmp_path, fake)
    still = Path(tmp_path / "image.png")
    still.write_bytes(png_bytes("green"))
    asset = studio.import_asset(still, "still.png")
    track = studio.timeline(project)["tracks"][0]
    studio.add_clip(project, track["track_id"], asset["asset_id"], 0, 12)
    draft = start_draft(client, project)
    timeline = client.get(f"/api/studio/projects/{project}/timeline").json()

    response = client.post(
        f"/api/studio/projects/{project}/production-draft/{draft['id']}/storyboard",
        json={
            "revision": timeline["revision"], "style": "comfy",
            "comfy_checkpoint": "test.safetensors",
        },
    )

    assert response.status_code == 409
    assert fake.prompts == []


def test_comfy_storyboard_cleans_up_imports_when_a_later_shot_fails(tmp_path):
    fake = FakeComfy(fail_after=1)
    client, studio, project, _comfy, _drafts = build(tmp_path, fake)
    draft = start_draft(client, project)
    timeline = client.get(f"/api/studio/projects/{project}/timeline").json()

    response = client.post(
        f"/api/studio/projects/{project}/production-draft/{draft['id']}/storyboard",
        json={
            "revision": timeline["revision"], "style": "comfy",
            "comfy_checkpoint": "test.safetensors", "comfy_animate": False,
        },
    )

    assert response.status_code == 409
    assert studio.list_assets() == []
    assert client.get(f"/api/studio/projects/{project}/timeline").json()["clips"] == []


def test_control_tools_use_comfy_for_agents(tmp_path):
    fake = FakeComfy()
    client, _studio, project, _comfy, _drafts = build(tmp_path, fake)
    discovery = client.get("/api/studio/control/tools").json()
    tools = {tool["name"]: tool for tool in discovery["tools"]}
    assert tools["studio.comfy_status"]["permission"] == "project:read"
    assert tools["studio.comfy_image"]["permission"] == "project:write"
    assert tools["studio.comfy_storyboard"]["permission"] == "project:write"
    route = f"/api/studio/projects/{project}/control/call"

    status = client.post(route, json={"name": "studio.comfy_status"})
    assert status.status_code == 200
    assert status.json()["result"]["checkpoints"] == ["test.safetensors"]

    image = client.post(route, json={
        "name": "studio.comfy_image",
        "arguments": {"prompt": "blue mountains", "checkpoint": "test.safetensors", "steps": 4},
    })
    assert image.status_code == 200
    assert image.json()["result"]["asset"]["kind"] == "image"

    draft = start_draft(client, project)
    timeline = client.get(f"/api/studio/projects/{project}/timeline").json()
    placed = client.post(route, json={
        "name": "studio.comfy_storyboard",
        "arguments": {
            "draft_id": draft["id"], "revision": timeline["revision"],
            "checkpoint": "test.safetensors", "steps": 4, "animate": False,
        },
    })
    assert placed.status_code == 200
    result = placed.json()["result"]
    assert result["shots"] == 2
    assert len(result["images"]) == 2
    assert result["warnings"] == []


def test_comfy_storyboard_serializes_per_project(tmp_path):
    fake = FakeComfy()
    client, _studio, project, comfy, drafts = build(tmp_path, fake)
    draft = start_draft(client, project)
    revision = client.get(f"/api/studio/projects/{project}/timeline").json()["revision"]
    started, release = threading.Event(), threading.Event()
    run_generation = comfy._run

    def slow_run(*args, **kwargs):
        started.set()
        assert release.wait(3)
        return run_generation(*args, **kwargs)

    comfy._run = slow_run
    failures: list[Exception] = []

    def run() -> None:
        try:
            drafts.storyboard(
                project, draft["id"], revision, style="comfy", comfy_checkpoint="test.safetensors",
            )
        except Exception as error:  # noqa: BLE001 - surface the worker failure in the assertion
            failures.append(error)

    worker = threading.Thread(target=run)
    worker.start()
    assert started.wait(2)
    with pytest.raises(StudioConflict, match="already running"):
        drafts.storyboard(
            project, draft["id"], revision, style="comfy", comfy_checkpoint="test.safetensors",
        )
    release.set()
    worker.join(10)
    assert not failures
    assert comfy._storyboards == set()
    assert len(client.get(f"/api/studio/projects/{project}/timeline").json()["clips"]) == 2


def test_one_prompt_production_uses_comfy_images(tmp_path):
    fake = FakeComfy()
    client, _studio, project, _comfy, _drafts = build(tmp_path, fake)
    path = f"/api/studio/projects/{project}/production-run"

    response = client.post(path, json={
        "brief": "A quiet lantern film", "revision": 1, "narration": False,
        "image_style": "comfy", "comfy_checkpoint": "test.safetensors",
        "comfy_steps": 4, "comfy_animate": False,
    })

    assert response.status_code == 202, response.text
    run = None
    for _ in range(400):
        run = client.get(path).json()["run"]
        if run["phase"] in {"done", "failed", "cancelled"}:
            break
        time.sleep(0.05)
    assert run["phase"] == "done", run.get("error")
    assert run["video_url"].endswith(".mp4")
    timeline = client.get(f"/api/studio/projects/{project}/timeline").json()
    assert len(timeline["clips"]) == 2
    assert all(clip["asset"]["kind"] == "image" for clip in timeline["clips"])


def test_production_with_comfy_requires_a_checkpoint_and_a_server(tmp_path):
    fake = FakeComfy()
    client, _studio, project, _comfy, _drafts = build(tmp_path, fake)
    path = f"/api/studio/projects/{project}/production-run"
    assert client.post(path, json={
        "brief": "A quiet lantern film", "revision": 1, "image_style": "comfy",
    }).status_code == 409
    fake.reachable = False
    assert client.post(path, json={
        "brief": "A quiet lantern film", "revision": 1, "image_style": "comfy",
        "comfy_checkpoint": "test.safetensors",
    }).status_code == 409
    assert fake.prompts == []


def test_job_reports_a_generation_error(tmp_path):
    fake = FakeComfy(fail_after=0)
    client, studio, _project, _comfy, _drafts = build(tmp_path, fake)

    response = client.post("/api/studio/comfy/jobs", json={
        "prompt": "blue mountains at dusk", "checkpoint": "test.safetensors",
    })

    job = wait_job(client, response.json()["job"]["id"])
    assert job["phase"] == "failed"
    assert "generation error" in job["error"]
    assert studio.list_assets() == []


def test_image_job_rejects_invalid_payloads(tmp_path):
    client, _studio, _project, _comfy, _drafts = build(tmp_path, FakeComfy())
    assert client.post("/api/studio/comfy/jobs", json={
        "prompt": "hi", "checkpoint": "test.safetensors",
    }).status_code == 422
    assert client.post("/api/studio/comfy/jobs", json={
        "prompt": "blue mountains", "checkpoint": "test.safetensors", "width": 10000,
    }).status_code == 422
    assert client.post("/api/studio/comfy/jobs", json={
        "prompt": "blue mountains", "checkpoint": "test.safetensors", "steps": 0,
    }).status_code == 422
    assert client.post("/api/studio/comfy/jobs", json={
        "prompt": "blue mountains", "checkpoint": "test.safetensors",
    }, headers={"Origin": "https://other.invalid"}).status_code == 403
