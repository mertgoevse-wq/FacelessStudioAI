"""Deterministic HTTP production run with a fixture crew and stub film."""

from __future__ import annotations

import time

from fastapi.testclient import TestClient
from providers.entry import build_app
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
