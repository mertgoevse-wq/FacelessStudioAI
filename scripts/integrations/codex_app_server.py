"""Probe the local Codex App Server over its documented stdio protocol."""

from __future__ import annotations

import json
import os
import subprocess
import time
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from integrations.local_request import local_origin
from version import VERSION

SYSTEM_ENV = {
    "APPDATA", "COMSPEC", "HOME", "LOCALAPPDATA", "PATH", "PATHEXT",
    "PROCESSOR_ARCHITECTURE", "PROGRAMFILES", "PROGRAMFILES(X86)", "SYSTEMDRIVE",
    "SYSTEMROOT", "USERPROFILE", "WINDIR",
}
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
    thread_events: set[str] = set()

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
            if message.get("method") == "thread/started":
                params = message.get("params")
                thread = params.get("thread") if isinstance(params, dict) else None
                thread_id = thread.get("id") if isinstance(thread, dict) else None
                if isinstance(thread_id, str):
                    thread_events.add(thread_id)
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
    response = call("thread/start", 2, {
        "ephemeral": True, "sandbox": "read-only", "approvalPolicy": "never",
        "serviceName": "faceless_studio_ai",
    })
    thread = response.get("thread")
    sandbox = response.get("sandbox")
    if (
        not isinstance(thread, dict) or thread.get("ephemeral") is not True
        or not isinstance(thread.get("id"), str)
        or not isinstance(sandbox, dict) or sandbox.get("type") != "readOnly"
        or sandbox.get("networkAccess") is not False
    ):
        raise ProtocolError("App Server did not create an isolated thread")
    thread_id = thread["id"]
    detached = call("thread/unsubscribe", 3, {"threadId": thread_id})
    if detached.get("status") != "unsubscribed":
        raise ProtocolError("App Server did not detach the probe thread")
    return {
        "status": "ready",
        "platform": platform if platform in ("windows", "linux", "macos") else None,
        "account_type": account_type if account_type in ("chatgpt", "apiKey", "amazonBedrock") else None,
        "requires_openai_auth": requires_auth,
        "session": "ephemeral",
        "thread_started_event": thread_id in thread_events,
    }


@contextmanager
def _temporary_profile(root: Path) -> Iterator[str]:
    directory = TemporaryDirectory(prefix="codex-probe-", dir=root.resolve(), ignore_cleanup_errors=True)
    try:
        yield directory.name
    finally:
        for delay in (0, 0.1, 0.25, 0.5, 1):
            if delay:
                # Windows can retain a short-lived directory handle after Codex exits.
                time.sleep(delay)
            directory.cleanup()
            if not Path(directory.name).exists():
                break
        else:
            raise OSError("Temporary Codex profile remained locked")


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
            "--disable", "shell_snapshot", "--disable", "shell_tool", "--disable", "remote_plugin",
        )

    try:
        root.mkdir(parents=True, exist_ok=True)
        with _temporary_profile(root) as profile:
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
        local_origin(request, json_post=True)
        if not lock.acquire(blocking=False):
            raise HTTPException(409, "Codex probe is already running")
        try:
            return probe_codex(root)
        finally:
            lock.release()
