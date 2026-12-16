"""Replaceable infrastructure interfaces for optional AI and persistence providers."""

from typing import Any, Protocol

from pydantic import BaseModel, Field


class LLMRequest(BaseModel):
    model: str
    instructions: str
    input: str
    max_output_tokens: int = Field(default=2000, ge=1, le=16000)
    metadata: dict[str, str] = Field(default_factory=dict)


class LLMResponse(BaseModel):
    output_text: str
    model: str
    input_tokens: int | None = None
    output_tokens: int | None = None
    provider_request_id: str | None = None


class LLMProvider(Protocol):
    async def generate(self, request: LLMRequest) -> LLMResponse: ...


class EmbeddingProvider(Protocol):
    async def embed(self, texts: list[str], model: str) -> list[list[float]]: ...


class VectorSearchResult(BaseModel):
    identifier: str
    score: float
    text: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class VectorStore(Protocol):
    async def upsert(
        self, identifier: str, vector: list[float], text: str, metadata: dict[str, Any]
    ) -> None: ...

    async def search(
        self, vector: list[float], limit: int, filters: dict[str, Any] | None = None
    ) -> list[VectorSearchResult]: ...


class PersistenceStore(Protocol):
    async def get(self, namespace: str, key: str) -> dict[str, Any] | None: ...

    async def put(
        self, namespace: str, key: str, value: dict[str, Any], ttl_seconds: int | None = None
    ) -> None: ...
