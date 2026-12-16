"""A small, local Google Flow browser that Studio agents can drive visibly.

Google Flow has no documented agent API. This module therefore keeps a real
Chromium session behind a loopback-only REST surface: the Studio shows the
page as a screenshot, forwards pointer and keyboard input, and imports a
finished download through the normal media pipeline. The browser uses a
persistent profile so a user can sign in once; no credential is read, copied
or stored by Studio.

Visible runs inject a page overlay (cursor ring, click ripple, target box and
caption) so the recording and the Studio mirror show what the agent does.
Every action is written to an :class:`AgentSession` with before/after shots.
The allowlist keeps the embedded browser on Google Flow and the Google
sign-in pages. It is not a general-purpose web proxy.
"""

from __future__ import annotations

import ctypes
import queue
import shutil
import subprocess
import sys
import threading
import time
from concurrent.futures import Future
from pathlib import Path
from typing import Any, Literal
from urllib.parse import urlsplit

from app_paths import data_root
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import Response
from integrations.local_request import local_origin
from pydantic import BaseModel, Field
from studio.agent_session import AgentBusy, AgentSession, AgentStop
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
# Fixed fallback for the 1280x800 Flow editor. The visible page is the source
# of truth; if Flow moves the menu the human can click it instead.
DOWNLOAD_MENU = (920, 35)
DOWNLOAD_720P = (944, 132)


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


def _overlay_label(actor: str) -> str:
    return "Flow agent" if actor == "agent" else "You"


# The overlay is built with CSSOM property assignments, not inline style
# attributes, so a strict page CSP does not remove the cursor. It survives
# navigation because the worker installs it after every page load.
OVERLAY_JS = r"""
(() => {
  if (window.__fsOverlay) return;
  const root = document.createElement('div');
  root.id = '__fs_overlay';
  root.style.cssText = 'position:fixed;left:0;top:0;width:0;height:0;pointer-events:none;z-index:2147483647;';
  const make = (css) => {
    const node = document.createElement('div');
    node.style.cssText = css;
    root.appendChild(node);
    return node;
  };
  const captionBar = make('position:fixed;left:50%;bottom:20px;transform:translateX(-50%);display:flex;align-items:center;gap:8px;max-width:70vw;padding:7px 12px;border-radius:999px;background:rgba(10,10,14,.86);color:#fff;font:600 12px system-ui,sans-serif;letter-spacing:.01em;box-shadow:0 6px 24px rgba(0,0,0,.35);opacity:0;transition:opacity .2s;');
  const captionDot = document.createElement('span');
  captionDot.style.cssText = 'width:7px;height:7px;border-radius:50%;background:#ffb84d;flex:0 0 auto;';
  const captionText = document.createElement('span');
  captionText.style.cssText = 'white-space:nowrap;overflow:hidden;text-overflow:ellipsis;';
  captionBar.appendChild(captionDot);
  captionBar.appendChild(captionText);

  const cursor = make('position:fixed;left:0;top:0;width:0;height:0;transition:transform .2s ease;z-index:2147483647;');
  const ring = document.createElement('span');
  ring.style.cssText = 'position:absolute;left:-12px;top:-12px;width:24px;height:24px;border:3px solid #ffb84d;border-radius:50%;box-shadow:0 0 0 3px rgba(255,184,77,.2),0 0 18px rgba(255,184,77,.55);background:rgba(255,184,77,.08);';
  const dot = document.createElement('span');
  dot.style.cssText = 'position:absolute;left:-3px;top:-3px;width:6px;height:6px;border-radius:50%;background:#fff;';
  const cursorLabel = document.createElement('span');
  cursorLabel.style.cssText = 'position:absolute;left:18px;top:-10px;padding:3px 7px;border-radius:5px;background:#ffb84d;color:#1b1305;font:700 10px system-ui,sans-serif;white-space:nowrap;box-shadow:0 2px 8px rgba(0,0,0,.3);';
  cursor.appendChild(ring);
  cursor.appendChild(dot);
  cursor.appendChild(cursorLabel);

  const tag = make('position:fixed;left:0;top:0;transform:translate(-50%,-100%);margin-top:-14px;padding:3px 7px;border-radius:4px;background:#111;color:#ffd28a;font:600 10px ui-monospace,monospace;border:1px solid rgba(255,184,77,.5);opacity:0;transition:opacity .2s;white-space:nowrap;');
  const keycap = make('position:fixed;left:50%;bottom:74px;transform:translateX(-50%);padding:6px 10px;border-radius:6px;background:#f4f4f6;color:#111;font:700 12px ui-monospace,monospace;border:1px solid #999;box-shadow:0 4px 0 #777;opacity:0;transition:opacity .2s;');
  const scrollTag = make('position:fixed;right:22px;top:50%;transform:translateY(-50%);padding:6px 10px;border-radius:6px;background:rgba(10,10,14,.85);color:#ffd28a;font:700 12px ui-monospace,monospace;opacity:0;transition:opacity .2s;');

  const api = {
    move(x, y, label) {
      cursor.style.transform = `translate(${x}px, ${y}px)`;
      cursorLabel.textContent = label || 'Flow agent';
      cursor.style.opacity = '1';
    },
    caption(text) {
      captionText.textContent = text || '';
      captionBar.style.opacity = text ? '1' : '0';
    },
    click(x, y, label, text) {
      api.move(x, y, label);
      api.caption(text || '');
      const ripple = document.createElement('div');
      ripple.style.cssText = 'position:fixed;left:0;top:0;width:28px;height:28px;margin:-14px 0 0 -14px;border:3px solid #ffb84d;border-radius:50%;background:rgba(255,184,77,.18);pointer-events:none;opacity:.95;transition:transform .5s ease,opacity .5s ease;';
      ripple.style.transform = `translate(${x}px, ${y}px) scale(.35)`;
      root.appendChild(ripple);
      requestAnimationFrame(() => {
        ripple.style.transform = `translate(${x}px, ${y}px) scale(2.8)`;
        ripple.style.opacity = '0';
      });
      setTimeout(() => ripple.remove(), 620);
      const el = document.elementFromPoint(x, y);
      if (el) {
        const r = el.getBoundingClientRect();
        if (r.width > 2 && r.height > 2) {
          const box = document.createElement('div');
          box.style.cssText = `position:fixed;left:${r.left}px;top:${r.top}px;width:${r.width}px;height:${r.height}px;border:2px solid #ffb84d;border-radius:4px;box-shadow:0 0 0 2px rgba(255,184,77,.15);pointer-events:none;opacity:.9;transition:opacity .45s;`;
          root.appendChild(box);
          setTimeout(() => { box.style.opacity = '0'; }, 900);
          setTimeout(() => box.remove(), 1450);
        }
      }
    },
    key(text) {
      keycap.textContent = text || 'Enter';
      keycap.style.opacity = '1';
      setTimeout(() => { keycap.style.opacity = '0'; }, 1200);
    },
    scroll(dy) {
      scrollTag.textContent = dy > 0 ? `↓ ${Math.abs(dy)}px` : `↑ ${Math.abs(dy)}px`;
      scrollTag.style.opacity = '1';
      setTimeout(() => { scrollTag.style.opacity = '0'; }, 1400);
    },
    hide() { root.style.display = 'none'; },
  };
  document.documentElement.appendChild(root);
  window.__fsOverlay = api;
})();
"""


class FlowBrowser:
    """One persistent Chromium session with a serialized command queue."""

    def __init__(self, studio: StudioService) -> None:
        self.studio = studio
        self.profile_dir = data_root() / "flow-profile"
        self.download_dir = data_root() / "flow-downloads"
        self.download_dir.mkdir(parents=True, exist_ok=True)
        self.session = AgentSession()
        self._queue: queue.Queue[tuple[str, dict[str, Any], Future[Any]]] = queue.Queue()
        self._thread: threading.Thread | None = None
        self._lock = threading.Lock()
        self._frame_lock = threading.Lock()
        self._frame: bytes | None = None
        self._frame_at = 0.0
        self._desktop_proc: subprocess.Popen[bytes] | None = None
        self._state: dict[str, Any] = {
            "running": False,
            "headless": True,
            "url": "",
            "title": "",
            "error": "",
            "started_at": None,
            "downloads": [],
            "video": "",
            "recording": False,
        }

    # -- public surface ---------------------------------------------------

    def status(self) -> dict[str, Any]:
        with self._lock:
            state = dict(self._state)
            state["downloads"] = list(self._state.get("downloads") or [])
        with self._frame_lock:
            state["frame_at"] = self._frame_at
        state.update({
            "id": "google-flow",
            "label": "Google Flow browser",
            "available": _browser_available(),
            "reason": "" if _browser_available() else "Playwright is not installed.",
            "profile": str(self.profile_dir),
            "download_dir": str(self.download_dir),
            "allowlist": sorted(ALLOWED_HOSTS),
            "viewport": dict(VIEWPORT),
            "note": (
                "Google Flow has no agent API. This browser uses your signed-in "
                "Flow session and may consume Flow credits."
            ),
            "session": self.session.summary(),
        })
        return state

    def start(
        self, *, headless: bool = True, url: str = FLOW_URL, record: bool = False,
    ) -> dict[str, Any]:
        if not _browser_available():
            raise StudioConflict("Playwright is not installed.")
        target = url or FLOW_URL
        if not _allowed(target):
            raise StudioConflict("The Flow browser only opens Google Flow and Google sign-in.")
        with self._lock:
            running = bool(self._state["running"])
        if running:
            return self.goto(target, actor="human", caption="Flow is already open")
        self._ensure_thread()
        return self._call(
            "start", headless=bool(headless), url=target, record=bool(record),
        )

    def close(self) -> dict[str, Any]:
        with self._lock:
            running = bool(self._state["running"])
        if not running:
            return self.status()
        return self._call("close")

    def goto(
        self, url: str, *, actor: str = "human", caption: str = "",
    ) -> dict[str, Any]:
        if not _allowed(url):
            raise StudioConflict("The Flow browser only opens Google Flow and Google sign-in.")
        return self._call("goto", url=url, actor=actor, caption=caption)

    def click(
        self, x: int, y: int, *, actor: str = "human", caption: str = "",
        intent: str = "",
    ) -> dict[str, Any]:
        return self._call(
            "click", x=int(x), y=int(y), actor=actor,
            caption=caption, intent=intent,
        )

    def type_text(
        self, text: str, *, actor: str = "human", caption: str = "",
    ) -> dict[str, Any]:
        if len(text) > 6000:
            raise StudioConflict("The Flow prompt is limited to 6000 characters.")
        return self._call("type", text=text, actor=actor, caption=caption)

    def press(self, key: str, *, actor: str = "human", caption: str = "") -> dict[str, Any]:
        return self._call("key", key=key, actor=actor, caption=caption)

    def scroll(self, dy: int, *, actor: str = "human", caption: str = "") -> dict[str, Any]:
        return self._call("scroll", dy=int(dy), actor=actor, caption=caption)

    def screenshot(self, *, format: str = "png") -> bytes:
        return self._call("screenshot", format=format)

    def live_screenshot(self, *, format: str = "jpeg") -> bytes:
        """Return the worker's recent frame so polling never blocks an action."""
        if format == "jpeg":
            with self._frame_lock:
                if self._frame and time.time() - self._frame_at < 4.0:
                    return self._frame
        return self._call("screenshot", format=format)

    def observe(self) -> dict[str, Any]:
        return self._call("observe")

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
        self.session.event(
            "import", "Imported the Flow clip", actor="system",
            target=newest.name, status="done",
            meta={"asset_id": asset.get("asset_id", ""), "bytes": newest.stat().st_size},
        )
        return {"asset": asset, "source": newest.name}

    # -- visible runs ------------------------------------------------------

    def start_prompt_run(self, prompt: str, *, x: int = 640, y: int = 729) -> str:
        if len(prompt) < 5:
            raise StudioConflict("The prompt is too short.")
        with self._lock:
            if not self._state["running"]:
                raise StudioConflict("Start the live desktop first.")
        run_id = self.session.begin_run(prompt)
        threading.Thread(
            target=self._prompt_run, args=(prompt, int(x), int(y)),
            daemon=True, name="flow-agent-run",
        ).start()
        return run_id

    def start_download_run(self) -> str:
        with self._lock:
            if not self._state["running"]:
                raise StudioConflict("Start the live desktop first.")
        run_id = self.session.begin_run("Download the current Flow clip at 720p")
        threading.Thread(
            target=self._download_run, daemon=True, name="flow-download-run",
        ).start()
        return run_id

    def _prompt_run(self, prompt: str, x: int, y: int) -> None:
        try:
            self.session.gate()
            self.click(
                x, y, actor="agent", caption="Focus the Flow prompt",
                intent="The prompt field must have focus before typing.",
            )
            self.session.gate()
            self.type_text(prompt, actor="agent", caption="Type the prompt")
            self.session.gate()
            self.session.request_approval(
                "spend",
                "Spend Flow credits to generate this clip?",
                {
                    "prompt": prompt,
                    "cost": self.session.observed.get("credits"),
                    "model": "Google Flow",
                    "note": "Flow may charge credits when generation starts.",
                },
            )
            self.session.gate()
            self.press("Enter", actor="agent", caption="Start the generation")
            self.session.end_run("done")
        except AgentStop as error:
            self.session.end_run("stopped", str(error))
        except Exception as error:  # noqa: BLE001 - visible in the run log
            self.session.end_run("failed", f"{type(error).__name__}: {error}"[:300])

    def _download_run(self) -> None:
        try:
            self.session.gate()
            self.session.request_approval(
                "download",
                "Download the current Flow clip at 720p?",
                {
                    "quality": "720p (native)",
                    "note": (
                        "The agent opens the Flow download menu and chooses 720p. "
                        "No upscale and no purchase are requested."
                    ),
                },
            )
            self.session.gate()
            self.click(
                *DOWNLOAD_MENU, actor="agent", caption="Open the Flow download menu",
                intent="The download control is in the top-right Flow toolbar.",
            )
            time.sleep(0.65)
            self.session.gate()
            self.click(
                *DOWNLOAD_720P, actor="agent", caption="Choose 720p (native)",
                intent="720p is the native output; 1080p/4K would be an upscale.",
            )
            time.sleep(0.8)
            self.session.end_run("done")
        except AgentStop as error:
            self.session.end_run("stopped", str(error))
        except Exception as error:  # noqa: BLE001
            self.session.end_run("failed", f"{type(error).__name__}: {error}"[:300])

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

    def _cache_frame(self, page: Any) -> None:
        try:
            data = page.screenshot(type="jpeg", quality=62)
        except Exception:  # noqa: BLE001 - the live mirror is optional
            return
        with self._frame_lock:
            self._frame = data
            self._frame_at = time.time()

    def _install_overlay(self, page: Any) -> None:
        try:
            page.evaluate(OVERLAY_JS)
        except Exception:  # noqa: BLE001 - some Google pages block script injection
            pass

    def _overlay(self, page: Any, method: str, *args: Any) -> Any:
        try:
            return page.evaluate(
                "(p) => { const o = window.__fsOverlay; return o ? o[p.method](...p.args) : null; }",
                {"method": method, "args": list(args)},
            )
        except Exception:  # noqa: BLE001
            return None

    def _descriptor(self, page: Any, x: int, y: int) -> str:
        try:
            return page.evaluate(
                """(p) => {
                    const el = document.elementFromPoint(p.x, p.y);
                    if (!el) return '';
                    let name = el.tagName.toLowerCase();
                    if (el.id) name += '#' + el.id;
                    if (el.className && typeof el.className === 'string') {
                        const parts = el.className.trim().split(/\\s+/).filter(Boolean).slice(0, 2);
                        if (parts.length) name += '.' + parts.join('.');
                    }
                    return name;
                }""",
                {"x": x, "y": y},
            ) or ""
        except Exception:  # noqa: BLE001
            return ""

    def _move_os_cursor(self, page: Any, x: int, y: int) -> None:
        """Best effort: put the real Windows pointer on the page target."""
        if sys.platform != "win32":
            return
        try:
            page.bring_to_front()
            point = page.evaluate(
                """(p) => {
                    const chromeX = (window.outerWidth - window.innerWidth) / 2;
                    const chromeY = window.outerHeight - window.innerHeight;
                    return {
                        x: window.screenX + chromeX + p.x,
                        y: window.screenY + chromeY + p.y,
                    };
                }""",
                {"x": x, "y": y},
            )
            ctypes.windll.user32.SetCursorPos(int(point["x"]), int(point["y"]))
        except Exception:  # noqa: BLE001 - the in-page overlay remains the proof
            pass

    def _type_visible(self, page: Any, text: str) -> None:
        delay = 12 if len(text) <= 800 else 2
        step = 22 if len(text) <= 1200 else 60
        for index in range(0, len(text), step):
            page.keyboard.type(text[index:index + step], delay=delay)
            self._cache_frame(page)

    def _start_desktop_recording(self, directory: Path, headless: bool) -> None:
        """Capture the actual Windows desktop, including the visible Flow window.

        The page video records only the web contents. A visible demo needs the
        real desktop and the real pointer; gdigrab gives us that. It is still a
        local file and it stops with the browser.
        """
        if headless or sys.platform != "win32" or not shutil.which("ffmpeg"):
            return
        try:
            output = directory / "desktop-os.mp4"
            creation = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            self._desktop_proc = subprocess.Popen(
                [
                    "ffmpeg", "-y", "-loglevel", "error",
                    "-f", "gdigrab", "-framerate", "15", "-i", "desktop",
                    "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
                    "-movflags", "+faststart", str(output),
                ],
                stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL, creationflags=creation,
            )
            self.session.event(
                "recording", "Desktop and overlay recording started", actor="system",
                target="desktop + Flow window",
                meta={"format": "mp4", "fps": 15},
            )
        except Exception:  # noqa: BLE001 - the page video remains the fallback
            self._desktop_proc = None

    def _stop_desktop_recording(self) -> None:
        process = self._desktop_proc
        self._desktop_proc = None
        if process is None or process.poll() is not None:
            return
        try:
            process.communicate(input=b"q", timeout=30)
        except subprocess.TimeoutExpired:
            process.kill()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                pass
        except Exception:  # noqa: BLE001 - a crashed recorder must not block close
            pass

    def _finalize_recording(self, directory: Path | None) -> None:
        if directory is None:
            return
        try:
            desktop = directory / "desktop-os.mp4"
            if desktop.is_file() and desktop.stat().st_size > 1024:
                target = self.session.root / "desktop.mp4"
                shutil.copyfile(desktop, target)
                self.session.set_video(target.name)
                self._set(video=target.name, recording=False)
                self.session.event(
                    "recording", "Desktop and overlay recording saved", actor="system",
                    target=target.name,
                    meta={"bytes": target.stat().st_size, "format": "mp4", "source": "desktop"},
                )
                return
            videos = sorted(
                directory.glob("*.webm"), key=lambda item: item.stat().st_mtime,
            )
            if not videos:
                return
            source = videos[-1]
            target = self.session.root / "desktop.mp4"
            if shutil.which("ffmpeg"):
                result = subprocess.run(
                    [
                        "ffmpeg", "-y", "-v", "error", "-i", str(source),
                        "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
                        "-movflags", "+faststart", str(target),
                    ],
                    capture_output=True, timeout=180, check=False,
                )
                if result.returncode == 0 and target.is_file():
                    self.session.set_video(target.name)
                    self._set(video=target.name, recording=False)
                    self.session.event(
                        "recording", "Desktop recording saved", actor="system",
                        target=target.name,
                        meta={"bytes": target.stat().st_size, "format": "mp4"},
                    )
                    return
            self.session.set_video(source.name)
            self._set(video=source.name, recording=False)
            self.session.event(
                "recording", "Desktop recording saved (WebM)", actor="system",
                target=source.name, meta={"bytes": source.stat().st_size, "format": "webm"},
            )
        except Exception as error:  # noqa: BLE001 - do not lose the browser close
            self._set(error=f"Recording conversion failed: {type(error).__name__}")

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
            self.session.event(
                "download", f"Downloaded {name}", actor="system",
                target=target.name,
                meta={"bytes": entry["bytes"]},
            )
            self._cache_frame(self._page) if getattr(self, "_page", None) else None
        except Exception as error:  # noqa: BLE001 - report, never hide
            self._set(error=f"Download failed ({type(error).__name__}).")
            self.session.event(
                "error", "Download failed", actor="system", status="failed",
                text=f"{type(error).__name__}: {error}",
            )

    def _run(self) -> None:
        from playwright.sync_api import sync_playwright

        context = None
        record_dir: Path | None = None
        self._page = None
        try:
            with sync_playwright() as playwright:
                while True:
                    action, kwargs, future = self._queue.get()
                    try:
                        if action == "close":
                            if self.session.running:
                                self.session.stop()
                            if context is not None:
                                context.close()
                                context = None
                            self._stop_desktop_recording()
                            self._finalize_recording(record_dir)
                            record_dir = None
                            self._set(running=False, url="", title="")
                            self.session.event(
                                "close", "Visible browser closed", actor="system",
                            )
                            future.set_result(self.status())
                            return
                        if action == "start":
                            if context is not None:
                                context.close()
                                self._stop_desktop_recording()
                                self._finalize_recording(record_dir)
                                context = None
                            headless = bool(kwargs.get("headless", True))
                            record = bool(kwargs.get("record", False))
                            self.profile_dir.mkdir(parents=True, exist_ok=True)
                            record_dir = None
                            launch: dict[str, Any] = {
                                "headless": headless,
                                "viewport": VIEWPORT,
                                "accept_downloads": True,
                            }
                            if record:
                                record_dir = (
                                    self.session.root / "video" / f"run-{int(time.time())}"
                                )
                                record_dir.mkdir(parents=True, exist_ok=True)
                                launch["record_video_dir"] = str(record_dir)
                                launch["record_video_size"] = VIEWPORT
                            context = playwright.chromium.launch_persistent_context(
                                str(self.profile_dir), **launch,
                            )
                            context.on(
                                "page",
                                lambda new_page: new_page.on("download", self._download),
                            )
                            page = context.pages[-1] if context.pages else context.new_page()
                            self._page = page
                            page.on("download", self._download)
                            page.goto(
                                kwargs.get("url") or FLOW_URL,
                                wait_until="domcontentloaded", timeout=45000,
                            )
                            if not headless:
                                page.bring_to_front()
                            self._install_overlay(page)
                            self._cache_frame(page)
                            if record and record_dir is not None:
                                self._start_desktop_recording(record_dir, headless)
                            self.session.browser_started(recording=record)
                            self._set(
                                running=True, headless=headless, error="",
                                started_at=time.time(), url=page.url, title=page.title(),
                                recording=record, video="",
                            )
                            future.set_result(self.status())
                            continue
                        if context is None:
                            raise StudioConflict("Start the Flow browser first.")
                        page = context.pages[-1] if context.pages else context.new_page()
                        self._page = page
                        actor = str(kwargs.get("actor", "human"))
                        caption = str(kwargs.get("caption") or "")
                        label = _overlay_label(actor)
                        before: str | None = None
                        after: str | None = None
                        target = ""
                        before = self.session.capture(page, "before")
                        if actor == "agent":
                            self._install_overlay(page)
                            if not bool(self._state.get("headless", True)):
                                self._move_os_cursor(
                                    page, int(kwargs.get("x", 0)), int(kwargs.get("y", 0)),
                                )
                        if action == "goto":
                            if not caption:
                                caption = "Open the Flow page"
                            self._overlay(page, "caption", caption)
                            page.goto(kwargs["url"], wait_until="domcontentloaded", timeout=45000)
                            target = kwargs["url"]
                        elif action == "click":
                            x, y = int(kwargs["x"]), int(kwargs["y"])
                            target = self._descriptor(page, x, y) or f"{x},{y}"
                            if not caption:
                                caption = f"Click {target}"
                            self._overlay(page, "click", x, y, label, caption)
                            page.mouse.click(x, y)
                            page.wait_for_timeout(380)
                        elif action == "type":
                            if not caption:
                                caption = "Type into the focused field"
                            self._overlay(page, "caption", caption)
                            self._type_visible(page, kwargs["text"])
                            target = "focused field"
                        elif action == "key":
                            if not caption:
                                caption = f"Press {kwargs['key']}"
                            self._overlay(page, "key", kwargs["key"])
                            self._overlay(page, "caption", caption)
                            page.keyboard.press(kwargs["key"])
                            page.wait_for_timeout(180)
                            target = kwargs["key"]
                        elif action == "scroll":
                            if not caption:
                                caption = "Scroll the page"
                            self._overlay(page, "scroll", kwargs["dy"])
                            self._overlay(page, "caption", caption)
                            page.mouse.wheel(0, kwargs["dy"])
                            page.wait_for_timeout(260)
                            target = f"dy {kwargs['dy']}"
                        elif action == "screenshot":
                            image = page.screenshot(
                                type=kwargs.get("format", "png"),
                                **(
                                    {"quality": 72}
                                    if kwargs.get("format") == "jpeg" else {}
                                ),
                            )
                            with self._frame_lock:
                                self._frame = image
                                self._frame_at = time.time()
                            future.set_result(image)
                            continue
                        elif action == "observe":
                            info = page.evaluate(
                                """() => {
                                    const text = (document.body && document.body.innerText) || '';
                                    const pct = text.match(/(\\d{1,3})\\s*%/);
                                    const credit = text.match(/(\\d+)\\s*(?:Guthaben|credits?)/i);
                                    const field = document.querySelector('textarea, [contenteditable="true"]');
                                    return {
                                        url: location.href,
                                        title: document.title,
                                        progress: pct ? Number(pct[1]) : null,
                                        credits: credit ? Number(credit[1]) : null,
                                        excerpt: text.slice(0, 900),
                                        prompt: field ? (field.value || field.innerText || '') : '',
                                    };
                                }"""
                            )
                            self.session.set_observed(info)
                            future.set_result(info)
                            continue
                        else:
                            raise StudioConflict("Unknown Flow browser action.")
                        self._install_overlay(page)
                        if action == "click":
                            self._overlay(page, "move", int(kwargs.get("x", 0)), int(kwargs.get("y", 0)), label)
                            self._overlay(page, "caption", caption)
                        after = self.session.capture(page, "after")
                        self._cache_frame(page)
                        self.session.event(
                            action if action != "type" else "type",
                            caption or action.title(),
                            actor=actor,
                            target=target,
                            x=kwargs.get("x"),
                            y=kwargs.get("y"),
                            text=kwargs.get("text", ""),
                            before=before,
                            after=after,
                            meta={
                                "intent": kwargs.get("intent", ""),
                                "url": page.url,
                                "headless": bool(self._state.get("headless", True)),
                            },
                        )
                        self._set(url=page.url, title=page.title(), error="")
                        future.set_result(self.status())
                    except Exception as error:  # noqa: BLE001 - returned to the caller
                        detail = str(error) if isinstance(error, StudioConflict) else (
                            f"{type(error).__name__}: {str(error)[:240]}"
                        )
                        self._set(error=detail)
                        self.session.event(
                            "error", "Browser action failed", actor="system",
                            status="failed", text=detail,
                        )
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
    record: bool = False


class FlowGotoRequest(BaseModel):
    url: str = Field(min_length=8, max_length=500)
    actor: Literal["agent", "human"] = "human"
    caption: str = Field(default="", max_length=200)


class FlowClickRequest(BaseModel):
    x: int = Field(ge=0, le=5000)
    y: int = Field(ge=0, le=5000)
    actor: Literal["agent", "human"] = "human"
    caption: str = Field(default="", max_length=200)
    intent: str = Field(default="", max_length=300)


class FlowTypeRequest(BaseModel):
    text: str = Field(min_length=1, max_length=6000)
    actor: Literal["agent", "human"] = "human"
    caption: str = Field(default="", max_length=200)


class FlowKeyRequest(BaseModel):
    key: str = Field(min_length=1, max_length=40)
    actor: Literal["agent", "human"] = "human"
    caption: str = Field(default="", max_length=200)


class FlowScrollRequest(BaseModel):
    dy: int = Field(ge=-5000, le=5000)
    actor: Literal["agent", "human"] = "human"
    caption: str = Field(default="", max_length=200)


def register_flow_routes(app: FastAPI, flow: FlowBrowser) -> None:
    @app.get("/api/studio/google-flow/browser/status")
    def browser_status(request: Request) -> dict[str, Any]:
        local_origin(request)
        return {"browser": flow.status()}

    @app.post("/api/studio/google-flow/browser/start")
    def browser_start(body: FlowSessionRequest, request: Request) -> dict[str, Any]:
        local_origin(request, json_post=True)
        return {
            "browser": flow.start(
                headless=body.headless, url=body.url, record=body.record,
            )
        }

    @app.post("/api/studio/google-flow/browser/close")
    def browser_close(request: Request) -> dict[str, Any]:
        local_origin(request, json_post=True)
        return {"browser": flow.close()}

    @app.post("/api/studio/google-flow/browser/goto")
    def browser_goto(body: FlowGotoRequest, request: Request) -> dict[str, Any]:
        local_origin(request, json_post=True)
        return {
            "browser": flow.goto(
                body.url, actor=body.actor, caption=body.caption,
            )
        }

    @app.post("/api/studio/google-flow/browser/click")
    def browser_click(body: FlowClickRequest, request: Request) -> dict[str, Any]:
        local_origin(request, json_post=True)
        return {
            "browser": flow.click(
                body.x, body.y, actor=body.actor, caption=body.caption,
                intent=body.intent,
            )
        }

    @app.post("/api/studio/google-flow/browser/type")
    def browser_type(body: FlowTypeRequest, request: Request) -> dict[str, Any]:
        local_origin(request, json_post=True)
        return {
            "browser": flow.type_text(
                body.text, actor=body.actor, caption=body.caption,
            )
        }

    @app.post("/api/studio/google-flow/browser/key")
    def browser_key(body: FlowKeyRequest, request: Request) -> dict[str, Any]:
        local_origin(request, json_post=True)
        return {
            "browser": flow.press(
                body.key, actor=body.actor, caption=body.caption,
            )
        }

    @app.post("/api/studio/google-flow/browser/scroll")
    def browser_scroll(body: FlowScrollRequest, request: Request) -> dict[str, Any]:
        local_origin(request, json_post=True)
        return {
            "browser": flow.scroll(
                body.dy, actor=body.actor, caption=body.caption,
            )
        }

    @app.get("/api/studio/google-flow/browser/screenshot")
    def browser_screenshot(
        request: Request, format: Literal["png", "jpeg"] = "png",
    ) -> Response:
        local_origin(request)
        try:
            image = flow.live_screenshot(format=format)
        except StudioConflict as error:
            raise HTTPException(409, str(error)) from error
        media = "image/jpeg" if format == "jpeg" else "image/png"
        return Response(content=image, media_type=media, headers={"Cache-Control": "no-store"})

    @app.post("/api/studio/google-flow/browser/import")
    def browser_import(request: Request) -> dict[str, Any]:
        local_origin(request, json_post=True)
        return flow.import_latest()
