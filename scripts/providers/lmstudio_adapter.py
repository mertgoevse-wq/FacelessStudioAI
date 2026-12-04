"""LM Studio Adapter für lokale Modelle.
"""

from __future__ import annotations

import httpx
from typing import Any

from providers.nvidia_adapter import NvidiaAdapter


class LMStudioAdapter(NvidiaAdapter):
    """Adapter für LM Studio mit OpenAI-kompatiblem Endpunkt."""

    def __init__(self, base_url: str = "http://localhost:1234/v1", api_key: str = "lm-studio", transport: httpx.BaseTransport | None = None) -> None:
        super().__init__(api_key=api_key, base_url=base_url, transport=transport)
