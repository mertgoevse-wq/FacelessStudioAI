"""Anwendungslogik des Provider-Hubs.

Verdrahtet Presets, Adapter, Credential-Vault und SQLite-Store. Die Service-
Schicht kennt keine HTTP-Details; sie liefert reine Dicts ohne Secrets.
Der Adapter wird injiziert, damit Tests vollständig offline laufen.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from providers.base import ProviderAuthError, ProviderError
from providers.credentials import CredentialVault
from providers.nvidia_adapter import NVIDIA_BASE_URL, PREFERRED_MODEL, NvidiaAdapter
from providers.store import SQLiteStore

AdapterFactory = Callable[..., Any]


@dataclass(frozen=True)
class ProviderPreset:
    preset_id: str
    display_name: str
    protocol: str
    base_url: str
    default_factory: AdapterFactory
    preferred_model: str | None = None


def _nvidia_factory(base_url: str, api_key: str) -> NvidiaAdapter:
    """Einheitliche Factory-Signatur ``(base_url, api_key)`` für alle Adapter."""
    return NvidiaAdapter(api_key=api_key, base_url=base_url)


PRESETS: dict[str, ProviderPreset] = {
    "nvidia_nim": ProviderPreset(
        preset_id="nvidia_nim",
        display_name="NVIDIA NIM",
        protocol="openai",
        base_url=NVIDIA_BASE_URL,
        default_factory=_nvidia_factory,
        preferred_model=PREFERRED_MODEL,
    ),
}


class UnknownPresetError(ValueError):
    """Preset ist nicht registriert."""


class ProviderNotFoundError(LookupError):
    """Provider-ID existiert nicht in der Datenbank."""


class ModelNotFoundError(LookupError):
    """Modell wurde nicht über Discovery gefunden."""


class NoModelSelectedError(RuntimeError):
    """Inferenztest ohne ausgewähltes Modell."""


class ProviderService:
    def __init__(
        self,
        *,
        store: SQLiteStore,
        vault: CredentialVault,
        adapter_factory: AdapterFactory | None = None,
    ) -> None:
        self.store = store
        self.vault = vault
        self._factory_override = adapter_factory

    # -- Hilfen -----------------------------------------------------------

    def _preset(self, preset_id: str) -> ProviderPreset:
        preset = PRESETS.get(preset_id)
        if preset is None:
            raise UnknownPresetError(f"Unbekanntes Provider-Preset: {preset_id}")
        return preset

    def _adapter(self, preset: ProviderPreset, base_url: str, api_key: str):
        factory = self._factory_override or preset.default_factory
        return factory(base_url, api_key)

    def _require_provider(self, provider_id: str) -> dict[str, Any]:
        provider = self.store.get_provider(provider_id)
        if provider is None:
            raise ProviderNotFoundError(f"Provider nicht verbunden: {provider_id}")
        return provider

    def _adapter_for(self, provider_id: str):
        provider = self._require_provider(provider_id)
        api_key = self.vault.get(provider_id)
        if api_key is None:
            raise ProviderAuthError("Für diesen Provider ist kein API-Key gespeichert.")
        return self._adapter_for_provider(provider, api_key)

    def _adapter_for_provider(self, provider: dict[str, Any], api_key: str):
        preset = PRESETS.get(provider["preset_id"])
        if preset is None:
            raise UnknownPresetError(provider["preset_id"])
        return self._adapter(preset, provider["base_url"], api_key)

    def _view(self, provider: dict[str, Any]) -> dict[str, Any]:
        """Öffentliche Provider-Sicht — enthält niemals das Secret."""
        provider_id = provider["provider_id"]
        view = dict(provider)
        view["has_credential"] = self.vault.has(provider_id)
        view["credential_hint"] = self.vault.hint(provider_id)
        return view

    # -- Aktionen ---------------------------------------------------------

    def list_presets(self) -> list[dict[str, Any]]:
        return [
            {
                "preset_id": preset.preset_id,
                "display_name": preset.display_name,
                "protocol": preset.protocol,
                "base_url": preset.base_url,
                "preferred_model": preset.preferred_model,
                "requires_api_key": True,
            }
            for preset in PRESETS.values()
        ]

    def list_providers(self) -> list[dict[str, Any]]:
        return [self._view(p) for p in self.store.list_providers()]

    def connect(self, preset_id: str, api_key: str) -> dict[str, Any]:
        preset = self._preset(preset_id)
        key = (api_key or "").strip()
        if not key:
            raise ValueError("API-Key darf nicht leer sein.")

        # Erst validieren — ein ungültiger Key wird nie persistiert.
        adapter = self._adapter(preset, preset.base_url, key)
        models = adapter.list_models()
        if not models:
            raise ProviderError("Der Provider meldet keine verfügbaren Modelle.")

        self.store.upsert_provider(
            provider_id=preset.preset_id,
            preset_id=preset.preset_id,
            display_name=preset.display_name,
            protocol=preset.protocol,
            base_url=preset.base_url,
        )
        self.vault.save(preset.preset_id, key)
        self.store.append_event(preset.preset_id, "connect", "Verbindung erfolgreich geprüft")
        return self._view(self._require_provider(preset.preset_id))

    def update_credential(self, provider_id: str, api_key: str) -> dict[str, Any]:
        provider = self._require_provider(provider_id)
        key = (api_key or "").strip()
        if not key:
            raise ValueError("API-Key darf nicht leer sein.")
        adapter = self._adapter_for_provider(provider, key)
        adapter.list_models()
        self.vault.save(provider_id, key)
        self.store.append_event(provider_id, "credential", "API-Key aktualisiert")
        return self._view(self._require_provider(provider_id))

    def disconnect(self, provider_id: str) -> dict[str, Any]:
        self._require_provider(provider_id)
        self.vault.delete(provider_id)
        self.store.append_event(provider_id, "disconnect", "API-Key entfernt")
        return self._view(self._require_provider(provider_id))

    def discover(self, provider_id: str) -> list[dict[str, Any]]:
        provider = self._require_provider(provider_id)
        adapter = self._adapter_for(provider_id)
        models = adapter.list_models()
        self.store.replace_models(
            provider_id,
            [
                {
                    "model_id": m.model_id,
                    "display_name": m.display_name,
                    "capabilities": {k: v.value for k, v in m.capabilities.items()},
                    "metadata": m.metadata,
                }
                for m in models
            ],
        )
        preset = PRESETS.get(provider["preset_id"])
        available = [m.model_id for m in models]
        preferred = preset.preferred_model if preset else None
        selected = preferred if preferred in available else (available[0] if available else None)
        if selected:
            self.store.set_selected_model(provider_id, selected)
        self.store.append_event(provider_id, "discover", f"{len(models)} Modelle gefunden")
        return self.store.list_models(provider_id)

    def select_model(self, provider_id: str, model_id: str) -> dict[str, Any]:
        self._require_provider(provider_id)
        if self.store.get_model(provider_id, model_id) is None:
            raise ModelNotFoundError(f"Unbekanntes Modell: {model_id}")
        self.store.set_selected_model(provider_id, model_id)
        return self._view(self._require_provider(provider_id))

    def inference_test(self, provider_id: str, prompt: str) -> dict[str, Any]:
        provider = self._require_provider(provider_id)
        model_id = provider.get("selected_model")
        if not model_id:
            raise NoModelSelectedError("Kein Modell ausgewählt — bitte zuerst Discovery ausführen.")
        adapter = self._adapter_for(provider_id)
        result = adapter.chat(
            model=model_id,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=64,
        )
        self.store.set_model_capability(provider_id, model_id, "text", "supported")
        self.store.append_event(provider_id, "inference", f"Test erfolgreich mit {model_id}")
        return {
            "text": result.text,
            "model_id": model_id,
            "usage": result.usage,
            "latency_ms": result.latency_ms,
        }

    def health(self, provider_id: str) -> dict[str, Any]:
        adapter = self._adapter_for(provider_id)
        result = adapter.health_check()
        return {
            "ok": result.ok,
            "status_code": result.status_code,
            "latency_ms": result.latency_ms,
            "detail": result.detail,
        }
