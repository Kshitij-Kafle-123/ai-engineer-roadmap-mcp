---
title: Evaluation of AI applications
topic: ai-evaluation
category: evaluation
source: ArchitectMind curated evaluation guidance
source_url: https://platform.openai.com/docs/guides/evals
last_verified: 2026-12-16
technology_version: provider evaluation APIs are version-sensitive
review_status: reviewed
maturity: foundational
tags: golden dataset, quality, groundedness, regression, latency, cost
---

Create a representative dataset from real task patterns, including difficult and adversarial cases. Define rubrics and acceptance thresholds before prompt or model tuning. Keep held-out examples to reduce overfitting.

For RAG, measure retrieval relevance and citation support in addition to final answer quality. For agents, test tool selection, argument correctness, stopping behavior, recovery, and permission boundaries. Use deterministic checks where possible and human review for nuanced judgments.

Track quality with latency and cost. Treat model-as-judge results as noisy signals, calibrate them against human judgments, and preserve versioned outputs so regressions can be traced.
