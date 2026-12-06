"""Verify the project-scoped Studio control protocol."""

import asyncio
import json

from fastapi import FastAPI
from fastapi.testclient import TestClient
from studio.api import register_studio_routes
from studio.control import event_stream, register_control_routes
from studio.production_drafts import ProductionDrafts
from studio.service import StudioService


def build(tmp_path, runtime=None):
    studio = StudioService(tmp_path / "studio.db", media_dir=tmp_path / "media", render_dir=tmp_path / "renders")
    app = FastAPI()
    register_studio_routes(app, studio)
    drafts = ProductionDrafts(studio, runtime) if runtime is not None else None
    register_control_routes(app, studio, drafts)
    project = studio.create_project("Control QA")
    return studio, TestClient(app, base_url="http://127.0.0.1:8137"), project["id"]


def test_control_discovery_and_verified_observation(tmp_path):
    studio, client, project_id = build(tmp_path)
    discovery = client.get("/api/studio/control/tools").json()
    assert discovery["version"] == 1
    names = {tool["name"] for tool in discovery["tools"]}
    assert names == {"studio.get_state", "studio.observe", "studio.verify_action"}
    assert all(tool["permission"] == "project:read" for tool in discovery["tools"])
    route = f"/api/studio/projects/{project_id}/control/call"

    snapshot = client.post(route, json={"name": "studio.get_state"}).json()["result"]
    assert snapshot["project_id"] == project_id
    assert snapshot["title"] == "Control QA"
    assert snapshot["revision"] == studio.timeline(project_id)["revision"]
    assert snapshot["clip_count"] == 0

    event = client.post(route, json={"name": "studio.observe"}).json()["result"]["events"][-1]
    verified = client.post(route, json={
        "name": "studio.verify_action", "arguments": {"event_id": event["id"]},
    }).json()["result"]
    assert verified == {"event": event}

    unrelated = studio.create_project("Different")["id"]
    other_event = studio.events(unrelated)[0]
    assert client.post(route, json={
        "name": "studio.verify_action", "arguments": {"event_id": other_event["id"]},
    }).json()["result"] == {"event": None}
    assert client.post(route, json={"name": "studio.get_state", "arguments": {"project_id": unrelated}}).status_code == 422
    assert client.post(route, json={"name": "shell", "arguments": {}}).status_code == 404
    assert client.post(route, json={"name": "studio.get_state"}, headers={"Origin": "https://other.invalid"}).status_code == 403


def test_event_stream_resumes_after_project_cursor(tmp_path):
    studio, _, project_id = build(tmp_path)
    first = studio.events(project_id)[0]["id"]
    studio.create_project("Other")
    studio.add_track(project_id, "audio", "Cue")

    class OpenRequest:
        async def is_disconnected(self):
            return False

    async def received():
        events = event_stream(studio, OpenRequest(), project_id, first)
        try:
            return await anext(events)
        finally:
            await events.aclose()

    message = asyncio.run(received())
    ident, event_type, payload = message.strip().splitlines()
    data = json.loads(payload.removeprefix("data: "))
    assert event_type == "event: project-event"
    assert data["id"] > first and ident == f"id: {data['id']}"
    assert data["project_id"] == project_id and "Cue" in data["message"]


def test_control_exposes_project_scoped_production_actions(tmp_path):
    class Runtime:
        def has_free_route(self):
            return True

        def chat(self, _prompt, *, role, **_kwargs):
            return {
                "text": "1. 4 seconds — Show a plant.", "model_id": "test/free",
                "routing": {"provider_id": "fixture", "role": role, "role_applied": True},
                "usage": {"cost": 0}, "finish_reason": "stop",
            }

    import time

    studio, client, project_id = build(tmp_path, Runtime())
    tools = {item["name"]: item for item in client.get("/api/studio/control/tools").json()["tools"]}
    assert tools["studio.start_draft"]["permission"] == "project:write"
    assert tools["studio.draft_status"]["permission"] == "project:read"
    route = f"/api/studio/projects/{project_id}/control/call"

    def call(name, **arguments):
        return client.post(route, json={"name": name, "arguments": arguments})

    assert call("studio.start_render", revision=1).status_code == 409
    assert client.post(route, json={
        "name": "studio.start_draft", "arguments": {"brief": "Make a video."},
    }, headers={"Origin": "https://other.invalid"}).status_code == 403
    response = call("studio.start_draft", brief="Make a video about a plant.", parallel=True)
    assert response.status_code == 200
    draft = response.json()["result"]["draft"]
    for _ in range(100):
        result = call("studio.draft_status").json()["result"]["draft"]
        if result["status"] == "done":
            break
        time.sleep(0.02)
    assert result["status"] == "done"
    assert len(result["results"]) == 5
    other_project = studio.create_project("Other")["id"]
    other_place = client.post(route.replace(project_id, other_project), json={
        "name": "studio.place_storyboard", "arguments": {"draft_id": draft["id"], "revision": 1},
    })
    assert other_place.status_code == 409
    placed = call("studio.place_storyboard", draft_id=draft["id"], revision=1)
    assert placed.json()["result"]["revision"] == 2
    assert call("studio.start_render", revision=1).status_code == 409
