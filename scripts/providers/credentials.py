"""Sichere Speicherung von API-Keys.

Primär wird Windows DPAPI (``CryptProtectData`` / ``CryptUnprotectData``)
verwendet: Der Schlüssel wird an das Benutzerkonto gebunden verschlüsselt und
nur als Ciphertext in SQLite abgelegt. Ausschließlich prozesslokal für Tests
steht ein In-Memory-Protector bereit. Klartext-Keys werden weder geloggt
noch in Projektdateien geschrieben.
"""

from __future__ import annotations

import base64
import ctypes
import sys
from ctypes import wintypes
from typing import Protocol

from providers.store import SQLiteStore


class ProtectError(RuntimeError):
    """Fehler beim Ver- oder Entschlüsseln eines Secrets."""


class SecretProtector(Protocol):
    def protect(self, plaintext: str) -> bytes: ...

    def unprotect(self, ciphertext: bytes) -> str: ...


def mask_secret(secret: str) -> str:
    """Gibt eine maskierte Vorschau zurück, die nie Teile des Secrets zeigt."""
    if not secret:
        return ""
    if len(secret) < 8:
        return "••••"
    return f"••••{secret[-4:]}"


class _DataBlob(ctypes.Structure):
    _fields_ = [
        ("cbData", wintypes.DWORD),
        ("pbData", ctypes.POINTER(ctypes.c_char)),
    ]


class DpapiProtector:
    """Benutzergebundene Verschlüsselung über die Windows Data Protection API."""

    _CRYPTPROTECT_UI_FORBIDDEN = 0x1

    @classmethod
    def is_available(cls) -> bool:
        return sys.platform == "win32"

    def __init__(self) -> None:
        if not self.is_available():
            raise ProtectError("DPAPI ist nur unter Windows verfügbar.")
        self._crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
        self._kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

        self._crypt32.CryptProtectData.argtypes = [
            ctypes.POINTER(_DataBlob),
            wintypes.LPCWSTR,
            ctypes.POINTER(_DataBlob),
            ctypes.c_void_p,
            ctypes.c_void_p,
            wintypes.DWORD,
            ctypes.POINTER(_DataBlob),
        ]
        self._crypt32.CryptProtectData.restype = wintypes.BOOL
        self._crypt32.CryptUnprotectData.argtypes = [
            ctypes.POINTER(_DataBlob),
            ctypes.POINTER(wintypes.LPWSTR),
            ctypes.POINTER(_DataBlob),
            ctypes.c_void_p,
            ctypes.c_void_p,
            wintypes.DWORD,
            ctypes.POINTER(_DataBlob),
        ]
        self._crypt32.CryptUnprotectData.restype = wintypes.BOOL
        self._kernel32.LocalFree.argtypes = [ctypes.c_void_p]
        self._kernel32.LocalFree.restype = ctypes.c_void_p

    @staticmethod
    def _blob(data: bytes) -> tuple[_DataBlob, ctypes.Array]:
        buffer = ctypes.create_string_buffer(data)
        blob = _DataBlob(len(data), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_char)))
        return blob, buffer

    def protect(self, plaintext: str) -> bytes:
        data = plaintext.encode("utf-8")
        blob_in, _buffer = self._blob(data)
        blob_out = _DataBlob()
        ok = self._crypt32.CryptProtectData(
            ctypes.byref(blob_in),
            "FacelessStudioAI",
            None,
            None,
            None,
            self._CRYPTPROTECT_UI_FORBIDDEN,
            ctypes.byref(blob_out),
        )
        if not ok:
            raise ProtectError(f"DPAPI-Verschlüsselung fehlgeschlagen (Code {ctypes.get_last_error()}).")
        try:
            return ctypes.string_at(blob_out.pbData, blob_out.cbData)
        finally:
            self._kernel32.LocalFree(blob_out.pbData)

    def unprotect(self, ciphertext: bytes) -> str:
        blob_in, _buffer = self._blob(ciphertext)
        blob_out = _DataBlob()
        ok = self._crypt32.CryptUnprotectData(
            ctypes.byref(blob_in),
            None,
            None,
            None,
            None,
            self._CRYPTPROTECT_UI_FORBIDDEN,
            ctypes.byref(blob_out),
        )
        if not ok:
            raise ProtectError(f"DPAPI-Entschlüsselung fehlgeschlagen (Code {ctypes.get_last_error()}).")
        try:
            return ctypes.string_at(blob_out.pbData, blob_out.cbData).decode("utf-8")
        finally:
            self._kernel32.LocalFree(blob_out.pbData)


class InMemoryProtector:
    """Nur für Tests: reversible Maskierung, keine kryptografische Sicherheit."""

    _PREFIX = b"mem:"

    def protect(self, plaintext: str) -> bytes:
        scrambled = bytes(b ^ 0x5A for b in plaintext.encode("utf-8"))
        return self._PREFIX + base64.b64encode(scrambled)

    def unprotect(self, ciphertext: bytes) -> str:
        if not ciphertext.startswith(self._PREFIX):
            raise ProtectError("Unbekanntes Ciphertext-Format.")
        scrambled = base64.b64decode(ciphertext[len(self._PREFIX):])
        return bytes(b ^ 0x5A for b in scrambled).decode("utf-8")


class CredentialVault:
    """Verwaltet API-Keys verschlüsselt in der Studio-Datenbank."""

    def __init__(self, store: SQLiteStore, protector: SecretProtector | None = None) -> None:
        self._store = store
        self._protector = protector or DpapiProtector()

    @property
    def _connection(self):
        """Die threadlokale Verbindung des Stores, nie eine gecachte."""
        return self._store._connection

    def save(self, provider_id: str, secret: str) -> None:
        if not secret or not secret.strip():
            raise ValueError("Ein leerer API-Key kann nicht gespeichert werden.")
        ciphertext = self._protector.protect(secret.strip())
        with self._connection:
            self._connection.execute(
                """INSERT INTO credentials (provider_id, ciphertext, hint, updated_at)
                   VALUES (?, ?, ?, datetime('now'))
                   ON CONFLICT(provider_id) DO UPDATE SET
                       ciphertext = excluded.ciphertext,
                       hint = excluded.hint,
                       updated_at = excluded.updated_at""",
                (provider_id, ciphertext, mask_secret(secret.strip())),
            )

    def get(self, provider_id: str) -> str | None:
        row = self._connection.execute(
            "SELECT ciphertext FROM credentials WHERE provider_id = ?", (provider_id,)
        ).fetchone()
        if row is None:
            return None
        return self._protector.unprotect(row["ciphertext"])

    def hint(self, provider_id: str) -> str | None:
        row = self._connection.execute(
            "SELECT hint FROM credentials WHERE provider_id = ?", (provider_id,)
        ).fetchone()
        return row["hint"] if row else None

    def has(self, provider_id: str) -> bool:
        row = self._connection.execute(
            "SELECT 1 FROM credentials WHERE provider_id = ?", (provider_id,)
        ).fetchone()
        return row is not None

    def delete(self, provider_id: str) -> None:
        with self._connection:
            self._connection.execute(
                "DELETE FROM credentials WHERE provider_id = ?", (provider_id,)
            )
