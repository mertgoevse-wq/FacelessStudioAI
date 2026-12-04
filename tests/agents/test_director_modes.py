"""Unit tests for M2E Director Modes (Autonomous, Supervised, Collaborative, Manual).
"""

from __future__ import annotations

import pytest
from scripts.agents.modes import StudioMode, DirectorSession


def test_studio_mode_session():
    session = DirectorSession(session_id="session_001", mode=StudioMode.SUPERVISED)
    assert session.mode == StudioMode.SUPERVISED
    assert session.requires_checkpoint("director") is True

    session.set_mode(StudioMode.AUTONOMOUS)
    assert session.mode == StudioMode.AUTONOMOUS
    assert session.requires_checkpoint("director") is False
