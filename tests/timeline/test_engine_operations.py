"""Tests für Move, Split, Transitions, Gain und Validierung."""

from __future__ import annotations

import pytest

from scripts.timeline.engine import MultitrackTimelineEngine


def _engine():
    timeline = MultitrackTimelineEngine("proj")
    track = timeline.add_track("video", "V1")
    return timeline, track


def test_move_clip_updates_start_frame():
    timeline, track = _engine()
    clip = timeline.insert_clip(track, "a", start_frame=0, duration_frames=100)

    timeline.move_clip(clip, 40)

    assert timeline.get_clip(clip)["start_frame"] == 40


def test_move_clip_rejects_negative_start():
    timeline, track = _engine()
    clip = timeline.insert_clip(track, "a", start_frame=0, duration_frames=100)

    with pytest.raises(ValueError):
        timeline.move_clip(clip, -1)


def test_split_clip_creates_two_contiguous_clips():
    timeline, track = _engine()
    clip = timeline.insert_clip(track, "a", start_frame=100, duration_frames=200)

    left, right = timeline.split_clip(clip, 180)

    assert timeline.get_clip(left)["duration_frames"] == 80
    assert timeline.get_clip(right)["start_frame"] == 180
    assert timeline.get_clip(right)["duration_frames"] == 120
    assert len(timeline.clips_on_track(track)) == 2
    assert timeline.validate() == []


def test_split_outside_clip_is_rejected():
    timeline, track = _engine()
    clip = timeline.insert_clip(track, "a", start_frame=0, duration_frames=50)

    with pytest.raises(ValueError):
        timeline.split_clip(clip, 50)


def test_transition_requires_same_track_and_fitting_duration():
    timeline, track = _engine()
    other = timeline.add_track("video", "V2")
    first = timeline.insert_clip(track, "a", 0, 100)
    second = timeline.insert_clip(track, "b", 100, 100)
    foreign = timeline.insert_clip(other, "c", 0, 100)

    with pytest.raises(ValueError):
        timeline.add_transition(first, foreign)
    with pytest.raises(ValueError):
        timeline.add_transition(first, second, duration_frames=200)

    transition_id = timeline.add_transition(first, second, "dissolve", 12)
    assert timeline.transitions[transition_id]["type"] == "dissolve"


def test_gain_is_clamped_to_valid_range():
    timeline, track = _engine()
    clip = timeline.insert_clip(track, "a", 0, 100)

    timeline.set_clip_gain(clip, -6.5)
    assert timeline.get_clip(clip)["gain_db"] == -6.5

    with pytest.raises(ValueError):
        timeline.set_clip_gain(clip, 20)


def test_validate_detects_overlap():
    timeline, track = _engine()
    timeline.insert_clip(track, "a", 0, 100)
    timeline.insert_clip(track, "b", 50, 100)

    problems = timeline.validate()

    assert len(problems) == 1
    assert "überlappt" in problems[0]


def test_remove_clip_also_removes_its_transitions():
    timeline, track = _engine()
    first = timeline.insert_clip(track, "a", 0, 100)
    second = timeline.insert_clip(track, "b", 100, 100)
    timeline.add_transition(first, second)

    timeline.remove_clip(second)

    assert timeline.transitions == {}
    assert len(timeline.clips_on_track(track)) == 1
