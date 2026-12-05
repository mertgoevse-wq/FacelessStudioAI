"""Kontrollierte Live-Verbindungstests für alle verbundenen Provider.

Führt pro Provider genau einen Modellkatalog-Abruf und ein bis zwei kleine
Chat-Anfragen aus. Schreibt ausschließlich nicht-geheime Messwerte in ein
Evidence-JSON. Keys werden vor jeder Ausgabe aus Fehlertexten entfernt.
"""

from __future__ import annotations

import argparse
import json
import time
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from providers.catalog import AUTHORIZED_PROVIDER_IDS, get_spec
from providers.credentials import CredentialVault
from providers.entry import DEFAULT_DB_PATH
from providers.runtime import ProviderRuntime
from providers.store import SQLiteStore

PROJECT_ROOT = Path(__file__).resolve().parents[2]
EVIDENCE_DIR = PROJECT_ROOT / "artifacts" / "evidence" / "providers"

#: Modelle, die für einen Ping-Test bevorzugt werden (nur Auswahl-Heuristik,
#: keine Aussage über Verfügbarkeit oder Fähigkeiten).
MODEL_PREFERENCES: tuple[str, ...] = (
    "llama-3.1-8b-instant",
    "llama-3.3-70b-versatile",
    "openai/gpt-oss-20b",
    "openai/gpt-oss-120b",
    "mistral-small-latest",
    "mistral-small-2506",
    "glm-4.5-flash",
    "glm-4.6-flash",
    "codestral-latest",
    "meta-llama/llama-3.3-70b-instruct:free",
)
EXCLUDE_TOKENS = ("embed", "rerank", "whisper", "tts", "image", "video", "vision-only", "guard")


@dataclass
class ProviderProbe:
    provider_id: str
    display_name: str
    base_url: str
    protocol: str
    credential_present: bool
    catalog_ok: bool = False
    model_count: int = 0
    sample_models: list[str] = field(default_factory=list)
    selected_model: str | None = None
    chat_ok: bool = False
    chat_latency_ms: float | None = None
    chat_text_preview: str | None = None
    json_mode_ok: bool | None = None
    usage: dict[str, Any] = field(default_factory=dict)
    error: str | None = None
    json_error: str | None = None


def _redact(text: str, secret: str | None) -> str:
    if secret and secret in text:
        text = text.replace(secret, "[REDACTED]")
    return text[:400]


def _choose_model(models: list[str]) -> str | None:
    usable = [
        model
        for model in models
        if not any(token in model.lower() for token in EXCLUDE_TOKENS)
    ]
    for preferred in MODEL_PREFERENCES:
        if preferred in usable:
            return preferred
    for model in usable:
        if any(token in model.lower() for token in ("llama", "gpt", "mistral", "glm", "qwen", "deepseek", "gemma")):
            return model
    return usable[0] if usable else None


def probe_provider(
    service,
    runtime: ProviderRuntime,
    provider_id: str,
    *,
    timeout_note: float,
    json_test: bool,
) -> ProviderProbe:
    spec = get_spec(provider_id)
    store: SQLiteStore = service.store
    vault: CredentialVault = service.vault
    probe = ProviderProbe(
        provider_id=provider_id,
        display_name=spec.display_name,
        base_url=spec.base_url,
        protocol=spec.protocol,
        credential_present=vault.has(provider_id),
    )
    secret = vault.get(provider_id) if probe.credential_present else None
    if not probe.credential_present:
        probe.error = "kein Credential im Store"
        return probe

    # Provider-Zeile sicherstellen, damit Discovery/Modelle persistiert werden.
    store.upsert_provider(
        provider_id=provider_id,
        preset_id=provider_id,
        display_name=spec.display_name,
        protocol=spec.protocol,
        base_url=spec.base_url,
        extra={"protocol": spec.protocol, "display_name": spec.display_name},
    )

    adapter = None
    try:
        adapter = service.adapter_for(provider_id)
        models = adapter.list_models()
        probe.catalog_ok = True
        probe.model_count = len(models)
        probe.sample_models = [m.model_id for m in models[:12]]
        if models:
            store.replace_models(
                provider_id,
                [
                    {
                        "model_id": m.model_id,
                        "display_name": m.display_name,
                        "capabilities": {},
                        "metadata": m.metadata,
                    }
                    for m in models
                ],
            )
        chosen = _choose_model([m.model_id for m in models])
        if chosen:
            store.set_selected_model(provider_id, chosen)
            probe.selected_model = chosen
    except Exception as exc:  # noqa: BLE001 - Diagnose statt Abbruch
        probe.error = f"{type(exc).__name__}: {_redact(str(exc), secret)}"
        return probe
    finally:
        if adapter is not None:
            service._close_adapter(adapter)

    if not probe.selected_model:
        probe.error = "kein Testmodell aus dem Katalog auswählbar"
        return probe

    started = time.perf_counter()
    try:
        payload = runtime.inference_test(
            provider_id,
            "Reply with exactly one word: PONG",
            max_tokens=16,
        )
        probe.chat_ok = True
        probe.chat_latency_ms = round((time.perf_counter() - started) * 1000, 1)
        probe.chat_text_preview = _redact(str(payload.get("text") or "").strip(), secret)
        probe.usage = payload.get("usage") or {}
    except Exception as exc:  # noqa: BLE001
        probe.chat_latency_ms = round((time.perf_counter() - started) * 1000, 1)
        probe.error = f"{type(exc).__name__}: {_redact(str(exc), secret)}"
        return probe

    if json_test:
        try:
            payload = runtime.structured_test(
                provider_id,
                'Return only this JSON object: {"status": "ok"}',
                max_tokens=32,
            )
            parsed = payload.get("json")
            probe.json_mode_ok = isinstance(parsed, dict) and parsed.get("status") == "ok"
        except Exception as exc:  # noqa: BLE001
            probe.json_mode_ok = False
            probe.json_error = f"{type(exc).__name__}: {_redact(str(exc), secret)}"
    return probe


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Live-Verbindungstests der Provider")
    parser.add_argument("--providers", nargs="*", default=None)
    parser.add_argument("--no-json-test", action="store_true")
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)

    providers = args.providers or list(AUTHORIZED_PROVIDER_IDS)
    store = SQLiteStore(DEFAULT_DB_PATH)
    vault = CredentialVault(store)

    from providers.service import ProviderService

    service = ProviderService(store=store, vault=vault)
    # Auch der Diagnose-Lauf geht durch die strikte 0-EUR-Policy und den
    # lokalen Orchestrator. Es gibt keinen direkten Adapter-Chat mehr.
    runtime = ProviderRuntime(
        service,
        {"version": 0, "strategy": "direct", "source": "probe"},
    )

    results: list[ProviderProbe] = []
    for provider_id in providers:
        print(f"[probe] {provider_id} ...", flush=True)
        probe = probe_provider(
            service,
            runtime,
            provider_id,
            timeout_note=45.0,
            json_test=not args.no_json_test,
        )
        results.append(probe)
        status = "OK" if probe.chat_ok else ("KATALOG" if probe.catalog_ok else "FEHLER")
        print(
            f"  -> {status} models={probe.model_count} model={probe.selected_model} "
            f"{probe.error or ''}",
            flush=True,
        )

    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    out = args.out or EVIDENCE_DIR / f"probe_{datetime.now(UTC):%Y%m%dT%H%M%SZ}.json"
    payload = {
        "generated_at": datetime.now(UTC).isoformat(),
        "providers": [asdict(r) for r in results],
        "summary": {
            "tested": len(results),
            "chat_ok": sum(1 for r in results if r.chat_ok),
            "catalog_ok": sum(1 for r in results if r.catalog_ok),
            "json_mode_ok": sum(1 for r in results if r.json_mode_ok),
        },
    }
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nEvidence: {out}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
