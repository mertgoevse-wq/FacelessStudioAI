"""VIDEO.md v1 export from native REA analysis + validation via upstream.

The exporter writes only measured/known fields from the native analysis and
marks heuristic production-method classification with ``~``. It never invents
camera, character or scene data that was not measured.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
from pathlib import Path
from typing import Any

import yaml
from integrations.rea_upstream import validate_video_md
from version import VERSION

MADE_MAP = {
    "programmatic_motion_graphics": "code_render",
    "live_action_or_ai_video": "unknown",
    "unknown": "unknown",
}


def _slug(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    if not slug:
        raise ValueError("video_id ergibt keinen gültigen VIDEO.md-Namen.")
    return slug[:64].rstrip("-")


def _front_matter(payload: dict[str, Any]) -> str:
    body = yaml.safe_dump(payload, allow_unicode=True, sort_keys=False, default_flow_style=False)
    return f"---\n{body}---\n"


def _description(analysis: dict[str, Any]) -> str:
    interp = analysis.get("interpretation") or {}
    label = interp.get("label", "unknown")
    reasons = "; ".join(str(item) for item in (interp.get("reasons") or [])[:4])
    text = f"Native REA analysis. Production-method guess (heuristic): {label}."
    if reasons:
        text += f" Evidence: {reasons}."
    return text[:1024]


def _timeline_line(shot: dict[str, Any], analysis: dict[str, Any]) -> str:
    interp = analysis.get("interpretation") or {}
    made = MADE_MAP.get(str(interp.get("label")), "unknown")
    confidence = str(interp.get("confidence", "unknown"))
    duration = float(shot["end_s"]) - float(shot["start_s"])
    # Keys must be lowercase words; values may not contain separators.
    return (
        f"#{int(shot['index']):02d} {float(shot['start_s']):.3f}-{float(shot['end_s']):.3f}"
        f" | story measured shot duration {duration:.3f}s"
        f" | made~ {made} {confidence}"
    )


def export_video_md(
    analysis_path: str | Path,
    output_dir: str | Path,
    *,
    copy_keyframes: bool = True,
) -> dict[str, Any]:
    """Create a conforming VIDEO.md v1 package from a native analysis JSON."""
    analysis_file = Path(analysis_path).expanduser().resolve()
    analysis = json.loads(analysis_file.read_text(encoding="utf-8"))
    if not isinstance(analysis, dict) or not analysis.get("shots"):
        raise ValueError("Analyse enthält keine Shots.")
    root = Path(output_dir).expanduser().resolve()
    if root.exists():
        shutil.rmtree(root)
    (root / "video" / "shots").mkdir(parents=True)
    (root / "shots").mkdir(parents=True)

    video_id = _slug(str(analysis.get("video_id") or analysis_file.parent.name))
    meta = analysis.get("meta") or {}
    shots = sorted(analysis["shots"], key=lambda item: int(item["index"]))
    duration = float(meta.get("duration_s") or shots[-1]["end_s"])
    source_name = Path(str(analysis.get("source") or "source.mp4")).name
    source_path = analysis_file.parents[2] / "productions" / source_name
    source_sha = (
        hashlib.sha256(source_path.read_bytes()).hexdigest() if source_path.is_file() else None
    )

    source: dict[str, Any] = {"file": source_name, "duration": round(duration, 3)}
    if source_sha:
        source["sha256"] = source_sha
    if meta.get("size_bytes"):
        source["bytes"] = int(meta["size_bytes"])
    if meta.get("width") and meta.get("height"):
        source["size"] = f"{int(meta['width'])}x{int(meta['height'])}"
    if meta.get("fps"):
        source["fps"] = float(meta["fps"])
    if meta.get("width") and meta.get("height"):
        source["aspect"] = "9:16" if int(meta["height"]) > int(meta["width"]) else "16:9"

    card = {
        "videomd": 1,
        "name": video_id,
        "description": _description(analysis),
        "source": source,
        "shots": len(shots),
        "lang": "de",
        "generator": {"name": "faceless-studio-ai", "version": VERSION},
    }
    map_lines = [
        "video/timeline.md | 0 | Timeline: measured shot boundaries",
    ]
    keyframe_map: list[str] = []
    for shot in shots:
        index = int(shot["index"])
        filename = f"{index:02d}.md"
        map_lines.append(f"video/shots/{filename} | 0 | Shot {index}: measured timing")
        shot_payload: dict[str, Any] = {
            "videomd": 1,
            "part": "shot",
            "shot": index,
            "time": [round(float(shot["start_s"]), 3), round(float(shot["end_s"]), 3)],
            "tokens": 0,
        }
        keyframe = shot.get("keyframe")
        if copy_keyframes and keyframe:
            source_frame = analysis_file.parent / str(keyframe)
            if source_frame.is_file():
                target = root / "shots" / f"shot_{index:02d}.jpg"
                shutil.copy2(source_frame, target)
                shot_payload["frames"] = {"first": f"shots/{target.name}"}
                keyframe_map.append(f"shots/{target.name}")
        (root / "video" / "shots" / filename).write_text(
            _front_matter(shot_payload)
            + f"\n# Shot {index}\n\nMeasured interval {shot_payload['time'][0]}–{shot_payload['time'][1]} s.\n",
            encoding="utf-8",
        )
    if keyframe_map:
        map_lines.append("shots/ | - | Measured keyframes")

    timeline = {
        "videomd": 1,
        "part": "timeline",
        "shots": len(shots),
        "tokens": 0,
    }
    timeline_body = "\n".join(_timeline_line(shot, analysis) for shot in shots)
    (root / "video" / "timeline.md").write_text(
        _front_matter(timeline)
        + "\n# Timeline\n\n"
        + "```videomd-timeline\n"
        + timeline_body
        + "\n```\n",
        encoding="utf-8",
    )
    (root / "VIDEO.md").write_text(
        _front_matter(card)
        + f"\n# {video_id}\n\n"
        + "Exported from measured native REA analysis. Heuristic classification is marked with `~`.\n\n"
        + "```videomd-map\n"
        + "\n".join(map_lines)
        + "\n```\n",
        encoding="utf-8",
    )
    result = validate_video_md(root)
    if not result["ok"]:
        raise ValueError("Exportiertes VIDEO.md ist nicht konform: " + "; ".join(result["errors"]))
    return {
        "package": str(root),
        "validation": result,
        "shots": len(shots),
        "source_sha256": source_sha,
    }
