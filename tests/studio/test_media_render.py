"""Real media timeline render tests.

These tests decode the rendered MP4 and measure pixels and loudness. They do
not accept a file's existence as proof of a dissolve or a gain change.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import time
from pathlib import Path

import pytest
from studio.service import StudioService


def _import(service: StudioService, source: Path, tmp_path: Path) -> dict:
    copy = tmp_path / f"upload_{source.name}"
    shutil.copy2(source, copy)
    return service.import_asset(copy, source.name)


def _wait(service: StudioService, render_id: str, timeout: float = 120) -> dict:
    deadline = time.time() + timeout
    current: dict = {}
    while time.time() < deadline:
        current = service.get_render(render_id)
        if current["status"] in {"done", "failed"}:
            return current
        time.sleep(0.2)
    raise AssertionError(f"Render wurde nicht fertig: {current}")


def _render(service: StudioService, project_id: str) -> dict:
    render = service.start_render(project_id)
    current = _wait(service, render["id"])
    assert current["status"] == "done", current.get("error")
    return current


def _rgb_at(video: Path, seconds: float) -> tuple[float, float, float]:
    completed = subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-loglevel", "error",
            "-ss", str(seconds), "-i", str(video),
            "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
        ],
        capture_output=True,
        check=False,
    )
    assert completed.returncode == 0, completed.stderr[-500:]
    data = completed.stdout
    assert data, f"Kein Frame bei {seconds}s"
    count = len(data) // 3
    return (
        sum(data[0::3]) / count,
        sum(data[1::3]) / count,
        sum(data[2::3]) / count,
    )


def _mean_volume(video: Path, start: float | None = None, duration: float | None = None) -> float:
    command = ["ffmpeg", "-hide_banner"]
    if start is not None:
        command += ["-ss", str(start)]
    if duration is not None:
        command += ["-t", str(duration)]
    command += ["-i", str(video), "-af", "volumedetect", "-f", "null", "-"]
    completed = subprocess.run(command, capture_output=True, text=True, check=False)
    match = re.search(r"mean_volume:\s*(-?[\d.]+) dB", completed.stderr)
    assert match, completed.stderr[-800:]
    return float(match.group(1))


def _project(service: StudioService, title: str) -> tuple[dict, dict]:
    project = service.create_project(title, width=320, height=180, fps=30)
    timeline = service.timeline(project["id"])
    tracks = {track["track_type"]: track["track_id"] for track in timeline["tracks"]}
    return project, tracks


def test_dissolve_renders_blended_frames_and_ripples_timeline(tmp_path, generated_media):
    service = StudioService(
        tmp_path / "studio.db", media_dir=tmp_path / "media", render_dir=tmp_path / "renders"
    )
    red = _import(service, generated_media["red"], tmp_path)
    blue = _import(service, generated_media["blue"], tmp_path)
    project, tracks = _project(service, "Dissolve")
    first = service.add_clip(project["id"], tracks["video"], red["asset_id"], 0, 60)
    second = service.add_clip(project["id"], tracks["video"], blue["asset_id"], 60, 60)
    service.add_transition(project["id"], first["clip_id"], second["clip_id"], "dissolve", 12)

    current = _render(service, project["id"])
    meta = current["meta"]

    assert meta["duration_s"] == pytest.approx(3.6, abs=0.08)
    assert meta["collapsed_frames"] == 12
    assert meta["transitions"] == 1
    assert meta["plan"]["transitions"][0]["frames"] == 12
    assert (Path(meta["path"]).parent / meta["plan_file"]).is_file()

    video = Path(meta["path"])
    before = _rgb_at(video, 1.5)
    middle = _rgb_at(video, 1.8)
    after = _rgb_at(video, 2.2)
    assert before[0] > 180 and before[2] < 50, before
    assert middle[0] > 60 and middle[2] > 60, middle
    assert after[2] > 180 and after[0] < 50, after


def test_audio_gain_changes_measured_loudness(tmp_path, generated_media):
    service = StudioService(
        tmp_path / "studio.db", media_dir=tmp_path / "media", render_dir=tmp_path / "renders"
    )
    tone = _import(service, generated_media["tone"], tmp_path)
    loud_project, loud_tracks = _project(service, "Gain 0")
    service.add_clip(loud_project["id"], loud_tracks["audio"], tone["asset_id"], 0, 30, gain_db=0)
    quiet_project, quiet_tracks = _project(service, "Gain -20")
    service.add_clip(
        quiet_project["id"], quiet_tracks["audio"], tone["asset_id"], 0, 30, gain_db=-20
    )

    loud = _render(service, loud_project["id"])
    quiet = _render(service, quiet_project["id"])

    assert loud["meta"]["audio"] is True
    assert set(loud["meta"]["gains_db"]) == {0.0}
    assert set(quiet["meta"]["gains_db"]) == {-20.0}
    difference = _mean_volume(Path(loud["meta"]["path"])) - _mean_volume(Path(quiet["meta"]["path"]))
    assert 15.0 <= difference <= 25.0, difference


def test_audio_clip_start_delays_sound_on_the_timeline(tmp_path, generated_media):
    service = StudioService(
        tmp_path / "studio.db", media_dir=tmp_path / "media", render_dir=tmp_path / "renders"
    )
    red = _import(service, generated_media["red"], tmp_path)
    tone = _import(service, generated_media["tone"], tmp_path)
    project, tracks = _project(service, "Delayed audio")
    service.add_clip(project["id"], tracks["video"], red["asset_id"], 0, 60)
    service.add_clip(
        project["id"], tracks["audio"], tone["asset_id"], 30, 30, gain_db=-6
    )

    current = _render(service, project["id"])
    meta = current["meta"]
    assert meta["plan"]["audio_segments"][0]["output_start"] == 30
    video = Path(meta["path"])

    before = _mean_volume(video, 0.1, 0.6)
    after = _mean_volume(video, 1.2, 0.6)
    assert before < -55.0, before
    assert after > -40.0, after


def test_source_in_point_selects_later_media_frames(tmp_path, generated_media):
    service = StudioService(
        tmp_path / "studio.db", media_dir=tmp_path / "media", render_dir=tmp_path / "renders"
    )
    clip_media = _import(service, generated_media["red_blue"], tmp_path)
    project, tracks = _project(service, "In-Point")
    service.add_clip(project["id"], tracks["video"], clip_media["asset_id"], 0, 30, source_in_frame=0)
    service.add_clip(
        project["id"], tracks["video"], clip_media["asset_id"], 30, 30, source_in_frame=30
    )

    current = _render(service, project["id"])
    video = Path(current["meta"]["path"])

    first = _rgb_at(video, 0.5)
    second = _rgb_at(video, 1.5)
    assert first[0] > 180 and first[2] < 50, first
    assert second[2] > 180 and second[0] < 50, second


def test_upper_video_track_overlays_lower_track(tmp_path, generated_media):
    service = StudioService(
        tmp_path / "studio.db", media_dir=tmp_path / "media", render_dir=tmp_path / "renders"
    )
    red = _import(service, generated_media["red"], tmp_path)
    blue = _import(service, generated_media["blue"], tmp_path)
    project, tracks = _project(service, "Overlay")
    service.add_clip(project["id"], tracks["video"], red["asset_id"], 0, 60)
    overlay_track = service.add_track(project["id"], "video", "V2 — Overlay")["track_id"]
    service.add_clip(project["id"], overlay_track, blue["asset_id"], 0, 30)

    current = _render(service, project["id"])
    video = Path(current["meta"]["path"])

    overlaid = _rgb_at(video, 0.5)
    uncovered = _rgb_at(video, 1.5)
    assert overlaid[2] > 180 and overlaid[0] < 50, overlaid
    assert uncovered[0] > 180 and uncovered[2] < 50, uncovered


def test_still_image_clip_renders_for_its_duration(tmp_path, generated_media):
    service = StudioService(
        tmp_path / "studio.db", media_dir=tmp_path / "media", render_dir=tmp_path / "renders"
    )
    still = _import(service, generated_media["still"], tmp_path)
    project, tracks = _project(service, "Still")
    service.add_clip(project["id"], tracks["video"], still["asset_id"], 0, 45)

    current = _render(service, project["id"])
    video = Path(current["meta"]["path"])

    assert current["meta"]["duration_s"] == pytest.approx(1.5, abs=0.08)
    green = _rgb_at(video, 0.5)
    assert green[1] > 100 and green[0] < 40, green


def test_clip_beyond_media_duration_is_rejected(tmp_path, generated_media):
    from studio.service import StudioConflict

    service = StudioService(
        tmp_path / "studio.db", media_dir=tmp_path / "media", render_dir=tmp_path / "renders"
    )
    tone = _import(service, generated_media["tone"], tmp_path)
    project, tracks = _project(service, "Bounds")
    with pytest.raises(StudioConflict, match="überschreitet"):
        service.add_clip(project["id"], tracks["audio"], tone["asset_id"], 0, 5000)
