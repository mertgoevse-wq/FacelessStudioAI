"""Tests für den persistenten Studio-Service."""

from __future__ import annotations

import shutil
import time

import pytest
from studio.service import StudioConflict, StudioNotFound, StudioService
from timeline.engine import MultitrackTimelineEngine


@pytest.fixture()
def service(tmp_path):
    return StudioService(
        tmp_path / "studio.db", media_dir=tmp_path / "media", render_dir=tmp_path / "renders"
    )


@pytest.fixture()
def sample_asset(service, generated_media, tmp_path):
    copy = tmp_path / "upload_red.mp4"
    shutil.copy2(generated_media["red"], copy)
    return service.import_asset(copy, "red.mp4")


@pytest.fixture()
def sample_audio(service, generated_media, tmp_path):
    copy = tmp_path / "upload_tone.m4a"
    shutil.copy2(generated_media["tone"], copy)
    return service.import_asset(copy, "tone.m4a")


def test_create_project_persists_and_seeds_tracks(service):
    project = service.create_project("Testfilm")
    timeline = service.timeline(project["id"])

    assert project["title"] == "Testfilm"
    assert [t["name"] for t in timeline["tracks"]] == ["V1 — Bild", "A1 — Ton"]
    assert timeline["revision"] == 1
    assert any("angelegt" in event["message"] for event in service.events(project["id"]))


def test_unknown_project_raises(service):
    with pytest.raises(StudioNotFound):
        service.timeline("proj_missing")


def test_clip_operations_increment_revision_and_log_events(service, sample_audio):
    project = service.create_project("Schnitt")
    timeline = service.timeline(project["id"])
    audio_track = next(t["track_id"] for t in timeline["tracks"] if t["track_type"] == "audio")

    created = service.add_clip(project["id"], audio_track, sample_audio["asset_id"], 0, 90)
    updated = service.update_clip(
        project["id"], created["clip_id"], {"start_frame": 10, "duration_frames": 60}
    )
    split = service.split_clip(project["id"], created["clip_id"], 30)

    assert updated["clip"]["start_frame"] == 10
    assert updated["clip"]["duration_frames"] == 60
    assert split["left"] == created["clip_id"]
    assert service.timeline(project["id"])["revision"] == 4
    assert len(service.revisions(project["id"])) == 3


def test_invalid_edit_is_rejected_with_conflict(service, sample_asset):
    project = service.create_project("Fehler")
    timeline = service.timeline(project["id"])
    video_track = next(t["track_id"] for t in timeline["tracks"] if t["track_type"] == "video")
    clip = service.add_clip(project["id"], video_track, sample_asset["asset_id"], 0, 30)

    with pytest.raises(StudioConflict):
        service.update_clip(project["id"], clip["clip_id"], {"duration_frames": 0})
    with pytest.raises(StudioConflict):
        service.split_clip(project["id"], clip["clip_id"], 500)
    with pytest.raises(StudioConflict):
        service.update_clip(project["id"], clip["clip_id"], {"source_in_frame": 55})


def test_replace_visual_preserves_edit_and_undo(service, sample_asset, sample_audio, tmp_path):
    from PIL import Image

    project = service.create_project("Storyboard")["id"]
    video_track = service.timeline(project)["tracks"][0]["track_id"]
    card_file = tmp_path / "card.png"
    Image.new("RGB", (160, 90), "blue").save(card_file)
    card = service.import_asset(card_file, card_file.name)["asset_id"]
    first = service.add_clip(project, video_track, card, 0, 25)["clip_id"]
    second = service.add_clip(project, video_track, card, 25, 30)["clip_id"]
    service.add_transition(project, first, second, "dissolve", 8)
    timeline = service.timeline(project)
    revision = timeline["revision"]
    with pytest.raises(StudioConflict, match="sequence changed"):
        service.replace_visual(project, first, sample_asset["asset_id"], revision - 1, 0)
    with pytest.raises(StudioConflict, match="image or video"):
        service.replace_visual(project, first, sample_audio["asset_id"], revision, 0)
    with pytest.raises(StudioConflict, match="Clip überschreitet"):
        service.replace_visual(project, first, sample_asset["asset_id"], revision, 1000)
    result = service.replace_visual(project, first, sample_asset["asset_id"], revision, 5)
    assert result["revision"] == revision + 1
    assert result["clip"]["clip_id"] == first
    assert result["clip"]["source_in_frame"] == 5
    assert result["clip"]["start_frame"] == 0 and result["clip"]["duration_frames"] == 25
    assert service.timeline(project)["transitions"] == timeline["transitions"]
    service.restore_timeline(project, "undo", result["revision"])
    assert service.timeline(project)["clips"][0]["asset_id"] == card


def test_transition_requires_abutting_clips_and_overlap_is_reported(service, sample_asset):
    project = service.create_project("Übergang")
    timeline = service.timeline(project["id"])
    track = next(t["track_id"] for t in timeline["tracks"] if t["track_type"] == "video")
    first = service.add_clip(project["id"], track, sample_asset["asset_id"], 0, 30)
    second = service.add_clip(project["id"], track, sample_asset["asset_id"], 40, 20)
    with pytest.raises(StudioConflict, match="aneinanderliegende"):
        service.add_transition(project["id"], first["clip_id"], second["clip_id"], "dissolve", 10)

    service.update_clip(project["id"], second["clip_id"], {"start_frame": 30})
    service.add_transition(project["id"], first["clip_id"], second["clip_id"], "dissolve", 10)
    assert service.timeline(project["id"])["transitions"][0]["duration_frames"] == 10
    assert service.timeline(project["id"])["render_duration_frames"] == 40

    service.update_clip(project["id"], second["clip_id"], {"start_frame": 20})
    assert service.timeline(project["id"])["problems"]


def test_render_only_accepts_existing_projects(service):
    with pytest.raises(StudioNotFound):
        service.start_render("proj_missing")


def test_render_produces_a_real_file(service, sample_asset):
    project = service.create_project("Render")
    timeline = service.timeline(project["id"])
    track = next(t["track_id"] for t in timeline["tracks"] if t["track_type"] == "video")
    service.add_clip(project["id"], track, sample_asset["asset_id"], 0, 30)

    render = service.start_render(project["id"])
    current = render
    for _ in range(160):
        current = service.get_render(render["id"])
        if current["status"] in {"done", "failed"}:
            break
        time.sleep(0.25)

    assert current["status"] == "done", current.get("error")
    assert current["meta"]["duration_s"] > 0.8
    assert current["meta"]["width"] == 1920
    assert current["meta"]["clips"] == 1
    assert current["url"].startswith("/studio-media/")
    assert any("Render abgeschlossen" in e["message"] for e in service.events(project["id"]))


def test_asset_lifecycle_and_usage_guard(service, sample_asset):
    project = service.create_project("Assets")
    timeline = service.timeline(project["id"])
    track = next(t["track_id"] for t in timeline["tracks"] if t["track_type"] == "video")
    clip = service.add_clip(project["id"], track, sample_asset["asset_id"], 0, 20)

    assert service.list_assets()[0]["sha256"] == sample_asset["sha256"]
    with pytest.raises(StudioConflict, match="verwendet"):
        service.delete_asset(sample_asset["asset_id"])

    service.delete_clip(project["id"], clip["clip_id"])
    service.delete_asset(sample_asset["asset_id"])
    assert service.list_assets() == []
    assert not any(service.media_dir.iterdir())


def test_manifest_is_real_project_state(service):
    project = service.create_project("Manifest")
    manifest = service.manifest(project["id"])

    assert manifest["project"]["id"] == project["id"]
    assert manifest["timeline"]["project_id"] == project["id"]
    assert "exported_at" in manifest


def test_timeline_roundtrip_preserves_ids_and_source_in():
    timeline = MultitrackTimelineEngine("p")
    track = timeline.add_track("video", "V1")
    clip = timeline.insert_clip(track, "a", 10, 90, source_in_frame=15, gain_db=-4)
    restored = MultitrackTimelineEngine.from_dict("p", timeline.to_dict())

    assert list(restored.tracks) == [track]
    assert restored.get_clip(clip)["duration_frames"] == 90
    assert restored.get_clip(clip)["source_in_frame"] == 15
    assert restored.get_clip(clip)["gain_db"] == -4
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
    assert items[0]["declared_path"] == "artifacts/productions/demo.mp4"
    assert items[0]["available"] is True
    assert items[0]["url"] == "/production-media/demo.mp4"
    assert items[0]["duration_s"] == 12.5

    (tmp_path / "demo.mp4").unlink()
    missing = service.productions()

    assert missing[0]["available"] is False
    assert missing[0]["url"] is None
    assert missing[0]["missing_reason"] == "media_not_packaged"
