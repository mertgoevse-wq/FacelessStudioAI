"""Optional local engines must report concrete blockers without downloads."""

from __future__ import annotations

from studio import chatterbox_voice, open_generative, openwhispr


def test_chatterbox_reports_missing_weights_without_downloading(tmp_path, monkeypatch):
    monkeypatch.setenv("FACELESS_CHATTERBOX_DIR", str(tmp_path / "missing"))
    report = chatterbox_voice.status()
    assert report["available"] is False
    assert report["license"].startswith("MIT")
    assert "Chatterbox" in report["reason"]
    assert not (tmp_path / "missing").exists()


def test_openwhispr_reports_local_model_blocker(tmp_path, monkeypatch):
    monkeypatch.delenv("FACELESS_WHISPER_MODEL", raising=False)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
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
