"""OAuth 2.1 resource-server adapter using an authorization server's RFC 7662 endpoint."""

import asyncio
import hashlib
import time
from urllib.parse import urlparse

import httpx
from mcp.server.auth.provider import AccessToken, TokenVerifier


class IntrospectionTokenVerifier(TokenVerifier):
    """Validate opaque access tokens and their audience through token introspection."""

    def __init__(
        self,
        endpoint: str,
        client_id: str,
        client_secret: str,
        resource_url: str,
        issuer_url: str,
    ) -> None:
        parsed = urlparse(endpoint)
        if parsed.scheme != "https" and parsed.hostname not in {"localhost", "127.0.0.1", "::1"}:
            raise ValueError("OAuth introspection endpoint must use HTTPS")
        for configured_url in (resource_url, issuer_url):
            parsed_url = urlparse(configured_url)
            if parsed_url.scheme != "https" and parsed_url.hostname not in {
                "localhost",
                "127.0.0.1",
                "::1",
            }:
                raise ValueError("OAuth issuer and resource URLs must use HTTPS")
        self.endpoint = endpoint
        self.client_id = client_id
        self.client_secret = client_secret
        self.resource_url = resource_url
        self.issuer_url = issuer_url
        self._client: httpx.AsyncClient | None = None
        self._client_lock = asyncio.Lock()
        self._cache: dict[str, tuple[float, AccessToken]] = {}
        self._cache_lock = asyncio.Lock()

    async def verify_token(self, token: str) -> AccessToken | None:
        cache_key = hashlib.sha256(token.encode()).hexdigest()
        now = time.monotonic()
        async with self._cache_lock:
            cached = self._cache.get(cache_key)
            if cached and cached[0] > now:
                return cached[1]
            self._cache.pop(cache_key, None)
        try:
            client = await self._get_client()
            response = await client.post(
                self.endpoint,
                data={"token": token, "token_type_hint": "access_token"},
                auth=(self.client_id, self.client_secret),
            )
            response.raise_for_status()
            payload = response.json()
        except (httpx.HTTPError, ValueError):
            return None
        if not isinstance(payload, dict) or payload.get("active") is not True:
            return None
        audience = payload.get("aud")
        audience_values = audience if isinstance(audience, list) else [audience]
        if self.resource_url not in audience_values:
            return None
        issuer = payload.get("iss")
        if issuer is not None and issuer != self.issuer_url:
            return None
        scopes = payload.get("scope", "")
        if isinstance(scopes, str):
            scopes = scopes.split()
        if not isinstance(scopes, list) or not all(isinstance(scope, str) for scope in scopes):
            return None
        expires_at = payload.get("exp")
        if expires_at is not None and not isinstance(expires_at, int):
            return None
        if expires_at is not None and expires_at <= int(time.time()):
            return None
        result = AccessToken(
            token=token,
            client_id=str(payload.get("client_id") or payload.get("sub") or "unknown"),
            scopes=scopes,
            expires_at=expires_at,
            resource=self.resource_url,
        )
        ttl = min(10.0, expires_at - time.time()) if expires_at else 10.0
        if ttl > 0:
            async with self._cache_lock:
                self._remove_expired(now)
                if len(self._cache) < 10_000:
                    self._cache[cache_key] = (now + ttl, result)
        return result

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            async with self._client_lock:
                if self._client is None:
                    self._client = httpx.AsyncClient(
                        timeout=httpx.Timeout(4.0),
                        follow_redirects=False,
                        limits=httpx.Limits(max_connections=100, max_keepalive_connections=20),
                    )
        return self._client

    def _remove_expired(self, now: float) -> None:
        expired = [key for key, (expires, _) in self._cache.items() if expires <= now]
        for key in expired:
            self._cache.pop(key, None)

    async def aclose(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None
