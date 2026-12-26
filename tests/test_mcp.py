import json

from app import mcp_server
from app.ratelimit import RateLimiter


def test_lists_tools_with_hints(rpc):
    tools = {t["name"]: t for t in rpc("tools/list").json()["result"]["tools"]}
    assert set(tools) == {"search_docs", "read_page", "list_plans", "request_demo"}
    hints = {name: t["annotations"]["readOnlyHint"] for name, t in tools.items()}
    assert hints == {"search_docs": True, "read_page": True, "list_plans": True, "request_demo": False}


def test_search_returns_typed_list(tool):
    result = tool("search_docs", query="slack", limit=2)
    found = result["structuredContent"]["result"]
    assert found[0]["path"] == "/docs/integrations"
    assert set(found[0]) == {"path", "title", "heading", "text"}


def test_empty_search_is_not_an_error(tool):
    result = tool("search_docs", query="zeppelin")
    assert not result.get("isError")
    assert result["structuredContent"] == {"result": []}


def test_refuses_oversized_arguments(tool):
    assert tool("search_docs", query="x" * 101)["isError"]
    assert tool("search_docs", query="slack", limit=9)["isError"]


def test_read_page_parts(tool, monkeypatch):
    monkeypatch.setitem(mcp_server.docs.pages, "/docs/long", {"title": "Long", "text": "a" * 6000 + "b" * 10})
    first = tool("read_page", path="/docs/long")["structuredContent"]
    assert (len(first["text"]), first["next_offset"]) == (6000, 6000)
    rest = tool("read_page", path="/docs/long", offset=6000)["structuredContent"]
    assert (rest["text"], rest["next_offset"]) == ("b" * 10, None)


def test_read_page_refuses_unknown_paths(tool):
    result = tool("read_page", path="../../.env")
    assert result["isError"]
    assert "No page has this path" in result["content"][0]["text"]


def test_plans(tool):
    prices = {p["name"]: p["usd_per_agent_month"] for p in tool("list_plans")["structuredContent"]["result"]}
    assert prices == {"Starter": 0, "Team": 19, "Business": 49}


def test_rate_limit():
    limiter = RateLimiter(limit=2, window=60)
    assert [limiter.retry_after("a"), limiter.retry_after("a")] == [None, None]
    assert limiter.retry_after("a") > 0
    assert limiter.retry_after("b") is None


def test_pages_and_discovery(client):
    home = client.get("/").text
    assert 'data-site-key="tpk_test"' in home and 'mcp="/api/mcp"' in home and "effect: 'ask'" in home
    for path in mcp_server.docs.pages:
        assert client.get(path).status_code == 200
    assert client.get("/docs/nope").status_code == 404
    card = client.get("/mcp/server-card").json()
    assert card["remotes"][0]["url"] == "http://localhost:8000/api/mcp"
    assert client.get("/.well-known/ai-catalog.json").json()["entries"][0]["url"] == "/mcp/server-card"
    assert client.get("/.well-known/tensorpass-site.txt").text == "tensorpass-key=tpk_test\n"


def test_links_between_pages_work():
    pages = mcp_server.docs.pages
    linked = {part.split(")")[0] for page in pages.values() for part in page["text"].split("](")[1:]}
    assert linked and linked <= set(pages)


def test_calls_file_names_real_tools(rpc):
    names = {t["name"] for t in rpc("tools/list").json()["result"]["tools"]}
    with open("calls.json", encoding="utf-8") as file:
        assert {call["tool"] for call in json.load(file)} == names
