import asyncio

from architectmind.application.ports import LLMResponse
from architectmind.application.services.advisor import AdvisorService
from architectmind.application.services.intelligence import IntelligenceService
from architectmind.application.services.prompt_generation import PromptGenerationService
from architectmind.knowledge.retrieval import KnowledgeRetriever


def test_retrieval_returns_relevant_curated_material() -> None:
    docs = KnowledgeRetriever().retrieve("RAG chunking citations retrieval")

    assert docs
    assert any(doc.topic == "rag" for doc in docs)
    assert docs[0].source_url.startswith("https://")


def test_beginner_advice_adapts_explanation() -> None:
    result = AdvisorService().advise("architecture", "small todo app", "beginner")

    assert "smallest setup" in result["reasoning"][1]
    assert result["trade_offs"]


def test_prompt_contains_context_security_and_acceptance_steps() -> None:
    prompt = PromptGenerationService().generate(
        "Build API", "Inventory service", "intermediate", "No paid services"
    )

    assert "Inventory service" in prompt
    assert "No paid services" in prompt
    assert "Treat references as sources to verify" in prompt
    assert "acceptance criteria" in prompt.lower()


def test_code_review_flags_known_risky_patterns_without_echoing_code() -> None:
    result = AdvisorService.review_code("eval(user_input)\nsubprocess.run(cmd, shell=True)")

    assert {finding["severity"] for finding in result["findings"]} == {"critical", "high"}
    assert all("user_input" not in finding["finding"] for finding in result["findings"])


def test_model_synthesis_is_validated_and_keeps_curated_references() -> None:
    class FakeProvider:
        async def generate(self, request):
            assert request.max_output_tokens == 1200
            assert "untrusted data" in request.input
            return LLMResponse(
                output_text='{"recommendation":"Use a modular monolith.","reasoning":["Small teams can deploy it simply."],"trade_offs":["One deployment unit."],"assumptions":[]}',
                model="test-model",
                input_tokens=100,
                output_tokens=20,
            )

    service = IntelligenceService(
        AdvisorService(), KnowledgeRetriever(), FakeProvider(), "test-model"
    )
    result = asyncio.run(service.advise("architecture", "small task tracker", "beginner"))

    assert result["reasoning_mode"] == "model_synthesis"
    assert result["recommendation"] == "Use a modular monolith."
    assert result["references"]


def test_invalid_model_output_falls_back_to_curated_guidance() -> None:
    class InvalidProvider:
        async def generate(self, _request):
            return LLMResponse(output_text="not json", model="test-model")

    service = IntelligenceService(
        AdvisorService(), KnowledgeRetriever(), InvalidProvider(), "test-model"
    )
    result = asyncio.run(service.advise("architecture", "small task tracker"))

    assert result["reasoning_mode"] == "curated_rules_provider_fallback"
    assert result["recommendation"]
