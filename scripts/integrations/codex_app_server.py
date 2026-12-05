"""Probe the local Codex App Server over its documented stdio protocol."""

from __future__ import annotations

import json
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from version import VERSION

SYSTEM_ENV = {
    "APPDATA", "COMSPEC", "HOME", "LOCALAPPDATA", "PATH", "PATHEXT",
    "PROCESSOR_ARCHITECTURE", "PROGRAMFILES", "PROGRAMFILES(X86)", "SYSTEMDRIVE",
    "SYSTEMROOT", "USERPROFILE", "WINDIR",
}
LOCAL_HOSTS = {"127.0.0.1", "::1", "localhost"}
MAX_MESSAGE_CHARS = 65_536


class ProtocolError(ValueError):
    """The subprocess did not complete the expected protocol exchange."""


def find_codex() -> Path | None:
    executable = "codex.exe" if os.name == "nt" else "codex"
    for entry in os.get_exec_path():
        folder = Path(entry.strip('"'))
        if folder.is_absolute():
            candidate = folder / executable
            if candidate.is_file() and os.access(candidate, os.X_OK):
                return candidate
    return None


def _exchange(process: subprocess.Popen[str]) -> dict[str, Any]:
    assert process.stdin is not None and process.stdout is not None
    stdin, stdout = process.stdin, process.stdout

    def send(message: dict[str, Any]) -> None:
        stdin.write(json.dumps(message) + "\n")
        stdin.flush()

    def call(method: str, request_id: int, params: dict[str, Any]) -> dict[str, Any]:
        send({"id": request_id, "method": method, "params": params})
        while line := stdout.readline(MAX_MESSAGE_CHARS + 1):
            if len(line) > MAX_MESSAGE_CHARS:
                raise ProtocolError("App Server message exceeds the probe limit")
            message = json.loads(line)
            if not isinstance(message, dict):
                raise ProtocolError("App Server message must be an object")
            if "method" in message or message.get("id") != request_id:
                continue
            result = message.get("result")
            if not isinstance(result, dict):
                raise ProtocolError("App Server did not return a result")
            return result
        raise ProtocolError("App Server closed stdout before replying")

    hello = call("initialize", 0, {
        "clientInfo": {"name": "faceless_studio_ai", "title": "Faceless Studio AI", "version": VERSION},
    })
    send({"method": "initialized"})
    identity = call("account/read", 1, {"refreshToken": False})
    account = identity.get("account")
    account_type = account.get("type") if isinstance(account, dict) else None
    platform = hello.get("platformOs")
    requires_auth = identity.get("requiresOpenaiAuth")
    if "account" not in identity or not isinstance(requires_auth, bool):
        raise ProtocolError("App Server returned an invalid account state")
    return {
        "status": "ready",
        "platform": platform if platform in ("windows", "linux", "macos") else None,
        "account_type": account_type if account_type in ("chatgpt", "apiKey", "amazonBedrock") else None,
        "requires_openai_auth": requires_auth,
    }


def probe_codex(
    root: Path, command: tuple[str, ...] | None = None, *, timeout_s: float = 10.0,
) -> dict[str, Any]:
    if command is None:
        executable = find_codex()
        if executable is None:
            return {"status": "unavailable"}
        command = (
            str(executable), "app-server", "--listen", "stdio://",
            "-c", 'cli_auth_credentials_store="file"',
        )

    try:
        root.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix="codex-probe-", dir=root.resolve()) as profile:
            env = {name: value for name, value in os.environ.items() if name.upper() in SYSTEM_ENV}
            env.update(CODEX_HOME=profile, TEMP=profile, TMP=profile, TMPDIR=profile)
            with (
                ThreadPoolExecutor(max_workers=1) as exchange,
                subprocess.Popen(
                    command, cwd=profile, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL, text=True, encoding="utf-8",
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                ) as process,
            ):
                future = exchange.submit(_exchange, process)
                try:
                    result = future.result(timeout=timeout_s)
                    assert process.stdin is not None
                    process.stdin.close()
                    if process.wait(timeout=2) != 0:
                        return {"status": "error"}
                    return result
                finally:
                    if process.poll() is None:
                        process.kill()
    except (TimeoutError, subprocess.TimeoutExpired):
        return {"status": "timeout"}
    except (OSError, ValueError):
        return {"status": "error"}


def register_codex_routes(app: FastAPI, root: Path) -> None:
    lock = Lock()

    @app.post("/api/codex/probe")
    def codex_probe(request: Request) -> dict[str, Any]:
        origin = request.headers.get("origin")
        expected_origin = f"{request.url.scheme}://{request.url.netloc}"
        if request.url.hostname not in LOCAL_HOSTS or (origin is not None and origin != expected_origin):
            raise HTTPException(403, "Codex probe requires a local Studio origin")
        if request.headers.get("content-type", "").split(";", 1)[0].strip().lower() != "application/json":
            raise HTTPException(415, "Codex probe requires a JSON request")
        if not lock.acquire(blocking=False):
            raise HTTPException(409, "Codex probe is already running")
        try:
            return probe_codex(root)
        finally:
            lock.release()
