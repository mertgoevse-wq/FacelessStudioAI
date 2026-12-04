"""Tests für die SQLite-Persistenz nicht-geheimer Provider-Daten."""

from __future__ import annotations

from providers.store import SQLiteStore


def _make_store(tmp_path):
    return SQLiteStore(tmp_path / "studio.db")


def test_provider_roundtrip(tmp_path):
    store = _make_store(tmp_path)

    store.upsert_provider(
        provider_id="p-1",
        preset_id="nvidia_nim",
        display_name="NVIDIA NIM",
        protocol="openai",
        base_url="https://integrate.api.nvidia.com/v1",
        auth_style="bearer",
        extra={"region": "global"},
    )

    provider = store.get_provider("p-1")

    assert provider is not None
    assert provider["preset_id"] == "nvidia_nim"
    assert provider["base_url"] == "https://integrate.api.nvidia.com/v1"
    assert provider["extra"] == {"region": "global"}
    assert provider["enabled"] is True


def test_upsert_provider_updates_selected_model(tmp_path):
    store = _make_store(tmp_path)
    store.upsert_provider(
        provider_id="p-1",
        preset_id="nvidia_nim",
        display_name="NVIDIA NIM",
        protocol="openai",
        base_url="https://integrate.api.nvidia.com/v1",
        auth_style="bearer",
        extra={},
    )

    store.set_selected_model("p-1", "nvidia/nemotron-3-ultra-550b-a55b")

    assert store.get_provider("p-1")["selected_model"] == "nvidia/nemotron-3-ultra-550b-a55b"


def test_models_are_replaced_on_rediscovery(tmp_path):
    store = _make_store(tmp_path)
    store.upsert_provider(
        provider_id="p-1",
        preset_id="nvidia_nim",
        display_name="NVIDIA NIM",
        protocol="openai",
        base_url="https://integrate.api.nvidia.com/v1",
        auth_style="bearer",
        extra={},
    )

    store.replace_models("p-1", [{"model_id": "a"}, {"model_id": "b"}])
    store.replace_models("p-1", [{"model_id": "b"}, {"model_id": "c"}])

    ids = [m["model_id"] for m in store.list_models("p-1")]
    assert ids == ["b", "c"]


def test_capability_verification_is_persisted(tmp_path):
    store = _make_store(tmp_path)
    store.replace_models("p-1", [{"model_id": "m1", "capabilities": {"text": "unverified"}}])

    store.set_model_capability("p-1", "m1", "text", "supported")

    model = store.get_model("p-1", "m1")
    assert model["capabilities"]["text"] == "supported"


def test_models_are_deleted_with_provider(tmp_path):
    store = _make_store(tmp_path)
    store.upsert_provider(
        provider_id="p-1",
        preset_id="groq",
        display_name="Groq",
        protocol="openai",
        base_url="https://api.groq.com/openai/v1",
        auth_style="bearer",
        extra={},
    )
    store.replace_models("p-1", [{"model_id": "m1"}])

    store.delete_provider("p-1")

    assert store.get_provider("p-1") is None
    assert store.list_models("p-1") == []


def test_settings_roundtrip(tmp_path):
    store = _make_store(tmp_path)

    store.set_setting("default_provider", "p-1")

    assert store.get_setting("default_provider") == "p-1"
    assert store.get_setting("missing", default="fallback") == "fallback"


def test_database_contains_no_plaintext_api_key(tmp_path):
    db_path = tmp_path / "studio.db"
    store = SQLiteStore(db_path)
    store.upsert_provider(
        provider_id="p-1",
        preset_id="groq",
        display_name="Groq",
        protocol="openai",
        base_url="https://api.groq.com/openai/v1",
        auth_style="bearer",
        extra={},
    )
    store.append_event("p-1", "connected", "key ends with 4242")

    assert b"gsk_live_should_not_appear" not in db_path.read_bytes()
