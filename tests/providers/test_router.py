"""Tests für den AgentRouter.
"""

from __future__ import annotations

import pytest
from providers.nvidia_adapter import NvidiaAdapter
from providers.responses_adapter import ResponsesAdapter
from providers.router import AgentRouter


def test_agent_router_selection():
    router = AgentRouter()
    adapter_nvidia = NvidiaAdapter(api_key="key")
    adapter_responses = ResponsesAdapter(api_key="key")

    router.register("nvidia", adapter_nvidia)
    router.register("responses", adapter_responses)

    assert router.get_adapter("nvidia") is adapter_nvidia
    assert router.get_adapter("responses") is adapter_responses

    with pytest.raises(KeyError):
        router.get_adapter("unknown")
