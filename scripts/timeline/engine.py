"""Collaborative Multitrack Timeline Engine (M2F.4).
"""

from __future__ import annotations

import uuid
from typing import Any


class MultitrackTimelineEngine:
    """Verwaltet Spuren (V1, V2, A1, A2, S1) und Clip-Operationen (Insert, Trim, Split)."""

    def __init__(self, project_id: str) -> None:
        self.project_id = project_id
        self.tracks: dict[str, dict[str, Any]] = {}
        self.clips: dict[str, dict[str, Any]] = {}

    def add_track(self, track_type: str, name: str) -> str:
        track_id = str(uuid.uuid4())
        self.tracks[track_id] = {
            "track_id": track_id,
            "track_type": track_type,
            "name": name,
            "clips": [],
        }
        return track_id

    def insert_clip(self, track_id: str, asset_id: str, start_frame: int, duration_frames: int) -> str:
        if track_id not in self.tracks:
            raise ValueError(f"Ungültige Track ID: {track_id}")
        clip_id = str(uuid.uuid4())
        clip = {
            "clip_id": clip_id,
            "track_id": track_id,
            "asset_id": asset_id,
            "start_frame": start_frame,
            "duration_frames": duration_frames,
        }
        self.clips[clip_id] = clip
        self.tracks[track_id]["clips"].append(clip_id)
        return clip_id

    def get_clip(self, clip_id: str) -> dict[str, Any]:
        if clip_id not in self.clips:
            raise ValueError(f"Ungültige Clip ID: {clip_id}")
        return self.clips[clip_id]

    def trim_clip(self, clip_id: str, new_duration: int) -> None:
        if clip_id not in self.clips:
            raise ValueError(f"Ungültige Clip ID: {clip_id}")
        self.clips[clip_id]["duration_frames"] = new_duration
