"""Verify the Studio boundary for persisted reference packages."""

import json

from fastapi import FastAPI
from fastapi.testclient import TestClient
from integrations.reference_studio import ReferenceStudio, register_reference_routes
from studio.service import StudioService


def test_reference_status_and_file_boundary(tmp_path):
    studio = StudioService(
        tmp_path / "studio.db", media_dir=tmp_path / "media", render_dir=tmp_path / "renders",
    )
    references = ReferenceStudio(studio)
    app = FastAPI()
    register_reference_routes(app, references)
    client = TestClient(app, base_url="http://127.0.0.1:8137")
    asset_id = "asset_001234567890"
    prefix = f"/api/rea/references/{asset_id}"
    assert client.get(prefix).json() == {"status": "missing"}
    assert client.post(prefix, json={}, headers={"Origin": "https://other.invalid"}).status_code == 403
    folder = references.folder(asset_id)
    folder.mkdir(parents=True)
    (folder / "report.html").write_text("<html>REA report</html>", encoding="utf-8")
    assert client.get(prefix + "/files/report.html").status_code == 404
    (folder / "reference.json").write_text(json.dumps({"shots": []}), encoding="utf-8")
    (folder / "breakdown.json").write_text("{}", encoding="utf-8")
    assert client.get(prefix).json() == {"status": "ready", "reference": {"shots": []}}
    report = client.get(prefix + "/files/report.html")
    assert report.status_code == 200 and report.headers["content-security-policy"].startswith("sandbox;")
    assert client.get(prefix + "/files/breakdown.json").status_code == 404
    assert client.get("/api/rea/references/not-an-asset").status_code == 404
