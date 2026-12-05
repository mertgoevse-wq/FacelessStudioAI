"""FastAPI-Oberfläche des Provider-Hubs.

Diese Schicht übersetzt HTTP in Service-Aufrufe und Fehler in Statuscodes.
Secrets werden weder zurückgegeben noch geloggt; Fehlermeldungen enthalten
ausschließlich Provider-Diagnosen, keine Keys.
"""

from __future__ import annotations

import json
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field, field_validator

from providers.base import (
    ProviderAuthError,
    ProviderConnectionError,
    ProviderError,
    ProviderHTTPError,
    ProviderPaymentRequiredError,
    ProviderRateLimitError,
    ProviderTimeoutError,
)
from providers.orchestrator import BudgetExceededError
from providers.roles import ROLE_DEFINITIONS
from providers.runtime import ProviderRuntime
from providers.service import (
    ModelNotFoundError,
    NoModelSelectedError,
    ProviderNotFoundError,
    ProviderService,
    UnknownPresetError,
)


class ConnectRequest(BaseModel):
    #: Leer ist nur für Presets mit dokumentiertem anonymem Free-Zugang erlaubt
    #: (aktuell Kilo Free); der Service prüft das Preset.
    api_key: str = ""

    @field_validator("api_key")
    @classmethod
    def _trim(cls, value: str) -> str:
        return (value or "").strip()


class SelectModelRequest(BaseModel):
    model_id: str


class CustomProviderRequest(BaseModel):
    display_name: str
    base_url: str
    api_key: str
    protocol: str = "openai"

    @field_validator("api_key")
    @classmethod
    def _key_non_blank(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("API-Key darf nicht leer sein.")
        return value.strip()


class RegisterModelRequest(BaseModel):
    model_id: str

    @field_validator("model_id")
    @classmethod
    def _model_non_blank(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("Modell-ID darf nicht leer sein.")
        return value.strip()


class InferenceTestRequest(BaseModel):
    prompt: str = "Antworte mit genau einem Wort: PONG"
    max_tokens: int = Field(default=64, ge=1, le=512)

    @field_validator("prompt")
    @classmethod
    def _non_blank(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("Prompt darf nicht leer sein.")
        return value.strip()


class StreamChatRequest(BaseModel):
    prompt: str = "Schreibe genau drei kurze Wörter."
    max_tokens: int = Field(default=64, ge=1, le=512)

    @field_validator("prompt")
    @classmethod
    def _non_blank(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("Prompt darf nicht leer sein.")
        return value.strip()


class StructuredTestRequest(BaseModel):
    prompt: str = (
        'Return JSON only with exactly this shape: {"status":"ok","provider":"kilo"}'
    )
    max_tokens: int = Field(default=128, ge=1, le=512)
    json_schema: dict[str, Any] | None = None

    @field_validator("prompt")
    @classmethod
    def _non_blank(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("Prompt darf nicht leer sein.")
        return value.strip()


class CostPolicyRequest(BaseModel):
    allow_unknown_price: bool = False


class CapabilityProbeRequest(BaseModel):
    model_ids: list[str] | None = None
    limit: int = Field(default=6, ge=1, le=8)
    include_json: bool = True
    max_tokens: int = Field(default=256, ge=32, le=512)


class RuntimeChatRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=2000)
    providers: list[str] | None = None
    max_tokens: int = Field(default=64, ge=1, le=512)

    @field_validator("prompt")
    @classmethod
    def _prompt_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Prompt darf nicht leer sein.")
        return value.strip()


def _error(status: int, code: str, message: str, headers: dict[str, str] | None = None):
    return JSONResponse(
        status_code=status,
        content={"error": {"code": code, "message": message}},
        headers=headers,
    )


def create_app(service: ProviderService, runtime: ProviderRuntime | None = None) -> FastAPI:
    # Auch Test- und Einbettungsclients laufen durch dieselbe Policy und den
    # Orchestrator. Es gibt keinen direkten Service-Fallback mehr.
    if runtime is None:
        runtime = ProviderRuntime(
            service, {"version": 0, "strategy": "direct", "source": "default"}
        )
    app = FastAPI(title="Faceless Studio AI — Provider Hub", version="0.1.0")
    app.state.provider_runtime = runtime

    # -- Fehlerabbildung --------------------------------------------------

    @app.exception_handler(ProviderAuthError)
    async def _auth(_request: Request, exc: ProviderAuthError):
        return _error(401, "auth_failed", str(exc))

    @app.exception_handler(ProviderRateLimitError)
    async def _rate_limit(_request: Request, exc: ProviderRateLimitError):
        headers = {}
        if exc.retry_after is not None:
            headers["Retry-After"] = str(int(exc.retry_after))
        return _error(429, "rate_limited", str(exc), headers)

    @app.exception_handler(ProviderTimeoutError)
    async def _timeout(_request: Request, exc: ProviderTimeoutError):
        return _error(504, "timeout", str(exc))

    @app.exception_handler(ProviderConnectionError)
    async def _connection(_request: Request, exc: ProviderConnectionError):
        return _error(503, "connection_failed", str(exc))

    @app.exception_handler(ProviderPaymentRequiredError)
    async def _payment(_request: Request, exc: ProviderPaymentRequiredError):
        return _error(402, "payment_required", str(exc))

    @app.exception_handler(ProviderHTTPError)
    async def _http(_request: Request, exc: ProviderHTTPError):
        return _error(exc.status_code or 502, "provider_http_error", str(exc))

    @app.exception_handler(BudgetExceededError)
    async def _budget(_request: Request, exc: BudgetExceededError):
        return _error(402, "budget_exceeded", str(exc))

    @app.exception_handler(ProviderError)
    async def _provider(_request: Request, exc: ProviderError):
        return _error(502, "provider_error", str(exc))

    @app.exception_handler(ProviderNotFoundError)
    async def _not_found(_request: Request, exc: ProviderNotFoundError):
        return _error(404, "provider_not_found", str(exc))

    @app.exception_handler(ModelNotFoundError)
    async def _model_not_found(_request: Request, exc: ModelNotFoundError):
        return _error(404, "model_not_found", str(exc))

    @app.exception_handler(NoModelSelectedError)
    async def _no_model(_request: Request, exc: NoModelSelectedError):
        return _error(409, "no_model_selected", str(exc))

    @app.exception_handler(UnknownPresetError)
    async def _unknown_preset(_request: Request, exc: UnknownPresetError):
        return _error(400, "unknown_preset", str(exc))

    @app.exception_handler(ValueError)
    async def _invalid(_request: Request, exc: ValueError):
        return _error(422, "invalid_request", str(exc))

    # -- Endpunkte --------------------------------------------------------

    @app.get("/api/providers/presets")
    def list_presets() -> dict[str, Any]:
        return {"presets": service.list_presets()}

    @app.get("/api/providers/catalog")
    def list_catalog() -> dict[str, Any]:
        return {"providers": service.list_catalog()}

    @app.get("/api/providers")
    def list_providers() -> dict[str, Any]:
        return {"providers": service.list_providers()}

    @app.get("/api/providers/{provider_id}")
    def get_provider(provider_id: str) -> dict[str, Any]:
        for provider in service.list_providers():
            if provider["provider_id"] == provider_id:
                return {"provider": provider}
        raise ProviderNotFoundError(f"Provider nicht verbunden: {provider_id}")

    @app.get("/api/providers/{provider_id}/models")
    def list_models(provider_id: str) -> dict[str, Any]:
        return {"models": service.list_models_view(provider_id)}

    @app.get("/api/provider-roles/matrix")
    def provider_role_matrix() -> dict[str, Any]:
        return {
            "roles": [
                {"role": role, "label": label}
                for role, label in ROLE_DEFINITIONS.items()
            ],
            "providers": service.role_matrix(),
        }

    @app.get("/api/provider-roles/{provider_id}")
    def provider_roles(
        provider_id: str, role: str | None = None, limit: int = 100
    ) -> dict[str, Any]:
        limit = max(1, min(limit, 500))
        return {
            "summary": service.role_summary(provider_id),
            "assignments": service.list_roles(provider_id, role=role, limit=limit),
        }

    @app.post("/api/provider-roles/{provider_id}/refresh")
    def provider_roles_refresh(provider_id: str) -> dict[str, Any]:
        return {"summary": service.refresh_roles(provider_id)}

    @app.post("/api/providers/{preset_id}/connect")
    def connect(preset_id: str, body: ConnectRequest) -> dict[str, Any]:
        return {"provider": service.connect(preset_id, body.api_key)}

    @app.post("/api/providers/custom")
    def connect_custom(body: CustomProviderRequest) -> dict[str, Any]:
        return {
            "provider": service.connect_custom(
                display_name=body.display_name,
                base_url=body.base_url,
                api_key=body.api_key,
                protocol=body.protocol,
            )
        }

    @app.post("/api/providers/{provider_id}/models")
    def register_model(provider_id: str, body: RegisterModelRequest) -> dict[str, Any]:
        return {"provider": service.register_model(provider_id, body.model_id)}

    @app.put("/api/providers/{provider_id}/credentials")
    def update_credential(provider_id: str, body: ConnectRequest) -> dict[str, Any]:
        return {"provider": service.update_credential(provider_id, body.api_key)}

    @app.delete("/api/providers/{provider_id}/credentials")
    def disconnect(provider_id: str) -> dict[str, Any]:
        return {"provider": service.disconnect(provider_id)}

    @app.post("/api/providers/{provider_id}/discover")
    def discover(provider_id: str) -> dict[str, Any]:
        return {"models": service.discover(provider_id)}

    @app.post("/api/providers/{provider_id}/select-model")
    def select_model(provider_id: str, body: SelectModelRequest) -> dict[str, Any]:
        return {"provider": service.select_model(provider_id, body.model_id)}

    @app.put("/api/providers/{provider_id}/cost-policy")
    def set_cost_policy(provider_id: str, body: CostPolicyRequest) -> dict[str, Any]:
        return {
            "provider": service.set_cost_policy(
                provider_id,
                allow_unknown_price=body.allow_unknown_price,
            )
        }

    @app.post("/api/providers/{provider_id}/inference-test")
    def inference_test(provider_id: str, body: InferenceTestRequest) -> dict[str, Any]:
        return runtime.inference_test(
            provider_id, body.prompt, max_tokens=body.max_tokens
        )

    @app.post("/api/providers/{provider_id}/chat/stream")
    def stream_chat(provider_id: str, body: StreamChatRequest):
        _meta, events = runtime.open_stream(
            body.prompt,
            provider_ids=[provider_id],
            max_tokens=body.max_tokens,
        )

        def sse():
            for event in events:
                kind = str(event.get("type") or "message")
                yield f"event: {kind}\ndata: {json.dumps(event, ensure_ascii=False)}\n\n"

        return StreamingResponse(
            sse(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    @app.post("/api/providers/{provider_id}/structured-test")
    def structured_test(provider_id: str, body: StructuredTestRequest) -> dict[str, Any]:
        return runtime.structured_test(
            provider_id,
            body.prompt,
            max_tokens=body.max_tokens,
            schema=body.json_schema,
        )

    @app.post("/api/providers/{provider_id}/capability-probe")
    def capability_probe(provider_id: str, body: CapabilityProbeRequest) -> dict[str, Any]:
        return runtime.capability_probe(
            provider_id,
            model_ids=body.model_ids,
            limit=body.limit,
            include_json=body.include_json,
            max_tokens=body.max_tokens,
        )

    @app.get("/api/runtime/config")
    def runtime_config() -> dict[str, Any]:
        return {"enabled": True, **runtime.describe()}

    @app.post("/api/runtime/chat")
    def runtime_chat(body: RuntimeChatRequest) -> dict[str, Any]:
        return runtime.chat(
            body.prompt,
            provider_ids=body.providers,
            max_tokens=body.max_tokens,
        )

    @app.post("/api/providers/{provider_id}/health")
    def health(provider_id: str) -> dict[str, Any]:
        return service.health(provider_id)

    return app
