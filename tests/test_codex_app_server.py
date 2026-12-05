"""Exercise the stdio transport with an isolated fake Codex process."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from integrations import codex_app_server


def test_probe_initializes_reads_account_and_filters_account_data(tmp_path, monkeypatch):
    child = """
import json
import os
import sys
from pathlib import Path

assert Path(os.environ["CODEX_HOME"]) == Path.cwd()
assert "OPENAI_API_KEY" not in os.environ
assert "ACCESS_TOKEN" not in os.environ
request = json.loads(input())
assert request["method"] == "initialize"
assert request["params"]["clientInfo"]["name"] == "faceless_studio_ai"
print(json.dumps({"id": request["id"], "result": {"platformOs": "windows"}}), flush=True)
assert json.loads(input()) == {"method": "initialized"}
request = json.loads(input())
assert request["method"] == "account/read"
assert request["params"] == {"refreshToken": False}
print(json.dumps({"method": "account/updated", "params": {"authMode": "chatgpt"}}), flush=True)
print(json.dumps({"id": request["id"], "result": {
    "account": {"type": "chatgpt", "email": "private@example.test", "accessToken": "fake"},
    "requiresOpenaiAuth": True,
}}), flush=True)
request = json.loads(input())
assert request["method"] == "thread/start"
assert request["params"]["ephemeral"] is True
assert request["params"]["sandbox"] == "read-only"
assert request["params"]["approvalPolicy"] == "never"
print(json.dumps({"id": request["id"], "result": {
    "thread": {"id": "test-thread", "ephemeral": True},
    "sandbox": {"type": "readOnly", "networkAccess": False},
}}), flush=True)
print(json.dumps({"method": "thread/started", "params": {"thread": {"id": "test-thread"}}}), flush=True)
request = json.loads(input())
assert request["method"] == "thread/unsubscribe"
assert request["params"] == {"threadId": "test-thread"}
print(json.dumps({"id": request["id"], "result": {"status": "unsubscribed"}}), flush=True)
assert sys.stdin.read() == ""
"""
    monkeypatch.setenv("OPENAI_API_KEY", "fake")
    monkeypatch.setenv("ACCESS_TOKEN", "fake")
    result = codex_app_server.probe_codex(tmp_path, (sys.executable, "-c", child))
    assert result == {
        "status": "ready", "platform": "windows", "account_type": "chatgpt",
        "requires_openai_auth": True, "session": "ephemeral", "thread_started_event": True,
    }
    assert list(tmp_path.iterdir()) == []


def test_probe_times_out_and_removes_isolated_profile(tmp_path):
    result = codex_app_server.probe_codex(
        tmp_path, (sys.executable, "-c", "import time; time.sleep(20)"), timeout_s=0.25
    )
    assert result == {"status": "timeout"}
    assert list(tmp_path.iterdir()) == []


def test_probe_handles_invalid_server_response(tmp_path):
    result = codex_app_server.probe_codex(
        tmp_path, (sys.executable, "-c", "input(); print('invalid protocol', flush=True)")
    )
    assert result == {"status": "error"}


def test_probe_reports_missing_executable(tmp_path, monkeypatch):
    monkeypatch.setattr(codex_app_server, "find_codex", lambda: None)
    assert codex_app_server.probe_codex(tmp_path) == {"status": "unavailable"}


def test_probe_route_requires_same_origin_when_called_from_browser(tmp_path, monkeypatch):
    calls: list[Path] = []

    def probe(root):
        calls.append(root)
        return {"status": "unavailable"}

    monkeypatch.setattr(codex_app_server, "probe_codex", probe)
    app = FastAPI()
    codex_app_server.register_codex_routes(app, tmp_path)
    client = TestClient(app, base_url="http://127.0.0.1:8080")
    route = "/api/codex/probe"
    assert client.post(route).status_code == 415
    assert client.post(route, json={}, headers={"Origin": "http://127.0.0.1:8081"}).status_code == 403
    assert client.post(route, json={}, headers={"Origin": str(client.base_url)}).json() == {
        "status": "unavailable",
    }
    assert calls == [tmp_path]
