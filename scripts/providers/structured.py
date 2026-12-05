"""Kleine, abhängigkeitsfreie JSON-Schema-Prüfung für Structured Output.

Unterstützt bewusst nur ``type``, ``required``, ``properties``, ``items``,
``additionalProperties: false``, ``enum``, ``const`` sowie die reinen
Dokumentationsfelder ``title``, ``description``, ``default`` und ``$schema``.
Andere Schlüssel werden abgewiesen, statt still ignoriert zu werden.
"""

from __future__ import annotations

from typing import Any


class SchemaValidationError(ValueError):
    """Die Modellantwort verletzt das angeforderte JSON-Schema."""


_SUPPORTED_KEYWORDS = {
    "type",
    "required",
    "properties",
    "items",
    "additionalProperties",
    "enum",
    "const",
    "title",
    "description",
    "default",
    "$schema",
}


def validate_schema_supported(schema: Any, path: str = "$") -> None:
    """Lehnt Schema-Schlüssel ab, die diese Prüfung nicht auswertet."""
    if not isinstance(schema, dict):
        return
    for key in schema:
        if key not in _SUPPORTED_KEYWORDS:
            raise SchemaValidationError(
                f"{path}: nicht unterstütztes Schema-Keyword '{key}'"
            )
    properties = schema.get("properties")
    if isinstance(properties, dict):
        for key, sub_schema in properties.items():
            validate_schema_supported(sub_schema, f"{path}.properties.{key}")
    items = schema.get("items")
    if isinstance(items, dict):
        validate_schema_supported(items, f"{path}.items")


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
