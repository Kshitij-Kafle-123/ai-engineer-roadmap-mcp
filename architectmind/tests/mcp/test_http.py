from starlette.testclient import TestClient

from architectmind.mcp.auth import RequestGuard
from architectmind.mcp.server import app


def test_streamable_http_startup_health_and_bearer_gate() -> None:
    protected_app = RequestGuard(app, "p" * 32, 20)
    initialize = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2025-06-18",
            "capabilities": {},
            "clientInfo": {"name": "architectmind-test", "version": "1"},
        },
    }

    with TestClient(protected_app, base_url="http://localhost") as client:
        assert client.get("/health").json()["status"] == "ok"
        assert client.get("/ready").json()["status"] == "ready"
        unauthorized = client.post("/mcp", json=initialize)
        assert unauthorized.status_code == 401

        response = client.post(
            "/mcp",
            json=initialize,
            headers={
                "Authorization": "Bearer " + "p" * 32,
                "Accept": "application/json, text/event-stream",
            },
        )
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/event-stream")
        assert "protocolVersion" in response.text
        assert response.headers.get("x-request-id")
