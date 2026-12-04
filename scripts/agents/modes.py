"""Director Modes & UI Engine (M2E) — Autonomous / Supervised / Collaborative / Manual modes.
"""

from __future__ import annotations

from enum import Enum
from typing import Any


class StudioMode(str, Enum):
    AUTONOMOUS = "autonomous"
    SUPERVISED = "supervised"
    COLLABORATIVE = "collaborative"
    MANUAL = "manual"


class DirectorSession:
    def __init__(self, session_id: str, mode: StudioMode = StudioMode.AUTONOMOUS) -> None:
        self.session_id = session_id
        self.mode = mode
        self.checkpoints_active = mode == StudioMode.SUPERVISED

    def set_mode(self, new_mode: StudioMode) -> None:
        self.mode = new_mode
        self.checkpoints_active = new_mode == StudioMode.SUPERVISED

    def requires_checkpoint(self, stage: str) -> bool:
        if self.mode == StudioMode.SUPERVISED:
            return stage in ["writer", "director", "editor", "qa"]
        return False
