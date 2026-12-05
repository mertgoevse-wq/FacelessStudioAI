"""Verify persistent undo and redo across Studio API sessions."""

from fastapi import FastAPI
from fastapi.testclient import TestClient
from studio.api import register_studio_routes
from studio.service import StudioService


def build(tmp_path):
    studio = StudioService(tmp_path / "studio.db", media_dir=tmp_path / "media", render_dir=tmp_path / "renders")
    app = FastAPI()
    register_studio_routes(app, studio)
    return TestClient(app)


def test_undo_redo_is_persistent_and_new_mutations_drop_redo(tmp_path):
    client = build(tmp_path)
    project = client.post("/api/studio/projects", json={"title": "History"}).json()["project"]
    path = f"/api/studio/projects/{project['id']}"
    before = client.get(path + "/timeline").json()
    assert before["history"] == {"undo": False, "redo": False}
    client.post(path + "/tracks", json={"track_type": "audio", "name": "Score"}).raise_for_status()
    first = client.get(path + "/timeline").json()
    assert first["history"] == {"undo": True, "redo": False}

    restarted = build(tmp_path)
    undo = restarted.post(path + "/timeline/history", json={"direction": "undo", "revision": first["revision"]})
    assert undo.status_code == 200
    after_undo = restarted.get(path + "/timeline").json()
    assert after_undo["tracks"] == before["tracks"]
    assert after_undo["revision"] == first["revision"] + 1
    assert after_undo["history"] == {"undo": False, "redo": True}

    conflict = restarted.post(path + "/timeline/history", json={"direction": "redo", "revision": first["revision"]})
    assert conflict.status_code == 409
    restarted.post(
        path + "/timeline/history", json={"direction": "redo", "revision": after_undo["revision"]},
    ).raise_for_status()
    after_redo = restarted.get(path + "/timeline").json()
    assert after_redo["tracks"] == first["tracks"]
    assert after_redo["history"] == {"undo": True, "redo": False}
    restarted.post(
        path + "/timeline/history", json={"direction": "undo", "revision": after_redo["revision"]},
    ).raise_for_status()
    restarted.post(path + "/tracks", json={"track_type": "video", "name": "Cutaway"}).raise_for_status()
    assert restarted.get(path + "/timeline").json()["history"] == {"undo": True, "redo": False}
    assert any("rückgängig" in event["message"] for event in restarted.get(path + "/events").json()["events"])


def test_rate_change_clears_old_frame_based_history(tmp_path):
    client = build(tmp_path)
    project = client.post("/api/studio/projects", json={"title": "Rate"}).json()["project"]
    path = f"/api/studio/projects/{project['id']}"
    client.post(path + "/tracks", json={"name": "Cutaway"}).raise_for_status()
    client.patch(path, json={"width": 1080, "height": 1920}).raise_for_status()
    assert client.get(path + "/timeline").json()["history"]["undo"]
    client.patch(path, json={"fps": 24}).raise_for_status()
    assert client.get(path + "/timeline").json()["history"] == {"undo": False, "redo": False}


def test_redo_does_not_restore_clips_without_their_source_media(tmp_path, generated_media):
    client = build(tmp_path)
    project = client.post("/api/studio/projects", json={"title": "Missing source"}).json()["project"]
    path = f"/api/studio/projects/{project['id']}"
    asset = client.post(
        "/api/studio/assets?filename=red.mp4", content=generated_media["red"].read_bytes(),
        headers={"Content-Type": "video/mp4"},
    ).json()["asset"]
    track = next(track for track in client.get(path + "/timeline").json()["tracks"] if track["track_type"] == "video")
    edit = client.post(path + "/clips", json={
        "track_id": track["track_id"], "asset_id": asset["asset_id"], "duration_frames": 45,
    }).json()
    undo = client.post(path + "/timeline/history", json={"direction": "undo", "revision": edit["revision"]})
    undo.raise_for_status()
    client.delete(f"/api/studio/assets/{asset['asset_id']}").raise_for_status()
    redo = client.post(path + "/timeline/history", json={"direction": "redo", "revision": undo.json()["revision"]})
    assert redo.status_code == 409
    snapshot = client.get(path + "/timeline").json()
    assert snapshot["clips"] == [] and snapshot["history"]["redo"]
