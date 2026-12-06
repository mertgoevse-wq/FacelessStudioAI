"""Anwendungslogik des Provider-Hubs.

Verdrahtet Katalog, Adapter, Credential-Vault und SQLite-Store. Die Service-
Schicht kennt keine HTTP-Details; sie liefert reine Dicts ohne Secrets.
Der Adapter wird injiziert, damit Tests vollständig offline laufen.
"""

from __future__ import annotations

import os
import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse

from providers.anthropic_compat import AnthropicCompatibleAdapter
from providers.base import ProviderAuthError, ProviderError
from providers.catalog import (
    DOCUMENTED_FREE_MODELS,
    NVIDIA_FREE_PROTOTYPES,
    PROVIDER_SPECS,
    ProviderSpec,
    catalog_view,
)
from providers.credentials import CredentialVault
from providers.omniroute import OmniRouteAdapter
from providers.openai_compat import OpenAICompatibleAdapter
from providers.ovhcloud import OVHcloudAnonymousAdapter
from providers.policy import CostDecision, CostPolicy
from providers.rate_gate import RateGate
from providers.roles import ROLE_DEFINITIONS, ROLE_TARGET_SLOTS, RoleCaster
from providers.store import SQLiteStore

AdapterFactory = Callable[..., Any]
ROLE_SCHEMA_VERSION = "3"


@dataclass(frozen=True)
class ProviderPreset:
    preset_id: str
    display_name: str
    protocol: str
    base_url: str
    default_factory: AdapterFactory
    preferred_model: str | None = None
    allows_anonymous: bool = False
    docs_url: str = ""
    free_tier_note: str = ""
    local_rpm: float | None = None
    local_burst: int = 1


def _factory_for(spec: ProviderSpec) -> AdapterFactory:
    """Einheitliche Factory-Signatur ``(base_url, api_key)`` für alle Adapter."""

    def factory(base_url: str, api_key: str) -> Any:
        if spec.protocol == "anthropic":
            return AnthropicCompatibleAdapter(
                provider_id=spec.provider_id,
                display_name=spec.display_name,
                base_url=base_url,
                api_key=api_key,
            )
        rate_options = (
            {"requests_per_minute": spec.local_rpm, "rate_burst": spec.local_burst}
            if spec.local_rpm is not None
            else {}
        )
        adapter = {
            "omniroute": OmniRouteAdapter,
            "ovhcloud_free": OVHcloudAnonymousAdapter,
        }.get(spec.provider_id, OpenAICompatibleAdapter)
        return adapter(
            provider_id=spec.provider_id,
            display_name=spec.display_name,
            base_url=base_url,
            api_key=api_key,
            **rate_options,
        )

    return factory


PRESETS: dict[str, ProviderPreset] = {
    spec.provider_id: ProviderPreset(
        preset_id=spec.provider_id,
        display_name=spec.display_name,
        protocol=spec.protocol,
        base_url=spec.base_url,
        default_factory=_factory_for(spec),
        preferred_model=spec.preferred_model,
        allows_anonymous=spec.anonymous_allowed,
        docs_url=spec.docs_url,
        free_tier_note=spec.free_tier_note,
        local_rpm=spec.local_rpm,
        local_burst=spec.local_burst,
    )
    for spec in PROVIDER_SPECS.values()
}


class UnknownPresetError(ValueError):
    """Preset ist nicht registriert."""


class ProviderNotFoundError(LookupError):
    """Provider-ID existiert nicht in der Datenbank."""


class ModelNotFoundError(LookupError):
    """Modell wurde nicht über Discovery gefunden."""


class NoModelSelectedError(RuntimeError):
    """Inferenztest ohne ausgewähltes Modell."""


def _slug(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.strip().lower()).strip("-")
    return slug or "custom-provider"


def _validate_base_url(base_url: str) -> str:
    candidate = (base_url or "").strip().rstrip("/")
    parsed = urlparse(candidate)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("Base URL muss eine gültige http(s)-URL sein.")
    if parsed.scheme == "http" and parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("Unverschlüsselte Remote-Endpunkte sind nicht erlaubt.")
    return candidate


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
        self._rate_gates: dict[str, RateGate] = {}
        self.cost_policy = CostPolicy(self)
        self.role_caster = RoleCaster(store)
        self._backfill_roles()

    # -- Hilfen -----------------------------------------------------------

    def _backfill_roles(self) -> int:
        """Synchronisiert die Rollen einmalig für bereits verbundene Provider.

        Discovery ist nicht der einzige Weg in den Katalog: importierte oder
        ältere Datenbanken können Modelle ohne Rollen enthalten. Ein
        Versionsschlüssel verhindert, dass diese REPLACE-Schleife bei jedem
        Start läuft; neue Kataloge werden weiterhin bei Discovery synchronisiert.
        """
        if self.store.get_setting("role_schema_version") == ROLE_SCHEMA_VERSION:
            return 0
        synced = 0
        for provider in self.store.list_providers():
            models = self.store.list_models(provider["provider_id"])
            if not models:
                continue
            self.role_caster.sync(provider["provider_id"], models)
            synced += 1
        self.store.set_setting("role_schema_version", ROLE_SCHEMA_VERSION)
        return synced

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

    @staticmethod
    def _close_adapter(adapter: Any) -> None:
        close = getattr(adapter, "close", None)
        if callable(close):
            close()

    def _gate_for(self, provider_id: str) -> RateGate | None:
        """Ein gemeinsames Gate je Provider, auch für Probe-Aufrufe."""
        spec = PROVIDER_SPECS.get(provider_id)
        if spec is None or spec.local_rpm is None:
            return None
        gate = self._rate_gates.get(provider_id)
        if gate is None:
            gate = RateGate(spec.local_rpm, burst=spec.local_burst)
            self._rate_gates[provider_id] = gate
        return gate

    def _adapter_for(self, provider_id: str):
        provider = self._require_provider(provider_id)
        api_key = self.vault.get(provider_id)
        if api_key is None and not bool((provider.get("extra") or {}).get("anonymous")):
            raise ProviderAuthError("Für diesen Provider ist kein API-Key gespeichert.")
        adapter = self._adapter_for_provider(provider, api_key or "")
        gate = self._gate_for(provider_id)
        if gate is not None and hasattr(adapter, "rate_gate"):
            adapter.rate_gate = gate
        return adapter

    def _adapter_for_provider(self, provider: dict[str, Any], api_key: str):
        preset = PRESETS.get(provider["preset_id"])
        if preset is not None:
            return self._adapter(preset, provider["base_url"], api_key)

        # Freier Endpunkt: Konfiguration stammt ausschließlich aus der DB-Zeile.
        extra = provider.get("extra") or {}
        protocol = str(extra.get("protocol") or "openai")
        display_name = str(extra.get("display_name") or provider["display_name"])
        if self._factory_override is not None:
            return self._factory_override(provider["base_url"], api_key)
        if protocol == "anthropic":
            return AnthropicCompatibleAdapter(
                provider_id=provider["provider_id"],
                display_name=display_name,
                base_url=provider["base_url"],
                api_key=api_key,
            )
        return OpenAICompatibleAdapter(
            provider_id=provider["provider_id"],
            display_name=display_name,
            base_url=provider["base_url"],
            api_key=api_key,
        )

    def _view(self, provider: dict[str, Any]) -> dict[str, Any]:
        """Öffentliche Provider-Sicht — enthält niemals das Secret."""
        provider_id = provider["provider_id"]
        view = dict(provider)
        anonymous = bool((provider.get("extra") or {}).get("anonymous"))
        has_key = self.vault.has(provider_id)
        view["has_credential"] = has_key or anonymous
        view["credential_hint"] = self.vault.hint(provider_id)
        view["auth_mode"] = "api_key" if has_key else ("anonymous" if anonymous else "none")
        view["allow_unknown_price"] = bool(
            (provider.get("extra") or {}).get("allow_unknown_price")
        )
        return view

    @staticmethod
    def _catalog_empty(adapter: Any) -> bool:
        return getattr(adapter, "catalog_supported", True) is False

    @staticmethod
    def is_documented_free_model(provider_id: str, model_id: str) -> bool:
        """Nur ausdrücklich dokumentierte Modell-IDs gelten ohne Preis als frei."""
        return model_id in DOCUMENTED_FREE_MODELS.get(provider_id, {})

    @staticmethod
    def _metadata_is_free(metadata: Any) -> bool:
        """Preis-Metadaten des Gateways: prompt und completion müssen 0 sein."""
        if not isinstance(metadata, dict):
            return False
        pricing = metadata.get("pricing")
        if not isinstance(pricing, dict):
            return False
        try:
            prompt = float(pricing.get("prompt"))
            completion = float(pricing.get("completion"))
        except (TypeError, ValueError):
            return False
        return prompt == 0 and completion == 0

    @staticmethod
    def _metadata_is_text_chat(metadata: Any) -> bool:
        """Nur textausgebende Chat-Modelle, keine Musik-/Bildgeneratoren."""
        if not isinstance(metadata, dict):
            return True
        architecture = metadata.get("architecture")
        if not isinstance(architecture, dict):
            return True
        outputs = architecture.get("output_modalities")
        if not isinstance(outputs, list) or not outputs:
            return True
        return all(str(item).lower() == "text" for item in outputs)

    @classmethod
    def _is_free_model_info(cls, model: Any, provider_id: str = "") -> bool:
        model_id = str(getattr(model, "model_id", "") or "")
        metadata = getattr(model, "metadata", None)
        free = cls._metadata_is_free(metadata) or cls.is_documented_free_model(
            provider_id, model_id
        )
        return free and cls._metadata_is_text_chat(metadata)

    def model_is_free(self, provider_id: str, model_id: str) -> bool:
        """Wahr, wenn Preis-Metadaten oder die dokumentierte Auto-ID 0 belegen.

        Ein ``:free``-Suffix allein genügt nicht: Ein bezahltes Modell mit
        irreführendem Namen darf das 0-EUR-Budget nicht umgehen.
        """
        clean = self._normalize_model_id(provider_id, model_id)
        if self.model_is_known_paid(provider_id, clean):
            return False
        if self.is_documented_free_model(provider_id, clean):
            return True
        model = self.store.get_model(provider_id, clean)
        if not model:
            return False
        if self.nvidia_free_evidence(provider_id, clean):
            return True
        metadata = model.get("metadata")
        return self._metadata_is_free(metadata) and self._metadata_is_text_chat(metadata)

    def nvidia_free_evidence(self, provider_id: str, model_id: str) -> str | None:
        if provider_id != "nvidia_nim" or model_id not in NVIDIA_FREE_PROTOTYPES:
            return None
        provider = self.store.get_provider(provider_id)
        if provider and provider["base_url"].rstrip("/") == PROVIDER_SPECS["nvidia_nim"].base_url:
            return NVIDIA_FREE_PROTOTYPES[model_id]
        return None

    def model_is_known_paid(self, provider_id: str, model_id: str) -> bool:
        """Wahr, wenn die gespeicherten Preise eindeutig über null liegen."""
        model = self.store.get_model(provider_id, self._normalize_model_id(provider_id, model_id))
        if not model:
            return False
        metadata = model.get("metadata")
        if not isinstance(metadata, dict):
            return False
        observed = metadata.get("observed_cost_usd")
        try:
            if observed is not None and float(observed) > 0:
                return True
        except (TypeError, ValueError):
            pass
        pricing = metadata.get("pricing")
        if not isinstance(pricing, dict):
            return False
        for key in ("prompt", "completion", "input", "output", "request", "image", "audio", "cache_read", "cache_write"):
            try:
                if float(pricing.get(key)) > 0:
                    return True
            except (TypeError, ValueError):
                continue
        return False

    def cost_decision(
        self, provider_id: str, model_id: str, *, automatic: bool = False
    ) -> CostDecision:
        """Eine zentrale Kostenentscheidung für alle Ausführungspfade."""
        clean = self._normalize_model_id(provider_id, model_id)
        return self.cost_policy.decide(provider_id, clean, automatic=automatic)

    def list_models_view(self, provider_id: str) -> list[dict[str, Any]]:
        """Modelle inklusive Kostenstatus — Discovery ist keine Verfügbarkeit."""
        self._require_provider(provider_id)
        models: list[dict[str, Any]] = []
        for model in self.store.list_models(provider_id):
            decision = self.cost_decision(provider_id, model["model_id"])
            models.append(
                {
                    **model,
                    "cost_status": decision.status.value,
                    "cost_evidence": decision.evidence,
                    "cost_reason": decision.reason,
                    "cost_allowed": decision.explicit_allowed,
                    "cost_requires_opt_in": decision.requires_opt_in,
                    "automatic_allowed": decision.automatic_allowed,
                }
            )
        return models

    def set_cost_policy(self, provider_id: str, *, allow_unknown_price: bool) -> dict[str, Any]:
        """Speichert die bewusste Freigabe unbekannter Preise pro Provider."""
        provider = self._require_provider(provider_id)
        # Die Freigabe betrifft nur unbekannte Preise; bekannte Kosten
        # bleiben unabhängig davon gesperrt (die Policy prüft das separat).
        extra = dict(provider.get("extra") or {})
        extra["allow_unknown_price"] = bool(allow_unknown_price)
        self.store.upsert_provider(
            provider_id=provider_id,
            preset_id=provider["preset_id"],
            display_name=provider["display_name"],
            protocol=provider["protocol"],
            base_url=provider["base_url"],
            auth_style=provider.get("auth_style") or "bearer",
            extra=extra,
        )
        self.store.append_event(
            provider_id,
            "cost_policy",
            "Unbekannte Preise ausdrücklich freigegeben"
            if allow_unknown_price
            else "Unbekannte Preise wieder gesperrt",
        )
        return self._view(self._require_provider(provider_id))

    @staticmethod
    def _is_anonymous(provider: dict[str, Any]) -> bool:
        return bool((provider.get("extra") or {}).get("anonymous"))

    def ensure_model_allowed(self, provider_id: str, model_id: str) -> None:
        """Anonymes Kilo darf niemals versehentlich ein bezahltes Modell aufrufen."""
        provider = self._require_provider(provider_id)
        if (
            provider_id == "kilo"
            and self._is_anonymous(provider)
            and not self.model_is_free(provider_id, model_id)
        ):
            raise ProviderAuthError(
                f"Anonymes Kilo Free erlaubt nur kostenlose Modelle; "
                f"'{model_id}' benötigt ein bezahltes Konto."
            )

    # -- Aktionen ---------------------------------------------------------

    def list_presets(self) -> list[dict[str, Any]]:
        return [
            {
                "preset_id": preset.preset_id,
                "display_name": preset.display_name,
                "protocol": preset.protocol,
                "base_url": preset.base_url,
                "preferred_model": preset.preferred_model,
                "requires_api_key": not preset.allows_anonymous,
                "allows_anonymous": preset.allows_anonymous,
                "docs_url": preset.docs_url,
                "free_tier_note": preset.free_tier_note,
                "local_rpm": preset.local_rpm,
            }
            for preset in PRESETS.values()
        ]

    def list_catalog(self) -> list[dict[str, Any]]:
        connected = {p["provider_id"] for p in self.store.list_providers()}
        return [{**entry, "connected": entry["provider_id"] in connected} for entry in catalog_view()]

    def list_providers(self) -> list[dict[str, Any]]:
        return [self._view(p) for p in self.store.list_providers()]

    def connect(self, preset_id: str, api_key: str) -> dict[str, Any]:
        preset = self._preset(preset_id)
        key = (api_key or "").strip()
        if preset_id == "omniroute" and not key:
            key = os.environ.get("OMNIROUTE_API_KEY", "").strip()
        if not key and not preset.allows_anonymous:
            raise ValueError("API-Key darf nicht leer sein.")

        # Erst validieren — ein ungültiger Key wird nie persistiert.
        adapter = self._adapter(preset, preset.base_url, key)
        try:
            models = adapter.list_models()
            catalog_empty = self._catalog_empty(adapter)
        finally:
            self._close_adapter(adapter)
        if not models and not catalog_empty:
            raise ProviderError("Der Provider meldet keine verfügbaren Modelle.")

        self.store.upsert_provider(
            provider_id=preset.preset_id,
            preset_id=preset.preset_id,
            display_name=preset.display_name,
            protocol=preset.protocol,
            base_url=preset.base_url,
            extra={
                "protocol": preset.protocol,
                "display_name": preset.display_name,
                "anonymous": not bool(key),
            },
        )
        if key:
            self.vault.save(preset.preset_id, key)
        else:
            self.vault.delete(preset.preset_id)
        if preset_id in {"omniroute", "ovhcloud_free"}:
            self._save_discovered_models(self._require_provider(preset_id), models)
        detail = (
            "Verbindung erfolgreich geprüft (anonymes Free-Modell)"
            if not key
            else "Verbindung erfolgreich geprüft"
        )
        if not models:
            detail = "Verbindung gespeichert; Provider bietet keinen Modellkatalog"
        self.store.append_event(preset.preset_id, "connect", detail)
        return self._view(self._require_provider(preset.preset_id))

    def connect_custom(
        self,
        *,
        display_name: str,
        base_url: str,
        api_key: str,
        protocol: str = "openai",
    ) -> dict[str, Any]:
        """Verbindet einen frei konfigurierten OpenAI-/Anthropic-Endpunkt."""
        name = (display_name or "").strip()
        key = (api_key or "").strip()
        if not name:
            raise ValueError("Anzeigename darf nicht leer sein.")
        if not key:
            raise ValueError("API-Key darf nicht leer sein.")
        if protocol not in {"openai", "anthropic"}:
            raise ValueError("Protokoll muss 'openai' oder 'anthropic' sein.")
        url = _validate_base_url(base_url)
        provider_id = f"custom-{_slug(name)}"
        if self.store.get_provider(provider_id) is not None:
            raise ValueError(f"Provider existiert bereits: {provider_id}")

        if self._factory_override is not None:
            adapter = self._factory_override(url, key)
        elif protocol == "anthropic":
            adapter = AnthropicCompatibleAdapter(
                provider_id=provider_id, display_name=name, base_url=url, api_key=key
            )
        else:
            adapter = OpenAICompatibleAdapter(
                provider_id=provider_id, display_name=name, base_url=url, api_key=key
            )
        try:
            models = adapter.list_models()
            catalog_empty = self._catalog_empty(adapter)
        finally:
            self._close_adapter(adapter)
        if not models and not catalog_empty:
            raise ProviderError("Der Endpunkt meldet keine verfügbaren Modelle.")

        self.store.upsert_provider(
            provider_id=provider_id,
            preset_id="custom",
            display_name=name,
            protocol=protocol,
            base_url=url,
            extra={"protocol": protocol, "display_name": name},
        )
        self.vault.save(provider_id, key)
        self.store.append_event(provider_id, "connect", "Benutzerdefinierter Endpunkt verbunden")
        return self._view(self._require_provider(provider_id))

    def update_credential(self, provider_id: str, api_key: str) -> dict[str, Any]:
        provider = self._require_provider(provider_id)
        key = (api_key or "").strip()
        if not key:
            raise ValueError("API-Key darf nicht leer sein.")
        adapter = self._adapter_for_provider(provider, key)
        try:
            adapter.list_models()
        finally:
            self._close_adapter(adapter)
        self.vault.save(provider_id, key)
        extra = dict(provider.get("extra") or {})
        extra["anonymous"] = False
        self.store.upsert_provider(
            provider_id=provider_id,
            preset_id=provider["preset_id"],
            display_name=provider["display_name"],
            protocol=provider["protocol"],
            base_url=provider["base_url"],
            auth_style=provider.get("auth_style") or "bearer",
            extra=extra,
        )
        self.store.append_event(provider_id, "credential", "API-Key aktualisiert")
        return self._view(self._require_provider(provider_id))

    def disconnect(self, provider_id: str) -> dict[str, Any]:
        provider = self._require_provider(provider_id)
        self.vault.delete(provider_id)
        extra = dict(provider.get("extra") or {})
        preset = PRESETS.get(provider.get("preset_id") or "")
        extra["anonymous"] = bool(preset and preset.allows_anonymous)
        self.store.upsert_provider(
            provider_id=provider_id,
            preset_id=provider["preset_id"],
            display_name=provider["display_name"],
            protocol=provider["protocol"],
            base_url=provider["base_url"],
            auth_style=provider.get("auth_style") or "bearer",
            extra=extra,
        )
        self.store.append_event(provider_id, "disconnect", "API-Key entfernt")
        return self._view(self._require_provider(provider_id))

    def discover(self, provider_id: str) -> list[dict[str, Any]]:
        provider = self._require_provider(provider_id)
        adapter = self._adapter_for(provider_id)
        try:
            models = adapter.list_models()
        finally:
            self._close_adapter(adapter)
        if provider_id == "kilo" and self._is_anonymous(provider):
            models = [
                model
                for model in models
                if self._is_free_model_info(model, provider_id)
            ]
        self._save_discovered_models(provider, models)
        return self.list_models_view(provider_id)

    def _save_discovered_models(self, provider: dict[str, Any], models: list[Any]) -> None:
        provider_id = provider["provider_id"]
        records = [
            {
                "model_id": m.model_id,
                "display_name": m.display_name,
                "capabilities": {k: v.value for k, v in m.capabilities.items()},
                "metadata": m.metadata,
            }
            for m in models
        ]
        self.store.replace_models(provider_id, records)
        self.role_caster.sync(provider_id, records)
        preset = PRESETS.get(provider["preset_id"])
        available = [m.model_id for m in models]
        preferred = preset.preferred_model if preset else None
        if provider_id == "omniroute" and provider.get("selected_model") in available:
            preferred = provider["selected_model"]
        selected = preferred if preferred in available else (available[0] if available else None)
        if selected:
            self.store.set_selected_model(provider_id, selected)
        self.store.append_event(provider_id, "discover", f"{len(models)} Modelle gefunden")

    def role_summary(self, provider_id: str) -> dict[str, Any]:
        self._require_provider(provider_id)
        counts = self.role_caster.counts(provider_id)
        return {
            "provider_id": provider_id,
            "roles": [
                {"role": role, "label": label, "count": counts.get(role, 0)}
                for role, label in ROLE_DEFINITIONS.items()
            ],
            "total_assignments": sum(counts.values()),
        }

    def list_roles(
        self,
        provider_id: str,
        *,
        role: str | None = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        self._require_provider(provider_id)
        if role is not None and role not in ROLE_DEFINITIONS:
            raise ValueError(f"Unbekannte Studio-Rolle: {role}")
        rows = self.role_caster.assignments(provider_id, role=role, limit=limit)
        for row in rows:
            model = self.store.get_model(provider_id, row["model_id"])
            if model is not None:
                decision = self.cost_decision(provider_id, row["model_id"])
                row["cost_status"] = decision.status.value
                row["cost_allowed"] = decision.explicit_allowed
        return rows

    def refresh_roles(self, provider_id: str) -> dict[str, Any]:
        self._require_provider(provider_id)
        models = self.store.list_models(provider_id)
        self.role_caster.sync(provider_id, models)
        self.store.append_event(provider_id, "roles", "Studio-Rollen neu berechnet")
        return self.role_summary(provider_id)

    def role_matrix(self) -> list[dict[str, Any]]:
        return self.role_caster.matrix()

    def role_routes(self, role: str, *, limit: int = 500) -> list[dict[str, Any]]:
        """Automatisch erlaubte Rollenrouten über alle aktiven Provider.

        Die Rollenbesetzung bleibt katalogbasiert. Eine Rolle darf niemals
        einen unbekannten Preis automatisch auswählen; dafür wäre eine
        bewusste Einzelentscheidung nötig. Deshalb filtert diese Auswahl nur
        ``automatic_allowed`` (free/local), ordnet die ersten beiden Plätze
        anhand der Crew-Rollen zu und die Runtime prüft denselben Kandidaten
        danach nochmals über ihren gemeinsamen ``_target``-Pfad.
        """
        if role not in ROLE_DEFINITIONS:
            raise ValueError(f"Unbekannte Studio-Rolle: {role}")
        routes: list[dict[str, Any]] = []
        for row in self.store.list_role_candidates(role, limit=limit):
            model = self.store.get_model(row["provider_id"], row["model_id"])
            if model is None:
                continue
            try:
                decision = self.cost_decision(
                    row["provider_id"], row["model_id"], automatic=True
                )
            except (ProviderNotFoundError, ValueError):
                continue
            if not decision.automatic_allowed:
                continue
            routes.append(
                {
                    **row,
                    "cost_status": decision.status.value,
                    "cost_evidence": decision.evidence,
                }
            )
        slot = ROLE_TARGET_SLOTS.get(role, 0)
        if len(routes) > 1:
            slot %= len(routes)
            routes = routes[slot:] + routes[:slot]
        return routes

    @staticmethod
    def _normalize_model_id(provider_id: str, model_id: str) -> str:
        """Map the historical OpenCode prefix ``kc/`` to the gateway model ID."""
        clean = (model_id or "").strip()
        if provider_id == "kilo" and clean.startswith("kc/"):
            candidate = clean[3:]
            if candidate.startswith("kilo-auto/"):
                return candidate
        return clean

    def register_model(self, provider_id: str, model_id: str) -> dict[str, Any]:
        """Trägt ein Modell manuell ein (für Gateways ohne Modellkatalog)."""
        self._require_provider(provider_id)
        clean = self._normalize_model_id(provider_id, model_id)
        if not clean:
            raise ValueError("Modell-ID darf nicht leer sein.")
        self.ensure_model_allowed(provider_id, clean)
        self.store.add_model(provider_id, clean)
        self.store.set_selected_model(provider_id, clean)
        self.store.append_event(provider_id, "model", f"Modell manuell registriert: {clean}")
        return self._view(self._require_provider(provider_id))

    def select_model(self, provider_id: str, model_id: str) -> dict[str, Any]:
        self._require_provider(provider_id)
        clean = self._normalize_model_id(provider_id, model_id)
        self.ensure_model_allowed(provider_id, clean)
        if self.store.get_model(provider_id, clean) is None:
            raise ModelNotFoundError(f"Unbekanntes Modell: {clean}")
        self.store.set_selected_model(provider_id, clean)
        return self._view(self._require_provider(provider_id))

    def adapter_for(self, provider_id: str):
        """Öffentlicher Zugriff für Orchestrierung und Probe-Läufe."""
        return self._adapter_for(provider_id)

    def health(self, provider_id: str) -> dict[str, Any]:
        adapter = self._adapter_for(provider_id)
        try:
            result = adapter.health_check()
        finally:
            self._close_adapter(adapter)
        return {
            "ok": result.ok,
            "status_code": result.status_code,
            "latency_ms": result.latency_ms,
            "detail": result.detail,
            "auth_mode": self._view(self._require_provider(provider_id))["auth_mode"],
        }
