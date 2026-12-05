"""Tests für die Request-Orchestrierung."""

from __future__ import annotations

import pytest
from providers.base import ChatResult, ProviderAuthError, ProviderRateLimitError
from providers.orchestrator import (
    AdaptiveConcurrency,
    BudgetExceededError,
    CircuitBreaker,
    ProviderUnavailableError,
    RateLimit,
    RequestBudget,
    RequestOrchestrator,
    TokenBucket,
)


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0
        self.sleeps: list[float] = []

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds


class FakeAdapter:
    display_name = "Fake"

    def __init__(self, outcomes):
        self.outcomes = list(outcomes)
        self.calls = 0

    def chat(self, **kwargs):
        self.calls += 1
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


def _result(text: str = "ok") -> ChatResult:
    return ChatResult(text=text, usage={"total_tokens": 1}, latency_ms=1.0)


# -- Bausteine -----------------------------------------------------------


def test_token_bucket_allows_burst_then_refills():
    clock = FakeClock()
    bucket = TokenBucket(1.0, 2, clock=clock, sleeper=clock.sleep)

    assert bucket.try_acquire() is True
    assert bucket.try_acquire() is True
    assert bucket.try_acquire() is False

    clock.now = 1.0
    assert bucket.try_acquire() is True


def test_token_bucket_acquire_respects_timeout():
    clock = FakeClock()
    bucket = TokenBucket(0.001, 1, clock=clock, sleeper=clock.sleep)
    bucket.try_acquire()

    assert bucket.acquire(timeout=0.0) is False


def test_token_bucket_refill_boundary_does_not_busy_loop():
    """40 RPM refills exactly 1 token, but floating point leaves a tiny rest."""
    clock = FakeClock()
    bucket = TokenBucket(40 / 60, 1, clock=clock, sleeper=clock.sleep)
    assert bucket.acquire(timeout=5) is True

    assert bucket.acquire(timeout=5) is True
    assert clock.now == pytest.approx(1.5, abs=0.01)
    assert len(clock.sleeps) < 20


def test_circuit_breaker_opens_after_threshold_and_recovers():
    clock = FakeClock()
    breaker = CircuitBreaker(failure_threshold=2, cooldown_s=10, clock=clock)

    breaker.record_failure()
    assert breaker.allow() is True
    breaker.record_failure()
    assert breaker.allow() is False

    clock.now = 11.0
    assert breaker.allow() is True
    assert breaker.state == "half_open"

    breaker.record_success()
    assert breaker.state == "closed"


def test_adaptive_concurrency_lowers_limit_on_failure():
    concurrency = AdaptiveConcurrency(initial=3, minimum=1, maximum=6)
    assert concurrency.acquire() is True

    concurrency.release(success=False)

    assert concurrency.limit == 2


def test_budget_blocks_requests_beyond_limit():
    budget = RequestBudget(max_requests=1)

    budget.check()
    budget.record()

    with pytest.raises(BudgetExceededError):
        budget.check()


# -- Orchestrator --------------------------------------------------------


def _orchestrator(adapter: FakeAdapter, **kwargs) -> RequestOrchestrator:
    clock = FakeClock()
    kwargs.setdefault("sleeper", clock.sleep)
    kwargs.setdefault("clock", clock)
    kwargs.setdefault(
        "limits",
        {"groq": RateLimit(requests_per_second=100, burst=10, max_concurrency=2)},
    )
    kwargs.setdefault("cache_ttl_s", 0.0)
    return RequestOrchestrator({"groq": adapter}, **kwargs)


def test_execute_records_success_stats():
    adapter = FakeAdapter([_result("PONG")])
    orchestrator = _orchestrator(adapter)

    result = orchestrator.execute(
        "groq", model="m", messages=[{"role": "user", "content": "ping"}]
    )

    assert result.text == "PONG"
    stats = orchestrator.stats()["groq"]
    assert stats["requests"] == 1
    assert stats["successes"] == 1
    assert stats["circuit_state"] == "closed"


def test_identical_cacheable_requests_are_deduplicated():
    adapter = FakeAdapter([_result("first"), _result("second")])
    orchestrator = _orchestrator(adapter, cache_ttl_s=60)

    first = orchestrator.execute(
        "groq", model="m", messages=[{"role": "user", "content": "same"}], cacheable=True
    )
    second = orchestrator.execute(
        "groq", model="m", messages=[{"role": "user", "content": "same"}], cacheable=True
    )

    assert first.text == second.text == "first"
    assert adapter.calls == 1
    assert orchestrator.cache.hits == 1


def test_rate_limit_is_retried_with_retry_after():
    adapter = FakeAdapter([ProviderRateLimitError("slow", retry_after=3.0), _result("recovered")])
    orchestrator = _orchestrator(adapter, max_attempts=2)

    result = orchestrator.execute(
        "groq", model="m", messages=[{"role": "user", "content": "x"}]
    )

    assert result.text == "recovered"
    stats = orchestrator.stats()["groq"]
    assert stats["rate_limited"] == 1
    assert stats["retries"] == 1


def test_auth_error_is_not_retried():
    adapter = FakeAdapter([ProviderAuthError("bad key")])
    orchestrator = _orchestrator(adapter, max_attempts=3)

    with pytest.raises(ProviderAuthError):
        orchestrator.execute("groq", model="m", messages=[])

    assert adapter.calls == 1


def test_open_circuit_blocks_calls():
    adapter = FakeAdapter([ProviderAuthError("bad"), ProviderAuthError("bad")])
    orchestrator = _orchestrator(adapter, breaker_failure_threshold=2)

    for _ in range(2):
        with pytest.raises(ProviderAuthError):
            orchestrator.execute("groq", model="m", messages=[])

    with pytest.raises(ProviderUnavailableError):
        orchestrator.execute("groq", model="m", messages=[])

    assert adapter.calls == 2


def test_fallback_uses_second_provider_and_documents_attempt():
    failing = FakeAdapter([ProviderAuthError("bad")])
    working = FakeAdapter([_result("backup")])
    orchestrator = RequestOrchestrator(
        {"groq": failing, "nvidia_nim": working},
        limits={"groq": RateLimit(100, 10, 2), "nvidia_nim": RateLimit(100, 10, 2)},
        sleeper=lambda _s: None,
        clock=lambda: 0.0,
        max_attempts=1,
    )

    result, meta = orchestrator.execute_with_fallback(
        [("groq", "a"), ("nvidia_nim", "b")],
        messages=[{"role": "user", "content": "x"}],
    )

    assert result.text == "backup"
    assert meta["provider_id"] == "nvidia_nim"
    assert meta["fallbacks_used"] == 1
    assert meta["attempted"][0]["error"] == "ProviderAuthError"


def test_fallback_rejects_an_empty_or_truncated_answer():
    empty = FakeAdapter([ChatResult(text="", finish_reason="length")])
    working = FakeAdapter([_result("backup")])
    orchestrator = RequestOrchestrator(
        {"groq": empty, "nvidia_nim": working},
        limits={"groq": RateLimit(100, 10, 2), "nvidia_nim": RateLimit(100, 10, 2)},
        sleeper=lambda _s: None,
        clock=lambda: 0.0,
        max_attempts=1,
    )

    result, meta = orchestrator.execute_with_fallback(
        [("groq", "a"), ("nvidia_nim", "b")],
        messages=[{"role": "user", "content": "x"}],
        accept=lambda candidate: bool(candidate.text.strip())
        and candidate.finish_reason != "length",
    )

    assert result.text == "backup"
    assert meta["provider_id"] == "nvidia_nim"
    assert meta["fallbacks_used"] == 1
    assert meta["attempted"][0]["error"] == "ProviderInconclusiveResponseError"


def test_unknown_provider_raises():
    orchestrator = _orchestrator(FakeAdapter([]))

    with pytest.raises(ProviderUnavailableError):
        orchestrator.execute("missing", model="m", messages=[])
