"""Tests für Kilo Free, anonymen Zugang und das NVIDIA-40-RPM-Gate."""

from __future__ import annotations

import httpx
import pytest
from fastapi.testclient import TestClient
from providers.api import create_app
from providers.base import ChatResult, ModelInfo, ProviderAuthError, ProviderError
from providers.credentials import CredentialVault, InMemoryProtector
from providers.nvidia_adapter import NvidiaAdapter
from providers.rate_gate import RateGate
from providers.runtime import ProviderRuntime
from providers.service import ProviderService
from providers.store import SQLiteStore
from providers.structured import (
    SchemaValidationError,
    validate_json_schema,
    validate_schema_supported,
)

MODELS = {
    "object": "list",
    "data": [
        {"id": "kilo-auto/free", "object": "model", "pricing": {"prompt": "0", "completion": "0"}},
        {"id": "minimax/minimax-m2.1:free", "object": "model", "pricing": {"prompt": "0", "completion": "0"}},
        {"id": "openrouter/free", "object": "model", "pricing": {"prompt": "0", "completion": "0"}},
        {"id": "stealth/tinsel-alpha", "object": "model", "pricing": {"prompt": "0", "completion": "0"}},
        {"id": "deepseek/paid", "object": "model", "pricing": {"prompt": "0.000001", "completion": "0.000002"}},
        {"id": "bad/paid:free", "object": "model", "pricing": {"prompt": "0.000001", "completion": "0.000002"}},
        {"id": "openai/gpt-5", "object": "model"},
    ],
}


def test_json_schema_enum_mismatch_is_rejected():
    with pytest.raises(SchemaValidationError, match="enum"):
        validate_json_schema("apple", {"type": "string", "enum": ["pear"]})


def test_unsupported_json_schema_keyword_is_rejected():
    with pytest.raises(SchemaValidationError, match="nicht unterstütztes"):
        validate_schema_supported({"type": "string", "pattern": "^ok$"})


def test_empty_length_response_is_an_actionable_error(tmp_path):
    class ReasoningOnlyAdapter:
        def list_models(self):
            return [
                ModelInfo(
                    "test/model:free",
                    display_name="Test Free",
                    metadata={"pricing": {"prompt": "0", "completion": "0"}},
                )
            ]

        def chat(self, **_kwargs):
            return ChatResult(
                text="",
                reasoning="reasoning ohne sichtbare Antwort",
                finish_reason="length",
                usage={"completion_tokens": 64},
                latency_ms=1.0,
            )

        def close(self):
            pass

    service = ProviderService(
        store=SQLiteStore(tmp_path / "studio.db"),
        vault=CredentialVault(SQLiteStore(tmp_path / "studio.db"), protector=InMemoryProtector()),
        adapter_factory=lambda _base, _key: ReasoningOnlyAdapter(),
    )
    service.connect("kilo", "")
    service.discover("kilo")
    service.select_model("kilo", "test/model:free")

    runtime = ProviderRuntime(service, {"strategy": "direct"})
    with pytest.raises(ProviderError, match="max_tokens"):
        runtime.inference_test("kilo", "PONG")


def test_kilo_catalog_is_anonymous_and_prefers_free_model():
    from providers.catalog import PROVIDER_SPECS

    kilo = PROVIDER_SPECS["kilo"]
    assert kilo.anonymous_allowed is True
    assert kilo.preferred_model == "kilo-auto/free"
    assert kilo.local_rpm == 200.0 / 60.0
    assert kilo.local_burst == 5


def test_nvidia_catalog_uses_40_rpm_not_840():
    from providers.catalog import PROVIDER_SPECS

    nvidia = PROVIDER_SPECS["nvidia_nim"]
    assert nvidia.local_rpm == 40.0
    assert "840" not in nvidia.notes


def test_service_factory_wires_the_local_rate_gates():
    from providers.service import PRESETS

    nvidia = PRESETS["nvidia_nim"].default_factory(
        "https://integrate.api.nvidia.com/v1", "test-key"
    )
    kilo = PRESETS["kilo"].default_factory("https://ai-gateway.kilo.ai/api/v1", "")
    assert nvidia.rate_gate is not None
    assert nvidia.rate_gate.describe() == {"requests_per_minute": 40.0, "burst": 1}
    assert kilo.rate_gate is not None
    assert kilo.rate_gate.describe()["burst"] == 5
    nvidia.close()
    kilo.close()


def test_rate_gate_waits_between_requests_and_is_injectable():
    now = [0.0]
    sleeps: list[float] = []

    def clock() -> float:
        return now[0]

    def sleeper(seconds: float) -> None:
        sleeps.append(seconds)
        now[0] += seconds

    gate = RateGate(40, burst=1, clock=clock, sleeper=sleeper)

    assert gate.acquire() == 0.0
    waited = gate.acquire()

    assert waited == 1.5
    assert sleeps == [1.5]


def test_adapter_omits_authorization_header_for_anonymous_access():
    seen: dict[str, str | None] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["authorization"] = request.headers.get("Authorization")
        return httpx.Response(200, json=MODELS)

    adapter = NvidiaAdapter(
        api_key="",
        base_url="https://ai-gateway.kilo.ai/api/v1",
        transport=httpx.MockTransport(handler),
    )
    adapter.list_models()
    adapter.close()

    assert seen["authorization"] is None


def test_kilo_service_connects_without_key_and_normalizes_alias(tmp_path):
    seen: list[str | None] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/models"):
            seen.append(request.headers.get("Authorization"))
            return httpx.Response(200, json=MODELS)
        if request.url.path.endswith("/chat/completions"):
            seen.append(request.headers.get("Authorization"))
            return httpx.Response(
                200,
                json={
                    "choices": [
                        {
                            "message": {"role": "assistant", "content": "PONG"},
                            "finish_reason": "stop",
                        }
                    ],
                    "usage": {"total_tokens": 1},
                },
            )
        return httpx.Response(404)

    store = SQLiteStore(tmp_path / "studio.db")
    vault = CredentialVault(store, protector=InMemoryProtector())
    service = ProviderService(
        store=store,
        vault=vault,
        adapter_factory=lambda _base, key: NvidiaAdapter(
            api_key=key,
            base_url="https://ai-gateway.kilo.ai/api/v1",
            transport=httpx.MockTransport(handler),
        ),
    )

    provider = service.connect("kilo", "")
    assert provider["auth_mode"] == "anonymous"
    assert provider["has_credential"] is True
    assert vault.has("kilo") is False

    models = service.discover("kilo")
    assert [model["model_id"] for model in models] == [
        "kilo-auto/free",
        "minimax/minimax-m2.1:free",
        "openrouter/free",
        "stealth/tinsel-alpha",
    ]
    assert service.store.get_provider("kilo")["selected_model"] == "kilo-auto/free"
    assert service.model_is_free("kilo", "bad/paid:free") is False

    with pytest.raises(ProviderAuthError, match="nur kostenlose Modelle"):
        service.select_model("kilo", "openai/gpt-5")

    provider = service.select_model("kilo", "kc/kilo-auto/free")
    assert provider["selected_model"] == "kilo-auto/free"
    runtime = ProviderRuntime(service, {"strategy": "direct"})
    result = runtime.inference_test("kilo", "ping")
    assert result["text"] == "PONG"
    assert seen == [None, None, None]


def test_kilo_paid_model_http_402_is_reported_honestly(tmp_path):
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/models"):
            return httpx.Response(200, json=MODELS)
        return httpx.Response(
            402,
            json={"error": {"message": "Insufficient balance", "code": 402}},
        )

    store = SQLiteStore(tmp_path / "studio.db")
    service = ProviderService(
        store=store,
        vault=CredentialVault(store, protector=InMemoryProtector()),
        adapter_factory=lambda _base, key: NvidiaAdapter(
            api_key=key,
            base_url="https://ai-gateway.kilo.ai/api/v1",
            transport=httpx.MockTransport(handler),
        ),
    )
    service.connect("kilo", "")
    service.discover("kilo")
    client = TestClient(create_app(service))

    response = client.post("/api/providers/kilo/inference-test", json={"prompt": "ping"})

    assert response.status_code == 402
    payload = response.json()
    assert payload["error"]["code"] == "payment_required"
    assert "Insufficient balance" in payload["error"]["message"]


def test_alias_auth_error_keeps_gateway_code():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            401,
            json={
                "error": {
                    "code": "PAID_MODEL_AUTH_REQUIRED",
                    "message": "You need to sign in to use this model.",
                }
            },
        )

    adapter = NvidiaAdapter(
        api_key="",
        base_url="https://ai-gateway.kilo.ai/api/v1",
        transport=httpx.MockTransport(handler),
    )

    with pytest.raises(ProviderAuthError) as excinfo:
        adapter.chat(model="kc/kilo-auto/free", messages=[])

    assert "PAID_MODEL_AUTH_REQUIRED" in str(excinfo.value)


def test_update_credential_clears_anonymous_free_filter(tmp_path):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=MODELS)

    store = SQLiteStore(tmp_path / "studio.db")
    service = ProviderService(
        store=store,
        vault=CredentialVault(store, protector=InMemoryProtector()),
        adapter_factory=lambda _base, key: NvidiaAdapter(
            api_key=key,
            base_url="https://ai-gateway.kilo.ai/api/v1",
            transport=httpx.MockTransport(handler),
        ),
    )
    service.connect("kilo", "")
    assert service.discover("kilo")
    assert store.get_provider("kilo")["extra"]["anonymous"] is True

    service.update_credential("kilo", "test-key")
    assert store.get_provider("kilo")["extra"]["anonymous"] is False
    ids = [model["model_id"] for model in service.discover("kilo")]
    assert "openai/gpt-5" in ids
    assert service.select_model("kilo", "openai/gpt-5")["selected_model"] == "openai/gpt-5"


def test_structured_schema_mismatch_is_rejected(tmp_path):
    class WrongShapeAdapter:
        def list_models(self):
            return [
                ModelInfo(
                    "test/model:free",
                    metadata={"pricing": {"prompt": "0", "completion": "0"}},
                )
            ]

        def chat(self, **_kwargs):
            return ChatResult(text='{"wrong":true}', finish_reason="stop", latency_ms=1.0)

        def close(self):
            pass

    store = SQLiteStore(tmp_path / "studio.db")
    service = ProviderService(
        store=store,
        vault=CredentialVault(store, protector=InMemoryProtector()),
        adapter_factory=lambda _base, _key: WrongShapeAdapter(),
    )
    service.connect("kilo", "")
    service.discover("kilo")
    service.select_model("kilo", "test/model:free")

    runtime = ProviderRuntime(service, {"strategy": "direct"})
    with pytest.raises(ProviderError, match="json_schema"):
        runtime.structured_test(
            "kilo",
            "status",
            schema={"type": "object", "required": ["status"]},
        )


def test_probe_rate_gate_is_shared_per_provider(tmp_path):
    store = SQLiteStore(tmp_path / "studio.db")
    service = ProviderService(
        store=store,
        vault=CredentialVault(store, protector=InMemoryProtector()),
    )

    first = service._gate_for("nvidia_nim")
    second = service._gate_for("nvidia_nim")

    assert first is second
    assert first is not None
    assert first.describe() == {"requests_per_minute": 40.0, "burst": 1}
    assert service._gate_for("groq") is None


def test_preset_view_exposes_free_mode_without_secret(tmp_path):
    store = SQLiteStore(tmp_path / "studio.db")
    service = ProviderService(
        store=store,
        vault=CredentialVault(store, protector=InMemoryProtector()),
    )

    presets = {item["preset_id"]: item for item in service.list_presets()}
    kilo = presets["kilo"]

    assert kilo["requires_api_key"] is False
    assert kilo["allows_anonymous"] is True
    assert "200 Requests/Stunde" in kilo["free_tier_note"]
    assert "api_key" not in kilo
