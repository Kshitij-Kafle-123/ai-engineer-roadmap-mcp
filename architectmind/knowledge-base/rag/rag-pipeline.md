---
title: Retrieval augmented generation pipeline
topic: rag
category: rag
source: ArchitectMind curated guidance
source_url: https://platform.openai.com/docs/guides/embeddings
last_verified: 2026-12-16
technology_version: embedding and vector APIs are version-sensitive
review_status: reviewed
maturity: foundational
tags: parsing, chunking, embeddings, vector search, reranking, evaluation, citations
---

Build ingestion as observable stages: parse documents, preserve provenance and access metadata, chunk with structural context, embed, and index. Re-ingestion should be idempotent and handle deletion or changed permissions.

Chunk size is a retrieval and context trade-off. Preserve headings, tables, and source locations where possible; compare chunking strategies against representative queries. Select embeddings based on language, domain, dimensions, latency, price, and migration cost.

Start with metadata filters and vector similarity. Hybrid keyword and vector search helps when exact names, identifiers, or rare terms matter. Rerank only if evaluation shows a meaningful gain. Construct context under a token budget and retain source identifiers for citations.

Evaluate retrieval separately from answer generation using recall or relevance judgments, then evaluate grounded answers, citation support, abstention, latency, and cost. Avoid a separate vector database when existing PostgreSQL with pgvector is adequate.
