"""API tests for storage settings, cleanup and render preflight."""

from __future__ import annotations

from collections import namedtuple

from fastapi import FastAPI
from fastapi.testclient import TestClient
from storage.manager import GIB, MIB, StorageManager
from studio.api import register_studio_routes
from studio.service import StudioService

Disk = namedtuple("Disk", "total used free")


def _client(tmp_path, *, free=10 * GIB) -> tuple[TestClient, StorageManager]:
    manager = StorageManager(
        root=tmp_path,
        disk_usage=lambda _path: Disk(100 * GIB, 100 * GIB - free, free),
    )
    service = StudioService(
        tmp_path / "studio.db",
        media_dir=tmp_path / "media",
        render_dir=tmp_path / "renders",
        storage=manager,
    )
    app = FastAPI()
    register_studio_routes(app, service)
    return TestClient(app), manager


def test_storage_endpoint_reports_real_values(tmp_path):
    client, _manager = _client(tmp_path)

    response = client.get("/api/studio/storage")

    assert response.status_code == 200
    payload = response.json()
    assert payload["disk"]["free_bytes"] == 10 * GIB
    assert payload["paths"]["assets"].endswith("media")
    assert payload["cleanable_categories"] == ["previews", "proxies", "temp"]


def test_storage_update_persists_limits(tmp_path):
    client, manager = _client(tmp_path)

    response = client.patch(
        "/api/studio/storage", json={"min_free_gb": 0.5, "temp_max_age_hours": 6}
    )

    assert response.status_code == 200, response.text
    assert response.json()["restart_required"] is False
    assert manager.config.min_free_bytes == 512 * MIB
    assert manager.config.temp_max_age_hours == 6


def test_storage_cleanup_removes_only_preview_cache(tmp_path):
    client, manager = _client(tmp_path)
    manager.ensure(("assets", "previews"))
    asset = manager.path("assets") / "keep.mp4"
    preview = manager.path("previews") / "preview.mp4"
    asset.write_bytes(b"asset")
    preview.write_bytes(b"preview")

    response = client.post(
        "/api/studio/storage/cleanup", json={"categories": ["previews"]}
    )

    assert response.status_code == 200, response.text
    assert response.json()["files"] == 1
    assert asset.exists()
    assert not preview.exists()


def test_upload_preflight_rejects_before_writing(tmp_path):
    client, _manager = _client(tmp_path, free=100 * MIB)

    response = client.post(
        "/api/studio/assets?filename=late.mp4",
        content=b"x" * (1024 * 1024),
        headers={"Content-Type": "video/mp4"},
    )

    assert response.status_code == 507
    assert response.json()["error"] == "insufficient_storage"
    assert client.get("/api/studio/assets").json()["count"] == 0


def test_chunked_upload_without_length_is_rejected_before_streaming(tmp_path):
    client, _manager = _client(tmp_path)

    response = client.post(
        "/api/studio/assets?filename=chunked.mp4",
        content=iter([b"a" * 1024, b"b" * 1024]),
        headers={"Content-Type": "video/mp4"},
    )

    assert response.status_code == 411
    assert response.json()["error"] == "length_required"
    assert client.get("/api/studio/assets").json()["count"] == 0


def test_upload_rejects_a_body_longer_than_declared_length(tmp_path):
    client, manager = _client(tmp_path)

    response = client.post(
        "/api/studio/assets?filename=lying.mp4",
        content=b"x" * 4096,
        headers={"Content-Type": "video/mp4", "Content-Length": "1"},
    )

    assert response.status_code == 409
    assert response.json()["error"] == "conflict"
    assert client.get("/api/studio/assets").json()["count"] == 0
    assert not list(manager.path("assets").glob("fs_upload_*"))


def test_path_change_blocks_upload_and_render_until_restart(tmp_path):
    client, _manager = _client(tmp_path)
    project = client.post("/api/studio/projects", json={"title": "Restart"}).json()[
        "project"
    ]
    new_root = tmp_path / "new-root"

    updated = client.patch("/api/studio/storage", json={"root": str(new_root)})
    upload = client.post(
        "/api/studio/assets?filename=late.mp4",
        content=b"x" * 1024,
        headers={"Content-Type": "video/mp4"},
    )
    render = client.post(f"/api/studio/projects/{project['id']}/render")

    assert updated.status_code == 200, updated.text
    assert updated.json()["restart_required"] is True
    assert upload.status_code == 409
    assert upload.json()["error"] == "storage_restart_required"
    assert render.status_code == 409
    assert client.get("/api/studio/assets").json()["count"] == 0


def test_render_preflight_blocks_with_507_before_queue(tmp_path):
    client, _manager = _client(tmp_path, free=100 * MIB)
    project = client.post("/api/studio/projects", json={"title": "No space"}).json()[
        "project"
    ]

    response = client.post(f"/api/studio/projects/{project['id']}/render")

    assert response.status_code == 507
    payload = response.json()
    assert payload["error"] == "insufficient_storage"
    assert payload["storage"]["ok"] is False
    assert payload["storage"]["shortfall_bytes"] > 0
    assert client.get(f"/api/studio/projects/{project['id']}/renders/latest").json()[
        "render"
    ] is None
