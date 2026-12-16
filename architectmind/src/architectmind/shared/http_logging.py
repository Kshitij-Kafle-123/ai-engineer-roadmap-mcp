"""Low-sensitivity HTTP request logs and response correlation IDs."""

import logging
from time import perf_counter
from uuid import uuid4

logger = logging.getLogger("architectmind.http")


class HttpLoggingMiddleware:
    def __init__(self, app) -> None:
        self.app = app

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        request_id = uuid4().hex
        started = perf_counter()
        response_status = 500

        async def send_with_headers(message):
            nonlocal response_status
            if message["type"] == "http.response.start":
                response_status = message["status"]
                headers = list(message.get("headers", []))
                existing = {name.lower() for name, _ in headers}
                for name, value in (
                    (b"x-request-id", request_id.encode()),
                    (b"x-content-type-options", b"nosniff"),
                    (b"referrer-policy", b"no-referrer"),
                ):
                    if name not in existing:
                        headers.append((name, value))
                message = {**message, "headers": headers}
            await send(message)

        try:
            await self.app(scope, receive, send_with_headers)
        finally:
            logger.info(
                "HTTP request completed",
                extra={
                    "request_id": request_id,
                    "http_method": scope.get("method", ""),
                    "status_code": response_status,
                    "duration_ms": round((perf_counter() - started) * 1000, 2),
                },
            )
