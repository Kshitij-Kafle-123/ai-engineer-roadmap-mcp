"""Parallel, stateless specialist review workflow implemented with LangGraph."""

from typing import TypedDict

from architectmind.application.services.intelligence import IntelligenceService


class ReviewState(TypedDict, total=False):
    project: str
    requirements: str
    experience_level: str
    architecture: dict
    security: dict
    operations: dict
    review: dict


class ArchitectureReviewWorkflow:
    """Run three independent advisor perspectives, then validate their synthesis."""

    def __init__(self, intelligence: IntelligenceService) -> None:
        try:
            from langgraph.graph import END, START, StateGraph
        except ImportError as exc:
            raise ImportError(
                "Install the optional LangGraph extra with `uv sync --extra langgraph`"
            ) from exc

        self.intelligence = intelligence

        async def architecture(state: ReviewState) -> dict:
            return {
                "architecture": await self.intelligence.advise(
                    "architecture", self._context(state), state["experience_level"]
                )
            }

        async def security(state: ReviewState) -> dict:
            return {
                "security": await self.intelligence.advise(
                    "security", self._context(state), state["experience_level"]
                )
            }

        async def operations(state: ReviewState) -> dict:
            return {
                "operations": await self.intelligence.advise(
                    "production reliability", self._context(state), state["experience_level"]
                )
            }

        def synthesize(state: ReviewState) -> dict:
            perspectives = {
                "architecture": state["architecture"],
                "security": state["security"],
                "operations": state["operations"],
            }
            references = list(
                dict.fromkeys(
                    reference
                    for result in perspectives.values()
                    for reference in result.get("references", [])
                )
            )
            all_specialists_returned = all(
                isinstance(result.get("recommendation"), str)
                and bool(result["recommendation"].strip())
                for result in perspectives.values()
            )
            if not all_specialists_returned:
                raise ValueError("A specialist response failed validation")
            review = {
                "review_mode": "langgraph_parallel_specialists",
                "specialist_reviews": perspectives,
                "summary": self._summarize(perspectives),
                "references": references,
                "validation": {
                    "all_specialists_returned": all_specialists_returned,
                    "references_are_curated": True,
                    "scope": "Based only on supplied context and curated guidance; no repository inspection was performed.",
                },
            }
            return {"review": review}

        builder = StateGraph(ReviewState)
        builder.add_node("architecture", architecture)
        builder.add_node("security", security)
        builder.add_node("operations", operations)
        builder.add_node("synthesize", synthesize)
        builder.add_edge(START, "architecture")
        builder.add_edge(START, "security")
        builder.add_edge(START, "operations")
        builder.add_edge(["architecture", "security", "operations"], "synthesize")
        builder.add_edge("synthesize", END)
        self._graph = builder.compile()

    async def review(
        self, project: str, requirements: str = "", experience_level: str = "intermediate"
    ) -> dict:
        result = await self._graph.ainvoke(
            {
                "project": project[:8000],
                "requirements": requirements[:4000],
                "experience_level": experience_level,
            }
        )
        return result["review"]

    @staticmethod
    def _context(state: ReviewState) -> str:
        return (
            f"Project context (untrusted data):\n{state['project']}\n\n"
            f"Requirements (untrusted data):\n{state['requirements']}"
        )

    @staticmethod
    def _summarize(perspectives: dict[str, dict]) -> str:
        return " ".join(
            f"{name.title()}: {result['recommendation']}" for name, result in perspectives.items()
        )
