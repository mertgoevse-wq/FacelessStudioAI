"""Real timeline renderer for Faceless Studio AI.

Builds a deterministic FFmpeg filter graph from the project timeline:

* real video / image assets are decoded and normalized to the project canvas
* every video track is composited bottom-up with alpha-aware overlays
* a dissolve between two abutting clips renders actual blended frames
* audio clips and embedded video audio are trimmed, gained and mixed
* the graph and its resolved plan are written next to the render as evidence

A dissolve uses the last ``T`` frames of the outgoing clip and the first ``T``
frames of the incoming clip. The sequence therefore becomes ``T`` frames
shorter (a standard ripple transition), and every other track is shifted by the
same amount so picture and sound stay in sync.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from dataclasses import dataclass, field
from itertools import pairwise
from pathlib import Path
from typing import Any

from timeline.engine import MultitrackTimelineEngine


class RenderError(RuntimeError):
    """A render could not be prepared or executed."""


@dataclass
class MediaAsset:
    asset_id: str
    name: str
    kind: str
    path: Path
    duration_s: float
    width: int | None = None
    height: int | None = None
    fps: float | None = None
    has_audio: bool = False

    @property
    def has_video(self) -> bool:
        return self.kind in {"video", "image"}


@dataclass
class PlannedClip:
    clip: dict[str, Any]
    asset: MediaAsset
    start: int
    end: int
    source_in: int
    gain_db: float


@dataclass
class Segment:
    """One contiguous piece of a track in output time."""

    kind: str  # "clip" | "blend" | "gap"
    output_start: int
    frames: int
    clip: PlannedClip | None = None
    second: PlannedClip | None = None
    source_in: int = 0
    second_source_in: int = 0
    track_id: str = ""
    track_type: str = "video"


@dataclass
class RenderPlan:
    width: int
    height: int
    fps: int
    total_frames: int
    source_frames: int
    clips: list[PlannedClip] = field(default_factory=list)
    transitions: list[dict[str, Any]] = field(default_factory=list)
    video_segments: dict[str, list[Segment]] = field(default_factory=dict)
    audio_segments: list[Segment] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "width": self.width,
            "height": self.height,
            "fps": self.fps,
            "total_frames": self.total_frames,
            "source_frames": self.source_frames,
            "collapsed_frames": self.source_frames - self.total_frames,
            "duration_s": round(self.total_frames / self.fps, 3),
            "clips": [
                {
                    "clip_id": item.clip["clip_id"],
                    "asset_id": item.clip["asset_id"],
                    "asset_name": item.asset.name,
                    "asset_kind": item.asset.kind,
                    "track_id": item.clip["track_id"],
                    "start_frame": item.start,
                    "duration_frames": item.end - item.start,
                    "source_in_frame": item.source_in,
                    "gain_db": item.gain_db,
                }
                for item in self.clips
            ],
            "transitions": self.transitions,
            "video_segments": {
                track_id: [
                    {
                        "kind": segment.kind,
                        "output_start": segment.output_start,
                        "frames": segment.frames,
                        "clip_id": segment.clip.clip["clip_id"] if segment.clip else None,
                        "second_clip_id": (
                            segment.second.clip["clip_id"] if segment.second else None
                        ),
                        "source_in_frame": segment.source_in if segment.clip else None,
                    }
                    for segment in segments
                ]
                for track_id, segments in self.video_segments.items()
            },
            "audio_segments": [
                {
                    "kind": segment.kind,
                    "output_start": segment.output_start,
                    "frames": segment.frames,
                    "clip_id": segment.clip.clip["clip_id"] if segment.clip else None,
                    "gain_db": segment.clip.gain_db if segment.clip else None,
                }
                for segment in self.audio_segments
            ],
            "has_audio": bool(self.audio_segments),
        }


# ---------------------------------------------------------------------------
# Planning
# ---------------------------------------------------------------------------


def _subtract(interval: tuple[int, int], holes: list[tuple[int, int]]) -> list[tuple[int, int]]:
    start, end = interval
    pieces = [(start, end)]
    for hole_start, hole_end in sorted(holes):
        next_pieces: list[tuple[int, int]] = []
        for piece_start, piece_end in pieces:
            if hole_end <= piece_start or hole_start >= piece_end:
                next_pieces.append((piece_start, piece_end))
                continue
            if hole_start > piece_start:
                next_pieces.append((piece_start, max(piece_start, hole_start)))
            if hole_end < piece_end:
                next_pieces.append((min(piece_end, hole_end), piece_end))
        pieces = next_pieces
    return [(a, b) for a, b in pieces if b > a]


def plan_render(
    timeline: MultitrackTimelineEngine,
    assets: dict[str, MediaAsset],
    *,
    width: int,
    height: int,
    fps: int,
) -> RenderPlan:
    if fps <= 0 or width <= 0 or height <= 0:
        raise RenderError("Projektformat ist ungültig.")
    clips: list[PlannedClip] = []
    missing: list[str] = []
    for raw in timeline.clips.values():
        asset = assets.get(raw["asset_id"])
        if asset is None:
            missing.append(str(raw["asset_id"]))
            continue
        clips.append(
            PlannedClip(
                clip=raw,
                asset=asset,
                start=int(raw["start_frame"]),
                end=int(raw["start_frame"]) + int(raw["duration_frames"]),
                source_in=int(raw.get("source_in_frame", 0)),
                gain_db=float(raw.get("gain_db", 0.0)),
            )
        )
    if missing:
        raise RenderError(
            "Nicht auflösbare Medien-Assets: "
            + ", ".join(sorted(set(missing)))
            + ". Bitte Clips neu zuweisen oder entfernen."
        )
    if not clips:
        raise RenderError("Die Timeline enthält keine Clips.")

    by_id = {item.clip["clip_id"]: item for item in clips}
    windows: list[tuple[int, int, int, dict[str, Any]]] = []
    transitions: list[dict[str, Any]] = []
    for raw in timeline.transitions.values():
        first = by_id.get(raw["from_clip"])
        second = by_id.get(raw["to_clip"])
        if first is None or second is None:
            raise RenderError("Ein Übergang verweist auf einen fehlenden Clip.")
        if first.asset.kind not in {"video", "image"} or second.asset.kind not in {"video", "image"}:
            raise RenderError("Visuelle Übergänge benötigen Video- oder Bildclips.")
        frames = int(raw["duration_frames"])
        if frames <= 0:
            raise RenderError("Übergangsdauer muss positiv sein.")
        if first.clip["track_id"] != second.clip["track_id"]:
            raise RenderError("Übergänge sind nur innerhalb einer Spur möglich.")
        cut = first.end
        if cut != second.start:
            raise RenderError(
                "Ein Dissolve benötigt zwei direkt aneinanderliegende Clips "
                f"(Schnitt {cut}, nächster Start {second.start})."
            )
        if frames > min(first.end - first.start, second.end - second.start):
            raise RenderError("Der Übergang ist länger als der kürzere Clip.")
        windows.append((cut - frames, cut, frames, raw))
        transitions.append(
            {
                "transition_id": raw["transition_id"],
                "type": raw.get("type", "dissolve"),
                "from_clip": raw["from_clip"],
                "to_clip": raw["to_clip"],
                "cut_frame": cut,
                "frames": frames,
                "offset_seconds": round((cut - frames) / fps, 3),
            }
        )

    windows.sort(key=lambda item: item[0])
    for previous, current in pairwise(windows):
        if current[0] < previous[1]:
            raise RenderError("Zwei Übergänge überlappen sich; bitte Abstand vergrößern.")

    source_frames = max(item.end for item in clips)
    removed = [(start, end, frames) for start, end, frames, _raw in windows]

    def mapped(frame: int) -> int:
        return frame - sum(frames for _start, end, frames in removed if end <= frame)

    extra_holes: dict[str, list[tuple[int, int]]] = {}
    for start, end, _frames, raw in windows:
        extra_holes.setdefault(raw["from_clip"], []).append((start, end))
        extra_holes.setdefault(raw["to_clip"], []).append((end, end + _frames))

    all_windows = [(start, end) for start, end, _frames, _raw in windows]
    tracks = list(timeline.tracks.values())
    video_segments: dict[str, list[Segment]] = {
        track["track_id"]: [] for track in tracks if track["track_type"] == "video"
    }
    audio_segments: list[Segment] = []

    for item in clips:
        track = timeline.tracks[item.clip["track_id"]]
        holes = all_windows + extra_holes.get(item.clip["clip_id"], [])
        kept = _subtract((item.start, item.end), holes)
        for piece_start, piece_end in kept:
            segment = Segment(
                kind="clip",
                output_start=mapped(piece_start),
                frames=piece_end - piece_start,
                clip=item,
                source_in=item.source_in + (piece_start - item.start),
                track_id=item.clip["track_id"],
                track_type=track["track_type"],
            )
            if track["track_type"] == "video":
                if not item.asset.has_video:
                    raise RenderError(
                        f"Clip {item.clip['clip_id']} liegt auf einer Videospur, "
                        f"aber Asset „{item.asset.name}“ hat kein Bild."
                    )
                video_segments[track["track_id"]].append(segment)
            if item.asset.has_audio and (track["track_type"] == "audio" or item.asset.has_video):
                audio_segments.append(segment)

    for start, end, frames, raw in windows:
        first = by_id[raw["from_clip"]]
        second = by_id[raw["to_clip"]]
        track = timeline.tracks[first.clip["track_id"]]
        blend = Segment(
            kind="blend",
            output_start=mapped(start),
            frames=frames,
            clip=first,
            second=second,
            source_in=first.source_in + (start - first.start),
            second_source_in=second.source_in,
            track_id=first.clip["track_id"],
            track_type=track["track_type"],
        )
        video_segments[track["track_id"]].append(blend)
        if first.asset.has_audio or second.asset.has_audio:
            audio_segments.append(blend)

    total_frames = mapped(source_frames)
    if total_frames <= 0:
        raise RenderError("Die Timeline ist nach den Übergängen leer.")

    # Fill gaps and guarantee a gapless, non-overlapping track stream.
    for track_id, segments in video_segments.items():
        segments.sort(key=lambda item: item.output_start)
        filled: list[Segment] = []
        cursor = 0
        for segment in segments:
            if segment.output_start < cursor:
                raise RenderError("Interne Planungskollision auf einer Videospur.")
            if segment.output_start > cursor:
                filled.append(
                    Segment(
                        kind="gap",
                        output_start=cursor,
                        frames=segment.output_start - cursor,
                        track_id=track_id,
                    )
                )
            filled.append(segment)
            cursor = segment.output_start + segment.frames
        if cursor < total_frames:
            filled.append(
                Segment(
                    kind="gap",
                    output_start=cursor,
                    frames=total_frames - cursor,
                    track_id=track_id,
                )
            )
        if cursor > total_frames:
            raise RenderError("Eine Videospur ist länger als die geplante Timeline.")
        video_segments[track_id] = filled

    return RenderPlan(
        width=width,
        height=height,
        fps=fps,
        total_frames=total_frames,
        source_frames=source_frames,
        clips=clips,
        transitions=transitions,
        video_segments=video_segments,
        audio_segments=sorted(audio_segments, key=lambda item: item.output_start),
    )


# ---------------------------------------------------------------------------
# FFmpeg graph
# ---------------------------------------------------------------------------


def _seconds(frames: int, fps: int) -> str:
    return f"{frames / fps:.6f}"


def _volume_filter(gain_db: float) -> str:
    return f"volume={max(-60.0, min(12.0, gain_db)):.2f}dB"


class GraphBuilder:
    def __init__(self, plan: RenderPlan) -> None:
        self.plan = plan
        self.inputs: list[list[str]] = []
        self.filters: list[str] = []
        self._video_cache: dict[tuple[str, int, int], str] = {}
        self._audio_cache: dict[tuple[str, int, int, float], str] = {}
        self._counter = 0

    def _label(self, prefix: str) -> str:
        self._counter += 1
        return f"{prefix}{self._counter}"

    def _add_input(
        self,
        asset: MediaAsset,
        source_frame: int,
        frames: int,
        *,
        audio_only: bool,
    ) -> int:
        duration = _seconds(frames, self.plan.fps)
        args: list[str] = []
        if asset.kind == "image":
            args += ["-loop", "1", "-t", duration]
        else:
            args += ["-ss", _seconds(source_frame, self.plan.fps), "-t", duration]
        args += ["-i", str(asset.path)]
        self.inputs.append(args)
        index = len(self.inputs) - 1
        if audio_only and not asset.has_audio:
            raise RenderError(f"Asset „{asset.name}“ enthält keine Audiospur.")
        return index

    def video_stream(self, asset: MediaAsset, source_frame: int, frames: int) -> str:
        key = (str(asset.path), source_frame, frames)
        if key in self._video_cache:
            return self._video_cache[key]
        index = self._add_input(asset, source_frame, frames, audio_only=False)
        label = self._label("v")
        duration = _seconds(frames, self.plan.fps)
        chain = (
            f"[{index}:v]trim=duration={duration},setpts=PTS-STARTPTS,"
            f"format=rgba,scale={self.plan.width}:{self.plan.height}:"
            "force_original_aspect_ratio=decrease:force_divisible_by=2,"
            f"pad={self.plan.width}:{self.plan.height}:(ow-iw)/2:(oh-ih)/2:color=black@0,"
            f"fps={self.plan.fps},setsar=1,settb=AVTB,"
            f"tpad=stop_mode=clone:stop_duration=0.2,trim=duration={duration},"
            f"setpts=PTS-STARTPTS[{label}]"
        )
        self.filters.append(chain)
        self._video_cache[key] = label
        return label

    def audio_stream(
        self,
        asset: MediaAsset,
        source_frame: int,
        frames: int,
        gain_db: float,
        delay_frames: int = 0,
    ) -> str:
        key = (str(asset.path), source_frame, frames, round(gain_db, 2), delay_frames)
        if key in self._audio_cache:
            return self._audio_cache[key]
        index = self._add_input(asset, source_frame, frames, audio_only=True)
        label = self._label("a")
        duration = _seconds(frames, self.plan.fps)
        delay_ms = round(delay_frames * 1000 / self.plan.fps)
        delay = f",adelay={delay_ms}|{delay_ms}" if delay_ms > 0 else ""
        self.filters.append(
            f"[{index}:a]atrim=duration={duration},asetpts=PTS-STARTPTS,"
            "aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,"
            f"{_volume_filter(gain_db)}{delay}[{label}]"
        )
        self._audio_cache[key] = label
        return label

    def build(self) -> tuple[list[str], str | None, dict[str, Any]]:
        base = self._label("canvas")
        total = _seconds(self.plan.total_frames, self.plan.fps)
        self.filters.append(
            f"color=c=black:s={self.plan.width}x{self.plan.height}:r={self.plan.fps}:"
            f"d={total},format=rgba,setsar=1,settb=AVTB[{base}]"
        )
        track_stats: dict[str, Any] = {}
        for track in self.plan.video_segments:
            segments = self.plan.video_segments[track]
            if not segments:
                continue
            labels: list[str] = []
            for segment in segments:
                if segment.kind == "gap":
                    label = self._label("gap")
                    self.filters.append(
                        "color=c=black@0.0:"
                        f"s={self.plan.width}x{self.plan.height}:r={self.plan.fps}:"
                        f"d={_seconds(segment.frames, self.plan.fps)},format=rgba,"
                        f"setsar=1,settb=AVTB[{label}]"
                    )
                elif segment.kind == "blend" and segment.second is not None:
                    first_label = self.video_stream(
                        segment.clip.asset, segment.source_in, segment.frames
                    )
                    second_label = self.video_stream(
                        segment.second.asset, segment.second_source_in, segment.frames
                    )
                    label = self._label("blend")
                    duration = _seconds(segment.frames, self.plan.fps)
                    self.filters.append(
                        f"[{first_label}][{second_label}]"
                        f"xfade=transition=fade:duration={duration}:offset=0,"
                        f"format=rgba,settb=AVTB,trim=duration={duration},"
                        f"setpts=PTS-STARTPTS[{label}]"
                    )
                elif segment.clip is not None:
                    label = self.video_stream(
                        segment.clip.asset, segment.source_in, segment.frames
                    )
                else:  # pragma: no cover - planner invariant
                    raise RenderError("Segment ohne Quelle.")
                labels.append(label)

            if len(labels) == 1:
                track_label = labels[0]
            else:
                track_label = self._label("track")
                joined = "".join(f"[{label}]" for label in labels)
                self.filters.append(
                    f"{joined}concat=n={len(labels)}:v=1:a=0,"
                    f"format=rgba,settb=AVTB,tpad=stop_mode=add:color=black@0.0:"
                    f"stop_duration=0.2,trim=duration={total},"
                    f"setpts=PTS-STARTPTS[{track_label}]"
                )
            overlaid = self._label("mix")
            self.filters.append(
                f"[{base}][{track_label}]overlay=0:0:format=auto:shortest=0[{overlaid}]"
            )
            base = overlaid
            track_stats[track] = {"segments": len(segments), "frames": self.plan.total_frames}

        video_out = self._label("vout")
        self.filters.append(f"[{base}]format=yuv420p[{video_out}]")

        audio_labels: list[str] = []
        for segment in self.plan.audio_segments:
            if segment.kind == "blend" and segment.second is not None:
                first_asset = segment.clip.asset if segment.clip else None
                second_asset = segment.second.asset
                if first_asset is None:
                    continue
                if first_asset.has_audio and second_asset.has_audio:
                    first_label = self.audio_stream(
                        first_asset,
                        segment.source_in,
                        segment.frames,
                        segment.clip.gain_db,
                        segment.output_start,
                    )
                    second_label = self.audio_stream(
                        second_asset,
                        segment.second_source_in,
                        segment.frames,
                        segment.second.gain_db,
                        segment.output_start,
                    )
                    label = self._label("ablend")
                    duration = _seconds(segment.frames, self.plan.fps)
                    self.filters.append(
                        f"[{first_label}][{second_label}]acrossfade=d={duration}:"
                        f"c1=tri:c2=tri[{label}]"
                    )
                    audio_labels.append(label)
                else:
                    source = segment.clip if first_asset.has_audio else segment.second
                    audio_labels.append(
                        self.audio_stream(
                            source.asset,
                            segment.source_in if source is segment.clip else segment.second_source_in,
                            segment.frames,
                            source.gain_db,
                            segment.output_start,
                        )
                    )
                continue
            if segment.clip is None or not segment.clip.asset.has_audio:
                continue
            audio_labels.append(
                self.audio_stream(
                    segment.clip.asset,
                    segment.source_in,
                    segment.frames,
                    segment.clip.gain_db,
                    segment.output_start,
                )
            )

        audio_out: str | None = None
        if audio_labels:
            mixed = self._label("amix")
            if len(audio_labels) == 1:
                joined = f"[{audio_labels[0]}]"
            else:
                joined = "".join(f"[{label}]" for label in audio_labels)
                joined += f"amix=inputs={len(audio_labels)}:duration=longest:normalize=0,"
            self.filters.append(
                f"{joined}apad=whole_dur={total},atrim=0:{total},"
                f"asetpts=PTS-STARTPTS[{mixed}]"
            )
            audio_out = mixed
        return [video_out] if audio_out is None else [video_out, audio_out], audio_out, track_stats


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _ffprobe(path: Path) -> dict[str, Any]:
    completed = subprocess.run(
        ["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if completed.returncode != 0:
        raise RenderError(
            "ffprobe konnte das Ergebnis nicht lesen: "
            + (completed.stderr or "").strip().splitlines()[-1]
        )
    return json.loads(completed.stdout)


def render_timeline(
    timeline: MultitrackTimelineEngine,
    assets: dict[str, MediaAsset],
    out_path: Path,
    *,
    width: int = 1920,
    height: int = 1080,
    fps: int = 30,
    project_meta: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Render the timeline to a real MP4 and return measured evidence."""
    plan = plan_render(timeline, assets, width=width, height=height, fps=fps)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    builder = GraphBuilder(plan)
    outputs, audio_out, track_stats = builder.build()
    graph_path = out_path.with_suffix(".ffgraph.txt")
    graph_path.write_text(";\n".join(builder.filters) + ";\n", encoding="utf-8")

    command: list[str] = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"]
    for args in builder.inputs:
        command += args
    # FFmpeg 7+ reads a filter graph from a file with the generic
    # "load option from file" syntax; -filter_complex_script was removed.
    command += ["-/filter_complex", str(graph_path), "-map", f"[{outputs[0]}]"]
    if audio_out:
        command += ["-map", f"[{audio_out}]", "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
    else:
        command += ["-an"]
    command += [
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "20",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        "-t",
        _seconds(plan.total_frames, plan.fps),
        str(out_path),
    ]
    completed = subprocess.run(
        command,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=1800,
        check=False,
    )
    if completed.returncode != 0:
        tail = "\n".join((completed.stderr or "").strip().splitlines()[-10:])
        raise RenderError(f"FFmpeg-Render fehlgeschlagen (Exit {completed.returncode}):\n{tail}")

    probe = _ffprobe(out_path)
    video_stream = next(
        (stream for stream in probe.get("streams", []) if stream.get("codec_type") == "video"),
        {},
    )
    audio_stream = next(
        (stream for stream in probe.get("streams", []) if stream.get("codec_type") == "audio"),
        None,
    )
    duration = float(probe["format"]["duration"])
    poster_path = out_path.with_suffix(".jpg")
    poster = subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-ss", f"{min(max(duration * 0.2, 0.1), 2.0):.3f}", "-i", str(out_path),
            "-frames:v", "1", "-vf", "scale=960:-2", "-q:v", "3", str(poster_path),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    poster_file = poster_path.name if poster.returncode == 0 and poster_path.is_file() else None
    plan_payload = plan.as_dict()
    plan_payload["project"] = dict(project_meta or {})
    plan_path = out_path.with_suffix(".plan.json")
    plan_path.write_text(
        json.dumps(plan_payload, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    graph_path.unlink(missing_ok=True)

    return {
        "path": out_path.as_posix(),
        "duration_s": round(duration, 3),
        "size_bytes": int(probe["format"]["size"]),
        "sha256": _sha256(out_path),
        "width": int(video_stream.get("width") or plan.width),
        "height": int(video_stream.get("height") or plan.height),
        "fps": plan.fps,
        "video_codec": video_stream.get("codec_name"),
        "audio_codec": audio_stream.get("codec_name") if audio_stream else None,
        "audio": audio_stream is not None,
        "clips": len(plan.clips),
        "video_clips": sum(1 for item in plan.clips if item.asset.has_video),
        "audio_clips": sum(1 for item in plan.clips if item.asset.has_audio),
        "transitions": len(plan.transitions),
        "collapsed_frames": plan.source_frames - plan.total_frames,
        "gains_db": sorted({item.gain_db for item in plan.clips}),
        "track_stats": track_stats,
        "plan": plan_payload,
        "plan_file": plan_path.name,
        "poster_file": poster_file,
        "note": (
            "Echter FFmpeg-Timeline-Render mit Medienclips, Gain und "
            "gerendertem Dissolve; keine KI-Generierung."
        ),
    }
