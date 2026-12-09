"""Verify that Studio tasks write their actual results onto the selected project."""

from __future__ import annotations

import threading
import time
from unittest.mock import Mock

from fastapi import FastAPI
from fastapi.testclient import TestClient
from providers.base import ChatResult, ModelInfo, ProviderError
from providers.credentials import CredentialVault, InMemoryProtector
from providers.orchestrator import ProviderUnavailableError
from providers.roles import ROLE_DEFINITIONS
from providers.runtime import ProviderRuntime
from providers.service import ProviderService
from providers.store import SQLiteStore
from studio.api import register_studio_routes
from studio.production_drafts import (
    PARALLEL_GROUPS,
    TASKS,
    ProductionDrafts,
    register_draft_routes,
)
from studio.production_run import ProductionRuns, register_production_routes
from studio.service import StudioService


class FixtureRuntime:
    def __init__(self) -> None:
        self.unblock = threading.Event()
        self.prompts: list[str] = []
        self.roles: list[str | None] = []
        self.available = True

    def has_free_route(self):
        return self.available

    def chat(self, prompt, *, role=None, max_tokens):
        self.prompts.append(prompt)
        self.roles.append(role)
        if not self.unblock.wait(timeout=5):
            raise ProviderUnavailableError("Test did not release the request")
        return {
            "text": f"Result {len(self.prompts)}", "model_id": "test/free",
            "resolved_model": "test/actual",
            "routing": {
                "provider_id": "fixture", "role": role, "role_applied": bool(role),
                "role_fallback": False,
                "targets": [{"provider_id": "fixture", "model": "test/free"}],
            },
            "usage": {"cost": 0}, "latency_ms": 5, "finish_reason": "stop",
        }


class FailingRuntime(FixtureRuntime):
    def chat(self, prompt, *, role=None, max_tokens):
        error = ProviderError("fixture provider failure")
        error.attempted = [
            {"provider_id": "nvidia_nim", "model": "test/free", "error": "ProviderConnectionError"},
            {"provider_id": "pollinations", "model": "test/free", "error": "ProviderTimeoutError"},
        ]
        raise error


def test_every_draft_task_role_is_declared_by_the_role_catalog():
    task_roles = {role for role, _instruction in TASKS}
    parallel_roles = {role for group in PARALLEL_GROUPS for role, _instruction in group}

    assert task_roles <= set(ROLE_DEFINITIONS)
    assert parallel_roles <= set(ROLE_DEFINITIONS)


def test_tech_sound_role_uses_local_mix_and_labels_are_viewer_facing(tmp_path):
    runtime = FixtureRuntime()
    runtime.unblock.set()
    studio = StudioService(tmp_path / "studio.db", media_dir=tmp_path / "media", render_dir=tmp_path / "renders")
    drafts = ProductionDrafts(studio, runtime)
    project = studio.create_project("Explainer")
    drafts.start(project["id"], "Erkläre einen technischen Ablauf.", parallel=True, tech=True)
    for _ in range(250):
        draft = drafts.latest(project["id"])
        if draft["status"] in {"done", "failed"}:
            break
        time.sleep(0.02)
    assert draft["status"] == "done"
    sound = next(item for item in draft["results"] if item["role"] == "sound")
    assert sound["cost_status"] == "local"
    assert "sound" not in runtime.roles
    camera = runtime.prompts[runtime.roles.index("cinematographer")]
    assert "viewer-facing labels" in camera
    assert "lighting" not in camera.split("Production brief:")[0]


def build(tmp_path, runtime):
    studio = StudioService(tmp_path / "studio.db", media_dir=tmp_path / "media", render_dir=tmp_path / "renders")
    app = FastAPI()
    register_studio_routes(app, studio)
    drafts = ProductionDrafts(studio, runtime)
    register_draft_routes(app, drafts)
    register_production_routes(app, ProductionRuns(drafts))
    project = studio.create_project("AURA")["id"]
    unrelated = studio.create_project("Other")["id"]
    return TestClient(app, base_url="http://127.0.0.1:8137"), project, unrelated


def done(client, path):
    for _ in range(500):
        draft = client.get(path).json()["draft"]
        if draft["status"] in {"done", "cancelled", "failed"}:
            return draft
        time.sleep(0.02)
    raise AssertionError("Draft did not settle")


def test_narration_voice_catalog_route(tmp_path, monkeypatch):
    monkeypatch.setattr("studio.narration.available_voices", lambda: [{"id": "voice-id", "name": "Test voice"}])
    client, _, _ = build(tmp_path, FixtureRuntime())
    response = client.get("/api/studio/narration/voices")
    assert response.status_code == 200
    payload = response.json()
    assert payload["voices"] == [{"id": "voice-id", "name": "Test voice"}]
    assert payload["neural"] is False
    assert "default" not in payload


def test_automatic_production_does_not_render_truncated_narration():
    studio = Mock()
    drafts = Mock(studio=studio)
    drafts.start.return_value = {"id": "draft"}
    drafts.latest.return_value = {"id": "draft", "status": "done"}
    drafts.storyboard.return_value = {"revision": 2}
    drafts.narration.return_value = {"revision": 3, "trimmed_frames": 45}
    runs = ProductionRuns(drafts)
    runs._phase = Mock()

    runs._worker("run", "project", "A brief film", 1, True, None)

    studio.start_render.assert_not_called()
    _, kwargs = runs._phase.call_args
    assert "narration" in kwargs["error"].lower()
    assert "45" in kwargs["error"]


def test_script_mode_uses_the_supplied_script_for_narration():
    studio = Mock()
    drafts = Mock(studio=studio)
    drafts.start.return_value = {"id": "draft"}
    drafts.latest.return_value = {"id": "draft", "status": "done"}
    drafts.storyboard.return_value = {"revision": 2}
    drafts.narration.return_value = {"revision": 3, "trimmed_frames": 0}
    studio.start_render.return_value = {"id": "render"}
    studio.get_render.return_value = {"status": "done"}
    runs = ProductionRuns(drafts)
    runs._phase = Mock()
    script = "A quiet dawn.\nThe city wakes."

    runs._worker("run", "project", script, 1, True, None, "script")

    assert script in drafts.start.call_args.args[1]
    assert drafts.narration.call_args.kwargs["text"] == script
    studio.start_render.assert_called_once()


def test_google_flow_handoff_is_explicitly_assisted(tmp_path):
    runtime = FixtureRuntime()
    client, _project, _ = build(tmp_path, runtime)

    response = client.post(
        "/api/studio/google-flow/handoff",
        json={"brief": "A quiet AURA product film for mobile.", "format": "9:16"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["mode"] == "assisted"
    assert payload["status"] == "manual_handoff"
    assert payload["url"] == "https://labs.google/fx/tools/flow"
    assert "A quiet AURA product film" in payload["prompt"]
    assert "no documented agent API" in payload["note"]
    assert runtime.prompts == []


def test_one_prompt_production_builds_and_exports_with_revision_guards(tmp_path):
    runtime = FixtureRuntime()
    client, project, unrelated = build(tmp_path, runtime)
    assert client.patch(f"/api/studio/projects/{project}", json={"width": 320, "height": 180, "fps": 12}).status_code == 200
    path = f"/api/studio/projects/{project}/production-run"
    args = {"brief": "Make an illustrated four-second movie", "revision": 1, "narration": False}
    assert client.post(path, json={**args, "revision": 3}).status_code == 409
    response = client.post(path, json=args)
    assert response.status_code == 202
    try:
        assert client.post(path, json=args).status_code == 409
        assert client.get(path.replace(project, unrelated)).json() == {"run": None}
    finally:
        runtime.unblock.set()
    for _ in range(160):
        run = client.get(path).json()["run"]
        if run["phase"] in {"done", "cancelled", "failed"}:
            break
        time.sleep(0.1)
    assert run["phase"] == "done", run
    assert run["duration_s"] == 4
    assert run["video_url"].endswith(".mp4")
    assert run["narration"] is False
    timeline = client.get(f"/api/studio/projects/{project}/timeline").json()
    assert len(timeline["clips"]) == 1
    assert timeline["clips"][0]["asset"]["kind"] == "video"


def test_one_prompt_reports_truncated_voice_through_api(tmp_path, monkeypatch):
    runtime = FixtureRuntime()
    runtime.unblock.set()
    client, project, _ = build(tmp_path, runtime)
    client.patch(f"/api/studio/projects/{project}", json={"width": 320, "height": 180, "fps": 12})
    monkeypatch.setattr(ProductionDrafts, "narration", lambda self, project_id, draft_id, *, revision: {
        "revision": revision, "trimmed_frames": 45,
    })
    path = f"/api/studio/projects/{project}/production-run"
    assert client.post(path, json={"brief": "Make an illustrated four-second movie", "revision": 1}).status_code == 202
    for _ in range(160):
        run = client.get(path).json()["run"]
        if run["phase"] in {"done", "cancelled", "failed"}:
            break
        time.sleep(0.1)
    assert run["phase"] == "failed"
    assert "45 frames" in run["error"]
    assert run["render_id"] is None
    assert client.get(f"/api/studio/projects/{project}/timeline").json()["clips"]


def test_script_mode_reaches_narration_via_api(tmp_path, monkeypatch):
    runtime = FixtureRuntime()
    runtime.unblock.set()
    client, project, _ = build(tmp_path, runtime)
    client.patch(f"/api/studio/projects/{project}", json={"width": 320, "height": 180, "fps": 12})
    received = []

    def fake_narration(self, project_id, draft_id, *, revision, text):
        received.append(text)
        return {"revision": revision, "trimmed_frames": 0}

    monkeypatch.setattr(ProductionDrafts, "narration", fake_narration)
    path = f"/api/studio/projects/{project}/production-run"
    script = "A quiet dawn.\nThe city wakes."
    assert client.post(path, json={"brief": script, "revision": 1, "input_mode": "script"}).status_code == 202
    for _ in range(160):
        run = client.get(path).json()["run"]
        if run["phase"] in {"done", "cancelled", "failed"}:
            break
        time.sleep(0.1)
    assert run["phase"] == "done", run
    assert received == [script]


def test_draft_runs_sequenced_provider_tasks_and_saves_results(tmp_path):
    runtime = FixtureRuntime()
    client, project, other = build(tmp_path, runtime)
    path = f"/api/studio/projects/{project}/production-draft"
    response = client.post(path, json={"brief": "Make a quiet product ad for AURA."})
    assert response.status_code == 202
    try:
        assert client.post(path, json={"brief": "second draft"}).status_code == 409
        assert client.get(path.replace(project, other)).json()["draft"] is None
    finally:
        runtime.unblock.set()
    draft = done(client, path)
    assert draft["status"] == "done"
    assert [item["role"] for item in draft["results"]] == ["writer", "cinematographer", "qa"]
    assert all(item["provider_id"] == "fixture" for item in draft["results"])
    assert all(item["role_applied"] and not item["role_fallback"] for item in draft["results"])
    assert runtime.roles == ["writer", "cinematographer", "qa"]
    assert [item["resolved_model"] for item in draft["results"]] == ["test/actual"] * 3
    flow = client.get(f"{path}/{draft['id']}/flow-shots")
    assert flow.status_code == 200
    package = flow.json()
    assert package["mode"] == "assisted" and package["format"] == "16:9"
    assert package["url"] == "https://flow.google.com/"
    assert package["shots"][0]["target_seconds"] == 4
    assert "Shot 1:" in package["shots"][0]["prompt"]
    assert client.get(f"{path.replace(project, other)}/{draft['id']}/flow-shots").status_code == 409
    assert "Result 1" in runtime.prompts[1]
    assert "Result 2" in runtime.prompts[2]
    events = client.get(f"/api/studio/projects/{project}/events").json()["events"]
    assert sum(item["kind"] == "draft_task_done" for item in events) == 3
    timeline_path = f"/api/studio/projects/{project}/timeline"
    empty = client.get(timeline_path).json()
    assert empty["clips"] == []
    storyboard = f"{path}/{draft['id']}/storyboard"
    assert client.post(storyboard, json={"revision": empty["revision"] + 1}).status_code == 409
    placed = client.post(storyboard, json={"revision": empty["revision"]})
    assert placed.status_code == 201
    timeline = client.get(timeline_path).json()
    assert timeline["revision"] == empty["revision"] + 1
    assert len(timeline["clips"]) == 1
    assert timeline["clips"][0]["asset"]["kind"] == "image"
    assert timeline["history"]["undo"]
    assert client.post(storyboard, json={"revision": timeline["revision"]}).status_code == 409


def test_cancel_draft_stops_follow_up_provider_requests(tmp_path):
    runtime = FixtureRuntime()
    client, project, _ = build(tmp_path, runtime)
    path = f"/api/studio/projects/{project}/production-draft"
    response = client.post(path, json={"brief": "Cancel the test brief."})
    assert response.status_code == 202
    draft_id = response.json()["draft"]["id"]
    for _ in range(100):
        if runtime.prompts:
            break
        time.sleep(0.01)
    try:
        assert runtime.prompts
        assert client.post(f"{path}/{draft_id}/cancel", json={}).status_code == 200
    finally:
        runtime.unblock.set()
    assert done(client, path)["status"] == "cancelled"
    assert len(runtime.prompts) == 1


def test_no_free_route_rejects_draft_without_a_provider_request(tmp_path):
    runtime = FixtureRuntime()
    runtime.available = False
    client, project, _ = build(tmp_path, runtime)
    path = f"/api/studio/projects/{project}/production-draft"
    assert client.post(path, json={"brief": "Use a free provider."}).status_code == 409
    assert runtime.prompts == []


def test_failed_crew_persists_a_sanitized_route_diagnosis(tmp_path):
    runtime = FailingRuntime()
    client, project, _ = build(tmp_path, runtime)
    path = f"/api/studio/projects/{project}/production-draft"

    assert client.post(
        path, json={"brief": "Diagnose a failed crew task.", "parallel": True}
    ).status_code == 202
    draft = done(client, path)

    assert draft["status"] == "failed"
    assert "writer" in draft["error"]
    assert "ProviderError" in draft["error"]
    assert "nvidia_nim/test/free" in draft["error"]
    assert "pollinations/test/free" in draft["error"]


def test_parallel_draft_runs_through_a_real_provider_runtime(tmp_path):
    class RoleAdapter:
        def list_models(self):
            return [
                ModelInfo(
                    "test/model:free",
                    display_name="Role model",
                    metadata={
                        "output_modalities": ["text"],
                        "input_modalities": ["text", "image"],
                        "pricing": {"prompt": "0", "completion": "0"},
                    },
                )
            ]

        def chat(self, **_kwargs):
            return ChatResult(text="Role result", finish_reason="stop", latency_ms=1)

    adapter = RoleAdapter()
    store = SQLiteStore(tmp_path / "providers.db")
    service = ProviderService(
        store=store,
        vault=CredentialVault(store, protector=InMemoryProtector()),
        adapter_factory=lambda _base, _key: adapter,
    )
    service.connect("nvidia_nim", "nvapi-test-secret")
    service.discover("nvidia_nim")
    service.connect("pollinations", "")
    service.discover("pollinations")
    runtime = ProviderRuntime(service, {"strategy": "direct"})
    client, project, _ = build(tmp_path, runtime)
    path = f"/api/studio/projects/{project}/production-draft"

    assert client.post(
        path, json={"brief": "Exercise the real role router.", "parallel": True}
    ).status_code == 202
    draft = done(client, path)

    assert draft["status"] == "done"
    assert [item["role"] for item in draft["results"]] == [
        "writer", "researcher", "cinematographer", "sound", "qa"
    ]
    by_role = {item["role"]: item for item in draft["results"]}
    assert by_role["writer"]["provider_id"] == "nvidia_nim"
    assert by_role["researcher"]["provider_id"] == "pollinations"
    assert by_role["cinematographer"]["provider_id"] == "nvidia_nim"
    assert by_role["sound"]["provider_id"] == "pollinations"
    assert by_role["qa"]["provider_id"] == "nvidia_nim"
    assert all(item["cost_status"] == "free" for item in draft["results"])
    assert all(item["role_applied"] for item in draft["results"])


def test_parallel_draft_runs_crew_and_persists_five_results(tmp_path):
    runtime = FixtureRuntime()
    client, project, _ = build(tmp_path, runtime)
    path = f"/api/studio/projects/{project}/production-draft"

    response = client.post(path, json={"brief": "Make a parallel crew test.", "parallel": True})
    assert response.status_code == 202
    try:
        for _ in range(100):
            if len(runtime.prompts) >= 2:
                break
            time.sleep(0.01)
        assert len(runtime.prompts) >= 2, "writer and researcher did not start together"
        crew = client.get(path).json()["draft"]["crew"]
        assert [item["role"] for item in crew if item["status"] == "running"] == ["writer", "researcher"]
    finally:
        runtime.unblock.set()

    draft = done(client, path)
    assert draft["status"] == "done"
    assert [item["role"] for item in draft["results"]] == [
        "writer", "researcher", "cinematographer", "sound", "qa"
    ]
    assert set(runtime.roles) == {"writer", "researcher", "cinematographer", "sound", "qa"}
    assert all(item["role_applied"] and not item["role_fallback"] for item in draft["results"])
    events = client.get(f"/api/studio/projects/{project}/events").json()["events"]
    started = [item for item in events if item["kind"] == "draft_task_started"]
    assert any(item["agent"] == "researcher" for item in started)
    assert {item["agent"] for item in events if item["kind"] == "draft_task_done"} == set(runtime.roles)
