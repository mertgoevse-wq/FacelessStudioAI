"""Tests für den generischen OpenAI-kompatiblen Adapter."""

from __future__ import annotations

import httpx
import pytest
from providers.base import (
    ProviderAuthError,
    ProviderPaymentRequiredError,
    ProviderRateLimitError,
)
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


def test_chat_extracts_reasoning_and_resolved_model():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            headers={"x-kilo-resolved-model": "reflection/beam-contributor"},
            json={
                "model": "reflection/beam-contributor",
                "choices": [
                    {
                        "message": {
                            "content": "PONG",
                            "reasoning": "Kurz nachdenken.",
                        },
                        "finish_reason": "stop",
                    }
                ],
            },
        )

    result = _adapter(handler).chat(model="kilo-auto/free", messages=[])

    assert result.text == "PONG"
    assert result.reasoning == "Kurz nachdenken."
    assert result.resolved_model == "reflection/beam-contributor"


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


def test_stream_events_include_resolved_model_usage_and_reasoning():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            headers={
                "content-type": "text/event-stream",
                "x-kilo-resolved-model": "reflection/beam-contributor",
            },
            content=(
                b'data: {"choices":[{"delta":{"reasoning":"Denke "}}]}\n\n'
                b'data: {"choices":[{"delta":{"content":"PONG"}}]}\n\n'
                b'data: {"choices":[],"usage":{"total_tokens":7},"model":"x"}\n\n'
                b'data: {"choices":[{"delta":{},"finish_reason":"stop"}]}\n\n'
                b"data: [DONE]\n\n"
            ),
        )

    events = list(
        _adapter(handler).stream_chat_events(model="kilo-auto/free", messages=[])
    )

    assert events[0] == {
        "type": "meta",
        "model": "kilo-auto/free",
        "resolved_model": "reflection/beam-contributor",
    }
    assert [e for e in events if e["type"] == "delta"] == [
        {"type": "delta", "text": "", "reasoning": "Denke "},
        {"type": "delta", "text": "PONG", "reasoning": ""},
    ]
    assert events[-1] == {
        "type": "done",
        "finish_reason": "stop",
        "complete": True,
        "usage": {"total_tokens": 7},
    }


def test_stream_error_event_is_explicit_not_a_silent_success():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            headers={"content-type": "text/event-stream"},
            content=(
                b'data: {"choices":[{"delta":{"content":"teil"}}]}\n\n'
                b'data: {"error":{"message":"Provider disconnected","code":502}}\n\n'
                b"data: [DONE]\n\n"
            ),
        )

    events = list(
        _adapter(handler).stream_chat_events(model="m", messages=[])
    )

    assert any(e["type"] == "delta" and e["text"] == "teil" for e in events)
    assert events[-1] == {
        "type": "error",
        "message": "502: Provider disconnected",
        "status_code": 502,
    }
    assert not any(e["type"] == "done" for e in events)


def test_truncated_stream_without_finish_or_done_is_an_error():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            headers={"content-type": "text/event-stream"},
            content=b'data: {"choices":[{"delta":{"content":"teil"}}]}\n\n',
        )

    events = list(
        _adapter(handler).stream_chat_events(model="m", messages=[])
    )

    assert events[-1]["type"] == "error"
    assert "finish_reason" in events[-1]["message"]
    assert not any(e["type"] == "done" for e in events)


def test_payment_required_is_a_distinct_error():
    adapter = _adapter(
        lambda request: httpx.Response(
            402, json={"error": {"message": "Insufficient balance"}}
        )
    )

    with pytest.raises(ProviderPaymentRequiredError) as excinfo:
        adapter.chat(model="paid/model", messages=[])

    assert excinfo.value.status_code == 402
    assert "Insufficient balance" in str(excinfo.value)


def test_describe_exposes_no_secret():
    described = _adapter(lambda request: httpx.Response(200, json={"data": []})).describe()

    assert described["provider_id"] == "groq"
    assert "test-key" not in str(described)
