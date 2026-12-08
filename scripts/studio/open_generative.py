"""Open Generative AI bridge: local Wan2GP MCP first, paid cloud never implicit.

The upstream app is MIT, but its video generation either uses MuAPI (paid,
server-side API key) or a local Wan2GP MCP server on CUDA/ROCm. This module
detects a local MCP endpoint and reports its tools. It never falls back to a
paid cloud route and never downloads a checkpoint.
"""

from __future__ import annotations

import json
import os
import urllib.request
from typing import Any

from fastapi import FastAPI, Request
from integrations.local_request import local_origin

DEFAULT_MCP = "http://127.0.0.1:7866/mcp"


def endpoint() -> str:
    return os.environ.get("FACELESS_OPEN_GENERATIVE_MCP", DEFAULT_MCP).strip()


def _tools() -> list[str]:
    payload = json.dumps({
        "jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {},
    }).encode()
    request = urllib.request.Request(
        endpoint(), data=payload,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=1.5) as response:
        body = json.loads(response.read(500_000))
    tools = body.get("result", {}).get("tools", [])
    return [str(tool.get("name", "")) for tool in tools if isinstance(tool, dict)]


def status() -> dict[str, Any]:
    try:
        tools = _tools()
    except Exception as error:  # noqa: BLE001 - optional local daemon
        return {
            "id": "open-generative-ai",
            "label": "Open Generative AI (local Wan2GP)",
            "available": False,
            "reason": (
                f"No local Wan2GP MCP endpoint at {endpoint()} "
                f"({type(error).__name__}). Start Wan2GP or use the code-film engine."
            ),
            "endpoint": endpoint(),
            "license": "MIT (upstream); Wan2GP model licences vary",
            "paid_cloud": False,
        }
    generation = [name for name in tools if "wan" in name.lower() or "generate" in name.lower()]
    return {
        "id": "open-generative-ai",
        "label": "Open Generative AI (local Wan2GP)",
        "available": bool(generation),
        "reason": "" if generation else "The local MCP endpoint exposes no Wan generation tool.",
        "endpoint": endpoint(),
        "tools": tools,
        "license": "MIT (upstream); Wan2GP model licences vary",
        "paid_cloud": False,
    }


def register_open_generative_routes(app: FastAPI) -> None:
    @app.get("/api/studio/open-generative/status")
    def open_generative_status(request: Request) -> dict[str, Any]:
        local_origin(request)
        return {"engine": status()}
