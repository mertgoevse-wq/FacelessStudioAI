"""Tests für den Anthropic-Messages-Adapter (Bynara / NaraRouter)."""

from __future__ import annotations

import httpx
import pytest
from providers.anthropic_compat import AnthropicCompatibleAdapter
from providers.base import ProviderAuthError


def _adapter(handler) -> AnthropicCompatibleAdapter:
    return AnthropicCompatibleAdapter(
        provider_id="nara",
        display_name="Bynara / NaraRouter",
        base_url="https://router.bynara.test",
        api_key="test-key",
        transport=httpx.MockTransport(handler),
    )


def test_chat_merges_system_prompt_and_parses_content_blocks():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/messages"
        assert request.headers["x-api-key"] == "test-key"
        assert request.headers["anthropic-version"] == "2023-06-01"
        body = request.read().decode()
        assert '"system"' in body
        return httpx.Response(
            200,
            json={
                "content": [{"type": "text", "text": "PONG"}],
                "stop_reason": "end_turn",
                "usage": {"input_tokens": 3, "output_tokens": 1},
            },
        )

    result = _adapter(handler).chat(
        model="bynara-free",
        messages=[
            {"role": "system", "content": "Antworte knapp."},
            {"role": "user", "content": "ping"},
        ],
    )

    assert result.text == "PONG"
    assert result.usage["total_tokens"] == 4
    assert result.finish_reason == "end_turn"


def test_missing_catalog_is_reported_not_faked():
    adapter = _adapter(lambda request: httpx.Response(404, json={"error": "no catalog"}))

    assert adapter.list_models() == []
    assert adapter.catalog_supported is False


def test_auth_error_is_mapped():
    adapter = _adapter(lambda request: httpx.Response(401, json={"error": "bad key"}))

    with pytest.raises(ProviderAuthError):
        adapter.chat(model="m", messages=[{"role": "user", "content": "x"}])
