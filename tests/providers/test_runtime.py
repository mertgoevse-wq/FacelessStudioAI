"""Laufzeit-Verdrahtung: Orchestrator + Champion im echten Provider-Service."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from providers.api import create_app
from providers.base import ChatResult, ModelInfo, ProviderConnectionError
from providers.credentials import CredentialVault, InMemoryProtector
from providers.runtime import ProviderRuntime
from providers.service import ProviderService
from providers.store import SQLiteStore

CHAMPION_VERIFIED = {
    "version": 7,
    "strategy": "verified",
    "source": "test",
    "created_at": "2026-12-04T00:00:00+00:00",
    "metrics": {"success_rate": 1.0, "average_attempts": 1.2, "by_family": {}},
}
CHAMPION_DIRECT = {**CHAMPION_VERIFIED, "version": 8, "strategy": "direct"}


class FlakyAdapter:
    display_name = "Flaky"

    def __init__(self, failures: int = 1) -> None:
        self.failures = failures
        self.calls = 0

    def list_models(self):
        return [ModelInfo("test/model", display_name="Test Model")]

    def chat(self, **_kwargs):
        self.calls += 1
        if self.calls <= self.failures:
            raise ProviderConnectionError("simulierter Verbindungsfehler")
        return ChatResult(text="PONG", usage={"total_tokens": 1}, latency_ms=1.0)


def build_runtime(tmp_path, adapter: FlakyAdapter, champion: dict):
    store = SQLiteStore(tmp_path / "studio.db")
    vault = CredentialVault(store, protector=InMemoryProtector())
    service = ProviderService(
        store=store, vault=vault, adapter_factory=lambda _base, _key: adapter
    )
    service.connect("nvidia_nim", "nvapi-test-secret")
    service.discover("nvidia_nim")
    runtime = ProviderRuntime(
        service,
        champion,
        adapter_factory=lambda _provider_id: adapter,
        sleeper=lambda _seconds: None,
        clock=lambda: 0.0,
    )
    return service, runtime


def test_verified_champion_allows_second_attempt(tmp_path):
    adapter = FlakyAdapter(failures=1)
    _service, runtime = build_runtime(tmp_path, adapter, CHAMPION_VERIFIED)

    result = runtime.inference_test("nvidia_nim", "ping")

    assert result["text"] == "PONG"
    assert adapter.calls == 2
    assert result["runtime"]["champion"]["version"] == 7
    assert result["runtime"]["workflow"]["max_attempts"] == 2
    assert result["orchestration"]["attempts_allowed"] == 2
    assert result["orchestration"]["requests_delta"] == 1
    assert result["orchestration"]["retries_delta"] == 1


def test_direct_champion_does_not_retry(tmp_path):
    adapter = FlakyAdapter(failures=1)
    _service, runtime = build_runtime(tmp_path, adapter, CHAMPION_DIRECT)

    with pytest.raises(ProviderConnectionError):
        runtime.inference_test("nvidia_nim", "ping")

    assert adapter.calls == 1
    assert runtime.workflow["max_attempts"] == 1


def test_runtime_routes_use_champion_and_orchestrator_without_secret(tmp_path):
    adapter = FlakyAdapter(failures=0)
    service, runtime = build_runtime(tmp_path, adapter, CHAMPION_VERIFIED)
    client = TestClient(create_app(service, runtime=runtime))

    config = client.get("/api/runtime/config")
    assert config.status_code == 200
    body = config.json()
    assert body["champion"]["version"] == 7
    assert body["workflow"] == {"strategy": "verified", "max_attempts": 2}
    assert "nvapi-test-secret" not in config.text

    response = client.post(
        "/api/providers/nvidia_nim/inference-test", json={"prompt": "ping"}
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["text"] == "PONG"
    assert payload["orchestration"]["provider_id"] == "nvidia_nim"
    assert payload["runtime"]["workflow"]["max_attempts"] == 2
    assert "nvapi-test-secret" not in response.text
    assert client.get("/api/runtime/config").json()["orchestrator"]["stats"][
        "nvidia_nim"
    ]["requests"] == 1


def test_runtime_chat_with_explicit_provider_uses_credential(tmp_path):
    adapter = FlakyAdapter(failures=0)
    _service, runtime = build_runtime(tmp_path, adapter, CHAMPION_VERIFIED)

    result = runtime.chat("ping", provider_ids=["nvidia_nim"], max_tokens=8)

    assert result["text"] == "PONG"
    assert result["routing"]["provider_id"] == "nvidia_nim"
    assert result["routing"]["model"] == "test/model"
    assert result["routing"]["fallbacks_used"] == 0
    assert adapter.calls == 1
