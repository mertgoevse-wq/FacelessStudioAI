"""Tests für den persistenten Studio-Service."""

from __future__ import annotations

import time

import pytest
from studio.service import StudioConflict, StudioNotFound, StudioService
from timeline.engine import MultitrackTimelineEngine


@pytest.fixture()
def service(tmp_path):
    return StudioService(tmp_path / "studio.db")


def test_create_project_persists_and_seeds_tracks(service):
    project = service.create_project("Testfilm")
    timeline = service.timeline(project["id"])

    assert project["title"] == "Testfilm"
    assert [t["name"] for t in timeline["tracks"]] == ["V1 — Video", "A1 — Voiceover"]
    assert timeline["revision"] == 1
    assert any("angelegt" in event["message"] for event in service.events(project["id"]))


def test_unknown_project_raises(service):
    with pytest.raises(StudioNotFound):
        service.timeline("proj_missing")


def test_clip_operations_increment_revision_and_log_events(service):
    project = service.create_project("Schnitt")
    timeline = service.timeline(project["id"])
    video_track = next(t["track_id"] for t in timeline["tracks"] if t["track_type"] == "video")

    created = service.add_clip(project["id"], video_track, "hero_shot", 0, 150)
    updated = service.update_clip(project["id"], created["clip_id"], {"start_frame": 30, "duration_frames": 120})
    split = service.split_clip(project["id"], created["clip_id"], 60)

    assert updated["clip"]["start_frame"] == 30
    assert updated["clip"]["duration_frames"] == 120
    assert split["left"] == created["clip_id"]
    assert service.timeline(project["id"])["revision"] == 4
    assert len(service.revisions(project["id"])) == 3


def test_clip_can_be_renamed(service):
    project = service.create_project("Rename")
    track = next(t["track_id"] for t in service.timeline(project["id"])["tracks"] if t["track_type"] == "video")
    clip = service.add_clip(project["id"], track, "alt", 0, 90)

    service.update_clip(project["id"], clip["clip_id"], {"asset_id": "  nouveau  "})

    assert service.timeline(project["id"])["clips"][0]["asset_id"] == "nouveau"
    with pytest.raises(StudioConflict):
        service.update_clip(project["id"], clip["clip_id"], {"asset_id": "   "})


def test_invalid_edit_is_rejected_with_conflict(service):
    project = service.create_project("Fehler")
    timeline = service.timeline(project["id"])
    video_track = next(t["track_id"] for t in timeline["tracks"] if t["track_type"] == "video")
    clip = service.add_clip(project["id"], video_track, "a", 0, 100)

    with pytest.raises(StudioConflict):
        service.update_clip(project["id"], clip["clip_id"], {"duration_frames": 0})
    with pytest.raises(StudioConflict):
        service.split_clip(project["id"], clip["clip_id"], 500)


def test_transition_and_overlap_validation(service):
    project = service.create_project("Übergang")
    timeline = service.timeline(project["id"])
    track = next(t["track_id"] for t in timeline["tracks"] if t["track_type"] == "video")
    first = service.add_clip(project["id"], track, "a", 0, 100)
    second = service.add_clip(project["id"], track, "b", 100, 100)
    service.add_transition(project["id"], first["clip_id"], second["clip_id"], "dissolve", 10)

    assert service.timeline(project["id"])["transitions"][0]["duration_frames"] == 10
    service.update_clip(project["id"], second["clip_id"], {"start_frame": 50})
    assert service.timeline(project["id"])["problems"]


def test_render_only_accepts_existing_projects(service):
    with pytest.raises(StudioNotFound):
        service.start_render("proj_missing")


def test_render_produces_a_real_file(service):
    project = service.create_project("Render")
    timeline = service.timeline(project["id"])
    track = next(t["track_id"] for t in timeline["tracks"] if t["track_type"] == "video")
    service.add_clip(project["id"], track, "intro", 0, 60)

    render = service.start_render(project["id"])
    for _ in range(120):
        current = service.get_render(render["id"])
        if current["status"] in {"done", "failed"}:
            break
        time.sleep(0.25)

    assert current["status"] == "done", current.get("error")
    assert current["meta"]["duration_s"] > 1
    assert current["url"].startswith("/studio-media/")
    assert any("Render abgeschlossen" in e["message"] for e in service.events(project["id"]))


def test_manifest_is_real_project_state(service):
    project = service.create_project("Manifest")
    manifest = service.manifest(project["id"])

    assert manifest["project"]["id"] == project["id"]
    assert manifest["timeline"]["project_id"] == project["id"]
    assert "exported_at" in manifest


def test_timeline_roundtrip_preserves_ids():
    timeline = MultitrackTimelineEngine("p")
    track = timeline.add_track("video", "V1")
    clip = timeline.insert_clip(track, "a", 10, 90)
    restored = MultitrackTimelineEngine.from_dict("p", timeline.to_dict())

    assert list(restored.tracks) == [track]
    assert restored.get_clip(clip)["duration_frames"] == 90
    assert restored.clips_on_track(track)[0]["start_frame"] == 10


def test_productions_read_quality_path_and_expose_url(service, tmp_path, monkeypatch):
    import json

    import studio.service as service_module

    manifest = tmp_path / "productions.json"
    manifest.write_text(
        json.dumps(
            {
                "productions": [
                    {
                        "production_id": "demo",
                        "quality": {
                            "path": "artifacts/productions/demo.mp4",
                            "duration_s": 12.5,
                        },
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(service_module, "PRODUCTIONS_DIR", tmp_path)
    (tmp_path / "demo.mp4").write_bytes(b"demo")

    items = service.productions()

    assert items[0]["file"] == "demo.mp4"
    assert items[0]["available"] is True
    assert items[0]["url"] == "/production-media/demo.mp4"
    assert items[0]["duration_s"] == 12.5

    (tmp_path / "demo.mp4").unlink()
    missing = service.productions()

    assert missing[0]["available"] is False
    assert missing[0]["url"] is None
    assert missing[0]["missing_reason"] == "media_not_packaged"


def test_transition_marker_filter_names_transition_and_time_window(service):
    from studio.renderer import transition_marker_filters

    project = service.create_project("Marker")
    track = next(t["track_id"] for t in service.timeline(project["id"])["tracks"] if t["track_type"] == "video")
    first = service.add_clip(project["id"], track, "a", 0, 120)
    second = service.add_clip(project["id"], track, "b", 120, 120)
    service.add_transition(project["id"], first["clip_id"], second["clip_id"], "dissolve", 12)

    engine = MultitrackTimelineEngine.from_dict(
        project["id"], service._timeline(service._connect(), project["id"])[0].to_dict()
    )
    filters = transition_marker_filters(engine)

    assert any("DISSOLVE 12F" in item for item in filters)
    assert any("between(t,3.800,4.200)" in item for item in filters)
