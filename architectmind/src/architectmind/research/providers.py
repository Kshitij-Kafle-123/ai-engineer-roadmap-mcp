"""Optional, replaceable live research providers."""

from datetime import UTC, datetime
from typing import Protocol

import httpx
from pydantic import BaseModel, HttpUrl


class ResearchResult(BaseModel):
    title: str
    url: HttpUrl
    description: str
    source: str
    retrieved_at: str


class ResearchProvider(Protocol):
    async def search(self, query: str, limit: int = 5) -> list[ResearchResult]: ...


class BraveSearchProvider:
    """Brave Search adapter; sends no caller-supplied URLs and has a strict timeout."""

    endpoint = "https://api.search.brave.com/res/v1/web/search"

    def __init__(self, api_key: str) -> None:
        self.api_key = api_key

    async def search(self, query: str, limit: int = 5) -> list[ResearchResult]:
        async with httpx.AsyncClient(timeout=httpx.Timeout(8.0), follow_redirects=False) as client:
            response = await client.get(
                self.endpoint,
                params={"q": query[:600], "count": max(1, min(limit, 10))},
                headers={"X-Subscription-Token": self.api_key},
            )
            response.raise_for_status()
            body = response.json()
        retrieved = datetime.now(UTC).isoformat()
        rows = body.get("web", {}).get("results", [])
        return [
            ResearchResult(
                title=row.get("title", "Untitled result")[:300],
                url=row["url"],
                description=row.get("description", "")[:2000],
                source="Brave Search API",
                retrieved_at=retrieved,
            )
            for row in rows[:limit]
            if isinstance(row, dict) and isinstance(row.get("url"), str)
        ]
