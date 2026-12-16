import asyncio
import logging

from architectmind.shared.http_logging import HttpLoggingMiddleware


def test_http_logger_adds_request_id_without_logging_request_content(caplog) -> None:
    caplog.set_level(logging.INFO, logger="architectmind.http")
    sent = []

    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    async def receive():
        return {"type": "http.request", "body": b"secret prompt", "more_body": False}

    async def send(message):
        sent.append(message)

    middleware = HttpLoggingMiddleware(app)
    scope = {"type": "http", "method": "POST", "path": "/mcp", "query_string": b"token=secret"}
    asyncio.run(middleware(scope, receive, send))

    headers = dict(sent[0]["headers"])
    assert len(headers[b"x-request-id"]) == 32
    assert headers[b"x-content-type-options"] == b"nosniff"
    assert "HTTP request completed" in caplog.text
    assert "secret prompt" not in caplog.text
    assert "token=secret" not in caplog.text
