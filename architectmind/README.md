# ArchitectMind MCP

ArchitectMind is an engineering advisor and context-aware prompt generator for MCP-compatible coding agents. It provides guidance; the connected agent implements changes and the developer remains in control.

## Current prototype

- Official MCP Python SDK v2 interface over Streamable HTTP (`/mcp`) with tools, curated knowledge resources, and reusable prompts.
- Optional LangGraph parallel architecture review that gathers architecture, security, and operations perspectives and validates the synthesized response. The workflow is stateless; it does not need a database or checkpoint store.
- Dependency-free local Markdown retrieval and deterministic baseline guidance. Without model configuration, recommendations use modest heuristics and should be reviewed against project context.
- Optional OpenAI Responses API synthesis for advisor recommendations. It is disabled unless the optional `openai` extra, API key, and model are configured; model usage can incur charges. Curated guidance remains the fallback and the only source of returned references.
- Project-aware coding and debugging prompt generation.
- Optional Brave Search adapter. Live research is unavailable until an API key is configured; the key may incur provider charges.
- A browser-based MCP tester at `/` for connecting with a bearer token and calling tools, reading resources, and getting prompts. The token remains in page memory and is not persisted.
- `/health` and `/ready`, prototype bearer-token gate or optional OAuth 2.1 resource-server integration, SDK-enforced request-size limit, Redis/Valkey shared rate limiting in production, structured logs, Docker, and Render Blueprint.
- No user-data database, shell access, external project file access, or deployment actions.

The generated bearer token is for a restricted private prototype only. Multi-user OAuth uses an externally provisioned authorization server and its RFC 7662 endpoint. See [security and deployment details](docs/deployment.md).

## Project structure

```text
src/architectmind/
  application/services/    advisor, prompt generation, research use cases
  domain/                   transport-independent models
  knowledge/                curated Markdown retrieval
  mcp/                      MCP registration and HTTP request guard
  research/                 optional provider interface and Brave adapter
  shared/                   logging and shared exceptions
knowledge-base/              reviewed topic documents and source metadata
tests/                       unit checks, MCP registration, golden questions
docs/                         architecture, deployment, and operations notes
```

## Development

Requires Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```sh
uv sync --locked --extra langgraph
uv run pytest
uv run ruff check .
uv run mcp dev src/architectmind/mcp/server.py
```

The container installs the optional OpenAI and LangGraph integrations. For local model-backed advice, use `uv sync --extra openai`; for the parallel review workflow, use `uv sync --extra langgraph`. Configure the corresponding `ARCHITECTMIND_OPENAI_*` values to enable model synthesis. Project context is sent to the configured model provider when enabled. Review your data-handling requirements and configure provider spending controls and service request limits first.

Copy `.env.example` to `.env` for local configuration. In production, set a random `ARCHITECTMIND_BEARER_TOKEN` of at least 24 characters and the correct `ARCHITECTMIND_ALLOWED_HOSTS`. Never commit secrets.

## Deployment

Select `architectmind/render.yaml` as the Blueprint file in Render. Its Docker service binds to the platform port and uses `/health`. After deployment, open the service URL for the browser MCP tester. Free Render services sleep after 15 minutes of inactivity, take about a minute to wake, may restart, and lose local filesystem changes. The app keeps curated knowledge in the repository image and does not require persistent storage. See [deployment details](docs/deployment.md).

## Roadmap status

The repository provides code paths for the foundation, advisor and prompt workflows, live-search adapter, MCP interface, OAuth resource-server integration, shared rate limiting, a LangGraph specialist-review workflow, evaluation examples, and deployment configuration. It is not yet a generally available production service: expert review of the knowledge corpus, external identity-provider setup, monitoring, deployment validation, and load/security testing are still operational release requirements.

