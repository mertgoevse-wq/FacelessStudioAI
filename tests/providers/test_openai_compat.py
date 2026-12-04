"""Tests für den generischen OpenAI-kompatiblen Adapter."""

from __future__ import annotations

import httpx
import pytest
from providers.base import ProviderAuthError, ProviderRateLimitError
from providers.openai_compat import OpenAICompatibleAdapter


def _adapter(handler, **kwargs) -> OpenAICompatibleAdapter:
    return OpenAICompatibleAdapter(
        provider_id="groq",
        display_name="Groq",
        base_url="https://api.groq.test/v1",
        api_key="test-key",
        transport=httpx.MockTransport(handler),
        **kwargs,
    )


def test_list_models_parses_openai_envelope():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path.endswith("/models")
        return httpx.Response(200, json={"data": [{"id": "llama-3.3-70b"}]})

    models = _adapter(handler).list_models()

    assert [m.model_id for m in models] == ["llama-3.3-70b"]


def test_chat_returns_text_usage_and_latency():
    def handler(request: httpx.Request) -> httpx.Response:
        body = request.read().decode()
        assert '"model":"llama-3.3-70b"' in body
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": "PONG"}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 2, "completion_tokens": 1, "total_tokens": 3},
            },
        )

    result = _adapter(handler).chat(
        model="llama-3.3-70b", messages=[{"role": "user", "content": "ping"}]
    )

    assert result.text == "PONG"
    assert result.usage["total_tokens"] == 3
    assert result.latency_ms >= 0


def test_auth_error_is_mapped():
    adapter = _adapter(lambda request: httpx.Response(401, json={"error": "bad key"}))

    with pytest.raises(ProviderAuthError):
        adapter.list_models()


def test_rate_limit_preserves_retry_after():
    adapter = _adapter(
        lambda request: httpx.Response(429, headers={"Retry-After": "7"}, json={"error": "slow"})
    )

    with pytest.raises(ProviderRateLimitError) as excinfo:
        adapter.chat(model="m", messages=[{"role": "user", "content": "x"}])

    assert excinfo.value.retry_after == 7.0


def test_stream_chat_yields_deltas():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            headers={"content-type": "text/event-stream"},
            content=(
                b'data: {"choices":[{"delta":{"content":"He"}}]}\n\n'
                b'data: {"choices":[{"delta":{"content":"llo"}}]}\n\n'
                b"data: [DONE]\n\n"
            ),
        )

    chunks = list(_adapter(handler).stream_chat(model="m", messages=[]))

    assert chunks == ["He", "llo"]


def test_describe_exposes_no_secret():
    described = _adapter(lambda request: httpx.Response(200, json={"data": []})).describe()

    assert described["provider_id"] == "groq"
    assert "test-key" not in str(described)
