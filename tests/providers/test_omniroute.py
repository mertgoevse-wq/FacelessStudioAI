"""Verify catalog import and the cost boundary of an upstream gateway."""

import httpx
from fastapi.testclient import TestClient
from providers.api import create_app
from providers.credentials import CredentialVault, InMemoryProtector
from providers.omniroute import OmniRouteAdapter
from providers.service import ProviderService
from providers.store import SQLiteStore


def test_omniroute_imports_catalog_without_treating_upstream_as_local(tmp_path, monkeypatch):
    seen = []

    def gateway(request):
        seen.append(request)
        assert request.url.path == "/v1/models"
        assert request.url.params["prefix"] == "alias"
        assert request.headers["Authorization"] == "Bearer fixture-local-key"
        return httpx.Response(200, json={"data": [
            {"id": "test/free", "pricing": {"prompt": "0", "completion": "0"}},
            {"id": "test/paid", "pricing": {"prompt": "1", "completion": "1"}},
        ]})

    def factory(base_url, key):
        return OmniRouteAdapter(
            provider_id="omniroute", display_name="OmniRoute", base_url=base_url,
            api_key=key, transport=httpx.MockTransport(gateway),
        )

    monkeypatch.setenv("OMNIROUTE_API_KEY", "fixture-local-key")
    store = SQLiteStore(tmp_path / "studio.db")
    service = ProviderService(store=store, vault=CredentialVault(store, InMemoryProtector()), adapter_factory=factory)
    client = TestClient(create_app(service))
    connect = client.post("/api/providers/omniroute/connect", json={"api_key": ""})
    assert connect.status_code == 200 and "fixture-local-key" not in connect.text
    models = client.get("/api/providers/omniroute/models").json()["models"]
    assert {model["model_id"]: model["cost_status"] for model in models} == {
        "test/free": "unknown", "test/paid": "paid",
    }
    client.put("/api/providers/omniroute/cost-policy", json={"allow_unknown_price": True})
    assert client.post("/api/providers/omniroute/inference-test", json={"prompt": "ping"}).status_code == 402
    assert len(seen) == 1
