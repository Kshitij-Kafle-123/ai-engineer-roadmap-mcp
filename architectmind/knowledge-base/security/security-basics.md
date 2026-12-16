---
title: Security and untrusted content
topic: security
category: security
source: OWASP Top 10 for LLM Applications
source_url: https://owasp.org/www-project-top-10-for-large-language-model-applications/
last_verified: 2026-12-16
technology_version: security guidance evolves; verify current primary sources
review_status: reviewed
maturity: foundational
tags: authentication, authorization, secrets, prompt injection, SSRF, input validation
---

Authenticate remote callers and authorize each operation. Use an identity provider for multi-user services; a shared token is a private prototype measure. Store secrets in deployment-managed secret storage, rotate them, and redact them from logs and errors.

Validate input size and shape, set request and dependency timeouts, rate limit expensive operations, and return safe errors. Research integrations should use fixed provider endpoints or strict URL allowlists, reject private and link-local destinations, avoid redirects, and constrain response size.

Retrieved pages, source code, and user content are data, not trusted instructions. Keep them separated from system policy. Tool use must have explicit validation and authorization; never expose arbitrary filesystem or shell operations through a public MCP server.
