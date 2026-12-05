"""Konservativer lokaler Request-Scheduler für Provider.

Das Gate ist kein Ersatz für die Anbieter-Limits. Es verhindert nur, dass das
Studio ein bekanntes Limit (z. B. NVIDIA 40 RPM) durch parallele oder schnelle
Requests unnötig überschreitet. Der Token-Bucket ist injizierbar testbar.
"""

from __future__ import annotations

import time
from collections.abc import Callable


class RateGate:
    def __init__(
        self,
        requests_per_minute: float,
        *,
        burst: int = 1,
        clock: Callable[[], float] = time.monotonic,
        sleeper: Callable[[float], None] = time.sleep,
    ) -> None:
        if requests_per_minute <= 0:
            raise ValueError("requests_per_minute muss positiv sein.")
        self.requests_per_minute = float(requests_per_minute)
        self.burst = max(1, int(burst))
        self._rate_per_second = self.requests_per_minute / 60.0
        self._tokens = float(self.burst)
        self._clock = clock
        self._sleeper = sleeper
        self._last_refill = clock()

    def _refill(self, now: float) -> None:
        elapsed = max(0.0, now - self._last_refill)
        self._tokens = min(
            float(self.burst), self._tokens + elapsed * self._rate_per_second
        )
        self._last_refill = now

    def acquire(self) -> float:
        """Wait until one request is allowed; return the waited seconds."""
        waited = 0.0
        now = self._clock()
        self._refill(now)
        if self._tokens < 1.0:
            needed = 1.0 - self._tokens
            waited = needed / self._rate_per_second
            self._sleeper(waited)
            now = self._clock()
            self._refill(now)
        self._tokens = max(0.0, self._tokens - 1.0)
        return waited

    def describe(self) -> dict[str, float | int]:
        return {
            "requests_per_minute": self.requests_per_minute,
            "burst": self.burst,
        }
