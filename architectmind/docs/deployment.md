# Deployment

## Render free web service

The repository includes a Dockerfile and `render.yaml`. Select `architectmind/render.yaml` as the Blueprint file. It creates a free web service and a private free Key Value store for shared rate limits. The app binds to `0.0.0.0` and Render's `PORT`; Render's `RENDER_EXTERNAL_HOSTNAME` is added to the MCP SDK Host allowlist. `/health` is a liveness route and `/ready` checks Redis/Valkey for deployment health. The service root `/` serves a browser MCP tester; `/mcp` remains the protocol endpoint. In prototype mode, `/mcp` requires `Authorization: Bearer <token>`; Render generates a token and HMAC key.

The browser tester connects to the same-origin `/mcp` endpoint. Enter the bearer token in the page; the client keeps it only in page memory and does not write it to local or session storage. It can list and call tools, read resources, and get prompts. Use a private device and close the page when finished. This simple tester is intended for development and manual checks, not as a multi-user administration console.

This generated bearer token is a restricted private-prototype gate. Anyone who receives it can use the service, and all callers share one identity and quota. For multi-user deployments, remove `ARCHITECTMIND_BEARER_TOKEN` and configure all five `ARCHITECTMIND_OAUTH_*` settings from `.env.example`. The OAuth 2.1 resource-server integration uses the configured authorization server's RFC 7662 introspection endpoint, requires issuer/resource metadata and the `architectmind:use` scope, and checks the resource audience. The authorization server still needs to be provisioned and configured by the operator; user sign-in, token issuance, and user lifecycle remain external responsibilities.

Host and Origin allowlists are separate. `ARCHITECTMIND_ALLOWED_ORIGINS` enables the MCP transport's Origin check but does not enable browser CORS; browser-hosted clients need an explicit CORS policy before they can connect.

On Render, the Blueprint trusts `CF-Connecting-IP`, which Render documents as set by its Cloudflare edge. The application validates it as an IP address before using it in rate-limit keys. Keep this setting only while requests can reach the service through that trusted edge. For other platforms, leave the header unset unless the ingress proxy is known to overwrite the selected header.

Render's free web service sleeps after 15 minutes without inbound traffic, takes about a minute to wake, may restart, and loses local filesystem changes when spun down or redeployed. The free Key Value instance is 25 MB and loses rate counters on restart; that only temporarily resets abuse limits. The application stores curated knowledge in the image and has no user-data persistence. Render says free instances are for testing and prototypes rather than production; use paid web and persistent Key Value plans for production workloads. Do not send artificial keep-alive traffic. Check Render's [current free service limitations](https://render.com/docs/free) and [Key Value behavior](https://render.com/docs/key-value) before deployment. No always-on availability is promised on free plans.

The optional Brave Search integration requires `ARCHITECTMIND_RESEARCH_API_KEY`. It can incur provider charges; search is not required for curated knowledge or MCP startup. The optional OpenAI Responses integration requires installing the `openai` extra and setting both `ARCHITECTMIND_OPENAI_API_KEY` and `ARCHITECTMIND_OPENAI_MODEL`. When enabled, supplied project context is sent to OpenAI. Review applicable data handling and retention requirements and configure provider-side spending limits; the application does not enforce a monetary budget.

## Google Cloud Run alternative

Build and deploy the same container to Cloud Run. Supply a secret through Secret Manager and use Cloud Run's HTTPS endpoint. A billing account is generally required even when usage may fit an eligible free allowance; quotas, region availability, request pricing, and free-tier terms change. Review current [Cloud Run pricing](https://cloud.google.com/run/pricing) and [free tier](https://cloud.google.com/free) before deployment. Set `ARCHITECTMIND_ALLOWED_HOSTS` to the service hostname if `RENDER_EXTERNAL_HOSTNAME` is absent. Avoid relying on local filesystem state; instance storage is ephemeral.

## Local MCP Inspector

With a Python environment that has installed the pinned MCP v2 dependency, run:

```sh
uv sync --locked --extra langgraph
uv run mcp dev src/architectmind/mcp/server.py
```

For hosted-style testing, configure a local bearer token and start `uv run uvicorn architectmind.mcp.server:app --host 127.0.0.1 --port 8000`; connect the MCP client to `http://127.0.0.1:8000/mcp` with the Authorization header. The Inspector command is intended for local development. Do not expose an unauthenticated development process publicly.

## Operations and retention

Logs include a generated request ID, method, status, and duration; they omit request paths, headers, payloads, source code, prompts, and provider responses. This service does not persist user conversations, code, or project data. Rate limiting uses Redis/Valkey sliding windows keyed by HMACs of client credentials and source addresses. The free instance is volatile and its counters reset on restart. For production, use a persistent, monitored datastore, appropriate per-user quotas and alerts, and an identity provider with audited lifecycle and revocation controls.

