"""Kleine, abhängigkeitsfreie JSON-Schema-Prüfung für Structured Output.

Unterstützt bewusst nur die Teilmenge, die der Studio-Test verwendet:
``type``, ``required``, ``properties``, ``items`` und
``additionalProperties: false``. Komplexe Schemata werden nicht als vollständig
validiert ausgegeben; der Test prüft die Form, die er selbst sendet.
"""

from __future__ import annotations

from typing import Any


class SchemaValidationError(ValueError):
    """Die Modellantwort verletzt das angeforderte JSON-Schema."""


def _matches_type(value: Any, expected: str) -> bool:
    if expected == "object":
        return isinstance(value, dict)
    if expected == "array":
        return isinstance(value, list)
    if expected == "string":
        return isinstance(value, str)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "null":
        return value is None
    return True


def validate_json_schema(value: Any, schema: Any, path: str = "$") -> None:
    """Validiert die unterstützte JSON-Schema-Teilmenge oder wirft ValueError."""
    if not isinstance(schema, dict):
        return
    expected = schema.get("type")
    if isinstance(expected, str) and not _matches_type(value, expected):
        raise SchemaValidationError(
            f"{path}: erwartet {expected}, erhalten {type(value).__name__}"
        )
    if "enum" in schema and value not in schema["enum"]:
        raise SchemaValidationError(f"{path}: Wert ist nicht im enum enthalten")
    if "const" in schema and value != schema["const"]:
        raise SchemaValidationError(f"{path}: Wert entspricht nicht const")
    if isinstance(value, dict):
        required = schema.get("required")
        if isinstance(required, list):
            for key in required:
                if key not in value:
                    raise SchemaValidationError(f"{path}: Pflichtfeld '{key}' fehlt")
        properties = schema.get("properties")
        properties = properties if isinstance(properties, dict) else {}
        for key, item in value.items():
            if key in properties:
                validate_json_schema(item, properties[key], f"{path}.{key}")
            elif schema.get("additionalProperties") is False:
                raise SchemaValidationError(
                    f"{path}: unerlaubtes Feld '{key}'"
                )
    if isinstance(value, list):
        items = schema.get("items")
        if isinstance(items, dict):
            for index, item in enumerate(value):
                validate_json_schema(item, items, f"{path}[{index}]")
