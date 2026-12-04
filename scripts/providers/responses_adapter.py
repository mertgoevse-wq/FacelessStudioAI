"""Native Responses API Adapter (OpenAI-kompatibel mit strukturierten JSON/Tool-Ausgaben).
"""

from __future__ import annotations

import json
from typing import Any

from providers.nvidia_adapter import NvidiaAdapter


class ResponsesAdapter(NvidiaAdapter):
    """Erweiterter Adapter für strukturierte Antworten und Native Responses."""

    def generate_structured(
        self,
        *,
        model: str,
        messages: list[dict[str, Any]],
        response_schema: dict[str, Any] | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> Any:
        response_format = {"type": "json_object"}
        if response_schema is not None:
            response_format = {
                "type": "json_object",
                "schema": response_schema,
            }

        result = self.chat(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            response_format=response_format,
        )
        try:
            return json.loads(result.text)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Antwort ist kein gültiges JSON: {result.text}") from exc
