"""The MCP Server Card and AI Catalog, so an app that opens the page finds /api/mcp."""

MCP_PATH = "/api/mcp"
SERVER_CARD_PATH = "/mcp/server-card"
SERVER_CARD_TYPE = "application/mcp-server-card+json"
AI_CATALOG_TYPE = "application/ai-catalog+json"


def server_card(origin: str) -> dict:
    return {
        "$schema": "https://static.modelcontextprotocol.io/schemas/v1/server-card.schema.json",
        "name": "acme-desk",
        "title": "Acme Desk Help Center",
        "version": "0.1.0",
        "description": "Search the Acme Desk help center, list its plans and request a demo call.",
        "remotes": [{"type": "streamable-http", "url": f"{origin.rstrip('/')}{MCP_PATH}"}],
    }


def ai_catalog() -> dict:
    return {
        "specVersion": "1.0",
        "entries": [
            {"identifier": "urn:air:acme-desk:mcp:help-center", "type": SERVER_CARD_TYPE, "url": SERVER_CARD_PATH}
        ],
    }
