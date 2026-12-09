from __future__ import annotations

from pathlib import Path

import pytest
from studio.flow_browser import FlowBrowser, _allowed
from studio.service import StudioConflict


class RecordingStudio:
    def __init__(self, target: Path) -> None:
        self.target = target
        self.imported: list[tuple[str, str]] = []

    def import_asset(self, path: Path | str, name: str) -> dict:
        source = Path(path)
        self.imported.append((str(source), name))
        return {
            "asset_id": "asset_0123456789ab",
            "name": name,
            "duration_s": 3.0,
            "kind": "video",
        }


def test_flow_allowlist_keeps_the_browser_on_google_flow() -> None:
    assert _allowed("https://labs.google/fx/tools/flow")
    assert _allowed("https://flow.google.com/")
    assert _allowed("https://accounts.google.com/signin")
    assert not _allowed("https://example.com/")
    assert not _allowed("javascript:alert(1)")
    assert not _allowed("not a url")


def test_flow_start_rejects_a_non_google_url(tmp_path) -> None:
    studio = RecordingStudio(tmp_path)
    browser = FlowBrowser(studio)  # type: ignore[arg-type]
    with pytest.raises(StudioConflict, match="Google Flow"):
        browser.start(headless=True, url="https://example.com/")


def test_flow_status_reports_playwright_and_the_loopback_profile(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("FACELESS_DATA_DIR", str(tmp_path / "data"))
    browser = FlowBrowser(RecordingStudio(tmp_path))  # type: ignore[arg-type]
    report = browser.status()
    assert report["available"] is True
    assert report["running"] is False
    assert report["download_dir"].endswith("flow-downloads")
    assert report["note"].startswith("Google Flow has no agent API")


def test_flow_import_takes_the_newest_download(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("FACELESS_DATA_DIR", str(tmp_path / "data"))
    studio = RecordingStudio(tmp_path)
    browser = FlowBrowser(studio)  # type: ignore[arg-type]
    browser.download_dir = tmp_path / "downloads"
    browser.download_dir.mkdir()
    older = browser.download_dir / "older.mp4"
    newer = browser.download_dir / "newer.webm"
    older.write_bytes(b"old")
    newer.write_bytes(b"new")
    older.touch()
    newer.touch()
    result = browser.import_latest()
    assert result["source"] == "newer.webm"
    assert studio.imported[0][1] == "newer.webm"
    assert result["asset"]["asset_id"] == "asset_0123456789ab"


def test_flow_import_reports_a_missing_download(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("FACELESS_DATA_DIR", str(tmp_path / "data"))
    browser = FlowBrowser(RecordingStudio(tmp_path))  # type: ignore[arg-type]
    browser.download_dir = tmp_path / "empty"
    browser.download_dir.mkdir()
    with pytest.raises(StudioConflict, match="No Flow download"):
        browser.import_latest()
