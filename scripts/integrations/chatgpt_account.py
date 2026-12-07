"""Desktop Sign in with ChatGPT and account-specific model discovery."""

from __future__ import annotations

import base64
import hashlib
import json
import secrets
import sqlite3
import time
import uuid
import webbrowser
from collections.abc import Callable, Iterator
from contextlib import closing, contextmanager
from dataclasses import dataclass
from pathlib import Path
from threading import Lock
from typing import Any
from urllib.parse import urlencode

import httpx
import jwt
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse
from integrations.local_request import local_origin
from providers.credentials import ProtectError, SecretProtector
from pydantic import BaseModel, Field

ISSUER = "https://auth.openai.com"
AUTHORIZE = f"{ISSUER}/api/accounts/authorize"
TOKEN = f"{ISSUER}/api/accounts/oauth/token"
JWKS = f"{ISSUER}/.well-known/jwks.json"
METADATA = f"{ISSUER}/.well-known/openid-configuration"
REVOKE = f"{ISSUER}/api/accounts/oauth/revoke"
RESOURCE = "https://api.openai.com/v1"
CALLBACK = "/auth/callback"
DYNAMIC_CLIENT = "dynamic_agent_client"
PLAN_SCOPES = {"resource.invoke", "chatgpt.tokens.use.direct"}
AUTH_SCOPES = "openid profile email offline_access resource.invoke chatgpt.tokens.use.direct"


class OAuthError(Exception):
    """A safe, user-facing OAuth error."""


@dataclass(frozen=True)
class PendingLogin:
    account_id: str | None
    client_id: str
    subject: str | None
    redirect_uri: str
    state: str
    nonce: str
    verifier: str
    deadline: float


class LoginRequest(BaseModel):
    account_id: str | None = Field(default=None, max_length=40)


class PlanPrompt(BaseModel):
    model: str = Field(min_length=1, max_length=120, pattern=r"^[a-zA-Z0-9._-]+$")
    prompt: str = Field(min_length=1, max_length=8000)


def _plan_permission(record: dict[str, Any]) -> bool:
    return PLAN_SCOPES.issubset(record.get("scopes", []))


class ChatGPTAccounts:
    def __init__(
        self, database: Path, protector: SecretProtector, *,
        transport: httpx.BaseTransport | None = None,
        open_browser: Callable[[str], bool] = webbrowser.open,
    ) -> None:
        self.database = database
        self.protector = protector
        self.transport = transport
        self.open_browser = open_browser
        self.lock = Lock()
        self.pending: PendingLogin | None = None
        self.login_status = "idle"

    @contextmanager
    def _records(self, *, write: bool = False) -> Iterator[dict[str, Any]]:
        self.database.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.database, timeout=30)) as database, database:
            database.execute("CREATE TABLE IF NOT EXISTS chatgpt_vault (id INTEGER PRIMARY KEY, data BLOB)")
            if write:
                # Hold the database write lock while rotating or revoking a refresh token.
                database.execute("BEGIN IMMEDIATE")
            row = database.execute("SELECT data FROM chatgpt_vault WHERE id = 1").fetchone()
            if row:
                storage = json.loads(self.protector.unprotect(row[0]))
            else:
                storage = {"host": f"urn:uuid:{uuid.uuid4()}", "active": None, "accounts": {}}
            yield storage
            if write:
                encrypted = self.protector.protect(json.dumps(storage, ensure_ascii=False))
                database.execute("INSERT OR REPLACE INTO chatgpt_vault VALUES (1, ?)", (encrypted,))

    def _request(
        self, method: str, url: str, *, data: dict[str, str] | None = None, token: str | None = None,
    ) -> httpx.Response:
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        with httpx.Client(timeout=10, trust_env=False, transport=self.transport) as client:
            return client.request(method, url, data=data, headers=headers)

    def _tokens(self, data: dict[str, str]) -> dict[str, Any]:
        response = self._request("POST", TOKEN, data={**data, "resource": RESOURCE})
        if response.status_code in (400, 401, 403):
            raise OAuthError("OpenAI hat die Anmeldung abgelehnt. Melde dich erneut an.")
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, dict):
            raise OAuthError("OpenAI hat eine ungültige Token-Antwort geliefert.")
        lifetime = payload.get("expires_in")
        if (
            not isinstance(payload.get("access_token"), str)
            or not payload["access_token"]
            or not isinstance(lifetime, int)
            or isinstance(lifetime, bool)
            or lifetime <= 0
            or str(payload.get("token_type", "")).casefold() != "bearer"
        ):
            raise OAuthError("OpenAI hat eine ungültige Token-Antwort geliefert.")
        return payload

    def _claims(self, id_token: str, client_id: str, nonce: str) -> dict[str, Any]:
        header = jwt.get_unverified_header(id_token)
        if header.get("alg") != "RS256" or not isinstance(header.get("kid"), str):
            raise OAuthError("Die OpenAI-Signatur konnte nicht geprüft werden.")
        response = self._request("GET", JWKS)
        response.raise_for_status()
        key = jwt.PyJWKSet.from_dict(response.json())[header["kid"]]
        claims = jwt.decode(
            id_token, key.key, algorithms=["RS256"], issuer=ISSUER, audience=client_id,
            options={"require": ["iss", "aud", "exp", "sub", "nonce"]},
        )
        if claims.get("nonce") != nonce or not claims["sub"]:
            raise OAuthError("Die OpenAI-Anmeldeantwort gehört nicht zu diesem Anmeldeversuch.")
        return claims

    @staticmethod
    def _store_tokens(record: dict[str, Any], tokens: dict[str, Any]) -> None:
        scopes = tokens.get("scope")
        record.update(
            access_token=tokens["access_token"], expires_at=time.time() + tokens["expires_in"],
            scopes=scopes.split() if isinstance(scopes, str) else record.get("scopes", []),
        )
        if isinstance(tokens.get("refresh_token"), str) and tokens["refresh_token"]:
            record["refresh_token"] = tokens["refresh_token"]

    def _pending_login(self) -> PendingLogin | None:
        if self.pending and self.pending.deadline <= time.monotonic():
            self.pending = None
            self.login_status = "expired"
        return self.pending

    def begin(self, redirect_uri: str, account_id: str | None) -> None:
        with self.lock:
            if self._pending_login():
                raise OAuthError("Eine Anmeldung läuft bereits.")
            with self._records(write=True) as storage:
                record = storage["accounts"].get(account_id)
                if account_id and record is None:
                    raise OAuthError("Das gespeicherte Konto ist nicht verfügbar.")
                host = storage["host"]
            self.pending = attempt = PendingLogin(
                account_id=account_id, client_id=record["client_id"] if record else DYNAMIC_CLIENT,
                subject=record["subject"] if record else None, redirect_uri=redirect_uri,
                state=secrets.token_urlsafe(32), nonce=secrets.token_urlsafe(32),
                verifier=secrets.token_urlsafe(48), deadline=time.monotonic() + 600,
            )
            challenge = hashlib.sha256(attempt.verifier.encode("ascii")).digest()
            query = {
                "client_id": attempt.client_id, "ext_agent_host_id": host, "response_type": "code",
                "redirect_uri": redirect_uri, "scope": AUTH_SCOPES, "resource": RESOURCE,
                "state": attempt.state, "nonce": attempt.nonce, "code_challenge_method": "S256",
                "code_challenge": base64.urlsafe_b64encode(challenge).rstrip(b"=").decode("ascii"),
            }
            if record is None:
                query["agent_name_hint"] = "Faceless Studio AI"
            try:
                opened = self.open_browser(f"{AUTHORIZE}?{urlencode(query)}")
            except (OSError, webbrowser.Error):
                opened = False
            if not opened:
                self.pending = None
                self.login_status = "failed"
                raise OAuthError("Der Systembrowser konnte nicht geöffnet werden.")
            self.login_status = "awaiting"

    def cancel(self) -> None:
        with self.lock:
            if self._pending_login():
                self.pending = None
                self.login_status = "cancelled"

    def complete(self, request: Request) -> bool:
        query = request.query_params
        with self.lock:
            attempt = self._pending_login()
            if not attempt or str(request.url.replace(query="")) != attempt.redirect_uri:
                return False
            if len(query.getlist("state")) != 1 or not secrets.compare_digest(
                query["state"].encode(), attempt.state.encode(),
            ):
                return False
            if any(len(query.getlist(name)) > 1 for name in ("code", "client_id", "error")):
                return False
            self.pending = None
            if query.get("error"):
                self.login_status = "denied" if query["error"] == "access_denied" else "failed"
                return True
            try:
                self._finish(attempt, query.get("code"), query.get("client_id"))
            except (
                OAuthError, ProtectError, httpx.HTTPError, jwt.PyJWTError,
                KeyError, OSError, ValueError, sqlite3.Error,
            ):
                self.login_status = "failed"
            else:
                self.login_status = "connected"
            return True

    def _finish(self, attempt: PendingLogin, code: str | None, returned_client_id: str | None) -> None:
        client_id = returned_client_id or attempt.client_id
        if not code or not client_id.startswith("oaiapp_") or (
            attempt.account_id and attempt.client_id != client_id
        ):
            raise OAuthError("Die ChatGPT-Registrierung konnte nicht bestätigt werden.")
        tokens = self._tokens({
            "grant_type": "authorization_code", "client_id": client_id, "code": code,
            "code_verifier": attempt.verifier, "redirect_uri": attempt.redirect_uri,
        })
        id_token = tokens.get("id_token")
        if not isinstance(id_token, str):
            raise OAuthError("Die ChatGPT-Identität fehlt in der Anmeldeantwort.")
        identity = self._claims(id_token, client_id, attempt.nonce)
        if attempt.subject is not None and identity["sub"] != attempt.subject:
            raise OAuthError("Die ChatGPT-Identität passt nicht zum ausgewählten Konto.")
        with self._records(write=True) as storage:
            account_id = attempt.account_id or uuid.uuid4().hex
            record = {
                "client_id": client_id, "subject": identity["sub"], "id_token": id_token,
                "email": identity.get("email") if identity.get("email_verified") is True else None,
            }
            self._store_tokens(record, tokens)
            storage["accounts"][account_id] = record
            storage["active"] = account_id

    def status(self) -> dict[str, Any]:
        with self.lock, self._records() as storage:
            self._pending_login()
            accounts = []
            active = None
            for account_id, record in storage["accounts"].items():
                summary = {
                    "id": account_id, "label": record.get("email") or f"ChatGPT · {account_id[:8]}",
                    "plan_permission": _plan_permission(record),
                }
                accounts.append(summary)
                if storage["active"] == account_id:
                    active = summary
            return {"active": active, "accounts": accounts, "login_status": self.login_status}

    def _plan_token(self) -> str:
        with self._records(write=True) as storage:
            record = storage["accounts"].get(storage["active"])
            if not record or not _plan_permission(record):
                raise HTTPException(403, "ChatGPT-Plan-Nutzung ist für dieses Konto nicht freigegeben.")
            if record["expires_at"] <= time.time() + 60:
                if not record.get("refresh_token"):
                    raise OAuthError("Die Sitzung ist abgelaufen. Melde dich erneut an.")
                updated = self._tokens({
                    "grant_type": "refresh_token", "client_id": record["client_id"],
                    "refresh_token": record["refresh_token"],
                })
                self._store_tokens(record, updated)
            access_token = record["access_token"] if _plan_permission(record) else None
        if access_token is None:
            raise HTTPException(403, "OpenAI hat die Berechtigung zur ChatGPT-Plan-Nutzung entzogen.")
        return access_token

    def models(self) -> list[dict[str, str]]:
        return self._models(self._plan_token())

    def _models(self, access_token: str) -> list[dict[str, str]]:
        response = self._request("GET", f"{RESOURCE}/models", token=access_token)
        if response.status_code in (401, 403):
            raise OAuthError("OpenAI hat den Modellzugriff abgelehnt. Prüfe die Kontofreigabe.")
        if response.status_code == 429:
            raise HTTPException(429, "ChatGPT-Nutzungslimit erreicht. Prüfe die Nutzung in ChatGPT.")
        response.raise_for_status()
        payload = response.json()
        models = payload.get("models") if isinstance(payload, dict) else None
        if not isinstance(models, list):
            raise OAuthError("OpenAI hat keine gültige ChatGPT-Modellliste geliefert.")
        return [
            {"slug": model["slug"], "display_name": model["display_name"]}
            for model in models if isinstance(model, dict) and model.get("visibility") == "list"
            and isinstance(model.get("slug"), str) and isinstance(model.get("display_name"), str)
        ]

    def prompt(self, body: PlanPrompt, *, output_limit: int = 256) -> dict[str, Any]:
        token = self._plan_token()
        if body.model not in {model["slug"] for model in self._models(token)}:
            raise HTTPException(422, "Wähle ein freigegebenes Modell aus diesem ChatGPT-Konto.")
        payload = {
            "model": body.model, "input": [{"role": "user", "content": body.prompt}],
            "store": False, "stream": True, "max_output_tokens": output_limit,
        }
        parts: list[str] = []
        started = time.monotonic()
        with (
            httpx.Client(timeout=45, trust_env=False, transport=self.transport) as client,
            client.stream(
                "POST", f"{RESOURCE}/responses", json=payload, headers={"Authorization": f"Bearer {token}"},
            ) as response,
        ):
            if response.status_code in (401, 403):
                raise HTTPException(403, "Die ChatGPT-Plan-Inferenz wurde für dieses Konto abgelehnt.")
            if response.status_code == 429:
                raise HTTPException(429, "ChatGPT-Nutzungslimit erreicht.")
            if response.is_error:
                raise HTTPException(response.status_code, "Der ChatGPT-Plan hat die Modellanfrage abgelehnt.")
            for line in response.iter_lines():
                if not line.startswith("data: ") or line == "data: [DONE]":
                    continue
                event = json.loads(line[6:])
                kind = event.get("type")
                if kind == "response.output_text.delta":
                    value = event.get("delta")
                    if isinstance(value, str):
                        parts.append(value)
                elif kind == "response.completed":
                    text = "".join(parts).strip()
                    if not text:
                        break
                    document = event.get("response") or {}
                    usage = document.get("usage") or {}
                    return {
                        "model": body.model, "text": text, "billing": "chatgpt_plan",
                        "latency_ms": round((time.monotonic() - started) * 1000),
                        "usage": {
                            key: usage[key] for key in ("input_tokens", "output_tokens", "total_tokens")
                            if isinstance(usage.get(key), int)
                        },
                    }
                elif kind in {"error", "response.failed", "response.incomplete"}:
                    break
        raise OAuthError("Der ChatGPT-Plan hat keine vollständige Textantwort geliefert.")

    def logout(self) -> bool:
        with self.lock, self._records(write=True) as storage:
            self.pending = None
            self.login_status = "idle"
            record = storage["accounts"].get(storage["active"])
            storage["active"] = None
            if record is None:
                return True
            refresh = record.pop("refresh_token", None)
            for key in ("access_token", "id_token", "expires_at", "scopes"):
                record.pop(key, None)
            if not refresh:
                return True
            try:
                document = self._request("GET", METADATA)
                document.raise_for_status()
                metadata = document.json()
                if not isinstance(metadata, dict) or metadata.get("revocation_endpoint") != REVOKE:
                    return False
                response = self._request("POST", REVOKE, data={
                    "token": refresh, "token_type_hint": "refresh_token", "client_id": record["client_id"],
                })
                return response.status_code == 200
            except (httpx.HTTPError, ValueError):
                return False


def register_chatgpt_routes(app: FastAPI, accounts: ChatGPTAccounts) -> None:
    @app.exception_handler(OAuthError)
    async def oauth_error(request: Request, error: OAuthError) -> JSONResponse:
        return JSONResponse({"detail": str(error)}, status_code=409)

    @app.get("/api/chatgpt/account")
    def account(request: Request) -> JSONResponse:
        local_origin(request)
        try:
            return JSONResponse(accounts.status(), headers={"Cache-Control": "no-store"})
        except (OSError, ProtectError, sqlite3.Error) as exc:
            raise HTTPException(503, "Der lokale Kontospeicher ist nicht verfügbar.") from exc

    @app.post("/api/chatgpt/login")
    def login(request: Request, body: LoginRequest) -> dict[str, str]:
        origin = local_origin(request, json_post=True)
        if request.url.hostname != "127.0.0.1" or request.url.scheme != "http":
            raise HTTPException(403, "Für die Anmeldung das lokal gestartete Studio-Fenster öffnen.")
        try:
            accounts.begin(f"{origin}{CALLBACK}", body.account_id)
        except (OSError, ProtectError, sqlite3.Error) as exc:
            raise HTTPException(503, "Der lokale Kontospeicher ist nicht verfügbar.") from exc
        return {"login_status": "awaiting"}

    @app.post("/api/chatgpt/cancel")
    def cancel(request: Request) -> dict[str, str]:
        local_origin(request, json_post=True)
        accounts.cancel()
        return {"status": "ok"}

    @app.get(CALLBACK)
    def callback(request: Request) -> RedirectResponse:
        local_origin(request)
        if not accounts.complete(request):
            raise HTTPException(400, "Der Anmeldeversuch konnte nicht zugeordnet werden.")
        return RedirectResponse(
            "/providers/#ai-accounts", status_code=303,
            headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"},
        )

    @app.post("/api/chatgpt/models")
    def models(request: Request) -> JSONResponse:
        local_origin(request, json_post=True)
        try:
            return JSONResponse({"models": accounts.models()}, headers={"Cache-Control": "no-store"})
        except (httpx.HTTPError, ValueError) as exc:
            raise HTTPException(502, "Die ChatGPT-Modellliste ist nicht erreichbar.") from exc
        except (OSError, ProtectError, sqlite3.Error) as exc:
            raise HTTPException(503, "Der lokale Kontospeicher ist nicht verfügbar.") from exc

    @app.post("/api/chatgpt/logout")
    def logout(request: Request) -> dict[str, bool]:
        local_origin(request, json_post=True)
        try:
            return {"revoked": accounts.logout()}
        except (OSError, ProtectError, sqlite3.Error) as exc:
            raise HTTPException(503, "Der lokale Kontospeicher ist nicht verfügbar.") from exc

    @app.post("/api/chatgpt/prompt")
    def prompt(body: PlanPrompt, request: Request) -> JSONResponse:
        local_origin(request, json_post=True)
        try:
            return JSONResponse(accounts.prompt(body), headers={"Cache-Control": "no-store"})
        except (httpx.HTTPError, ValueError) as exc:
            raise HTTPException(502, "Die ChatGPT-Plan-Anfrage wurde nicht abgeschlossen.") from exc
        except (OSError, ProtectError, sqlite3.Error) as exc:
            raise HTTPException(503, "Der lokale Kontospeicher ist nicht verfügbar.") from exc
