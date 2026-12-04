"""Sicherer Import der bereits vorhandenen ``cc-*``-Provider-Zugänge.

Der Importer läuft vollständig lokal. Er liest die Key-Dateien aus
``%APPDATA%\\ccgateway`` (vom Nutzer ausdrücklich freigegeben), übernimmt den
Wert direkt in den DPAPI-gesicherten Credential Store und gibt ausschließlich
Statusinformationen zurück — niemals Schlüssel, Teile davon oder Dateiinhalte.

Aufruf::

    python -m providers.importer --dry-run     # nur Präsenz prüfen
    python -m providers.importer --apply       # Keys importieren
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

from providers.catalog import AUTHORIZED_PROVIDER_IDS, get_spec
from providers.credentials import CredentialVault
from providers.store import SQLiteStore

#: Dateiname des Launchers weicht bei NVIDIA von der Provider-ID ab.
KEY_FILE_ALIASES: dict[str, str] = {"nvidia_nim": "nvidia"}


class KeyFileError(ValueError):
    """Key-Datei ist vorhanden, aber nicht lesbar oder leer."""


@dataclass
class ImportResult:
    provider_id: str
    display_name: str
    key_file_present: bool
    imported: bool
    base_url: str
    detail: str = ""

    def public(self) -> dict[str, object]:
        return asdict(self)


def default_source_dir() -> Path:
    appdata = os.environ.get("APPDATA")
    if appdata:
        return Path(appdata) / "ccgateway"
    return Path.home() / "AppData" / "Roaming" / "ccgateway"


def key_file_for(provider_id: str, source_dir: Path) -> Path:
    alias = KEY_FILE_ALIASES.get(provider_id, provider_id)
    return source_dir / f"{alias}.key"


def _extract_secret(text: str) -> str:
    """Liest den Key aus einer Datei, ohne ihn irgendwo auszugeben."""
    stripped = text.strip()
    if not stripped:
        raise KeyFileError("Key-Datei ist leer.")

    if stripped.startswith("{"):
        try:
            payload = json.loads(stripped)
        except ValueError as exc:
            raise KeyFileError("Key-Datei enthält ungültiges JSON.") from exc
        for field in ("api_key", "apiKey", "key", "token"):
            value = payload.get(field)
            if isinstance(value, str) and value.strip():
                return value.strip()
        for value in payload.values():
            if isinstance(value, str) and len(value.strip()) >= 8:
                return value.strip()
        raise KeyFileError("JSON-Key-Datei enthält keinen verwendbaren Wert.")

    for line in stripped.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" in line:
            name, _, value = line.partition("=")
            if "KEY" in name.upper() or "TOKEN" in name.upper():
                return value.strip().strip('"').strip("'")
        return line.strip().strip('"').strip("'")
    raise KeyFileError("Key-Datei enthält keinen verwendbaren Wert.")


def import_credentials(
    vault: CredentialVault,
    source_dir: Path | None = None,
    provider_ids: tuple[str, ...] = AUTHORIZED_PROVIDER_IDS,
    *,
    apply: bool = False,
) -> list[ImportResult]:
    """Importiert freigegebene Keys. ``apply=False`` liest keine Dateiinhalte."""
    source = Path(source_dir) if source_dir else default_source_dir()
    results: list[ImportResult] = []

    for provider_id in provider_ids:
        spec = get_spec(provider_id)
        path = key_file_for(provider_id, source)
        exists = path.is_file()
        result = ImportResult(
            provider_id=provider_id,
            display_name=spec.display_name,
            key_file_present=exists,
            imported=False,
            base_url=spec.base_url,
        )
        if not exists:
            result.detail = "kein Key im ccgateway-Verzeichnis"
            results.append(result)
            continue
        if not apply:
            result.detail = "vorhanden (Dry-Run, nicht importiert)"
            results.append(result)
            continue
        try:
            secret = _extract_secret(path.read_text(encoding="utf-8", errors="replace"))
        except (KeyFileError, OSError) as exc:
            result.detail = f"Import fehlgeschlagen: {type(exc).__name__}"
            results.append(result)
            continue
        try:
            vault.save(provider_id, secret)
        except Exception as exc:  # noqa: BLE001 - Fehlerklasse reicht, kein Secret im Report
            result.detail = f"Speichern fehlgeschlagen: {type(exc).__name__}"
            results.append(result)
            continue
        result.imported = True
        result.detail = "importiert (DPAPI)"
        results.append(result)

    return results


def build_vault(db_path: Path | None = None) -> CredentialVault:
    from providers.entry import DEFAULT_DB_PATH

    store = SQLiteStore(db_path or DEFAULT_DB_PATH)
    return CredentialVault(store)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="cc-* Credentials sicher importieren")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--apply", action="store_true", help="Keys in den DPAPI-Store schreiben")
    group.add_argument("--dry-run", action="store_true", help="nur Präsenz prüfen (Standard)")
    parser.add_argument("--source", type=Path, default=None, help="ccgateway-Verzeichnis")
    parser.add_argument("--db", type=Path, default=None, help="Pfad zur Studio-Datenbank")
    parser.add_argument("--json", action="store_true", help="JSON-Ausgabe")
    args = parser.parse_args(argv)

    apply = bool(args.apply)
    try:
        vault = build_vault(args.db)
    except Exception as exc:  # noqa: BLE001 - DPAPI kann auf Nicht-Windows fehlen
        print(json.dumps({"error": type(exc).__name__, "message": "Credential-Store nicht verfügbar"}))
        return 2

    results = import_credentials(vault, args.source, apply=apply)
    payload = {
        "mode": "apply" if apply else "dry-run",
        "source": str(args.source or default_source_dir()),
        "results": [r.public() for r in results],
        "imported_count": sum(1 for r in results if r.imported),
        "present_count": sum(1 for r in results if r.key_file_present),
    }
    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        for r in results:
            marker = "OK " if r.imported else ("--  " if not r.key_file_present else "..  ")
            print(f"{marker}{r.provider_id:14s} {r.detail}")
        print(f"\nVorhanden: {payload['present_count']}/{len(results)} · Importiert: {payload['imported_count']}")
    if not apply:
        return 0
    return 0 if all(r.imported or not r.key_file_present for r in results) else 1


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
