---
title: Engineering foundations and modular design
topic: software-engineering
category: software-engineering
source: ArchitectMind synthesis of established engineering principles
source_url: https://martinfowler.com/bliki/MonolithFirst.html
last_verified: 2026-12-16
technology_version: principles are version-independent
review_status: reviewed
maturity: foundational
tags: modular monolith, SOLID, DRY, KISS, YAGNI, clean architecture, testing
---

## Start with the problem

Prefer the simplest design that satisfies known requirements. YAGNI means defer speculative features; it does not mean ignore stated security, reliability, or compliance needs. KISS favors designs with fewer concepts and failure modes. DRY is about one authoritative representation of a rule, not mechanically eliminating every similar line.

## Boundaries and modular monoliths

A modular monolith is a useful default when one team can deploy and operate one application. Group code around business capabilities, define explicit interfaces, and control dependencies. It supports ordinary transactions and local debugging. Consider separate services when independent ownership, scaling, isolation, or deployment has measurable value and the team can operate distributed failure modes.

## SOLID and clean boundaries

Use single responsibility to keep reasons to change focused. Depend on stable abstractions at boundaries when this improves substitution or testing; avoid interfaces that merely mirror every function. Dependency inversion is useful where policy should not depend on replaceable infrastructure. Clean or hexagonal architecture can clarify dependency direction, but excessive layers obscure small applications.

## Tests and change safety

Test behavior at the narrowest useful level. Unit tests cover local rules; integration tests verify real boundaries; end-to-end tests cover a small number of important journeys. Tests should make intended behavior visible and catch likely regressions, not freeze implementation details.
