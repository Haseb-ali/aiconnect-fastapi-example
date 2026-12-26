# AI Connect + FastAPI example

A FastAPI site whose chat runs on each visitor's own AI through [AI Connect](https://github.com/tensorpass/aiconnect), with a Python MCP server.

Acme Desk is a fictional help desk product. The chat searches its 12 help pages, answers with links, and requests a demo call after the visitor approves a card. The site pays nothing per answer and never sees a provider key.

## Why Python

The examples in the AI Connect repo are JavaScript. Python MCP servers behave differently in a few places, listed in [Notes for Python servers](#notes-for-python-servers).

## Run it

You need [uv](https://docs.astral.sh/uv/) and Python 3.12 or later.

```bash
uv sync
cp .env.example .env     # then set TENSORPASS_SITE_KEY
uv run uvicorn app.main:app --port 8000
```

Open http://localhost:8000. Create the public site key with `npx @tensorpass/aiconnect site-key <domain>`. The page also works without a key if you have AI Wallet, but there are no free answers.

After you change a page in `content/`, run `uv run python scripts/build_index.py` and restart.

## Tools

| Tool | Kind | What it does |
|---|---|---|
| `search_docs` | read only | BM25 search over passages, up to 8 |
| `read_page` | read only | One page, 6,000 characters at a time |
| `list_plans` | read only | The three plans and their prices |
| `request_demo` | write, `ask` rule | Validates the request, saves it in SQLite, returns a reference |

`templates/base.html` sets the approval rule on the element's `approval` property, since the `approval` attribute takes a mode only. The approval card is a check in the visitor's browser. Anyone can call `/api/mcp` directly, so the server validates every value and limits each IP to 60 requests a minute.

See the saved requests:

```bash
uv run python -c "import sqlite3; print(*sqlite3.connect('data/leads.db').execute('select * from leads'), sep='\n')"
```

## Checks

```bash
uv run pytest
uv run ruff check .
```

With the server running, and `<skills>` as `integrations/claude-code/skills` in a clone of the AI Connect repo:

```bash
node <skills>/aiconnect-mcp-tools/scripts/mcp-check.mjs --url http://localhost:8000/api/mcp --calls calls.json
```

On 26 December 2026 this gave 0 design findings and 8 of 9 calls as expected. The ninth is an empty `search_docs`, which the script reads as results: see the first note below.

The pen test of the `aiconnect-hardening` skill passed 73 of 73 checks. Run it from a folder where `@tensorpass/aiconnect` is installed:

```bash
node <skills>/aiconnect-hardening/scripts/pentest.mjs --mcp http://localhost:8000/api/mcp
```

## Deploy

```bash
docker build -t aiconnect-fastapi-example .
docker run -p 8000:8000 --env-file .env aiconnect-fastapi-example
```

- Set `TENSORPASS_SITE_KEY` and `PUBLIC_URL` on the host. `/.well-known/tensorpass-site.txt` then states the key, so Explore can list the site.
- The image trusts `X-Forwarded-For`, so run it behind the host's proxy. The rate limit is only as good as that header.
- SQLite lives in the container. Mount a volume and point `LEADS_DB` at it to keep requests across deploys.
- To call the tools from a site on another origin, such as Webflow or Wix, set `ALLOWED_ORIGIN=https://mysite.example`. Other origins get 403.

## Notes for Python servers

Seen with `mcp` 2.4.1 and `@tensorpass/aiconnect` 0.1.27:

- **An empty typed list is not read as empty by `mcp-check`.** A tool that returns `list[dict]` sends `{"result": []}` as `structuredContent`, which the script counts as results. This is [#1523](https://github.com/tensorpass/aiconnect/issues/1523).
- **A typed list reaches the model twice.** The Python SDK sends the list in `content` and again in `structuredContent`, and 0.1.27 passes on both. The code on the repo's main branch of 25 December already collapses the two.
- **`FastMCP` is `MCPServer` in version 2 of the SDK**, in `mcp.server.mcpserver`.
- **A bare `-> dict` return gives no `structuredContent`.** Write `-> dict[str, Any]`.
- **The session manager needs the site's lifespan.** FastAPI does not run a mounted app's lifespan, so `app/main.py` runs `mcp.session_manager.run()` itself.
- **The SDK accepts only localhost hosts by default.** `app/main.py` turns that check off, and `app/cors.py` checks the origin.

## License

Apache-2.0
