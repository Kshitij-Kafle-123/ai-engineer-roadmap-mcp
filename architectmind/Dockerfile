FROM ghcr.io/astral-sh/uv:0.9.28 AS uv

FROM python:3.12-slim AS build

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

WORKDIR /app
COPY --from=uv /uv /uvx /bin/
COPY pyproject.toml uv.lock README.md ./
COPY src ./src
COPY knowledge-base ./knowledge-base
RUN uv sync --locked --no-dev --no-editable --extra openai --extra langgraph

FROM python:3.12-slim AS runtime

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app
COPY --from=build /app/.venv .venv
COPY --from=build /app/src ./src
COPY --from=build /app/knowledge-base ./knowledge-base

RUN useradd --create-home --uid 10001 appuser
USER appuser

EXPOSE 8000
CMD ["sh", "-c", "uvicorn architectmind.mcp.server:app --host 0.0.0.0 --port ${PORT:-8000} --no-access-log"]
