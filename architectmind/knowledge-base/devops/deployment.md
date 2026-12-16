---
title: Delivery and deployment basics
topic: devops
category: devops
source: Docker Documentation
source_url: https://docs.docker.com/build/building/best-practices/
last_verified: 2026-12-16
technology_version: platform details change; verify current documentation
review_status: reviewed
maturity: foundational
tags: Docker, CI/CD, health checks, secrets, rollback, observability
---

Build small reproducible images, pin or constrain dependencies, run as a non-root user where practical, and keep credentials out of build arguments and image layers. Configure the service to bind to the platform-provided port and address.

CI should run formatting or lint checks, tests, and image build before deployment. Use health checks that reflect whether the service can handle work, not merely whether a process exists. Document rollbacks and verify backups and restore procedures for stateful services.

Free hosting can sleep or restart, and local files may be ephemeral. Keep important curated content in the image and do not claim always-on availability for a free service. Confirm platform terms and pricing at deployment time.
