"""Contract tests for the tracked Studio UI QA harness.

These tests do not launch a browser and do not require Playwright to be
installed. The actual smoke run needs a server, media, FFmpeg and Chromium; see
``scripts/qa/README.md``.
"""

from __future__ import annotations

import builtins
import importlib.util
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HARNESS = ROOT / "scripts" / "qa" / "studio_ui_check.py"
FIXTURES = ROOT / "scripts" / "qa" / "make_fixtures.py"


def _load_harness():
    spec = importlib.util.spec_from_file_location("studio_ui_check", HARNESS)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_harness_is_tracked_and_has_default_viewports():
    module = _load_harness()

    assert HARNESS.is_file()
    assert module.DEFAULT_VIEWPORTS == (
        (1280, 720),
        (1366, 768),
        (1920, 1080),
    )
    args = module.parse_args([])
    assert args.base.startswith("http://127.0.0.1:")
    assert Path(args.out).parts[-2:] == (".tmp", "qa")


def test_harness_has_no_hardcoded_asset_ids():
    source = HARNESS.read_text(encoding="utf-8")

    # Asset IDs are opaque and must be discovered from /api/studio/assets.
    assert not re.search(r"asset_[0-9a-f]{12}", source)
    assert "asset_f38c76cc78d2" not in source


def test_module_imports_without_playwright(monkeypatch):
    module = _load_harness()
    real_import = builtins.__import__

    def blocked(name, *args, **kwargs):
        if name == "playwright" or name.startswith("playwright."):
            raise ImportError("playwright intentionally unavailable")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", blocked)
    loader, error = module.load_playwright()

    assert loader is None
    assert "playwright" in (error or "").lower()


def test_fixture_generator_is_tracked_and_creates_three_videos():
    assert FIXTURES.is_file()
    spec = importlib.util.spec_from_file_location("make_fixtures", FIXTURES)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    assert len(module.VIDEOS) == 3
    args = module.parse_args([])
    assert args.base.startswith("http://127.0.0.1:")
    assert Path(args.work) == Path(".tmp/qa_fixtures")


def test_cli_accepts_optional_media_and_custom_base():
    module = _load_harness()
    args = module.parse_args(
        ["--base", "http://127.0.0.1:9000", "--media", "clip.mp4"]
    )

    assert args.base == "http://127.0.0.1:9000"
    assert args.media == "clip.mp4"
