"""Expose one local Studio project as MCP tools over stdio."""

from __future__ import annotations

import argparse
import http.client
import json
import re
import sys

from app_paths import data_root

PROTOCOL_VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
ORIGIN = r"http://127\.0\.0\.1:([1-9][0-9]{0,4})"
DISCOVERY_PATH = "/api/studio/control/tools"
RECEIPT_SCHEMA = {
    "type": "object",
    "properties": {
        "request_id": {"type": "string"},
        "project_id": {"type": "string"},
        "elapsed_ms": {"type": "number"},
    },
    "required": ["request_id", "project_id", "elapsed_ms"],
}


class StudioError(Exception):
    """Studio could not perform the requested operation."""


def parse_origin(origin: str) -> int:
    match = re.fullmatch(ORIGIN + r"(?:/studio/|/)?", origin)
    if match is None or int(match[1]) > 65535:
        raise argparse.ArgumentTypeError("Use http://127.0.0.1:<port> for --base.")
    return int(match[1])


def parse_project_id(value: str) -> str:
    if re.fullmatch(r"proj_[0-9a-f]{12}", value) is None:
        raise argparse.ArgumentTypeError("Use an existing Studio project ID (proj_ followed by 12 hex digits).")
    return value


def launcher_port() -> int:
    latest = None
    try:
        with (data_root() / "launcher.log").open(encoding="utf-8", errors="replace") as log:
            for line in log:
                match = re.search(r" Studio läuft auf (" + ORIGIN + r"/studio/)\s*$", line)
                if match is not None:
                    latest = match[1]
    except OSError as error:
        raise StudioError("Start Studio or pass its loopback URL with --base.") from error
    if latest is None:
        raise StudioError("No Studio URL in launcher.log. Start Studio or pass --base.")
    try:
        return parse_origin(latest)
    except argparse.ArgumentTypeError as error:
        raise StudioError(str(error)) from error


def tool_definition(item: dict, name: str, version: str) -> dict:
    definition = {"name": name, "description": item["description"], "inputSchema": item["input_schema"]}
    if version != "2024-11-05":
        definition["annotations"] = {"readOnlyHint": not item["mutates"]}
    if version >= "2025-06-18":
        result_schema = dict(item["output_schema"])
        schema = {
            "type": "object",
            "properties": {
                "tool": {"const": item["name"]},
                "result": result_schema,
                "receipt": RECEIPT_SCHEMA,
            },
            "required": ["tool", "result", "receipt"],
        }
        # Pydantic's local references resolve from the root of the MCP schema.
        if "$defs" in result_schema:
            schema["$defs"] = result_schema.pop("$defs")
        definition["outputSchema"] = schema
    return definition


class Bridge:
    def __init__(self, project_id: str, port: int | None):
        self.project_id = project_id
        self.port = port
        self.registry: dict | None = None
        self.protocol_version = PROTOCOL_VERSIONS[0]

    def request(self, method: str, path: str, body: dict | None = None, timeout: int = 15) -> dict:
        if self.port is None:
            self.port = launcher_port()
        # HTTPConnection sends directly to the pinned address without proxies or redirects.
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=timeout)
        try:
            headers = {"Accept": "application/json"}
            wire_body = None
            if body is not None:
                headers["Content-Type"] = "application/json"
                wire_body = json.dumps(body, allow_nan=False)
            connection.request(method, path, body=wire_body, headers=headers)
            response = connection.getresponse()
            if 300 <= response.status < 400:
                raise StudioError("Studio returned an unexpected redirect.")
            if response.status >= 500:
                raise StudioError(f"Studio returned HTTP {response.status}.")
            payload = json.loads(response.read())
            if not isinstance(payload, dict):
                raise StudioError("Studio returned an invalid response.")
            if response.status != 200:
                detail = payload.get("detail")
                raise StudioError(f"Studio returned HTTP {response.status}: {detail or 'request failed'}.")
            return payload
        except TimeoutError as error:
            raise StudioError("Studio timed out. Check project state before repeating an action.") from error
        except (OSError, http.client.HTTPException, ValueError) as error:
            raise StudioError(f"Could not read the Studio API at http://127.0.0.1:{self.port}.") from error
        finally:
            connection.close()

    def discover(self) -> dict:
        if self.registry is None:
            payload = self.request("GET", DISCOVERY_PATH)
            if payload.get("version") != 1 or not isinstance(payload.get("tools"), list):
                raise StudioError("Studio Control v1 discovery is unavailable.")
            registry = {}
            for item in payload["tools"]:
                if not isinstance(item, dict):
                    raise StudioError("Studio returned an invalid tool definition.")
                name = item.get("name")
                if (not isinstance(name, str) or re.fullmatch(r"studio\.[a-z0-9_]{1,73}", name) is None
                    or not isinstance(item.get("description"), str) or not isinstance(item.get("mutates"), bool)
                    or any(not isinstance(item.get(field), dict) for field in ("input_schema", "output_schema"))):
                    raise StudioError("Studio returned an invalid tool definition.")
                registry[name.replace(".", "_")] = item
            self.registry = registry
        return self.registry

    def call(self, item: dict, arguments: dict) -> dict:
        timeout = 60 if item["mutates"] else 15
        if item["name"] == "studio.place_storyboard" and arguments.get("style") in {"motion", "comfy"}:
            timeout = 1800
        if item["name"] == "studio.comfy_storyboard":
            # One CPU image per shot can take minutes; the Studio enforces its own budget.
            timeout = 1800
        if item["name"] == "studio.comfy_image":
            timeout = 1200
        if item["name"] == "studio.narrate_draft":
            # SAPI can take minutes for the 4,000-character API limit.
            timeout = 300
        payload = self.request(
            "POST", f"/api/studio/projects/{self.project_id}/control/call",
            body={"name": item["name"], "arguments": arguments}, timeout=timeout,
        )
        receipt = payload.get("receipt")
        if (payload.get("tool") != item["name"] or not isinstance(payload.get("result"), dict)
            or not isinstance(receipt, dict) or receipt.get("project_id") != self.project_id):
            raise StudioError("Studio returned an invalid call receipt.")
        reply = {"content": [{"type": "text", "text": json.dumps(payload)}]}
        if self.protocol_version >= "2025-06-18":
            reply["structuredContent"] = payload
        return reply

    def handle(self, request: object) -> dict | None:
        if (not isinstance(request, dict) or request.get("jsonrpc") != "2.0"
            or not isinstance(request.get("method"), str)):
            return rpc_error(None, -32600, "Invalid Request")
        if "id" not in request:
            return None
        request_id = request["id"]
        if type(request_id) not in (int, str):
            return rpc_error(None, -32600, "Invalid Request")
        method = request["method"]
        params = request.get("params", {})
        if not isinstance(params, dict):
            return rpc_error(request_id, -32602, "Invalid params")
        try:
            if method == "initialize":
                version = params.get("protocolVersion")
                if not isinstance(version, str):
                    return rpc_error(request_id, -32602, "Expected protocolVersion in initialize")
                self.protocol_version = version if version in PROTOCOL_VERSIONS else PROTOCOL_VERSIONS[0]
                result = {
                    "protocolVersion": self.protocol_version,
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "faceless-studio", "version": "1.0.0"},
                    "instructions": f"Tools operate on Studio project {self.project_id}.",
                }
            elif method == "ping":
                result = {}
            elif method == "tools/list":
                result = {"tools": [
                    tool_definition(item, name, self.protocol_version)
                    for name, item in sorted(self.discover().items())
                ]}
            elif method == "tools/call":
                name = params.get("name")
                arguments = params.get("arguments", {})
                if not isinstance(name, str) or not isinstance(arguments, dict):
                    return rpc_error(request_id, -32602, "Expected a tool name and argument object")
                item = self.discover().get(name)
                if item is None:
                    return rpc_error(request_id, -32602, "Unknown Studio tool")
                result = self.call(item, arguments)
            else:
                return rpc_error(request_id, -32601, "Method not found")
        except StudioError as error:
            if method != "tools/call":
                return rpc_error(request_id, -32603, str(error))
            result = {"isError": True, "content": [{"type": "text", "text": str(error)}]}
        return {"jsonrpc": "2.0", "id": request_id, "result": result}


def rpc_error(request_id: int | str | None, code: int, message: str) -> dict:
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-id", required=True, type=parse_project_id)
    parser.add_argument("--base", type=parse_origin, help="Studio URL. Defaults to the latest launcher.log entry.")
    args = parser.parse_args()
    bridge = Bridge(args.project_id, args.base)
    for line in sys.stdin.buffer:
        try:
            message = json.loads(line.decode("utf-8"))
        except (UnicodeError, ValueError):
            response = rpc_error(None, -32700, "Parse error")
        else:
            response = bridge.handle(message)
        if response is not None:
            # ASCII output is valid UTF-8 even on a legacy Windows console code page.
            print(json.dumps(response), flush=True)


if __name__ == "__main__":
    main()
