"""Zentrale 0-EUR-Kostenpolicy für alle Provider-Aufrufe.

Die Policy ist die einzige Stelle, die entscheidet, ob ein Modell aufgerufen
werden darf. Sie unterscheidet vier belegte Zustände:

``free``
    Das Gateway liefert Prompt- und Completion-Preis explizit mit 0 (oder die
    dokumentierte Kilo-Auto-Free-ID).
``local``
    Der Endpunkt läuft auf dem lokalen Rechner; es entstehen keine externen
    Inferenzkosten.
``unknown``
    Es liegt kein Preisbeleg vor. Ein expliziter Aufruf ist nur nach einer
    bewusst gespeicherten Freigabe erlaubt; automatische Fallbacks nie.
``paid``
    Mindestens ein Preis ist größer als 0. Im 0-EUR-Modus immer gesperrt.

Die Policy ersetzt die verstreuten ``model_is_known_paid``-Prüfungen. Jede
Ausführungsschicht (Chat, Streaming, Structured Output, Probe) muss dieselbe
Entscheidung verwenden.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
from typing import Any
from urllib.parse import urlparse

from providers.orchestrator import BudgetExceededError

LOCAL_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})


class CostStatus(str, Enum):
    FREE = "free"
    LOCAL = "local"
    UNKNOWN = "unknown"
    PAID = "paid"


@dataclass(frozen=True)
class CostDecision:
    provider_id: str
    model_id: str
    status: CostStatus
    evidence: str
    opt_in: bool

    @property
    def automatic_allowed(self) -> bool:
        return self.status in (CostStatus.FREE, CostStatus.LOCAL)

    @property
    def explicit_allowed(self) -> bool:
        return self.automatic_allowed or (
            self.status is CostStatus.UNKNOWN and self.opt_in
        )

    @property
    def requires_opt_in(self) -> bool:
        return self.status is CostStatus.UNKNOWN and not self.opt_in

    @property
    def reason(self) -> str:
        if self.status is CostStatus.FREE:
            return "verifizierter Nullpreis"
        if self.status is CostStatus.LOCAL:
            return "lokaler Endpunkt"
        if self.status is CostStatus.PAID:
            return "bekannte Kosten"
        if self.opt_in:
            return "unbekannter Preis, ausdrücklich freigegeben"
        return "unbekannter Preis, keine Freigabe"

    def as_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["status"] = self.status.value
        data["automatic_allowed"] = self.automatic_allowed
        data["explicit_allowed"] = self.explicit_allowed
        data["requires_opt_in"] = self.requires_opt_in
        data["reason"] = self.reason
        return data


class ProviderCostPolicyError(BudgetExceededError):
    """Ein Modell darf im strikten 0-EUR-Modus nicht aufgerufen werden."""

    def __init__(self, message: str, *, decision: CostDecision) -> None:
        super().__init__(message)
        self.decision = decision


class CostPolicy:
    """Wendet die 0-EUR-Regeln auf persistierte Provider und Modelle an."""

    def __init__(self, service: Any) -> None:
        self.service = service

    @staticmethod
    def _is_local_url(base_url: str) -> bool:
        try:
            return (urlparse(base_url).hostname or "").lower() in LOCAL_HOSTS
        except ValueError:
            return False

    def decide(
        self,
        provider_id: str,
        model_id: str,
        *,
        automatic: bool = False,
    ) -> CostDecision:
        provider = self.service.store.get_provider(provider_id)
        if provider is None:
            return CostDecision(
                provider_id,
                model_id,
                CostStatus.UNKNOWN,
                "Provider ist nicht verbunden.",
                False,
            )
        opt_in = bool((provider.get("extra") or {}).get("allow_unknown_price"))
        base_url = provider.get("base_url") or ""
        local = self._is_local_url(base_url)
        gateway = provider.get("preset_id") == "omniroute" or (
            local and (urlparse(base_url).netloc.rsplit(":", 1)[-1] == "20128")
        )
        if gateway:
            paid = self.service.model_is_known_paid(provider_id, model_id)
            return CostDecision(
                provider_id, model_id, CostStatus.PAID if paid else CostStatus.UNKNOWN,
                "OmniRoute führt über potenziell kostenpflichtige Upstream-Konten. "
                "Der Katalog bestätigt keine durchgesetzte Free-Route.",
                False,
            )
        if local:
            decision = CostDecision(
                provider_id,
                model_id,
                CostStatus.LOCAL,
                "Base-URL zeigt auf loopback; lokale Inferenz.",
                opt_in,
            )
        elif self.service.model_is_known_paid(provider_id, model_id):
            decision = CostDecision(
                provider_id,
                model_id,
                CostStatus.PAID,
                "Preis-Metadaten oder gemeldete Antwortkosten belegen Kosten über 0.",
                opt_in,
            )
        elif self.service.model_is_free(provider_id, model_id):
            if self.service.is_documented_free_model(provider_id, model_id):
                evidence = "Vom Anbieter dokumentierte kostenlose Modell-ID."
            elif nvidia_source := self.service.nvidia_free_evidence(provider_id, model_id):
                evidence = f"NVIDIA Build dokumentiert einen kostenlosen Prototyp-Endpunkt: {nvidia_source}"
            else:
                evidence = "Gateway-Preis-Metadaten: prompt=0 und completion=0."
            decision = CostDecision(
                provider_id,
                model_id,
                CostStatus.FREE,
                evidence,
                opt_in,
            )
        else:
            decision = CostDecision(
                provider_id,
                model_id,
                CostStatus.UNKNOWN,
                "Kein Preisbeleg in den gespeicherten Modell-Metadaten.",
                opt_in,
            )
        return decision

    def enforce(self, decision: CostDecision, *, automatic: bool = False) -> None:
        if automatic and not decision.automatic_allowed:
            raise ProviderCostPolicyError(
                f"0-EUR-Policy: automatische Fallbacks verwenden nur kostenlose "
                f"oder lokale Modelle; '{decision.provider_id}/{decision.model_id}' "
                f"ist '{decision.status.value}' ({decision.reason}).",
                decision=decision,
            )
        if not automatic and not decision.explicit_allowed:
            if decision.status is CostStatus.PAID:
                message = (
                    f"0-EUR-Budget: '{decision.provider_id}/{decision.model_id}' "
                    "hat bekannte Kosten; der Request wird nicht gesendet."
                )
            else:
                message = (
                    f"0-EUR-Policy: '{decision.provider_id}/{decision.model_id}' "
                    "hat keinen belegten Preis und ist ohne ausdrückliche "
                    "Freigabe gesperrt. Dokumentierten Free-Tarif nachweisen "
                    "oder die unbekannten Preise für diesen Provider bewusst "
                    "freigeben."
                )
            raise ProviderCostPolicyError(message, decision=decision)
