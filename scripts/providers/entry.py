"""Server-Einstiegspunkt des Provider-Hubs.

Baut die App aus echten Komponenten (SQLite, DPAPI-Vault) und liefert die
Provider-Einstellungsseite unter ``/providers/`` aus. Für Tests lassen sich
Datenbankpfad und Protector injizieren.
"""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from providers.api import create_app
from providers.credentials import CredentialVault, DpapiProtector, SecretProtector
from providers.service import ProviderService
from providers.store import SQLiteStore

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "studio.db"
WEB_DIR = PROJECT_ROOT / "web"
DEFAULT_PORT = 8080


def resolve_port() -> int:
    """Port aus ``STUDIO_PORT``, sonst der Standard des Start-Skripts."""
    return int(os.environ.get("STUDIO_PORT", str(DEFAULT_PORT)))


def build_app(
    *,
    db_path: str | Path | None = None,
    protector: SecretProtector | None = None,
) -> FastAPI:
    store = SQLiteStore(Path(db_path) if db_path else DEFAULT_DB_PATH)
    vault = CredentialVault(store, protector=protector or DpapiProtector())
    service = ProviderService(store=store, vault=vault)

    app = create_app(service)
    app.state.provider_service = service
    app.mount(
        "/providers",
        StaticFiles(directory=WEB_DIR / "providers", html=True),
        name="providers",
    )
    app.mount(
        "/studio",
        StaticFiles(directory=WEB_DIR / "studio", html=True),
        name="studio",
    )

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/")
    def root() -> RedirectResponse:
        return RedirectResponse("/providers/")

    return app


def main() -> None:  # pragma: no cover - Startpunkt des Servers
    import uvicorn

    uvicorn.run(build_app(), host="127.0.0.1", port=resolve_port())


if __name__ == "__main__":  # pragma: no cover
    main()
