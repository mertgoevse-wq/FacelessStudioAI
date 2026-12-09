"""The local Higgsfield-style film stack: prompts, QC, graphs and dispatch."""

from __future__ import annotations

import json
import sqlite3
import subprocess
import threading
from unittest.mock import Mock

import pytest
from studio import code_film, film_qc, film_style, open_generative
from studio.comfy_video import (
    LTX_CLASSES,
    WAN_CLASSES,
    ComfyVideoService,
    _find_media,
    frame_count,
    ltx_workflow,
    parse_catalog,
    video_canvas,
    wan_workflow,
)
from studio.production_drafts import ProductionDrafts, StoryboardRequest
from studio.production_run import ProductionRequest, ProductionRuns
from studio.service import StudioConflict


def test_looks_are_loaded_from_the_shared_json_not_a_python_list():
    assert film_style.LookKey is str
    assert set(film_style.LOOKS) == {
        "paper-diorama", "editorial-collage", "felt-storybook", "noir-stage", "product-studio",
    }
    assert film_style.require("noir-stage")["scene"]["accent"]
    with pytest.raises(ValueError, match="Unknown film look"):
        film_style.require("not-a-look")


def test_auto_prefers_local_generative_video_to_procedural_rendering(monkeypatch):
    monkeypatch.setattr(open_generative, "status", lambda: {"available": False})
    monkeypatch.setattr(code_film, "status", lambda: {"available": True})
    video = Mock()
    video.status.return_value = [{"id": "ltx", "available": True}, {"id": "wan", "available": False}]
    runs = ProductionRuns(Mock(), video=video)
    assert runs._automatic_engine() == "ltx"
    video.status.return_value = []
    assert runs._automatic_engine() == "code"


def test_every_look_compiles_into_a_locked_mcsla_prompt():
    shot = "Shot 01: A paper lighthouse on a cliff. The beam turns once across the sea."
    for key in film_style.LOOKS:
        spec = film_style.compile_prompt(
            shot=shot, index=2, total=5, width=1920, height=1080, look_key=key,
        )
        assert spec.look_key == key
        assert "A paper lighthouse" in spec.subject
        assert "beam turns" in spec.action
        assert spec.text.startswith("Model: ")
        assert "Camera:" in spec.text and "Subject:" in spec.text
        assert "Look:" in spec.text and "Action:" in spec.text
        assert "Shot 2 of 5" in spec.text
        assert "horizontal 16:9" in spec.text
        assert ".." not in spec.text
        assert " ." not in spec.text
        assert spec.action.endswith(".")
        assert len(spec.text) <= film_style.MAX_PROMPT_CHARS
        assert spec.negative


def test_timed_shot_subject_omits_editorial_timing_metadata():
    subject = film_style.clean_shot(
        "**Shot 2:** 0:02.333–0:04.667 (2.333s, 56 frames): A copper-lit window."
    )
    assert subject == "A copper-lit window."


def test_vertical_composition_and_clean_shot_labels():
    spec = film_style.compile_prompt(
        shot="Scene 3: 00:04 A felt fox waits in the snow. 3 seconds of drifting flakes.",
        index=1, total=1, width=1080, height=1920, look_key="felt-storybook",
    )
    assert spec.subject.startswith("A felt fox")
    assert "00:04" not in spec.text and "Scene 3" not in spec.text
    assert "vertical 9:16" in spec.text


def test_catalog_lists_five_stable_looks():
    catalog = film_style.catalog()
    assert {item["key"] for item in catalog} == set(film_style.LOOKS)
    assert all(len(item["palette"]) == 4 for item in catalog)
    assert film_style.look("unknown")["label"] == "Paper diorama"


def test_copy_findings_name_generated_marketing():
    findings = film_qc.copy_findings(
        "Unlock your potential. This revolutionary tool is trusted by 10,000 teams "
        "and runs 3x faster. Something went wrong."
    )
    rules = {item.rule for item in findings}
    assert {"slop-copy", "unverified-claim", "invented-stat", "generic-error"} <= rules


def test_audit_writes_an_explainable_sidecar(tmp_path):
    clip = tmp_path / "clip.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", "color=c=0x8d5f3f:s=320x180:d=1:r=24",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", str(clip),
        ],
        check=True,
    )
    report = film_qc.audit(clip, plan="A paper lighthouse at dusk.", require_audio=False)
    assert report["ok"] is True
    assert report["info"]["width"] == 320
    assert {check["id"] for check in report["checks"]} == {
        "readable", "black-frames", "frozen-frames", "copy",
    }
    assert all(check["status"] != "fail" for check in report["checks"])
    target = film_qc.write_report(clip, report)
    assert target == clip.with_suffix(".mp4.qc.json")
    assert json.loads(target.read_text(encoding="utf-8"))["ok"] is True


def test_audit_does_not_pass_when_scans_fail(monkeypatch, tmp_path):
    clip = tmp_path / "scan.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", "color=c=blue:s=160x90:d=1:r=12",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", str(clip),
        ],
        check=True,
    )
    monkeypatch.setattr(film_qc, "black_ranges", lambda *args, **kwargs: None)
    monkeypatch.setattr(film_qc, "freeze_ranges", lambda *args, **kwargs: None)
    report = film_qc.audit(clip)
    statuses = {check["id"]: check for check in report["checks"]}
    assert statuses["black-frames"]["status"] == "warn"
    assert statuses["frozen-frames"]["status"] == "warn"
    assert "unknown" in statuses["black-frames"]["detail"]


def test_comfy_media_finder_skips_preview_images():
    found = _find_media({
        "preview": {"filename": "preview.gif"},
        "video": {"filename": "out.mp4", "subfolder": "FacelessStudio"},
    })
    assert [item["filename"] for item in found] == ["out.mp4"]


def test_code_film_rejects_a_second_render_for_the_same_project(monkeypatch):
    started, release = threading.Event(), threading.Event()

    def blocked(*_args, **_kwargs):
        started.set()
        release.wait(2)
        return {"revision": 1}

    monkeypatch.setattr(code_film, "_render_storyboard", blocked)
    kwargs = {
        "studio": Mock(), "project_id": "project", "shot_plan": "Shot 01: A paper lighthouse.",
        "revision": 1, "width": 640, "height": 360, "fps": 12, "look": "paper-diorama",
    }
    worker = threading.Thread(target=code_film.render_storyboard, kwargs=kwargs)
    worker.start()
    assert started.wait(2)
    with pytest.raises(StudioConflict, match="already rendering"):
        code_film.render_storyboard(**kwargs)
    release.set()
    worker.join(2)


def test_draft_storyboard_dispatches_code_film(monkeypatch):
    studio = Mock()
    studio.get_project.return_value = {"width": 640, "height": 360, "fps": 12}
    drafts = ProductionDrafts(studio, Mock(), video=Mock())
    drafts.latest = Mock(return_value={
        "id": "draft", "status": "done", "brief": "A short film",
        "results": [{"role": "cinematographer", "text": "Shot 01: A paper lighthouse."}],
    })
    film = Mock(return_value={"revision": 2})
    monkeypatch.setattr(code_film, "render_storyboard", film)

    placed = drafts.storyboard(
        "project", "draft", 1, style="code",
        film_look="noir-stage", film_quality="final",
    )

    assert placed["provenance"] == {
        "engine": "code", "look": "noir-stage", "quality": "final", "seed": 2026,
    }
    kwargs = film.call_args.kwargs
    assert kwargs["look"] == "noir-stage"
    assert kwargs["quality_key"] == "final"
    assert kwargs["width"] == 640 and kwargs["height"] == 360


def test_draft_storyboard_dispatches_ltx_to_video_service():
    studio = Mock()
    studio.get_project.return_value = {"width": 768, "height": 432, "fps": 24}
    video = Mock()
    video.storyboard.return_value = {"revision": 2}
    drafts = ProductionDrafts(studio, Mock(), video=video)
    drafts.latest = Mock(return_value={
        "id": "draft", "status": "done", "brief": "A short film",
        "results": [{"role": "cinematographer", "text": "Shot 01: A felt forest."}],
    })

    placed = drafts.storyboard(
        "project", "draft", 1, style="ltx", film_look="felt-storybook",
    )

    assert placed["provenance"]["engine"] == "ltx"
    assert placed["provenance"]["quality"] is None
    kwargs = video.storyboard.call_args.kwargs
    assert kwargs["engine"] == "ltx"
    assert kwargs["look_key"] == "felt-storybook"
    assert kwargs["width"] == 768 and kwargs["height"] == 432


def test_draft_storyboard_dispatches_open_generative(monkeypatch):
    studio = Mock()
    studio.get_project.return_value = {"width": 640, "height": 360, "fps": 24}
    drafts = ProductionDrafts(studio, Mock(), video=Mock())
    drafts.latest = Mock(return_value={
        "id": "draft", "status": "done", "brief": "A short film",
        "results": [{"role": "cinematographer", "text": "Shot 01: A paper lighthouse."}],
    })
    film = Mock(return_value={"revision": 2})
    monkeypatch.setattr(open_generative, "render_storyboard", film)

    placed = drafts.storyboard(
        "project", "draft", 1, style="open-generative", film_look="noir-stage",
    )

    assert placed["provenance"] == {
        "engine": "open-generative", "look": "noir-stage", "quality": None, "seed": 2026,
    }
    kwargs = film.call_args.kwargs
    assert kwargs["look_key"] == "noir-stage"
    assert kwargs["width"] == 640 and kwargs["fps"] == 24


def test_manual_storyboard_request_accepts_open_generative():
    request = StoryboardRequest(revision=1, style="open-generative", film_look="paper-diorama")
    assert request.style == "open-generative"


def test_audit_fails_when_requested_audio_is_missing(tmp_path):
    clip = tmp_path / "silent.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", "color=c=red:s=160x90:d=1:r=12",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", str(clip),
        ],
        check=True,
    )
    report = film_qc.audit(clip, require_audio=True)
    assert report["ok"] is False
    audio = next(check for check in report["checks"] if check["id"] == "audio")
    assert audio["status"] == "fail"


def test_comfy_graphs_use_only_builtin_nodes():
    ltx = ltx_workflow(
        prompt="A paper lighthouse.", negative="text", checkpoint="ltx.safetensors",
        width=768, height=432, frames=65, fps=24, seed=7,
    )
    assert {node["class_type"] for node in ltx.values()} == set(LTX_CLASSES)
    assert ltx["1"]["inputs"]["ckpt_name"] == "ltx.safetensors"
    assert ltx["9"]["inputs"]["format"] == "mp4"

    wan = wan_workflow(
        prompt="A paper lighthouse.", negative="text", unet="wan2.1.safetensors",
        clip="umt5.safetensors", vae="wan-vae.safetensors",
        width=768, height=432, frames=65, fps=24, seed=7,
    )
    assert {node["class_type"] for node in wan.values()} == set(WAN_CLASSES)
    assert wan["6"]["inputs"]["length"] == 65


def test_latent_safe_frames_and_canvas():
    frames = frame_count(3, 24, 8)
    assert frames <= 121
    assert (frames - 1) % 8 == 0
    assert video_canvas(1920, 1080, edge=768) == (768, 448)


def test_catalog_separates_missing_models_from_missing_nodes():
    info = {name: {"input": {"required": {}}} for name in set(LTX_CLASSES) | set(WAN_CLASSES)}
    info["CheckpointLoaderSimple"]["input"]["required"]["ckpt_name"] = [
        ["ltx-video-2b.safetensors", "v1-5-pruned.safetensors"],
    ]
    info["UNETLoader"]["input"]["required"]["unet_name"] = [["wan2.1_t2v_1.3B_fp16.safetensors"]]
    info["CLIPLoader"]["input"]["required"]["clip_name"] = [["umt5-xxl.safetensors"]]
    info["VAELoader"]["input"]["required"]["vae_name"] = [["wan_2.1_vae.safetensors"]]
    catalog = parse_catalog(info)
    assert catalog["ltx"]["available"] is True
    assert catalog["ltx"]["models"] == ["ltx-video-2b.safetensors"]
    assert catalog["wan"]["available"] is True
    assert catalog["wan"]["missing_nodes"] == []

    empty = parse_catalog({})
    assert empty["ltx"]["available"] is False
    assert empty["wan"]["available"] is False
    assert "missing nodes" in empty["ltx"]["reason"]


def test_engine_status_keeps_all_three_paths_visible(monkeypatch):
    service = ComfyVideoService(Mock(), Mock(base="http://127.0.0.1:8199"))
    info = {name: {"input": {"required": {}}} for name in set(LTX_CLASSES) | set(WAN_CLASSES)}
    info["CheckpointLoaderSimple"]["input"]["required"]["ckpt_name"] = [["ltx.safetensors"]]
    info["UNETLoader"]["input"]["required"]["unet_name"] = [["wan2.1.safetensors"]]
    info["CLIPLoader"]["input"]["required"]["clip_name"] = [["umt5.safetensors"]]
    info["VAELoader"]["input"]["required"]["vae_name"] = [["wan_vae.safetensors"]]
    monkeypatch.setattr(code_film, "status", lambda: {"id": "code", "available": True})
    monkeypatch.setattr(service, "catalog", lambda: parse_catalog(info))
    status = service.status()
    assert [item["id"] for item in status] == ["code", "ltx", "wan"]
    assert all(item["available"] for item in status)
    assert status[1]["comfy"] == "http://127.0.0.1:8199"


def test_code_film_spec_keeps_the_sequence_lock():
    spec = code_film.build_spec(
        [("A paper lighthouse.", 3.0), ("A paper boat.", 30.0)],
        width=1920, height=1080, fps=30, look="noir-stage",
        quality_key="standard", seed=11, palette=["#000000"],
    )
    assert spec["width"] == 640 and spec["height"] == 360
    assert spec["renderFps"] == 12
    assert spec["look"] == "noir-stage" and spec["seed"] == 11
    assert [shot["frames"] for shot in spec["shots"]] == [36, 144]
    assert spec["shots"][1]["seconds"] == 12.0
    assert spec["shots"][0]["source"] == "A paper lighthouse."


def test_code_film_tail_is_source_only_and_can_follow_a_long_voice():
    spec = code_film.build_spec(
        [("A paper lighthouse.", 3.0)],
        width=1920, height=1080, fps=24, look="paper-diorama",
        quality_key="preview", seed=2026, tail_seconds=1.0,
    )
    shot = spec["shots"][0]
    assert shot["seconds"] == 3.0
    assert shot["renderSeconds"] == 4.0
    assert shot["frames"] == 40
    # Placement uses seconds, not the extra source tail.
    assert round(shot["seconds"] * spec["outputFps"]) == 72


def test_production_routes_code_film_with_look_and_quality(monkeypatch):
    studio = Mock()
    studio.get_project.return_value = {"width": 1920, "height": 1080, "fps": 30}
    studio.start_render.return_value = {"id": "render-1"}
    studio.get_render.return_value = {"status": "done", "path": None}
    drafts = Mock(studio=studio)
    drafts.start.return_value = {"id": "draft"}
    drafts.latest.return_value = {
        "id": "draft", "status": "done",
        "results": [{"role": "cinematographer", "text": "Shot 01: A paper lighthouse."}],
    }
    runs = ProductionRuns(drafts)
    runs._phase = Mock()
    drafts.storyboard.return_value = {"revision": 2}

    runs._worker(
        "run", "project", "A short film", 1, False, None,
        image_style="code", film_look_key="noir-stage", film_quality="standard",
    )

    kwargs = drafts.storyboard.call_args.kwargs
    assert kwargs["style"] == "code"
    assert kwargs["film_look"] == "noir-stage"
    assert kwargs["film_quality"] == "standard"
    assert callable(kwargs["on_event"])
    studio.start_render.assert_called_once()


def test_worker_gets_a_fresh_render_window_after_a_long_storyboard(monkeypatch):
    now = [0.0]
    monkeypatch.setattr("studio.production_run.time.monotonic", lambda: now[0])
    monkeypatch.setattr("studio.production_run.time.sleep", lambda _seconds: None)
    studio = Mock()
    studio.start_render.return_value = {"id": "render-1"}
    studio.get_render.return_value = {"status": "done", "path": None}
    drafts = Mock(studio=studio)
    drafts.start.return_value = {"id": "draft"}
    drafts.latest.return_value = {
        "id": "draft", "status": "done",
        "results": [{"role": "cinematographer", "text": "Shot 01: A paper lighthouse."}],
    }

    def long_storyboard(*_args, **_kwargs):
        now[0] += 2000
        return {"revision": 2}

    drafts.storyboard.side_effect = long_storyboard
    runs = ProductionRuns(drafts)
    runs._phase = Mock()

    runs._worker("run", "project", "A short film", 1, False, None, image_style="code")

    assert runs._phase.call_args.args[2] == "done"
    studio.get_render.assert_called_once_with("render-1")


def test_start_persists_engine_look_quality_and_seed(tmp_path):
    from studio.service import StudioService

    studio = StudioService(tmp_path / "state.db", media_dir=tmp_path / "media", render_dir=tmp_path / "renders")
    project = studio.create_project("Paper Light", width=640, height=360, fps=12)
    drafts = Mock(studio=studio)
    drafts.runtime.has_free_route.return_value = True
    runs = ProductionRuns(drafts, video=Mock())
    runs._worker = Mock()
    run = runs.start(project["id"], ProductionRequest(
        brief="A paper lighthouse at dusk.", revision=1,
        image_style="code", film_look="noir-stage", film_quality="final",
    ))
    assert run["film_engine"] == "code"
    assert run["film_look"] == "noir-stage"
    assert run["film_quality"] == "final"
    assert run["film_seed"] == 2026


def test_start_rejects_a_live_worker_after_lease_expiry(tmp_path):
    from studio.service import StudioService

    studio = StudioService(tmp_path / "state.db", media_dir=tmp_path / "media", render_dir=tmp_path / "renders")
    project = studio.create_project("Paper Light", width=640, height=360, fps=12)
    drafts = Mock(studio=studio)
    drafts.runtime.has_free_route.return_value = True
    runs = ProductionRuns(drafts, video=Mock())
    gate, started = threading.Event(), threading.Event()

    def blocked_worker(*_args, **_kwargs):
        started.set()
        gate.wait(5)

    runs._worker = blocked_worker
    run = runs.start(project["id"], ProductionRequest(
        brief="A paper lighthouse at dusk.", revision=1, image_style="code",
    ))
    assert started.wait(2)
    with sqlite3.connect(tmp_path / "state.db") as conn:
        conn.execute("UPDATE production_runs SET expires_at = 0 WHERE id = ?", (run["id"],))

    with pytest.raises(StudioConflict, match="already running"):
        runs.start(project["id"], ProductionRequest(
            brief="A second film.", revision=1, image_style="code",
        ))
    gate.set()


def test_qc_failure_does_not_fail_a_finished_render(monkeypatch):
    studio = Mock()
    studio.get_project.return_value = {"width": 640, "height": 360, "fps": 12}
    studio.start_render.return_value = {"id": "render-1"}
    studio.get_render.return_value = {"status": "done", "path": "finished.mp4"}
    drafts = Mock(studio=studio)
    drafts.start.return_value = {"id": "draft"}
    drafts.latest.return_value = {"id": "draft", "status": "done", "results": []}
    runs = ProductionRuns(drafts)
    runs._phase = Mock()
    drafts.storyboard.return_value = {"revision": 2}
    monkeypatch.setattr(film_qc, "audit", Mock(side_effect=RuntimeError("ffmpeg missing")))

    runs._worker("run", "project", "A short film", 1, False, None, image_style="code")

    phase = runs._phase.call_args.args[2]
    assert phase == "done"
    assert "could not run" in runs._phase.call_args.args[3]


def test_production_routes_ltx_with_look():
    studio = Mock()
    studio.get_project.return_value = {"width": 768, "height": 432, "fps": 24}
    studio.start_render.return_value = {"id": "render-1"}
    studio.get_render.return_value = {"status": "done", "path": None}
    drafts = Mock(studio=studio)
    drafts.start.return_value = {"id": "draft"}
    drafts.latest.return_value = {
        "id": "draft", "status": "done",
        "results": [{"role": "cinematographer", "text": "Shot 01: A paper lighthouse."}],
    }
    runs = ProductionRuns(drafts, video=Mock())
    runs._phase = Mock()
    drafts.storyboard.return_value = {"revision": 2}

    runs._worker(
        "run", "project", "A short film", 1, False, None,
        image_style="ltx", film_look_key="felt-storybook",
    )

    kwargs = drafts.storyboard.call_args.kwargs
    assert kwargs["style"] == "ltx"
    assert kwargs["film_look"] == "felt-storybook"
    studio.start_render.assert_called_once()
