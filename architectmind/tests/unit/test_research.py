import asyncio

import httpx

from architectmind.application.services.research import ResearchService


class FailingProvider:
    async def search(self, query: str, limit: int = 5):
        raise httpx.ConnectError("private credential must not escape")


def test_research_without_provider_returns_curated_only_status() -> None:
    result = asyncio.run(ResearchService().research("latest Python API"))

    assert result["status"] == "provider_not_configured"
    assert result["results"] == []


def test_research_provider_errors_are_safe() -> None:
    result = asyncio.run(ResearchService(FailingProvider()).research("current API"))

    assert result["status"] == "provider_error"
    assert "private credential" not in result["message"]
