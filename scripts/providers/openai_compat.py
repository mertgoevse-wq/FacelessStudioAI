"""Generischer Adapter für OpenAI-kompatible Gateways.

Erweitert den bestehenden NVIDIA-Adapter, statt eine zweite Implementierung
zu pflegen: Discovery, Fehlerabbildung, Retry-After, Streaming und
JSON-Ausgabe sind identisch. Einzige Ergänzung sind Provider-Identität und
optionale Zusatz-Header (z. B. für OpenRouter-Attribution).
"""

from __future__ import annotations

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
    ) -> None:
        super().__init__(api_key=api_key, base_url=base_url, transport=transport, timeout=timeout)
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
        }
