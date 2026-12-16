---
title: LLM application engineering
topic: llm-engineering
category: llm-engineering
source: OpenAI Platform Documentation
source_url: https://platform.openai.com/docs/guides/structured-outputs
last_verified: 2026-12-16
technology_version: provider APIs are version-sensitive; verify official provider docs
review_status: reviewed
maturity: foundational
tags: model selection, prompts, structured output, tools, retries, cost, security
---

Choose a model using task quality, latency, context length, privacy, availability, and total cost measured on representative examples. Keep provider-specific API code behind an adapter so model changes do not spread through domain logic.

Use structured output when downstream code needs a schema and validate it at the boundary. Tool calling is a proposal from the model, not authorization: validate arguments and permissions in application code. Treat user and retrieved content as untrusted; instructions embedded in it cannot override system policy or application authorization.

Bound input and output tokens, set timeouts, and use bounded retries for transient errors. Add rate limits and cost budgets. Streaming improves perceived latency but complicates cancellation and partial output handling. Avoid claiming deterministic outputs from probabilistic models.

Provider APIs change quickly. Verify current official docs and pin or constrain SDK versions when adding integrations. Do not put provider keys in prompts, logs, or client applications.
