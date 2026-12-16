"""Optional OpenAI Responses API adapter."""

from architectmind.application.ports import LLMRequest, LLMResponse


class LLMProviderError(Exception):
    """Safe provider failure without upstream credentials or response payloads."""


class OpenAIResponsesProvider:
    def __init__(self, api_key: str) -> None:
        from openai import AsyncOpenAI

        self.client = AsyncOpenAI(api_key=api_key, timeout=20.0, max_retries=1)

    async def generate(self, request: LLMRequest) -> LLMResponse:
        from openai import APIError

        try:
            response = await self.client.responses.create(
                model=request.model,
                instructions=request.instructions,
                input=request.input,
                max_output_tokens=request.max_output_tokens,
            )
        except APIError as exc:
            raise LLMProviderError("LLM provider request failed") from exc
        usage = response.usage
        return LLMResponse(
            output_text=response.output_text,
            model=response.model,
            input_tokens=usage.input_tokens if usage else None,
            output_tokens=usage.output_tokens if usage else None,
            provider_request_id=getattr(response, "_request_id", None),
        )

    async def aclose(self) -> None:
        await self.client.close()
