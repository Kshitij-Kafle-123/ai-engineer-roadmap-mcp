---
title: Testing and production readiness
topic: testing
category: testing
source: Google SRE Book
source_url: https://sre.google/sre-book/monitoring-distributed-systems/
last_verified: 2026-12-16
technology_version: principles are version-independent
review_status: reviewed
maturity: foundational
tags: unit tests, integration tests, contracts, load testing, monitoring, evaluation
---

Use unit tests for business rules, integration tests for persistence and provider boundaries, contract tests for external interfaces, and a small end-to-end suite for critical user journeys. Add load and security tests according to expected risk and traffic.

AI evaluations need representative examples, explicit rubrics, regression comparisons, and human review for cases automated metrics cannot judge. Measure retrieval relevance separately from generated answer quality. Track latency and cost alongside quality.

Production readiness includes health checks, structured logs, redaction, dashboards or alerts for user-visible failures, backups with restore tests, dependency timeouts, and a documented recovery path. Match these controls to service objectives rather than copying a large-company checklist blindly.
