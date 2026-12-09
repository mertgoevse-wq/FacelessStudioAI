"""A small, local Google Flow browser that Studio agents can drive.

Google Flow has no documented agent API. This module therefore keeps a real
Chromium session behind a loopback-only REST surface: the Studio shows the
page as a screenshot, forwards pointer and keyboard input, and imports a
finished download through the normal media pipeline. The browser uses a
persistent profile so a user can sign in once; no credential is read, copied
or stored by Studio.

The allowlist keeps the embedded browser on Google Flow and the Google
sign-in pages. It is not a general-purpose web proxy.
"""

from __future__ import annotations

import queue
import threading
import time
from concurrent.futures import Future
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from app_paths import data_root
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import Response
from integrations.local_request import local_origin
from pydantic import BaseModel, Field
from studio.service import StudioConflict, StudioService

FLOW_URL = "https://labs.google/fx/tools/flow"
ALLOWED_HOSTS = {
    "labs.google",
    "flow.google.com",
    "accounts.google.com",
    "myaccount.google.com",
}
DOWNLOAD_SUFFIXES = {".mp4", ".webm", ".mov", ".m4v"}
MAX_IMPORT_BYTES = 2 * 1024 * 1024 * 1024
VIEWPORT = {"width": 1280, "height": 800}


def _allowed(url: str) -> bool:
    try:
        host = (urlsplit(url).hostname or "").lower()
    except ValueError:
        return False
    return host in ALLOWED_HOSTS or host.endswith(".google.com")


def _browser_available() -> bool:
    try:
        import playwright  # noqa: F401
    except Exception:  # noqa: BLE001 - optional feature
        return False
    return True


class FlowBrowser:
    """One persistent Chromium session with a serialized command queue."""

    def __init__(self, studio: StudioService) -> None:
        self.studio = studio
        self.profile_dir = data_root() / "flow-profile"
        self.download_dir = data_root() / "flow-downloads"
        self.download_dir.mkdir(parents=True, exist_ok=True)
        self._queue: queue.Queue[tuple[str, dict[str, Any], Future[Any]]] = queue.Queue()
        self._thread: threading.Thread | None = None
        self._lock = threading.Lock()
        self._state: dict[str, Any] = {
            "running": False,
            "headless": True,
            "url": "",
            "title": "",
            "error": "",
            "started_at": None,
            "downloads": [],
        }
        self._imported: set[str] = set()

    # -- public surface ---------------------------------------------------

    def status(self) -> dict[str, Any]:
        with self._lock:
            state = dict(self._state)
            state["downloads"] = list(self._state.get("downloads") or [])
        state.update({
            "id": "google-flow",
            "label": "Google Flow browser",
            "available": _browser_available(),
            "reason": "" if _browser_available() else "Playwright is not installed.",
            "profile": str(self.profile_dir),
            "download_dir": str(self.download_dir),
            "allowlist": sorted(ALLOWED_HOSTS),
            "note": (
                "Google Flow has no agent API. This browser uses your signed-in "
                "Flow session and may consume Flow credits."
            ),
        })
        return state

    def start(self, *, headless: bool = True, url: str = FLOW_URL) -> dict[str, Any]:
        if not _browser_available():
            raise StudioConflict("Playwright is not installed.")
        target = url or FLOW_URL
        if not _allowed(target):
            raise StudioConflict("The Flow browser only opens Google Flow and Google sign-in.")
        with self._lock:
            running = bool(self._state["running"])
        if running:
            return self.goto(target)
        self._ensure_thread()
        return self._call("start", headless=bool(headless), url=target)

    def close(self) -> dict[str, Any]:
        with self._lock:
            running = bool(self._state["running"])
        if not running:
            return self.status()
        return self._call("close")

    def goto(self, url: str) -> dict[str, Any]:
        if not _allowed(url):
            raise StudioConflict("The Flow browser only opens Google Flow and Google sign-in.")
        return self._call("goto", url=url)

    def click(self, x: int, y: int) -> dict[str, Any]:
        return self._call("click", x=int(x), y=int(y))

    def type_text(self, text: str) -> dict[str, Any]:
        if len(text) > 6000:
            raise StudioConflict("The Flow prompt is limited to 6000 characters.")
        return self._call("type", text=text)

    def press(self, key: str) -> dict[str, Any]:
        return self._call("key", key=key)

    def scroll(self, dy: int) -> dict[str, Any]:
        return self._call("scroll", dy=int(dy))

    def screenshot(self) -> bytes:
        return self._call("screenshot")

    def import_latest(self) -> dict[str, Any]:
        """Import the newest finished Flow download into the Studio media bin."""
        files = [
            path for path in self.download_dir.iterdir()
            if path.is_file() and path.suffix.lower() in DOWNLOAD_SUFFIXES
        ]
        if not files:
            raise StudioConflict(
                "No Flow download yet. Generate a clip in the browser, then download it there."
            )
        newest = max(files, key=lambda item: item.stat().st_mtime)
        if newest.stat().st_size > MAX_IMPORT_BYTES:
            raise StudioConflict("The newest Flow download is larger than 2 GB.")
        asset = self.studio.import_asset(newest, newest.name)
        with self._lock:
            self._imported.add(asset["asset_id"])
        return {"asset": asset, "source": newest.name}

    # -- worker ------------------------------------------------------------

    def _ensure_thread(self) -> None:
        with self._lock:
            if self._thread and self._thread.is_alive():
                return
            self._thread = threading.Thread(target=self._run, daemon=True, name="flow-browser")
            self._thread.start()

    def _call(self, action: str, **kwargs: Any) -> Any:
        self._ensure_thread()
        future: Future[Any] = Future()
        self._queue.put((action, kwargs, future))
        try:
            return future.result(timeout=90)
        except TimeoutError as error:
            raise StudioConflict("The Flow browser did not answer within 90 seconds.") from error

    def _set(self, **changes: Any) -> None:
        with self._lock:
            self._state.update(changes)

    def _download(self, download: Any) -> None:
        name = Path(download.suggested_filename or "flow.mp4").name
        if Path(name).suffix.lower() not in DOWNLOAD_SUFFIXES:
            name = f"{name}.mp4"
        target = self.download_dir / f"{int(time.time())}-{name}"
        try:
            download.save_as(target)
            entry = {
                "name": target.name,
                "bytes": target.stat().st_size,
                "created_at": target.stat().st_mtime,
            }
            with self._lock:
                self._state["downloads"] = [entry, *self._state.get("downloads", [])][:20]
        except Exception as error:  # noqa: BLE001 - report, never hide
            self._set(error=f"Download failed ({type(error).__name__}).")

    def _run(self) -> None:
        from playwright.sync_api import Error as PlaywrightError
        from playwright.sync_api import sync_playwright

        context = None
        try:
            with sync_playwright() as playwright:
                while True:
                    action, kwargs, future = self._queue.get()
                    try:
                        if action == "close":
                            if context is not None:
                                context.close()
                                context = None
                            self._set(running=False, url="", title="")
                            future.set_result(self.status())
                            return
                        if action == "start":
                            if context is not None:
                                context.close()
                            self.profile_dir.mkdir(parents=True, exist_ok=True)
                            headless = bool(kwargs.get("headless", True))
                            try:
                                context = playwright.chromium.launch_persistent_context(
                                    str(self.profile_dir),
                                    headless=headless,
                                    viewport=VIEWPORT,
                                    accept_downloads=True,
                                    args=["--disable-blink-features=AutomationControlled"],
                                )
                            except PlaywrightError:
                                context = playwright.chromium.launch_persistent_context(
                                    str(self.profile_dir),
                                    headless=headless,
                                    viewport=VIEWPORT,
                                    accept_downloads=True,
                                )
                            context.on("page", lambda new_page: new_page.on("download", self._download))
                            page = context.pages[-1] if context.pages else context.new_page()
                            page.on("download", self._download)
                            page.goto(
                                kwargs.get("url") or FLOW_URL,
                                wait_until="domcontentloaded", timeout=45000,
                            )
                            self._set(
                                running=True, headless=headless, error="",
                                started_at=time.time(), url=page.url, title=page.title(),
                            )
                            future.set_result(self.status())
                            continue
                        if context is None:
                            raise StudioConflict("Start the Flow browser first.")
                        page = context.pages[-1] if context.pages else context.new_page()
                        if action == "goto":
                            page.goto(kwargs["url"], wait_until="domcontentloaded", timeout=45000)
                        elif action == "click":
                            page.mouse.click(kwargs["x"], kwargs["y"])
                            page.wait_for_timeout(350)
                        elif action == "type":
                            page.keyboard.type(kwargs["text"], delay=15)
                        elif action == "key":
                            page.keyboard.press(kwargs["key"])
                            page.wait_for_timeout(150)
                        elif action == "scroll":
                            page.mouse.wheel(0, kwargs["dy"])
                            page.wait_for_timeout(250)
                        elif action == "screenshot":
                            future.set_result(page.screenshot(type="png"))
                            continue
                        else:
                            raise StudioConflict("Unknown Flow browser action.")
                        self._set(url=page.url, title=page.title(), error="")
                        future.set_result(self.status())
                    except Exception as error:  # noqa: BLE001 - returned to the caller
                        detail = str(error) if isinstance(error, StudioConflict) else (
                            f"{type(error).__name__}: {str(error)[:240]}"
                        )
                        self._set(error=detail)
                        future.set_exception(StudioConflict(detail))
        except Exception as error:  # noqa: BLE001 - browser start failure
            self._set(
                running=False,
                error=f"{type(error).__name__}: {str(error)[:240]}",
            )
            while True:
                try:
                    _action, _kwargs, future = self._queue.get_nowait()
                except queue.Empty:
                    break
                if not future.done():
                    future.set_exception(StudioConflict(self._state["error"]))


class FlowSessionRequest(BaseModel):
    headless: bool = True
    url: str = Field(default=FLOW_URL, max_length=500)


class FlowGotoRequest(BaseModel):
    url: str = Field(min_length=8, max_length=500)


class FlowClickRequest(BaseModel):
    x: int = Field(ge=0, le=5000)
    y: int = Field(ge=0, le=5000)


class FlowTypeRequest(BaseModel):
    text: str = Field(min_length=1, max_length=6000)


class FlowKeyRequest(BaseModel):
    key: str = Field(min_length=1, max_length=40)


class FlowScrollRequest(BaseModel):
    dy: int = Field(ge=-5000, le=5000)


def register_flow_routes(app: FastAPI, flow: FlowBrowser) -> None:
    @app.get("/api/studio/google-flow/browser/status")
    def browser_status(request: Request) -> dict[str, Any]:
        local_origin(request)
        return {"browser": flow.status()}

    @app.post("/api/studio/google-flow/browser/start")
    def browser_start(body: FlowSessionRequest, request: Request) -> dict[str, Any]:
        local_origin(request, json_post=True)
        return {"browser": flow.start(headless=body.headless, url=body.url)}

    @app.post("/api/studio/google-flow/browser/close")
    def browser_close(request: Request) -> dict[str, Any]:
        local_origin(request, json_post=True)
        return {"browser": flow.close()}

    @app.post("/api/studio/google-flow/browser/goto")
    def browser_goto(body: FlowGotoRequest, request: Request) -> dict[str, Any]:
        local_origin(request, json_post=True)
        return {"browser": flow.goto(body.url)}

    @app.post("/api/studio/google-flow/browser/click")
    def browser_click(body: FlowClickRequest, request: Request) -> dict[str, Any]:
        local_origin(request, json_post=True)
        return {"browser": flow.click(body.x, body.y)}

    @app.post("/api/studio/google-flow/browser/type")
    def browser_type(body: FlowTypeRequest, request: Request) -> dict[str, Any]:
        local_origin(request, json_post=True)
        return {"browser": flow.type_text(body.text)}

    @app.post("/api/studio/google-flow/browser/key")
    def browser_key(body: FlowKeyRequest, request: Request) -> dict[str, Any]:
        local_origin(request, json_post=True)
        return {"browser": flow.press(body.key)}

    @app.post("/api/studio/google-flow/browser/scroll")
    def browser_scroll(body: FlowScrollRequest, request: Request) -> dict[str, Any]:
        local_origin(request, json_post=True)
        return {"browser": flow.scroll(body.dy)}

    @app.get("/api/studio/google-flow/browser/screenshot")
    def browser_screenshot(request: Request) -> Response:
        local_origin(request)
        try:
            image = flow.screenshot()
        except StudioConflict as error:
            raise HTTPException(409, str(error)) from error
        return Response(content=image, media_type="image/png", headers={"Cache-Control": "no-store"})

    @app.post("/api/studio/google-flow/browser/import")
    def browser_import(request: Request) -> dict[str, Any]:
        local_origin(request, json_post=True)
        return flow.import_latest()
