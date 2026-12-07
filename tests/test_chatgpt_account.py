"""Verify the documented OAuth exchange without a real account or service request."""

from __future__ import annotations

import base64
import hashlib
import json
import time
from urllib.parse import parse_qs, urlsplit

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import FastAPI
from fastapi.testclient import TestClient
from integrations.chatgpt_account import ChatGPTAccounts, register_chatgpt_routes
from providers.credentials import InMemoryProtector

BASE = "http://127.0.0.1:8137"
CLIENT_ID = "oaiapp_fixture"
TOKEN_SCOPES = "openid email profile offline_access resource.invoke chatgpt.tokens.use.direct"


@pytest.fixture()
def oauth(tmp_path):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_key = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key()))
    public_key["kid"] = "fixture-key"
    browser = []
    events = []
    options = {"scope": TOKEN_SCOPES, "bad_nonce": False, "expires_in": 3600}

    def upstream(request):
        events.append(request)
        if request.url.path == "/.well-known/openid-configuration":
            return httpx.Response(200, json={
                "revocation_endpoint": "https://auth.openai.com/api/accounts/oauth/revoke",
            })
        if request.url.path == "/.well-known/jwks.json":
            return httpx.Response(200, json={"keys": [public_key]})
        if request.url.path.endswith("/oauth/token"):
            form = parse_qs(request.content.decode())
            assert form["client_id"] == [CLIENT_ID]
            assert form["resource"] == ["https://api.openai.com/v1"]
            if form["grant_type"] == ["refresh_token"]:
                assert form["refresh_token"] == ["refresh-fixture"]
                return httpx.Response(200, json={
                    "access_token": "access-updated", "refresh_token": "refresh-updated",
                    "expires_in": 3600, "token_type": "Bearer", "scope": options["scope"],
                })
            assert form["redirect_uri"] == [BASE + "/auth/callback"]
            query = parse_qs(urlsplit(browser[-1]).query)
            challenge = hashlib.sha256(form["code_verifier"][0].encode("ascii")).digest()
            assert base64.urlsafe_b64encode(challenge).rstrip(b"=").decode() == query["code_challenge"][0]
            assert form["grant_type"] == ["authorization_code"]
            token = jwt.encode({
                "iss": "https://auth.openai.com", "aud": CLIENT_ID, "sub": "fixture-user",
                "email": "studio@example.test", "email_verified": True,
                "nonce": "incorrect" if options["bad_nonce"] else query["nonce"][0],
                "exp": int(time.time()) + 3600,
            }, key, algorithm="RS256", headers={"kid": "fixture-key"})
            return httpx.Response(200, json={
                "id_token": token, "access_token": "access-fixture", "refresh_token": "refresh-fixture",
                "expires_in": options["expires_in"], "scope": options["scope"], "token_type": "Bearer",
            })
        if request.url.path == "/v1/models":
            expected = "access-updated" if options["expires_in"] < 60 else "access-fixture"
            assert request.headers["Authorization"] == f"Bearer {expected}"
            return httpx.Response(200, json={"models": [
                {"slug": "example", "display_name": "Example", "visibility": "list"},
                {"slug": "hidden", "display_name": "Hidden", "visibility": "hidden"},
            ]})
        if request.url.path == "/v1/responses":
            body = json.loads(request.content)
            assert request.headers["Authorization"] == "Bearer access-fixture"
            assert body["stream"] is True and body["store"] is False
            assert body["model"] == "example" and body["input"][0]["content"] == "Reply with PONG"
            return httpx.Response(200, text=(
                'data: {"type":"response.output_text.delta","delta":"PONG"}\n\n'
                'data: {"type":"response.completed","response":{"usage":{"input_tokens":4,"output_tokens":1}}}\n\n'
            ))
        if request.url.path.endswith("/oauth/revoke"):
            assert parse_qs(request.content.decode())["token_type_hint"] == ["refresh_token"]
            return httpx.Response(200)
        pytest.fail(f"Unexpected request to {request.url}")

    db = tmp_path / "chatgpt.db"
    transport = httpx.MockTransport(upstream)

    def local_client():
        app = FastAPI()
        accounts = ChatGPTAccounts(
            db, InMemoryProtector(), transport=transport,
            open_browser=lambda url: not browser.append(url),
        )
        register_chatgpt_routes(app, accounts)
        return TestClient(app, base_url=BASE)

    return local_client, browser, events, options, db


def begin(client, browser, account_id=None):
    response = client.post("/api/chatgpt/login", json={"account_id": account_id})
    assert response.status_code == 200
    assert response.json() == {"login_status": "awaiting"}
    return parse_qs(urlsplit(browser[-1]).query)


def complete(client, query, **params):
    return client.get("/auth/callback", params={
        "state": query["state"][0], "code": "fixture-code", "client_id": CLIENT_ID, **params,
    }, follow_redirects=False)


def test_official_chatgpt_flow_persists_identity_and_rotates_refresh_token(oauth):
    local_client, browser, events, options, db = oauth
    options["expires_in"] = 30
    client = local_client()
    query = begin(client, browser)
    assert query["client_id"] == ["dynamic_agent_client"]
    assert query["agent_name_hint"] == ["Faceless Studio AI"]
    assert query["code_challenge_method"] == ["S256"]
    assert complete(client, query).status_code == 303
    assert complete(client, query).status_code == 400
    assert b"refresh-fixture" not in db.read_bytes()

    restarted = local_client()
    account = restarted.get("/api/chatgpt/account").json()
    assert account["active"]["label"] == "studio@example.test"
    assert account["active"]["plan_permission"] is True
    for secret in ("access-fixture", "refresh-fixture", "fixture-user"):
        assert secret not in json.dumps(account)
    assert restarted.post("/api/chatgpt/models", json={}).json() == {
        "models": [{"slug": "example", "display_name": "Example"}],
    }
    assert restarted.post("/api/chatgpt/models", json={}).status_code == 200
    assert len([r for r in events if r.url.path.endswith("/oauth/token")]) == 2
    assert restarted.post("/api/chatgpt/logout", json={}).json() == {"revoked": True}
    assert restarted.get("/api/chatgpt/account").json()["active"] is None

    reconnect = begin(restarted, browser, account["active"]["id"])
    assert reconnect["client_id"] == [CLIENT_ID]
    assert reconnect["ext_agent_host_id"] == query["ext_agent_host_id"]
    assert "agent_name_hint" not in reconnect


def test_chatgpt_plan_inference_requires_visible_model_and_uses_stream(oauth):
    local_client, browser, events, _options, _db = oauth
    client = local_client()
    assert complete(client, begin(client, browser)).status_code == 303
    assert client.post("/api/chatgpt/prompt", json={"model": "hidden", "prompt": "Reply with PONG"}).status_code == 422
    reply = client.post("/api/chatgpt/prompt", json={"model": "example", "prompt": "Reply with PONG"})
    assert reply.status_code == 200
    result = reply.json()
    assert result["billing"] == "chatgpt_plan" and result["text"] == "PONG"
    assert result["usage"] == {"input_tokens": 4, "output_tokens": 1}
    assert sum(request.url.path == "/v1/responses" for request in events) == 1


def test_auth_rejects_bad_state_and_nonce(oauth):
    local_client, browser, events, options, _ = oauth
    client = local_client()
    query = begin(client, browser)
    assert complete(client, query, state="wrong").status_code == 400
    assert not events
    options["bad_nonce"] = True
    assert complete(client, query).status_code == 303
    status = client.get("/api/chatgpt/account").json()
    assert status["active"] is None
    assert status["login_status"] == "failed"


def test_identity_without_granted_plan_scopes_cannot_request_models(oauth):
    local_client, browser, events, options, _ = oauth
    options["scope"] = "openid email profile"
    client = local_client()
    query = begin(client, browser)
    assert complete(client, query).status_code == 303
    assert client.get("/api/chatgpt/account").json()["active"]["plan_permission"] is False
    assert client.post("/api/chatgpt/models", json={}).status_code == 403
    assert len(events) == 2
