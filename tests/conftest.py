import os

# Set before app.main is imported, so a local .env does not change the tests.
os.environ["ALLOWED_ORIGIN"] = "https://shop.example"
os.environ["TENSORPASS_SITE_KEY"] = "tpk_test"
os.environ["RATE_LIMIT_PER_MINUTE"] = "100000"
os.environ["PUBLIC_URL"] = ""

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="session")
def client():
    # The MCP session manager runs once per process, so every test shares one client.
    with TestClient(app, base_url="http://localhost:8000") as shared:
        yield shared


@pytest.fixture(autouse=True)
def leads_db(tmp_path, monkeypatch):
    path = tmp_path / "leads.db"
    monkeypatch.setenv("LEADS_DB", str(path))
    return path


@pytest.fixture
def rpc(client):
    def call(method, params=None, **headers):
        return client.post(
            "/api/mcp",
            json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}},
            headers={
                "Accept": "application/json, text/event-stream",
                "MCP-Protocol-Version": "2025-06-18",
                **headers,
            },
        )

    return call


@pytest.fixture
def tool(rpc):
    def call(name, /, **arguments):
        answer = rpc("tools/call", {"name": name, "arguments": arguments})
        assert answer.status_code == 200, answer.text
        return answer.json()["result"]

    return call
