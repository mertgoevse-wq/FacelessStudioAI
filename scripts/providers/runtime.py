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
import time
from typing import Any

from providers.base import ChatResult
from providers.catalog import PROVIDER_SPECS
from providers.orchestrator import (
    ProviderUnavailableError,
    RateLimit,
    RequestOrchestrator,
)
from providers.service import (
    NoModelSelectedError,
    ProviderNotFoundError,
    ProviderService,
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
        sleeper: Any = time.sleep,
        clock: Any = time.monotonic,
    ) -> None:
        self.service = service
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
        self.service.store.set_model_capability(provider_id, model_id, "text", "supported")
        self.service.store.append_event(
            provider_id, "inference", f"Runtime-Test erfolgreich mit {model_id}"
        )
        return {
            "text": result.text,
            "model_id": model_id,
            "usage": result.usage,
            "latency_ms": result.latency_ms,
            "runtime": self.describe(),
            "orchestration": self._orchestration_delta(provider_id, model_id, before, after),
        }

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
            "orchestrator": {
                "enabled": True,
                "default_limit": {
                    "requests_per_second": self._default_limit.requests_per_second,
                    "burst": self._default_limit.burst,
                    "max_concurrency": self._default_limit.max_concurrency,
                },
                "stats": self.orchestrator.stats(),
                "cache_hits": self.orchestrator.cache.hits,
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
