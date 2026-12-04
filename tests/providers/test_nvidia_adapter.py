"""Tests für den NVIDIA-NIM-Adapter (OpenAI-kompatibel) gegen MockTransport."""

from __future__ import annotations

import json

import httpx
import pytest
from providers.base import SupportStatus
from providers.nvidia_adapter import (
    NvidiaAdapter,
    ProviderAuthError,
    ProviderHTTPError,
    ProviderRateLimitError,
    ProviderTimeoutError,
)

BASE_URL = "https://integrate.api.nvidia.com/v1"


def _adapter(handler) -> NvidiaAdapter:
    transport = httpx.MockTransport(handler)
    return NvidiaAdapter(api_key="nvapi-test-key", base_url=BASE_URL, transport=transport)


def test_discover_models_parses_real_model_ids():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/models"
        assert request.headers["Authorization"] == "Bearer nvapi-test-key"
        return httpx.Response(
            200,
            json={
                "object": "list",
                "data": [
                    {"id": "nvidia/nemotron-3-ultra-550b-a55b", "object": "model"},
                    {"id": "meta/llama-3.1-70b-instruct", "object": "model"},
                ],
            },
        )

    adapter = _adapter(handler)
    models = adapter.list_models()

    ids = [m.model_id for m in models]
    assert ids == ["nvidia/nemotron-3-ultra-550b-a55b", "meta/llama-3.1-70b-instruct"]
    assert all(m.capabilities["text"] == SupportStatus.UNVERIFIED for m in models)


def test_discover_models_raises_auth_error_on_401():
    adapter = _adapter(lambda request: httpx.Response(401, json={"error": "invalid key"}))

    with pytest.raises(ProviderAuthError):
        adapter.list_models()


def test_discover_models_raises_http_error_on_500():
    adapter = _adapter(lambda request: httpx.Response(500, text="boom"))

    with pytest.raises(ProviderHTTPError) as exc:
        adapter.list_models()
    assert exc.value.status_code == 500


def test_discover_models_maps_timeout():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectTimeout("timed out", request=request)

    adapter = _adapter(handler)

    with pytest.raises(ProviderTimeoutError):
        adapter.list_models()


def test_chat_returns_text_and_usage():
    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        assert body["model"] == "nvidia/nemotron-3-ultra-550b-a55b"
        assert body["messages"] == [{"role": "user", "content": "Hallo"}]
        assert body["stream"] is False
        return httpx.Response(
            200,
            json={
                "id": "chat-1",
                "choices": [
                    {"index": 0, "message": {"role": "assistant", "content": "Hi!"}, "finish_reason": "stop"}
                ],
                "usage": {"prompt_tokens": 3, "completion_tokens": 2, "total_tokens": 5},
            },
        )

    adapter = _adapter(handler)
    result = adapter.chat(
        model="nvidia/nemotron-3-ultra-550b-a55b",
        messages=[{"role": "user", "content": "Hallo"}],
    )

    assert result.text == "Hi!"
    assert result.usage["total_tokens"] == 5
    assert result.tool_calls == []


def test_chat_structured_json_parses_response():
    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        assert body["response_format"] == {"type": "json_object"}
        return httpx.Response(
            200,
            json={
                "choices": [
                    {"message": {"role": "assistant", "content": '{"title": "Test"}'}, "finish_reason": "stop"}
                ],
                "usage": {},
            },
        )

    adapter = _adapter(handler)
    result = adapter.chat_json(
        model="nvidia/nemotron-3-ultra-550b-a55b",
        messages=[{"role": "user", "content": "JSON bitte"}],
    )

    assert result == {"title": "Test"}


def test_chat_returns_tool_calls():
    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        assert body["tools"][0]["function"]["name"] == "search"
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": None,
                            "tool_calls": [
                                {
                                    "id": "call_1",
                                    "type": "function",
                                    "function": {"name": "search", "arguments": '{"q": "x"}'},
                                }
                            ],
                        },
                        "finish_reason": "tool_calls",
                    }
                ],
                "usage": {},
            },
        )

    adapter = _adapter(handler)
    result = adapter.chat(
        model="m",
        messages=[{"role": "user", "content": "Suche"}],
        tools=[{"type": "function", "function": {"name": "search", "parameters": {}}}],
    )

    assert result.tool_calls[0]["function"]["name"] == "search"


def test_chat_maps_429_with_retry_after():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, headers={"Retry-After": "7"}, json={"error": "rate limited"})

    adapter = _adapter(handler)

    with pytest.raises(ProviderRateLimitError) as exc:
        adapter.chat(model="m", messages=[{"role": "user", "content": "x"}])
    assert exc.value.retry_after == 7.0


def test_stream_yields_delta_chunks():
    events = [
        'data: {"choices": [{"delta": {"content": "Hal"}}]}\n\n',
        'data: {"choices": [{"delta": {"content": "lo"}}]}\n\n',
        "data: [DONE]\n\n",
    ]

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        assert body["stream"] is True
        return httpx.Response(200, text="".join(events))

    adapter = _adapter(handler)

    chunks = list(adapter.stream_chat(model="m", messages=[{"role": "user", "content": "x"}]))

    assert chunks == ["Hal", "lo"]


def test_health_check_reports_latency_and_status():
    adapter = _adapter(
        lambda request: httpx.Response(200, json={"data": [{"id": "m"}]})
    )

    health = adapter.health_check()

    assert health.ok is True
    assert health.status_code == 200
    assert health.latency_ms >= 0


def test_unknown_kwargs_are_not_invented():
    """Der Adapter darf nur dokumentierte OpenAI-Parameter durchreichen."""

    captured: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured.update(json.loads(request.content))
        return httpx.Response(
            200, json={"choices": [{"message": {"content": "ok"}, "finish_reason": "stop"}], "usage": {}}
        )

    adapter = _adapter(handler)
    adapter.chat(
        model="m",
        messages=[{"role": "user", "content": "x"}],
        temperature=0.2,
        max_tokens=64,
    )

    assert captured["temperature"] == 0.2
    assert captured["max_tokens"] == 64
    assert "tools" not in captured
