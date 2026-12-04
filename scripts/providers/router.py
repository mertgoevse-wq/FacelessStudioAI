"""AgentRouter für modellübergreifendes Routing und Tool-Outputs.
"""

from __future__ import annotations

from typing import Any


class AgentRouter:
    """Verwaltet und routet Anfragen an verschiedene Provider-Adapter."""

    def __init__(self) -> None:
        self._adapters: dict[str, Any] = {}

    def register(self, name: str, adapter: Any) -> None:
        self._adapters[name] = adapter

    def get_adapter(self, name: str) -> Any:
        if name not in self._adapters:
            raise KeyError(f"Adapter '{name}' ist nicht registriert.")
        return self._adapters[name]
