"""Ollama Adapter für lokale Modelle.
"""

from __future__ import annotations

import httpx
from typing import Any

from providers.nvidia_adapter import NvidiaAdapter


class OllamaAdapter(NvidiaAdapter):
    """Adapter für Ollama mit OpenAI-kompatiblem Endpunkt."""

    def __init__(self, base_url: str = "http://localhost:11434/v1", api_key: str = "ollama", transport: httpx.BaseTransport | None = None) -> None:
        super().__init__(api_key=api_key, base_url=base_url, transport=transport)
