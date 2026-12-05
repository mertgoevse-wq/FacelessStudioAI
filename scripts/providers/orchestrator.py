"""Request-Orchestrierung für den Provider Hub.

Enthält die tatsächliche Verkehrssteuerung: Token-Bucket, adaptive
Parallelität, Circuit Breaker, Retry mit Retry-After, Antwort-Cache,
Request-Deduplizierung und Budget-Durchsetzung.

Alle Standardwerte sind bewusst konservativ. Es werden keine Provider-Limits
erfunden: ``RateLimit`` beschreibt ausschließlich das lokal konfigurierte
Verhalten, nicht die Grenzen des Anbieters.
"""

from __future__ import annotations

import hashlib
import json
import threading
import time
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass, field
from typing import Any

from providers.base import (
    ChatResult,
    ProviderAuthError,
    ProviderConnectionError,
    ProviderError,
    ProviderHTTPError,
    ProviderInconclusiveResponseError,
    ProviderRateLimitError,
    ProviderTimeoutError,
)


class ProviderUnavailableError(ProviderError):
    """Circuit Breaker offen oder lokale Kapazität erschöpft."""


class BudgetExceededError(ProviderError):
    """Lokales Request- oder Kostenbudget überschritten."""


@dataclass(frozen=True)
class RateLimit:
    """Lokal konfigurierte Obergrenze für einen Provider."""

    requests_per_second: float = 1.0
    burst: int = 5
    max_concurrency: int = 2


DEFAULT_RATE_LIMIT = RateLimit()


class TokenBucket:
    """Thread-sicherer Token-Bucket mit injizierbarer Uhr."""

    def __init__(
        self,
        rate_per_second: float,
        capacity: float,
        *,
        clock: Callable[[], float] = time.monotonic,
        sleeper: Callable[[float], None] = time.sleep,
    ) -> None:
        if rate_per_second <= 0 or capacity <= 0:
            raise ValueError("Rate und Kapazität müssen positiv sein.")
        self._rate = float(rate_per_second)
        self._capacity = float(capacity)
        self._tokens = float(capacity)
        self._clock = clock
        self._sleep = sleeper
        self._last_refill = clock()
        self._lock = threading.Lock()

    def _refill(self) -> None:
        now = self._clock()
        elapsed = max(0.0, now - self._last_refill)
        self._tokens = min(self._capacity, self._tokens + elapsed * self._rate)
        self._last_refill = now

    def _wait_time(self, tokens: float) -> float:
        if self._tokens >= tokens:
            return 0.0
        return (tokens - self._tokens) / self._rate

    def try_acquire(self, tokens: float = 1.0) -> bool:
        with self._lock:
            self._refill()
            if self._tokens >= tokens:
                self._tokens -= tokens
                return True
            return False

    def time_until(self, tokens: float = 1.0) -> float:
        with self._lock:
            self._refill()
            return self._wait_time(tokens)

    def acquire(self, tokens: float = 1.0, timeout: float | None = None) -> bool:
        deadline = None if timeout is None else self._clock() + timeout
        while True:
            with self._lock:
                self._refill()
                if self._tokens >= tokens:
                    self._tokens -= tokens
                    return True
                wait_for = self._wait_time(tokens)
            if deadline is not None and self._clock() + wait_for > deadline:
                return False
            # Rundungsreste dürfen keinen Busy-Loop erzeugen: bei z. B.
            # 40 RPM bleibt nach 1,5 s ein Rest von ~1e-16 Token.
            self._sleep(min(max(wait_for, 0.001), 0.25))

    @property
    def tokens(self) -> float:
        with self._lock:
            self._refill()
            return self._tokens


class CircuitBreaker:
    """Einfacher Breaker mit Closed/Open/Half-Open-Zuständen."""

    def __init__(
        self,
        *,
        failure_threshold: int = 5,
        cooldown_s: float = 30.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.failure_threshold = failure_threshold
        self.cooldown_s = cooldown_s
        self._clock = clock
        self._failures = 0
        self._opened_at: float | None = None
        self.state = "closed"
        self._lock = threading.Lock()

    def allow(self) -> bool:
        with self._lock:
            if self.state == "closed":
                return True
            if self.state == "open" and self._opened_at is not None:
                if self._clock() - self._opened_at >= self.cooldown_s:
                    self.state = "half_open"
                    return True
                return False
            return self.state == "half_open"

    def record_success(self) -> None:
        with self._lock:
            self._failures = 0
            self.state = "closed"
            self._opened_at = None

    def record_failure(self) -> None:
        with self._lock:
            self._failures += 1
            if self.state == "half_open" or self._failures >= self.failure_threshold:
                self.state = "open"
                self._opened_at = self._clock()

    @property
    def failures(self) -> int:
        return self._failures


class AdaptiveConcurrency:
    """Begrenzt parallele Aufrufe und passt das Limit an reale Antworten an."""

    def __init__(
        self,
        *,
        initial: int = 2,
        minimum: int = 1,
        maximum: int = 6,
        success_threshold: int = 5,
    ) -> None:
        self.limit = max(minimum, min(initial, maximum))
        self.minimum = minimum
        self.maximum = maximum
        self.success_threshold = success_threshold
        self._active = 0
        self._successes = 0
        self.peak = 0
        self._condition = threading.Condition()

    def acquire(self, timeout: float = 30.0) -> bool:
        deadline = time.monotonic() + timeout
        with self._condition:
            while self._active >= self.limit:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    return False
                self._condition.wait(remaining)
            self._active += 1
            self.peak = max(self.peak, self._active)
            return True

    def release(self, *, success: bool) -> None:
        with self._condition:
            self._active = max(0, self._active - 1)
            if success:
                self._successes += 1
                if self._successes >= self.success_threshold and self.limit < self.maximum:
                    self.limit += 1
                    self._successes = 0
            else:
                self.limit = max(self.minimum, self.limit - 1)
                self._successes = 0
            self._condition.notify_all()

    @property
    def active(self) -> int:
        return self._active


class RequestBudget:
    """Lokales Budget: maximale Requests und maximale geschätzte Kosten."""

    def __init__(self, *, max_requests: int | None = None, max_cost_usd: float | None = None) -> None:
        self.max_requests = max_requests
        self.max_cost_usd = max_cost_usd
        self.requests = 0
        self.cost_usd = 0.0
        self._lock = threading.Lock()

    def check(self, estimated_cost_usd: float = 0.0) -> None:
        with self._lock:
            if self.max_requests is not None and self.requests + 1 > self.max_requests:
                raise BudgetExceededError(f"Request-Budget erschöpft ({self.max_requests}).")
            if (
                self.max_cost_usd is not None
                and self.cost_usd + estimated_cost_usd > self.max_cost_usd
            ):
                raise BudgetExceededError(f"Kostenbudget erschöpft ({self.max_cost_usd:.2f} USD).")

    def record(self, cost_usd: float = 0.0) -> None:
        with self._lock:
            self.requests += 1
            self.cost_usd += cost_usd

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            return {
                "requests": self.requests,
                "cost_usd": round(self.cost_usd, 6),
                "max_requests": self.max_requests,
                "max_cost_usd": self.max_cost_usd,
            }


class ResponseCache:
    """TTL-Cache, der identische Anfragen dedupliziert."""

    def __init__(self, *, ttl_s: float = 60.0, clock: Callable[[], float] = time.monotonic) -> None:
        self.ttl_s = ttl_s
        self._clock = clock
        self._entries: dict[str, tuple[float, ChatResult]] = {}
        self._hits = 0
        self._lock = threading.Lock()

    def get(self, key: str) -> ChatResult | None:
        if self.ttl_s <= 0:
            return None
        with self._lock:
            entry = self._entries.get(key)
            if entry is None:
                return None
            expires_at, value = entry
            if self._clock() >= expires_at:
                del self._entries[key]
                return None
            self._hits += 1
            return value

    def put(self, key: str, value: ChatResult) -> None:
        if self.ttl_s <= 0:
            return
        with self._lock:
            self._entries[key] = (self._clock() + self.ttl_s, value)

    @property
    def hits(self) -> int:
        return self._hits

    def clear(self) -> None:
        with self._lock:
            self._entries.clear()


def request_fingerprint(
    provider_id: str,
    model: str,
    messages: list[dict[str, Any]],
    *,
    temperature: float | None = None,
    max_tokens: int | None = None,
    tools: list[dict[str, Any]] | None = None,
    response_format: dict[str, Any] | None = None,
) -> str:
    payload = json.dumps(
        {
            "provider": provider_id,
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "tools": tools,
            "response_format": response_format,
        },
        sort_keys=True,
        ensure_ascii=False,
        default=str,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


@dataclass
class _ProviderState:
    bucket: TokenBucket
    breaker: CircuitBreaker
    concurrency: AdaptiveConcurrency
    stats: dict[str, Any] = field(
        default_factory=lambda: {
            "requests": 0,
            "successes": 0,
            "failures": 0,
            "rate_limited": 0,
            "retries": 0,
            "latency_ms_total": 0.0,
            "last_error": None,
        }
    )


class RequestOrchestrator:
    """Führt Provider-Aufrufe kontrolliert und beobachtbar aus."""

    def __init__(
        self,
        adapters: dict[str, Any],
        *,
        limits: dict[str, RateLimit] | None = None,
        default_limit: RateLimit = DEFAULT_RATE_LIMIT,
        cache_ttl_s: float = 0.0,
        budget: RequestBudget | None = None,
        max_attempts: int = 2,
        breaker_failure_threshold: int = 5,
        breaker_cooldown_s: float = 30.0,
        sleeper: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._adapters = dict(adapters)
        self._limits = dict(limits or {})
        self._default_limit = default_limit
        self._budget = budget or RequestBudget()
        self._max_attempts = max(1, max_attempts)
        self._sleeper = sleeper
        self._clock = clock
        self.cache = ResponseCache(ttl_s=cache_ttl_s, clock=clock)
        self._breaker_failure_threshold = breaker_failure_threshold
        self._breaker_cooldown_s = breaker_cooldown_s
        self._states: dict[str, _ProviderState] = {}
        self._lock = threading.Lock()

    # -- Zustand ----------------------------------------------------------

    def _limit_for(self, provider_id: str) -> RateLimit:
        return self._limits.get(provider_id, self._default_limit)

    def state_for(self, provider_id: str) -> _ProviderState:
        with self._lock:
            state = self._states.get(provider_id)
            if state is None:
                limit = self._limit_for(provider_id)
                state = _ProviderState(
                    bucket=TokenBucket(
                        limit.requests_per_second,
                        limit.burst,
                        clock=self._clock,
                        sleeper=self._sleeper,
                    ),
                    breaker=CircuitBreaker(
                        failure_threshold=self._breaker_failure_threshold,
                        cooldown_s=self._breaker_cooldown_s,
                        clock=self._clock,
                    ),
                    concurrency=AdaptiveConcurrency(
                        initial=limit.max_concurrency,
                        maximum=max(limit.max_concurrency, 6),
                    ),
                )
                self._states[provider_id] = state
            return state

    def register(self, provider_id: str, adapter: Any, limit: RateLimit | None = None) -> None:
        with self._lock:
            self._adapters[provider_id] = adapter
            if limit is not None:
                self._limits[provider_id] = limit
            self._states.pop(provider_id, None)

    def _adapter(self, provider_id: str) -> Any:
        adapter = self._adapters.get(provider_id)
        if adapter is None:
            raise ProviderUnavailableError(f"Kein Adapter registriert: {provider_id}")
        return adapter

    # -- Ausführung -------------------------------------------------------

    def execute(
        self,
        provider_id: str,
        *,
        model: str,
        messages: list[dict[str, Any]],
        temperature: float | None = None,
        max_tokens: int | None = None,
        tools: list[dict[str, Any]] | None = None,
        response_format: dict[str, Any] | None = None,
        cacheable: bool = False,
        estimated_cost_usd: float = 0.0,
    ) -> ChatResult:
        adapter = self._adapter(provider_id)
        state = self.state_for(provider_id)
        limit = self._limit_for(provider_id)

        fingerprint = request_fingerprint(
            provider_id,
            model,
            messages,
            temperature=temperature,
            max_tokens=max_tokens,
            tools=tools,
            response_format=response_format,
        )
        if cacheable:
            cached = self.cache.get(fingerprint)
            if cached is not None:
                return cached

        last_error: ProviderError | None = None
        for attempt in range(1, self._max_attempts + 1):
            if not state.breaker.allow():
                raise ProviderUnavailableError(
                    f"Circuit Breaker für {provider_id} ist offen."
                )
            self._budget.check(estimated_cost_usd)
            wait_budget = max(5.0, min(30.0, 2.0 / max(limit.requests_per_second, 0.1)))
            if not state.bucket.acquire(timeout=wait_budget):
                raise ProviderUnavailableError(
                    f"Lokales Rate-Limit für {provider_id} hat das Warten abgelehnt."
                )
            if not state.concurrency.acquire(timeout=limit.max_concurrency * 10.0):
                raise ProviderUnavailableError(f"Keine freie Parallelität für {provider_id}.")

            started = time.perf_counter()
            try:
                result = adapter.chat(
                    model=model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    tools=tools,
                    response_format=response_format,
                )
            except ProviderRateLimitError as exc:
                state.concurrency.release(success=False)
                state.breaker.record_failure()
                self._bump(state, "rate_limited")
                self._set_error(state, exc)
                last_error = exc
                if attempt < self._max_attempts:
                    delay = min(exc.retry_after or 2.0 * attempt, 10.0)
                    self._bump(state, "retries")
                    self._sleep(delay)
                    continue
                raise
            except (ProviderTimeoutError, ProviderConnectionError) as exc:
                state.concurrency.release(success=False)
                state.breaker.record_failure()
                self._set_error(state, exc)
                last_error = exc
                if attempt < self._max_attempts:
                    self._bump(state, "retries")
                    self._sleep(min(2.0 * attempt, 8.0))
                    continue
                raise
            except ProviderHTTPError as exc:
                state.concurrency.release(success=False)
                status = exc.status_code or 0
                if status >= 500:
                    state.breaker.record_failure()
                    self._set_error(state, exc)
                    last_error = exc
                    if attempt < self._max_attempts:
                        self._bump(state, "retries")
                        self._sleep(min(2.0 * attempt, 8.0))
                        continue
                else:
                    self._set_error(state, exc)
                raise
            except ProviderAuthError as exc:
                state.concurrency.release(success=False)
                state.breaker.record_failure()
                self._set_error(state, exc)
                raise
            except ProviderError as exc:
                state.concurrency.release(success=False)
                self._set_error(state, exc)
                raise
            else:
                latency_ms = (time.perf_counter() - started) * 1000
                state.concurrency.release(success=True)
                state.breaker.record_success()
                self._budget.record(estimated_cost_usd)
                with self._lock:
                    state.stats["requests"] += 1
                    state.stats["successes"] += 1
                    state.stats["latency_ms_total"] += latency_ms
                if cacheable:
                    self.cache.put(fingerprint, result)
                return result

        assert last_error is not None  # pragma: no cover - Schleife endet nur mit Fehler
        raise last_error

    def _sleep(self, seconds: float) -> None:
        self._sleeper(seconds)

    def _bump(self, state: _ProviderState, key: str) -> None:
        with self._lock:
            state.stats[key] = int(state.stats.get(key) or 0) + 1

    def _set_error(self, state: _ProviderState, exc: ProviderError) -> None:
        with self._lock:
            state.stats["failures"] = int(state.stats.get("failures") or 0) + 1
            state.stats["last_error"] = f"{type(exc).__name__}: {exc}"[:300]

    def check_budget(self, estimated_cost_usd: float = 0.0) -> None:
        """Öffentlicher Budget-Gate für Streaming und andere Pfade."""
        self._budget.check(estimated_cost_usd)

    def execute_stream(
        self,
        provider_id: str,
        *,
        model: str,
        messages: list[dict[str, Any]],
        temperature: float | None = None,
        max_tokens: int | None = None,
        response_format: dict[str, Any] | None = None,
        estimated_cost_usd: float = 0.0,
    ) -> Iterator[dict[str, Any]]:
        """Führt einen SSE-Stream unter denselben lokalen Gates aus.

        Streaming wird nach dem ersten Token nicht wiederholt, weil ein Retry
        bereits sichtbaren Text duplizieren würde. Rate-, Budget-, Circuit-
        und Concurrency-Grenzen gelten dennoch exakt wie bei ``execute``.
        """
        adapter = self._adapter(provider_id)
        stream = getattr(adapter, "stream_chat_events", None)
        if not callable(stream):
            raise ProviderError(
                f"Provider {provider_id} unterstützt kein strukturiertes Streaming."
            )
        state = self.state_for(provider_id)
        limit = self._limit_for(provider_id)
        if not state.breaker.allow():
            raise ProviderUnavailableError(
                f"Circuit Breaker für {provider_id} ist offen."
            )
        self._budget.check(estimated_cost_usd)
        wait_budget = max(5.0, min(30.0, 2.0 / max(limit.requests_per_second, 0.1)))
        if not state.bucket.acquire(timeout=wait_budget):
            raise ProviderUnavailableError(
                f"Lokales Rate-Limit für {provider_id} hat das Warten abgelehnt."
            )
        if not state.concurrency.acquire(timeout=limit.max_concurrency * 10.0):
            raise ProviderUnavailableError(
                f"Keine freie Parallelität für {provider_id}."
            )

        started = time.perf_counter()
        finished = False
        failed = False
        visible_text = False
        try:
            for event in stream(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                response_format=response_format,
            ):
                kind = event.get("type")
                if kind == "delta" and str(event.get("text") or "").strip():
                    visible_text = True
                if kind == "error":
                    failed = True
                    state.breaker.record_failure()
                    self._set_error(
                        state,
                        ProviderError(str(event.get("message") or "Streaming-Fehler")),
                    )
                elif kind == "done":
                    if not visible_text:
                        failed = True
                        raise ProviderInconclusiveResponseError(
                            "SSE-Stream endete ohne sichtbaren Text; "
                            "Reasoning allein belegt keine Textfähigkeit."
                        )
                    finished = True
                    state.breaker.record_success()
                    self._budget.record(estimated_cost_usd)
                    latency_ms = (time.perf_counter() - started) * 1000
                    with self._lock:
                        state.stats["requests"] += 1
                        state.stats["successes"] += 1
                        state.stats["latency_ms_total"] += latency_ms
                yield event
            if not finished and not failed:
                raise ProviderError(
                    "SSE-Stream endete ohne done- oder error-Ereignis."
                )
        except (ProviderTimeoutError, ProviderConnectionError, ProviderError) as exc:
            state.breaker.record_failure()
            self._set_error(state, exc)
            raise
        finally:
            state.concurrency.release(success=finished and not failed)

    def record_budget(self, cost_usd: float = 0.0) -> None:
        self._budget.record(cost_usd)

    def budget_snapshot(self) -> dict[str, Any]:
        return self._budget.snapshot()

    def execute_with_fallback(
        self,
        targets: Iterable[tuple[str, str]],
        *,
        accept: Callable[[ChatResult], bool] | None = None,
        **kwargs: Any,
    ) -> tuple[ChatResult, dict[str, Any]]:
        """Versucht Ziele in Reihenfolge; dokumentiert jeden Fehlversuch.

        ``accept`` kann eine fachlich unvollständige Antwort (etwa leeren Text
        oder ``finish_reason=length``) verwerfen, damit ein anderes freies Ziel
        antworten kann. Ein Providerfehler wird dabei nicht als Kostenzusage
        umgedeutet.
        """
        attempted: list[dict[str, str]] = []
        last_exc: Exception | None = None
        for provider_id, model in targets:
            try:
                result = self.execute(provider_id, model=model, **kwargs)
            except (ProviderError, ProviderUnavailableError, BudgetExceededError) as exc:
                attempted.append({"provider_id": provider_id, "model": model, "error": type(exc).__name__})
                last_exc = exc
                continue
            if accept is not None and not accept(result):
                attempted.append(
                    {
                        "provider_id": provider_id,
                        "model": model,
                        "error": "ProviderInconclusiveResponseError",
                    }
                )
                last_exc = ProviderInconclusiveResponseError(
                    "Die Antwort war leer oder endete im Token-Limit; "
                    "das nächste freie Ziel wird versucht."
                )
                continue
            return result, {
                "provider_id": provider_id,
                "model": model,
                "fallbacks_used": len(attempted),
                "attempted": attempted,
            }
        if last_exc is not None:
            # Keep the route diagnostics on the raised exception. The studio
            # can persist them without exposing prompts or credentials.
            last_exc.attempted = attempted
            raise last_exc
        raise ProviderUnavailableError("Keine Fallback-Ziele angegeben.")

    def stats(self) -> dict[str, Any]:
        with self._lock:
            return {
                provider_id: {
                    **state.stats,
                    "circuit_state": state.breaker.state,
                    "concurrency_limit": state.concurrency.limit,
                    "concurrency_peak": state.concurrency.peak,
                    "model": getattr(self._adapters.get(provider_id), "display_name", None),
                }
                for provider_id, state in self._states.items()
            }
