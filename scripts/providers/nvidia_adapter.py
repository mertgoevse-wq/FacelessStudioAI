"""NVIDIA NIM Direct Adapter (OpenAI-kompatibel).

Endpoint: https://integrate.api.nvidia.com/v1

Es werden ausschließlich dokumentierte OpenAI-kompatible Felder verwendet.
Modelllisten werden live über ``GET /models`` ermittelt; es gibt keine
hartkodierten Modell-IDs und keine angenommenen Fähigkeiten.
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable, Iterator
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
    ProviderPaymentRequiredError,
    ProviderRateLimitError,
    ProviderTimeoutError,
    SupportStatus,
    Usage,
)
from providers.catalog import NVIDIA_BUILD_BASE_URL
from providers.rate_gate import RateGate

NVIDIA_BASE_URL = NVIDIA_BUILD_BASE_URL
PREFERRED_MODEL = "nvidia/nemotron-3-ultra-550b-a55b"


class NvidiaAdapter:
    """Synchroner OpenAI-kompatibler Client für NVIDIA NIM."""

    preset_id = "nvidia_nim"
    display_name = "NVIDIA NIM"

    def __init__(
        self,
        api_key: str,
        base_url: str = NVIDIA_BASE_URL,
        *,
        transport: httpx.BaseTransport | None = None,
        timeout: float = 60.0,
        requests_per_minute: float | None = None,
        rate_burst: int = 1,
        rate_clock: Callable[[], float] | None = None,
        rate_sleeper: Callable[[float], None] | None = None,
    ) -> None:
        key = (api_key or "").strip()
        headers = {"Accept": "application/json"}
        if key:
            headers["Authorization"] = f"Bearer {key}"
        self._client = httpx.Client(
            base_url=base_url.rstrip("/"),
            headers=headers,
            timeout=httpx.Timeout(timeout, connect=15.0),
            transport=transport,
        )
        self.rate_gate = (
            RateGate(
                requests_per_minute,
                burst=rate_burst,
                clock=rate_clock or time.monotonic,
                sleeper=rate_sleeper or time.sleep,
            )
            if requests_per_minute is not None
            else None
        )

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()

    # -- interne Fehlerabbildung -----------------------------------------

    def _raise_for_response(self, response: httpx.Response) -> None:
        if response.status_code < 400:
            return
        message = self._error_message(response)
        if response.status_code in (401, 403):
            raise ProviderAuthError(
                f"Authentifizierung fehlgeschlagen ({response.status_code}): {message}",
                status_code=response.status_code,
            )
        if response.status_code == 429:
            retry_after = response.headers.get("Retry-After")
            raise ProviderRateLimitError(
                f"Rate-Limit erreicht: {message}",
                retry_after=float(retry_after) if retry_after else None,
            )
        if response.status_code == 402:
            raise ProviderPaymentRequiredError(
                f"Guthaben erforderlich (402): {message}"
            )
        raise ProviderHTTPError(
            f"HTTP {response.status_code}: {message}",
            status_code=response.status_code,
        )

    @staticmethod
    def _error_message(response: httpx.Response) -> str:
        try:
            payload = response.json()
        except ValueError:
            return response.text[:500]
        if isinstance(payload, dict):
            error = payload.get("error")
            if isinstance(error, dict):
                message = str(error.get("message") or error)
                code = error.get("code")
                return f"{code}: {message}" if code else message
            if error:
                return str(error)
            error_type = payload.get("error_type")
            if error_type:
                return str(error_type)
        return json.dumps(payload)[:500]

    def _throttle(self) -> None:
        if self.rate_gate is not None:
            self.rate_gate.acquire()

    def _request(self, method: str, url: str, **kwargs: Any) -> httpx.Response:
        self._throttle()
        try:
            response = self._client.request(method, url, **kwargs)
        except httpx.TimeoutException as exc:
            raise ProviderTimeoutError(f"Zeitüberschreitung bei {url}: {exc}") from exc
        except httpx.NetworkError as exc:
            raise ProviderConnectionError(f"Verbindungsfehler bei {url}: {exc}") from exc
        except httpx.HTTPError as exc:
            raise ProviderError(f"Transportfehler bei {url}: {exc}") from exc
        self._raise_for_response(response)
        return response

    # -- Discovery und Health --------------------------------------------

    def list_models(self, *, query: dict[str, str] | None = None) -> list[ModelInfo]:
        response = self._request("GET", "/models", params=query)
        try:
            payload = response.json()
        except ValueError as exc:
            raise ProviderError("Antwort von /models ist kein gültiges JSON.") from exc
        data = payload.get("data") if isinstance(payload, dict) else None
        if not isinstance(data, list):
            raise ProviderError("/models lieferte kein 'data'-Array.")
        models: list[ModelInfo] = []
        for entry in data:
            if not isinstance(entry, dict) or not entry.get("id"):
                continue
            models.append(
                ModelInfo(
                    model_id=str(entry["id"]),
                    display_name=str(entry.get("owned_by") or entry["id"]),
                    capabilities={"text": SupportStatus.UNVERIFIED},
                    metadata={k: v for k, v in entry.items() if k != "id"},
                )
            )
        return models

    def health_check(self) -> HealthResult:
        started = time.perf_counter()
        try:
            self._throttle()
            response = self._client.get("/models")
        except httpx.TimeoutException:
            return HealthResult(False, None, (time.perf_counter() - started) * 1000, "Timeout")
        except httpx.HTTPError as exc:
            return HealthResult(False, None, (time.perf_counter() - started) * 1000, str(exc))
        latency = (time.perf_counter() - started) * 1000
        if response.status_code == 200:
            return HealthResult(True, 200, latency, "OK")
        return HealthResult(False, response.status_code, latency, self._error_message(response))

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
        body: dict[str, Any] = {"model": model, "messages": messages, "stream": False}
        if temperature is not None:
            body["temperature"] = temperature
        if max_tokens is not None:
            body["max_tokens"] = max_tokens
        if tools:
            body["tools"] = tools
        if response_format is not None:
            body["response_format"] = response_format
        if extra_body:
            body.update(extra_body)

        started = time.perf_counter()
        response = self._request("POST", "/chat/completions", json=body)
        latency = (time.perf_counter() - started) * 1000
        try:
            payload = response.json()
        except ValueError as exc:
            raise ProviderError("Chat-Antwort ist kein gültiges JSON.") from exc

        choices = payload.get("choices") or []
        if not choices:
            raise ProviderError("Chat-Antwort enthält keine 'choices'.")
        choice = choices[0]
        message = choice.get("message") or {}
        return ChatResult(
            text=message.get("content") or "",
            tool_calls=list(message.get("tool_calls") or []),
            finish_reason=choice.get("finish_reason"),
            usage=Usage.from_api(payload.get("usage")).__dict__,
            latency_ms=latency,
            raw=payload,
            reasoning=message.get("reasoning") or "",
            resolved_model=response.headers.get("x-kilo-resolved-model")
            or payload.get("model"),
        )

    def chat_json(
        self,
        *,
        model: str,
        messages: list[dict[str, Any]],
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> Any:
        result = self.chat(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            response_format={"type": "json_object"},
        )
        return json.loads(result.text)

    def stream_chat_events(
        self,
        *,
        model: str,
        messages: list[dict[str, Any]],
        temperature: float | None = None,
        max_tokens: int | None = None,
        response_format: dict[str, Any] | None = None,
    ) -> Iterator[dict[str, Any]]:
        """Echte SSE-Ereignisse inklusive Usage, Finish-Grund und Fehlern.

        Der Gateway sendet bei ``stream: true`` automatisch
        ``stream_options.include_usage``. Fehler nach dem ersten Token kommen
        als SSE-Ereignis statt als HTTP-Status; sie werden hier ebenfalls
        sichtbar, damit die UI keinen abgeschnittenen Erfolg vortäuscht.
        """
        body: dict[str, Any] = {"model": model, "messages": messages, "stream": True}
        if temperature is not None:
            body["temperature"] = temperature
        if max_tokens is not None:
            body["max_tokens"] = max_tokens
        if response_format is not None:
            body["response_format"] = response_format

        try:
            self._throttle()
            with self._client.stream("POST", "/chat/completions", json=body) as response:
                self._raise_for_response(response)
                yield {
                    "type": "meta",
                    "model": model,
                    "resolved_model": response.headers.get("x-kilo-resolved-model")
                    or model,
                }
                finish_reason: str | None = None
                usage: dict[str, Any] = {}
                saw_done = False
                for line in response.iter_lines():
                    if not line or not line.startswith("data:"):
                        continue
                    data = line[len("data:"):].strip()
                    if data == "[DONE]":
                        saw_done = True
                        break
                    try:
                        event = json.loads(data)
                    except ValueError:
                        continue
                    if not isinstance(event, dict):
                        continue
                    if event.get("error"):
                        error = event["error"]
                        message = (
                            error.get("message") if isinstance(error, dict) else str(error)
                        )
                        code = error.get("code") if isinstance(error, dict) else None
                        yield {
                            "type": "error",
                            "message": f"{code}: {message}" if code else str(message),
                            "status_code": code if isinstance(code, int) else None,
                        }
                        finish_reason = "error"
                        break
                    for choice in event.get("choices") or []:
                        delta = choice.get("delta") or {}
                        content = delta.get("content")
                        reasoning = delta.get("reasoning")
                        if content or reasoning:
                            yield {
                                "type": "delta",
                                "text": content or "",
                                "reasoning": reasoning or "",
                            }
                        if choice.get("finish_reason"):
                            finish_reason = choice["finish_reason"]
                    if event.get("usage"):
                        usage = event["usage"] or {}
                if finish_reason != "error":
                    if finish_reason is None and not saw_done:
                        yield {
                            "type": "error",
                            "message": "SSE-Stream endete ohne finish_reason oder [DONE]",
                            "status_code": None,
                        }
                    else:
                        yield {
                            "type": "done",
                            "finish_reason": finish_reason,
                            "complete": saw_done or finish_reason is not None,
                            "usage": usage,
                        }
        except httpx.TimeoutException as exc:
            raise ProviderTimeoutError(f"Timeout beim Streaming: {exc}") from exc
        except httpx.NetworkError as exc:
            raise ProviderConnectionError(f"Verbindungsfehler beim Streaming: {exc}") from exc
        except ProviderError as exc:
            yield {
                "type": "error",
                "message": str(exc),
                "status_code": exc.status_code,
            }

    def stream_chat(
        self,
        *,
        model: str,
        messages: list[dict[str, Any]],
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> Iterator[str]:
        """Kompatible Text-Chunks; die strukturierte API nutzt events."""
        for event in self.stream_chat_events(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        ):
            if event.get("type") == "delta" and event.get("text"):
                yield str(event["text"])
            elif event.get("type") == "error":
                raise ProviderError(str(event.get("message") or "Streaming-Fehler"))
