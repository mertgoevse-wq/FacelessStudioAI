"""Deterministic HTTP production run with a fixture crew and stub film."""

from __future__ import annotations

import time
import wave

from fastapi.testclient import TestClient
from providers.entry import build_app
from studio import github_presenter, openwhispr, production_drafts, tech_explainer
from studio.service import StudioService


def _project(client: TestClient, title: str) -> dict:
    response = client.post("/api/studio/projects", json={
        "title": title, "width": 640, "height": 360, "fps": 12,
    })
    assert response.status_code == 200, response.text
    return response.json()["project"]


def _wait(client: TestClient, project_id: str, *, timeout: float = 20) -> dict:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        response = client.get(f"/api/studio/projects/{project_id}/production-run")
        assert response.status_code == 200, response.text
        run = response.json()["run"]
        if run and run["phase"] in {"done", "failed", "cancelled"}:
            return run
        time.sleep(0.1)
    raise AssertionError("fixture production did not reach a terminal phase")


def test_fixture_production_persists_provenance_and_survives_reload(tmp_path, monkeypatch):
    monkeypatch.setenv("FACELESS_FIXTURE_CREW", "1")
    monkeypatch.setenv("FACELESS_STUB_CODE_FILM", "1")
    monkeypatch.setenv("FACELESS_OPEN_GENERATIVE_MCP", "http://127.0.0.1:1/mcp")
    studio = StudioService(
        tmp_path / "state.db", media_dir=tmp_path / "media", render_dir=tmp_path / "renders",
    )
    app = build_app(db_path=tmp_path / "providers.db", studio_service=studio)
    with TestClient(app, base_url="http://127.0.0.1:8142", headers={"Origin": "http://127.0.0.1:8142"}) as client:
        project = _project(client, "Fixture advert")
        response = client.post(
            f"/api/studio/projects/{project['id']}/production-run",
            json={
                "brief": "A calm paper advert for a small studio.",
                "revision": 1,
                "narration": False,
                "image_style": "auto",
                "film_look": "noir-stage",
                "film_quality": "preview",
            },
        )
        assert response.status_code == 202, response.text
        run = _wait(client, project["id"])
        assert run["phase"] == "done", run
        assert run["film_engine"] == "code"
        assert run["film_look"] == "noir-stage"
        assert run["film_quality"] == "preview"
        assert run["film_seed"] == 2026
        assert run["video_url"]

        reloaded = client.get(f"/api/studio/projects/{project['id']}/production-run").json()["run"]
        assert reloaded["id"] == run["id"]
        assert reloaded["film_engine"] == "code"
        assert reloaded["film_look"] == "noir-stage"

        page = client.get("/studio/")
        assert page.status_code == 200
        assert 'id="productionProvenance"' in page.text


def test_fixture_production_exposes_a_failed_crew_without_providers(tmp_path, monkeypatch):
    monkeypatch.setenv("FACELESS_FIXTURE_CREW", "1")
    monkeypatch.setenv("FACELESS_STUB_CODE_FILM", "1")
    monkeypatch.setenv("FACELESS_FIXTURE_FAIL", "1")
    monkeypatch.setenv("FACELESS_OPEN_GENERATIVE_MCP", "http://127.0.0.1:1/mcp")
    studio = StudioService(
        tmp_path / "state.db", media_dir=tmp_path / "media", render_dir=tmp_path / "renders",
    )
    app = build_app(db_path=tmp_path / "providers.db", studio_service=studio)
    with TestClient(app, base_url="http://127.0.0.1:8142", headers={"Origin": "http://127.0.0.1:8142"}) as client:
        project = _project(client, "Fixture failure")
        response = client.post(
            f"/api/studio/projects/{project['id']}/production-run",
            json={
                "brief": "A fixture that must fail.",
                "revision": 1,
                "narration": False,
                "image_style": "code",
            },
        )
        assert response.status_code == 202, response.text
        run = _wait(client, project["id"])
        assert run["phase"] == "failed"
        assert "Fixture failure" in (run["error"] or "")


def test_narrated_export_serves_timed_subtitles_for_its_project(tmp_path, monkeypatch):
    monkeypatch.setenv("FACELESS_FIXTURE_CREW", "1")

    def narrate(_script, output, **_options):
        with wave.open(str(output), "wb") as recording:
            recording.setparams((1, 2, 8000, 0, "NONE", "not compressed"))
            recording.writeframes(b"\x00\x00" * 24_000)
        return "fixture"

    def transcribe_timed(path):
        assert path.suffix == ".mp4"
        assert path.is_file()
        return {"language": "de", "segments": [(0.25, 2.5, "Licht & Papier <Test>")]}

    monkeypatch.setattr(production_drafts.narration_service, "synthesize", narrate)
    monkeypatch.setattr(openwhispr, "transcribe_timed", transcribe_timed, raising=False)
    studio = StudioService(
        tmp_path / "state.db", media_dir=tmp_path / "media", render_dir=tmp_path / "renders",
    )
    app = build_app(db_path=tmp_path / "providers.db", studio_service=studio)
    with TestClient(app, base_url="http://127.0.0.1:8142") as client:
        project = _project(client, "Narrated fixture")
        route = f"/api/studio/projects/{project['id']}/production-run"
        assert client.post(route, json={
            "brief": "A calm paper advert for a small studio.",
            "revision": 1,
            "image_style": "cards",
        }).status_code == 202
        run = _wait(client, project["id"])
        assert run["phase"] == "done", run
        assert len(run["crew"]) == 5
        response = client.get(run["captions_url"])
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/vtt")
        assert "00:00:00.250 --> 00:00:02.500" in response.text
        assert "Licht &amp; Papier &lt;Test&gt;" in response.text
        other = _project(client, "Other project")
        assert client.get(run["captions_url"].replace(project["id"], other["id"])).status_code == 404


def test_vertical_tech_short_exports_animation_and_burned_captions(tmp_path, monkeypatch):
    monkeypatch.setenv("FACELESS_FIXTURE_CREW", "1")

    def narrate(_script, output, **_options):
        with wave.open(str(output), "wb") as recording:
            recording.setparams((1, 2, 8000, 0, "NONE", "not compressed"))
            recording.writeframes(b"\x00\x00" * 88_000)
        return "fixture"

    monkeypatch.setattr(production_drafts.narration_service, "synthesize", narrate)
    monkeypatch.setattr(openwhispr, "transcribe_timed", lambda path, **options: {
        "language": "de", "segments": [(0.25, 2.5, "Licht und Papier")],
        "words": [(0.25, 0.75, "Licht"), (0.75, 1.1, "und"), (1.1, 2.5, "Papier")],
    }, raising=False)
    studio = StudioService(
        tmp_path / "state.db", media_dir=tmp_path / "media", render_dir=tmp_path / "renders",
    )
    app = build_app(db_path=tmp_path / "providers.db", studio_service=studio)
    with TestClient(app, base_url="http://127.0.0.1:8142") as client:
        project = client.post("/api/studio/projects", json={
            "title": "Tech short", "width": 360, "height": 640, "fps": 12,
        }).raise_for_status().json()["project"]
        response = client.post(f"/api/studio/projects/{project['id']}/production-run", json={
            "brief": "Erkläre in einem kurzen Clip wie Papier hergestellt wird.",
            "revision": 1, "image_style": "tech",
        })
        assert response.status_code == 202, response.text
        run = _wait(client, project["id"], timeout=45)
        assert run["phase"] == "done", run
        assert run["captions_burned"] is True
        assert run["video_url"].endswith("-social.mp4")
        assert client.get(run["video_url"]).status_code == 200
        assert any(asset["name"].startswith("Tech scene") for asset in studio.list_assets())


def test_tech_caption_alignment_preserves_script_terms_and_audio_timing():
    words = [(0.0, 0.4, "Ein"), (0.4, 1.0, "Kiroter"), (1.0, 1.5, "übernimmt"),
             (1.5, 2.0, "den"), (2.0, 2.7, "Stand.")]
    corrected = tech_explainer.align_script_words(words, "Ein KI-Router übernimmt den Stand.")
    assert corrected[1] == (0.4, 1.0, "KI-Router")
    assert tech_explainer.align_script_words(words, "Unrelated speech") == words


def test_tech_graphics_font_contains_german_glyphs():
    font = tech_explainer.scene_font(31)
    assert bytes(font.getmask("Ü")) != bytes(font.getmask("\ufffd"))


def test_github_short_keeps_the_same_host_voice_and_serves_the_presenter_export(tmp_path, monkeypatch):
    monkeypatch.setenv("FACELESS_FIXTURE_CREW", "1")
    monkeypatch.setattr(github_presenter, "repository", lambda brief, seen: {
        "slug": "astral-sh/uv", "url": "https://github.com/astral-sh/uv",
        "description": "Python package manager", "language": "Rust", "selection": "daily-trending",
    })

    def narrate(_script, output, *, voice, rate):
        assert voice == github_presenter.HOST_VOICE
        assert rate == 182
        with wave.open(str(output), "wb") as recording:
            recording.setparams((1, 2, 8000, 0, "NONE", "not compressed"))
            recording.writeframes(b"\x00\x00" * 24_000)
        return "fixture"

    monkeypatch.setattr(production_drafts.narration_service, "synthesize", narrate)
    monkeypatch.setattr(openwhispr, "transcribe_timed", lambda path, **options: {
        "language": "de", "segments": [(0.25, 2.5, "Licht und Papier")],
        "words": [(0.25, 0.75, "Licht"), (0.75, 1.1, "und"), (1.1, 2.5, "Papier")],
    })
    studio = StudioService(
        tmp_path / "state.db", media_dir=tmp_path / "media", render_dir=tmp_path / "renders",
    )
    app = build_app(db_path=tmp_path / "providers.db", studio_service=studio)
    with TestClient(app, base_url="http://127.0.0.1:8142") as client:
        project = client.post("/api/studio/projects", json={
            "title": "GitHub daily", "width": 360, "height": 640, "fps": 12,
        }).raise_for_status().json()["project"]
        response = client.post(f"/api/studio/projects/{project['id']}/production-run", json={
            "brief": "Erkläre ein trendiges GitHub-Repository.", "revision": 1, "image_style": "github",
        })
        assert response.status_code == 202, response.text
        run = _wait(client, project["id"], timeout=45)
        assert run["phase"] == "done", run
        assert run["repository"] == "https://github.com/astral-sh/uv"
        assert run["video_url"].endswith("-sascha-social.mp4")
        assert client.get(run["video_url"]).status_code == 200
        assert client.get(run["captions_url"]).status_code == 200


def test_studio_links_pinned_open_higgsfield_comfyui_workflows(tmp_path):
    studio = StudioService(
        tmp_path / "state.db", media_dir=tmp_path / "media", render_dir=tmp_path / "renders",
    )
    app = build_app(db_path=tmp_path / "providers.db", studio_service=studio)
    with TestClient(app, base_url="http://127.0.0.1:8142") as client:
        page = client.get("/studio/")
        for recipe, output_node in (
            ("angle", "SaveImage"), ("move", "SaveVideo"), ("reshoot", "SaveVideo"),
        ):
            url = f"/studio/workflows/open-higgsfield/{recipe}.json"
            assert f'href="{url}"' in page.text
            assert f'href="{url}" download' in page.text
            response = client.get(url)
            assert response.status_code == 200
            assert output_node in {node["type"] for node in response.json()["nodes"]}
        assert client.get("/studio/workflows/open-higgsfield/unknown.json").status_code == 404
        assert 'id="higgsfieldModel"' in page.text
        assert 'id="higgsfieldFlow"' in page.text
        assert client.get("/studio/higgsfield.js").status_code == 200
        catalog = client.get("/api/studio/higgsfield/catalog")
        assert catalog.status_code == 200
        assert {"flow-omni", "pollinations-flux"} <= {
            item["id"] for item in catalog.json()["models"]
        }
