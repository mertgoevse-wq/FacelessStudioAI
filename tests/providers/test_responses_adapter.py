"""Tests für den Native Responses API Adapter und AgentRouter.

Prüft strukturierte Tool-Outputs, modellübergreifendes Routing und Offline-Testbarkeit.
"""

from __future__ import annotations

import pytest
import httpx

from providers.responses_adapter import ResponsesAdapter
from providers.router import AgentRouter
from providers.base import ProviderError


def test_responses_adapter_structured_output(monkeypatch):
    def mock_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": "{\"result\": \"success\", \"value\": 42}",
                            "tool_calls": []
                        },
                        "finish_reason": "stop"
                    }
                ],
                "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15}
            }
        )

    transport = httpx.MockTransport(mock_handler)
    adapter = ResponsesAdapter(api_key="test-key", transport=transport)

    result = adapter.generate_structured(
        model="test-model",
        messages=[{"role": "user", "content": "Return json"}],
        response_schema={"type": "object"}
    )

    assert result["result"] == "success"
    assert result["value"] == 42
