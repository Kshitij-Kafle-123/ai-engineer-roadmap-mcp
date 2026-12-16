import asyncio

from architectmind.application.services.architecture_review import ArchitectureReviewWorkflow


class FakeIntelligence:
    async def advise(self, capability: str, project: str, experience_level: str) -> dict:
        await asyncio.sleep(0)
        return {
            "recommendation": f"Review {capability} for this project.",
            "references": [capability, "shared-reference"],
            "reasoning_mode": "curated_rules",
        }


def test_parallel_architecture_review_synthesizes_validated_specialists() -> None:
    workflow = ArchitectureReviewWorkflow(FakeIntelligence())
    result = asyncio.run(
        workflow.review("an inventory service", "Must support audit history", "beginner")
    )

    assert result["review_mode"] == "langgraph_parallel_specialists"
    assert set(result["specialist_reviews"]) == {"architecture", "security", "operations"}
    assert result["validation"]["all_specialists_returned"] is True
    assert result["references"] == [
        "architecture",
        "shared-reference",
        "security",
        "production reliability",
    ]
    assert result["summary"].startswith("Architecture: Review architecture")
