"""Strikte 0-EUR-Policy und ehrliche Modell-Fähigkeiten.

Die Tests belegen vier Regeln:

* verifizierte Nullpreise und lokale Endpunkte sind erlaubt,
* bekannte Kosten bleiben immer gesperrt,
* unbekannte Preise sind ohne ausdrückliche, persistierte Freigabe gesperrt,
* automatische Fallbacks verwenden niemals unbekannte oder bezahlte Modelle.
"""

from __future__ import annotations

import json

import pytest
from providers.base import (
    ChatResult,
    ModelInfo,
    ProviderHTTPError,
    ProviderRateLimitError,
)
from providers.credentials import CredentialVault, InMemoryProtector
from providers.openai_compat import OpenAICompatibleAdapter
from providers.orchestrator import ProviderUnavailableError
from providers.policy import ProviderCostPolicyError
from providers.probe import probe_provider
from providers.runtime import ProviderRuntime
from providers.service import ProviderService
from providers.store import SQLiteStore

CHAMPION = {"version": 1, "strategy": "direct", "source": "test"}


def _store(tmp_path) -> SQLiteStore:
    return SQLiteStore(tmp_path / "studio.db")


def _service(tmp_path, adapter) -> ProviderService:
    store = _store(tmp_path)
    return ProviderService(
        store=store,
        vault=CredentialVault(store, protector=InMemoryProtector()),
        adapter_factory=lambda _base, _key: adapter,
    )


def _runtime(service: ProviderService, adapter) -> ProviderRuntime:
    now = [0.0]

    def clock() -> float:
        return now[0]

    def sleeper(seconds: float) -> None:
        now[0] += seconds

    return ProviderRuntime(
        service,
        CHAMPION,
        adapter_factory=lambda _provider_id: adapter,
        sleeper=sleeper,
        clock=clock,
    )


class MatrixAdapter:
    """Antwortet je Modell unterschiedlich, damit Fähigkeiten ehrlich bleiben."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, bool]] = []

    def list_models(self):
        free = {"pricing": {"prompt": "0", "completion": "0"}}
        return [
            ModelInfo("good/free", metadata=free),
            ModelInfo("prose/free", metadata=free),
            ModelInfo("rejects-json/free", metadata=free),
            ModelInfo("unavailable/free", metadata=free),
            ModelInfo("length/free", metadata=free),
            ModelInfo("chat-rejects/free", metadata=free),
            ModelInfo("json-length/free", metadata=free),
            ModelInfo("scalar-json/free", metadata=free),
        ]

    def chat(self, *, model, response_format=None, **_kwargs):
        self.calls.append((model, response_format is not None))
        if model == "unavailable/free":
            raise ProviderHTTPError("HTTP 404: model not found", status_code=404)
        if model == "length/free":
            return ChatResult(
                text="",
                reasoning="reasoning only",
                finish_reason="length",
                latency_ms=1.0,
            )
        if model == "scalar-json/free" and response_format is not None:
            return ChatResult(text='"hello"', finish_reason="stop", latency_ms=1.0)
        if model == "json-length/free" and response_format is not None:
            return ChatResult(
                text="",
                reasoning="reasoning only",
                finish_reason="length",
                latency_ms=1.0,
            )
        if model == "chat-rejects/free" and response_format is None:
            raise ProviderHTTPError("HTTP 400: plain chat unsupported", status_code=400)
        if model == "rejects-json/free" and response_format is not None:
            raise ProviderHTTPError("HTTP 400: response_format unsupported", status_code=400)
        if response_format is not None:
            if model == "prose/free":
                return ChatResult(text="Das ist kein JSON.", finish_reason="stop", latency_ms=1.0)
            return ChatResult(
                text=json.dumps({"status": "ok"}),
                finish_reason="stop",
                latency_ms=1.0,
            )
        return ChatResult(text="PONG", finish_reason="stop", latency_ms=1.0)


class UnpricedAdapter:
    def __init__(self) -> None:
        self.calls = 0

    def list_models(self):
        return [ModelInfo("unknown/model")]

    def chat(self, **_kwargs):
        self.calls += 1
        return ChatResult(text="PONG", finish_reason="stop", latency_ms=1.0)

    def stream_chat_events(self, **_kwargs):
        self.calls += 1
        yield {"type": "meta", "model": "unknown/model"}
        yield {"type": "delta", "text": "PONG", "reasoning": ""}
        yield {"type": "done", "finish_reason": "stop", "complete": True, "usage": {}}


class KnownPaidAdapter:
    def __init__(self) -> None:
        self.calls = 0

    def list_models(self):
        return [
            ModelInfo(
                "known/paid",
                metadata={"pricing": {"prompt": "0.001", "completion": "0.002"}},
            )
        ]

    def chat(self, **_kwargs):
        self.calls += 1
        return ChatResult(text="PONG", finish_reason="stop", latency_ms=1.0)


class RateLimitedAdapter:
    def list_models(self):
        return [ModelInfo("limited/free", metadata={"pricing": {"prompt": "0", "completion": "0"}})]

    def chat(self, **_kwargs):
        raise ProviderRateLimitError("slow down", retry_after=60)


class ReservedIdAdapter:
    def __init__(self, metadata: dict | None) -> None:
        self.metadata = metadata or {}
        self.calls = 0

    def list_models(self):
        return [ModelInfo("kilo-auto/free", metadata=self.metadata)]

    def chat(self, **_kwargs):
        self.calls += 1
        return ChatResult(text="PONG", finish_reason="stop", latency_ms=1.0)


class BilledAdapter:
    def __init__(self, usage: dict | None = None) -> None:
        self.calls = 0
        self.usage = usage or {"cost": 0.0004, "total_tokens": 3}

    def list_models(self):
        return [ModelInfo("billed/free", metadata={"pricing": {"prompt": "0", "completion": "0"}})]

    def chat(self, **_kwargs):
        self.calls += 1
        return ChatResult(
            text="PONG",
            finish_reason="stop",
            usage=self.usage,
            latency_ms=1.0,
        )


class BlankStreamAdapter:
    def __init__(self) -> None:
        self.calls = 0

    def list_models(self):
        return [ModelInfo("blank-stream/free", metadata={"pricing": {"prompt": "0", "completion": "0"}})]

    def stream_chat_events(self, **_kwargs):
        self.calls += 1
        yield {"type": "meta", "model": "blank-stream/free"}
        yield {
            "type": "done",
            "finish_reason": "stop",
            "complete": True,
            "usage": {},
        }


def _prepare(service: ProviderService, adapter, model: str) -> None:
    service.connect("nvidia_nim", "nvapi-test")
    service.discover("nvidia_nim")
    service.select_model("nvidia_nim", model)


def test_verified_free_model_has_a_free_decision(tmp_path):
    adapter = MatrixAdapter()
    service = _service(tmp_path, adapter)
    _prepare(service, adapter, "good/free")

    decision = service.cost_decision("nvidia_nim", "good/free")

    assert decision.status == "free"
    assert decision.explicit_allowed is True
    assert decision.automatic_allowed is True
    assert "Preis-Metadaten" in decision.evidence


def test_unknown_price_is_blocked_before_the_adapter_is_called(tmp_path):
    adapter = UnpricedAdapter()
    service = _service(tmp_path, adapter)
    _prepare(service, adapter, "unknown/model")
    runtime = _runtime(service, adapter)

    with pytest.raises(ProviderCostPolicyError, match="keinen belegten Preis"):
        runtime.inference_test("nvidia_nim", "PING")

    assert adapter.calls == 0
    assert service.cost_decision("nvidia_nim", "unknown/model").status == "unknown"


def test_unknown_price_opt_in_is_explicit_and_never_used_for_automatic_fallback(tmp_path):
    adapter = UnpricedAdapter()
    service = _service(tmp_path, adapter)
    _prepare(service, adapter, "unknown/model")
    runtime = _runtime(service, adapter)

    with pytest.raises(ProviderUnavailableError):
        runtime.chat("PING")
    assert adapter.calls == 0

    provider = service.set_cost_policy("nvidia_nim", allow_unknown_price=True)
    assert provider["allow_unknown_price"] is True

    # Explicit selection after a deliberate opt-in may run.
    result = runtime.inference_test("nvidia_nim", "PING")
    assert result["text"] == "PONG"
    assert result["cost_status"] == "unknown"
    assert adapter.calls == 1

    # The automatic path remains free-only even with the opt-in.
    with pytest.raises(ProviderUnavailableError):
        runtime.chat("PING")
    assert adapter.calls == 1


def test_known_paid_model_stays_blocked_even_with_unknown_price_opt_in(tmp_path):
    adapter = KnownPaidAdapter()
    service = _service(tmp_path, adapter)
    _prepare(service, adapter, "known/paid")
    service.set_cost_policy("nvidia_nim", allow_unknown_price=True)
    runtime = _runtime(service, adapter)

    with pytest.raises(ProviderCostPolicyError, match="bekannte Kosten"):
        runtime.inference_test("nvidia_nim", "PING")
    assert adapter.calls == 0


def test_reserved_free_id_is_scoped_to_kilo_and_paid_evidence_wins(tmp_path):
    paid_adapter = ReservedIdAdapter(
        {"pricing": {"prompt": "0.001", "completion": "0.002"}}
    )
    service = _service(tmp_path, paid_adapter)
    _prepare(service, paid_adapter, "kilo-auto/free")
    service.set_cost_policy("nvidia_nim", allow_unknown_price=True)
    runtime = _runtime(service, paid_adapter)

    decision = service.cost_decision("nvidia_nim", "kilo-auto/free")
    assert decision.status == "paid"
    assert decision.explicit_allowed is False
    with pytest.raises(ProviderCostPolicyError, match="bekannte Kosten"):
        runtime.inference_test("nvidia_nim", "PING")
    assert paid_adapter.calls == 0
    # Auch ein automatischer Fallback darf die reservierte ID nicht nutzen.
    with pytest.raises(ProviderUnavailableError):
        runtime.chat("PING")
    assert paid_adapter.calls == 0

    unknown_adapter = ReservedIdAdapter(None)
    unknown_service = _service(tmp_path / "unknown", unknown_adapter)
    _prepare(unknown_service, unknown_adapter, "kilo-auto/free")
    assert (
        unknown_service.cost_decision("nvidia_nim", "kilo-auto/free").status
        == "unknown"
    )
    with pytest.raises(ProviderCostPolicyError, match="keinen belegten Preis"):
        _runtime(unknown_service, unknown_adapter).inference_test(
            "nvidia_nim", "PING"
        )
    assert unknown_adapter.calls == 0


def test_actual_reported_cost_blocks_the_model_for_future_calls(tmp_path):
    adapter = BilledAdapter()
    service = _service(tmp_path, adapter)
    _prepare(service, adapter, "billed/free")
    runtime = _runtime(service, adapter)

    with pytest.raises(ProviderCostPolicyError, match="tatsächliche Kosten"):
        runtime.inference_test("nvidia_nim", "PING")

    assert adapter.calls == 1
    model = service.store.get_model("nvidia_nim", "billed/free")
    assert model["metadata"]["observed_cost_usd"] == pytest.approx(0.0004)
    assert service.cost_decision("nvidia_nim", "billed/free").status == "paid"

    # Discovery with fresh zero-priced metadata must not erase the observation.
    service.discover("nvidia_nim")
    assert service.cost_decision("nvidia_nim", "billed/free").status == "paid"
    restarted_service = ProviderService(
        store=service.store,
        vault=service.vault,
        adapter_factory=lambda _base, _key: adapter,
    )
    restarted = _runtime(restarted_service, adapter)
    with pytest.raises(ProviderCostPolicyError):
        restarted.inference_test("nvidia_nim", "PING")
    assert adapter.calls == 1


def test_nested_cost_details_cannot_hide_behind_top_level_zero(tmp_path):
    adapter = BilledAdapter(
        usage={"cost": 0, "cost_details": {"upstream_inference_cost": 0.01}}
    )
    service = _service(tmp_path, adapter)
    _prepare(service, adapter, "billed/free")
    runtime = _runtime(service, adapter)

    with pytest.raises(ProviderCostPolicyError, match="tatsächliche Kosten"):
        runtime.inference_test("nvidia_nim", "PING")

    model = service.store.get_model("nvidia_nim", "billed/free")
    assert model["metadata"]["observed_cost_usd"] == pytest.approx(0.01)
    assert service.cost_decision("nvidia_nim", "billed/free").status == "paid"


def test_cost_incident_is_persisted_when_the_model_row_is_missing(tmp_path):
    adapter = BilledAdapter()
    service = _service(tmp_path, adapter)
    service.connect("kilo", "")
    service.store.set_selected_model("kilo", "kilo-auto/free")
    runtime = _runtime(service, adapter)

    with pytest.raises(ProviderCostPolicyError, match="tatsächliche Kosten"):
        runtime.inference_test("kilo", "PING")

    model = service.store.get_model("kilo", "kilo-auto/free")
    assert model is not None
    assert model["metadata"]["observed_cost_usd"] == pytest.approx(0.0004)
    with pytest.raises(ProviderCostPolicyError):
        runtime.inference_test("kilo", "PING")
    assert adapter.calls == 1


def test_blank_stream_is_not_marked_as_streaming_supported(tmp_path):
    adapter = BlankStreamAdapter()
    service = _service(tmp_path, adapter)
    _prepare(service, adapter, "blank-stream/free")
    runtime = _runtime(service, adapter)

    _meta, events = runtime.open_stream("PING", provider_ids=["nvidia_nim"])
    received = list(events)

    assert any(event.get("type") == "error" for event in received)
    model = service.store.get_model("nvidia_nim", "blank-stream/free")
    assert model["capabilities"].get("streaming") != "supported"
    assert adapter.calls == 1


def test_local_endpoint_is_zero_cost_without_an_opt_in(tmp_path):
    adapter = MatrixAdapter()
    store = _store(tmp_path)
    service = ProviderService(
        store=store,
        vault=CredentialVault(store, protector=InMemoryProtector()),
        adapter_factory=lambda _base, _key: adapter,
    )
    service.connect_custom(
        display_name="Lokales Modell",
        base_url="http://127.0.0.1:1234/v1",
        api_key="local-no-cost",
    )
    provider = service.store.get_provider("custom-lokales-modell")
    assert provider is not None
    service.discover(provider["provider_id"])
    service.select_model(provider["provider_id"], "good/free")
    runtime = _runtime(service, adapter)

    result = runtime.inference_test(provider["provider_id"], "PING")

    assert result["text"] == "PONG"
    assert result["cost_status"] == "local"


def test_stream_and_structured_paths_apply_the_same_unknown_price_block(tmp_path):
    adapter = UnpricedAdapter()
    service = _service(tmp_path, adapter)
    _prepare(service, adapter, "unknown/model")
    runtime = _runtime(service, adapter)

    with pytest.raises(ProviderCostPolicyError):
        runtime.open_stream("PING", provider_ids=["nvidia_nim"])
    with pytest.raises(ProviderCostPolicyError):
        runtime.structured_test("nvidia_nim", "JSON")
    assert adapter.calls == 0

    service.set_cost_policy("nvidia_nim", allow_unknown_price=True)
    _meta, events = runtime.open_stream("PING", provider_ids=["nvidia_nim"])
    assert list(events)  # Der opt-in wirkt auch für Streaming.

    with pytest.raises(ProviderUnavailableError):
        runtime.chat("PING")


def test_capability_probe_marks_unsupported_models_and_preserves_them(tmp_path):
    adapter = MatrixAdapter()
    service = _service(tmp_path, adapter)
    service.connect("nvidia_nim", "nvapi-test")
    service.discover("nvidia_nim")
    service.select_model("nvidia_nim", "good/free")
    runtime = _runtime(service, adapter)

    payload = runtime.capability_probe(
        "nvidia_nim",
        model_ids=[
            "good/free",
            "prose/free",
            "rejects-json/free",
            "unavailable/free",
            "length/free",
            "chat-rejects/free",
            "json-length/free",
            "scalar-json/free",
        ],
        limit=8,
    )

    results = {item["model_id"]: item for item in payload["results"]}
    assert payload["summary"]["json_unverified"] >= 2
    assert results["good/free"]["text"]["status"] == "supported"
    assert results["good/free"]["structured_output"]["status"] == "supported"
    assert results["prose/free"]["text"]["status"] == "supported"
    assert results["prose/free"]["structured_output"]["status"] == "unsupported"
    assert results["rejects-json/free"]["structured_output"]["status"] == "unsupported"
    assert results["unavailable/free"]["text"]["status"] == "unsupported"
    # JSON wird nach einem Chat-Fehler separat geprüft, nicht blind kopiert.
    assert results["chat-rejects/free"]["text"]["status"] == "unsupported"
    assert results["chat-rejects/free"]["structured_output"]["status"] == "supported"
    # Ein durch max_tokens abgeschnittener Lauf ist kein Modellfehler.
    assert results["length/free"]["text"]["status"] == "unverified"
    assert results["length/free"]["structured_output"]["status"] == "unverified"
    assert results["json-length/free"]["structured_output"]["status"] == "unverified"
    # json_object verlangt ein Objekt; ein skalares JSON ist keine Struktur.
    assert results["scalar-json/free"]["structured_output"]["status"] == "unsupported"

    # Discovery must not turn a failed test back into an unverified/available model.
    service.discover("nvidia_nim")
    persisted = {
        model["model_id"]: model for model in service.list_models_view("nvidia_nim")
    }
    assert persisted["unavailable/free"]["capabilities"]["text"] == "unsupported"
    assert persisted["prose/free"]["capabilities"]["structured_output"] == "unsupported"
    assert persisted["prose/free"]["capabilities"]["text"] == "supported"
    assert persisted["unavailable/free"]["capability_evidence"]["text"]["detail"]


def test_capability_probe_does_not_claim_unsupported_for_rate_limits(tmp_path):
    adapter = RateLimitedAdapter()
    service = _service(tmp_path, adapter)
    service.connect("nvidia_nim", "nvapi-test")
    service.discover("nvidia_nim")
    service.select_model("nvidia_nim", "limited/free")
    runtime = _runtime(service, adapter)

    payload = runtime.capability_probe("nvidia_nim", model_ids=["limited/free"])

    result = payload["results"][0]
    assert result["text"]["status"] == "unverified"
    model = service.store.get_model("nvidia_nim", "limited/free")
    assert model["capabilities"]["text"] == "unverified"


def test_probe_script_respects_zero_cost_policy(tmp_path):
    adapter = UnpricedAdapter()
    service = _service(tmp_path, adapter)
    service.connect("nvidia_nim", "nvapi-test")
    runtime = _runtime(service, adapter)

    probe = probe_provider(
        service,
        runtime,
        "nvidia_nim",
        timeout_note=1.0,
        json_test=True,
    )

    assert probe.chat_ok is False
    assert "0-EUR" in (probe.error or "")
    assert adapter.calls == 0


def test_probe_script_preserves_pricing_metadata(tmp_path):
    adapter = ReservedIdAdapter(
        {"pricing": {"prompt": "0", "completion": "0"}}
    )
    service = _service(tmp_path, adapter)
    service.connect("nvidia_nim", "nvapi-test")
    runtime = _runtime(service, adapter)

    probe = probe_provider(
        service,
        runtime,
        "nvidia_nim",
        timeout_note=1.0,
        json_test=False,
    )

    assert probe.chat_ok is True
    model = service.store.get_model("nvidia_nim", "kilo-auto/free")
    assert model["metadata"]["pricing"] == {"prompt": "0", "completion": "0"}


def test_kilo_alias_is_normalized_before_policy_and_adapter(tmp_path):
    seen: list[str] = []

    def handler(request):
        if request.url.path.endswith("/models"):
            return __import__("httpx").Response(
                200,
                json={
                    "data": [
                        {
                            "id": "kilo-auto/free",
                            "pricing": {"prompt": "0", "completion": "0"},
                        }
                    ]
                },
            )
        body = json.loads(request.read().decode())
        seen.append(body["model"])
        return __import__("httpx").Response(
            200,
            json={
                "choices": [{"message": {"content": "PONG"}, "finish_reason": "stop"}],
                "usage": {"total_tokens": 1},
            },
        )

    import httpx

    store = _store(tmp_path)
    service = ProviderService(
        store=store,
        vault=CredentialVault(store, protector=InMemoryProtector()),
        adapter_factory=lambda base, key: OpenAICompatibleAdapter(
            provider_id="kilo",
            display_name="Kilo",
            base_url=base,
            api_key=key,
            transport=httpx.MockTransport(handler),
        ),
    )
    service.connect("kilo", "")
    service.discover("kilo")
    service.select_model("kilo", "kc/kilo-auto/free")
    runtime = _runtime(service, service.adapter_for("kilo"))

    result = runtime.inference_test("kilo", "PING")

    assert result["model_id"] == "kilo-auto/free"
    assert seen == ["kilo-auto/free"]
