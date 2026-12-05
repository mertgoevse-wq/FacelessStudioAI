"""Reproduzierbarer Provider-UI-Check für Kilo Free.

Voraussetzung: ein laufender Studio-Server (Standard 127.0.0.1:8138) und
Playwright mit Chromium. Der Check nutzt einen echten 1280x720-Viewport,
führt Inferenz, Streaming und JSON-Test aus und simuliert anschließend einen
HTTP-402, um den ehrlichen "nicht verfügbar"-Zustand zu prüfen.

Die Screenshots sind bewusst Full-Page-Aufnahmen; ``viewport`` und die
tatsächlichen Bildmaße werden getrennt ausgewiesen.
"""

from __future__ import annotations

import json
import os
import struct
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
URL = os.environ.get("FACELESS_STUDIO_URL", "http://127.0.0.1:8138/providers/")
OUTPUT = ROOT / "docs/mission/kilo-free-ui-2026-12-05.json"
POSITIVE_SHOT = ROOT / "docs/mission/kilo-free-provider-1280.png"
UNAVAILABLE_SHOT = ROOT / "docs/mission/kilo-free-unavailable-1280.png"


def png_size(path: Path) -> tuple[int, int]:
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n" or len(data) < 24:
        return 0, 0
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def wait_for_text(page, needle: str, timeout: float = 120.0) -> str:
    deadline = time.time() + timeout
    while time.time() < deadline:
        text = page.locator("#result").inner_text()
        if needle in text:
            return text
        page.wait_for_timeout(250)
    raise TimeoutError(
        f"UI text not found: {needle}; last={page.locator('#result').inner_text()[:300]}"
    )


def wait_for_badge(page, needle: str, timeout: float = 30.0) -> str:
    deadline = time.time() + timeout
    while time.time() < deadline:
        text = page.locator(".provider-card .badge").first.inner_text()
        if needle in text:
            return text
        page.wait_for_timeout(250)
    raise TimeoutError(
        f"badge not found: {needle}; last={page.locator('.provider-card .badge').first.inner_text()}"
    )


def main() -> None:
    out: dict = {}
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 720})
        console_errors: list[str] = []
        page_errors: list[str] = []
        page.on(
            "console",
            lambda message: console_errors.append(message.text)
            if message.type == "error"
            else None,
        )
        page.on("pageerror", lambda error: page_errors.append(str(error)))
        page.goto(URL, wait_until="networkidle")
        page.wait_for_selector(".provider-card")
        out["viewport"] = "1280x720"
        out["initial_badge"] = page.locator(".provider-card .badge").first.inner_text()

        page.locator("#test-btn").click()
        inference_text = wait_for_text(page, "Antwort: PONG")
        out["inference"] = {
            "badge": page.locator(".provider-card .badge").first.inner_text(),
            "result": inference_text[:600],
        }
        page.screenshot(path=str(POSITIVE_SHOT), full_page=True)
        out["screenshot_full_page"] = True
        out["positive_screenshot_size"] = png_size(POSITIVE_SHOT)

        page.locator("#stream-btn").click()
        stream_text = wait_for_text(page, "Streaming OK")
        out["stream"] = {
            "badge": page.locator(".provider-card .badge").first.inner_text(),
            "result": stream_text[:600],
        }

        page.locator("#structured-btn").click()
        structured_text = wait_for_text(page, "JSON-Test OK")
        out["structured"] = {
            "badge": page.locator(".provider-card .badge").first.inner_text(),
            "result": structured_text[:600],
        }

        page.route(
            "**/api/providers/kilo/inference-test",
            lambda route: route.fulfill(
                status=402,
                content_type="application/json",
                body=json.dumps(
                    {
                        "error": {
                            "code": "payment_required",
                            "message": "Insufficient balance (simulierter 402)",
                        }
                    }
                ),
            ),
        )
        page.locator("#test-btn").click()
        unavailable_badge = wait_for_badge(page, "nicht verfügbar")
        out["unavailable"] = {
            "badge": unavailable_badge,
            "result": page.locator("#result").inner_text()[:600],
            "simulated": True,
        }
        out["console_errors"] = console_errors
        out["page_errors"] = page_errors
        page.screenshot(path=str(UNAVAILABLE_SHOT), full_page=True)
        out["unavailable_screenshot_size"] = png_size(UNAVAILABLE_SHOT)
        browser.close()

    OUTPUT.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
