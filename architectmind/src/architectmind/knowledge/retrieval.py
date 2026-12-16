"""Small dependency-free retrieval over curated Markdown documents."""

import os
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path


def _knowledge_root() -> Path:
    configured = os.getenv("ARCHITECTMIND_KNOWLEDGE_PATH")
    if configured:
        return Path(configured).resolve()
    candidates = (
        Path.cwd() / "knowledge-base",
        Path(__file__).resolve().parents[3] / "knowledge-base",
    )
    return next((candidate for candidate in candidates if candidate.is_dir()), candidates[0])


KNOWLEDGE_ROOT = _knowledge_root()
TOKEN = re.compile(r"[a-z0-9+#.-]+", re.IGNORECASE)


@dataclass(frozen=True)
class KnowledgeDocument:
    title: str
    topic: str
    category: str
    source: str
    source_url: str
    last_verified: str
    maturity: str
    tags: tuple[str, ...]
    body: str
    path: str


def _parse(path: Path) -> KnowledgeDocument:
    text = path.read_text(encoding="utf-8")
    header, _, body = text.partition("\n---\n")
    values: dict[str, str] = {}
    for line in header.removeprefix("---\n").splitlines():
        key, separator, value = line.partition(":")
        if separator:
            values[key.strip()] = value.strip().strip('"')
    tags = tuple(item.strip() for item in values.get("tags", "").split(",") if item.strip())
    return KnowledgeDocument(
        title=values.get("title", path.stem),
        topic=values.get("topic", path.stem),
        category=values.get("category", path.parent.name),
        source=values.get("source", "ArchitectMind curated guidance"),
        source_url=values.get("source_url", ""),
        last_verified=values.get("last_verified", "2026-12-16"),
        maturity=values.get("maturity", "foundational"),
        tags=tags,
        body=body.strip(),
        path=str(path.relative_to(KNOWLEDGE_ROOT.parent)),
    )


class KnowledgeRetriever:
    def __init__(self, root: Path = KNOWLEDGE_ROOT) -> None:
        self.root = root

    def documents(self) -> list[KnowledgeDocument]:
        return list(_load_documents(self.root))

    def topics(self) -> list[str]:
        return sorted({doc.topic for doc in self.documents()})

    def retrieve(self, query: str, limit: int = 4) -> list[KnowledgeDocument]:
        terms = set(TOKEN.findall(query.lower()))
        scored: list[tuple[int, KnowledgeDocument]] = []
        for doc in self.documents():
            haystack = " ".join((doc.title, doc.topic, doc.category, *doc.tags, doc.body)).lower()
            score = sum(1 for term in terms if term in haystack)
            if score:
                scored.append((score, doc))
        scored.sort(key=lambda item: (-item[0], item[1].title))
        return [doc for _, doc in scored[:limit]]

    def read_topic(self, topic: str) -> str:
        docs = [doc for doc in self.documents() if doc.topic == topic]
        if not docs:
            return "No curated knowledge is available for this topic."
        return "\n\n".join(
            f"# {doc.title}\n\n{doc.body}\n\nSource: {doc.source_url or doc.source}" for doc in docs
        )


@lru_cache(maxsize=32)
def _load_documents(root: Path) -> tuple[KnowledgeDocument, ...]:
    """Read the image-bundled corpus once per root; deployed corpus files are immutable."""
    return tuple(_parse(path) for path in sorted(root.rglob("*.md")))
