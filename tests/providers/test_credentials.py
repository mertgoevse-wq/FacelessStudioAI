"""Tests für sichere Credential-Speicherung (DPAPI + Vault)."""

from __future__ import annotations

import sqlite3

import pytest
from providers.credentials import (
    CredentialVault,
    DpapiProtector,
    InMemoryProtector,
    ProtectError,
    mask_secret,
)
from providers.store import SQLiteStore


def test_mask_secret_shows_only_last_four_characters():
    masked = mask_secret("nvapi-abcdefgh1234")
    assert masked.endswith("1234")
    assert "abcdefgh" not in masked
    assert masked.count("•") >= 4


def test_mask_secret_handles_short_values():
    assert mask_secret("abcd") == "••••"
    assert mask_secret("") == ""


@pytest.mark.skipif(DpapiProtector.is_available() is False, reason="DPAPI nur unter Windows verfügbar")
def test_dpapi_roundtrip_returns_original_secret():
    protector = DpapiProtector()
    secret = "nvapi-test-1234567890"

    ciphertext = protector.protect(secret)

    assert ciphertext != secret.encode("utf-8")
    assert protector.unprotect(ciphertext) == secret


@pytest.mark.skipif(DpapiProtector.is_available() is False, reason="DPAPI nur unter Windows verfügbar")
def test_dpapi_rejects_tampered_ciphertext():
    protector = DpapiProtector()
    ciphertext = bytearray(protector.protect("nvapi-secret"))

    ciphertext[-1] ^= 0xFF

    with pytest.raises((ProtectError, OSError)):
        protector.unprotect(bytes(ciphertext))


def test_vault_stores_encrypted_secret_and_returns_plaintext(tmp_path):
    store = SQLiteStore(tmp_path / "studio.db")
    vault = CredentialVault(store, protector=InMemoryProtector())
    store.upsert_provider(
        provider_id="p-nvidia",
        preset_id="nvidia_nim",
        display_name="NVIDIA NIM",
        protocol="openai",
        base_url="https://integrate.api.nvidia.com/v1",
        auth_style="bearer",
        extra={},
    )

    vault.save("p-nvidia", "nvapi-super-secret-9999")

    assert vault.get("p-nvidia") == "nvapi-super-secret-9999"
    assert vault.hint("p-nvidia") == mask_secret("nvapi-super-secret-9999")
    assert vault.has("p-nvidia") is True

    raw = (tmp_path / "studio.db").read_bytes()
    assert b"nvapi-super-secret-9999" not in raw


def test_vault_get_returns_none_for_unknown_provider(tmp_path):
    store = SQLiteStore(tmp_path / "studio.db")
    vault = CredentialVault(store, protector=InMemoryProtector())

    assert vault.get("does-not-exist") is None
    assert vault.has("does-not-exist") is False


def test_vault_delete_removes_credential(tmp_path):
    store = SQLiteStore(tmp_path / "studio.db")
    vault = CredentialVault(store, protector=InMemoryProtector())
    store.upsert_provider(
        provider_id="p-1",
        preset_id="groq",
        display_name="Groq",
        protocol="openai",
        base_url="https://api.groq.com/openai/v1",
        auth_style="bearer",
        extra={},
    )
    vault.save("p-1", "gsk-secret")

    vault.delete("p-1")

    assert vault.get("p-1") is None
    with sqlite3.connect(tmp_path / "studio.db") as conn:
        count = conn.execute("SELECT COUNT(*) FROM credentials").fetchone()[0]
    assert count == 0


def test_vault_update_replaces_secret(tmp_path):
    store = SQLiteStore(tmp_path / "studio.db")
    vault = CredentialVault(store, protector=InMemoryProtector())
    store.upsert_provider(
        provider_id="p-1",
        preset_id="groq",
        display_name="Groq",
        protocol="openai",
        base_url="https://api.groq.com/openai/v1",
        auth_style="bearer",
        extra={},
    )

    vault.save("p-1", "old-key")
    vault.save("p-1", "new-key")

    assert vault.get("p-1") == "new-key"
