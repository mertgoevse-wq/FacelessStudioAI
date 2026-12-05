"""Gemeinsame Typen und Fehler für alle Provider-Adapter."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class SupportStatus(str, Enum):
    """Ehrliche Einordnung jeder Fähigkeit — keine Annahmen."""

    SUPPORTED = "supported"
    UNSUPPORTED = "unsupported"
    UNVERIFIED = "unverified"


class Capability(str, Enum):
    TEXT = "text"
    STREAMING = "streaming"
    STRUCTURED_OUTPUT = "structured_output"
    TOOL_CALLING = "tool_calling"
    VISION = "vision"
    EMBEDDINGS = "embeddings"
    TTS = "tts"
    IMAGE_GENERATION = "image_generation"


@dataclass
class ModelInfo:
    model_id: str
    display_name: str | None = None
    context_window: int | None = None
    capabilities: dict[str, SupportStatus] = field(
        default_factory=lambda: {Capability.TEXT.value: SupportStatus.UNVERIFIED}
    )
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class Usage:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0

    @classmethod
    def from_api(cls, payload: dict[str, Any] | None) -> Usage:
        payload = payload or {}
        return cls(
            prompt_tokens=int(payload.get("prompt_tokens") or 0),
            completion_tokens=int(payload.get("completion_tokens") or 0),
            total_tokens=int(payload.get("total_tokens") or 0),
        )


@dataclass
class ChatResult:
    text: str
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    finish_reason: str | None = None
    usage: dict[str, int] = field(default_factory=dict)
    latency_ms: float = 0.0
    raw: dict[str, Any] = field(default_factory=dict)
    #: Bei Reasoning-Modellen kann der sichtbare Text leer sein, während die
    #: Begründung bereits gestreamt wurde. Beides wird getrennt ausgewiesen.
    reasoning: str = ""
    #: Vom Gateway aufgelöste Modell-ID, z. B. bei ``kilo-auto/free``.
    resolved_model: str | None = None


@dataclass
class HealthResult:
    ok: bool
    status_code: int | None
    latency_ms: float
    detail: str = ""


class ProviderError(RuntimeError):
    def __init__(self, message: str, *, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class ProviderInconclusiveResponseError(ProviderError):
    """Der Test war unschlüssig, z. B. weil Reasoning das Token-Limit füllte."""


class ProviderAuthError(ProviderError):
    """401/403 — Key ungültig oder ohne Berechtigung."""


class ProviderRateLimitError(ProviderError):
    def __init__(self, message: str, *, retry_after: float | None = None) -> None:
        super().__init__(message, status_code=429)
        self.retry_after = retry_after


class ProviderPaymentRequiredError(ProviderError):
    """HTTP 402 — bezahltes Modell ohne ausreichendes Guthaben."""

    def __init__(self, message: str) -> None:
        super().__init__(message, status_code=402)


class ProviderTimeoutError(ProviderError):
    """Zeitüberschreitung beim Verbindungsaufbau oder Lesen."""


class ProviderConnectionError(ProviderError):
    """Netzwerk-/DNS-Fehler."""


class ProviderHTTPError(ProviderError):
    """Sonstiger HTTP-Fehler mit Statuscode."""
