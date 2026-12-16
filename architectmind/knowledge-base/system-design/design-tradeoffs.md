---
title: System design trade-offs
topic: system-design
category: architecture
source: ArchitectMind curated foundational guidance
source_url: https://sre.google/sre-book/handling-overload/
last_verified: 2026-12-16
technology_version: principles are version-independent
review_status: reviewed
maturity: foundational
tags: reliability, scalability, caching, queues, consistency, microservices
---

## Design from load and failure

Write down traffic shape, latency needs, data consistency, recovery targets, and operational ownership before choosing infrastructure. Capacity estimates should be measured and revisited. A cache helps repeated reads when stale data is acceptable and invalidation is understood; it adds another source of truth and failure mode.

## Queues and asynchronous work

Use a queue when work can be deferred, producers and consumers need buffering, or independent processing is valuable. Define idempotency, delivery semantics, backpressure, dead-letter handling, and observability. A queue is unnecessary for simple synchronous work and does not make a workflow reliable by itself.

## Consistency and services

Prefer a single transactional boundary for invariants when practical. Distributed services introduce network partitions, partial failure, retries, duplicate messages, and eventual consistency. Microservices fit independent teams or scaling boundaries better than a small product team seeking a fashionable architecture.

## Reliability

Set explicit timeouts. Retry only transient failures, bound attempts, add jitter, and avoid retry multiplication across layers. Expose health signals and useful logs while redacting secrets. Reliability is a service goal that should be balanced against cost and product needs.
