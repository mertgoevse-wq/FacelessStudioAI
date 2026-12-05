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

    assert roles == ["writer", "director", "qa"]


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
    assert len(caster.assignments("fixture")) == 4
    assert caster.assignments("fixture", role="image")[0]["model_id"] == "vendor/image"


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

    assert summary["total_assignments"] == 4
    assert [item["model_id"] for item in filtered] == ["vendor/image"]
    assert any(item["provider_id"] == "fixture" for item in matrix["providers"])
    assert any(item["role"] == "director" for item in matrix["roles"])
