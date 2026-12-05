"""Tests für die katalogbasierte Studio-Rollenbesetzung."""

from __future__ import annotations

from fastapi.testclient import TestClient
from providers.api import create_app
from providers.credentials import CredentialVault, InMemoryProtector
from providers.roles import RoleCaster, classify_model
from providers.service import ProviderService
from providers.store import SQLiteStore


def test_text_model_gets_director_writer_and_qa_roles():
    roles = classify_model(
        {
            "model_id": "vendor/reasoner",
            "metadata": {
                "output_modalities": ["text"],
                "capabilities": {"reasoning": True, "tool_calling": True},
            },
        }
    )

    assert roles == [
        "writer", "director", "researcher", "sound", "cinematographer", "qa"
    ]


def test_vision_input_adds_cinematographer():
    roles = classify_model(
        {
            "model_id": "vendor/vision",
            "metadata": {
                "input_modalities": ["text", "image"],
                "output_modalities": ["text"],
            },
        }
    )

    assert "cinematographer" in roles


def test_media_roles_are_not_misclassified_as_text_agents():
    assert classify_model(
        {"model_id": "vendor/flux-image", "metadata": {"output_modalities": ["image"]}}
    ) == ["image"]
    assert classify_model(
        {"model_id": "vendor/veo-video", "metadata": {"output_modalities": ["video"]}}
    ) == ["video"]
    assert classify_model(
        {"model_id": "vendor/lyria-music", "metadata": {"output_modalities": ["audio"]}}
    ) == ["audio"]
    assert classify_model(
        {"model_id": "vendor/embed-1", "metadata": {"output_modalities": ["embedding"]}}
    ) == ["embedding"]


def test_role_caster_persists_all_assignments(tmp_path):
    store = SQLiteStore(tmp_path / "studio.db")
    caster = RoleCaster(store)
    models = [
        {
            "model_id": "vendor/text",
            "display_name": "Text",
            "metadata": {"output_modalities": ["text"]},
        },
        {
            "model_id": "vendor/image",
            "display_name": "Image",
            "metadata": {"output_modalities": ["image"]},
        },
    ]

    counts = caster.sync("fixture", models)

    assert counts["writer"] == 1
    assert counts["image"] == 1
    assert len(caster.assignments("fixture")) == 7
    assert caster.assignments("fixture", role="image")[0]["model_id"] == "vendor/image"


def test_service_backfills_roles_for_providers_with_existing_models(tmp_path):
    store = SQLiteStore(tmp_path / "studio.db")
    store.upsert_provider(
        provider_id="fixture",
        preset_id="fixture",
        display_name="Fixture",
        protocol="openai",
        base_url="https://fixture.invalid/v1",
        extra={"protocol": "openai", "display_name": "Fixture", "anonymous": True},
    )
    store.replace_models(
        "fixture",
        [{
            "model_id": "vendor/text",
            "display_name": "Text",
            "capabilities": {"text": "unverified"},
            "metadata": {"output_modalities": ["text"]},
        }],
    )

    service = ProviderService(
        store=store,
        vault=CredentialVault(store, protector=InMemoryProtector()),
    )

    assert service.store.role_counts("fixture")["writer"] == 1
    assert "researcher" in service.store.role_counts("fixture")
    assert store.get_setting("role_schema_version") == "3"


def test_local_role_route_is_selected_automatically(tmp_path):
    store = SQLiteStore(tmp_path / "studio.db")
    store.upsert_provider(
        provider_id="local-fixture",
        preset_id="fixture",
        display_name="Local fixture",
        protocol="openai",
        base_url="http://127.0.0.1:1234/v1",
        extra={"protocol": "openai", "display_name": "Local fixture", "anonymous": True},
    )
    store.replace_models(
        "local-fixture",
        [{
            "model_id": "vendor/local-text",
            "display_name": "Local text",
            "capabilities": {"text": "unverified"},
            "metadata": {"output_modalities": ["text"]},
        }],
    )
    service = ProviderService(
        store=store,
        vault=CredentialVault(store, protector=InMemoryProtector()),
    )

    routes = service.role_routes("writer")

    assert len(routes) == 1
    assert routes[0]["provider_id"] == "local-fixture"
    assert routes[0]["cost_status"] == "local"


def test_unknown_price_role_route_is_not_selected_automatically(tmp_path):
    store = SQLiteStore(tmp_path / "studio.db")
    store.upsert_provider(
        provider_id="fixture",
        preset_id="fixture",
        display_name="Fixture",
        protocol="openai",
        base_url="https://fixture.invalid/v1",
        extra={
            "protocol": "openai", "display_name": "Fixture", "anonymous": True,
            "allow_unknown_price": True,
        },
    )
    store.replace_models(
        "fixture",
        [{
            "model_id": "vendor/unpriced",
            "display_name": "Unpriced text",
            "capabilities": {"text": "unverified"},
            "metadata": {"output_modalities": ["text"]},
        }],
    )
    service = ProviderService(
        store=store,
        vault=CredentialVault(store, protector=InMemoryProtector()),
    )

    assert service.role_routes("writer") == []


def test_role_api_exposes_summary_and_filtered_assignments(tmp_path):
    store = SQLiteStore(tmp_path / "studio.db")
    store.upsert_provider(
        provider_id="fixture",
        preset_id="fixture",
        display_name="Fixture",
        protocol="openai",
        base_url="https://fixture.invalid/v1",
        extra={"protocol": "openai", "display_name": "Fixture"},
    )
    store.replace_models(
        "fixture",
        [
            {
                "model_id": "vendor/text",
                "display_name": "Text",
                "capabilities": {"text": "unverified"},
                "metadata": {"output_modalities": ["text"]},
            },
            {
                "model_id": "vendor/image",
                "display_name": "Image",
                "capabilities": {"text": "unverified"},
                "metadata": {"output_modalities": ["image"]},
            },
        ],
    )
    service = ProviderService(
        store=store,
        vault=CredentialVault(store, protector=InMemoryProtector()),
    )
    service.refresh_roles("fixture")
    client = TestClient(create_app(service))

    summary = client.get("/api/provider-roles/fixture").json()["summary"]
    filtered = client.get("/api/provider-roles/fixture?role=image").json()["assignments"]
    matrix = client.get("/api/provider-roles/matrix").json()

    assert summary["total_assignments"] == 7
    assert [item["model_id"] for item in filtered] == ["vendor/image"]
    assert any(item["provider_id"] == "fixture" for item in matrix["providers"])
    assert any(item["role"] == "director" for item in matrix["roles"])
