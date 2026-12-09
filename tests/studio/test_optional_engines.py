"""Optional local engines must report concrete blockers without downloads."""

from __future__ import annotations

from fastapi.testclient import TestClient
from providers.entry import build_app
from studio import chatterbox_voice, open_generative, openwhispr
from studio.service import StudioService


def test_chatterbox_recognises_multilingual_and_english_models(tmp_path, monkeypatch):
    multilingual = tmp_path / "multilingual"
    multilingual.mkdir()
    for name in chatterbox_voice.MULTILINGUAL_FILES:
        (multilingual / name).write_bytes(b"x")
    monkeypatch.setenv("FACELESS_CHATTERBOX_DIR", str(multilingual))
    assert chatterbox_voice.model_kind() == "multilingual"
    assert "de" in chatterbox_voice.status()["languages"]

    english = tmp_path / "english"
    english.mkdir()
    for name in (*chatterbox_voice.ENGLISH_FILES, "t3_cfg.safetensors"):
        (english / name).write_bytes(b"x")
    monkeypatch.setenv("FACELESS_CHATTERBOX_DIR", str(english))
    assert chatterbox_voice.model_kind() == "english"
    assert chatterbox_voice.status()["languages"] == ["en"]


def test_chatterbox_reports_missing_weights_without_downloading(tmp_path, monkeypatch):
    monkeypatch.setenv("FACELESS_CHATTERBOX_DIR", str(tmp_path / "missing"))
    report = chatterbox_voice.status()
    assert report["available"] is False
    assert report["license"].startswith("MIT")
    assert "Chatterbox" in report["reason"]
    assert not (tmp_path / "missing").exists()


def test_dictation_upload_accepts_multipart_and_cleans_its_temp_file(tmp_path, monkeypatch):
    monkeypatch.setenv("FACELESS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setattr(openwhispr, "status", lambda: {
        "available": True, "reason": "", "id": "openwhispr",
        "label": "test", "desktop_installed": False, "desktop_executable": "",
        "cloud_api": "", "cloud_configured": False, "local_model": str(tmp_path),
        "license": "test",
    })
    seen = {}

    def fake_transcribe(path, *, language=None):
        del language
        seen["path"] = path
        assert path.is_file()
        return {"text": "Hallo Brief", "language": "de", "duration_s": 1.2}

    monkeypatch.setattr(openwhispr, "transcribe", fake_transcribe)
    studio = StudioService(
        tmp_path / "state.db", media_dir=tmp_path / "media", render_dir=tmp_path / "renders",
    )
    app = build_app(db_path=tmp_path / "providers.db", studio_service=studio)
    with TestClient(
        app, base_url="http://127.0.0.1:8142", headers={"Origin": "http://127.0.0.1:8142"},
    ) as client:
        response = client.post(
            "/api/studio/dictation/transcribe-upload",
            files={"file": ("brief.webm", b"fake-audio", "audio/webm")},
        )
    assert response.status_code == 200, response.text
    assert response.json()["dictation"]["text"] == "Hallo Brief"
    assert seen["path"].exists() is False


def test_openwhispr_reports_local_model_blocker(tmp_path, monkeypatch):
    monkeypatch.delenv("FACELESS_WHISPER_MODEL", raising=False)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setenv("FACELESS_RESOURCE_DIR", str(tmp_path))
    report = openwhispr.status()
    assert report["available"] is False
    assert report["cloud_configured"] is False
    assert "FACELESS_WHISPER_MODEL" in report["reason"]


def test_open_generative_never_enables_a_paid_cloud_fallback(monkeypatch):
    monkeypatch.setenv("FACELESS_OPEN_GENERATIVE_MCP", "http://127.0.0.1:1/mcp")
    report = open_generative.status()
    assert report["available"] is False
    assert report["paid_cloud"] is False
    assert report["endpoint"] == "http://127.0.0.1:1/mcp"
