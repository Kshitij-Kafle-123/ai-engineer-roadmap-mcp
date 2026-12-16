"""Request authentication and rate-limit boundary for remote MCP HTTP."""

import hashlib
import hmac
import ipaddress
import logging
import secrets

from architectmind.mcp.rate_limit import InMemoryRateLimiter, RateLimiter

logger = logging.getLogger(__name__)


class RequestGuard:
    """Protect MCP requests while leaving liveness probes public."""

    def __init__(
        self,
        app,
        token: str | None,
        requests_per_minute: int,
        *,
        rate_limiter: RateLimiter | None = None,
        hmac_key: str | None = None,
        ip_requests_per_minute: int = 600,
        trusted_client_ip_header: str | None = None,
    ) -> None:
        self.app = app
        self.token = token
        self.limit = requests_per_minute
        self.ip_limit = ip_requests_per_minute
        self.trusted_client_ip_header = trusted_client_ip_header
        self.rate_limiter = rate_limiter or InMemoryRateLimiter()
        self.hmac_key = hmac_key.encode() if hmac_key else secrets.token_bytes(32)

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        path = scope.get("path", "")
        if path == "/health" or not path.startswith("/mcp"):
            await self.app(scope, receive, send)
            return
        headers = {key.lower(): value for key, value in scope.get("headers", [])}
        supplied = headers.get(b"authorization", b"").decode("latin-1")
        peer = scope.get("client") or ("unknown", 0)
        client_ip = peer[0]
        if self.trusted_client_ip_header:
            forwarded_for = headers.get(self.trusted_client_ip_header.encode(), b"").decode(
                "latin-1"
            )
            if self.trusted_client_ip_header == "x-forwarded-for":
                forwarded_for = forwarded_for.split(",", 1)[0].strip()
            try:
                client_ip = str(ipaddress.ip_address(forwarded_for))
            except ValueError:
                pass
        address_key = self._digest(f"ip:{client_ip}")
        try:
            if not await self.rate_limiter.allow(f"architectmind:ip:{address_key}", self.ip_limit):
                await self._respond(
                    send, 429, b'{"error":"rate limit exceeded"}', [(b"retry-after", b"60")]
                )
                return
        except Exception:
            # A remote production instance must fail closed if its shared limiter is unavailable.
            logger.error("rate limiter unavailable; rejecting MCP request")
            await self._respond(
                send, 503, b'{"error":"request protection unavailable"}', [(b"retry-after", b"5")]
            )
            return
        if self.token and not hmac.compare_digest(supplied, f"Bearer {self.token}"):
            await self._respond(
                send, 401, b'{"error":"unauthorized"}', [(b"www-authenticate", b"Bearer")]
            )
            return

        token_key = self._digest(f"token:{supplied}") if supplied else address_key
        try:
            if not await self.rate_limiter.allow(f"architectmind:token:{token_key}", self.limit):
                await self._respond(
                    send, 429, b'{"error":"rate limit exceeded"}', [(b"retry-after", b"60")]
                )
                return
        except Exception:
            # A remote production instance must fail closed if its shared limiter is unavailable.
            logger.error("rate limiter unavailable; rejecting MCP request")
            await self._respond(
                send, 503, b'{"error":"request protection unavailable"}', [(b"retry-after", b"5")]
            )
            return

        async def secure_send(message):
            if message["type"] == "http.response.start":
                response_headers = list(message.get("headers", []))
                present = {name.lower() for name, _ in response_headers}
                for name, value in (
                    (b"x-content-type-options", b"nosniff"),
                    (b"referrer-policy", b"no-referrer"),
                ):
                    if name not in present:
                        response_headers.append((name, value))
                message = {**message, "headers": response_headers}
            await send(message)

        await self.app(scope, receive, secure_send)

    def _digest(self, value: str) -> str:
        return hmac.new(self.hmac_key, value.encode(), hashlib.sha256).hexdigest()

    @staticmethod
    async def _respond(
        send, status: int, body: bytes, extra_headers: list[tuple[bytes, bytes]]
    ) -> None:
        headers = [
            (b"content-type", b"application/json"),
            (b"content-length", str(len(body)).encode()),
            (b"cache-control", b"no-store"),
            (b"x-content-type-options", b"nosniff"),
            (b"referrer-policy", b"no-referrer"),
            *extra_headers,
        ]
        await send({"type": "http.response.start", "status": status, "headers": headers})
        await send({"type": "http.response.body", "body": body})
