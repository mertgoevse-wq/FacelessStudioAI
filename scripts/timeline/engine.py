"""Collaborative Multitrack Timeline Engine (M2F.4).

Erweitert um Move, Split, Transitions, Gain und eine strukturelle Validierung.
Alle Operationen sind rein lokal und deterministisch; sie eignen sich damit
direkt als objektiv prüfbare Gym-Aufgaben.
"""

from __future__ import annotations

import uuid
from typing import Any


class MultitrackTimelineEngine:
    """Verwaltet Spuren (V1, V2, A1, A2, S1) und Clip-Operationen."""

    def __init__(self, project_id: str) -> None:
        self.project_id = project_id
        self.tracks: dict[str, dict[str, Any]] = {}
        self.clips: dict[str, dict[str, Any]] = {}
        self.transitions: dict[str, dict[str, Any]] = {}

    # -- Spuren -----------------------------------------------------------

    def add_track(self, track_type: str, name: str) -> str:
        track_id = str(uuid.uuid4())
        self.tracks[track_id] = {
            "track_id": track_id,
            "track_type": track_type,
            "name": name,
            "clips": [],
        }
        return track_id

    # -- Clips ------------------------------------------------------------

    def insert_clip(self, track_id: str, asset_id: str, start_frame: int, duration_frames: int) -> str:
        if track_id not in self.tracks:
            raise ValueError(f"Ungültige Track ID: {track_id}")
        if duration_frames <= 0:
            raise ValueError("Clip-Dauer muss positiv sein.")
        if start_frame < 0:
            raise ValueError("Startframe darf nicht negativ sein.")
        clip_id = str(uuid.uuid4())
        clip = {
            "clip_id": clip_id,
            "track_id": track_id,
            "asset_id": asset_id,
            "start_frame": start_frame,
            "duration_frames": duration_frames,
            "gain_db": 0.0,
        }
        self.clips[clip_id] = clip
        self.tracks[track_id]["clips"].append(clip_id)
        return clip_id

    def get_clip(self, clip_id: str) -> dict[str, Any]:
        if clip_id not in self.clips:
            raise ValueError(f"Ungültige Clip ID: {clip_id}")
        return self.clips[clip_id]

    def trim_clip(self, clip_id: str, new_duration: int) -> None:
        if new_duration <= 0:
            raise ValueError("Clip-Dauer muss positiv sein.")
        clip = self.get_clip(clip_id)
        clip["duration_frames"] = new_duration

    def move_clip(self, clip_id: str, new_start_frame: int) -> None:
        if new_start_frame < 0:
            raise ValueError("Startframe darf nicht negativ sein.")
        self.get_clip(clip_id)["start_frame"] = new_start_frame

    def rename_clip(self, clip_id: str, asset_id: str) -> None:
        name = (asset_id or "").strip()
        if not name:
            raise ValueError("Asset-Name darf nicht leer sein.")
        self.get_clip(clip_id)["asset_id"] = name[:160]

    def split_clip(self, clip_id: str, at_frame: int) -> tuple[str, str]:
        """Teilt einen Clip an einer absoluten Frame-Position in zwei Clips."""
        clip = self.get_clip(clip_id)
        start = clip["start_frame"]
        end = start + clip["duration_frames"]
        if not start < at_frame < end:
            raise ValueError("Schnittpunkt liegt außerhalb des Clips.")
        right_id = str(uuid.uuid4())
        right = {
            **clip,
            "clip_id": right_id,
            "start_frame": at_frame,
            "duration_frames": end - at_frame,
        }
        clip["duration_frames"] = at_frame - start
        self.clips[right_id] = right
        self.tracks[clip["track_id"]]["clips"].append(right_id)
        return clip_id, right_id

    def remove_clip(self, clip_id: str) -> None:
        clip = self.get_clip(clip_id)
        self.tracks[clip["track_id"]]["clips"].remove(clip_id)
        self.clips.pop(clip_id, None)
        for transition_id in [
            key
            for key, transition in self.transitions.items()
            if clip_id in (transition["from_clip"], transition["to_clip"])
        ]:
            self.transitions.pop(transition_id, None)

    def set_clip_gain(self, clip_id: str, gain_db: float) -> None:
        if not -60.0 <= gain_db <= 12.0:
            raise ValueError("Gain muss zwischen -60 und +12 dB liegen.")
        self.get_clip(clip_id)["gain_db"] = round(float(gain_db), 2)

    # -- Übergänge --------------------------------------------------------

    def add_transition(
        self,
        from_clip: str,
        to_clip: str,
        transition_type: str = "dissolve",
        duration_frames: int = 12,
    ) -> str:
        first = self.get_clip(from_clip)
        second = self.get_clip(to_clip)
        if first["track_id"] != second["track_id"]:
            raise ValueError("Übergänge sind nur innerhalb einer Spur erlaubt.")
        if duration_frames <= 0:
            raise ValueError("Übergangsdauer muss positiv sein.")
        if duration_frames > min(first["duration_frames"], second["duration_frames"]):
            raise ValueError("Übergang ist länger als der kürzere Clip.")
        transition_id = str(uuid.uuid4())
        self.transitions[transition_id] = {
            "transition_id": transition_id,
            "track_id": first["track_id"],
            "from_clip": from_clip,
            "to_clip": to_clip,
            "type": transition_type,
            "duration_frames": duration_frames,
        }
        return transition_id

    # -- Abfragen / Validierung ------------------------------------------

    def clips_on_track(self, track_id: str) -> list[dict[str, Any]]:
        if track_id not in self.tracks:
            raise ValueError(f"Ungültige Track ID: {track_id}")
        clips = [self.clips[cid] for cid in self.tracks[track_id]["clips"] if cid in self.clips]
        return sorted(clips, key=lambda clip: clip["start_frame"])

    def track_end_frame(self, track_id: str) -> int:
        clips = self.clips_on_track(track_id)
        return max((c["start_frame"] + c["duration_frames"] for c in clips), default=0)

    def to_dict(self) -> dict[str, Any]:
        """Serialisiert den Zustand für die Studio-Persistenz."""
        return {
            "tracks": [
                {
                    "track_id": track["track_id"],
                    "track_type": track["track_type"],
                    "name": track["name"],
                }
                for track in self.tracks.values()
            ],
            "clips": [dict(clip) for clip in self.clips.values()],
            "transitions": [dict(transition) for transition in self.transitions.values()],
        }

    @classmethod
    def from_dict(cls, project_id: str, data: dict[str, Any]) -> MultitrackTimelineEngine:
        timeline = cls(project_id)
        for track in data.get("tracks", []):
            timeline.tracks[track["track_id"]] = {
                "track_id": track["track_id"],
                "track_type": track.get("track_type", "video"),
                "name": track.get("name", "Track"),
                "clips": [],
            }
        for clip in data.get("clips", []):
            if clip["track_id"] not in timeline.tracks:
                continue
            timeline.clips[clip["clip_id"]] = dict(clip)
            timeline.tracks[clip["track_id"]]["clips"].append(clip["clip_id"])
        for transition in data.get("transitions", []):
            timeline.transitions[transition["transition_id"]] = dict(transition)
        return timeline

    def validate(self) -> list[str]:
        """Liefert strukturelle Probleme als lesbare Liste (leer = gültig)."""
        problems: list[str] = []
        for track_id, track in self.tracks.items():
            previous_end = -1
            for clip in self.clips_on_track(track_id):
                if clip["duration_frames"] <= 0:
                    problems.append(f"clip {clip['clip_id']} hat keine Dauer")
                if clip["start_frame"] < previous_end:
                    problems.append(
                        f"clip {clip['clip_id']} überlappt auf Spur {track['name']}"
                    )
                previous_end = max(previous_end, clip["start_frame"] + clip["duration_frames"])
        return problems
