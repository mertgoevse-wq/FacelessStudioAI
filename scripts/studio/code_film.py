"""Code-based films rendered locally with the Higgsfield Video Engineer.

The renderer is the MIT-licensed WebGPU path tracer vendored under
``vendor/higgsfield-video-engineer``. It draws every frame from geometry and
light instead of sampling a diffusion model, so this path needs no checkpoint,
no cloud account and no model download. It does need Node 22.12+, Chrome and
the two small npm packages pinned in the vendored engine.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from studio.film_style import look as film_look
from studio.film_style import shot_prompts
from studio.service import StudioConflict, StudioNotFound, StudioService
from studio.storyboard import storyboard_shots

_ACTIVE: set[str] = set()
_ACTIVE_LOCK = threading.Lock()

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENGINE_DIR = PROJECT_ROOT / "vendor" / "higgsfield-video-engineer" / "skills" / "code-based-films" / "engine"
RENDER_SCRIPT = PROJECT_ROOT / "scripts" / "studio" / "code_film_render.mjs"
MIN_NODE = (22, 12)
MAX_SHOTS = 8
MAX_SECONDS_PER_SHOT = 12
QUALITY: dict[str, dict[str, int]] = {
    "preview": {"edge": 480, "spp": 8, "fps": 10, "max_seconds": 20},
    "standard": {"edge": 640, "spp": 20, "fps": 12, "max_seconds": 40},
    "final": {"edge": 960, "spp": 48, "fps": 15, "max_seconds": 90},
}
CHROME_PATHS = (
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "/usr/bin/google-chrome",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
)


def _node_version() -> tuple[int, int] | None:
    executable = shutil.which("node")
    if not executable:
        return None
    try:
        result = subprocess.run(
            [executable, "--version"], check=False, capture_output=True, text=True, timeout=10,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except (OSError, subprocess.SubprocessError):
        return None
    match = re.search(r"v?(\d+)\.(\d+)", result.stdout or "")
    return (int(match.group(1)), int(match.group(2))) if match else None


def _chrome() -> str | None:
    configured = os.environ.get("PT_CHROME")
    if configured and Path(configured).is_file():
        return configured
    return next((path for path in CHROME_PATHS if Path(path).is_file()), None)


def status() -> dict[str, Any]:
    """Report whether the local renderer can run, without starting Chrome."""
    node = _node_version()
    chrome = _chrome()
    dependencies = (ENGINE_DIR / "node_modules" / "puppeteer-core").is_dir()
    checks = {
        "node": {
            "ok": bool(node and node >= MIN_NODE),
            "detail": f"Node {node[0]}.{node[1]}" if node else "Node is not on PATH.",
        },
        "chrome": {
            "ok": bool(chrome),
            "detail": chrome or "Chrome or Edge was not found.",
        },
        "dependencies": {
            "ok": dependencies,
            "detail": "puppeteer-core installed." if dependencies else (
                f"Run npm ci in {ENGINE_DIR.relative_to(PROJECT_ROOT)}."
            ),
        },
        "renderer": {
            "ok": RENDER_SCRIPT.is_file() and ENGINE_DIR.is_dir(),
            "detail": "Vendored path tracer found." if ENGINE_DIR.is_dir() else "Vendored engine is missing.",
        },
    }
    available = all(item["ok"] for item in checks.values())
    reason = "" if available else next(
        item["detail"] for item in checks.values() if not item["ok"]
    )
    return {
        "id": "code",
        "label": "Higgsfield code film (local GPU)",
        "available": available,
        "reason": reason,
        "engine": str(ENGINE_DIR.relative_to(PROJECT_ROOT)),
        "node": f"{node[0]}.{node[1]}" if node else None,
        "chrome": chrome,
        "checks": checks,
        "qualities": list(QUALITY),
        "license": "MIT, higgsfield-video-engineer",
    }


def quality(key: str | None) -> dict[str, int]:
    return QUALITY.get((key or "").strip(), QUALITY["preview"])


def canvas(width: int, height: int, edge: int) -> tuple[int, int]:
    """Fit the project canvas to an even, renderer-friendly longest edge."""
    if min(width, height) < 2:
        raise StudioConflict("The project canvas is invalid.")
    scale = edge / max(width, height)
    return (
        max(64, round(width * scale / 2) * 2),
        max(64, round(height * scale / 2) * 2),
    )


def prompt_model(look: str) -> str:
    return f"code film ({look})"


def build_spec(
    shots: list[tuple[str, float]],
    *,
    width: int,
    height: int,
    fps: int,
    look: str,
    quality_key: str,
    seed: int,
    palette: list[str] | None = None,
    sources: list[str] | None = None,
    tail_seconds: float = 0.0,
) -> dict[str, Any]:
    preset = quality(quality_key)
    render_width, render_height = canvas(width, height, preset["edge"])
    render_fps = min(preset["fps"], max(2, fps))
    entries = []
    for index, (text, duration) in enumerate(shots[:MAX_SHOTS], 1):
        seconds = min(MAX_SECONDS_PER_SHOT, max(1.0, float(duration)))
        render_seconds = min(MAX_SECONDS_PER_SHOT + 2.0, seconds + max(0.0, tail_seconds))
        entries.append({
            "index": index,
            "text": text,
            "source": (sources[index - 1] if sources and index <= len(sources) else text),
            "seconds": round(seconds, 3),
            "renderSeconds": round(render_seconds, 3),
            "frames": max(2, round(render_seconds * render_fps)),
        })
    if not entries:
        raise StudioConflict("The draft has no saved shot plan.")
    return {
        "width": render_width,
        "height": render_height,
        "spp": preset["spp"],
        "maxSeconds": preset["max_seconds"],
        "renderFps": render_fps,
        "outputFps": max(2, min(60, fps)),
        "look": look,
        "seed": seed,
        "palette": palette or [],
        "shots": entries,
    }


def _run_renderer(spec: dict[str, Any], directory: Path, on_progress: Callable[[str], None]) -> None:
    spec_path = directory / "film.json"
    frames_dir = directory / "frames"
    spec_path.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
    frames_dir.mkdir(parents=True, exist_ok=True)
    executable = shutil.which("node")
    if not executable:
        raise StudioConflict("Code film needs Node 22.12 or newer on PATH.")
    environment = dict(os.environ)
    if chrome := _chrome():
        environment.setdefault("PT_CHROME", chrome)
    frames = sum(shot["frames"] for shot in spec["shots"])
    budget = 240 + frames * spec["maxSeconds"] * 1.5
    started = time.monotonic()
    try:
        process = subprocess.Popen(
            [executable, str(RENDER_SCRIPT), str(spec_path), str(frames_dir)],
            cwd=str(PROJECT_ROOT), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace", bufsize=1,
            env=environment, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except OSError as error:
        raise StudioConflict(f"Code film could not start its renderer ({type(error).__name__}).") from error
    tail: list[str] = []
    try:
        assert process.stdout is not None
        for line in process.stdout:
            text = line.strip()
            if not text:
                continue
            tail.append(text)
            tail = tail[-12:]
            if text.startswith("FRAME "):
                on_progress(text)
            elif text.startswith("[pt] pipelines compiled"):
                on_progress("Shader pipelines compiled; rendering frames.")
            if time.monotonic() - started > budget:
                process.kill()
                raise StudioConflict(
                    "Code film exceeded its local render budget. Render fewer seconds per shot "
                    "or use the preview quality."
                )
        code = process.wait(timeout=30)
    except subprocess.TimeoutExpired as error:
        process.kill()
        raise StudioConflict("Code film stopped responding while closing its renderer.") from error
    finally:
        if process.poll() is None:
            process.kill()
    if code != 0:
        detail = next((line for line in reversed(tail) if "error" in line.lower()), tail[-1] if tail else "")
        raise StudioConflict(
            "Code film failed to render." + (f" {detail[:200]}" if detail else "")
        )
    expected = sum(shot["frames"] for shot in spec["shots"])
    found = len(list(frames_dir.glob("s*_f*.png")))
    if found < expected:
        raise StudioConflict(
            f"Code film rendered {found} of {expected} frames. Check the local Chrome GPU log."
        )
    on_progress(f"Rendered {found} frames.")


def _encode_shot(
    frames_dir: Path, shot: dict[str, Any], output: Path, *, render_fps: int,
    output_fps: int, interpolate: bool,
) -> None:
    source = str(frames_dir / f"s{shot['index']:02d}_f%04d.png")
    # Encode the source tail too; the timeline places only ``seconds`` and
    # can stretch a clip into the tail when the voiceover is longer.
    out_frames = max(2, round(shot.get("renderSeconds", shot["seconds"]) * output_fps))
    filters = []
    if interpolate and output_fps != render_fps:
        filters.append(
            f"minterpolate=fps={output_fps}:mi_mode=mci:mc_mode=aobmc:vsbmc=1"
        )
    elif output_fps != render_fps:
        filters.append(f"fps={output_fps}")
    command = [
        "ffmpeg", "-v", "error", "-nostdin", "-y", "-framerate", str(render_fps),
        "-i", source, "-frames:v", str(out_frames),
    ]
    if filters:
        command += ["-vf", ",".join(filters)]
    command += [
        "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output),
    ]
    try:
        result = subprocess.run(
            command, check=False, capture_output=True, text=True, timeout=300,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except (OSError, subprocess.SubprocessError) as error:
        raise StudioConflict(f"FFmpeg could not encode shot {shot['index']:02d}.") from error
    if result.returncode != 0 or not output.is_file():
        raise StudioConflict(
            f"FFmpeg could not encode shot {shot['index']:02d}: "
            + ((result.stderr or "").strip().splitlines() or ["no detail"])[-1][:180]
        )


def render_storyboard(
    studio: StudioService,
    project_id: str,
    shot_plan: str,
    revision: int,
    *,
    width: int,
    height: int,
    fps: int,
    look: str,
    quality_key: str = "preview",
    seed: int = 2026,
    palette: list[str] | None = None,
    label: str = "Code film",
    on_event: Callable[[str, str], None] | None = None,
) -> dict[str, Any]:
    """Run one code-film render per project at a time."""
    with _ACTIVE_LOCK:
        if project_id in _ACTIVE:
            raise StudioConflict("A code film is already rendering for this project.")
        _ACTIVE.add(project_id)
    try:
        return _render_storyboard(
            studio, project_id, shot_plan, revision, width=width, height=height,
            fps=fps, look=look, quality_key=quality_key, seed=seed, palette=palette,
            label=label, on_event=on_event,
        )
    finally:
        with _ACTIVE_LOCK:
            _ACTIVE.discard(project_id)


def _render_storyboard(
    studio: StudioService,
    project_id: str,
    shot_plan: str,
    revision: int,
    *,
    width: int,
    height: int,
    fps: int,
    look: str,
    quality_key: str = "preview",
    seed: int = 2026,
    palette: list[str] | None = None,
    label: str = "Code film",
    on_event: Callable[[str, str], None] | None = None,
) -> dict[str, Any]:
    """Render one code-film clip per shot and place them on an empty timeline."""
    stub = os.environ.get("FACELESS_STUB_CODE_FILM") == "1"
    if not stub:
        report = status()
        if not report["available"]:
            raise StudioConflict(report["reason"] or "The local code-film renderer is unavailable.")
    shots = storyboard_shots(shot_plan)[:MAX_SHOTS]
    if not shots:
        raise StudioConflict("The draft has no saved shot plan.")
    timeline = studio.timeline(project_id)
    if timeline["revision"] != revision or timeline["clips"]:
        raise StudioConflict("Open an empty sequence at its latest revision to build the film.")
    prompts = shot_prompts(
        [text for text, _duration in shots],
        width=width, height=height, look_key=look,
        model=prompt_model(look),
    )
    spec = build_spec(
        [(prompt.text, duration) for prompt, (_text, duration) in zip(prompts, shots)],
        width=width, height=height, fps=fps, look=look,
        quality_key=quality_key, seed=seed, palette=palette,
        sources=[text for text, _duration in shots],
        # A short source tail lets a longer local voice stretch the picture
        # proportionally instead of trimming the narration and failing the run.
        tail_seconds=1.0,
    )
    event = on_event or (lambda _kind, _message: None)
    imported: list[str] = []
    placed: list[tuple[str, int]] = []
    assets: list[dict[str, Any]] = []
    event("film_stage", f"Code film renders {len(spec['shots'])} shot(s) at {spec['width']}×{spec['height']}.")
    try:
        if stub:
            with tempfile.TemporaryDirectory(prefix="faceless-code-film-stub-") as temporary:
                directory = Path(temporary)
                colors = palette or list(film_look(look)["palette"])
                for shot in spec["shots"]:
                    output = directory / f"shot-{shot['index']:02d}.mp4"
                    color = colors[(shot["index"] - 1) % len(colors)].lstrip("#")
                    result = subprocess.run(
                        [
                            "ffmpeg", "-v", "error", "-nostdin", "-y", "-f", "lavfi",
                            "-i", f"color=c=0x{color}:s={spec['width']}x{spec['height']}:d={shot.get('renderSeconds', shot['seconds'])}:r={spec['renderFps']}",
                            "-frames:v", str(shot["frames"]), "-an", "-c:v", "libx264",
                            "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(output),
                        ],
                        check=False, capture_output=True, timeout=120,
                        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                    )
                    if result.returncode != 0 or not output.is_file():
                        raise StudioConflict("Stub code film could not create its fixture clip.")
                    asset = studio.import_asset(output, f"{label} stub {shot['index']:02d}.mp4")
                    imported.append(asset["asset_id"])
                    out_frames = max(2, round(shot["seconds"] * spec["outputFps"]))
                    placed.append((asset["asset_id"], out_frames))
                    assets.append({"asset_id": asset["asset_id"], "frames": out_frames, "prompt": shot["text"]})
                result = studio.place_storyboard(project_id, revision, placed)
                return {
                    **result, "engine": "code", "look": look, "quality": quality_key,
                    "width": spec["width"], "height": spec["height"],
                    "render_fps": spec["renderFps"], "assets": assets, "stub": True,
                }
        with tempfile.TemporaryDirectory(prefix="faceless-code-film-") as temporary:
            directory = Path(temporary)
            _run_renderer(
                spec, directory,
                lambda message: event("film_stage", message),
            )
            frames_dir = directory / "frames"
            for shot in spec["shots"]:
                output = directory / f"shot-{shot['index']:02d}.mp4"
                _encode_shot(
                    frames_dir, shot, output,
                    render_fps=spec["renderFps"], output_fps=spec["outputFps"],
                    interpolate=quality_key != "preview",
                )
                asset = studio.import_asset(
                    output, f"{label} {shot['index']:02d} - {shot.get('source', shot['text'])[:54]}.mp4",
                )
                imported.append(asset["asset_id"])
                out_frames = max(2, round(shot["seconds"] * spec["outputFps"]))
                placed.append((asset["asset_id"], out_frames))
                assets.append({"asset_id": asset["asset_id"], "frames": out_frames, "prompt": shot["text"]})
                event(
                    "film_stage",
                    f"Shot {shot['index']:02d} encoded ({out_frames} frames) and imported.",
                )
            result = studio.place_storyboard(project_id, revision, placed)
            event("film_stage", f"Code film placed {len(placed)} shot(s) on the timeline.")
            return {
                **result,
                "engine": "code",
                "look": look,
                "quality": quality_key,
                "width": spec["width"],
                "height": spec["height"],
                "render_fps": spec["renderFps"],
                "assets": assets,
            }
    except Exception:
        for asset_id in imported:
            try:
                studio.delete_asset(asset_id)
            except (StudioConflict, StudioNotFound, OSError):
                pass
        raise
