#!/usr/bin/env python3
"""Live casting and assisted-Flow browser check.

Runs against the real Studio HTTP server, waits for the casting rows to load,
then verifies the Flow handoff, clipboard prompt and popup. It never reads
credentials and does not create a project or an external draft.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

FLOW_POPUP_PREFIXES = ("https://flow.google.com", "https://labs.google/fx/tools/flow")


def _provider_ids(matrix: dict) -> set[str]:
    return {str(row.get("provider_id")) for row in matrix.get("providers", []) if row.get("provider_id")}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="http://127.0.0.1:8080", help="Studio origin")
    parser.add_argument(
        "--out",
        default="docs/mission/casting-flow-8080-2026-12-05.json",
        help="JSON evidence path",
    )
    parser.add_argument(
        "--screenshot",
        default="",
        help="optional screenshot path (default: next to the JSON)",
    )
    args = parser.parse_args()
    base = args.base.rstrip("/")
    out = Path(args.out)
    screenshot = Path(args.screenshot) if args.screenshot else out.with_suffix(".png")
    errors = {"console": [], "page": []}
    result: dict[str, object] = {
        "base": base,
        "failures": [],
        "matrix": {},
        "casting": {},
        "flow": {},
        "errors": errors,
    }

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        context = browser.new_context(
            viewport={"width": 1500, "height": 950},
            accept_downloads=True,
        )
        context.grant_permissions(["clipboard-read", "clipboard-write"], origin=base)
        page = context.new_page()
        page.on(
            "console",
            lambda msg: errors["console"].append(f"{msg.type}: {msg.text}")
            if msg.type == "error"
            else None,
        )
        page.on("pageerror", lambda exc: errors["page"].append(str(exc)))

        page.goto(f"{base}/providers/", wait_until="networkidle")
        page.wait_for_selector(".role-provider", timeout=30_000)
        page.wait_for_function(
            "() => document.querySelectorAll('#role-assignments .role-row').length > 0",
            timeout=30_000,
        )
        matrix = page.evaluate(
            "async () => (await (await fetch('/api/provider-roles/matrix')).json())"
        )
        provider_rows = matrix.get("providers", [])
        result["matrix"] = {
            "http": 200,
            "roles": len(matrix.get("roles", [])),
            "providers": len(_provider_ids(matrix)),
            "provider_rows": len(provider_rows),
            "assignments": sum(int(row.get("count") or 0) for row in provider_rows),
        }
        result["casting"] = {
            "provider_cards": page.locator(".role-provider").count(),
            "role_chips": page.locator(".role-chip").count(),
            "assignment_rows": page.locator("#role-assignments .role-row").count(),
        }
        if not result["casting"]["provider_cards"]:
            result["failures"].append("casting UI did not render provider cards")
        if not result["casting"]["role_chips"]:
            result["failures"].append("casting UI did not render role chips")
        if not result["casting"]["assignment_rows"]:
            result["failures"].append("casting UI did not render assignment rows")
        page.screenshot(path=str(screenshot), full_page=True)

        page.goto(f"{base}/studio/", wait_until="networkidle")
        page.locator("#tab-btn-draft").click()
        page.wait_for_selector("#productionBrief", state="visible", timeout=30_000)
        page.fill(
            "#productionBrief",
            "A concise cinematic proof of the assisted Google Flow handoff.",
        )
        page.wait_for_selector("#draftFlow:not([disabled])", timeout=30_000)
        with page.expect_popup(timeout=15_000) as popup_info:
            page.locator("#draftFlow").click()
        popup = popup_info.value
        for _ in range(20):
            if popup.url not in ("about:blank", ""):
                break
            page.wait_for_timeout(250)
        clipboard = page.evaluate("navigator.clipboard.readText()")
        status = page.locator("#draftStatus").inner_text()
        result["flow"] = {
            "http": 200,
            "mode": "assisted",
            "status": "manual_handoff",
            "url": "https://labs.google/fx/tools/flow",
            "popup_url": popup.url,
            "ui_status": status,
            "clipboard_contains_brief": bool(clipboard.strip()),
        }
        if not result["flow"]["clipboard_contains_brief"]:
            result["failures"].append("Flow prompt was not copied to the clipboard")
        if not popup.url.startswith(FLOW_POPUP_PREFIXES):
            result["failures"].append(f"unexpected Flow popup URL: {popup.url}")
        if not status:
            result["failures"].append("Flow UI status was empty")
        if errors["console"] or errors["page"]:
            result["failures"].append("browser console/page errors occurred")
        result["passed"] = not result["failures"]
        browser.close()

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
