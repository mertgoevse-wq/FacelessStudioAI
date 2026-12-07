"""Laufzeit-Verdrahtung: Orchestrator + Champion im echten Provider-Service."""

from __future__ import annotations

import json

import httpx
import pytest
from fastapi.testclient import TestClient
from providers.api import create_app
from providers.base import ChatResult, ModelInfo, ProviderConnectionError
from providers.credentials import CredentialVault, InMemoryProtector
from providers.openai_compat import OpenAICompatibleAdapter
from providers.orchestrator import (
    BudgetExceededError,
    ProviderUnavailableError,
    RequestBudget,
)
from providers.policy import ProviderCostPolicyError
from providers.runtime import ProviderRuntime
from providers.service import ProviderService
from providers.store import SQLiteStore

KILO_MODELS = {
    "data": [
        {"id": "kilo-auto/free"},
        {"id": "openai/gpt-5"},
    ]
}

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
        return [
            ModelInfo(
                "test/model:free",
                display_name="Test Model",
                metadata={"pricing": {"prompt": "0", "completion": "0"}},
            )
        ]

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
    now = [0.0]

    def clock() -> float:
        return now[0]

    def sleeper(seconds: float) -> None:
        now[0] += seconds

    runtime = ProviderRuntime(
        service,
        champion,
        adapter_factory=lambda _provider_id: adapter,
        sleeper=sleeper,
        clock=clock,
    )
    return service, runtime


class PaidAdapter(FlakyAdapter):
    def list_models(self):
        return [ModelInfo("test/paid")]


class UnpricedAdapter(FlakyAdapter):
    def __init__(self) -> None:
        super().__init__(failures=0)

    def list_models(self):
        return [ModelInfo("llama-3.3-70b-versatile")]


class KnownPaidAdapter(FlakyAdapter):
    def list_models(self):
        return [
            ModelInfo(
                "known/paid",
                metadata={"pricing": {"prompt": "0.001", "completion": "0.002"}},
            )
        ]


def test_automatic_fallback_skips_paid_route(tmp_path):
    adapter = PaidAdapter()
    _service, runtime = build_runtime(tmp_path, adapter, CHAMPION_VERIFIED)

    with pytest.raises(ProviderUnavailableError):
        runtime.chat("PING")

    assert adapter.calls == 0
    assert runtime.describe()["free_only"] is True


def test_explicit_known_paid_route_is_still_blocked(tmp_path):
    adapter = KnownPaidAdapter()
    _service, runtime = build_runtime(tmp_path, adapter, CHAMPION_VERIFIED)

    with pytest.raises(BudgetExceededError, match="bekannte Kosten"):
        runtime.inference_test("nvidia_nim", "PING")

    assert adapter.calls == 0


def test_explicit_unpriced_provider_is_blocked_without_opt_in(tmp_path):
    adapter = UnpricedAdapter()
    service, runtime = build_runtime(tmp_path, adapter, CHAMPION_VERIFIED)

    with pytest.raises(ProviderCostPolicyError, match="keinen belegten Preis"):
        runtime.inference_test("nvidia_nim", "PING")
    assert adapter.calls == 0

    service.set_cost_policy("nvidia_nim", allow_unknown_price=True)
    result = runtime.inference_test("nvidia_nim", "PING")
    assert result["text"] == "PONG"
    assert result["cost_status"] == "unknown"
    assert adapter.calls == 1

    # An explicit opt-in never turns an unknown price into an automatic fallback.
    with pytest.raises(ProviderUnavailableError):
        runtime.chat("PING")


def test_stream_respects_zero_request_budget(tmp_path):
    adapter = FlakyAdapter()
    service, _runtime = build_runtime(tmp_path, adapter, CHAMPION_VERIFIED)
    limited = ProviderRuntime(
        service,
        CHAMPION_VERIFIED,
        adapter_factory=lambda _provider_id: adapter,
        budget=RequestBudget(max_requests=0),
    )

    with pytest.raises(BudgetExceededError):
        limited.open_stream("PONG")
    assert adapter.calls == 0
    assert limited.describe()["orchestrator"]["budget"]["max_requests"] == 0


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


def test_anonymous_kilo_works_with_explicit_runtime_target(tmp_path):
    adapter = FlakyAdapter(failures=0)
    store = SQLiteStore(tmp_path / "studio.db")
    service = ProviderService(
        store=store,
        vault=CredentialVault(store, protector=InMemoryProtector()),
        adapter_factory=lambda _base, _key: adapter,
    )
    service.connect("kilo", "")
    service.discover("kilo")
    service.select_model("kilo", "test/model:free")
    now = [0.0]

    def clock() -> float:
        return now[0]

    def sleeper(seconds: float) -> None:
        now[0] += seconds

    runtime = ProviderRuntime(
        service,
        CHAMPION_VERIFIED,
        adapter_factory=lambda _provider_id: adapter,
        sleeper=sleeper,
        clock=clock,
    )

    result = runtime.chat("ping", max_tokens=8)

    assert result["text"] == "PONG"
    assert result["routing"]["provider_id"] == "kilo"
    assert result["routing"]["targets"] == [{"provider_id": "kilo", "model": "test/model:free"}]


def _kilo_app(tmp_path, handler, champion=CHAMPION_DIRECT):
    store = SQLiteStore(tmp_path / "studio.db")
    service = ProviderService(
        store=store,
        vault=CredentialVault(store, protector=InMemoryProtector()),
        adapter_factory=lambda base, key: OpenAICompatibleAdapter(
            provider_id="kilo",
            display_name="Kilo AI Gateway",
            base_url=base,
            api_key=key,
            transport=httpx.MockTransport(handler),
        ),
    )
    service.connect("kilo", "")
    service.discover("kilo")
    service.select_model("kilo", "kilo-auto/free")
    runtime = ProviderRuntime(service, champion)
    return TestClient(create_app(service, runtime=runtime)), service, runtime


def _kilo_handler(request: httpx.Request) -> httpx.Response:
    if request.url.path.endswith("/models"):
        return httpx.Response(200, json=KILO_MODELS)
    body = json.loads(request.read().decode())
    if body.get("stream"):
        return httpx.Response(
            200,
            headers={
                "content-type": "text/event-stream",
                "x-kilo-resolved-model": "reflection/beam-contributor",
            },
            content=(
                b'data: {"choices":[{"delta":{"reasoning":"kurz "}}]}\n\n'
                b'data: {"choices":[{"delta":{"content":"PONG"}}]}\n\n'
                b'data: {"choices":[],"usage":{"total_tokens":9}}\n\n'
                b'data: {"choices":[{"delta":{},"finish_reason":"stop"}]}\n\n'
                b"data: [DONE]\n\n"
            ),
        )
    if body.get("response_format"):
        return httpx.Response(
            200,
            headers={"x-kilo-resolved-model": "reflection/beam-contributor"},
            json={
                "model": "reflection/beam-contributor",
                "choices": [
                    {
                        "message": {
                            "content": '{"status":"ok","provider":"kilo"}',
                            "reasoning": "JSON bauen",
                        },
                        "finish_reason": "stop",
                    }
                ],
                "usage": {"total_tokens": 12},
            },
        )
    return httpx.Response(
        200,
        headers={"x-kilo-resolved-model": "reflection/beam-contributor"},
        json={
            "model": "reflection/beam-contributor",
            "choices": [
                {
                    "message": {"content": "PONG", "reasoning": "kurz"},
                    "finish_reason": "stop",
                }
            ],
            "usage": {"total_tokens": 7},
        },
    )


def test_kilo_inference_reports_resolved_model_and_reasoning(tmp_path):
    client, _service, _runtime = _kilo_app(tmp_path, _kilo_handler)

    response = client.post("/api/providers/kilo/inference-test", json={"prompt": "ping"})

    assert response.status_code == 200
    payload = response.json()
    assert payload["text"] == "PONG"
    assert payload["reasoning"] == "kurz"
    assert payload["resolved_model"] == "reflection/beam-contributor"
    assert payload["usage"]["total_tokens"] == 7


def test_kilo_stream_endpoint_returns_real_sse_events(tmp_path):
    client, service, _runtime = _kilo_app(tmp_path, _kilo_handler)

    response = client.post(
        "/api/providers/kilo/chat/stream", json={"prompt": "ping", "max_tokens": 16}
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    events = [
        json.loads(line[len("data: ") :])
        for line in response.text.splitlines()
        if line.startswith("data: ")
    ]
    assert events[0]["type"] == "start"
    assert events[0]["provider_id"] == "kilo"
    assert any(
        event.get("type") == "delta"
        and event.get("text") == "PONG"
        and event.get("reasoning") == ""
        for event in events
    )
    assert any(
        event.get("type") == "delta" and event.get("reasoning") == "kurz "
        for event in events
    )
    done = [event for event in events if event.get("type") == "done"][-1]
    assert done["finish_reason"] == "stop"
    assert done["usage"]["total_tokens"] == 9
    assert done["provider_id"] == "kilo"
    model = service.store.get_model("kilo", "kilo-auto/free")
    assert model["capabilities"]["streaming"] == "supported"


def test_kilo_structured_endpoint_returns_parsed_json(tmp_path):
    client, service, _runtime = _kilo_app(tmp_path, _kilo_handler)

    response = client.post(
        "/api/providers/kilo/structured-test", json={"prompt": "status"}
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["json"] == {"status": "ok", "provider": "kilo"}
    assert payload["response_format"] == "json_object"
    assert payload["resolved_model"] == "reflection/beam-contributor"
    model = service.store.get_model("kilo", "kilo-auto/free")
    assert model["capabilities"]["structured_output"] == "supported"


def test_runtime_uses_catalog_rate_limits(tmp_path):
    store = SQLiteStore(tmp_path / "studio.db")
    service = ProviderService(
        store=store,
        vault=CredentialVault(store, protector=InMemoryProtector()),
    )
    runtime = ProviderRuntime(service, CHAMPION_DIRECT)

    assert runtime._limit_for("nvidia_nim").requests_per_second == pytest.approx(40 / 60)
    assert runtime._limit_for("kilo").requests_per_second == pytest.approx(200 / 3600)
    assert runtime._limit_for("unknown").requests_per_second == 0.5


def test_runtime_chat_with_explicit_provider_uses_credential(tmp_path):
    adapter = FlakyAdapter(failures=0)
    _service, runtime = build_runtime(tmp_path, adapter, CHAMPION_VERIFIED)

    result = runtime.chat("ping", provider_ids=["nvidia_nim"], max_tokens=8)

    assert result["text"] == "PONG"
    assert result["routing"]["provider_id"] == "nvidia_nim"
    assert result["routing"]["model"] == "test/model:free"
    assert result["routing"]["fallbacks_used"] == 0
    assert adapter.calls == 1


def test_runtime_chat_resolves_a_role_from_the_caster(tmp_path):
    adapter = FlakyAdapter(failures=0)
    _service, runtime = build_runtime(tmp_path, adapter, CHAMPION_VERIFIED)

    result = runtime.chat("ping", role="writer", max_tokens=8)

    assert result["text"] == "PONG"
    assert result["routing"]["role"] == "writer"
    assert result["routing"]["role_applied"] is True
    assert result["routing"]["role_fallback"] is False
    assert result["routing"]["targets"][0]["model"] == "test/model:free"
    assert adapter.calls == 1


def test_runtime_chat_reports_role_fallback_without_a_free_role_route(tmp_path):
    adapter = FlakyAdapter(failures=0)
    _service, runtime = build_runtime(tmp_path, adapter, CHAMPION_VERIFIED)

    result = runtime.chat("ping", role="image", max_tokens=8)

    assert result["text"] == "PONG"
    assert result["routing"]["role"] == "image"
    assert result["routing"]["role_applied"] is False
    assert result["routing"]["role_fallback"] is True


def test_role_retries_another_verified_model_from_the_same_provider(tmp_path):
    class SameProviderModels(FlakyAdapter):
        def list_models(self):
            return [
                ModelInfo(name, metadata={"pricing": {"prompt": "0", "completion": "0"}})
                for name in ("test/first", "test/second")
            ]

        def chat(self, **kwargs):
            if kwargs["model"] == "test/first":
                return ChatResult(text="", finish_reason="length")
            return ChatResult(text="PONG", finish_reason="stop")

    _service, runtime = build_runtime(tmp_path, SameProviderModels(), CHAMPION_VERIFIED)
    result = runtime.chat("ping", role="writer")
    assert result["text"] == "PONG" and result["routing"]["model"] == "test/second"
    assert result["routing"]["attempted"][0]["model"] == "test/first"


def test_crew_role_slots_distribute_free_routes_without_paid_targets(tmp_path):
    adapter = FlakyAdapter(failures=0)
    store = SQLiteStore(tmp_path / "studio.db")
    service = ProviderService(
        store=store,
        vault=CredentialVault(store, protector=InMemoryProtector()),
        adapter_factory=lambda _base, _key: adapter,
    )
    service.connect("nvidia_nim", "nvapi-test-secret")
    service.discover("nvidia_nim")
    service.connect("pollinations", "")
    service.discover("pollinations")
    runtime = ProviderRuntime(
        service, CHAMPION_VERIFIED, adapter_factory=lambda _provider_id: adapter
    )

    routes = {role: runtime._role_targets(role)[0] for role in (
        "writer", "researcher", "cinematographer", "sound", "qa"
    )}

    assert routes["writer"][0][0] == "nvidia_nim"
    assert routes["researcher"][0][0] == "pollinations"
    assert routes["cinematographer"][0][0] == "nvidia_nim"
    assert routes["sound"][0][0] == "pollinations"
    assert routes["qa"][0][0] == "nvidia_nim"
    assert all(
        decision.status.value == "free"
        for _role, targets in routes.items()
        for _provider, _model, decision in [runtime._target(targets[0][0])]
    )
