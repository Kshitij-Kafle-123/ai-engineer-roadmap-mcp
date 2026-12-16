import asyncio

import pytest


def test_server_registers_required_mcp_primitives() -> None:
    pytest.importorskip("mcp.server.mcpserver", reason="Requires the official MCP Python SDK v2")
    from mcp import Client

    from architectmind.mcp.server import build_server

    server = build_server()
    http_app = server.streamable_http_app(max_request_body_size=1024)
    assert http_app is not None

    async def inspect_primitives() -> None:
        async with Client(server) as client:
            tools = await client.list_tools()
            prompts = await client.list_prompts()
            resources = await client.list_resources()
            tool_names = {item.name for item in tools.tools}
            prompt_names = {item.name for item in prompts.prompts}
            resource_uris = {str(item.uri) for item in resources.resources}
            assert tool_names == {
                "analyze_project",
                "assess_developer_level",
                "recommend_architecture",
                "recommend_technology_stack",
                "design_database",
                "design_ai_system",
                "design_rag_system",
                "design_langgraph_workflow",
                "research_technology",
                "generate_coding_prompt",
                "generate_debugging_prompt",
                "review_architecture",
                "review_code",
                "plan_implementation",
                "evaluate_ai_system",
                "production_readiness_review",
            }
            assert prompt_names == {
                "discover_new_project",
                "architect_new_application",
                "build_backend_application",
                "build_ai_application",
                "build_rag_system",
                "build_langgraph_agent",
                "build_multi_agent_system",
                "design_database_architecture",
                "debug_application",
                "review_existing_codebase",
                "refactor_application",
                "implement_authentication",
                "improve_performance",
                "prepare_for_production",
                "mentor_beginner_developer",
            }
            assert len(resource_uris) == 13
            assert "architectmind://knowledge/rag" in resource_uris

    asyncio.run(inspect_primitives())
