"""API tests for the studio media upload and timeline routes."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient
from studio.api import register_studio_routes
from studio.service import StudioService


def _client(tmp_path) -> TestClient:
    app = FastAPI()
    service = StudioService(
        tmp_path / "studio.db", media_dir=tmp_path / "media", render_dir=tmp_path / "renders"
    )
    register_studio_routes(app, service)
    return TestClient(app)


def test_raw_upload_imports_probed_asset(tmp_path, generated_media):
    client = _client(tmp_path)
    payload = generated_media["red"].read_bytes()

    response = client.post(
        "/api/studio/assets?filename=hero.mp4",
        content=payload,
        headers={"Content-Type": "video/mp4"},
    )

    assert response.status_code == 200, response.text
    asset = response.json()["asset"]
    assert asset["kind"] == "video"
    assert asset["duration_s"] == 2.0
    assert asset["width"] == 320
    assert asset["sha256"]
    listed = client.get("/api/studio/assets").json()
    assert listed["count"] == 1


def test_upload_rejects_unknown_suffix(tmp_path):
    client = _client(tmp_path)
    response = client.post(
        "/api/studio/assets?filename=notes.txt", content=b"hello", headers={"Content-Type": "text/plain"}
    )
    assert response.status_code == 409


def test_recent_project_activity_keeps_the_newest_events(tmp_path):
    client = _client(tmp_path)
    project = client.post("/api/studio/projects", json={"title": "Activity"}).json()["project"]
    path = f"/api/studio/projects/{project['id']}"
    for number in range(101):
        response = client.patch(path, json={"title": f"Activity {number}"})
        assert response.status_code == 200
    client.post("/api/studio/projects", json={"title": "Different sequence"})

    initial = client.get(f"{path}/events").json()["events"]
    recent = client.get(f"{path}/events", params={"recent": True}).json()["events"]
    assert len(initial) == len(recent) == 100
    assert recent[:98] == initial[2:]
    assert all(event["project_id"] == project["id"] for event in recent)
    assert client.get(
        f"{path}/events", params={"since_id": recent[-2]["id"], "recent": True}
    ).json()["events"] == recent[-1:]


def test_asset_is_resolved_in_timeline_and_gain_updates(tmp_path, generated_media):
    client = _client(tmp_path)
    asset = client.post(
        "/api/studio/assets?filename=red.mp4",
        content=generated_media["red"].read_bytes(),
        headers={"Content-Type": "video/mp4"},
    ).json()["asset"]
    project = client.post(
        "/api/studio/projects", json={"title": "API", "width": 320, "height": 180, "fps": 30}
    ).json()["project"]
    timeline = client.get(f"/api/studio/projects/{project['id']}/timeline").json()
    track = next(item["track_id"] for item in timeline["tracks"] if item["track_type"] == "video")
    clip = client.post(
        f"/api/studio/projects/{project['id']}/clips",
        json={
            "track_id": track,
            "asset_id": asset["asset_id"],
            "start_frame": 0,
            "duration_frames": 30,
        },
    ).json()

    patched = client.patch(
        f"/api/studio/projects/{project['id']}/clips/{clip['clip_id']}",
        json={"gain_db": -6.0, "source_in_frame": 15},
    )
    assert patched.status_code == 200, patched.text
    assert patched.json()["clip"]["gain_db"] == -6.0
    resolved = client.get(f"/api/studio/projects/{project['id']}/timeline").json()
    assert resolved["clips"][0]["asset"]["asset_id"] == asset["asset_id"]
    assert resolved["clips"][0]["asset_missing"] is False

    conflict = client.delete(f"/api/studio/assets/{asset['asset_id']}")
    assert conflict.status_code == 409


def test_project_canvas_can_be_changed_before_editing(tmp_path):
    client = _client(tmp_path)
    project = client.post("/api/studio/projects", json={"title": "Canvas"}).json()["project"]
    updated = client.patch(
        f"/api/studio/projects/{project['id']}",
        json={"width": 1080, "height": 1920, "title": "Vertical"},
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["project"]["width"] == 1080
    assert updated.json()["project"]["title"] == "Vertical"
