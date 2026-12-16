import asyncio

from architectmind.mcp.auth import RequestGuard


class RecordingRateLimiter:
    def __init__(self) -> None:
        self.keys = []

    async def allow(self, key: str, limit: int, window_seconds: int = 60) -> bool:
        self.keys.append(key)
        return True


def test_request_guard_requires_token_on_mcp_routes() -> None:
    sent = []

    async def app(scope, receive, send):
        sent.append("called")

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        sent.append(message)

    guard = RequestGuard(app, "a" * 24, 10)
    scope = {"type": "http", "path": "/mcp", "headers": [], "client": ("127.0.0.1", 1)}
    asyncio.run(guard(scope, receive, send))

    assert sent[0]["status"] == 401
    assert sent[1]["body"] == b'{"error":"unauthorized"}'


def test_request_guard_does_not_authenticate_health_endpoint() -> None:
    events = []

    async def app(scope, receive, send):
        events.append("called")

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        events.append(message)

    guard = RequestGuard(app, "a" * 24, 10)
    scope = {"type": "http", "path": "/health", "headers": [], "client": ("127.0.0.1", 1)}
    asyncio.run(guard(scope, receive, send))

    assert events == ["called"]


def test_request_guard_hashes_bearer_token_before_rate_limit_storage() -> None:
    events = []
    limiter = RecordingRateLimiter()

    async def app(scope, receive, send):
        events.append("called")

    async def receive():
        return {"type": "http.request", "body": b"{}", "more_body": False}

    async def send(message):
        events.append(message)

    guard = RequestGuard(app, None, 10, rate_limiter=limiter, hmac_key="h" * 32)
    scope = {
        "type": "http",
        "path": "/mcp",
        "headers": [(b"authorization", b"Bearer private-token")],
        "client": ("127.0.0.1", 1),
    }
    asyncio.run(guard(scope, receive, send))

    assert events[0] == "called"
    assert len(limiter.keys) == 2
    assert all("private-token" not in key for key in limiter.keys)


def test_trusted_proxy_header_uses_only_a_valid_ip() -> None:
    limiter = RecordingRateLimiter()

    async def app(scope, receive, send):
        return None

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(_message):
        return None

    guard = RequestGuard(
        app, None, 10, rate_limiter=limiter, trusted_client_ip_header="cf-connecting-ip"
    )
    scope = {
        "type": "http",
        "path": "/mcp",
        "headers": [(b"cf-connecting-ip", b"203.0.113.10")],
        "client": ("10.0.0.2", 1),
    }
    asyncio.run(guard(scope, receive, send))

    assert limiter.keys[0].startswith("architectmind:ip:")
    assert limiter.keys[0] != guard._digest("ip:10.0.0.2")


def test_invalid_proxy_ip_header_falls_back_to_peer_address() -> None:
    limiter = RecordingRateLimiter()

    async def app(scope, receive, send):
        return None

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(_message):
        return None

    guard = RequestGuard(
        app, None, 10, rate_limiter=limiter, trusted_client_ip_header="cf-connecting-ip"
    )
    scope = {
        "type": "http",
        "path": "/mcp",
        "headers": [(b"cf-connecting-ip", b"not-an-ip")],
        "client": ("10.0.0.2", 1),
    }
    asyncio.run(guard(scope, receive, send))

    assert limiter.keys[0] == f"architectmind:ip:{guard._digest('ip:10.0.0.2')}"


def test_request_guard_fails_closed_when_shared_limiter_fails() -> None:
    sent = []

    class DownRateLimiter:
        async def allow(self, key: str, limit: int, window_seconds: int = 60) -> bool:
            raise ConnectionError("details must not be returned")

    async def app(scope, receive, send):
        raise AssertionError("request should not reach the application")

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        sent.append(message)

    guard = RequestGuard(app, None, 10, rate_limiter=DownRateLimiter())
    scope = {"type": "http", "path": "/mcp", "headers": [], "client": ("127.0.0.1", 1)}
    asyncio.run(guard(scope, receive, send))

    assert sent[0]["status"] == 503
    assert b"details must not be returned" not in sent[1]["body"]
