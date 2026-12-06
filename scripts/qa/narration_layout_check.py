#!/usr/bin/env python3
"""Check the Studio narrator panel at 1280×720, 1366×768 and 1920×1080.

This is a layout regression only: it opens a project with a completed draft,
selects the Production crew tab and verifies that the editable narrator script
and its action stay inside the inspector without page overflow or browser
errors. The generation/undo/render flow is covered by narration_flow_check.py.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

VIEWPORTS = ((1280, 720), (1366, 768), (1920, 1080))


def load_playwright():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:  # pragma: no cover - depends on local install
        return None, str(exc)
    return sync_playwright, None


def project_title(base: str, project: str) -> str:
    try:
        with urlopen(f"{base}/api/studio/projects/{project}", timeout=20) as response:
            return json.load(response)["project"]["title"]
    except (HTTPError, URLError, TimeoutError) as exc:
        raise SystemExit(f"Studio project unavailable: {exc}") from exc


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="http://127.0.0.1:8080")
    parser.add_argument("--project", required=True)
    parser.add_argument("--out", default="docs/mission/narration-layout-2026-12-06.json")
    args = parser.parse_args(argv)
    sync_playwright, error = load_playwright()
    if sync_playwright is None:
        print(f"playwright unavailable: {error}", file=sys.stderr)
        return 2
    base = args.base.rstrip("/")
    title = project_title(base, args.project)
    results: list[dict[str, Any]] = []

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            for width, height in VIEWPORTS:
                console_errors: list[str] = []
                page_errors: list[str] = []
                page = browser.new_page(viewport={"width": width, "height": height})
                page.on(
                    "console",
                    lambda message, errors=console_errors: (
                        errors.append(message.text) if message.type == "error" else None
                    ),
                )
                page.on("pageerror", lambda exc, errors=page_errors: errors.append(str(exc)))
                try:
                    page.goto(base + "/studio/", wait_until="domcontentloaded", timeout=30000)
                    page.wait_for_function(
                        "title => document.querySelector('#projectTitle')?.textContent === title",
                        arg=title, timeout=30000,
                    )
                    page.click("#tab-btn-draft")
                    page.wait_for_selector("#draftNarrationPanel:not([hidden])", timeout=30000)
                    geometry = page.evaluate(
                        "() => {"
                        " const panel = document.querySelector('#draftNarrationPanel');"
                        " const area = panel.closest('aside');"
                        " const text = document.querySelector('#draftNarrationText');"
                        " const button = document.querySelector('#draftNarrate');"
                        " const p = panel.getBoundingClientRect();"
                        " const a = area.getBoundingClientRect();"
                        " const t = text.getBoundingClientRect();"
                        " const b = button.getBoundingClientRect();"
                        " return {panelWidth: p.width, asideWidth: a.width,"
                        "   textWidth: t.width, buttonWidth: b.width,"
                        "   textEditable: !text.readOnly && !text.disabled,"
                        "   overflow: document.documentElement.scrollWidth > window.innerWidth + 1,"
                        "   textValue: text.value,"
                        "   panelVisible: p.width > 0 && p.height > 0};"
                        "}"
                    )
                    assert geometry["panelVisible"]
                    assert geometry["panelWidth"] <= geometry["asideWidth"] + 1
                    assert geometry["textWidth"] > 100
                    assert geometry["buttonWidth"] > 80
                    assert geometry["textEditable"]
                    assert not geometry["overflow"]
                    assert geometry["textValue"].strip()
                    reconcile = None
                    if width == VIEWPORTS[0][0]:
                        page.wait_for_function(
                            "() => document.querySelector('#draftNarrationNote').textContent.includes('on the audio track')",
                            timeout=15000,
                        )
                        page.click("#btnUndo")
                        page.wait_for_function(
                            "() => document.querySelector('#draftNarrationNote').textContent.includes('not on the timeline')"
                            " && document.querySelector('#draftNarrate').textContent.includes('Generate')",
                            timeout=15000,
                        )
                        undo_note = page.inner_text("#draftNarrationNote")
                        undo_label = page.inner_text("#draftNarrate")
                        page.click("#btnRedo")
                        page.wait_for_function(
                            "() => document.querySelector('#draftNarrationNote').textContent.includes('on the audio track')"
                            " && document.querySelector('#draftNarrate').textContent.includes('Replace')",
                            timeout=15000,
                        )
                        reconcile = {
                            "after_undo": undo_note,
                            "undo_button": undo_label,
                            "after_redo": page.inner_text("#draftNarrationNote"),
                            "redo_button": page.inner_text("#draftNarrate"),
                        }
                        assert not console_errors, console_errors
                        assert not page_errors, page_errors
                    assert not console_errors, console_errors
                    assert not page_errors, page_errors
                    results.append({
                        "viewport": f"{width}x{height}",
                        "status": "PASS",
                        "geometry": {key: value for key, value in geometry.items() if key != "textValue"},
                        "reconcile": reconcile,
                        "console_errors": console_errors,
                        "page_errors": page_errors,
                    })
                finally:
                    page.close()
        finally:
            browser.close()

    evidence = {
        "checked_at": datetime.now(UTC).isoformat(),
        "base": base,
        "project_id": args.project,
        "title": title,
        "viewports": results,
        "status": "PASS" if all(item["status"] == "PASS" for item in results) else "FAIL",
    }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(evidence, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"status": evidence["status"], "viewports": results}, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssertionError as error:
        import traceback

        traceback.print_exc()
        print(f"FAIL: {error}", file=sys.stderr)
        raise SystemExit(1) from error
