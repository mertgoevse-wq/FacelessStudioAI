"""REA-Analyse: echte Messwerte aus einem Referenzvideo.

Erzeugt Shot-Erkennung, Keyframes, Kontaktbogen, Farb-/Bewegungsstatistik,
Audio-Loudness, eine VIDEO.md sowie einen Rekonstruktions-Blueprint.

Gemessene Werte und modellbasierte Interpretation sind strikt getrennt und
jeweils gekennzeichnet. Es werden keine Provider, Modelle oder Kosten
behauptet, die nicht tatsächlich beteiligt waren.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ARTIFACT_DIR = PROJECT_ROOT / "artifacts" / "rea"
SCENE_THRESHOLD = 0.12


@dataclass
class Shot:
    index: int
    start_s: float
    end_s: float
    keyframe: str | None = None

    @property
    def duration_s(self) -> float:
        return round(max(0.0, self.end_s - self.start_s), 3)


@dataclass
class Analysis:
    video_id: str
    source: str
    analyzed_at: str
    meta: dict[str, Any]
    style_dna: dict[str, Any]
    shots: list[Shot] = field(default_factory=list)
    interpretation: dict[str, Any] = field(default_factory=dict)
    uncertainties: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["shots"] = [
            {
                "index": shot.index,
                "start_s": round(shot.start_s, 3),
                "end_s": round(shot.end_s, 3),
                "duration_s": shot.duration_s,
                "keyframe": shot.keyframe,
            }
            for shot in self.shots
        ]
        return data


def _run(args: list[str], timeout: int = 900) -> subprocess.CompletedProcess[str]:
    completed = subprocess.run(
        args,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=False,
    )
    if completed.returncode != 0:
        tail = (completed.stderr or "").strip().splitlines()[-6:]
        raise RuntimeError(f"Exit {completed.returncode}: " + " | ".join(tail))
    return completed


def probe(path: Path) -> dict[str, Any]:
    completed = _run(
        ["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)]
    )
    return json.loads(completed.stdout)


def detect_shot_times(path: Path, threshold: float = SCENE_THRESHOLD) -> list[float]:
    completed = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-i",
            str(path),
            "-filter:v",
            f"select='gt(scene,{threshold})',showinfo",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    return [float(t) for t in re.findall(r"pts_time:(\d+(?:\.\d+)?)", completed.stderr or "")]


def build_shots(times: list[float], duration: float) -> list[Shot]:
    """Wandelt erkannte Schnittzeitpunkte in lückenlose Shot-Segmente um."""
    clean = sorted({round(min(max(t, 0.0), duration), 3) for t in times})
    boundaries = [0.0]
    for time in clean:
        if time > boundaries[-1] + 0.2:
            boundaries.append(time)
    if duration > boundaries[-1] + 0.2:
        boundaries.append(duration)
    shots: list[Shot] = []
    for index in range(len(boundaries) - 1):
        shots.append(
            Shot(index=index + 1, start_s=boundaries[index], end_s=boundaries[index + 1])
        )
    return shots


def extract_keyframes(path: Path, shots: list[Shot], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for shot in shots:
        target = out_dir / f"shot_{shot.index:02d}.jpg"
        at = shot.start_s + min(0.4, max(0.05, shot.duration_s / 2))
        completed = subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-ss",
                f"{at:.3f}",
                "-i",
                str(path),
                "-frames:v",
                "1",
                "-vf",
                "scale=320:-2",
                str(target),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if completed.returncode == 0 and target.exists():
            shot.keyframe = f"keyframes/{target.name}"


def contact_sheet(shots: list[Shot], out_dir: Path) -> Path | None:
    paths = [out_dir / shot.keyframe for shot in shots if shot.keyframe]
    paths = [p for p in paths if p.exists()]
    if not paths:
        return None
    if len(paths) == 1:
        out = out_dir / "contact_sheet.jpg"
        _run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(paths[0]), str(out)])
        return out
    args = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"]
    for path in paths[:8]:
        args += ["-i", str(path)]
    filters = "".join(f"[{i}:v]scale=320:568,setsar=1[v{i}];" for i in range(min(8, len(paths))))
    layout = ["0_0", "320_0", "640_0", "960_0", "0_568", "320_568", "640_568", "960_568"]
    labels = "".join(f"[v{i}]" for i in range(min(8, len(paths))))
    graph = filters + labels + f"xstack=inputs={min(8, len(paths))}:layout={'|'.join(layout[: min(8, len(paths))])}[out]"
    out = out_dir / "contact_sheet.jpg"
    args += ["-filter_complex", graph, "-map", "[out]", "-frames:v", "1", str(out)]
    _run(args)
    return out


def signal_means(path: Path) -> dict[str, float | None]:
    completed = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            f"movie={path.as_posix()},signalstats",
            "-show_entries",
            "frame_tags=lavfi.signalstats.YAVG,lavfi.signalstats.UAVG,lavfi.signalstats.VAVG,lavfi.signalstats.SATAVG",
            "-of",
            "json",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    try:
        frames = json.loads(completed.stdout).get("frames", [])
    except json.JSONDecodeError:
        return {"y": None, "u": None, "v": None, "sat": None}
    values: dict[str, list[float]] = {"y": [], "u": [], "v": [], "sat": []}
    for frame in frames:
        tags = frame.get("tags") or {}
        for key, name in (("y", "YAVG"), ("u", "UAVG"), ("v", "VAVG"), ("sat", "SATAVG")):
            raw = tags.get(f"lavfi.signalstats.{name}")
            if raw is not None:
                try:
                    values[key].append(float(raw))
                except ValueError:
                    continue
    return {
        key: round(sum(items) / len(items), 2) if items else None
        for key, items in values.items()
    }


def motion_energy(path: Path) -> float | None:
    completed = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            f"movie={path.as_posix()},tblend=all_mode=difference,signalstats",
            "-show_entries",
            "frame_tags=lavfi.signalstats.YAVG",
            "-of",
            "json",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    try:
        frames = json.loads(completed.stdout).get("frames", [])
    except json.JSONDecodeError:
        return None
    values = []
    for frame in frames:
        raw = (frame.get("tags") or {}).get("lavfi.signalstats.YAVG")
        if raw is not None:
            try:
                values.append(float(raw))
            except ValueError:
                continue
    return round(sum(values) / len(values), 3) if values else None


def loudness(path: Path) -> float | None:
    completed = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(path), "-af", "ebur128", "-f", "null", "-"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    matches = re.findall(r"I:\s+(-?\d+(?:\.\d+)?)\s+LUFS", completed.stderr or "")
    return float(matches[-1]) if matches else None


def infer_method(meta: dict[str, Any], style: dict[str, Any]) -> dict[str, Any]:
    """Heuristik — ausdrücklich als Interpretation markiert."""
    width = int(meta.get("width") or 0)
    height = int(meta.get("height") or 0)
    motion = style.get("motion_energy") or 0.0
    sat = style.get("saturation_mean") or 0.0
    portrait = height > width
    reasons = []
    if portrait:
        reasons.append("vertikales Format (Social-Video)")
    if motion < 1.5:
        reasons.append("sehr geringe Bilddifferenz zwischen Frames")
    if 0 < sat < 80:
        reasons.append("moderate Sättigung, grafische Flächen")
    if style.get("cut_rate_per_min", 0) < 6:
        reasons.append("ruhiger Schnittrhythmus")
    return {
        "label": "programmatic_motion_graphics",
        "confidence": "medium",
        "reasons": reasons,
        "alternative": "live_action_or_ai_video",
        "note": "Rein heuristisch aus messbaren Signalen; kein Modellklassifikator im Einsatz.",
    }


def build_video_md(analysis: Analysis) -> str:
    meta = analysis.meta
    style = analysis.style_dna
    lines = [
        f"# {analysis.video_id}",
        "",
        "## Meta",
        f"- source: {analysis.source}",
        f"- analyzed_at: {analysis.analyzed_at}",
        f"- duration_s: {meta.get('duration_s')}",
        f"- resolution: {meta.get('width')}x{meta.get('height')}",
        f"- fps: {meta.get('fps')}",
        f"- video_codec: {meta.get('video_codec')}",
        f"- audio_codec: {meta.get('audio_codec')}",
        f"- bitrate_kbps: {meta.get('bitrate_kbps')}",
        "",
        "## Style DNA",
        f"- shot_count: {style.get('shot_count')}",
        f"- cut_rate_per_min: {style.get('cut_rate_per_min')}",
        f"- avg_shot_s: {style.get('avg_shot_s')}",
        f"- motion_energy: {style.get('motion_energy')}",
        f"- y_mean: {style.get('y_mean')}",
        f"- u_mean: {style.get('u_mean')}",
        f"- v_mean: {style.get('v_mean')}",
        f"- saturation_mean: {style.get('saturation_mean')}",
        f"- loudness_lufs: {style.get('loudness_lufs')}",
        "",
        "## Shots",
    ]
    for shot in analysis.shots:
        lines.append(
            f"{shot.index}. {shot.start_s:.2f}-{shot.end_s:.2f}s "
            f"({shot.duration_s:.2f}s) keyframe={shot.keyframe or 'n/a'}"
        )
    lines += [
        "",
        "## Interpretation",
        f"- method_guess: {analysis.interpretation.get('label')}",
        f"- confidence: {analysis.interpretation.get('confidence')}",
        *[f"- evidence: {reason}" for reason in analysis.interpretation.get("reasons", [])],
        "",
        "## Uncertainties",
        *[f"- {item}" for item in analysis.uncertainties],
        "",
        "## Reconstruction Blueprint",
        "1. Beat-Struktur aus den Shot-Dauern übernehmen (Schnittrhythmus beibehalten).",
        "2. Farbpalette und Kontrast aus den gemessenen Mittelwerten ableiten.",
        "3. Eigene Assets mit identischen Bildformaten pro Shot erzeugen.",
        "4. Audiobett neu produzieren und auf die gemessene Loudness normalisieren.",
        "5. Ergebnis gegen Shot-Anzahl und Schnittrate prüfen.",
        "",
    ]
    return "\n".join(lines)


def analyze_video(path: Path, *, out_root: Path | None = None) -> Analysis:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(path)
    out_root = out_root or ARTIFACT_DIR
    video_id = path.stem
    out_dir = out_root / video_id
    out_dir.mkdir(parents=True, exist_ok=True)

    data = probe(path)
    video_stream = next(s for s in data["streams"] if s["codec_type"] == "video")
    audio_stream = next((s for s in data["streams"] if s["codec_type"] == "audio"), None)
    duration = float(data["format"]["duration"])
    num, _, den = str(video_stream.get("r_frame_rate", "0/1")).partition("/")
    fps = round(float(num) / float(den or 1), 3) if float(den or 1) else None

    times = detect_shot_times(path)
    shots = build_shots(times, duration)
    extract_keyframes(path, shots, out_dir / "keyframes")
    sheet = contact_sheet(shots, out_dir)
    means = signal_means(path)
    motion = motion_energy(path)
    loud = loudness(path) if audio_stream else None
    cuts_per_min = round((len(shots) - 1) / max(duration / 60, 1e-6), 2)
    style = {
        "shot_count": len(shots),
        "cut_rate_per_min": cuts_per_min,
        "avg_shot_s": round(duration / len(shots), 3) if shots else None,
        "motion_energy": motion,
        "y_mean": means.get("y"),
        "u_mean": means.get("u"),
        "v_mean": means.get("v"),
        "saturation_mean": means.get("sat"),
        "loudness_lufs": loud,
    }
    meta = {
        "duration_s": round(duration, 3),
        "width": video_stream.get("width"),
        "height": video_stream.get("height"),
        "fps": fps,
        "video_codec": video_stream.get("codec_name"),
        "audio_codec": audio_stream.get("codec_name") if audio_stream else None,
        "bitrate_kbps": round(int(data["format"].get("bit_rate", 0)) / 1000, 1),
        "size_bytes": path.stat().st_size,
        "contact_sheet": f"{video_id}/{sheet.name}" if sheet else None,
    }
    uncertainties = [
        "Shot-Erkennung basiert auf Frame-Differenzen; weiche Überblendungen können fehlen.",
        "Produktionsmethode ist eine Heuristik, keine verifizierte Klassifikation.",
        "Farbmittelwerte sind über den gesamten Film gemittelt, nicht pro Shot.",
    ]
    analysis = Analysis(
        video_id=video_id,
        source=str(path.relative_to(PROJECT_ROOT).as_posix()) if path.is_relative_to(PROJECT_ROOT) else str(path),
        analyzed_at=datetime.now(UTC).isoformat(),
        meta=meta,
        style_dna=style,
        shots=shots,
        interpretation=infer_method(meta, style),
        uncertainties=uncertainties,
    )
    (out_dir / "analysis.json").write_text(
        json.dumps(analysis.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (out_dir / "VIDEO.md").write_text(build_video_md(analysis), encoding="utf-8")
    return analysis


def update_index(analyses: list[Analysis]) -> Path:
    """Merged neue Analysen mit dem vorhandenen Index (kein Datenverlust)."""
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    path = ARTIFACT_DIR / "analysis.json"
    merged: dict[str, dict[str, Any]] = {}
    if path.exists():
        try:
            existing = json.loads(path.read_text(encoding="utf-8"))
            for item in existing.get("analyses", []):
                if item.get("video_id"):
                    merged[item["video_id"]] = item
        except json.JSONDecodeError:
            merged = {}
    for analysis in analyses:
        merged[analysis.video_id] = analysis.to_dict()
    payload = {
        "generated_at": datetime.now(UTC).isoformat(),
        "count": len(merged),
        "analyses": list(merged.values()),
    }
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="REA-Analyse eines Referenzvideos")
    parser.add_argument("videos", nargs="+", type=Path)
    args = parser.parse_args(argv)
    analyses = [analyze_video(path) for path in args.videos]
    index = update_index(analyses)
    for analysis in analyses:
        print(
            f"[rea] {analysis.video_id}: {analysis.style_dna['shot_count']} Shots, "
            f"{analysis.style_dna['cut_rate_per_min']} Cuts/min, "
            f"{analysis.style_dna['loudness_lufs']} LUFS -> {analysis.video_id}/VIDEO.md"
        )
    print(f"Index: {index}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
