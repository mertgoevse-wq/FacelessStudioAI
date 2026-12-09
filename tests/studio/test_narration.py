"""Verify local narrator text, SAPI audio import and undoable placement."""

from __future__ import annotations

import shutil
import time
import wave
from functools import partial
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient
from PIL import Image
from studio.api import register_studio_routes
from studio.control import register_control_routes
from studio.narration import NarrationError, clean_script, narrator_text
from studio.production_drafts import ProductionDrafts, register_draft_routes
from studio.service import StudioService

WRITER = "Open on a quiet harbour at dawn.\nThe water holds the light."


class InstantRuntime:
    def has_free_route(self):
        return True

    def chat(self, prompt, *, role=None, provider_ids=None, max_tokens):
        provider = provider_ids[0] if provider_ids else "fixture"
        return {
            "text": WRITER if role == "writer" else "A steady wide shot.",
            "model_id": "test/free",
            "resolved_model": "test/actual",
            "routing": {
                "provider_id": provider, "role": role, "role_applied": bool(role),
                "role_fallback": False, "targets": [],
            },
            "usage": {"cost": 0},
            "latency_ms": 1,
            "finish_reason": "stop",
        }


def write_wav(text: str, output: str | Path, *, voice=None, rate=155, seconds: float = 2.0) -> None:
    with wave.open(str(output), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(48000)
        handle.writeframes(b"\x00\x00" * int(48000 * seconds))


def build(tmp_path, *, runtime=None, narrator=write_wav):
    studio = StudioService(
        tmp_path / "studio.db", media_dir=tmp_path / "media", render_dir=tmp_path / "renders",
    )
    drafts = ProductionDrafts(studio, runtime or InstantRuntime(), narrator=narrator)
    app = FastAPI()
    register_studio_routes(app, studio)
    register_draft_routes(app, drafts)
    register_control_routes(app, studio, drafts)
    project = studio.create_project("Narration QA", fps=30)["id"]
    return studio, TestClient(app, base_url="http://127.0.0.1:8137"), drafts, project


def run_draft(client, project) -> dict:
    path = f"/api/studio/projects/{project}/production-draft"
    assert client.post(path, json={"brief": "A quiet harbour film.", "parallel": False}).status_code == 202
    for _ in range(500):
        draft = client.get(path).json()["draft"]
        if draft["status"] in {"done", "failed", "cancelled"}:
            return draft
        time.sleep(0.01)
    raise AssertionError("Draft did not settle")


def add_picture(studio, project, tmp_path, frames=60) -> dict:
    picture = tmp_path / "frame.png"
    Image.new("RGB", (320, 180), "#224455").save(picture)
    asset = studio.import_asset(picture, "frame.png")
    track = next(item for item in studio.timeline(project)["tracks"] if item["track_type"] == "video")
    studio.add_clip(project, track["track_id"], asset["asset_id"], 0, frames)
    return asset


def test_narrator_text_prefers_the_writer_voiceover_without_labels():
    draft = {"results": [{"role": "writer", "text": (
        "**Hook:** 0:00–0:03 A quiet coast.\n- Then the water.\n\n"
        "Voiceover (12 words):\nRain streaks the glass. A blanket lies folded.\n\n"
        "Title card:\nNightline"
    )}]}
    assert narrator_text(draft) == "Rain streaks the glass. A blanket lies folded."


def test_narrator_text_falls_back_to_the_whole_script_and_cleans_timecodes():
    draft = {"results": [{"role": "writer", "text": (
        "[0:00-0:04] Warm light.\n[0:04-0:08] A loaf.\udc9d"
    )}]}
    assert narrator_text(draft) == "Warm light.\nA loaf."


def test_narrator_text_uses_inline_spoken_dialogue_from_timed_shots():
    draft = {"results": [{"role": "writer", "text": (
        "Hook: The coast turns blue.\n"
        "00:00.000–00:02.333 — Shot 1: wide coast; silent.\n"
        "00:02.333–00:07.000 — Shot 2: copper light; VO: “The last light stays on.”\n"
        '00:07.000–00:08.000 — Shot 3: fade out; Narration: "Until morning."'
    )}]}
    assert narrator_text(draft) == "The last light stays on.\nUntil morning."


def test_timed_voiceover_section_excludes_title_and_takeaway():
    draft = {"results": [{"role": "writer", "text": (
        "00:00–00:03 Title card: KI-Router bei Limit\n"
        "00:03–00:45 Voiceover: Ein Router übernimmt den Arbeitsstand.\n"
        "00:45–00:50 Title card: Kurze Übergabe"
    )}]}
    assert narrator_text(draft) == "Ein Router übernimmt den Arbeitsstand."


def test_multiple_timed_voiceover_blocks_skip_intervening_visual_instructions():
    draft = {"results": [{"role": "writer", "text": (
        "**00:00–00:06**\n**Bild:** Ein Diagramm erscheint.\n"
        "**Voiceover:** Heute geht es ums Projekt.\n"
        "**00:06–00:12**\n**Bild:** Langsam zoomen.\n"
        "**Voiceover:** Hier ist ein Beispiel."
    )}]}
    assert narrator_text(draft) == "Heute geht es ums Projekt.\nHier ist ein Beispiel."


def test_clean_script_removes_a_labeled_timecode_before_the_label():
    text = clean_script("NARRATOR (00:00\u20130:02): Stille Hafenabende.")
    bold = clean_script("**Opening Hook (0:00\u20130:02):** Stille Hafenabende.")

    assert text == "Stille Hafenabende."
    assert bold == "Stille Hafenabende."


def test_clean_script_keeps_csharp_and_strips_german_labels():
    assert clean_script("Das ist C# und F#.") == "Das ist C# und F#."
    assert clean_script("Sprecher: Der Hafen liegt still.") == "Der Hafen liegt still."
    assert clean_script("Erzähler: Ein letztes Boot zieht vorbei.") == "Ein letztes Boot zieht vorbei."
    assert clean_script("Szene 3: Über den Dächern wird das Licht weicher.") == (
        "Über den Dächern wird das Licht weicher."
    )
    assert clean_script("Sprecher: Der Hafen liegt still. Erzähler: Ein Boot.") == (
        "Der Hafen liegt still. Ein Boot."
    )
    assert clean_script("# Überschrift\nDer Hafen liegt still.") == "Überschrift\nDer Hafen liegt still."


def test_narration_is_imported_placed_once_and_undoes_in_one_step(tmp_path):
    studio, client, _drafts, project = build(tmp_path)
    picture = add_picture(studio, project, tmp_path)
    draft = run_draft(client, project)
    assert "quiet harbour" in draft["narration"]["text"]
    assert draft["narration"]["asset_id"] is None

    before = studio.timeline(project)
    path = f"/api/studio/projects/{project}/production-draft/{draft['id']}/narration"
    response = client.post(path, json={"revision": before["revision"], "text": "Edited narrator line."})

    assert response.status_code == 201, response.text
    created = response.json()
    assert created["text"] == "Edited narrator line."
    assert created["asset"]["kind"] == "audio"
    assert created["asset"]["duration_s"] == 2.0
    assert created["duration_frames"] == 60
    assert created["trimmed_frames"] == 0
    assert created["created_track"] is False

    after = studio.timeline(project)
    assert after["revision"] == before["revision"] + 1
    assert after["duration_frames"] == 60
    clip = next(item for item in after["clips"] if item["clip_id"] == created["clip_id"])
    assert clip["start_frame"] == 0 and clip["duration_frames"] == 60
    assert clip["asset"]["kind"] == "audio"
    source = next(item for item in after["clips"] if item["clip_id"] != created["clip_id"])
    assert source["asset_id"] == picture["asset_id"]
    assert (source["start_frame"], source["duration_frames"]) == (0, 60)

    refreshed = client.get(f"/api/studio/projects/{project}/production-draft").json()["draft"]
    assert refreshed["narration"]["text"] == "Edited narrator line."
    assert refreshed["narration"]["clip_id"] == created["clip_id"]
    assert any(item["asset_id"] == created["asset"]["asset_id"] for item in studio.list_assets())

    undone = client.post(
        f"/api/studio/projects/{project}/timeline/history",
        json={"direction": "undo", "revision": after["revision"]},
    )
    assert undone.status_code == 200
    restored = studio.timeline(project)
    assert [item["clip_id"] for item in restored["clips"]] == [source["clip_id"]]
    assert restored["history"]["redo"] is True
    redone = client.post(
        f"/api/studio/projects/{project}/timeline/history",
        json={"direction": "redo", "revision": restored["revision"]},
    )
    assert redone.status_code == 200
    assert len(studio.timeline(project)["clips"]) == 2


def test_narration_extends_a_single_still_to_the_voiceover(tmp_path):
    studio, client, _drafts, project = build(tmp_path)
    add_picture(studio, project, tmp_path, frames=30)
    draft = run_draft(client, project)
    before = studio.timeline(project)

    created = client.post(
        f"/api/studio/projects/{project}/production-draft/{draft['id']}/narration",
        json={"revision": before["revision"], "text": "This line is deliberately longer than the cut."},
    ).json()

    assert created["fit"] == {"from_frames": 30, "to_frames": 60}
    assert created["fit_skipped"] is None
    assert created["duration_frames"] == 60
    assert created["trimmed_frames"] == 0
    after = studio.timeline(project)
    assert after["duration_frames"] == after["render_duration_frames"] == 60
    picture = next(item for item in after["clips"] if item["asset"]["kind"] == "image")
    assert (picture["start_frame"], picture["duration_frames"]) == (0, 60)

    undone = client.post(
        f"/api/studio/projects/{project}/timeline/history",
        json={"direction": "undo", "revision": after["revision"]},
    )
    assert undone.status_code == 200
    restored = studio.timeline(project)
    assert restored["duration_frames"] == 30
    assert [(item["start_frame"], item["duration_frames"]) for item in restored["clips"]] == [(0, 30)]


def test_narration_retimes_every_shot_of_a_straight_cut_picture(tmp_path):
    studio, client, _drafts, project = build(tmp_path)
    first = add_picture(studio, project, tmp_path, frames=48)
    second_path = tmp_path / "second.png"
    Image.new("RGB", (320, 180), "#553311").save(second_path)
    second = studio.import_asset(second_path, "second.png")
    track = next(item for item in studio.timeline(project)["tracks"] if item["track_type"] == "video")
    studio.add_clip(project, track["track_id"], second["asset_id"], 48, 72)
    draft = run_draft(client, project)
    before = studio.timeline(project)

    created = client.post(
        f"/api/studio/projects/{project}/production-draft/{draft['id']}/narration",
        json={"revision": before["revision"], "text": "Two shots, one two-second voiceover."},
    ).json()

    assert created["fit"] == {"from_frames": 120, "to_frames": 60}
    assert created["trimmed_frames"] == 0
    after = studio.timeline(project)
    assert [item["duration_frames"] for item in after["clips"] if item["asset"]["kind"] == "image"] == [24, 36]
    assert [item["start_frame"] for item in after["clips"] if item["asset"]["kind"] == "image"] == [0, 24]
    assert after["duration_frames"] == 60
    assert first["asset_id"] in {item["asset_id"] for item in after["clips"]}


def test_narration_keeps_a_hand_edited_cut_and_trims_the_voiceover(tmp_path):
    studio, client, _drafts, project = build(tmp_path, narrator=partial(write_wav, seconds=3.0))
    add_picture(studio, project, tmp_path, frames=30)
    late_path = tmp_path / "late.png"
    Image.new("RGB", (320, 180), "#331155").save(late_path)
    late = studio.import_asset(late_path, "late.png")
    track = next(item for item in studio.timeline(project)["tracks"] if item["track_type"] == "video")
    studio.add_clip(project, track["track_id"], late["asset_id"], 45, 30)
    draft = run_draft(client, project)
    before = studio.timeline(project)

    created = client.post(
        f"/api/studio/projects/{project}/production-draft/{draft['id']}/narration",
        json={"revision": before["revision"], "text": "A three-second line over a gapped picture."},
    ).json()

    assert created["fit"] is None
    assert created["fit_skipped"]
    assert created["duration_frames"] == 75
    assert created["trimmed_frames"] == 15
    after = studio.timeline(project)
    video = [(item["start_frame"], item["duration_frames"]) for item in after["clips"] if item["asset"]["kind"] == "image"]
    audio = [(item["start_frame"], item["duration_frames"]) for item in after["clips"] if item["asset"]["kind"] == "audio"]
    assert video == [(0, 30), (45, 30)]
    assert audio == [(0, 75)]


def test_narration_on_an_empty_sequence_reports_no_skipped_fit(tmp_path):
    studio, client, _drafts, project = build(tmp_path)
    draft = run_draft(client, project)

    created = client.post(
        f"/api/studio/projects/{project}/production-draft/{draft['id']}/narration",
        json={"revision": studio.timeline(project)["revision"], "text": "A line without a picture."},
    ).json()

    assert created["fit"] is None
    assert created["fit_skipped"] is None
    assert created["duration_frames"] == created["sequence_frames"] == 60


def test_narration_retimes_the_picture_even_when_a_music_bed_is_longer(tmp_path):
    studio, client, _drafts, project = build(tmp_path)
    add_picture(studio, project, tmp_path, frames=120)
    bed_path = tmp_path / "long_bed.wav"
    write_wav("", bed_path, seconds=5.0)
    music = studio.import_asset(bed_path, "long_bed.wav")
    audio_track = next(item for item in studio.timeline(project)["tracks"] if item["track_type"] == "audio")
    studio.add_clip(project, audio_track["track_id"], music["asset_id"], 0, 150)
    draft = run_draft(client, project)

    created = client.post(
        f"/api/studio/projects/{project}/production-draft/{draft['id']}/narration",
        json={"revision": studio.timeline(project)["revision"], "text": "Two seconds over a longer bed."},
    ).json()

    assert created["fit"] == {"from_frames": 120, "to_frames": 60}
    assert created["sequence_frames"] == 150
    assert created["trimmed_frames"] == 0
    after = studio.timeline(project)
    picture = next(item for item in after["clips"] if item["asset"]["kind"] == "image")
    assert (picture["start_frame"], picture["duration_frames"]) == (0, 60)


def test_narration_does_not_report_a_retime_for_a_longer_music_bed(tmp_path):
    studio, client, _drafts, project = build(tmp_path, narrator=partial(write_wav, seconds=4.0))
    add_picture(studio, project, tmp_path, frames=120)
    bed_path = tmp_path / "bed.wav"
    write_wav("", bed_path, seconds=5.0)
    music = studio.import_asset(bed_path, "bed.wav")
    audio_track = next(item for item in studio.timeline(project)["tracks"] if item["track_type"] == "audio")
    studio.add_clip(project, audio_track["track_id"], music["asset_id"], 0, 150)
    draft = run_draft(client, project)
    before = studio.timeline(project)

    created = client.post(
        f"/api/studio/projects/{project}/production-draft/{draft['id']}/narration",
        json={"revision": before["revision"], "text": "Four seconds over an already longer bed."},
    ).json()

    assert created["fit"] is None
    assert created["fit_skipped"] is None
    assert created["trimmed_frames"] == 0
    assert created["sequence_frames"] == 150
    after = studio.timeline(project)
    picture = next(item for item in after["clips"] if item["asset"]["kind"] == "image")
    assert (picture["start_frame"], picture["duration_frames"]) == (0, 120)


def test_narration_keeps_a_motion_shot_that_cannot_stretch(tmp_path, generated_media):
    studio, client, _drafts, project = build(tmp_path, narrator=partial(write_wav, seconds=3.0))
    source = tmp_path / "upload_red.mp4"
    shutil.copy(generated_media["red"], source)
    video = studio.import_asset(source, "red.mp4")
    track = next(item for item in studio.timeline(project)["tracks"] if item["track_type"] == "video")
    studio.add_clip(project, track["track_id"], video["asset_id"], 0, 60)
    draft = run_draft(client, project)
    before = studio.timeline(project)

    created = client.post(
        f"/api/studio/projects/{project}/production-draft/{draft['id']}/narration",
        json={"revision": before["revision"], "text": "Three seconds over a two-second shot."},
    ).json()

    assert created["fit"] is None
    assert "motion shot" in created["fit_skipped"]
    assert created["duration_frames"] == 60
    assert created["trimmed_frames"] == 30
    after = studio.timeline(project)
    picture = next(item for item in after["clips"] if item["asset"]["kind"] == "video")
    assert (picture["start_frame"], picture["duration_frames"]) == (0, 60)


def test_narration_uses_a_free_audio_track_and_keeps_existing_sound(tmp_path):
    studio, client, _drafts, project = build(tmp_path)
    add_picture(studio, project, tmp_path, frames=60)
    sound = tmp_path / "bed.wav"
    write_wav("", sound, seconds=1.0)
    music = studio.import_asset(sound, "bed.wav")
    audio_track = next(item for item in studio.timeline(project)["tracks"] if item["track_type"] == "audio")
    studio.add_clip(project, audio_track["track_id"], music["asset_id"], 0, 30)
    draft = run_draft(client, project)
    before = studio.timeline(project)

    created = client.post(
        f"/api/studio/projects/{project}/production-draft/{draft['id']}/narration",
        json={"revision": before["revision"], "text": "A separate narrator track."},
    ).json()

    assert created["created_track"] is True
    after = studio.timeline(project)
    assert len(after["tracks"]) == len(before["tracks"]) + 1
    kept = next(item for item in after["clips"] if item["asset_id"] == music["asset_id"])
    assert (kept["start_frame"], kept["duration_frames"]) == (0, 30)


def test_regeneration_replaces_the_previous_narration_in_one_snapshot(tmp_path):
    studio, client, _drafts, project = build(tmp_path)
    add_picture(studio, project, tmp_path)
    draft = run_draft(client, project)
    path = f"/api/studio/projects/{project}/production-draft/{draft['id']}/narration"
    first = client.post(path, json={"revision": studio.timeline(project)["revision"], "text": "First take."})
    assert first.status_code == 201
    first = first.json()

    second = client.post(path, json={
        "revision": studio.timeline(project)["revision"], "text": "Second, shorter take.",
    })
    assert second.status_code == 201
    second = second.json()
    assert second["clip_id"] != first["clip_id"]
    audio_clips = [item for item in studio.timeline(project)["clips"] if item["asset"]["kind"] == "audio"]
    assert [item["clip_id"] for item in audio_clips] == [second["clip_id"]]

    client.post(
        f"/api/studio/projects/{project}/timeline/history",
        json={"direction": "undo", "revision": studio.timeline(project)["revision"]},
    )
    restored = [item["clip_id"] for item in studio.timeline(project)["clips"] if item["asset"]["kind"] == "audio"]
    assert restored == [first["clip_id"]]


def test_regeneration_after_undo_removes_every_previous_take(tmp_path):
    studio, client, _drafts, project = build(tmp_path)
    add_picture(studio, project, tmp_path, frames=120)
    draft = run_draft(client, project)
    path = f"/api/studio/projects/{project}/production-draft/{draft['id']}/narration"

    first = client.post(path, json={"revision": studio.timeline(project)["revision"], "text": "First take."}).json()
    second = client.post(path, json={"revision": studio.timeline(project)["revision"], "text": "Second take."}).json()
    assert second["clip_id"] != first["clip_id"]

    undo = client.post(
        f"/api/studio/projects/{project}/timeline/history",
        json={"direction": "undo", "revision": studio.timeline(project)["revision"]},
    )
    assert undo.status_code == 200, undo.text
    restored = [item for item in studio.timeline(project)["clips"] if item["asset"]["kind"] == "audio"]
    assert [item["clip_id"] for item in restored] == [first["clip_id"]]
    metadata = client.get(f"/api/studio/projects/{project}/production-draft").json()["draft"]["narration"]
    assert metadata["asset_id"] == second["asset"]["asset_id"]
    assert metadata["clip_id"] is None

    third = client.post(
        path, json={"revision": studio.timeline(project)["revision"], "text": "Third take after undo."},
    )
    assert third.status_code == 201, third.text
    third = third.json()
    audio = [item for item in studio.timeline(project)["clips"] if item["asset"]["kind"] == "audio"]
    assert [item["clip_id"] for item in audio] == [third["clip_id"]]
    assert [item["start_frame"] for item in audio] == [0]
    metadata = client.get(f"/api/studio/projects/{project}/production-draft").json()["draft"]["narration"]
    assert metadata["clip_id"] == third["clip_id"]


def test_regeneration_removes_split_halves_of_the_previous_take(tmp_path):
    studio, client, _drafts, project = build(tmp_path)
    add_picture(studio, project, tmp_path, frames=120)
    draft = run_draft(client, project)
    path = f"/api/studio/projects/{project}/production-draft/{draft['id']}/narration"
    first = client.post(path, json={"revision": studio.timeline(project)["revision"], "text": "A take to split."}).json()
    studio.split_clip(project, first["clip_id"], 30)
    assert len([item for item in studio.timeline(project)["clips"] if item["asset"]["kind"] == "audio"]) == 2

    second = client.post(
        path, json={"revision": studio.timeline(project)["revision"], "text": "Replacement after split."},
    )
    assert second.status_code == 201, second.text
    second = second.json()
    audio = [item for item in studio.timeline(project)["clips"] if item["asset"]["kind"] == "audio"]
    assert [item["clip_id"] for item in audio] == [second["clip_id"]]


def test_narration_rejects_a_stale_revision_without_leaving_an_asset(tmp_path):
    studio, client, _drafts, project = build(tmp_path)
    draft = run_draft(client, project)
    before_assets = len(studio.list_assets())
    response = client.post(
        f"/api/studio/projects/{project}/production-draft/{draft['id']}/narration",
        json={"revision": 999, "text": "Stale placement."},
    )
    assert response.status_code == 409
    assert len(studio.list_assets()) == before_assets
    assert studio.timeline(project)["clips"] == []


def test_missing_sapi_reports_a_conflict_and_imports_nothing(tmp_path):
    def unavailable(*_args, **_kwargs):
        raise NarrationError("Windows SAPI narration is unavailable: pyttsx3 is not installed.")

    studio, client, _drafts, project = build(tmp_path, narrator=unavailable)
    draft = run_draft(client, project)
    response = client.post(
        f"/api/studio/projects/{project}/production-draft/{draft['id']}/narration",
        json={"revision": 1, "text": "Speak this."},
    )
    assert response.status_code == 409
    assert "SAPI" in response.json()["detail"]
    assert studio.list_assets() == []


def test_control_exposes_narration_and_a_short_model_turn(tmp_path):
    studio, client, _drafts, project = build(tmp_path)
    tools = {item["name"]: item for item in client.get("/api/studio/control/tools").json()["tools"]}
    assert tools["studio.narrate_draft"]["permission"] == "project:write"
    assert tools["studio.model_turn"]["permission"] == "project:write"
    assert "prompt" in tools["studio.model_turn"]["input_schema"]["properties"]
    assert tools["studio.model_turn"]["input_schema"]["properties"]["max_tokens"]["default"] == 512

    route = f"/api/studio/projects/{project}/control/call"
    response = client.post(route, json={
        "name": "studio.model_turn",
        "arguments": {"prompt": "Reply with PONG.", "role": "writer", "max_tokens": 8},
    })
    assert response.status_code == 200, response.text
    result = response.json()["result"]
    assert result["text"].startswith("Open on a quiet harbour")
    assert result["provider_id"] == "fixture"
    assert result["role_applied"] is True
    events = studio.events(project)
    assert any(item["kind"] == "model_turn" and "fixture" in item["message"] for item in events)

    pinned = client.post(route, json={
        "name": "studio.model_turn",
        "arguments": {"prompt": "Reply with PONG.", "provider_id": "nvidia_nim", "max_tokens": 8},
    })
    assert pinned.status_code == 200, pinned.text
    pinned_result = pinned.json()["result"]
    assert pinned_result["provider_id"] == "nvidia_nim"
    assert pinned_result["role"] is None

    default = client.post(route, json={
        "name": "studio.model_turn", "arguments": {"prompt": "Reply with PONG."},
    })
    assert default.status_code == 200, default.text
    assert default.json()["result"]["text"] == "A steady wide shot."
    assert default.json()["result"]["provider_id"] == "fixture"


def test_model_turn_rejects_an_ambiguous_route_and_a_truncated_answer(tmp_path):
    _studio, client, drafts, project = build(tmp_path)
    route = f"/api/studio/projects/{project}/control/call"
    both = client.post(route, json={
        "name": "studio.model_turn",
        "arguments": {"prompt": "PONG", "role": "writer", "provider_id": "nvidia_nim"},
    })
    assert both.status_code == 422, both.text

    def truncated(*_args, **_kwargs):
        return {
            "text": "Part", "finish_reason": "length",
            "routing": {"provider_id": "fixture"},
        }

    drafts.runtime.chat = truncated
    response = client.post(route, json={"name": "studio.model_turn", "arguments": {"prompt": "PONG"}})
    assert response.status_code == 409, response.text
    assert "token limit" in response.json()["detail"]
