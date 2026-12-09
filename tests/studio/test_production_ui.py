"""A real browser run over the deterministic fixture production."""

from __future__ import annotations

import socket
import threading
import time

import httpx
import pytest
import uvicorn
from providers.entry import build_app
from studio.service import StudioService


def _free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def _serve(app, port: int) -> tuple[uvicorn.Server, threading.Thread]:
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        try:
            if httpx.get(f"http://127.0.0.1:{port}/api/studio/projects", timeout=1).is_success:
                return server, thread
        except httpx.HTTPError:
            time.sleep(0.05)
    raise AssertionError("local Studio server did not start")


def test_browser_production_shows_provenance_and_reloads_it(tmp_path, monkeypatch):
    sync_api = pytest.importorskip("playwright.sync_api")
    monkeypatch.setenv("FACELESS_FIXTURE_CREW", "1")
    monkeypatch.setenv("FACELESS_STUB_CODE_FILM", "1")
    monkeypatch.setenv("FACELESS_OPEN_GENERATIVE_MCP", "http://127.0.0.1:1/mcp")
    monkeypatch.delenv("FACELESS_FIXTURE_FAIL", raising=False)
    studio = StudioService(
        tmp_path / "state.db", media_dir=tmp_path / "media", render_dir=tmp_path / "renders",
    )
    app = build_app(db_path=tmp_path / "providers.db", studio_service=studio)
    port = _free_port()
    server, thread = _serve(app, port)
    try:
        with sync_api.sync_playwright() as playwright:
            try:
                browser = playwright.chromium.launch()
            except Exception as error:  # noqa: BLE001 - optional local browser
                pytest.skip(f"Playwright Chromium is unavailable: {error}")
            page = browser.new_page(base_url=f"http://127.0.0.1:{port}")
            page.goto("/studio/", wait_until="networkidle")
            page.click("#btnNew")
            page.fill("#newTitle", "Browser fixture advert")
            page.select_option("#newCanvas", "1280x720")
            page.select_option("#newFps", "24")
            page.click("#btnCreateProject")
            page.wait_for_function(
                "document.querySelector('#projectTitle')?.textContent?.includes('Browser fixture')"
            )
            page.click("#tab-btn-draft")
            page.fill(
                "#productionBrief",
                "A quiet paper advert for a local studio, with a lighthouse and a clean end card.",
            )
            page.select_option("#produceVisualStyle", "auto")
            page.uncheck("#produceNarration")
            page.click("#produceFilm")
            page.wait_for_selector("#productionProvenance:not([hidden])", timeout=60_000)
            page.wait_for_function(
                "document.querySelector('#productionStatus')?.textContent?.startsWith('Video ready')",
                timeout=90_000,
            )
            first = page.text_content("#productionProvenance")
            assert "Code film" in first and "seed 2026" in first
            assert page.locator("#productionCrew li").count() == 5
            assert "Writer" in page.locator("#productionCrew").inner_text()
            page.wait_for_function(
                "document.querySelector('#productionPreview').readyState >= 1"
            )
            page.reload(wait_until="networkidle")
            page.click("#tab-btn-draft")
            page.wait_for_selector("#productionProvenance:not([hidden])", timeout=20_000)
            page.wait_for_function(
                "document.querySelector('#productionStatus')?.textContent?.startsWith('Video ready')",
                timeout=20_000,
            )
            assert "Code film" in page.text_content("#productionProvenance")
            assert page.locator("#productionCrew li").count() == 5
            browser.close()
    finally:
        server.should_exit = True
        thread.join(timeout=5)
