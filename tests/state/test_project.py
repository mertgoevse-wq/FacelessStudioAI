import sqlite3
import pytest
from scripts.state.project import ProductionProjectState

def test_project_state_revisions():
    conn = sqlite3.connect(":memory:")
    state = ProductionProjectState(conn)

    proj_id = state.create_project("Test Project", "16:9")
    state.update_scene(proj_id, "scene_1", {"title": "Intro", "duration": 10}, agent_id="director")

    history = state.get_revision_history(proj_id)
    assert len(history) == 1
    assert history[0]["agent_id"] == "director"
    assert history[0]["entity_id"] == "scene_1"
