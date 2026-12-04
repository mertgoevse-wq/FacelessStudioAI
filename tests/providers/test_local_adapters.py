"""Tests für Ollama- und LM Studio-Adapter.
"""

from __future__ import annotations

import pytest
import httpx

from providers.ollama_adapter import OllamaAdapter
from providers.lmstudio_adapter import LMStudioAdapter


def test_ollama_adapter_chat(monkeypatch):
    def mock_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {"content": "Ollama response"},
                        "finish_reason": "stop"
                    }
                ],
                "usage": {"prompt_tokens": 5, "completion_tokens": 5, "total_tokens": 10}
            }
        )

    transport = httpx.MockTransport(mock_handler)
    adapter = OllamaAdapter(base_url="http://localhost:11434/v1", transport=transport)

    result = adapter.chat(model="llama3", messages=[{"role": "user", "content": "Hello"}])
    assert result.text == "Ollama response"


def test_lmstudio_adapter_chat(monkeypatch):
    def mock_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {"content": "LM Studio response"},
                        "finish_reason": "stop"
                    }
                ],
                "usage": {"prompt_tokens": 5, "completion_tokens": 5, "total_tokens": 10}
            }
        )

    transport = httpx.MockTransport(mock_handler)
    adapter = LMStudioAdapter(base_url="http://localhost:1234/v1", transport=transport)

    result = adapter.chat(model="local-model", messages=[{"role": "user", "content": "Hello"}])
    assert result.text == "LM Studio response"
