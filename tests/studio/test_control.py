"""Verify the project-scoped Studio control protocol."""

import asyncio
import json

from fastapi import FastAPI
from fastapi.testclient import TestClient
from studio.api import register_studio_routes
from studio.control import event_stream, register_control_routes
from studio.service import StudioService


def build(tmp_path):
    studio = StudioService(tmp_path / "studio.db", media_dir=tmp_path / "media", render_dir=tmp_path / "renders")
    app = FastAPI()
    register_studio_routes(app, studio)
    register_control_routes(app, studio)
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
