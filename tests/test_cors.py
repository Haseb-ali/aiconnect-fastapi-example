import pytest

ALLOWED = "https://shop.example"


def test_preflight_allows_the_headers_it_names(client):
    asked = "content-type,mcp-method,mcp-name,mcp-param-query"
    answer = client.options(
        "/api/mcp",
        headers={
            "Origin": ALLOWED,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": asked,
        },
    )
    assert answer.status_code == 204
    assert answer.headers["access-control-allow-origin"] == ALLOWED
    assert answer.headers["access-control-allow-headers"] == asked
    assert answer.headers["access-control-expose-headers"] == "mcp-session-id"


def test_allowed_origin_reads_the_answer(rpc):
    answer = rpc("tools/list", Origin=ALLOWED)
    assert answer.status_code == 200
    assert answer.headers["access-control-allow-origin"] == ALLOWED


@pytest.mark.parametrize("origin", ["https://evil.example", "null", "https://shop.example.evil.example"])
def test_other_origins_get_403(client, rpc, origin):
    assert rpc("tools/list", Origin=origin).status_code == 403
    assert client.options("/api/mcp", headers={"Origin": origin}).status_code == 403


def test_own_origin_needs_no_allow_list(rpc):
    assert rpc("tools/list", Origin="http://localhost:8000").status_code == 200


def test_get_is_405(client):
    answer = client.get("/api/mcp")
    assert answer.status_code == 405
    assert "POST" in answer.headers["allow"]
