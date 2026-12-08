"""The local Wan2GP MCP bridge speaks the documented v1 contract."""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from studio import open_generative


class _WanGpHandler(BaseHTTPRequestHandler):
    def log_message(self, *_args):
        return

    def _send(self, status: int, body: bytes, content_type: str = "application/json") -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/media.mp4":
            self._send(200, b"fake-mp4", "video/mp4")
        else:
            self._send(404, b"missing", "text/plain")

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        request = json.loads(self.rfile.read(length))
        method = request.get("method")
        if method == "initialize":
            result = {"serverInfo": {"name": "WanGP", "version": "test"}}
        elif method == "notifications/initialized":
            self._send(202, b"")
            return
        elif method == "tools/list":
            result = {"tools": [
                {"name": "wangp_generate"}, {"name": "wangp_get_job"},
                {"name": "wangp_get_model_availability"},
                {"name": "wangp_create_gallery_download"},
            ]}
        elif method == "tools/call":
            name = request["params"]["name"]
            if name == "wangp_generate":
                payload = {"job_id": "job-1", "done": False}
            elif name == "wangp_get_job":
                payload = {
                    "job_id": "job-1", "done": True,
                    "events": [{"kind": "progress", "data": {"phase": "inference", "progress": 100}}],
                    "result": {
                        "success": True,
                        "gallery_items": [{"media_id": "media-1", "media_type": "video"}],
                    },
                }
            elif name == "wangp_get_model_availability":
                payload = {"status": "available"}
            elif name == "wangp_create_gallery_download":
                payload = {"download_url": "/media.mp4", "filename": "shot.mp4"}
            else:
                payload = {}
            result = {"content": [{"type": "text", "text": json.dumps(payload)}]}
        else:
            result = {}
        body = json.dumps({"jsonrpc": "2.0", "id": request.get("id"), "result": result}).encode()
        self._send(200, body)


class _UnknownClient:
    def __init__(self, *_args, **_kwargs):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return None

    def probe(self):
        return {"server": "WanGP", "version": "test", "tools": []}

    def availability(self):
        return {"status": "unknown"}


def test_unknown_model_availability_is_not_treated_as_available(monkeypatch):
    monkeypatch.setattr(open_generative, "McpClient", _UnknownClient)
    report = open_generative.status()
    assert report["available"] is False
    assert "not confirmed" in report["reason"]


def test_installed_and_boolean_available_are_ready(monkeypatch):
    class InstalledClient(_UnknownClient):
        def availability(self):
            return {"status": "installed"}

    class BooleanClient(_UnknownClient):
        def availability(self):
            return {"available": True}

    monkeypatch.setattr(open_generative, "McpClient", InstalledClient)
    assert open_generative.status()["available"] is True
    monkeypatch.setattr(open_generative, "McpClient", BooleanClient)
    assert open_generative.status()["available"] is True


def test_wan2gp_handshake_generation_and_download(tmp_path, monkeypatch):
    server = ThreadingHTTPServer(("127.0.0.1", 0), _WanGpHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        url = f"http://127.0.0.1:{server.server_port}/mcp"
        monkeypatch.setenv("FACELESS_OPEN_GENERATIVE_MCP", url)
        with open_generative.McpClient(url) as client:
            assert client.probe()["server"] == "WanGP"
            assert client.availability()["status"] == "available"
            data, suffix, job_id = client.generate(
                prompt="A paper lighthouse.", negative="text", width=1280, height=720,
                seconds=3, fps=24, seed=7,
            )
        assert data == b"fake-mp4"
        assert suffix == ".mp4" and job_id == "job-1"
        status = open_generative.status()
        assert status["available"] is True
        assert status["model_type"] == "t2v_1.3B"
        assert status["paid_cloud"] is False
    finally:
        server.shutdown()
        server.server_close()
