import asyncio

from architectmind.mcp.rate_limit import InMemoryRateLimiter


def test_in_memory_rate_limiter_enforces_limit_concurrently() -> None:
    limiter = InMemoryRateLimiter()

    async def run_requests() -> list[bool]:
        return await asyncio.gather(*(limiter.allow("same-client", 5) for _ in range(20)))

    results = asyncio.run(run_requests())

    assert sum(results) == 5


def test_in_memory_rate_limiter_separates_keys() -> None:
    limiter = InMemoryRateLimiter()

    async def run_requests() -> tuple[bool, bool]:
        return await limiter.allow("client-a", 1), await limiter.allow("client-b", 1)

    assert asyncio.run(run_requests()) == (True, True)
