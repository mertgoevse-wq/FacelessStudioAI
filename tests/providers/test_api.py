"""API-Tests für den Provider-Hub (FastAPI TestClient, MockTransport)."""

from __future__ import annotations

import httpx
from fastapi.testclient import TestClient
from providers.api import create_app
from providers.credentials import CredentialVault, InMemoryProtector
from providers.nvidia_adapter import NvidiaAdapter
from providers.service import ProviderService
from providers.store import SQLiteStore

MODELS_PAYLOAD = {
    "object": "list",
    "data": [
        {"id": "nvidia/nemotron-3-ultra-550b-a55b", "object": "model"},
        {"id": "fixture/unknown-cost-model", "object": "model"},
    ],
}


def build_client(tmp_path, handler) -> tuple[TestClient, ProviderService]:
    store = SQLiteStore(tmp_path / "studio.db")
    vault = CredentialVault(store, protector=InMemoryProtector())

    def factory(base_url: str, api_key: str) -> NvidiaAdapter:
        return NvidiaAdapter(
            api_key=api_key, base_url=base_url, transport=httpx.MockTransport(handler)
        )

    service = ProviderService(store=store, vault=vault, adapter_factory=factory)
    return TestClient(create_app(service)), service


def happy_handler(request: httpx.Request) -> httpx.Response:
    if request.url.path.endswith("/models"):
        return httpx.Response(200, json=MODELS_PAYLOAD)
    if request.url.path.endswith("/chat/completions"):
        return httpx.Response(
            200,
            json={
                "choices": [
                    {"message": {"role": "assistant", "content": "PONG"}, "finish_reason": "stop"}
                ],
                "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
            },
        )
    return httpx.Response(404)


def test_connect_stores_credential_but_never_returns_it(tmp_path):
    client, service = build_client(tmp_path, happy_handler)

    response = client.post(
        "/api/providers/nvidia_nim/connect", json={"api_key": "nvapi-live-secret-4242"}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["provider"]["has_credential"] is True
    assert body["provider"]["credential_hint"].endswith("4242")
    assert "nvapi-live-secret-4242" not in response.text
    assert service.vault.has(body["provider"]["provider_id"]) is True


def test_connect_with_invalid_key_does_not_persist(tmp_path):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"error": {"message": "invalid key"}})

    client, service = build_client(tmp_path, handler)

    response = client.post("/api/providers/nvidia_nim/connect", json={"api_key": "bad-key"})

    assert response.status_code == 401
    assert service.store.list_providers() == []


def test_list_providers_never_exposes_secret(tmp_path):
    client, _ = build_client(tmp_path, happy_handler)
    client.post("/api/providers/nvidia_nim/connect", json={"api_key": "nvapi-live-secret-4242"})

    response = client.get("/api/providers")

    assert response.status_code == 200
    assert "nvapi-live-secret-4242" not in response.text
    providers = response.json()["providers"]
    assert providers[0]["preset_id"] == "nvidia_nim"


def test_discover_persists_models_and_selects_preferred(tmp_path):
    client, service = build_client(tmp_path, happy_handler)
    connect = client.post(
        "/api/providers/nvidia_nim/connect", json={"api_key": "nvapi-live-secret-4242"}
    ).json()
    provider_id = connect["provider"]["provider_id"]

    response = client.post(f"/api/providers/{provider_id}/discover")

    assert response.status_code == 200
    models = response.json()["models"]
    assert len(models) == 2
    # Discovery is not availability: without pricing evidence the model is unknown.
    assert models[0]["cost_status"] == "unknown"
    assert models[0]["cost_allowed"] is False
    assert client.get(f"/api/providers/{provider_id}/models").json()["models"] == models
    provider = service.store.get_provider(provider_id)
    assert provider["selected_model"] == "nvidia/nemotron-3-ultra-550b-a55b"


def test_select_model_rejects_unknown_model(tmp_path):
    client, _ = build_client(tmp_path, happy_handler)
    provider_id = client.post(
        "/api/providers/nvidia_nim/connect", json={"api_key": "nvapi-live-secret-4242"}
    ).json()["provider"]["provider_id"]

    response = client.post(
        f"/api/providers/{provider_id}/select-model", json={"model_id": "does/not-exist"}
    )

    assert response.status_code == 404


def test_nvidia_documents_nemotron_cost_separately_from_live_permission(tmp_path):
    def handler(request):
        if request.url.path.endswith("/chat/completions"):
            return httpx.Response(403, json={"error": {"message": "Forbidden"}})
        return happy_handler(request)

    client, _service = build_client(tmp_path, handler)
    path = "/api/providers/nvidia_nim"
    client.post(path + "/connect", json={"api_key": "test-key"}).raise_for_status()
    models = client.post(path + "/discover").json()["models"]
    ultra = next(model for model in models if model["model_id"] == "nvidia/nemotron-3-ultra-550b-a55b")
    assert ultra["cost_status"] == "free"
    assert "build.nvidia.com" in ultra["cost_evidence"]
    result = client.post(path + "/capability-probe", json={
        "model_ids": [ultra["model_id"]], "include_json": False,
    }).json()["results"][0]["text"]
    assert result["status"] == "unverified"
    assert result["http_status"] == 403


def test_inference_with_unknown_price_is_blocked_before_the_request(tmp_path):
    calls = {"chat": 0}

    def counting_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/chat/completions"):
            calls["chat"] += 1
        return happy_handler(request)

    client, service = build_client(tmp_path, counting_handler)
    provider_id = client.post(
        "/api/providers/nvidia_nim/connect", json={"api_key": "nvapi-live-secret-4242"}
    ).json()["provider"]["provider_id"]
    client.post(f"/api/providers/{provider_id}/discover")
    client.post(f"/api/providers/{provider_id}/select-model", json={"model_id": "fixture/unknown-cost-model"})

    response = client.post(f"/api/providers/{provider_id}/inference-test", json={"prompt": "ping"})

    assert response.status_code == 402
    assert response.json()["error"]["code"] == "budget_exceeded"
    assert "keinen belegten Preis" in response.json()["error"]["message"]
    assert calls["chat"] == 0

    policy = client.put(
        f"/api/providers/{provider_id}/cost-policy",
        json={"allow_unknown_price": True},
    )
    assert policy.status_code == 200
    assert policy.json()["provider"]["allow_unknown_price"] is True

    response = client.post(f"/api/providers/{provider_id}/inference-test", json={"prompt": "ping"})

    assert response.status_code == 200
    body = response.json()
    assert body["text"] == "PONG"
    assert body["cost_status"] == "unknown"
    model = service.store.get_model(provider_id, "fixture/unknown-cost-model")
    assert model["capabilities"]["text"] == "supported"


def test_capability_probe_reports_blocked_models_without_calling(tmp_path):
    calls = {"chat": 0}

    def counting_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/chat/completions"):
            calls["chat"] += 1
        return happy_handler(request)

    client, _service = build_client(tmp_path, counting_handler)
    provider_id = client.post(
        "/api/providers/nvidia_nim/connect", json={"api_key": "nvapi-live-secret-4242"}
    ).json()["provider"]["provider_id"]
    client.post(f"/api/providers/{provider_id}/discover")

    response = client.post(
        f"/api/providers/{provider_id}/capability-probe",
        json={"model_ids": ["fixture/unknown-cost-model"]},
    )

    assert response.status_code == 200
    result = response.json()["results"][0]
    assert result["text"]["status"] == "blocked"
    assert calls["chat"] == 0


def test_inference_test_without_selected_model_is_rejected(tmp_path):
    client, _ = build_client(tmp_path, happy_handler)
    provider_id = client.post(
        "/api/providers/nvidia_nim/connect", json={"api_key": "nvapi-live-secret-4242"}
    ).json()["provider"]["provider_id"]

    response = client.post(f"/api/providers/{provider_id}/inference-test", json={"prompt": "ping"})

    assert response.status_code == 409


def test_disconnect_deletes_credential_but_keeps_config(tmp_path):
    client, service = build_client(tmp_path, happy_handler)
    provider_id = client.post(
        "/api/providers/nvidia_nim/connect", json={"api_key": "nvapi-live-secret-4242"}
    ).json()["provider"]["provider_id"]

    response = client.delete(f"/api/providers/{provider_id}/credentials")

    assert response.status_code == 200
    assert service.vault.has(provider_id) is False
    assert service.store.get_provider(provider_id) is not None


def test_edit_credential_replaces_and_revalidates(tmp_path):
    def handler(request: httpx.Request) -> httpx.Response:
        auth = request.headers.get("Authorization")
        if auth in ("Bearer new-key-9999", "Bearer old-key-1111"):
            return httpx.Response(200, json=MODELS_PAYLOAD)
        return httpx.Response(401, json={"error": "invalid key"})

    client, service = build_client(tmp_path, handler)
    provider_id = client.post(
        "/api/providers/nvidia_nim/connect", json={"api_key": "old-key-1111"}
    ).json()["provider"]["provider_id"]

    response = client.put(
        f"/api/providers/{provider_id}/credentials", json={"api_key": "new-key-9999"}
    )

    assert response.status_code == 200
    assert service.vault.get(provider_id) == "new-key-9999"


def test_health_endpoint_reports_status(tmp_path):
    client, _ = build_client(tmp_path, happy_handler)
    provider_id = client.post(
        "/api/providers/nvidia_nim/connect", json={"api_key": "nvapi-live-secret-4242"}
    ).json()["provider"]["provider_id"]

    response = client.post(f"/api/providers/{provider_id}/health")

    assert response.status_code == 200
    assert response.json()["ok"] is True


def test_connect_requires_non_empty_key(tmp_path):
    client, _ = build_client(tmp_path, happy_handler)

    response = client.post("/api/providers/nvidia_nim/connect", json={"api_key": "  "})

    assert response.status_code == 422
