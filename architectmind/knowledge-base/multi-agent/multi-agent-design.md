---
title: Multi-agent system design
topic: multi-agent-systems
category: multi-agent
source: ArchitectMind curated guidance
source_url: https://docs.langchain.com/oss/python/langgraph/multi-agent
last_verified: 2026-12-16
technology_version: framework APIs are version-sensitive
review_status: reviewed
maturity: foundational
tags: supervisor, handoff, communication, parallelism, coordination cost
---

Use multiple agents only where tasks are separable, specialist context is useful, or parallel analysis materially improves quality or latency. A sequential workflow with one model can often do the job more cheaply and predictably.

Choose explicit communication contracts, bounded delegation, shared state ownership, timeouts, and a conflict-resolution rule. Prevent loops with step and token budgets. Each agent needs scoped tools and only the context it requires. Measure quality gain, latency, and cost against a single-agent baseline.
