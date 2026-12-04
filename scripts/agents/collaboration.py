"""Multi-Agent Collaboration, Review Loops & Human Direction (M2F.6).
"""

from __future__ import annotations

import uuid
from typing import Any


class AgentCollaborator:
    """Verwaltet strukturierte Nachrichten zwischen Agenten, Revisionsschleifen und Human-in-the-Loop Freigaben."""

    def __init__(self) -> None:
        self.messages: list[dict[str, Any]] = []
        self.revisions: list[dict[str, Any]] = []
        self.paused_agents: set[str] = set()

    def send_message(self, sender: str, receiver: str, content: str) -> dict[str, Any]:
        msg_id = str(uuid.uuid4())
        msg = {
            "message_id": msg_id,
            "sender": sender,
            "receiver": receiver,
            "content": content,
            "status": "delivered",
        }
        self.messages.append(msg)
        return msg

    def request_revision(self, qa_agent: str, target_agent: str, reason: str) -> dict[str, Any]:
        rev_id = str(uuid.uuid4())
        revision = {
            "revision_id": rev_id,
            "qa_agent": qa_agent,
            "target_agent": target_agent,
            "reason": reason,
            "status": "pending_revision",
        }
        self.revisions.append(revision)
        return revision

    def pause_agent(self, agent_id: str) -> None:
        self.paused_agents.add(agent_id)

    def resume_agent(self, agent_id: str) -> None:
        self.paused_agents.discard(agent_id)

    def is_paused(self, agent_id: str) -> bool:
        return agent_id in self.paused_agents
