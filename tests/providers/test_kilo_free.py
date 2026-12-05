"""Tests für Kilo Free, anonymen Zugang und das NVIDIA-40-RPM-Gate."""

from __future__ import annotations

import httpx
from providers.credentials import CredentialVault, InMemoryProtector
from providers.nvidia_adapter import NvidiaAdapter
from providers.rate_gate import RateGate
from providers.service import ProviderService
from providers.store import SQLiteStore

MODELS = {
    "object": "list",
    "data": [
        {"id": "kilo-auto/free", "object": "model"},
        {"id": "minimax/minimax-m2.1:free", "object": "model"},
    ],
}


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
    ]
    assert service.store.get_provider("kilo")["selected_model"] == "kilo-auto/free"

    provider = service.select_model("kilo", "kc/kilo-auto/free")
    assert provider["selected_model"] == "kilo-auto/free"
    result = service.inference_test("kilo", "ping")
    assert result["text"] == "PONG"
    assert seen == [None, None, None]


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
