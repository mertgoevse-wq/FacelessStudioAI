"""Echter Laufzeit-Test für Orchestrator + Champion gegen den laufenden Server.

Der Test spricht ausschließlich HTTP und speichert keine Schlüssel. Er prüft:

1. ``/api/runtime/config`` meldet die geladene Champion-Konfiguration und den
   verdrahteten Orchestrator.
2. ``/api/runtime/chat`` führt einen echten Provider-Request aus, ordnet ihn
   einem Provider/Modell zu und erhöht den Orchestrator-Request-Zähler.
3. Optional läuft auch der UI-Pfad ``inference-test`` durch den Orchestrator.

Aufruf (Server muss laufen):

    python scripts/verify_runtime_wiring.py --providers nara groq --inference-provider groq

``--providers`` ist eine Fallback-Reihenfolge; der erste funktionierende
Provider gewinnt. Ohne Angabe werden alle verbundenen Provider alphabetisch
versucht.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE_DIR = ROOT / "artifacts" / "evidence" / "runtime"
DEFAULT_URL = os.environ.get("STUDIO_URL", "http://127.0.0.1:8080")


def _request(method: str, url: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    data = None
    headers = {"Accept": "application/json"}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"{method} {url} → HTTP {exc.code}: {body[:500]}") from exc


def _request_count(config: dict[str, Any]) -> int:
    stats = (config.get("orchestrator") or {}).get("stats") or {}
    return sum(int(item.get("requests") or 0) for item in stats.values())


def _assert_no_secret(payload: dict[str, Any]) -> None:
    text = json.dumps(payload, ensure_ascii=False).lower()
    for marker in ("api_key", "authorization", "bearer "):
        if marker in text:
            raise AssertionError(f"Antwort enthält ein secretartiges Feld: {marker}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Orchestrator/Champion Runtime-Test")
    parser.add_argument("--url", default=DEFAULT_URL)
    parser.add_argument("--providers", nargs="*", default=None)
    parser.add_argument("--inference-provider", default=None)
    parser.add_argument("--prompt", default="Antworte mit genau einem Wort: PONG")
    args = parser.parse_args(argv)
    base = args.url.rstrip("/")

    started = time.perf_counter()
    config_before = _request("GET", f"{base}/api/runtime/config")
    if not config_before.get("enabled"):
        raise AssertionError("Runtime ist nicht verdrahtet.")
    champion = config_before["champion"]
    workflow = config_before["workflow"]
    print(
        f"[runtime] Champion v{champion['version']} · {workflow['strategy']} · "
        f"max. {workflow['max_attempts']} Versuche"
    )

    response = _request(
        "POST",
        f"{base}/api/runtime/chat",
        {"prompt": args.prompt, "providers": args.providers, "max_tokens": 128},
    )
    _assert_no_secret(response)
    if not str(response.get("text") or "").strip():
        raise AssertionError("Provider lieferte eine leere Antwort.")
    routing = response["routing"]
    print(
        f"[runtime] Chat: {routing['provider_id']} / {routing['model']} · "
        f"{routing['fallbacks_used']} Fallback(s) · {routing['elapsed_ms']} ms"
    )
    print(f"[runtime] Antwort: {response['text'].strip()[:120]}")

    config_after = _request("GET", f"{base}/api/runtime/config")
    before = _request_count(config_before)
    after = _request_count(config_after)
    if after <= before:
        raise AssertionError(f"Orchestrator-Zähler stieg nicht ({before} → {after}).")
    if response["runtime"]["champion"]["version"] != champion["version"]:
        raise AssertionError("Antwort und Runtime-Konfiguration nennen verschiedene Champions.")

    inference: dict[str, Any] | None = None
    if args.inference_provider:
        inference = _request(
            "POST",
            f"{base}/api/providers/{args.inference_provider}/inference-test",
            {"prompt": args.prompt},
        )
        _assert_no_secret(inference)
        if inference["orchestration"]["provider_id"] != args.inference_provider:
            raise AssertionError("Inferenztest lief nicht über den angegebenen Provider.")
        print(
            f"[runtime] inference-test: {inference['model_id']} · "
            f"{inference['orchestration']['requests_delta']} Request(s), "
            f"{inference['orchestration']['retries_delta']} Retry(s)"
        )

    elapsed_ms = round((time.perf_counter() - started) * 1000, 1)
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    evidence = {
        "generated_at": datetime.now(UTC).isoformat(),
        "base_url": base,
        "prompt": args.prompt,
        "champion": champion,
        "workflow": workflow,
        "chat": response,
        "inference_test": inference,
        "orchestrator_requests_before": before,
        "orchestrator_requests_after": after,
        "elapsed_ms": elapsed_ms,
    }
    path = EVIDENCE_DIR / f"runtime_wiring_{stamp}.json"
    path.write_text(json.dumps(evidence, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[runtime] Nachweis: {path.relative_to(ROOT).as_posix()}")
    print(f"[runtime] OK in {elapsed_ms} ms")
    return 0


if __name__ == "__main__":
    sys.exit(main())
