#!/usr/bin/env python3
"""Verify the Studio narrator handoff in the real browser and HTTP API.

The project must contain a completed ProductionDraft. The harness:

1. places the draft's shot cards on the empty timeline (real API),
2. opens the Studio at 1280×720 and reads the editable narrator script,
3. edits the script and generates local Windows SAPI narration in the UI,
4. checks the imported WAV with ffprobe, including its served URL,
5. verifies the audio clip preserves picture length and cuts and removes in
   one Undo / returns in one Redo,
6. renders the sequence and plays it back on the program monitor,
7. writes a JSON receipt plus a screenshot and fails on any console/page error.

Example::

    python scripts/qa/narration_flow_check.py \
        --base http://127.0.0.1:8080 \
        --project proj_9226b0bf5068 \
        --out docs/mission/narration-flow-2026-12-06.json
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin
from urllib.request import Request, urlopen

SCRIPT = "Warm light on the scored loaf. Flour dust rises as Hearth opens its shutter."


def call(base: str, path: str, *, method: str = "GET", body: dict[str, Any] | None = None) -> dict[str, Any]:
    data = None if body is None else json.dumps(body).encode("utf-8")
    headers = {"Content-Type": "application/json"} if data else {}
    request = Request(base.rstrip("/") + path, data=data, headers=headers, method=method)
    try:
        with urlopen(request, timeout=60) as response:
            return json.load(response)
    except (HTTPError, URLError, TimeoutError) as exc:
        raise RuntimeError(f"{method} {path} failed: {exc}") from exc


def wait_for(predicate, timeout: float, interval: float = 0.25, label: str = "condition"):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = predicate()
        if value:
            return value
        time.sleep(interval)
    raise AssertionError(f"Timed out waiting for {label}")


def ffprobe(url: str) -> dict[str, Any]:
    completed = subprocess.run(
        ["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", url],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60, check=False,
    )
    if completed.returncode != 0:
        raise AssertionError(f"ffprobe rejected {url}: {completed.stderr.strip()[-300:]}")
    return json.loads(completed.stdout or "{}")


def load_playwright():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:  # pragma: no cover - depends on local install
        return None, str(exc)
    return sync_playwright, None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="http://127.0.0.1:8080")
    parser.add_argument("--project", required=True)
    parser.add_argument("--out", default="docs/mission/narration-flow-2026-12-06.json")
    parser.add_argument("--screenshot", default="docs/mission/narration-flow-2026-12-06.png")
    parser.add_argument("--timeout", type=int, default=240)
    args = parser.parse_args(argv)
    base = args.base.rstrip("/")
    sync_playwright, error = load_playwright()
    if sync_playwright is None:
        print(f"playwright unavailable: {error}", file=sys.stderr)
        return 2

    project = call(base, f"/api/studio/projects/{args.project}")["project"]
    draft = call(base, f"/api/studio/projects/{args.project}/production-draft")["draft"]
    if not draft or draft["status"] != "done":
        raise SystemExit("A completed production draft is required.")
    writer = next((item for item in draft["results"] if item["role"] == "writer"), None)
    default_text = draft["narration"]["text"]
    assert draft["narration"]["asset_id"] is None, (
        "This harness starts from a draft that has not narrated yet; use a fresh project."
    )
    assert default_text and writer and default_text.split()[0] in writer["text"], (
        "The draft does not expose its writer script as editable narrator text."
    )

    timeline = call(base, f"/api/studio/projects/{args.project}/timeline")
    pictures = [item for item in timeline["clips"] if item["asset"]["kind"] in {"image", "video"}]
    if not pictures:
        placed = call(
            base, f"/api/studio/projects/{args.project}/production-draft/{draft['id']}/storyboard",
            method="POST", body={"revision": timeline["revision"], "style": "cards"},
        )
        timeline = call(base, f"/api/studio/projects/{args.project}/timeline")
        pictures = [item for item in timeline["clips"] if item["asset"]["kind"] in {"image", "video"}]
        assert placed["shots"] == len(pictures) and pictures
    picture_signature = {
        item["clip_id"]: (item["start_frame"], item["duration_frames"], item["track_id"]) for item in pictures
    }
    sequence_frames = timeline["render_duration_frames"]
    before_revision = timeline["revision"]

    console_errors: list[str] = []
    page_errors: list[str] = []
    screenshot = Path(args.screenshot)
    screenshot.parent.mkdir(parents=True, exist_ok=True)
    result: dict[str, Any] = {
        "checked_at": datetime.now(UTC).isoformat(),
        "base": base,
        "project_id": args.project,
        "draft_id": draft["id"],
        "viewport": "1280x720",
        "default_narrator_text": default_text,
        "edited_narrator_text": SCRIPT,
        "picture_signature": picture_signature,
        "sequence_frames_before": sequence_frames,
        "revision_before": before_revision,
    }

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 720})
        page.on("console", lambda message: console_errors.append(message.text) if message.type == "error" else None)
        page.on("pageerror", lambda exc: page_errors.append(str(exc)))
        try:
            page.goto(base + "/studio/", wait_until="domcontentloaded", timeout=30000)
            page.wait_for_function(
                "title => document.querySelector('#projectTitle')?.textContent === title",
                arg=project["title"], timeout=30000,
            )
            page.click("#tab-btn-draft")
            page.wait_for_selector("#draftNarrationPanel:not([hidden])", timeout=30000)
            result["default_text_shown"] = page.input_value("#draftNarrationText")
            assert result["default_text_shown"].strip() == default_text.strip()

            page.fill("#draftNarrationText", SCRIPT)
            page.click("#draftNarrate")
            page.wait_for_function(
                "() => /Narration placed|Narration unavailable/.test("
                "document.querySelector('#draftNarrationNote')?.textContent || '')",
                timeout=args.timeout * 1000,
            )
            note = page.text_content("#draftNarrationNote") or ""
            result["ui_note"] = note
            assert note.startswith("Narration placed"), note

            placed = call(base, f"/api/studio/projects/{args.project}/timeline")
            audio = [item for item in placed["clips"] if item["asset"]["kind"] == "audio"]
            assert len(audio) == 1, f"expected one narration clip, found {len(audio)}"
            narration = audio[0]
            result["narration_clip"] = {
                "clip_id": narration["clip_id"],
                "asset_id": narration["asset"]["asset_id"],
                "start_frame": narration["start_frame"],
                "duration_frames": narration["duration_frames"],
                "asset_duration_s": narration["asset"]["duration_s"],
                "url": narration["asset"]["url"],
            }
            result["revision_after_placement"] = placed["revision"]
            assert placed["revision"] == before_revision + 1
            assert narration["start_frame"] == 0
            assert narration["duration_frames"] == min(
                int(narration["asset"]["duration_s"] * placed["fps"]), sequence_frames,
            )
            assert placed["render_duration_frames"] == sequence_frames, "narration changed the picture runtime"
            assert {
                item["clip_id"]: (item["start_frame"], item["duration_frames"], item["track_id"])
                for item in placed["clips"] if item["asset"]["kind"] in {"image", "video"}
            } == picture_signature, "narration changed a picture clip"

            asset_url = urljoin(base, narration["asset"]["url"])
            probe = ffprobe(asset_url)
            streams = probe.get("streams") or []
            result["ffprobe"] = {
                "duration_s": probe.get("format", {}).get("duration"),
                "codec_type": streams[0].get("codec_type") if streams else None,
                "codec_name": streams[0].get("codec_name") if streams else None,
                "url": asset_url,
            }
            assert result["ffprobe"]["codec_type"] == "audio"
            assert abs(float(result["ffprobe"]["duration_s"]) - narration["asset"]["duration_s"]) < 0.2

            page.click("#btnUndo")
            wait_for(
                lambda: not [item for item in call(base, f"/api/studio/projects/{args.project}/timeline")["clips"]
                             if item["asset"]["kind"] == "audio"],
                timeout=20, label="narration removal after Undo",
            )
            undone = call(base, f"/api/studio/projects/{args.project}/timeline")
            result["undo_revision"] = undone["revision"]
            result["undo_restored_pictures"] = {
                item["clip_id"]: (item["start_frame"], item["duration_frames"], item["track_id"])
                for item in undone["clips"] if item["asset"]["kind"] in {"image", "video"}
            } == picture_signature
            assert result["undo_restored_pictures"]

            page.click("#btnRedo")
            wait_for(
                lambda: len([item for item in call(base, f"/api/studio/projects/{args.project}/timeline")["clips"]
                             if item["asset"]["kind"] == "audio"]) == 1,
                timeout=20, label="narration return after Redo",
            )
            result["redo_revision"] = call(base, f"/api/studio/projects/{args.project}/timeline")["revision"]

            page.click("#btnRender")
            page.wait_for_function(
                "() => ['MEASURED', 'STALE', 'FAILED'].includes("
                "document.querySelector('#renderBadge')?.textContent || '')",
                timeout=args.timeout * 1000,
            )
            badge = (page.text_content("#renderBadge") or "").strip()
            result["render_badge"] = badge
            assert badge == "MEASURED", f"render badge was {badge}"
            page.wait_for_function(
                "() => { const v = document.querySelector('#programVideo');"
                " return v && v.readyState >= 2 && v.duration > 0; }",
                timeout=30000,
            )
            page.click("#btnPlay")
            page.wait_for_timeout(1500)
            playback = page.evaluate(
                "() => { const v = document.querySelector('#programVideo');"
                " return { currentTime: v.currentTime, paused: v.paused, duration: v.duration,"
                " audioBytes: v.webkitAudioDecodedByteCount ?? null }; }"
            )
            result["playback"] = playback
            assert playback["currentTime"] > 0.2, "program monitor did not advance"
            assert not playback["paused"], "program monitor paused during playback"
            page.click("#btnPlay")
            latest = call(base, f"/api/studio/projects/{args.project}/renders/latest")
            result["render_meta"] = latest.get("render", {}).get("meta")
            page.screenshot(path=str(screenshot), full_page=False)
            result["screenshot"] = str(screenshot)
        finally:
            result["console_errors"] = console_errors
            result["page_errors"] = page_errors
            browser.close()

    assert not console_errors, console_errors
    assert not page_errors, page_errors
    result["status"] = "PASS"
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({
        "status": "PASS",
        "narration": result["narration_clip"],
        "ffprobe": result["ffprobe"],
        "undo": result["undo_revision"],
        "redo": result["redo_revision"],
        "playback": result["playback"],
        "out": args.out,
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssertionError as error:
        import traceback

        traceback.print_exc()
        print(f"FAIL: {error}", file=sys.stderr)
        raise SystemExit(1) from error
