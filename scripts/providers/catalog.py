"""Provider-Katalog für Faceless Studio AI.

Enthält ausschließlich verifizierte, nicht-geheime Metadaten. Die Basis-URLs
stammen aus der lokal installierten ``ccgateway``-Konfiguration des Nutzers
(``%APPDATA%\\ccgateway\\providers.json``) und wurden gegen die jeweilige
Dokumentation abgeglichen. Es werden keine Limits, Preise oder Fähigkeiten
erfunden: unbekannte Werte bleiben leer.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

NVIDIA_BUILD_BASE_URL = "https://integrate.api.nvidia.com/v1"
OVHCLOUD_ANONYMOUS_BASE_URL = "https://oai.endpoints.kepler.ai.cloud.ovh.net/v1"
OVHCLOUD_ANONYMOUS_MODEL = "Mistral-Small-3.2-24B-Instruct-2506"
OVHCLOUD_ANONYMOUS_DOCS = (
    "https://docs.ovhcloud.com/en/guides/public-cloud/ai-machine-learning/ai-endpoints-getting-started"
)
NVIDIA_FREE_PROTOTYPES = {
    "nvidia/nemotron-3-ultra-550b-a55b": "https://build.nvidia.com/nvidia/nemotron-3-ultra-550b-a55b/build",
    "nvidia/nemotron-3.5-lightning-30b-a3b": "https://build.nvidia.com/nvidia/nemotron-3.5-lightning-30b-a3b/build",
    "nvidia/nemotron-3.5-bolt-e4b": "https://build.nvidia.com/nvidia/nemotron-3.5-bolt-e4b",
}

#: Modelle, deren kostenloser Zugang durch die jeweilige Anbieter-Dokumentation
#: bzw. den anonymen Live-Endpunkt belegt ist. Ein ``:free``-Suffix allein
#: zählt weiterhin nicht als Nachweis.
DOCUMENTED_FREE_MODELS: dict[str, dict[str, str]] = {
    "kilo": {
        "kilo-auto/free": "https://kilo.ai/docs/gateway",
    },
    "pollinations": {
        "openai-fast": "https://pollinations.ai",
    },
    "openrouter": {
        "openrouter/free": "https://openrouter.ai/openrouter/free",
    },
    "ovhcloud_free": {
        OVHCLOUD_ANONYMOUS_MODEL: OVHCLOUD_ANONYMOUS_DOCS,
    },
}


@dataclass(frozen=True)
class ProviderSpec:
    """Statische, nicht-geheime Beschreibung eines Providers."""

    provider_id: str
    display_name: str
    base_url: str
    protocol: str = "openai"  # "openai" | "anthropic"
    key_env: str = ""
    docs_url: str = ""
    free_tier_note: str = ""
    notes: str = ""
    authorized_launcher: bool = False
    #: Free-Modelle dürfen ohne API-Key genutzt werden (z. B. Kilo Free).
    anonymous_allowed: bool = False
    #: Vom Anbieter dokumentierte, bevorzugte Modell-ID (kein erfundener Wert).
    preferred_model: str | None = None
    #: Konservativer lokaler Request-Scheduler; ``None`` = kein Gate.
    local_rpm: float | None = None
    local_burst: int = 1

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


#: Die neun vom Nutzer ausdrücklich freigegebenen ``cc-*``-Launcher.
AUTHORIZED_PROVIDER_IDS: tuple[str, ...] = (
    "groq",
    "nvidia_nim",  # Launcher-Name ``cc-nvidia``, Key-Datei ``nvidia.key``
    "llm7",
    "literouter",
    "kilo",
    "openrouter",
    "unorouter",
    "nara",
    "mistral",
)


#: Reihenfolge ist bewusst stabil: ``nvidia_nim`` bleibt der erste Eintrag,
#: damit bestehende Clients und Tests ihre Standardauswahl behalten.
PROVIDER_SPECS: dict[str, ProviderSpec] = {
    "nvidia_nim": ProviderSpec(
        provider_id="nvidia_nim",
        display_name="NVIDIA NIM",
        base_url=NVIDIA_BUILD_BASE_URL,
        protocol="openai",
        key_env="NVIDIA_API_KEY",
        docs_url="https://build.nvidia.com",
        notes="Direkter OpenAI-kompatibler NIM-Endpunkt. Der lokale Scheduler "
        "ist konservativ auf 40 RPM begrenzt; die tatsächlichen Kontingente "
        "bleiben kontospezifisch.",
        authorized_launcher=True,
        preferred_model="nvidia/nemotron-3-ultra-550b-a55b",
        local_rpm=40.0,
        local_burst=1,
    ),
    "omniroute": ProviderSpec(
        provider_id="omniroute",
        display_name="OmniRoute",
        base_url="http://localhost:20128/v1",
        key_env="OMNIROUTE_API_KEY",
        docs_url="https://github.com/cheaper-inference/OmniRoute",
        notes="Lokales Gateway mit eigenen Upstream-Konten. Katalogzugriff belegt keine Inferenzkosten.",
        free_tier_note="Key eingeben oder den vorhandenen OMNIROUTE_API_KEY der Studio-Umgebung verwenden.",
    ),
    "groq": ProviderSpec(
        provider_id="groq",
        display_name="Groq",
        base_url="https://api.groq.com/openai/v1",
        protocol="openai",
        key_env="GROQ_API_KEY",
        docs_url="https://console.groq.com/docs",
        free_tier_note="Groq bietet laut eigener Dokumentation ein kostenloses "
        "Kontingent mit Rate-Limits pro Modell.",
        authorized_launcher=True,
    ),
    "llm7": ProviderSpec(
        provider_id="llm7",
        display_name="LLM7.io",
        base_url="https://api.llm7.io/v1",
        protocol="openai",
        key_env="LLM7_API_KEY",
        docs_url="https://llm7.io",
        authorized_launcher=True,
    ),
    "literouter": ProviderSpec(
        provider_id="literouter",
        display_name="LiteRouter",
        base_url="https://api.literouter.com/v1",
        protocol="openai",
        key_env="LITEROUTER_API_KEY",
        docs_url="https://literouter.com",
        authorized_launcher=True,
    ),
    "kilo": ProviderSpec(
        provider_id="kilo",
        display_name="Kilo AI Gateway",
        base_url="https://ai-gateway.kilo.ai/api/v1",
        protocol="openai",
        key_env="KILO_API_KEY",
        docs_url="https://kilo.ai/docs/gateway",
        free_tier_note="Kilo Free Modelle sind ohne Key anonym nutzbar; "
        "offiziell 200 Requests/Stunde pro IP. Prompts können vom "
        "Upstream-Anbieter protokolliert werden.",
        notes="Modell-ID kilo-auto/free; der historische Alias "
        "kc/kilo-auto/free wird auf die dokumentierte ID normalisiert.",
        authorized_launcher=True,
        anonymous_allowed=True,
        preferred_model="kilo-auto/free",
        local_rpm=200.0 / 60.0,
        # Ein kleiner Burst verhindert 18-Sekunden-Pausen während Onboarding
        # (Connect, Health, Discovery); der 200/h-Schnitt bleibt begrenzt.
        local_burst=5,
    ),
    "pollinations": ProviderSpec(
        provider_id="pollinations",
        display_name="Pollinations",
        base_url="https://text.pollinations.ai/openai",
        protocol="openai",
        key_env="",
        docs_url="https://pollinations.ai",
        free_tier_note="Anonymer Free-Tier für Textmodelle; der Live-Endpunkt "
        "antwortet ohne API-Key. Keine Kostenmetadaten in der Antwort.",
        notes="Kostenloser OpenAI-kompatibler Text-Endpunkt. Modell openai-fast "
        "wird nur bei belegtem anonymem Free-Zugang freigegeben.",
        anonymous_allowed=True,
        preferred_model="openai-fast",
    ),
    "openrouter": ProviderSpec(
        provider_id="openrouter",
        display_name="OpenRouter",
        base_url="https://openrouter.ai/api/v1",
        protocol="openai",
        key_env="OPENROUTER_API_KEY",
        docs_url="https://openrouter.ai/docs",
        free_tier_note="openrouter/free leitet an kostenlose Modelle weiter. "
        "Einzelmodelle werden anhand ihrer Preis-Metadaten bewertet.",
        authorized_launcher=True,
        preferred_model="openrouter/free",
    ),
    "ovhcloud_free": ProviderSpec(
        provider_id="ovhcloud_free",
        display_name="OVHcloud Anonymous",
        base_url=OVHCLOUD_ANONYMOUS_BASE_URL,
        docs_url=OVHCLOUD_ANONYMOUS_DOCS,
        free_tier_note="Anonymer Textzugang ohne Abrechnungskonto. Studio sendet keinen Schlüssel.",
        anonymous_allowed=True,
        preferred_model=OVHCLOUD_ANONYMOUS_MODEL,
        local_rpm=2.0,
    ),
    "unorouter": ProviderSpec(
        provider_id="unorouter",
        display_name="UnoRouter",
        base_url="https://api.unorouter.com/v1",
        protocol="openai",
        key_env="UNOROUTER_API_KEY",
        docs_url="https://unorouter.com",
        authorized_launcher=True,
    ),
    "nara": ProviderSpec(
        provider_id="nara",
        display_name="Bynara / NaraRouter",
        base_url="https://router.bynara.id",
        protocol="anthropic",
        key_env="BYNARA_API_KEY",
        docs_url="https://bynara.id",
        notes="Spricht die Anthropic Messages API (/v1/messages) mit x-api-key.",
        authorized_launcher=True,
    ),
    "mistral": ProviderSpec(
        provider_id="mistral",
        display_name="Mistral",
        base_url="https://api.mistral.ai/v1",
        protocol="openai",
        key_env="MISTRAL_API_KEY",
        docs_url="https://docs.mistral.ai",
        free_tier_note="Mistral bietet laut eigener Dokumentation einen "
        "kostenlosen Experimentier-Tarif mit eigenen Rate-Limits.",
        authorized_launcher=True,
    ),
}


def get_spec(provider_id: str) -> ProviderSpec:
    try:
        return PROVIDER_SPECS[provider_id]
    except KeyError as exc:
        raise KeyError(f"Unbekannter Provider im Katalog: {provider_id}") from exc


def list_specs(protocol: str | None = None) -> list[ProviderSpec]:
    specs = list(PROVIDER_SPECS.values())
    if protocol is not None:
        specs = [spec for spec in specs if spec.protocol == protocol]
    return specs


def catalog_view() -> list[dict[str, object]]:
    """Öffentliche Sicht für UI und API — ohne Secrets."""
    return [
        {
            **spec.to_dict(),
            "authorized": spec.provider_id in AUTHORIZED_PROVIDER_IDS,
            "requires_api_key": not spec.anonymous_allowed,
            "allows_anonymous": spec.anonymous_allowed,
        }
        for spec in PROVIDER_SPECS.values()
    ]
