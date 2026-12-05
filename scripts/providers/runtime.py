"""Laufzeit-Verdrahtung von Provider-Orchestrierung und Champion-Konfiguration.

Alle Ausführungspfade — normaler Chat, Inferenztest, Structured Output,
Streaming und die Modell-Stichprobe — laufen durch dieselbe Kostenpolicy und
denselben Orchestrator. Streaming wird nicht wiederholt, sobald Text sichtbar
ist, nutzt aber dieselben Rate-, Budget-, Circuit- und Concurrency-Grenzen wie
ein normaler Request.

Die Policy unterscheidet verifizierte Nullpreise, lokale Endpunkte, unbekannte
Preise (nur nach bewusster Freigabe) und bekannte Kosten (immer gesperrt).
Automatische Fallbacks verwenden ausschließlich kostenlose oder lokale Modelle.
"""

from __future__ import annotations

import copy
import json
import time
from collections.abc import Iterator
from typing import Any

from providers.base import (
    ChatResult,
    ProviderAuthError,
    ProviderConnectionError,
    ProviderError,
    ProviderHTTPError,
    ProviderInconclusiveResponseError,
    ProviderPaymentRequiredError,
    ProviderRateLimitError,
    ProviderTimeoutError,
    reported_cost,
)
from providers.catalog import PROVIDER_SPECS
from providers.orchestrator import (
    BudgetExceededError,
    ProviderUnavailableError,
    RateLimit,
    RequestBudget,
    RequestOrchestrator,
)
from providers.policy import CostDecision, CostStatus, ProviderCostPolicyError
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

CHAT_PROMPT = "Antworte mit genau einem Wort: PONG"
JSON_PROMPT = 'Return only this JSON object: {"status":"ok"}'

#: Crew-Rollen werden auf die ersten zwei freien Rollenrouten verteilt.
#: Die Paare in ``PARALLEL_GROUPS`` (writer/researcher und
#: cinematographer/sound) landen dadurch auf unterschiedlichen Zielen; QA
#: nutzt wie Writer die erste Route. Nur kostenlose/lokale Routen kommen in
#: ``_role_targets`` überhaupt an. Fällt ein Ziel aus, enthält die Liste die
#: übrigen freien Routen als Fallback.
ROLE_TARGET_SLOTS = {
    "writer": 0,
    "researcher": 1,
    "cinematographer": 0,
    "sound": 1,
    "qa": 0,
}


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

    def stream_chat_events(self, **kwargs: Any) -> Iterator[dict[str, Any]]:
        adapter = self.service.adapter_for(self.provider_id)
        try:
            yield from adapter.stream_chat_events(**kwargs)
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
        if not free_only:
            # Ein abschaltbarer Kostenfilter wäre ein zweiter, ungesicherter
            # Ausführungspfad. Der Runtime-Vertrag ist strikt 0 EUR.
            raise ValueError("ProviderRuntime unterstützt nur den strikten 0-EUR-Modus.")
        self.service = service
        self.champion = copy.deepcopy(champion)
        strategy = str(self.champion.get("strategy") or "direct")
        self.workflow = {
            "strategy": strategy,
            "max_attempts": 2 if strategy == "verified" else 1,
        }
        self._adapter_factory = adapter_factory
        self._default_limit = default_limit
        self._cost_blocked: set[tuple[str, str]] = set()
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
        if provider_id not in self.orchestrator.stats():
            self.orchestrator.register(
                provider_id, self._adapter(provider_id), self._limit_for(provider_id)
            )

    def _provider(self, provider_id: str) -> dict[str, Any]:
        provider = self.service.store.get_provider(provider_id)
        if provider is None:
            raise ProviderNotFoundError(f"Provider nicht verbunden: {provider_id}")
        anonymous = bool((provider.get("extra") or {}).get("anonymous"))
        if not self.service.vault.has(provider_id) and not anonymous:
            raise ProviderAuthError(
                "Für diesen Provider ist kein API-Key gespeichert."
            )
        return provider

    def _target(
        self,
        provider_id: str,
        *,
        automatic: bool = False,
        model_id: str | None = None,
    ) -> tuple[str, str, CostDecision]:
        """Ein Ziel inklusive verbindlicher Kostenentscheidung."""
        provider = self._provider(provider_id)
        selected = model_id or provider.get("selected_model")
        if not selected:
            raise NoModelSelectedError(
                "Kein Modell ausgewählt — bitte zuerst Discovery ausführen."
            )
        clean = self.service._normalize_model_id(provider_id, str(selected))
        if (provider_id, clean) in self._cost_blocked:
            blocked = CostDecision(
                provider_id,
                clean,
                CostStatus.PAID,
                "In dieser Laufzeit wurde bereits ein Kostenincident gemeldet.",
                False,
            )
            raise ProviderCostPolicyError(
                f"0-EUR-Policy: {provider_id}/{clean} ist nach gemeldeten "
                "Antwortkosten gesperrt.",
                decision=blocked,
            )
        self.service.ensure_model_allowed(provider_id, clean)
        decision = self.service.cost_decision(provider_id, clean, automatic=automatic)
        self.service.cost_policy.enforce(decision, automatic=automatic)
        return provider_id, clean, decision

    def _targets(
        self, provider_ids: list[str] | None = None
    ) -> tuple[list[tuple[str, str]], dict[str, CostDecision]]:
        targets: list[tuple[str, str]] = []
        decisions: dict[str, CostDecision] = {}
        if provider_ids:
            for provider_id in provider_ids:
                provider_id, model, decision = self._target(provider_id)
                targets.append((provider_id, model))
                decisions[provider_id] = decision
            return targets, decisions

        for provider in sorted(
            self.service.list_providers(), key=lambda item: item["provider_id"]
        ):
            if not provider.get("selected_model"):
                continue
            try:
                provider_id, model, decision = self._target(
                    provider["provider_id"], automatic=True
                )
            except (ProviderCostPolicyError, ProviderAuthError, NoModelSelectedError):
                # Automatische Routen bleiben strikt kostenlos. Eine explizite
                # Auswahl wird dagegen nie stillschweigend übersprungen.
                continue
            targets.append((provider_id, model))
            decisions[provider_id] = decision
        return targets, decisions

    def _role_targets(
        self, role: str
    ) -> tuple[list[tuple[str, str]], dict[str, CostDecision]]:
        """Löst eine Studio-Rolle in höchstens vier kostenlose Ziele auf.

        Die Rollenmatrix ist nur der Katalog. Jeder Kandidat durchläuft hier
        dieselbe Kosten-, Auth- und Modellprüfung wie ein normaler Aufruf.
        """
        targets: list[tuple[str, str]] = []
        decisions: dict[str, CostDecision] = {}
        routes = self.service.role_routes(role)
        slot = ROLE_TARGET_SLOTS.get(role, 0)
        if len(routes) > 1:
            slot %= len(routes)
            routes = routes[slot:] + routes[:slot]
        for route in routes:
            provider_id = route["provider_id"]
            if provider_id in decisions:
                continue
            try:
                provider_id, model, decision = self._target(
                    provider_id, model_id=route["model_id"], automatic=True
                )
            except (
                ProviderCostPolicyError,
                ProviderAuthError,
                ProviderNotFoundError,
                NoModelSelectedError,
            ):
                continue
            targets.append((provider_id, model))
            decisions[provider_id] = decision
            if len(targets) >= 4:
                break
        return targets, decisions

    def has_free_route(self) -> bool:
        targets, _ = self._targets()
        return bool(targets)

    # -- Ausführung -------------------------------------------------------

    @staticmethod
    def _reported_cost(usage: dict[str, Any] | None) -> float | None:
        """Liest die tatsächlich gemeldeten Kosten aus einer Antwort."""
        return reported_cost(usage)

    def _enforce_actual_cost(
        self,
        provider_id: str,
        model_id: str,
        decision: CostDecision,
        usage: dict[str, Any] | None,
    ) -> None:
        """Ein Nullpreis-Versprechen wird durch reale Kosten widerlegt."""
        cost = self._reported_cost(usage)
        if cost is None or cost <= 0:
            return
        self._cost_blocked.add((provider_id, model_id))
        try:
            self.service.store.mark_model_observed_cost(
                provider_id, model_id, cost
            )
        except KeyError:
            # Eine dokumentierte Free-ID kann ohne gespeicherte Modellzeile
            # aufgerufen worden sein. Zeile defensiv anlegen und Kosten
            # persistieren; die Laufzeitsperre greift bereits davor.
            self.service.store.add_model(provider_id, model_id)
            self.service.store.mark_model_observed_cost(
                provider_id, model_id, cost
            )
        self.service.store.append_event(
            provider_id,
            "cost_incident",
            f"Antwort meldete {cost:.6f} USD Kosten für {model_id}; "
            "Modell wird als kostenpflichtig gesperrt.",
        )
        paid = CostDecision(
            provider_id,
            model_id,
            CostStatus.PAID,
            f"Antwort meldete tatsächliche Kosten von {cost:.6f} USD.",
            decision.opt_in,
        )
        raise ProviderCostPolicyError(
            f"0-EUR-Policy: {provider_id}/{model_id} meldete tatsächliche "
            f"Kosten von {cost:.6f} USD; weitere Aufrufe sind gesperrt.",
            decision=paid,
        )

    @staticmethod
    def _response_format(schema: dict[str, Any] | None) -> dict[str, Any]:
        if schema is None:
            return {"type": "json_object"}
        return {
            "type": "json_schema",
            "json_schema": {"name": "studio_structured", "schema": schema},
        }

    def _execute_once(
        self,
        provider_id: str,
        model_id: str,
        prompt: str,
        *,
        max_tokens: int,
        response_format: dict[str, Any] | None = None,
        schema: dict[str, Any] | None = None,
        capability: str,
        event_kind: str,
        include_runtime: bool = True,
    ) -> dict[str, Any]:
        """Der gemeinsame Request-Pfad für Text und Structured Output."""
        if schema is not None:
            try:
                validate_schema_supported(schema)
            except SchemaValidationError as exc:
                raise ProviderError(
                    f"Structured Output verletzt json_schema: {exc}"
                ) from exc

        _pid, clean, decision = self._target(
            provider_id, model_id=model_id, automatic=False
        )
        self._ensure_registered(provider_id)
        before = copy.deepcopy(self.orchestrator.stats().get(provider_id, {}))
        result = self.orchestrator.execute(
            provider_id,
            model=clean,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=max_tokens,
            response_format=response_format,
        )
        after = self.orchestrator.stats().get(provider_id, {})
        self._enforce_actual_cost(provider_id, clean, decision, result.usage)

        payload: dict[str, Any] = {
            "text": result.text,
            "reasoning": result.reasoning,
            "resolved_model": result.resolved_model,
            "finish_reason": result.finish_reason,
            "model_id": clean,
            "usage": result.usage,
            "latency_ms": result.latency_ms,
            "cost_status": decision.status.value,
            "cost_evidence": decision.evidence,
        }
        if schema is not None or response_format is not None:
            try:
                parsed = json.loads(result.text)
            except ValueError as exc:
                if result.finish_reason == "length":
                    raise ProviderInconclusiveResponseError(
                        "Structured Output endete im Token-Limit, bevor gültiges "
                        "JSON sichtbar war (finish_reason=length)."
                    ) from exc
                raise ProviderError(
                    "Structured Output war kein gültiges JSON "
                    f"(finish_reason={result.finish_reason or 'unbekannt'})."
                ) from exc
            if schema is None and not isinstance(parsed, dict):
                raise ProviderError(
                    "Structured Output war gültiges JSON, aber kein JSON-Objekt "
                    f"(Typ: {type(parsed).__name__})."
                )
            if schema is not None:
                try:
                    validate_json_schema(parsed, schema)
                except SchemaValidationError as exc:
                    raise ProviderError(
                        f"Structured Output verletzt json_schema: {exc}"
                    ) from exc
            payload["json"] = parsed
            payload["response_format"] = (
                "json_schema" if schema is not None else "json_object"
            )
        elif not result.text.strip():
            if result.finish_reason == "length":
                raise ProviderInconclusiveResponseError(
                    "Die Antwort enthielt keinen sichtbaren Text "
                    "(finish_reason=length) — max_tokens war zu klein für "
                    "Reasoning + Antwort."
                )
            raise ProviderError(
                "Die Antwort enthielt keinen sichtbaren Text "
                f"(finish_reason={result.finish_reason or 'unbekannt'})."
            )

        self.service.store.set_model_capability(
            provider_id, clean, capability, "supported"
        )
        self.service.store.append_event(
            provider_id,
            event_kind,
            f"Erfolgreich mit {clean} ({capability})",
        )
        payload["orchestration"] = self._orchestration_delta(
            provider_id, clean, before, after
        )
        if include_runtime:
            payload["runtime"] = self.describe()
        return payload

    def inference_test(
        self, provider_id: str, prompt: str, *, max_tokens: int = 64
    ) -> dict[str, Any]:
        provider = self._provider(provider_id)
        model_id = provider.get("selected_model")
        if not model_id:
            raise NoModelSelectedError(
                "Kein Modell ausgewählt — bitte zuerst Discovery ausführen."
            )
        return self._execute_once(
            provider_id,
            str(model_id),
            prompt,
            max_tokens=max_tokens,
            capability="text",
            event_kind="inference",
        )

    def structured_test(
        self,
        provider_id: str,
        prompt: str,
        *,
        max_tokens: int = 128,
        schema: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        provider = self._provider(provider_id)
        model_id = provider.get("selected_model")
        if not model_id:
            raise NoModelSelectedError(
                "Kein Modell ausgewählt — bitte zuerst Discovery ausführen."
            )
        return self._execute_once(
            provider_id,
            str(model_id),
            prompt,
            max_tokens=max_tokens,
            response_format=self._response_format(schema),
            schema=schema,
            capability="structured_output",
            event_kind="structured",
        )

    def open_stream(
        self,
        prompt: str,
        *,
        provider_ids: list[str] | None = None,
        max_tokens: int = 64,
        response_format: dict[str, Any] | None = None,
    ) -> tuple[dict[str, Any], Iterator[dict[str, Any]]]:
        """Validiere das Ziel sofort; der eigentliche Stream bleibt lazy."""
        targets, decisions = self._targets(provider_ids)
        if not targets:
            raise ProviderUnavailableError(
                "Kein verbundener Provider mit kostenlosem Modell verfügbar."
            )
        provider_id, model_id = targets[0]
        decision = decisions[provider_id]
        self._ensure_registered(provider_id)
        self.orchestrator.check_budget(0.0)
        meta = {
            "provider_id": provider_id,
            "model": model_id,
            "targets": [{"provider_id": pid, "model": model} for pid, model in targets],
            "routing": "stream-direct-no-fallback",
            "cost_status": decision.status.value,
            "cost_reason": decision.reason,
        }

        def events() -> Iterator[dict[str, Any]]:
            started = time.perf_counter()
            try:
                yield {"type": "start", **meta}
                for event in self.orchestrator.execute_stream(
                    provider_id,
                    model=model_id,
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=max_tokens,
                    response_format=response_format,
                ):
                    if event.get("type") == "done":
                        self._enforce_actual_cost(
                            provider_id,
                            model_id,
                            decision,
                            event.get("usage"),
                        )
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
                            "cost_status": decision.status.value,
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

        return meta, events()

    def chat(
        self,
        prompt: str,
        *,
        provider_ids: list[str] | None = None,
        role: str | None = None,
        max_tokens: int = 64,
    ) -> dict[str, Any]:
        if provider_ids and role:
            raise ValueError("provider_ids und role dürfen nicht kombiniert werden.")
        role_applied = False
        role_fallback = False
        if role:
            targets, decisions = self._role_targets(role)
            if targets:
                role_applied = True
            else:
                targets, decisions = self._targets()
                role_fallback = True
        else:
            targets, decisions = self._targets(provider_ids)
        if not targets:
            raise ProviderUnavailableError(
                "Kein verbundener Provider mit kostenlosem Modell verfügbar."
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
        decision = decisions[routing["provider_id"]]
        self._enforce_actual_cost(
            routing["provider_id"], routing["model"], decision, result.usage
        )
        self.service.store.append_event(
            routing["provider_id"],
            "runtime",
            f"Runtime-Chat über {routing['model']} ({routing['fallbacks_used']} Fallbacks)",
        )
        return {
            "text": result.text,
            "model_id": routing["model"],
            "resolved_model": result.resolved_model,
            "finish_reason": result.finish_reason,
            "usage": result.usage,
            "latency_ms": result.latency_ms,
            "cost_status": decision.status.value,
            "cost_evidence": decision.evidence,
            "runtime": self.describe(),
            "routing": {
                **routing,
                "elapsed_ms": elapsed_ms,
                "role": role,
                "role_applied": role_applied,
                "role_fallback": role_fallback,
                "targets": [
                    {"provider_id": pid, "model": model} for pid, model in targets
                ],
            },
        }

    # -- Ehrliche Modell-Fähigkeiten -------------------------------------

    @staticmethod
    def _capability_status(exc: ProviderError) -> str:
        """Infrastrukturfehler sind keine Aussage über das Modell."""
        if isinstance(
            exc,
            (
                ProviderInconclusiveResponseError,
                ProviderAuthError,
                ProviderRateLimitError,
                ProviderTimeoutError,
                ProviderConnectionError,
                ProviderPaymentRequiredError,
                ProviderUnavailableError,
                BudgetExceededError,
            ),
        ):
            return "unverified"
        if isinstance(exc, ProviderHTTPError):
            status = exc.status_code or 0
            if 400 <= status < 500 and status not in (401, 402, 403, 408, 409, 425, 429):
                return "unsupported"
            return "unverified"
        # Parse-/Leerantworten und sonstige fachliche Fehler belegen, dass die
        # getestete Fähigkeit mit diesem Modell nicht nutzbar war.
        return "unsupported"

    @staticmethod
    def _detail(exc: Exception) -> str:
        return f"{type(exc).__name__}: {exc}"[:500]

    def _sample_models(self, provider: dict[str, Any], limit: int) -> list[str]:
        model_ids = [m["model_id"] for m in self.service.list_models_view(
            provider["provider_id"]
        )]
        if not model_ids or limit <= 0:
            return []
        if limit >= len(model_ids):
            return model_ids
        selected = provider.get("selected_model")
        first = selected if selected in model_ids else model_ids[0]
        picks = [str(first)]
        remaining = [model_id for model_id in model_ids if model_id != first]
        slots = min(limit - len(picks), len(remaining))
        if slots <= 0:
            return picks
        if slots == len(remaining):
            return picks + remaining
        if slots == 1:
            return picks + [remaining[len(remaining) // 2]]
        indices = sorted(
            {
                round(index * (len(remaining) - 1) / (slots - 1))
                for index in range(slots)
            }
        )
        return picks + [remaining[index] for index in indices]

    def _probe_capability(
        self,
        provider_id: str,
        model_id: str,
        *,
        capability: str,
        prompt: str,
        response_format: dict[str, Any] | None,
        max_tokens: int,
    ) -> dict[str, Any]:
        try:
            payload = self._execute_once(
                provider_id,
                model_id,
                prompt,
                max_tokens=max_tokens,
                response_format=response_format,
                capability=capability,
                event_kind=f"capability_{capability}",
                include_runtime=False,
            )
        except ProviderError as exc:
            status = self._capability_status(exc)
            detail = self._detail(exc)
            self.service.store.set_model_capability(
                provider_id, model_id, capability, status, detail
            )
            return {"status": status, "detail": detail, "http_status": exc.status_code}
        result: dict[str, Any] = {
            "status": "supported",
            "latency_ms": payload["latency_ms"],
            "usage": payload["usage"],
        }
        if capability == "structured_output":
            result["json"] = payload["json"]
        else:
            result["text"] = payload["text"][:80]
        return result

    def _probe_text(
        self, provider_id: str, model_id: str, *, max_tokens: int
    ) -> dict[str, Any]:
        return self._probe_capability(
            provider_id,
            model_id,
            capability="text",
            prompt=CHAT_PROMPT,
            response_format=None,
            max_tokens=max_tokens,
        )

    def _probe_json(
        self, provider_id: str, model_id: str, *, max_tokens: int
    ) -> dict[str, Any]:
        return self._probe_capability(
            provider_id,
            model_id,
            capability="structured_output",
            prompt=JSON_PROMPT,
            response_format=self._response_format(None),
            max_tokens=max_tokens,
        )

    def capability_probe(
        self,
        provider_id: str,
        *,
        model_ids: list[str] | None = None,
        limit: int = 6,
        include_json: bool = True,
        max_tokens: int = 128,
    ) -> dict[str, Any]:
        """Testet eine Stichprobe und persistiert jede ehrliche Beobachtung.

        ``discovery`` allein ändert keinen Fähigkeitsstatus. Der Probe-Test
        schreibt nur ``supported``/``unsupported``/``unverified``; ein
        Kostenblock wird als solcher ausgewiesen und nicht als Modellfehler.
        """
        provider = self._provider(provider_id)
        limit = max(1, min(int(limit), 12))
        available = {
            model["model_id"]
            for model in self.service.list_models_view(provider_id)
        }
        if model_ids is not None:
            normalized = [
                self.service._normalize_model_id(provider_id, model_id)
                for model_id in model_ids
            ]
            unknown = [model for model in normalized if model not in available]
            if unknown:
                raise ValueError(f"Unbekannte Modelle: {', '.join(unknown)}")
            selected_ids = list(dict.fromkeys(normalized))[:limit]
        else:
            selected_ids = self._sample_models(provider, limit)

        results: list[dict[str, Any]] = []
        for model_id in selected_ids:
            decision = self.service.cost_decision(provider_id, model_id)
            if not decision.explicit_allowed:
                results.append(
                    {
                        "model_id": model_id,
                        "text": {
                            "status": "blocked",
                            "detail": f"0-EUR-Policy: {decision.reason}",
                        },
                        "structured_output": {
                            "status": "blocked",
                            "detail": f"0-EUR-Policy: {decision.reason}",
                        },
                    }
                )
                continue
            text = self._probe_text(
                provider_id, model_id, max_tokens=max_tokens
            )
            entry: dict[str, Any] = {"model_id": model_id, "text": text}
            if not include_json:
                entry["structured_output"] = {"status": "not_tested"}
            elif text["status"] in {"supported", "unsupported"}:
                # Auch nach einem Chat-Fehler wird JSON separat getestet:
                # Ein 400 für Plain-Chat beweist nicht, dass json_object
                # ebenfalls scheitert.
                entry["structured_output"] = self._probe_json(
                    provider_id, model_id, max_tokens=max_tokens
                )
            else:
                detail = "Text-Test unbestimmt; JSON nicht separat getestet."
                entry["structured_output"] = {
                    "status": "unverified",
                    "detail": detail,
                }
                self.service.store.set_model_capability(
                    provider_id, model_id, "structured_output", "unverified", detail
                )
            results.append(entry)

        models = self.service.list_models_view(provider_id)
        summary: dict[str, Any] = {
            "models": len(models),
            "tested": len(results),
            "text_supported": sum(
                1 for r in results if r["text"].get("status") == "supported"
            ),
            "text_unsupported": sum(
                1 for r in results if r["text"].get("status") == "unsupported"
            ),
            "text_unverified": sum(
                1 for r in results if r["text"].get("status") == "unverified"
            ),
            "json_supported": sum(
                1
                for r in results
                if r["structured_output"].get("status") == "supported"
            ),
            "json_unsupported": sum(
                1
                for r in results
                if r["structured_output"].get("status") == "unsupported"
            ),
            "json_unverified": sum(
                1
                for r in results
                if r["structured_output"].get("status") == "unverified"
            ),
            "blocked": sum(
                1 for r in results if r["text"].get("status") == "blocked"
            ),
        }
        return {
            "provider_id": provider_id,
            "sampled": model_ids is None,
            "requested": selected_ids,
            "results": results,
            "summary": summary,
            "models": models,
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
            "free_only": True,
            "cost_policy": {
                "mode": "strict-zero-cost",
                "free": "Gateway-Preis 0/0 oder dokumentierte Free-ID",
                "local": "Loopback-Endpunkt",
                "unknown": "expliziter Opt-in pro Provider nötig",
                "paid": "immer gesperrt",
                "automatic": "nur free/local",
            },
            "fallback_policy": (
                "automatische Fallbacks nur mit verifiziert kostenlosen oder "
                "lokalen Modellen; unbekannte Preise niemals automatisch"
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
                    "allow_unknown_price": bool(provider.get("allow_unknown_price")),
                    "registered": provider["provider_id"] in self.orchestrator.stats(),
                }
                for provider in sorted(
                    self.service.list_providers(), key=lambda item: item["provider_id"]
                )
            ],
        }
