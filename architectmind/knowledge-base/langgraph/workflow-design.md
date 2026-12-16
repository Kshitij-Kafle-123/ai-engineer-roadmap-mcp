---
title: Workflows, agents, and LangGraph
topic: langgraph
category: langgraph
source: LangGraph Documentation
source_url: https://docs.langchain.com/oss/python/langgraph/overview
last_verified: 2026-12-16
technology_version: APIs change; verify installed LangGraph documentation
review_status: reviewed
maturity: foundational
tags: StateGraph, nodes, edges, checkpointing, human in the loop, agents, retries
---

A workflow follows predefined steps; an agent chooses actions dynamically in pursuit of a goal. Multi-agent systems add several cooperating decision-makers and should be chosen only when independent expertise or parallel work measurably improves results.

LangGraph is useful when a workflow needs explicit state, conditional routing, persistence, resumability, or human approval. Model state with a typed schema, keep nodes focused, bound retries and timeouts, and make external side effects idempotent. Checkpointing enables recovery but introduces storage, privacy, and retention decisions.

Start with deterministic code and one model call. Add a graph only when branching or durable state makes the flow easier to reason about. Evaluate each node and end-to-end outcomes; log trace identifiers without logging secrets or sensitive prompts by default.
