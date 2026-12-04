import pytest
from scripts.timeline.engine import MultitrackTimelineEngine

def test_timeline_add_and_trim_clip():
    timeline = MultitrackTimelineEngine("proj_1")
    track_id = timeline.add_track("video", "V1")
    clip_id = timeline.insert_clip(track_id, "asset_1", start_frame=0, duration_frames=150)

    clip = timeline.get_clip(clip_id)
    assert clip["duration_frames"] == 150

    timeline.trim_clip(clip_id, new_duration=300)
    assert timeline.get_clip(clip_id)["duration_frames"] == 300
