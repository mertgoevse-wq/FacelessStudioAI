"""Laufzeit-Verdrahtung von Provider-Orchestrierung und Champion-Konfiguration.

Die Provider-Hub-Oberfläche und der Runtime-Chat rufen nicht mehr direkt den
Adapter auf, sondern diese Schicht:

* jeder Provider wird lazy als Proxy registriert, der den aktuellen DPAPI-Key
  erst beim Request lädt (kein Key im Speicher-Snapshot, keine veralteten Keys),
* ``RequestOrchestrator`` erzwingt lokale Rate-Limits, Circuit Breaker,
  Retries und Fallbacks,
* die Champion-Konfiguration aus ``training/models/champion.json`` bestimmt
  die erlaubte Versuchsstrategie und wird in jeder Antwort ausgewiesen.

Es werden keine Provider-Limits erfunden: die lokalen ``RateLimit``-Werte sind
bewusst konservativ und nur das Verhalten dieser Anwendung.
"""

from __future__ import annotations

import copy
import json
import time
from collections.abc import Iterator
from typing import Any

from providers.base import ChatResult, ProviderError
from providers.catalog import PROVIDER_SPECS
from providers.orchestrator import (
    BudgetExceededError,
    ProviderUnavailableError,
    RateLimit,
    RequestBudget,
    RequestOrchestrator,
)
from providers.service import (
    NoModelSelectedError,
    ProviderNotFoundError,
    ProviderService,
)
from providers.structured import (
    SchemaValidationError,
    validate_json_schema,
    validate_schema_supported,
)

#: Lokale, konservative Obergrenzen. Keine Aussage über Anbieter-Limits.
LOCAL_RATE_LIMIT = RateLimit(requests_per_second=0.5, burst=2, max_concurrency=1)


class _ServiceAdapter:
    """Proxy, der den Adapter (und damit den DPAPI-Key) pro Aufruf frisch lädt."""

    def __init__(self, provider_id: str, service: ProviderService) -> None:
        self.provider_id = provider_id
        self.service = service
        self.display_name = provider_id

    def chat(self, **kwargs: Any) -> ChatResult:
        adapter = self.service.adapter_for(self.provider_id)
        try:
            return adapter.chat(**kwargs)
        finally:
            close = getattr(adapter, "close", None)
            if callable(close):
                close()


class ProviderRuntime:
    """Eine Instanz pro laufender Anwendung."""

    def __init__(
        self,
        service: ProviderService,
        champion: dict[str, Any],
        *,
        adapter_factory: Any | None = None,
        default_limit: RateLimit = LOCAL_RATE_LIMIT,
        budget: RequestBudget | None = None,
        free_only: bool = True,
        sleeper: Any = time.sleep,
        clock: Any = time.monotonic,
    ) -> None:
        self.service = service
        self.free_only = free_only
        self.champion = copy.deepcopy(champion)
        strategy = str(self.champion.get("strategy") or "direct")
        self.workflow = {
            "strategy": strategy,
            "max_attempts": 2 if strategy == "verified" else 1,
        }
        self._adapter_factory = adapter_factory
        self._default_limit = default_limit
        self.orchestrator = RequestOrchestrator(
            {},
            default_limit=default_limit,
            budget=budget or RequestBudget(max_cost_usd=0.0),
            max_attempts=self.workflow["max_attempts"],
            cache_ttl_s=0.0,
            sleeper=sleeper,
            clock=clock,
        )

    # -- Registrierung ----------------------------------------------------

    def _adapter(self, provider_id: str) -> Any:
        if self._adapter_factory is not None:
            return self._adapter_factory(provider_id)
        return _ServiceAdapter(provider_id, self.service)

    def _limit_for(self, provider_id: str) -> RateLimit:
        """Bekannte lokale Grenzen aus dem Katalog, sonst der Default."""
        spec = PROVIDER_SPECS.get(provider_id)
        if spec is not None and spec.local_rpm is not None:
            return RateLimit(
                requests_per_second=max(0.001, spec.local_rpm / 60.0),
                burst=max(1, spec.local_burst),
                max_concurrency=1,
            )
        return self._default_limit

    def _ensure_registered(self, provider_id: str) -> None:
        state = self.orchestrator.stats()
        if provider_id not in state:
            self.orchestrator.register(
                provider_id, self._adapter(provider_id), self._limit_for(provider_id)
            )

    def _provider(self, provider_id: str) -> dict[str, Any]:
        provider = self.service.store.get_provider(provider_id)
        if provider is None:
            raise ProviderNotFoundError(f"Provider nicht verbunden: {provider_id}")
        return provider

    def _targets(self, provider_ids: list[str] | None = None) -> list[tuple[str, str]]:
        if provider_ids:
            providers = []
            for provider_id in provider_ids:
                provider = self._provider(provider_id)
                anonymous = bool((provider.get("extra") or {}).get("anonymous"))
                providers.append(
                    {
                        **provider,
                        "has_credential": self.service.vault.has(provider_id)
                        or anonymous,
                    }
                )
        else:
            providers = sorted(
                self.service.list_providers(), key=lambda item: item["provider_id"]
            )
        targets: list[tuple[str, str]] = []
        for provider in providers:
            if not provider.get("has_credential"):
                continue
            model = provider.get("selected_model")
            if model:
                self.service.ensure_model_allowed(provider["provider_id"], model)
                if self.free_only and self.service.model_is_known_paid(
                    provider["provider_id"], model
                ):
                    if provider_ids:
                        raise BudgetExceededError(
                            f"0-EUR-Budget: '{provider['provider_id']}/{model}' "
                            "hat bekannte Kosten; der Request wird nicht gesendet."
                        )
                    continue
                if (
                    not provider_ids
                    and self.free_only
                    and not self.service.model_is_free(provider["provider_id"], model)
                ):
                    # Automatischer Fallback bleibt strikt kostenlos. Eine
                    # explizite Provider-Auswahl ist eine bewusste Nutzeraktion
                    # und wird nicht stillschweigend umgeleitet.
                    continue
                targets.append((provider["provider_id"], model))
        return targets

    # -- Ausführung -------------------------------------------------------

    def inference_test(self, provider_id: str, prompt: str, *, max_tokens: int = 64) -> dict[str, Any]:
        provider = self._provider(provider_id)
        model_id = provider.get("selected_model")
        if not model_id:
            raise NoModelSelectedError(
                "Kein Modell ausgewählt — bitte zuerst Discovery ausführen."
            )
        self.service.ensure_model_allowed(provider_id, model_id)
        if self.free_only and self.service.model_is_known_paid(provider_id, model_id):
            raise BudgetExceededError(
                f"0-EUR-Budget: '{provider_id}/{model_id}' hat bekannte Kosten; "
                "der Request wird nicht gesendet."
            )
        self._ensure_registered(provider_id)
        before = copy.deepcopy(
            self.orchestrator.stats().get(provider_id, {})
        )
        result = self.orchestrator.execute(
            provider_id,
            model=model_id,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=max_tokens,
        )
        after = self.orchestrator.stats().get(provider_id, {})
        if not result.text.strip():
            hint = ""
            if result.finish_reason == "length":
                hint = " — max_tokens war zu klein für Reasoning + Antwort"
            raise ProviderError(
                "Die Antwort enthielt keinen sichtbaren Text "
                f"(finish_reason={result.finish_reason or 'unbekannt'}){hint}."
            )
        self.service.store.set_model_capability(provider_id, model_id, "text", "supported")
        self.service.store.append_event(
            provider_id, "inference", f"Runtime-Test erfolgreich mit {model_id}"
        )
        return {
            "text": result.text,
            "reasoning": result.reasoning,
            "resolved_model": result.resolved_model,
            "finish_reason": result.finish_reason,
            "model_id": model_id,
            "usage": result.usage,
            "latency_ms": result.latency_ms,
            "runtime": self.describe(),
            "orchestration": self._orchestration_delta(provider_id, model_id, before, after),
        }

    def structured_test(
        self,
        provider_id: str,
        prompt: str,
        *,
        max_tokens: int = 128,
        schema: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Echter JSON-Modus; ein nicht parsebares Ergebnis ist ein Fehler."""
        provider = self._provider(provider_id)
        model_id = provider.get("selected_model")
        if not model_id:
            raise NoModelSelectedError(
                "Kein Modell ausgewählt — bitte zuerst Discovery ausführen."
            )
        self.service.ensure_model_allowed(provider_id, model_id)
        if self.free_only and self.service.model_is_known_paid(provider_id, model_id):
            raise BudgetExceededError(
                f"0-EUR-Budget: '{provider_id}/{model_id}' hat bekannte Kosten; "
                "der Request wird nicht gesendet."
            )
        self._ensure_registered(provider_id)
        if schema is not None:
            response_format: dict[str, Any] = {
                "type": "json_schema",
                "json_schema": {"name": "studio_structured", "schema": schema},
            }
        else:
            response_format = {"type": "json_object"}
        before = copy.deepcopy(self.orchestrator.stats().get(provider_id, {}))
        result = self.orchestrator.execute(
            provider_id,
            model=model_id,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=max_tokens,
            response_format=response_format,
        )
        after = self.orchestrator.stats().get(provider_id, {})
        try:
            parsed = json.loads(result.text)
        except ValueError as exc:
            raise ProviderError(
                "Structured Output war kein gültiges JSON "
                f"(finish_reason={result.finish_reason or 'unbekannt'})."
            ) from exc
        if schema is not None:
            try:
                validate_schema_supported(schema)
                validate_json_schema(parsed, schema)
            except SchemaValidationError as exc:
                raise ProviderError(
                    f"Structured Output verletzt json_schema: {exc}"
                ) from exc
        self.service.store.set_model_capability(
            provider_id, model_id, "structured_output", "supported"
        )
        self.service.store.append_event(
            provider_id, "structured", f"JSON-Test erfolgreich mit {model_id}"
        )
        return {
            "json": parsed,
            "text": result.text,
            "response_format": "json_schema" if schema is not None else "json_object",
            "resolved_model": result.resolved_model,
            "model_id": model_id,
            "usage": result.usage,
            "latency_ms": result.latency_ms,
            "runtime": self.describe(),
            "orchestration": self._orchestration_delta(
                provider_id, model_id, before, after
            ),
        }

    def open_stream(
        self,
        prompt: str,
        *,
        provider_ids: list[str] | None = None,
        max_tokens: int = 64,
        response_format: dict[str, Any] | None = None,
    ) -> tuple[dict[str, Any], Iterator[dict[str, Any]]]:
        """Validiere das Ziel sofort; der eigentliche Stream bleibt lazy."""
        targets = self._targets(provider_ids)
        if not targets:
            raise ProviderUnavailableError(
                "Kein verbundener Provider mit ausgewähltem Modell verfügbar."
            )
        provider_id, model_id = targets[0]
        self.orchestrator.check_budget(0.0)
        adapter = self.service.adapter_for(provider_id)
        meta = {
            "provider_id": provider_id,
            "model": model_id,
            "targets": [{"provider_id": pid, "model": model} for pid, model in targets],
            "routing": "stream-direct-no-fallback",
        }

        def events() -> Iterator[dict[str, Any]]:
            started = time.perf_counter()
            try:
                yield {"type": "start", **meta}
                for event in adapter.stream_chat_events(
                    model=model_id,
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=max_tokens,
                    response_format=response_format,
                ):
                    if event.get("type") == "done":
                        self.orchestrator.record_budget(0.0)
                        self.service.store.set_model_capability(
                            provider_id, model_id, "streaming", "supported"
                        )
                        self.service.store.append_event(
                            provider_id,
                            "stream",
                            f"Streaming-Test erfolgreich mit {model_id}",
                        )
                        event = {
                            **event,
                            "provider_id": provider_id,
                            "model_id": model_id,
                            "elapsed_ms": round(
                                (time.perf_counter() - started) * 1000, 1
                            ),
                        }
                    yield event
            except ProviderError as exc:
                yield {
                    "type": "error",
                    "message": str(exc),
                    "status_code": exc.status_code,
                }
            finally:
                close = getattr(adapter, "close", None)
                if callable(close):
                    close()

        return meta, events()

    def chat(
        self,
        prompt: str,
        *,
        provider_ids: list[str] | None = None,
        max_tokens: int = 64,
    ) -> dict[str, Any]:
        targets = self._targets(provider_ids)
        if not targets:
            raise ProviderUnavailableError(
                "Kein verbundener Provider mit ausgewähltem Modell verfügbar."
            )
        for provider_id, _model in targets:
            self._ensure_registered(provider_id)
        started = time.perf_counter()
        result, routing = self.orchestrator.execute_with_fallback(
            targets,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=max_tokens,
        )
        elapsed_ms = round((time.perf_counter() - started) * 1000, 1)
        self.service.store.append_event(
            routing["provider_id"],
            "runtime",
            f"Runtime-Chat über {routing['model']} ({routing['fallbacks_used']} Fallbacks)",
        )
        return {
            "text": result.text,
            "model_id": routing["model"],
            "usage": result.usage,
            "latency_ms": result.latency_ms,
            "runtime": self.describe(),
            "routing": {
                **routing,
                "elapsed_ms": elapsed_ms,
                "targets": [{"provider_id": pid, "model": model} for pid, model in targets],
            },
        }

    def _orchestration_delta(
        self,
        provider_id: str,
        model_id: str,
        before: dict[str, Any],
        after: dict[str, Any],
    ) -> dict[str, Any]:
        return {
            "provider_id": provider_id,
            "model": model_id,
            "attempts_allowed": self.workflow["max_attempts"],
            "requests_delta": int(after.get("requests", 0)) - int(before.get("requests", 0)),
            "retries_delta": int(after.get("retries", 0)) - int(before.get("retries", 0)),
            "circuit_state": after.get("circuit_state"),
            "concurrency_limit": after.get("concurrency_limit"),
        }

    # -- Beobachtung ------------------------------------------------------

    def describe(self) -> dict[str, Any]:
        """Öffentliche Runtime-Sicht — enthält keine Schlüssel oder Prompts."""
        champion = self.champion
        return {
            "champion": {
                "version": champion.get("version", 0),
                "strategy": champion.get("strategy"),
                "source": champion.get("source"),
                "created_at": champion.get("created_at"),
                "metrics": champion.get("metrics") or {},
            },
            "workflow": dict(self.workflow),
            "free_only": self.free_only,
            "fallback_policy": (
                "automatic fallback nur mit kostenlosen Modellen; "
                "explizite Provider-Auswahl bleibt explizit"
            ),
            "orchestrator": {
                "enabled": True,
                "default_limit": {
                    "requests_per_second": self._default_limit.requests_per_second,
                    "burst": self._default_limit.burst,
                    "max_concurrency": self._default_limit.max_concurrency,
                },
                "stats": self.orchestrator.stats(),
                "cache_hits": self.orchestrator.cache.hits,
                "budget": self.orchestrator.budget_snapshot(),
            },
            "providers": [
                {
                    "provider_id": provider["provider_id"],
                    "selected_model": provider.get("selected_model"),
                    "registered": provider["provider_id"] in self.orchestrator.stats(),
                }
                for provider in sorted(
                    self.service.list_providers(), key=lambda item: item["provider_id"]
                )
            ],
        }
