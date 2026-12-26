"""The site: help pages, the MCP server at /api/mcp and the discovery documents."""

import os
from contextlib import asynccontextmanager

import markdown
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse
from fastapi.templating import Jinja2Templates
from mcp.server.transport_security import TransportSecuritySettings

from app.cors import McpGate
from app.discovery import AI_CATALOG_TYPE, MCP_PATH, SERVER_CARD_PATH, SERVER_CARD_TYPE, ai_catalog, server_card
from app.leads import today
from app.mcp_server import docs, mcp
from app.ratelimit import RateLimiter
from app.search import ROOT

load_dotenv()

SITE_KEY = os.environ.get("TENSORPASS_SITE_KEY", "").strip()

templates = Jinja2Templates(ROOT / "templates")

# Stateless and JSON only: each POST stands alone. McpGate checks the origin, and the SDK's own check would refuse
# every host but localhost.
mcp_app = mcp.streamable_http_app(
    streamable_http_path=MCP_PATH,
    stateless_http=True,
    json_response=True,
    transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
)


@asynccontextmanager
async def lifespan(_: FastAPI):
    # A mounted app's own lifespan does not run, so the session manager starts here.
    async with mcp.session_manager.run():
        yield


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.router.routes.extend(mcp_app.routes)
app.add_middleware(
    McpGate,
    path=MCP_PATH,
    allowed_origin=os.environ.get("ALLOWED_ORIGIN", ""),
    limiter=RateLimiter(int(os.environ.get("RATE_LIMIT_PER_MINUTE", "60"))),
)


def render(request: Request, template: str, **context) -> HTMLResponse:
    now = today()
    context |= {"site_key": SITE_KEY, "pages": docs.pages, "today": f"{now:%A} {now.isoformat()}"}
    return templates.TemplateResponse(request, template, context)


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return render(request, "home.html")


@app.get("/docs/{slug}", response_class=HTMLResponse)
def page(request: Request, slug: str):
    found = docs.pages.get(f"/docs/{slug}")
    if found is None:
        raise HTTPException(404, "No such page")
    body = markdown.markdown(found["text"], extensions=["tables", "fenced_code"])
    return render(request, "page.html", title=found["title"], body=body)


@app.get("/healthz")
def healthz():
    return {"ok": True}


@app.get(SERVER_CARD_PATH)
def card(request: Request):
    origin = os.environ.get("PUBLIC_URL") or str(request.base_url)
    return JSONResponse(server_card(origin), media_type=SERVER_CARD_TYPE)


@app.get("/.well-known/ai-catalog.json")
def catalog():
    return JSONResponse(ai_catalog(), media_type=AI_CATALOG_TYPE)


@app.get("/.well-known/tensorpass-site.txt")
def site_proof():
    if not SITE_KEY:
        raise HTTPException(404, "TENSORPASS_SITE_KEY is not set")
    return PlainTextResponse(f"tensorpass-key={SITE_KEY}\n")
