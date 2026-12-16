"""In-memory development and shared Redis/Valkey sliding-window rate limiters."""

import asyncio
import time
from collections import defaultdict, deque
from typing import Protocol
from uuid import uuid4


class RateLimiter(Protocol):
    async def allow(self, key: str, limit: int, window_seconds: int = 60) -> bool: ...


class InMemoryRateLimiter:
    """Single-process limiter for local development only."""

    def __init__(self, max_keys: int = 10_000) -> None:
        self.hits: dict[str, deque[float]] = defaultdict(deque)
        self.max_keys = max_keys
        self.lock = asyncio.Lock()

    async def allow(self, key: str, limit: int, window_seconds: int = 60) -> bool:
        now = time.monotonic()
        async with self.lock:
            bucket = self.hits.get(key)
            if bucket is None:
                if len(self.hits) >= self.max_keys:
                    self._discard_expired(now, window_seconds)
                if len(self.hits) >= self.max_keys:
                    return False
                bucket = self.hits[key]
            while bucket and bucket[0] <= now - window_seconds:
                bucket.popleft()
            if len(bucket) >= limit:
                return False
            bucket.append(now)
            return True

    def _discard_expired(self, now: float, window_seconds: int) -> None:
        for key, bucket in list(self.hits.items()):
            while bucket and bucket[0] <= now - window_seconds:
                bucket.popleft()
            if not bucket:
                self.hits.pop(key, None)

    async def close(self) -> None:
        return None


class RedisRateLimiter:
    """Shared sliding-window limiter backed by Redis or compatible Valkey."""

    _SCRIPT = """
    local time = redis.call('TIME')
    local now = (time[1] * 1000) + math.floor(time[2] / 1000)
    local window = tonumber(ARGV[1])
    local cutoff = now - window
    redis.call('ZREMRANGEBYSCORE', KEYS[1], '-inf', cutoff)
    local count = redis.call('ZCARD', KEYS[1])
    if count >= tonumber(ARGV[2]) then
      return 0
    end
    redis.call('ZADD', KEYS[1], now, ARGV[3])
    redis.call('PEXPIRE', KEYS[1], window + 5000)
    return 1
    """

    def __init__(self, url: str) -> None:
        from redis.asyncio import Redis

        self.client = Redis.from_url(
            url,
            socket_connect_timeout=2.0,
            socket_timeout=2.0,
            health_check_interval=30,
            max_connections=20,
            decode_responses=True,
        )

    async def check(self) -> None:
        await self.client.ping()

    async def allow(self, key: str, limit: int, window_seconds: int = 60) -> bool:
        result = await self.client.eval(
            self._SCRIPT,
            1,
            key,
            window_seconds * 1000,
            limit,
            uuid4().hex,
        )
        return bool(result)

    async def close(self) -> None:
        await self.client.aclose()
