"""Adapter für die Anthropic Messages API (Bynara / NaraRouter).

Der Gateway ``router.bynara.id`` spricht laut lokaler ``ccgateway``-Konfiguration
``POST /v1/messages`` mit ``x-api-key`` und ``anthropic-version``. Modellkatalog
über ``GET /v1/models`` ist optional; fehlt er, bleibt ``catalog_supported``
auf ``False`` und Modelle können manuell registriert werden.
"""

from __future__ import annotations

import time
from typing import Any, Self

import httpx

from providers.base import (
    ChatResult,
    HealthResult,
    ModelInfo,
    ProviderAuthError,
    ProviderConnectionError,
    ProviderError,
    ProviderHTTPError,
    ProviderRateLimitError,
    ProviderTimeoutError,
    SupportStatus,
    Usage,
)

ANTHROPIC_VERSION = "2023-06-01"


class AnthropicCompatibleAdapter:
    """Minimaler Client für die Anthropic Messages API."""

    protocol = "anthropic"

    def __init__(
        self,
        *,
        provider_id: str,
        display_name: str,
        base_url: str,
        api_key: str,
        transport: httpx.BaseTransport | None = None,
        timeout: float = 60.0,
    ) -> None:
        if not api_key or not api_key.strip():
            raise ValueError("API-Key fehlt.")
        self.provider_id = provider_id
        self.preset_id = provider_id
        self.display_name = display_name
        self.base_url = base_url.rstrip("/")
        self.catalog_supported = True
        self._client = httpx.Client(
            base_url=self.base_url,
            headers={
                "x-api-key": api_key.strip(),
                "anthropic-version": ANTHROPIC_VERSION,
                "accept": "application/json",
                "content-type": "application/json",
            },
            timeout=httpx.Timeout(timeout, connect=15.0),
            transport=transport,
        )

    # -- Lebenszyklus -----------------------------------------------------

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()

    # -- Fehlerabbildung --------------------------------------------------

    @staticmethod
    def _error_message(response: httpx.Response) -> str:
        try:
            payload = response.json()
        except ValueError:
            return response.text[:300]
        if isinstance(payload, dict):
            error = payload.get("error")
            if isinstance(error, dict):
                return str(error.get("message") or error)
            if error:
                return str(error)
        return str(payload)[:300]

    def _raise_for_response(self, response: httpx.Response) -> None:
        if response.status_code < 400:
            return
        message = self._error_message(response)
        if response.status_code in (401, 403):
            raise ProviderAuthError(f"Authentifizierung fehlgeschlagen: {message}")
        if response.status_code == 429:
            retry_after = response.headers.get("Retry-After")
            raise ProviderRateLimitError(
                f"Rate-Limit erreicht: {message}",
                retry_after=float(retry_after) if retry_after else None,
            )
        raise ProviderHTTPError(f"HTTP {response.status_code}: {message}", status_code=response.status_code)

    def _request(self, method: str, url: str, **kwargs: Any) -> httpx.Response:
        try:
            response = self._client.request(method, url, **kwargs)
        except httpx.TimeoutException as exc:
            raise ProviderTimeoutError(f"Zeitüberschreitung: {exc}") from exc
        except httpx.NetworkError as exc:
            raise ProviderConnectionError(f"Verbindungsfehler: {exc}") from exc
        except httpx.HTTPError as exc:
            raise ProviderError(f"Transportfehler: {exc}") from exc
        self._raise_for_response(response)
        return response

    # -- Discovery --------------------------------------------------------

    def list_models(self) -> list[ModelInfo]:
        try:
            response = self._client.get("/v1/models")
        except httpx.HTTPError as exc:
            raise ProviderConnectionError(f"Katalog nicht erreichbar: {exc}") from exc
        if response.status_code in (404, 405):
            self.catalog_supported = False
            return []
        self._raise_for_response(response)
        try:
            payload = response.json()
        except ValueError as exc:
            raise ProviderError("Modellkatalog ist kein gültiges JSON.") from exc
        entries = payload.get("data") if isinstance(payload, dict) else None
        if not isinstance(entries, list):
            self.catalog_supported = False
            return []
        return [
            ModelInfo(
                model_id=str(entry["id"]),
                display_name=str(entry.get("display_name") or entry["id"]),
                capabilities={"text": SupportStatus.UNVERIFIED},
            )
            for entry in entries
            if isinstance(entry, dict) and entry.get("id")
        ]

    def health_check(self) -> HealthResult:
        started = time.perf_counter()
        try:
            response = self._client.get("/v1/models")
        except httpx.HTTPError as exc:
            return HealthResult(False, None, (time.perf_counter() - started) * 1000, str(exc))
        latency = (time.perf_counter() - started) * 1000
        ok = response.status_code == 200
        detail = "OK" if ok else self._error_message(response)
        return HealthResult(ok, response.status_code, latency, detail)

    # -- Inferenz ---------------------------------------------------------

    def chat(
        self,
        *,
        model: str,
        messages: list[dict[str, Any]],
        temperature: float | None = None,
        max_tokens: int | None = None,
        tools: list[dict[str, Any]] | None = None,
        response_format: dict[str, Any] | None = None,
        extra_body: dict[str, Any] | None = None,
    ) -> ChatResult:
        # Anthropic erwartet System-Prompts als eigenes Feld.
        system_parts = [m["content"] for m in messages if m.get("role") == "system"]
        turns = [m for m in messages if m.get("role") != "system"]
        body: dict[str, Any] = {
            "model": model,
            "messages": turns,
            "max_tokens": max_tokens or 512,
        }
        if system_parts:
            body["system"] = "\n\n".join(str(part) for part in system_parts)
        if temperature is not None:
            body["temperature"] = temperature
        if tools:
            body["tools"] = tools
        if extra_body:
            body.update(extra_body)

        started = time.perf_counter()
        response = self._request("POST", "/v1/messages", json=body)
        latency = (time.perf_counter() - started) * 1000
        try:
            payload = response.json()
        except ValueError as exc:
            raise ProviderError("Antwort ist kein gültiges JSON.") from exc

        blocks = payload.get("content") or []
        text = "".join(
            str(block.get("text") or "") for block in blocks if isinstance(block, dict) and block.get("type") == "text"
        )
        tool_calls = [
            {"id": block.get("id"), "type": "function", "function": {"name": block.get("name"), "arguments": block.get("input")}}
            for block in blocks
            if isinstance(block, dict) and block.get("type") == "tool_use"
        ]
        usage_payload = payload.get("usage") or {}
        usage = Usage(
            prompt_tokens=int(usage_payload.get("input_tokens") or 0),
            completion_tokens=int(usage_payload.get("output_tokens") or 0),
        ).__dict__
        usage["total_tokens"] = usage["prompt_tokens"] + usage["completion_tokens"]
        return ChatResult(
            text=text,
            tool_calls=tool_calls,
            finish_reason=payload.get("stop_reason"),
            usage=usage,
            latency_ms=latency,
            raw=payload,
        )

    def chat_json(self, **kwargs: Any) -> Any:
        import json

        result = self.chat(**kwargs)
        return json.loads(result.text)

    def describe(self) -> dict[str, Any]:
        return {
            "provider_id": self.provider_id,
            "display_name": self.display_name,
            "base_url": self.base_url,
            "protocol": "anthropic",
        }
