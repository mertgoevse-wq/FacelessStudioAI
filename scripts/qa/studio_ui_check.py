#!/usr/bin/env python3
"""Tracked Playwright smoke test for the Faceless Studio timeline.

The harness expects a running Studio server with at least three video assets
and one audio asset in its media library. It discovers those assets through
the real API instead of relying on IDs from a previous `.tmp` run.

What it verifies per viewport:
* no horizontal page overflow and usable panel geometry,
* dragging the first clip changes its start frame,
* trimming the second clip through its right handle shortens it,
* splitting at the playhead creates a fifth clip,
* reloading persists the moved/trimmed clips and the fifth clip,
* optional: a synthetic DataTransfer drop imports a real MP4.

This is deliberately a smoke test, not a substitute for the separate visual
review. It writes screenshots and a JSON result and exits non-zero when an
assertion, layout check, console error or page error fails.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

DEFAULT_BASE = os.environ.get("STUDIO_QA_BASE", "http://127.0.0.1:8137")
DEFAULT_OUT = Path(os.environ.get("STUDIO_QA_OUT", ".tmp/qa"))
DEFAULT_VIEWPORTS: tuple[tuple[int, int], ...] = (
    (1280, 720),
    (1366, 768),
    (1920, 1080),
)
# Conservative defaults; the real clip duration is inferred from the assets.
DEFAULT_CLIP_FRAMES = 60
TRACK_GAP_FRAMES = 30


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--base",
        default=DEFAULT_BASE,
        help=f"Studio base URL (default: {DEFAULT_BASE})",
    )
    parser.add_argument(
        "--out",
        default=str(DEFAULT_OUT),
        help=f"Screenshot/result directory (default: {DEFAULT_OUT})",
    )
    parser.add_argument(
        "--media",
        default=os.environ.get("STUDIO_QA_MEDIA"),
        help="Optional real MP4 for the synthetic DataTransfer drop test",
    )
    return parser.parse_args(argv)


def load_playwright():
    """Import Playwright lazily so the module is importable without it."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:  # pragma: no cover - depends on local install
        return None, str(exc)
    return sync_playwright, None


def api_get(page: Any, base: str, path: str) -> Any:
    response = page.request.get(base + path)
    if not response.ok:
        raise RuntimeError(f"GET {path} -> HTTP {response.status}: {response.text()}")
    return response.json()


def api_post(page: Any, base: str, path: str, payload: dict[str, Any]) -> Any:
    response = page.request.post(
        base + path,
        data=json.dumps(payload),
        headers={"Content-Type": "application/json"},
    )
    if not response.ok:
        raise RuntimeError(f"POST {path} -> HTTP {response.status}: {response.text()}")
    return response.json()


def discover_assets(page: Any, base: str) -> dict[str, list[dict[str, Any]]]:
    """Return three video and one audio asset discovered from the live API."""
    payload = api_get(page, base, "/api/studio/assets")
    assets = payload.get("assets") or []
    videos = [
        item
        for item in assets
        if item.get("kind") == "video" and float(item.get("duration_s") or 0) > 0
    ]
    audio = [
        item
        for item in assets
        if item.get("kind") == "audio" and float(item.get("duration_s") or 0) > 0
    ]
    # Drop-test uploads accumulate across viewports. Never let them become the
    # fixture clips for a later viewport; each viewport must start from the
    # same imported fixture set.
    videos = sorted(
        videos,
        key=lambda item: (
            str(item.get("name") or "").startswith("QA_Drop_"),
            item.get("name") or "",
            item["asset_id"],
        ),
    )
    audio = sorted(audio, key=lambda item: (item.get("name") or "", item["asset_id"]))
    if len(videos) < 3:
        raise RuntimeError(
            f"Need at least 3 video assets, found {len(videos)}. "
            "Import media into the isolated data directory first."
        )
    if not audio:
        raise RuntimeError(
            "Need at least 1 audio asset, found 0. "
            "Import an audio file into the isolated data directory first."
        )
    return {"videos": videos[:3], "audio": audio[:1]}


def make_fixture(
    page: Any,
    base: str,
    label: str,
    assets: dict[str, list[dict[str, Any]]],
) -> dict[str, Any]:
    project = api_post(
        page,
        base,
        "/api/studio/projects",
        {"title": label, "width": 1920, "height": 1080, "fps": 30},
    )["project"]
    video_track = api_post(
        page,
        base,
        f"/api/studio/projects/{project['id']}/tracks",
        {"track_type": "video", "name": "V1 - QA"},
    )["track_id"]
    audio_track = api_post(
        page,
        base,
        f"/api/studio/projects/{project['id']}/tracks",
        {"track_type": "audio", "name": "A1 - QA"},
    )["track_id"]

    available = [
        int(float(item.get("duration_s") or 0) * 30) for item in assets["videos"]
    ]
    clip_frames = min(DEFAULT_CLIP_FRAMES, *available)
    if clip_frames < 2:
        raise RuntimeError("Video assets are too short for a split test.")
    starts = [index * (clip_frames + TRACK_GAP_FRAMES) for index in range(3)]
    for asset, start in zip(assets["videos"], starts):
        api_post(
            page,
            base,
            f"/api/studio/projects/{project['id']}/clips",
            {
                "track_id": video_track,
                "asset_id": asset["asset_id"],
                "start_frame": start,
                "duration_frames": clip_frames,
                "source_in_frame": 0,
                "gain_db": 0,
            },
        )
    audio_frames = min(
        240,
        int(float(assets["audio"][0].get("duration_s") or 0) * 30),
    )
    if audio_frames >= 2:
        api_post(
            page,
            base,
            f"/api/studio/projects/{project['id']}/clips",
            {
                "track_id": audio_track,
                "asset_id": assets["audio"][0]["asset_id"],
                "start_frame": 0,
                "duration_frames": audio_frames,
                "source_in_frame": 0,
                "gain_db": -7,
            },
        )
    return {
        "project_id": project["id"],
        "clip_frames": clip_frames,
        "starts": starts,
        "audio_frames": audio_frames,
    }


def metrics(page: Any) -> dict[str, Any]:
    return page.evaluate(
        """
        () => {
          const box = (selector) => {
            const node = document.querySelector(selector);
            if (!node) return null;
            const r = node.getBoundingClientRect();
            return {x: r.x, y: r.y, width: r.width, height: r.height,
                    right: r.right, bottom: r.bottom,
                    scrollHeight: node.scrollHeight, clientHeight: node.clientHeight,
                    scrollWidth: node.scrollWidth, clientWidth: node.clientWidth};
          };
          const clips = [...document.querySelectorAll('#trackRows .clip')];
          return {
            viewport: [innerWidth, innerHeight],
            docScroll: [document.documentElement.scrollWidth, document.documentElement.scrollHeight],
            bodyScroll: [document.body.scrollWidth, document.body.scrollHeight],
            bin: box('.bin'),
            stage: box('.stage'),
            monitor: box('.monitor'),
            timeline: box('.timeline'),
            timelineBody: box('#timelineBody'),
            trackRows: box('#trackRows'),
            inspector: box('.inspector'),
            tabPane: box('#tab-clip'),
            clipCount: clips.length,
            clips: clips.map((node) => {
              const r = node.getBoundingClientRect();
              return {id: node.dataset.clipId, x: r.x, y: r.y, width: r.width,
                      height: r.height, right: r.right, bottom: r.bottom};
            }),
            overflowX: document.documentElement.scrollWidth > innerWidth + 1,
            activeTab: document.querySelector('.tab.active')?.dataset.tab || null,
            projectTitle: document.querySelector('#projectTitle')?.textContent || null,
            timelineLabel: document.querySelector('#tlSummary')?.textContent || null,
            inspectorFormVisible: !document.querySelector('#clipForm')?.hidden,
          };
        }
        """
    )


def layout_problems(measure: dict[str, Any], expected_clips: int) -> list[str]:
    problems: list[str] = []
    if measure.get("overflowX"):
        problems.append(
            f"page horizontal overflow: docScroll={measure['docScroll']} "
            f"viewport={measure['viewport']}"
        )
    for name in ("bin", "stage", "timeline", "inspector"):
        rect = measure.get(name)
        if not rect or rect.get("width", 0) < 20 or rect.get("height", 0) < 20:
            problems.append(f"{name} has no usable box: {rect}")
            continue
        if (
            rect["right"] > measure["viewport"][0] + 1
            or rect["bottom"] > measure["viewport"][1] + 1
        ):
            problems.append(
                f"{name} exceeds viewport: {rect} viewport={measure['viewport']}"
            )
    body = measure.get("timelineBody")
    if body and body.get("height", 0) < 90:
        problems.append(f"timeline body too short: {body['height']}")
    inspector = measure.get("inspector")
    if inspector and inspector.get("height", 0) < 200:
        problems.append(f"inspector too short: {inspector['height']}")
    if measure.get("clipCount") != expected_clips:
        problems.append(
            f"expected {expected_clips} clips, found {measure.get('clipCount')}"
        )
    return problems


def wait_for_clips(page: Any, count: int = 4) -> None:
    page.wait_for_function(
        "expected => document.querySelectorAll('#trackRows .clip').length === expected",
        arg=count,
        timeout=15000,
    )
    page.wait_for_timeout(700)


def clip_by_id(timeline: dict[str, Any], clip_id: str) -> dict[str, Any]:
    return next(item for item in timeline["clips"] if item["clip_id"] == clip_id)


def drag_clip(page: Any, index: int = 0, dx: int = 30) -> str:
    clip = page.locator("#trackRows .clip").nth(index)
    clip_id = clip.get_attribute("data-clip-id")
    box = clip.bounding_box()
    if not clip_id or not box:
        raise RuntimeError("Could not locate the clip for dragging.")
    page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    page.mouse.down()
    page.mouse.move(
        box["x"] + box["width"] / 2 + dx,
        box["y"] + box["height"] / 2,
        steps=8,
    )
    page.mouse.up()
    page.wait_for_timeout(900)
    return clip_id


def trim_clip(page: Any, index: int = 1, dx: int = -20) -> str:
    clip = page.locator("#trackRows .clip").nth(index)
    clip_id = clip.get_attribute("data-clip-id")
    handle = clip.locator(".clip-handle")
    box = handle.bounding_box()
    if not clip_id or not box:
        raise RuntimeError("Could not locate the trim handle.")
    page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    page.mouse.down()
    page.mouse.move(
        box["x"] + box["width"] / 2 + dx,
        box["y"] + box["height"] / 2,
        steps=8,
    )
    page.mouse.up()
    page.wait_for_timeout(900)
    return clip_id


def split_clip(page: Any, index: int = 0) -> str:
    clip = page.locator("#trackRows .clip").nth(index)
    clip_id = clip.get_attribute("data-clip-id")
    if not clip_id:
        raise RuntimeError("Could not locate the clip for splitting.")
    clip.click(position={"x": 8, "y": 8})
    page.wait_for_timeout(150)
    clip_box = clip.bounding_box()
    ruler = page.locator("#ruler").bounding_box()
    if not clip_box or not ruler:
        raise RuntimeError("Could not locate the ruler or clip for splitting.")
    page.mouse.click(
        clip_box["x"] + clip_box["width"] * 0.55,
        ruler["y"] + ruler["height"] / 2,
    )
    page.wait_for_timeout(150)
    page.locator("#btnSplit").click()
    page.wait_for_timeout(1000)
    return clip_id


def screenshot(page: Any, out: Path, name: str) -> str:
    path = out / name
    page.screenshot(path=str(path))
    return str(path)


def drop_media_test(page: Any, base: str, out: Path, media: Path, label: str) -> dict[str, Any]:
    payload = base64.b64encode(media.read_bytes()).decode("ascii")
    name = f"QA_Drop_{label}.mp4"
    before = api_get(page, base, "/api/studio/assets").get("count", 0)
    page.evaluate(
        """
        ({ payload, name }) => {
          const binary = atob(payload);
          const bytes = new Uint8Array(binary.length);
          for (let i = 0; i < binary.length; i += 1) bytes[i] = binary.charCodeAt(i);
          const file = new File([bytes], name, { type: "video/mp4" });
          const transfer = new DataTransfer();
          transfer.items.add(file);
          const zone = document.querySelector("#dropZone");
          if (!zone) throw new Error("#dropZone missing");
          for (const type of ["dragenter", "dragover", "drop"]) {
            zone.dispatchEvent(new DragEvent(type, {
              bubbles: true, cancelable: true, dataTransfer: transfer,
            }));
          }
        }
        """,
        {"payload": payload, "name": name},
    )
    page.wait_for_function(
        "expected => document.querySelector('#assetCount').textContent === String(expected)",
        arg=before + 1,
        timeout=15000,
    )
    page.wait_for_timeout(1000)
    assets = api_get(page, base, "/api/studio/assets").get("assets") or []
    imported = next((item for item in assets if item.get("name") == name), None)
    failures: list[str] = []
    if imported is None:
        failures.append("dropped media was not found in /api/studio/assets")
    elif float(imported.get("duration_s") or 0) <= 0:
        failures.append("dropped media has no measured duration")
    if len(assets) != before + 1:
        failures.append(f"asset count did not increment: {before} -> {len(assets)}")
    return {
        "name": name,
        "before": before,
        "after": len(assets),
        "asset": imported,
        "screenshot": screenshot(page, out, f"ui_drop_{label}.png"),
        "failures": failures,
    }


def check_workspaces(
    page: Any, base: str, out: Path, label: str, project_id: str, expected_clips: int
) -> dict[str, Any]:
    picker = page.locator("#workspaceMode")
    title = page.locator("#projectTitle").inner_text()
    picker.select_option("simple")
    page.locator("#productionGuide").wait_for(state="visible")
    assert page.locator(".bin").is_visible()
    assert page.locator(".clip").count() == expected_clips
    screenshots = {"simple": screenshot(page, out, f"ui_{label}_simple.png")}

    rendered = False
    if label == "1280x720":
        page.locator("#guideRender").click()
        download = page.locator("#guideDownload")
        download.wait_for(state="visible", timeout=60_000)
        with page.expect_download() as downloaded:
            download.click()
        assert downloaded.value.failure() is None
        assert downloaded.value.path().stat().st_size > 0
        page.locator("#btnFullscreen").click()
        page.wait_for_function("document.fullscreenElement?.classList.contains('monitor')")
        page.get_by_role("button", name="Exit fullscreen").click()
        page.wait_for_function("document.fullscreenElement === null")
        rendered = True

    with page.expect_response(lambda response: response.url.endswith("/event-stream")) as connected:
        picker.select_option("live")
    assert connected.value.headers["content-type"].startswith("text/event-stream")
    page.locator("#activityPanel").wait_for(state="visible")
    page.locator("#activityList .activity-event").first.wait_for()
    track_name = f"Live activity {label}"
    api_post(page, base, f"/api/studio/projects/{project_id}/tracks", {
        "track_type": "audio", "name": track_name,
    })
    page.locator("#activityList .activity-event").first.get_by_text(track_name, exact=False).wait_for()
    page.get_by_role("button", name="Sync sequence").click()
    page.locator("#trackRows").get_by_text(track_name, exact=True).wait_for()
    assert page.locator("#projectTitle").inner_text() == title
    assert page.locator(".clip").count() == expected_clips
    screenshots["live"] = screenshot(page, out, f"ui_{label}_live.png")
    page.reload(wait_until="domcontentloaded")
    page.locator("#activityPanel").wait_for(state="visible")
    assert picker.input_value() == "live"
    picker.select_option("professional")
    page.locator(".inspector").wait_for(state="visible")
    wait_for_clips(page, expected_clips)
    return {"render_and_download": rendered, "screenshots": screenshots}


def run_viewport(
    browser: Any,
    base: str,
    out: Path,
    width: int,
    height: int,
    media: Path | None,
) -> dict[str, Any]:
    label = f"{width}x{height}"
    context = browser.new_context(
        viewport={"width": width, "height": height}, device_scale_factor=1
    )
    page = context.new_page()
    console_errors: list[str] = []
    page_errors: list[str] = []
    page.on(
        "console",
        lambda msg: console_errors.append(msg.text) if msg.type == "error" else None,
    )
    page.on("pageerror", lambda exc: page_errors.append(str(exc)))
    failures: list[str] = []
    result: dict[str, Any] = {"viewport": label, "failures": failures}

    def check(condition: bool, message: str) -> None:
        if not condition:
            failures.append(message)

    try:
        assets = discover_assets(page, base)
        fixture = make_fixture(page, base, f"QA {label}", assets)
        page.goto(base + "/studio/", wait_until="domcontentloaded")
        wait_for_clips(page, 4)

        before = metrics(page)
        failures.extend(layout_problems(before, 4))
        result["before"] = {
            "clipCount": before["clipCount"],
            "timelineBody": before["timelineBody"],
            "inspector": before["inspector"],
            "docScroll": before["docScroll"],
            "timelineLabel": before["timelineLabel"],
            "screenshot": screenshot(page, out, f"ui_{label}_before.png"),
        }

        drag_id = drag_clip(page, 0, 30)
        after_drag = api_get(
            page, base, f"/api/studio/projects/{fixture['project_id']}/timeline"
        )
        dragged = clip_by_id(after_drag, drag_id)
        check(
            dragged["start_frame"] != fixture["starts"][0],
            f"drag did not move the clip (start={dragged['start_frame']})",
        )

        trim_id = trim_clip(page, 1, -20)
        after_trim = api_get(
            page, base, f"/api/studio/projects/{fixture['project_id']}/timeline"
        )
        trimmed = clip_by_id(after_trim, trim_id)
        check(
            trimmed["duration_frames"] < fixture["clip_frames"],
            f"trim did not shorten the clip (duration={trimmed['duration_frames']})",
        )

        split_clip(page, 0)
        after_split = api_get(
            page, base, f"/api/studio/projects/{fixture['project_id']}/timeline"
        )
        result["afterSplit"] = screenshot(page, out, f"ui_{label}_after.png")
        check(
            len(after_split["clips"]) == len(after_trim["clips"]) + 1,
            f"split did not add one clip ({len(after_trim['clips'])} -> "
            f"{len(after_split['clips'])})",
        )
        page.get_by_role("button", name="Undo timeline edit").click()
        wait_for_clips(page, len(after_trim["clips"]))
        page.wait_for_function("!document.querySelector('#btnRedo').disabled")
        page.keyboard.press("Control+Shift+z")
        wait_for_clips(page, len(after_split["clips"]))
        after_redo = api_get(page, base, f"/api/studio/projects/{fixture['project_id']}/timeline")
        check(after_redo["clips"] == after_split["clips"], "redo did not restore the split clips")
        check(after_redo["revision"] == after_split["revision"] + 2, "undo and redo did not advance revisions")

        page.reload(wait_until="domcontentloaded")
        wait_for_clips(page, len(after_split["clips"]))
        after_reload = api_get(
            page, base, f"/api/studio/projects/{fixture['project_id']}/timeline"
        )
        reload_metrics = metrics(page)
        failures.extend(
            layout_problems(reload_metrics, len(after_split["clips"]))
        )
        persisted_drag = clip_by_id(after_reload, drag_id)
        persisted_trim = clip_by_id(after_reload, trim_id)
        check(
            persisted_drag["start_frame"] == dragged["start_frame"],
            "dragged start frame was not persisted",
        )
        check(
            persisted_trim["duration_frames"] == trimmed["duration_frames"],
            "trimmed duration was not persisted",
        )
        check(
            len(after_reload["clips"]) == 5,
            f"expected 5 clips after reload, found {len(after_reload['clips'])}",
        )
        result["reload"] = {
            "clipCount": reload_metrics["clipCount"],
            "timelineLabel": reload_metrics["timelineLabel"],
            "layoutProblems": layout_problems(
                reload_metrics, len(after_split["clips"])
            ),
            "screenshot": screenshot(page, out, f"ui_{label}_reload.png"),
        }
        result.update(
            {
                "project": fixture["project_id"],
                "clipFrames": fixture["clip_frames"],
                "drag": {
                    "startBefore": fixture["starts"][0],
                    "startAfter": dragged["start_frame"],
                    "startPersisted": persisted_drag["start_frame"],
                },
                "trim": {
                    "durationBefore": fixture["clip_frames"],
                    "durationAfter": trimmed["duration_frames"],
                    "durationPersisted": persisted_trim["duration_frames"],
                },
                "split": {
                    "before": len(after_trim["clips"]),
                    "after": len(after_split["clips"]),
                    "persisted": len(after_reload["clips"]),
                },
            }
        )

        result["workspaces"] = check_workspaces(
            page, base, out, label, fixture["project_id"], len(after_reload["clips"])
        )

        if media is not None:
            drop = drop_media_test(page, base, out, media, label)
            result["drop"] = drop
            failures.extend(drop["failures"])
    except Exception as exc:  # noqa: BLE001 - a failed viewport is reported, not hidden
        failures.append(f"{type(exc).__name__}: {exc}")
    finally:
        context.close()

    errors = [text for text in console_errors if "favicon" not in text.lower()]
    result["errors"] = {"console": errors, "page": page_errors}
    if errors or page_errors:
        failures.extend(f"browser error: {text}" for text in errors + page_errors)
    result["passed"] = not failures
    return result


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    base = args.base.rstrip("/")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    media = Path(args.media) if args.media else None
    if media is not None and not media.is_file():
        print(f"error: --media not found: {media}", file=sys.stderr)
        return 2

    sync_playwright, import_error = load_playwright()
    if sync_playwright is None:
        print(
            "error: Playwright is not installed. Install the optional QA "
            "dependencies and the Chromium build:\n"
            "  python -m pip install -r requirements-optional.txt\n"
            "  python -m playwright install chromium\n"
            f"Details: {import_error}",
            file=sys.stderr,
        )
        return 2

    results: list[dict[str, Any]] = []
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            try:
                for width, height in DEFAULT_VIEWPORTS:
                    results.append(
                        run_viewport(browser, base, out, width, height, media)
                    )
            finally:
                browser.close()
    except Exception as exc:  # noqa: BLE001 - startup/browser failure is actionable
        print(f"error: could not run the Studio UI harness: {exc}", file=sys.stderr)
        return 2

    payload = {"base": base, "results": results}
    path = out / "ui_check.json"
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps(payload, indent=2))
    print(f"\nwrote {path}", file=sys.stderr)
    return 0 if all(item.get("passed") for item in results) else 1


if __name__ == "__main__":
    sys.exit(main())
