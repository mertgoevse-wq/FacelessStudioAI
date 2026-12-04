"""Tests für den sicheren ccgateway-Credential-Importer."""

from __future__ import annotations

import json

from providers.credentials import CredentialVault, InMemoryProtector
from providers.importer import import_credentials, key_file_for
from providers.store import SQLiteStore


def _vault(tmp_path) -> CredentialVault:
    return CredentialVault(SQLiteStore(tmp_path / "studio.db"), protector=InMemoryProtector())


def _write_key(source, provider_id: str, content: str) -> None:
    source.mkdir(parents=True, exist_ok=True)
    key_file_for(provider_id, source).write_text(content, encoding="utf-8")


def test_dry_run_never_imports_or_reads(tmp_path):
    source = tmp_path / "ccgateway"
    _write_key(source, "groq", "gsk_super-secret-1234567890")
    vault = _vault(tmp_path)

    results = import_credentials(vault, source, provider_ids=("groq",), apply=False)

    assert results[0].key_file_present is True
    assert results[0].imported is False
    assert vault.has("groq") is False


def test_apply_imports_into_vault_and_report_has_no_secret(tmp_path):
    source = tmp_path / "ccgateway"
    _write_key(source, "groq", "gsk_super-secret-1234567890")
    vault = _vault(tmp_path)

    results = import_credentials(vault, source, provider_ids=("groq",), apply=True)
    payload = json.dumps([r.public() for r in results])

    assert results[0].imported is True
    assert vault.get("groq") == "gsk_super-secret-1234567890"
    assert "gsk_super-secret" not in payload
    assert "1234567890" not in payload


def test_missing_key_file_is_reported_without_error(tmp_path):
    vault = _vault(tmp_path)

    results = import_credentials(vault, tmp_path / "empty", provider_ids=("unorouter",), apply=True)

    assert results[0].key_file_present is False
    assert results[0].imported is False
    assert "ccgateway" in results[0].detail


def test_empty_key_file_fails_without_leaking_content(tmp_path):
    source = tmp_path / "ccgateway"
    _write_key(source, "mistral", "   \n")
    vault = _vault(tmp_path)

    results = import_credentials(vault, source, provider_ids=("mistral",), apply=True)

    assert results[0].imported is False
    assert results[0].detail.startswith("Import fehlgeschlagen")
    assert vault.has("mistral") is False


def test_json_key_file_is_supported(tmp_path):
    source = tmp_path / "ccgateway"
    _write_key(source, "kilo", json.dumps({"api_key": "kilo-json-secret-value"}))
    vault = _vault(tmp_path)

    results = import_credentials(vault, source, provider_ids=("kilo",), apply=True)

    assert results[0].imported is True
    assert vault.get("kilo") == "kilo-json-secret-value"


def test_key_equals_line_is_parsed(tmp_path):
    source = tmp_path / "ccgateway"
    _write_key(source, "literouter", "LITEROUTER_API_KEY=lit-value-123456\n")
    vault = _vault(tmp_path)

    import_credentials(vault, source, provider_ids=("literouter",), apply=True)

    assert vault.get("literouter") == "lit-value-123456"


def test_nvidia_alias_uses_nvidia_key_file(tmp_path):
    assert key_file_for("nvidia_nim", tmp_path).name == "nvidia.key"
