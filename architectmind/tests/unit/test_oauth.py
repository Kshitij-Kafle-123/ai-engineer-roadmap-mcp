import asyncio
import time

import httpx
import pytest

from architectmind.mcp.oauth import IntrospectionTokenVerifier


class FakeResponse:
    def __init__(self, payload: dict) -> None:
        self.payload = payload

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict:
        return self.payload


class FakeClient:
    def __init__(self, payload: dict) -> None:
        self.payload = payload
        self.calls = 0

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        return None

    async def post(self, *_args, **_kwargs):
        self.calls += 1
        return FakeResponse(self.payload)

    async def aclose(self):
        return None


def test_oauth_verifier_checks_resource_and_returns_scopes(monkeypatch) -> None:
    payload = {
        "active": True,
        "aud": "https://mcp.example.com/mcp",
        "iss": "https://identity.example.com",
        "sub": "developer-123",
        "scope": "architectmind:use profile:read",
        "exp": int(time.time()) + 60,
    }
    monkeypatch.setattr(httpx, "AsyncClient", lambda **_kwargs: FakeClient(payload))
    verifier = IntrospectionTokenVerifier(
        "https://identity.example.com/introspect",
        "client",
        "secret",
        "https://mcp.example.com/mcp",
        "https://identity.example.com",
    )

    token = asyncio.run(verifier.verify_token("opaque-token"))

    assert token is not None
    assert token.client_id == "developer-123"
    assert token.scopes == ["architectmind:use", "profile:read"]


@pytest.mark.parametrize(
    "payload",
    [
        {"active": False, "aud": "https://mcp.example.com/mcp"},
        {"active": True, "aud": "https://other.example.com/mcp"},
        {"active": True, "aud": "https://mcp.example.com/mcp", "iss": "https://attacker.example"},
        {"active": True, "aud": "https://mcp.example.com/mcp", "exp": 1},
    ],
)
def test_oauth_verifier_rejects_invalid_introspection_results(monkeypatch, payload) -> None:
    monkeypatch.setattr(httpx, "AsyncClient", lambda **_kwargs: FakeClient(payload))
    verifier = IntrospectionTokenVerifier(
        "https://identity.example.com/introspect",
        "client",
        "secret",
        "https://mcp.example.com/mcp",
        "https://identity.example.com",
    )

    assert asyncio.run(verifier.verify_token("opaque-token")) is None


def test_oauth_verifier_rejects_non_https_public_introspection_url() -> None:
    with pytest.raises(ValueError, match="HTTPS"):
        IntrospectionTokenVerifier(
            "http://identity.example.com/introspect",
            "client",
            "secret",
            "https://mcp.example.com/mcp",
            "https://identity.example.com",
        )


def test_oauth_verifier_caches_active_token_briefly(monkeypatch) -> None:
    payload = {"active": True, "aud": "https://mcp.example.com/mcp", "exp": int(time.time()) + 60}
    fake = FakeClient(payload)
    monkeypatch.setattr(httpx, "AsyncClient", lambda **_kwargs: fake)
    verifier = IntrospectionTokenVerifier(
        "https://identity.example.com/introspect",
        "client",
        "secret",
        "https://mcp.example.com/mcp",
        "https://identity.example.com",
    )

    async def verify_twice():
        await verifier.verify_token("opaque-token")
        await verifier.verify_token("opaque-token")
        await verifier.aclose()

    asyncio.run(verify_twice())

    assert fake.calls == 1
