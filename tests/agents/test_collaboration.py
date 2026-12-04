import pytest
from scripts.agents.collaboration import AgentCollaborator

def test_agent_collaboration_handoff():
    collab = AgentCollaborator()
    msg = collab.send_message(sender="director", receiver="visual_agent", content="Scene 4 tracking shot required.")
    assert msg["sender"] == "director"
    assert msg["receiver"] == "visual_agent"

    revision = collab.request_revision("qa", "editor", "Audio sync issue in scene 4")
    assert revision["status"] == "pending_revision"

    collab.pause_agent("visual_agent")
    assert collab.is_paused("visual_agent") is True

    collab.resume_agent("visual_agent")
    assert collab.is_paused("visual_agent") is False
