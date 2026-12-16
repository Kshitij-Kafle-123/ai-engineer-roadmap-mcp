---
title: Database choice and evolution
topic: database-design
category: databases
source: PostgreSQL Documentation
source_url: https://www.postgresql.org/docs/current/ddl.html
last_verified: 2026-12-16
technology_version: PostgreSQL current documentation; verify APIs at use time
review_status: reviewed
maturity: foundational
tags: PostgreSQL, SQLite, pgvector, normalization, indexes, transactions, migrations
---

Choose a database from access patterns, consistency, scale, team skills, and operating constraints. PostgreSQL is a strong general default for shared relational application data. SQLite fits embedded, local, or single-user workloads. MySQL and SQL Server can be appropriate when ecosystem or organizational needs favor them.

Normalize data to protect update consistency; denormalize only for measured query needs with a plan to maintain duplicated values. Index actual filters, joins, and orderings, then review query plans. Indexes increase write and storage cost.

Use transactions for invariants that must change together. Migrations should be versioned, reviewed, and safe for rolling deployment; large backfills may need separate resumable jobs. Plan connection pooling, backup verification, restore drills, and schema evolution.

For semantic search, PostgreSQL plus pgvector is often sufficient when operational simplicity and relational filtering matter. A separate Qdrant, Pinecone, Weaviate, or Milvus deployment can fit larger scale, specialized filtering, or managed operations, but adds cost and synchronization complexity. Validate with representative retrieval evaluations.
