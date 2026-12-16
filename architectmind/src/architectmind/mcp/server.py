"""MCP primitives and Streamable HTTP application wiring."""

import os
from contextlib import asynccontextmanager
from functools import lru_cache

from mcp.server.auth.settings import AuthSettings
from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from starlette.applications import Starlette
from starlette.responses import HTMLResponse, JSONResponse, Response
from starlette.routing import Mount, Route

from architectmind.application.services.advisor import AdvisorService
from architectmind.application.services.architecture_review import ArchitectureReviewWorkflow
from architectmind.application.services.intelligence import IntelligenceService
from architectmind.application.services.prompt_generation import PromptGenerationService
from architectmind.application.services.research import ResearchService
from architectmind.config import get_settings
from architectmind.infrastructure.llm.openai_provider import OpenAIResponsesProvider
from architectmind.knowledge.retrieval import KnowledgeRetriever
from architectmind.mcp.auth import RequestGuard
from architectmind.mcp.oauth import IntrospectionTokenVerifier
from architectmind.mcp.rate_limit import InMemoryRateLimiter, RedisRateLimiter
from architectmind.research.providers import BraveSearchProvider
from architectmind.shared.http_logging import HttpLoggingMiddleware
from architectmind.shared.logging import configure_logging
from architectmind.web.tester import HTML as TESTER_HTML
from architectmind.web.tester import JAVASCRIPT as TESTER_JAVASCRIPT

_oauth_verifier: IntrospectionTokenVerifier | None = None
_llm_provider: OpenAIResponsesProvider | None = None


@lru_cache(maxsize=1)
def build_server() -> MCPServer:
    global _oauth_verifier
    global _llm_provider
    knowledge = KnowledgeRetriever()
    advisor = AdvisorService(knowledge)
    prompts = PromptGenerationService(knowledge)
    settings = get_settings()
    if bool(settings.openai_api_key) != bool(settings.openai_model):
        raise RuntimeError(
            "Configure both ARCHITECTMIND_OPENAI_API_KEY and ARCHITECTMIND_OPENAI_MODEL"
        )
    if settings.openai_api_key:
        try:
            _llm_provider = OpenAIResponsesProvider(settings.openai_api_key.get_secret_value())
        except ImportError as exc:
            raise RuntimeError(
                "Install the optional OpenAI extra with `uv sync --extra openai`"
            ) from exc
    intelligence = IntelligenceService(advisor, knowledge, _llm_provider, settings.openai_model)
    try:
        architecture_review = ArchitectureReviewWorkflow(intelligence)
    except ImportError:
        architecture_review = None
    research_provider = (
        BraveSearchProvider(settings.research_api_key.get_secret_value())
        if settings.research_api_key
        else None
    )
    research = ResearchService(research_provider)
    oauth_values = (
        settings.oauth_issuer_url,
        settings.oauth_resource_server_url,
        settings.oauth_introspection_url,
        settings.oauth_client_id,
        settings.oauth_client_secret,
    )
    if any(oauth_values) and not all(oauth_values):
        raise RuntimeError("Configure all ARCHITECTMIND_OAUTH_* values together")
    if all(oauth_values) and settings.bearer_token:
        raise RuntimeError(
            "Configure either external OAuth or prototype bearer-token auth, not both"
        )
    server_options = {}
    if all(oauth_values):
        issuer_url = str(settings.oauth_issuer_url)
        resource_url = str(settings.oauth_resource_server_url)
        verifier = IntrospectionTokenVerifier(
            str(settings.oauth_introspection_url),
            settings.oauth_client_id,
            settings.oauth_client_secret.get_secret_value(),
            resource_url,
            issuer_url,
        )
        _oauth_verifier = verifier
        server_options = {
            "token_verifier": verifier,
            "auth": AuthSettings(
                issuer_url=settings.oauth_issuer_url,
                resource_server_url=settings.oauth_resource_server_url,
                required_scopes=["architectmind:use"],
                validate_token_resource=True,
            ),
        }
    server = MCPServer(
        name="ArchitectMind MCP",
        instructions="Engineering advisor and coding-agent prompt generator. Recommendations are advisory; developers remain in control.",
        **server_options,
    )

    async def advise(capability: str, project: str, experience_level: str = "intermediate") -> dict:
        return await intelligence.advise(capability, project, experience_level)

    @server.tool()
    async def analyze_project(project: str, experience_level: str = "intermediate") -> dict:
        """Analyze supplied project context and identify initial architecture concerns."""
        return await advise("architecture", project, experience_level)

    @server.tool()
    def assess_developer_level(question: str, self_reported_level: str = "unspecified") -> dict:
        """Suggest an explanation depth based on the supplied question and self-report."""
        allowed = {"beginner", "intermediate", "advanced"}
        level = self_reported_level if self_reported_level in allowed else "intermediate"
        markers = {
            "beginner": ["new", "explain", "what is"],
            "advanced": ["consistency", "latency", "throughput", "failure domain"],
        }
        observed = [level]
        if any(marker in question.lower() for marker in markers["beginner"]):
            observed.append("question asks for foundational explanation")
        if any(marker in question.lower() for marker in markers["advanced"]):
            observed.append("question includes advanced systems concerns")
        return {
            "recommended_level": level,
            "signals": observed,
            "caveat": "Adapt to each request; this is not a fixed assessment of ability.",
        }

    @server.tool()
    async def recommend_architecture(project: str, experience_level: str = "intermediate") -> dict:
        """Recommend a suitable starting software architecture with trade-offs."""
        return await advise("architecture", project, experience_level)

    @server.tool()
    async def recommend_technology_stack(
        project: str, constraints: str = "", experience_level: str = "intermediate"
    ) -> dict:
        """Recommend a conservative technology direction from supplied needs and constraints."""
        return await advise("technology stack " + constraints, project, experience_level)

    @server.tool()
    async def design_database(
        project: str, data_entities: str = "", experience_level: str = "intermediate"
    ) -> dict:
        """Suggest a database approach and identify data-model questions."""
        return await advise("database " + data_entities, project, experience_level)

    @server.tool()
    async def design_ai_system(
        project: str, requirements: str = "", experience_level: str = "intermediate"
    ) -> dict:
        """Give initial guidance on an AI-enabled application architecture."""
        return await advise("ai " + requirements, project, experience_level)

    @server.tool()
    async def design_rag_system(
        project: str, corpus: str = "", experience_level: str = "intermediate"
    ) -> dict:
        """Outline a RAG system direction, retrieval stages, and trade-offs."""
        return await advise("rag " + corpus, project, experience_level)

    @server.tool()
    async def design_langgraph_workflow(
        project: str, workflow: str = "", experience_level: str = "intermediate"
    ) -> dict:
        """Assess whether a LangGraph workflow is justified and suggest a shape."""
        return await advise("langgraph " + workflow, project, experience_level)

    @server.tool()
    async def research_technology(query: str) -> dict:
        """Search current technical information when an optional provider is configured."""
        return await research.research(query)

    @server.tool()
    def generate_coding_prompt(
        task: str,
        project_context: str,
        experience_level: str = "intermediate",
        constraints: str = "",
    ) -> str:
        """Generate a structured, project-aware prompt for a coding agent."""
        return prompts.generate(task, project_context, experience_level, constraints)

    @server.tool()
    def generate_debugging_prompt(
        problem: str, observed_behavior: str, expected_behavior: str, project_context: str = ""
    ) -> str:
        """Generate a debugging prompt that asks for evidence and a minimal fix."""
        return prompts.generate(
            "Debug: " + problem,
            f"{project_context}\nObserved: {observed_behavior}\nExpected: {expected_behavior}",
        )

    @server.tool()
    async def review_architecture(architecture: str, requirements: str = "") -> dict:
        """Review supplied architecture through parallel specialists; never implies repository inspection."""
        if architecture_review is not None:
            return await architecture_review.review(architecture, requirements)
        return await advise(
            "architecture security reliability scale", f"{requirements}\n{architecture}"
        )

    @server.tool()
    def review_code(
        code: str,
        language: str = "unspecified",
        review_focus: str = "correctness, security, maintainability",
    ) -> dict:
        """Run a small transparent heuristic scan on supplied code; findings need human review."""
        return advisor.review_code(code, language, review_focus)

    @server.tool()
    def plan_implementation(
        goal: str, constraints: str = "", experience_level: str = "intermediate"
    ) -> dict:
        """Break a project goal into ordered implementation stages and acceptance checks."""
        prompt = prompts.generate(
            "Plan implementation: " + goal, goal, experience_level, constraints
        )
        return {
            "stages": [
                "Clarify requirements and inspect supplied context",
                "Establish a runnable foundation",
                "Implement one vertical slice",
                "Add integrations and error handling",
                "Evaluate, harden, and prepare deployment",
            ],
            "acceptance": [
                "Each stage can be reviewed independently",
                "Critical behavior has tests",
                "Assumptions and unresolved decisions are explicit",
            ],
            "agent_prompt": prompt,
        }

    @server.tool()
    def evaluate_ai_system(
        system_description: str, evaluation_goal: str = "quality and reliability"
    ) -> dict:
        """Propose an evaluation plan for an AI, RAG, or agent system."""
        return {
            "dimensions": [
                "task correctness",
                "grounding and citation quality",
                "safety and prompt injection resistance",
                "latency",
                "cost",
                "regression rate",
            ],
            "method": "Build a representative labeled dataset, define pass criteria before tuning, and combine automated scoring with human review for ambiguous outputs.",
            "goal": evaluation_goal,
            "system": system_description[:4000],
        }

    @server.tool()
    async def production_readiness_review(
        system_description: str, expected_traffic: str = "unknown"
    ) -> dict:
        """Review production readiness concerns from supplied system context."""
        result = await advise("production security reliability", system_description)
        result["checklist"] = [
            "Authentication and authorization",
            "timeouts and bounded retries",
            "health and readiness probes",
            "structured redacted logs",
            "backup and recovery",
            "load and security tests",
            "operational ownership",
        ]
        result["expected_traffic"] = expected_traffic
        return result

    resource_topics = {
        "software-engineering": "software-engineering",
        "system-design": "system-design",
        "clean-architecture": "clean-architecture",
        "database-design": "database-design",
        "llm-engineering": "llm-engineering",
        "rag": "rag",
        "langgraph": "langgraph",
        "multi-agent-systems": "multi-agent-systems",
        "ai-evaluation": "ai-evaluation",
        "security": "security",
        "testing": "testing",
        "devops": "devops",
        "prompt-engineering": "prompt-engineering",
    }

    def make_resource(topic_name: str):
        def read_resource() -> str:
            return knowledge.read_topic(topic_name)

        read_resource.__name__ = f"knowledge_{topic_name.replace('-', '_')}"
        read_resource.__doc__ = f"Read curated guidance about {topic_name.replace('-', ' ')}."
        return read_resource

    for resource_name, topic in resource_topics.items():
        server.resource(f"architectmind://knowledge/{resource_name}")(make_resource(topic))

    prompt_definitions = {
        "discover_new_project": "Discover a new project: ask focused questions about users, outcomes, constraints, existing systems, and success measures before proposing a plan.",
        "architect_new_application": "Design an application architecture from supplied requirements. Explain components, boundaries, data flow, alternatives, and operational trade-offs.",
        "build_backend_application": "Plan a backend application with API contracts, domain boundaries, persistence, security, validation, and tests.",
        "build_ai_application": "Plan an AI application with replaceable provider adapters, structured outputs, timeouts, retries, cost controls, and evaluation.",
        "build_rag_system": "Plan ingestion, parsing, chunking, embeddings, retrieval, optional reranking, context assembly, citations, and RAG evaluation.",
        "build_langgraph_agent": "Plan a typed LangGraph workflow only where state, branching, persistence, or human review justify it.",
        "build_multi_agent_system": "First test whether independent parallel specialists materially improve the outcome; compare against a single workflow and include coordination and failure costs.",
        "design_database_architecture": "Map entities, access patterns, consistency needs, indexes, migrations, backup, and recovery to an appropriately simple database design.",
        "debug_application": "Debug from reproducible evidence: separate observed and expected behavior, form hypotheses, isolate a minimal cause, and verify a small fix.",
        "review_existing_codebase": "Review only supplied files and context. Prioritize concrete correctness, security, reliability, and maintainability findings with evidence.",
        "refactor_application": "Propose a behavior-preserving refactor in small steps, with tests before and after each structural change.",
        "implement_authentication": "Plan authentication and authorization for the stated application. Identify user and service identities, session or token lifetimes, storage, authorization boundaries, secret handling, abuse controls, recovery, and tests. Prefer a maintained identity provider over custom cryptography.",
        "improve_performance": "Investigate performance from measurements. Establish a baseline, identify the limiting resource, propose the smallest measurable change, and define regression checks for latency, throughput, and resource use.",
        "prepare_for_production": "Assess authentication, secrets, validation, timeouts, failure behavior, observability, backup, load, security, and recovery against stated service goals.",
        "mentor_beginner_developer": "Explain the supplied engineering topic in everyday language, define unfamiliar terms, use a small example, and give one manageable next step.",
    }

    def make_prompt(prompt_name: str, body_text: str):
        def prompt(context: str = "[Provide project context and constraints.] ") -> str:
            return f"{body_text}\n\nSupplied context:\n{context}\n\nState assumptions, request missing critical facts, and report trade-offs."

        prompt.__name__ = prompt_name
        prompt.__doc__ = body_text
        return prompt

    for prompt_name, body in prompt_definitions.items():
        server.prompt()(make_prompt(prompt_name, body))

    return server


async def health(_request):
    return JSONResponse({"status": "ok", "service": "architectmind-mcp"})


async def browser_tester(_request):
    return HTMLResponse(
        TESTER_HTML,
        headers={
            "cache-control": "no-store",
            "content-security-policy": (
                "default-src 'none'; script-src 'self'; style-src 'unsafe-inline'; "
                "connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
            ),
        },
    )


async def browser_tester_script(_request):
    return Response(
        TESTER_JAVASCRIPT,
        media_type="text/javascript",
        headers={"cache-control": "no-store"},
    )


async def readiness(request):
    limiter = request.app.state.rate_limiter
    if isinstance(limiter, RedisRateLimiter):
        try:
            await limiter.check()
        except Exception:
            return JSONResponse({"status": "not_ready"}, status_code=503)
    return JSONResponse({"status": "ready"})


def create_app():
    settings = get_settings()
    configure_logging(settings.log_level)
    oauth_configured = all(
        (
            settings.oauth_issuer_url,
            settings.oauth_resource_server_url,
            settings.oauth_introspection_url,
            settings.oauth_client_id,
            settings.oauth_client_secret,
        )
    )
    if settings.environment == "production" and not (settings.bearer_token or oauth_configured):
        raise RuntimeError("ARCHITECTMIND_BEARER_TOKEN is required in production prototype mode")
    if settings.environment == "production" and not settings.redis_url:
        raise RuntimeError(
            "ARCHITECTMIND_REDIS_URL is required for shared production rate limiting"
        )
    if settings.environment == "production" and not settings.rate_limit_hmac_key:
        raise RuntimeError("ARCHITECTMIND_RATE_LIMIT_HMAC_KEY is required in production")
    server = build_server()
    hostname = os.getenv("RENDER_EXTERNAL_HOSTNAME")
    if (
        settings.environment == "production"
        and not hostname
        and not any(
            not host.startswith(("localhost", "127.0.0.1", "[::1]"))
            for host in settings.allowed_hosts
        )
    ):
        raise RuntimeError("Set ARCHITECTMIND_ALLOWED_HOSTS for the production hostname")
    allowed_hosts = settings.allowed_hosts + ([hostname, f"{hostname}:*"] if hostname else [])
    transport_security = TransportSecuritySettings(
        allowed_hosts=allowed_hosts,
        allowed_origins=settings.allowed_origins,
    )
    mcp_app = server.streamable_http_app(
        transport_security=transport_security,
        max_request_body_size=settings.max_request_bytes,
    )
    limiter = RedisRateLimiter(settings.redis_url) if settings.redis_url else InMemoryRateLimiter()

    @asynccontextmanager
    async def lifespan(_app):
        try:
            async with server.session_manager.run():
                if isinstance(limiter, RedisRateLimiter):
                    await limiter.check()
                yield
        finally:
            await limiter.close()
            if _oauth_verifier is not None:
                await _oauth_verifier.aclose()
            if _llm_provider is not None:
                await _llm_provider.aclose()

    app = Starlette(
        routes=[
            Route("/", browser_tester, methods=["GET"]),
            Route("/tester.js", browser_tester_script, methods=["GET"]),
            Route("/health", health),
            Route("/ready", readiness),
            Mount("/", app=mcp_app),
        ],
        lifespan=lifespan,
    )
    app.state.rate_limiter = limiter
    return HttpLoggingMiddleware(
        RequestGuard(
            app,
            settings.bearer_token.get_secret_value() if settings.bearer_token else None,
            settings.requests_per_minute,
            rate_limiter=limiter,
            hmac_key=settings.rate_limit_hmac_key.get_secret_value()
            if settings.rate_limit_hmac_key
            else None,
            ip_requests_per_minute=settings.ip_requests_per_minute,
            trusted_client_ip_header=settings.trusted_client_ip_header,
        )
    )


mcp = build_server()
app = create_app()
