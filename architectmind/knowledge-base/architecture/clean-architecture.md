---
title: Clean and hexagonal architecture
topic: clean-architecture
category: architecture
source: Robert C. Martin, Clean Architecture concepts
source_url: https://www.oreilly.com/library/view/clean-architecture-a/9780134494272/
last_verified: 2026-12-16
technology_version: principles are version-independent
review_status: reviewed
maturity: foundational
tags: dependency direction, ports, adapters, domain, boundaries
---

Clean and hexagonal architectures protect important policy from details such as web frameworks, databases, and vendor APIs. Put boundaries where change or testing benefits justify them, and make dependencies point toward stable policy.

Ports describe capabilities needed by policy; adapters connect those capabilities to specific technologies. Do not create an interface for every function by habit. A small application may be clearer with a few well-named modules and direct calls. Evaluate boundaries by whether they isolate change and make behavior easier to test.
