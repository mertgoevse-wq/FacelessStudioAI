"""Studio-Rollen aus Katalog-Metadaten.

Die Zuordnung ist bewusst deterministisch und kostenunabhängig: Sie sagt,
wofür ein Modell laut Katalog eingesetzt werden *kann*, nicht dass es bereits
bezahlt, getestet oder ohne Weiteres aufrufbar ist. Die Kostenpolicy bleibt
die zweite, unabhängige Sperre.
"""

from __future__ import annotations

from typing import Any

from providers.store import SQLiteStore

ROLE_DEFINITIONS = {
    "writer": "Script & Hook",
    "director": "Regie & Shotplan",
    "researcher": "Recherche & Referenzen",
    "sound": "Sound & Mix",
    "cinematographer": "Kamera & visuelle Sprache",
    "image": "Bildgenerierung",
    "video": "Bewegtbild",
    "audio": "Voice & Musik",
    "qa": "Kontinuität & QA",
    "embedding": "Retrieval",
    "ocr": "Texterkennung",
    "rerank": "Ranking",
}

#: Deterministic crew slots for the first two eligible free routes. The
#: paired crew tasks (writer/researcher and cinematographer/sound) must not
#: collapse onto the same provider. Runtime still revalidates every target.
ROLE_TARGET_SLOTS = {
    "writer": 0,
    "researcher": 1,
    "cinematographer": 0,
    "sound": 1,
    "qa": 0,
}

_MEDIA_TOKENS = {
    "image": ("image", "flux", "sdxl", "stable-diffusion", "dall-e", "imagen"),
    "video": ("video", "veo", "kling", "runway", "sora", "pika", "wan-"),
    "audio": ("audio", "tts", "whisper", "music", "lyria", "voice", "speech"),
    "embedding": ("embed", "embedding"),
    "ocr": ("ocr", "vision-ocr"),
    "rerank": ("rerank", "reranker"),
}


def _as_list(value: Any) -> list[str]:
    if isinstance(value, str):
        return [part.strip().lower() for part in value.split(",") if part.strip()]
    if isinstance(value, (list, tuple, set)):
        return [str(part).strip().lower() for part in value if str(part).strip()]
    return []


def _payload(model: Any) -> dict[str, Any]:
    if isinstance(model, dict):
        outer = dict(model.get("metadata") or {})
        nested = outer.get("metadata")
        if isinstance(nested, dict):
            outer.pop("metadata", None)
            return {**nested, **outer}
        return outer
    metadata = getattr(model, "metadata", None)
    return dict(metadata) if isinstance(metadata, dict) else {}


def _model_id(model: Any) -> str:
    if isinstance(model, dict):
        return str(model.get("model_id") or "")
    return str(getattr(model, "model_id", "") or "")


def _model_name(model: Any) -> str:
    if isinstance(model, dict):
        return str(model.get("display_name") or "")
    return str(getattr(model, "display_name", "") or "")


def classify_model(model: Any) -> list[str]:
    """Gibt die passenden Studio-Rollen für ein Katalogmodell zurück.

    Explizite Modalitäten haben Vorrang. Fehlen sie, werden nur eindeutige
    Medien-/Embedding-Signale im Namen ausgewertet; sonst gilt das Modell als
    Textkandidat und wird als solcher markiert, aber nicht als getestet.
    """
    payload = _payload(model)
    model_id = _model_id(model)
    name = _model_name(model)
    haystack = f"{model_id} {name}".lower()
    architecture = payload.get("architecture")
    if not isinstance(architecture, dict):
        architecture = {}
    outputs = _as_list(
        payload.get("output_modalities") or architecture.get("output_modalities")
    )
    roles: list[str] = []

    for role in ("embedding", "ocr", "rerank", "video", "image", "audio"):
        if role in outputs:
            roles.append(role)
    if not outputs:
        for role, tokens in _MEDIA_TOKENS.items():
            if any(token in haystack for token in tokens):
                roles.append(role)
                break

    text_capable = (
        "text" in outputs
        or any(str(item).lower() == "text" for item in outputs)
        or not outputs
    )
    if text_capable and not ({"embedding", "ocr", "rerank"} & set(roles)):
        # Shot planning and camera language are text tasks. Vision input is a
        # useful bonus, not a prerequisite; otherwise almost no free text
        # route could be used as cinematographer.
        roles.extend(
            ["writer", "director", "researcher", "sound", "cinematographer", "qa"]
        )

    # Eindeutige Reihenfolge, keine Duplikate.
    return [role for role in ROLE_DEFINITIONS if role in roles]


def classify_models(models: list[Any]) -> list[tuple[str, str, str]]:
    """Erzeugt ``(model_id, role, source)``-Zeilen für die Persistenz."""
    assignments: list[tuple[str, str, str]] = []
    for model in models:
        model_id = _model_id(model)
        if not model_id:
            continue
        roles = classify_model(model)
        source = "metadata" if _payload(model) else "id"
        assignments.extend((model_id, role, source) for role in roles)
    return assignments


class RoleCaster:
    """Persistiert und liest die rein katalogbasierte Rollenbesetzung."""

    def __init__(self, store: SQLiteStore) -> None:
        self.store = store

    def sync(self, provider_id: str, models: list[Any]) -> dict[str, int]:
        self.store.replace_model_roles(provider_id, classify_models(models))
        return self.store.role_counts(provider_id)

    def counts(self, provider_id: str) -> dict[str, int]:
        return self.store.role_counts(provider_id)

    def matrix(self) -> list[dict[str, Any]]:
        return self.store.role_matrix()

    def assignments(
        self, provider_id: str, role: str | None = None, limit: int = 200
    ) -> list[dict[str, Any]]:
        return self.store.list_model_roles(provider_id, role=role, limit=limit)
