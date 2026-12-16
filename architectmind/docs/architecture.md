# Architecture and delivery plan

## Boundaries

- **MCP interface:** owns protocol schemas, registration, transport, and conversion between MCP messages and application calls. Handlers stay thin.
- **Application services:** implement reusable engineering advice, project analysis, retrieval, and prompt-generation use cases. They can be called and tested without an MCP client.
- **Domain:** holds project, recommendation, architecture, prompt, and knowledge concepts without depending on transport or infrastructure.
- **Knowledge engine:** loads curated, version-controlled documents, applies metadata-aware retrieval, and returns references. It must work without a database.
- **Research:** optional adapters for external technical search and documentation. Retrieved text is untrusted input; sources and dates must be preserved rather than invented.
- **Intelligence workflows:** direct services handle ordinary advice. A stateless LangGraph workflow fans out architecture, security, and operations reviews in parallel, then validates and synthesizes the results. Durable checkpointing is not enabled because requests have no resumable side effects or session state.
- **Infrastructure/shared:** replaceable providers, configuration, logging, and shared error types.

## Repository layout

`src/architectmind/` is the installable package, organized by those boundaries. `knowledge-base/` and `prompt-library/` will hold curated source material and reusable prompt templates. `tests/` mirrors unit, integration, MCP, workflow, and evaluation concerns as they arrive. `docs/` records design choices and operations.

## Milestones

1. **Foundation:** package metadata, configuration, logging, errors, basic tests, and architecture documentation. Implemented.
2. **MCP foundation:** Streamable HTTP server, tools/resources/prompts, bearer prototype gate, and local client instructions. Implemented and covered by SDK v2 integration tests.
3. **Knowledge engine:** metadata convention, curated starter corpus, and lexical retrieval. Implemented; corpus breadth and source review remain limited.
4. **Project discovery:** deterministic level adaptation, context gathering through prompts, and analysis tool. Initial implementation; no persisted session context.
5. **Engineering advisor:** architecture, technology, database, and engineering practice entry points. Initial rule-based guidance; not exhaustive.
6. **AI advisor:** LLM, RAG, LangGraph, multi-agent, and evaluation guidance plus an optional OpenAI Responses adapter. Provider use remains opt-in and requires operator configuration.
7. **Live research:** provider interface and optional Brave Search adapter with source URLs and retrieval timestamps. Implemented; requires a provider key and was not network tested here.
8. **Prompt intelligence:** coding and debugging prompt services plus reusable MCP prompt templates. Initial implementation.
9. **Advanced reasoning:** stateless LangGraph architecture review with parallel specialists, synthesis, curated references, and output validation. Persistent checkpoints, human approval, and durable workflows are intentionally not enabled because they are not required by this request-response product.
10. **Evaluation:** golden questions, retrieval checks, service tests, provider fallback tests, and MCP integration tests. Broad expert-rated answer-quality, latency, and model-cost evaluation remains future work.
11. **Security hardening:** auth gate, SDK request limits, host allowlisting, redaction policy, fixed-endpoint research, OAuth 2.1 resource-server adapter, and Redis/Valkey sliding-window quotas. External authorization-server provisioning, datastore operations, and audit/monitoring remain operational requirements.
12. **Deployment:** locked multi-stage Docker build, Render Blueprint, liveness/readiness endpoints, CI, and Cloud Run notes. Configuration implemented; actual remote deployment, MCP client verification against a hosted service, load tests, and independent security review require external infrastructure and were not performed.

## Compatibility and operational risks

- MCP SDK v2 and client support must be verified against current official documentation before selecting exact APIs. Do not assume all clients support identical auth flows.
- Remote MCP needs authentication, request/origin protections, body and time limits, and careful handling of untrusted research results. A shared bearer token is suitable only for a restricted prototype, not a multi-user public service.
- Render free services can sleep after inactivity, restart, and lose local filesystem state. Keep curated knowledge in the image/repository and avoid relying on local disk for user data. Free PostgreSQL has a limited lifetime; this service will not require it.
- Free-tier availability, cold-start duration, and pricing can change. Confirm current terms at deployment time; never promise continuous availability or free third-party APIs.
- Cloud Run is a possible container alternative, but has billing-account and usage/free-tier conditions that must be checked when deployment is implemented.

## Initial dependency policy

Runtime dependencies include the official MCP Python SDK 2.x, Pydantic, pydantic-settings, HTTPX for the optional search adapter, Redis/Valkey client support, and Uvicorn. LangGraph and OpenAI are pinned optional extras and included in the hosted container; neither requires credentials to start. Pytest and Ruff are development tools. `uv.lock` pins the resolved dependency graph.

