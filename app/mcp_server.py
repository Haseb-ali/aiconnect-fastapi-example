"""The help center's MCP tools. In version 2 of the SDK, FastMCP is named MCPServer."""

from typing import Annotated, Any, Literal

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp_types import ToolAnnotations
from pydantic import Field

from app.leads import LeadError, save_lead
from app.search import load_index

docs = load_index()

PLANS = [
    {"name": "Starter", "usd_per_agent_month": 0, "agents": "up to 2", "includes": "Email inbox, help center"},
    {
        "name": "Team",
        "usd_per_agent_month": 19,
        "agents": "up to 25",
        "includes": "Everything in Starter, live chat, integrations, automations, reports",
    },
    {
        "name": "Business",
        "usd_per_agent_month": 49,
        "agents": "unlimited",
        "includes": "Everything in Team, SSO, audit log, API at 600 requests a minute, priority support",
    },
]

READ_ONLY = ToolAnnotations(read_only_hint=True)

mcp = MCPServer("acme-desk", title="Acme Desk Help Center", version="0.1.0")


@mcp.tool(annotations=READ_ONLY)
def search_docs(
    query: Annotated[str, Field(min_length=1, max_length=100, description="A few keywords, not a sentence")],
    limit: Annotated[int, Field(ge=1, le=8, description="How many passages to return")] = 5,
) -> list[dict[str, Any]]:
    """Search the Acme Desk help center. Returns passages with the path, title and heading of their page.
    An empty list means no passage matched: search again with other words before you say nothing was found."""
    return docs.search(query, limit)


@mcp.tool(annotations=READ_ONLY)
def read_page(
    path: Annotated[str, Field(max_length=100, description="A path from search_docs, such as /docs/billing")],
    offset: Annotated[int, Field(ge=0, le=1_000_000, description="next_offset of the previous part, or 0")] = 0,
) -> dict[str, Any]:
    """Read one help center page, 6,000 characters at a time. Use it when a passage is not enough.
    When next_offset is a number, call again with it as offset to read the rest."""
    page = docs.read(path, offset)
    if page is None:
        raise ToolError("No page has this path. Use a path that search_docs returned.")
    return page


@mcp.tool(annotations=READ_ONLY)
def list_plans() -> list[dict[str, Any]]:
    """List the three Acme Desk plans with their monthly price per agent in US dollars and what each includes."""
    return PLANS


@mcp.tool(annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=True))
def request_demo(
    name: Annotated[str, Field(max_length=100, description="The visitor's full name")],
    email: Annotated[str, Field(max_length=200, description="The visitor's email address")],
    company: Annotated[str, Field(max_length=100, description="The visitor's company")],
    day: Annotated[str, Field(max_length=10, description="A weekday in the next 60 days, YYYY-MM-DD")],
    time: Annotated[Literal["10:00", "14:00", "16:00"], Field(description="Start time in UTC")],
) -> dict[str, Any]:
    """Request a demo call of Acme Desk for the visitor and return its reference. Ask the visitor for every
    value first and never invent one."""
    try:
        return save_lead(name, email, company, day, time)
    except LeadError as error:
        raise ToolError(str(error)) from error
