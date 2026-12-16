"""Server-Einstiegspunkt des Provider-Hubs.

Baut die App aus echten Komponenten (SQLite, DPAPI-Vault) und liefert die
Provider-Einstellungsseite unter ``/providers/`` aus. Für Tests lassen sich
Datenbankpfad und Protector injizieren.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from app_paths import data_root, resource_root
from fastapi import FastAPI
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from gym.champion import DEFAULT_CHAMPION, load_champion
from integrations.api import register_upstream_routes
from integrations.chatgpt_account import ChatGPTAccounts, register_chatgpt_routes
from integrations.codex_app_server import register_codex_routes
from integrations.reference_studio import ReferenceStudio, register_reference_routes
from storage.manager import StorageManager
from studio.agent_session import register_agent_routes
from studio.api import register_studio_routes
from studio.comfy import ComfyService, register_comfy_routes
from studio.comfy_video import ComfyVideoService, register_film_routes
from studio.control import register_control_routes
from studio.flow_browser import FlowBrowser, register_flow_routes
from studio.higgsfield import register_higgsfield_routes
from studio.open_generative import register_open_generative_routes
from studio.openwhispr import register_dictation_routes
from studio.production_drafts import ProductionDrafts, register_draft_routes
from studio.production_run import ProductionRuns, register_production_routes
from studio.service import StudioService
from version import CODENAME, VERSION

from providers.api import create_app
from providers.credentials import CredentialVault, DpapiProtector, SecretProtector
from providers.runtime import ProviderRuntime
from providers.service import ProviderService
from providers.store import SQLiteStore

PROJECT_ROOT = resource_root()
DEFAULT_DB_PATH = data_root() / "studio.db"
WEB_DIR = PROJECT_ROOT / "web"
EFFECTS_DIR = PROJECT_ROOT / "artifacts" / "effects"
TEMPLATES_DIR = PROJECT_ROOT / "artifacts" / "templates"
REA_DIR = PROJECT_ROOT / "artifacts" / "rea"
PRODUCTIONS_DIR = PROJECT_ROOT / "artifacts" / "productions"
DEFAULT_PORT = 8080


def resolve_port() -> int:
    """Port aus ``STUDIO_PORT``, sonst der Standard des Start-Skripts."""
    return int(os.environ.get("STUDIO_PORT", str(DEFAULT_PORT)))


def build_app(
    *,
    db_path: str | Path | None = None,
    protector: SecretProtector | None = None,
    studio_service: StudioService | None = None,
) -> FastAPI:
    store = SQLiteStore(Path(db_path) if db_path else DEFAULT_DB_PATH)
    secret_protector = protector or DpapiProtector()
    vault = CredentialVault(store, protector=secret_protector)
    service = ProviderService(store=store, vault=vault)

    champion_path = PROJECT_ROOT / "training" / "models"
    champion_error: str | None = None
    try:
        champion = load_champion(champion_path)
    except (OSError, ValueError) as exc:
        # Eine kaputte Champion-Datei darf den Start nicht verhindern.
        champion = dict(DEFAULT_CHAMPION)
        champion_error = f"Champion-Konfiguration unlesbar: {type(exc).__name__}"
    runtime = ProviderRuntime(service, champion)

    app = create_app(service, runtime=runtime)

    @app.middleware("http")
    async def no_store_api(request, call_next):
        """Polled API state must never be served from the browser cache."""
        response = await call_next(request)
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    app.state.provider_service = service
    app.state.provider_runtime = runtime
    app.state.champion_error = champion_error
    storage = StorageManager()
    studio = studio_service or StudioService(storage=storage)
    app.state.storage_manager = storage
    app.state.studio_service = studio
    register_studio_routes(app, studio, service, runtime)
    comfy = ComfyService(studio)
    video = ComfyVideoService(studio, comfy)
    drafts = ProductionDrafts(studio, runtime, comfy=comfy, video=video)
    accounts = ChatGPTAccounts(store.db_path.with_suffix(".chatgpt.db"), secret_protector)
    runs = ProductionRuns(drafts, accounts, video)
    register_control_routes(app, studio, drafts, runs, comfy)
    register_draft_routes(app, drafts)
    register_comfy_routes(app, comfy)
    register_film_routes(app, video)
    register_dictation_routes(app)
    flow = FlowBrowser(studio)
    register_flow_routes(app, flow)
    register_agent_routes(app, flow)
    register_higgsfield_routes(
        app, studio=studio, flow=flow, provider_service=service,
    )
    register_open_generative_routes(app)
    register_production_routes(app, runs)
    register_upstream_routes(app, REA_DIR)
    register_reference_routes(app, ReferenceStudio(studio))
    register_codex_routes(app, data_root())
    register_chatgpt_routes(app, accounts)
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
    app.mount(
        "/effects",
        StaticFiles(directory=WEB_DIR / "effects", html=True),
        name="effects",
    )
    app.mount(
        "/templates",
        StaticFiles(directory=WEB_DIR / "templates", html=True),
        name="templates",
    )
    app.mount(
        "/rea",
        StaticFiles(directory=WEB_DIR / "rea", html=True),
        name="rea",
    )
    if EFFECTS_DIR.exists():
        app.mount("/effects-media", StaticFiles(directory=EFFECTS_DIR), name="effects-media")
    if TEMPLATES_DIR.exists():
        app.mount("/templates-media", StaticFiles(directory=TEMPLATES_DIR), name="templates-media")
    if REA_DIR.exists():
        app.mount("/rea-media", StaticFiles(directory=REA_DIR), name="rea-media")
    if PRODUCTIONS_DIR.exists():
        app.mount("/production-media", StaticFiles(directory=PRODUCTIONS_DIR), name="production-media")
    studio.render_dir.mkdir(parents=True, exist_ok=True)
    app.mount(
        "/studio-media",
        StaticFiles(directory=studio.render_dir),
        name="studio-media",
    )
    app.mount(
        "/studio-assets",
        StaticFiles(directory=studio.media_dir),
        name="studio-assets",
    )

    @app.get("/api/health")
    def health() -> dict[str, object]:
        return {
            "status": "ok",
            "version": VERSION,
            "codename": CODENAME,
            "renderer": "ffmpeg-timeline",
            "media": True,
        }

    @app.get("/api/effects")
    def effects_manifest():
        manifest = EFFECTS_DIR / "effects.json"
        if not manifest.exists():
            return {"count": 0, "effects": []}
        return JSONResponse(json.loads(manifest.read_text(encoding="utf-8")))

    @app.get("/api/templates")
    def templates_manifest():
        manifest = TEMPLATES_DIR / "templates.json"
        if not manifest.exists():
            return {"count": 0, "templates": []}
        data = json.loads(manifest.read_text(encoding="utf-8"))
        prompts_path = TEMPLATES_DIR / "prompts.json"
        if prompts_path.exists():
            prompts = json.loads(prompts_path.read_text(encoding="utf-8"))
            by_template = {
                item.get("template_id"): item
                for item in prompts.get("templates", [])
                if item.get("template_id")
            }
            for template in data.get("templates", []):
                prompt = by_template.get(template.get("template_id"))
                if prompt:
                    template["prompt_template"] = prompt
        return JSONResponse(data)

    @app.get("/api/rea")
    def rea_manifest():
        manifest = REA_DIR / "analysis.json"
        if not manifest.exists():
            return {"count": 0, "analyses": []}
        return JSONResponse(json.loads(manifest.read_text(encoding="utf-8")))

    @app.get("/api/rea/{video_id}")
    def rea_analysis(video_id: str):
        folder = REA_DIR / video_id
        if not folder.is_dir() or "/" in video_id or "\\" in video_id or video_id.startswith("."):
            return JSONResponse({"error": "not found"}, status_code=404)
        analysis = folder / "analysis.json"
        video_md = folder / "VIDEO.md"
        if not analysis.exists():
            return JSONResponse({"error": "not found"}, status_code=404)
        return JSONResponse(
            {
                "analysis": json.loads(analysis.read_text(encoding="utf-8")),
                "video_md": video_md.read_text(encoding="utf-8") if video_md.exists() else "",
            }
        )

    @app.get("/")
    def root() -> RedirectResponse:
        return RedirectResponse("/providers/")

    return app


def main() -> None:  # pragma: no cover - Startpunkt des Servers
    import uvicorn

    uvicorn.run(build_app(), host="127.0.0.1", port=resolve_port(), access_log=False)


if __name__ == "__main__":  # pragma: no cover
    main()
