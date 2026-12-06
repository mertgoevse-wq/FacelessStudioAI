"""Verify Studio Control through the MCP server's stdio entry point."""

import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

PROJECT_ID = "proj_0123456789ab"
INPUT_SCHEMA = {"type": "object", "properties": {"event_id": {"type": "integer"}}}
OUTPUT_SCHEMA = {
    "type": "object",
    "$defs": {"Event": {"type": "object"}},
    "properties": {"event": {"$ref": "#/$defs/Event"}},
}


def request(request_id, method, params=None):
    return {"jsonrpc": "2.0", "id": request_id, "method": method, "params": params or {}}


def run_bridge(project_root, args, messages, env=None):
    return subprocess.run(
        [sys.executable, str(project_root / "scripts" / "studio_control_mcp.py"), *args],
        input="".join(json.dumps(message) + "\n" for message in messages),
        capture_output=True, encoding="utf-8", timeout=10, env=env, check=False,
    )


@pytest.fixture()
def studio():
    calls = []

    class StudioHandler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def reply(self, body, status=200):
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(body).encode())

        def do_GET(self):
            calls.append(("GET", self.path))
            self.reply({"version": 1, "tools": [{
                "name": "studio.verify_action", "description": "Verify this project.",
                "mutates": False, "input_schema": INPUT_SCHEMA, "output_schema": OUTPUT_SCHEMA,
            }]})

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            calls.append(("POST", self.path, body))
            if not isinstance(body["arguments"].get("event_id"), int):
                self.reply({"detail": "event_id must be an integer"}, 422)
                return
            self.reply({
                "tool": body["name"], "receipt": {
                    "request_id": "test", "project_id": PROJECT_ID, "elapsed_ms": 1.0,
                }, "result": {"event": {"message": "Grüße"}},
            })

    with ThreadingHTTPServer(("127.0.0.1", 0), StudioHandler) as server:
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        try:
            yield server.server_port, calls
        finally:
            server.shutdown()
            thread.join()


def test_stdio_preserves_typed_calls_and_receipts(project_root, tmp_path, studio):
    port, calls = studio
    (tmp_path / "launcher.log").write_text(
        f"2026-12-06 10:00:00 Studio läuft auf http://127.0.0.1:1/studio/\n"
        f"2026-12-06 11:00:00 Studio läuft auf http://127.0.0.1:{port}/studio/\n",
        encoding="utf-8",
    )
    process = run_bridge(project_root, ["--project-id", PROJECT_ID], [
        request(1, "initialize", {"protocolVersion": "2025-11-25"}),
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        request(2, "tools/list"),
        request(3, "tools/call", {"name": "studio_verify_action", "arguments": {"event_id": 7}}),
        request(4, "tools/call", {"name": "studio_verify_action", "arguments": {"event_id": "7"}}),
        request(5, "tools/call", {"name": "http_get", "arguments": {"url": "https://example.test"}}),
        {"jsonrpc": "2.0", "method": "tools/call",
         "params": {"name": "studio_verify_action", "arguments": {"event_id": 7}}},
    ], {**os.environ, "FACELESS_DATA_DIR": str(tmp_path), "HTTP_PROXY": "http://127.0.0.1:1"})

    assert process.returncode == 0, process.stderr
    initialize, discovery, success, failure, unknown = map(json.loads, process.stdout.splitlines())
    assert initialize["result"]["protocolVersion"] == "2025-11-25"
    tool, = discovery["result"]["tools"]
    assert tool["name"] == "studio_verify_action"
    assert tool["inputSchema"] == INPUT_SCHEMA
    assert tool["outputSchema"]["$defs"] == OUTPUT_SCHEMA["$defs"]
    assert tool["annotations"]["readOnlyHint"] is True
    result = success["result"]
    assert result["structuredContent"]["receipt"]["project_id"] == PROJECT_ID
    assert result["structuredContent"]["result"]["event"]["message"] == "Grüße"
    assert json.loads(result["content"][0]["text"]) == result["structuredContent"]
    assert failure["result"]["isError"] is True
    assert "event_id must be an integer" in failure["result"]["content"][0]["text"]
    assert unknown["error"]["code"] == -32602
    assert calls == [
        ("GET", "/api/studio/control/tools"),
        ("POST", f"/api/studio/projects/{PROJECT_ID}/control/call",
         {"name": "studio.verify_action", "arguments": {"event_id": 7}}),
        ("POST", f"/api/studio/projects/{PROJECT_ID}/control/call",
         {"name": "studio.verify_action", "arguments": {"event_id": "7"}}),
    ]


@pytest.mark.parametrize("base", [
    "http://example.test:8080", "http://localhost:8080", "http://127.0.0.1:8080@host.test",
    "http://127.0.0.1:8080/api", "http://127.0.0.1:8080?query=x",
])
def test_rejects_noncanonical_origins(project_root, base):
    process = run_bridge(project_root, ["--project-id", PROJECT_ID, "--base", base], [])
    assert process.returncode == 2
    assert "http://127.0.0.1:<port>" in process.stderr


@pytest.mark.parametrize("args", [[], ["--project-id", "../api/studio"]])
def test_requires_an_explicit_project_id(project_root, args):
    process = run_bridge(project_root, args, [])
    assert process.returncode == 2
    assert "--project-id" in process.stderr
