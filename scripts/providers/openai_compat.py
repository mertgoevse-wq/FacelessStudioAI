"""Generischer Adapter für OpenAI-kompatible Gateways.

Erweitert den bestehenden NVIDIA-Adapter, statt eine zweite Implementierung
zu pflegen: Discovery, Fehlerabbildung, Retry-After, Streaming und
JSON-Ausgabe sind identisch. Einzige Ergänzung sind Provider-Identität und
optionale Zusatz-Header (z. B. für OpenRouter-Attribution).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import httpx

from providers.nvidia_adapter import NvidiaAdapter


class OpenAICompatibleAdapter(NvidiaAdapter):
    """OpenAI-kompatibler Client für beliebige Gateways."""

    def __init__(
        self,
        *,
        provider_id: str,
        display_name: str,
        base_url: str,
        api_key: str,
        transport: httpx.BaseTransport | None = None,
        timeout: float = 60.0,
        extra_headers: dict[str, str] | None = None,
        requests_per_minute: float | None = None,
        rate_burst: int = 1,
        rate_clock: Callable[[], float] | None = None,
        rate_sleeper: Callable[[float], None] | None = None,
    ) -> None:
        super().__init__(
            api_key=api_key,
            base_url=base_url,
            transport=transport,
            timeout=timeout,
            requests_per_minute=requests_per_minute,
            rate_burst=rate_burst,
            rate_clock=rate_clock,
            rate_sleeper=rate_sleeper,
        )
        self.preset_id = provider_id
        self.display_name = display_name
        self.provider_id = provider_id
        self.base_url = base_url.rstrip("/")
        if extra_headers:
            self._client.headers.update(extra_headers)

    # NvidiaAdapter liest den Key nur im Konstruktor; für Debug-Ausgaben
    # existiert bewusst kein Accessor.

    def describe(self) -> dict[str, Any]:
        """Nicht-geheime Selbstauskunft für Dashboards."""
        return {
            "provider_id": self.provider_id,
            "display_name": self.display_name,
            "base_url": self.base_url,
            "protocol": "openai",
            "rate_limit": self.rate_gate.describe() if self.rate_gate else None,
        }
