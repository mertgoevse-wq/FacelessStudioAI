"""Tests für den Server-Einstiegspunkt und die Provider-Settings-UI.

Die Tests laufen vollständig offline. Sie prüfen, dass die UI ausschließlich
echte API-Endpunkte nutzt und keine simulierten Verbindungszustände enthält.
"""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
from providers.credentials import InMemoryProtector
from providers.entry import build_app, resolve_port

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _client(tmp_path) -> TestClient:
    app = build_app(db_path=tmp_path / "studio.db", protector=InMemoryProtector())
    return TestClient(app)


def test_resolve_port_defaults_to_8080(monkeypatch):
    monkeypatch.delenv("STUDIO_PORT", raising=False)

    assert resolve_port() == 8080


def test_resolve_port_uses_studio_port_environment(monkeypatch):
    monkeypatch.setenv("STUDIO_PORT", "9123")

    assert resolve_port() == 9123


def test_build_app_serves_presets(tmp_path):
    response = _client(tmp_path).get("/api/providers/presets")

    assert response.status_code == 200
    presets = response.json()["presets"]
    assert presets[0]["preset_id"] == "nvidia_nim"
    assert presets[0]["requires_api_key"] is True


def test_build_app_exposes_health_endpoint(tmp_path):
    response = _client(tmp_path).get("/api/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_build_app_serves_provider_ui(tmp_path):
    client = _client(tmp_path)

    response = client.get("/providers/")

    assert response.status_code == 200
    assert "Provider" in response.text


def test_build_app_redirects_root_to_ui(tmp_path):
    response = _client(tmp_path).get("/", follow_redirects=False)

    assert response.status_code in (302, 307)
    assert response.headers["location"] == "/providers/"


def test_build_app_persists_credentials_across_restarts(tmp_path):
    db_path = tmp_path / "studio.db"

    # Erster Serverstart: Provider-Zeile ohne Credential anlegen.
    first_app = build_app(db_path=db_path, protector=InMemoryProtector())
    store = first_app.state.provider_service.store
    store.upsert_provider(
        provider_id="nvidia_nim",
        preset_id="nvidia_nim",
        display_name="NVIDIA NIM",
        protocol="openai",
        base_url="https://integrate.api.nvidia.com/v1",
    )

    # Zweiter Serverstart auf derselben DB sieht die Konfiguration.
    second_app = build_app(db_path=db_path, protector=InMemoryProtector())
    client = TestClient(second_app)
    providers = client.get("/api/providers").json()["providers"]

    assert providers[0]["provider_id"] == "nvidia_nim"
    assert providers[0]["has_credential"] is False


def test_ui_uses_real_endpoints_only():
    html = (PROJECT_ROOT / "web" / "providers" / "index.html").read_text(encoding="utf-8")

    for endpoint in (
        "/api/providers/presets",
        "/api/providers",
        "/connect",
        "/discover",
        "/select-model",
        "/inference-test",
        "/capability-probe",
        "/cost-policy",
        "/credentials",
        "/health",
    ):
        assert endpoint in html, f"UI nutzt {endpoint} nicht"
    assert "Fähigkeiten-Stichprobe" in html
    assert "Preis unbekannt" in html
    assert "nicht unterstützt" in html
    assert "JSON unbestimmt" in html
    assert "Kostenpolicy gesperrt" in html


def test_upstream_status_exposes_pinned_adapters(tmp_path):
    response = _client(tmp_path).get("/api/upstream/status")

    assert response.status_code == 200
    payload = response.json()
    assert payload["rea"]["pinned_commit"] == "601e82b76234690de3101fcf8d43d01956cea1e3"
    assert payload["capsule"]["pinned_commit"] == "5cae00e854a6b7940a6f0a172c7e5232dc9285ae"
    assert payload["rea"]["validator_available"] is True
    # A git archive has no submodule checkouts; the route must still answer.
    if payload["rea"]["available"] and payload["capsule"]["available"]:
        assert payload["rea"]["license_ok"] is True
        assert payload["capsule"]["license_ok"] is True


def test_rea_ui_uses_real_video_md_validation_endpoints():
    html = (PROJECT_ROOT / "web" / "rea" / "index.html").read_text(encoding="utf-8")
    assert "/video-md/export" in html
    assert "/video-md/validation" in html
    assert "Spec-Paket exportieren" in html


def test_ui_contains_no_simulated_connection_state():
    html = (PROJECT_ROOT / "web" / "providers" / "index.html").read_text(encoding="utf-8")

    # Keine hartkodierten Erfolgszustände ohne echten API-Aufruf.
    assert "simulate" not in html.lower()
    assert "fake" not in html.lower()
    assert "demo" not in html.lower()
