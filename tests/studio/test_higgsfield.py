from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient
from PIL import Image
from studio import higgsfield
from studio.service import StudioConflict, StudioService


class FakeSession:
    def snapshot(self) -> dict:
        return {"id": "session", "running": False, "pending": [], "events": []}


class FakeFlow:
    def __init__(self) -> None:
        self.started = False
        self.prompts: list[tuple[str, int, int]] = []

    def status(self) -> dict:
        return {
            "available": True,
            "running": self.started,
            "reason": "",
            "note": "Fake Flow browser",
        }

    def start(self, *, headless: bool = True, url: str = "") -> dict:
        self.started = True
        return self.status()

    def goto(self, url: str, **_kwargs) -> dict:
        return self.status()

    def start_prompt_run(self, prompt: str, *, x: int = 640, y: int = 729) -> str:
        self.prompts.append((prompt, x, y))
        return "run-fixture"

    @property
    def session(self) -> FakeSession:
        return FakeSession()


def _studio(tmp_path: Path) -> StudioService:
    return StudioService(
        tmp_path / "state.db",
        media_dir=tmp_path / "media",
        render_dir=tmp_path / "renders",
    )


def test_catalog_exposes_flow_pollinations_and_camera_recipes():
    report = higgsfield.catalog()
    ids = {item["id"] for item in report["models"]}
    assert {"flow-omni", "pollinations-flux", "pollinations-turbo"} <= ids
    assert {item["id"] for item in report["recipes"]} == {"auto", "angle", "move", "reshoot"}
    assert report["policy"].startswith("strict-zero-cost")


def test_plan_compiles_a_recipe_and_keeps_the_model_settings():
    plan = higgsfield.build_plan(
        prompt="A dark tech desk with five glowing repository cards",
        model_id="pollinations-flux",
        recipe="angle",
        width=1080,
        height=1920,
        seconds=8,
        index=2,
        total=7,
    )
    assert plan["model"]["id"] == "pollinations-flux"
    assert plan["model"]["api_model"] == "flux"
    assert plan["recipe"] == "angle"
    assert "Orbit 30 degrees" in plan["prompt"]
    assert plan["settings"]["aspect"] == "9:16"
    assert plan["route"]["provider"] == "pollinations"
    assert plan["route"]["cost"] == "free"
    assert plan["media"] == []


def test_flow_plan_speaks_the_browser_settings():
    plan = higgsfield.build_plan(
        prompt="A presenter at a dark studio desk",
        model_id="flow-omni",
        recipe="move",
        width=1080,
        height=1920,
        seconds=8,
    )
    assert plan["prompt"].startswith("Create one 8-second 9:16 shot at 720p native.")
    assert "Slow dolly-in" in plan["prompt"]
    assert plan["route"]["provider"] == "google-flow"


def test_plan_rejects_an_unknown_model_and_look():
    with pytest.raises(StudioConflict, match="Unknown Open-Higgsfield model"):
        higgsfield.build_plan(prompt="A valid prompt", model_id="missing")
    with pytest.raises(StudioConflict, match="Unknown film look"):
        higgsfield.build_plan(
            prompt="A valid prompt", model_id="pollinations-flux", look="missing",
        )


def test_pollinations_url_carries_the_requested_canvas_and_seed():
    url = higgsfield.pollinations_url(
        "A dark studio", width=720, height=1280, seed=42, model="flux",
    )
    assert url.startswith("https://image.pollinations.ai/prompt/")
    assert "width=720" in url
    assert "height=1280" in url
    assert "seed=42" in url
    assert "nologo=true" in url


def test_local_recipe_animation_writes_a_readable_vertical_clip(tmp_path):
    still = tmp_path / "still.png"
    Image.new("RGB", (720, 1280), (18, 28, 38)).save(still)
    output = tmp_path / "move.mp4"
    result = higgsfield.animate_still(
        still, output, width=360, height=640, fps=12, seconds=1.2, recipe="move",
    )
    assert output.is_file()
    assert result["frames"] == 14
    probe = json.loads(
        subprocess.run(
            [
                "ffprobe", "-v", "error", "-print_format", "json",
                "-show_streams", "-show_format", str(output),
            ],
            capture_output=True, text=True, check=True,
        ).stdout
    )
    video = next(item for item in probe["streams"] if item["codec_type"] == "video")
    assert (video["width"], video["height"]) == (360, 640)
    assert 1.0 <= float(probe["format"]["duration"]) <= 1.5


def test_routes_plan_flow_and_refuse_flow_for_a_still(tmp_path):
    studio = _studio(tmp_path)
    app = FastAPI()

    @app.exception_handler(StudioConflict)
    async def conflict(_request, error: StudioConflict) -> JSONResponse:
        return JSONResponse({"detail": str(error)}, status_code=409)

    flow = FakeFlow()
    higgsfield.register_higgsfield_routes(
        app, studio=studio, flow=flow, provider_service=None,
    )
    headers = {"Origin": "http://127.0.0.1:8142"}
    with TestClient(app, base_url="http://127.0.0.1:8142") as client:
        catalog = client.get("/api/studio/higgsfield/catalog", headers=headers)
        assert catalog.status_code == 200
        assert "flow-omni" in {item["id"] for item in catalog.json()["models"]}

        body = {
            "prompt": "A presenter explains five GitHub repositories",
            "model": "pollinations-flux",
            "recipe": "auto",
            "width": 1080,
            "height": 1920,
            "seconds": 8,
        }
        planned = client.post(
            "/api/studio/higgsfield/plan", json=body, headers=headers,
        )
        assert planned.status_code == 200, planned.text
        assert planned.json()["plan"]["recipe"] in {"angle", "move", "reshoot"}

        flow_body = {**body, "model": "flow-omni"}
        submitted = client.post(
            "/api/studio/higgsfield/flow", json=flow_body, headers=headers,
        )
        assert submitted.status_code == 200, submitted.text
        assert flow.started is True
        assert len(flow.prompts) == 1
        assert flow.prompts[0][0].startswith("Create one 8-second")

        refused = client.post(
            "/api/studio/higgsfield/flow", json=body, headers=headers,
        )
        assert refused.status_code == 409

        still_refused = client.post(
            "/api/studio/higgsfield/generate", json=flow_body, headers=headers,
        )
        assert still_refused.status_code == 409
