"""Deterministic output QC in the spirit of unslop-anything.

The studio ships pictures, not a settings screen, so the checks are the ones
that survive into the file: no dead black or frozen stretches, a real audio
bed when narration was requested, and copy that does not read like generated
marketing. The rules are local, fast and explainable; no model is called.
"""

from __future__ import annotations

import json
import re
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from studio.film_style import SLOP_PHRASES

FFMPEG_TIMEOUT = 150
GENERIC_ERRORS = ("oops", "something went wrong", "an error occurred")
UNVERIFIED_CLAIM = re.compile(
    r"\b(?:trusted by|used by|join(?:ed)? by)\s+[\d.,]+\s*(?:k|m|million|thousand)?\+?",
    re.IGNORECASE,
)
PERCENT_CLAIM = re.compile(r"\b\d{1,3}(?:[.,]\d+)?\s*%\s*(?:faster|better|more|fewer|higher)", re.IGNORECASE)
STAT_TILE = re.compile(r"\b\d{1,3}(?:[.,]\d+)?\s*(?:x|×)\s*(?:faster|better|more)", re.IGNORECASE)


@dataclass(frozen=True)
class Finding:
    rule: str
    severity: str
    message: str
    where: str = "copy"

    def as_dict(self) -> dict[str, str]:
        return asdict(self)


def copy_findings(text: str) -> list[Finding]:
    """Flag generated-marketing copy in anything a viewer will read or hear."""
    lowered = (text or "").lower()
    findings: list[Finding] = []
    for phrase in SLOP_PHRASES:
        if phrase in lowered:
            findings.append(Finding(
                "slop-copy", "noticeable",
                f"“{phrase}” is stock generated copy. Say the concrete thing instead.",
            ))
    for phrase in GENERIC_ERRORS:
        if phrase in lowered:
            findings.append(Finding(
                "generic-error", "critical",
                f"“{phrase}” hides what failed. Name the failed step and the next action.",
            ))
    for match in UNVERIFIED_CLAIM.finditer(text or ""):
        findings.append(Finding(
            "unverified-claim", "critical",
            f"“{match.group(0)}” is a claim nobody measured. Remove it or cite the source.",
        ))
    for match in PERCENT_CLAIM.finditer(text or ""):
        findings.append(Finding(
            "unverified-claim", "noticeable",
            f"“{match.group(0)}” is an unmeasured performance claim.",
        ))
    for match in STAT_TILE.finditer(text or ""):
        findings.append(Finding(
            "invented-stat", "noticeable",
            f"“{match.group(0)}” reads like an invented stat tile.",
        ))
    # Three or more em dashes in one paragraph is the tell, not one dash.
    for paragraph in re.split(r"\n\s*\n", text or ""):
        if paragraph.count("—") >= 3:
            findings.append(Finding(
                "em-dash-pileup", "minor",
                "Three or more em dashes in one block. Use a period or a comma.",
            ))
    seen: set[tuple[str, str]] = set()
    unique: list[Finding] = []
    for finding in findings:
        key = (finding.rule, finding.message)
        if key not in seen:
            seen.add(key)
            unique.append(finding)
    return unique


def _run(args: list[str], timeout: int = FFMPEG_TIMEOUT) -> tuple[bool, str]:
    try:
        result = subprocess.run(
            args, check=False, capture_output=True, text=True, timeout=timeout,
            encoding="utf-8", errors="replace",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except (OSError, subprocess.SubprocessError) as error:
        return False, f"{type(error).__name__}: {error}"
    return result.returncode == 0, (result.stderr or "") + (result.stdout or "")


def probe(path: Path | str) -> dict[str, Any]:
    ok, output = _run([
        "ffprobe", "-v", "error", "-print_format", "json",
        "-show_format", "-show_streams", str(path),
    ], timeout=30)
    if not ok:
        raise ValueError("ffprobe could not read the film.")
    data = json.loads(output)
    streams = data.get("streams") or []
    video = next((item for item in streams if item.get("codec_type") == "video"), None)
    audio = next((item for item in streams if item.get("codec_type") == "audio"), None)
    if video is None:
        raise ValueError("The film has no video stream.")
    rate = str(video.get("avg_frame_rate") or "0/1")
    try:
        num, den = (int(part) for part in rate.split("/", 1))
        fps = round(num / den, 3) if den else 0.0
    except (ValueError, ZeroDivisionError):
        fps = 0.0
    return {
        "duration_s": round(float(data.get("format", {}).get("duration") or 0), 3),
        "width": int(video.get("width") or 0),
        "height": int(video.get("height") or 0),
        "fps": fps,
        "video_codec": video.get("codec_name"),
        "audio_codec": audio.get("codec_name") if audio else None,
        "has_audio": audio is not None,
        "bytes": int(data.get("format", {}).get("size") or 0),
    }


def black_ranges(path: Path | str, *, min_duration: float = 0.25) -> list[tuple[float, float]] | None:
    """Return black stretches, [] for a clean scan, None when the scan failed."""
    ok, output = _run([
        "ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-an",
        "-vf", f"blackdetect=d={min_duration}:pix_th=0.10", "-f", "null", "-",
    ])
    if not ok:
        return None
    return [
        (round(float(start), 3), round(float(end), 3))
        for start, end in re.findall(r"black_start:([\d.]+)\s+black_end:([\d.]+)", output)
    ]


def freeze_ranges(path: Path | str, *, min_duration: float = 1.0) -> list[tuple[float, float]] | None:
    """Return frozen stretches, [] for a clean scan, None when the scan failed."""
    ok, output = _run([
        "ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-an",
        "-vf", f"freezedetect=n=0.003:d={min_duration}", "-f", "null", "-",
    ])
    if not ok:
        return None
    starts = [float(value) for value in re.findall(r"freeze_start:\s*([\d.]+)", output)]
    ends = [float(value) for value in re.findall(r"freeze_end:\s*([\d.]+)", output)]
    return [
        (round(start, 3), round(ends[index] if index < len(ends) else start + min_duration, 3))
        for index, start in enumerate(starts)
    ]


def loudness(path: Path | str) -> dict[str, float] | None:
    ok, output = _run([
        "ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vn",
        "-af", "loudnorm=print_format=json", "-f", "null", "-",
    ])
    if not ok:
        return None
    match = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", output, re.DOTALL)
    if not match:
        return None
    try:
        data = json.loads(match.group(0))
        return {
            "integrated_lufs": round(float(data["input_i"]), 2),
            "true_peak_db": round(float(data["input_tp"]), 2),
            "lra": round(float(data["input_lra"]), 2),
        }
    except (ValueError, KeyError, TypeError):
        return None


def audit(path: Path | str, *, plan: str = "", require_audio: bool = False) -> dict[str, Any]:
    """Return a stored, explainable QC report for one finished film."""
    file = Path(path)
    checks: list[dict[str, Any]] = []
    findings = copy_findings(plan)
    try:
        info = probe(file)
    except (ValueError, json.JSONDecodeError) as error:
        return {
            "ok": False,
            "path": str(file),
            "checks": [{"id": "readable", "status": "fail", "detail": str(error)}],
            "findings": [item.as_dict() for item in findings],
            "info": None,
        }

    checks.append({
        "id": "readable", "status": "pass" if info["duration_s"] >= 0.5 else "fail",
        "detail": f"{info['duration_s']} s, {info['width']}×{info['height']} at {info['fps']} fps.",
    })
    if require_audio and not info["has_audio"]:
        checks.append({
            "id": "audio", "status": "fail",
            "detail": "Narration was requested but the film has no audio stream.",
        })
    elif info["has_audio"]:
        level = loudness(file)
        if level is None:
            checks.append({"id": "audio", "status": "warn", "detail": "Audio stream found; loudness could not be measured."})
        else:
            within = -18.0 <= level["integrated_lufs"] <= -14.0
            checks.append({
                "id": "audio", "status": "pass" if within else "warn",
                "detail": f"{level['integrated_lufs']} LUFS, {level['true_peak_db']} dBTP.",
            })

    black = black_ranges(file)
    if black is None:
        checks.append({
            "id": "black-frames", "status": "warn",
            "detail": "Black-frame scan failed; quality is unknown.",
        })
    elif black:
        checks.append({
            "id": "black-frames", "status": "warn",
            "detail": "Black stretches: " + ", ".join(f"{a:.2f}–{b:.2f} s" for a, b in black[:6]),
        })
    else:
        checks.append({"id": "black-frames", "status": "pass", "detail": "No black stretch of 0.25 s or more."})

    frozen = freeze_ranges(file)
    if frozen is None:
        checks.append({
            "id": "frozen-frames", "status": "warn",
            "detail": "Frozen-frame scan failed; quality is unknown.",
        })
    elif frozen:
        checks.append({
            "id": "frozen-frames", "status": "warn",
            "detail": "Frozen stretches: " + ", ".join(f"{a:.2f}–{b:.2f} s" for a, b in frozen[:6]),
        })
    else:
        checks.append({"id": "frozen-frames", "status": "pass", "detail": "No frozen stretch of 1 s or more."})

    if findings:
        checks.append({
            "id": "copy", "status": "warn" if all(f.severity != "critical" for f in findings) else "fail",
            "detail": f"{len(findings)} copy finding(s) in the shot plan or narration.",
        })
    else:
        checks.append({"id": "copy", "status": "pass", "detail": "No generated-marketing copy found."})

    ok = all(check["status"] != "fail" for check in checks)
    return {
        "ok": ok,
        "path": str(file),
        "checks": checks,
        "findings": [item.as_dict() for item in findings],
        "info": info,
    }


def report_path(film: Path | str) -> Path:
    path = Path(film)
    return path.with_suffix(path.suffix + ".qc.json")


def write_report(film: Path | str, report: dict[str, Any]) -> Path:
    target = report_path(film)
    target.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return target
