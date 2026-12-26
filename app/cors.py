"""Stands in front of /api/mcp: origin check, preflight, POST only, rate limit.

Follows examples/web-components/cors.mjs of the AI Connect repo.
"""

from urllib.parse import urlsplit

from starlette.datastructures import Headers, MutableHeaders
from starlette.responses import PlainTextResponse, Response

from app.ratelimit import RateLimiter


class McpGate:
    def __init__(self, app, path: str, allowed_origin: str = "", limiter: RateLimiter | None = None):
        self.app, self.path = app, path
        self.allowed = [item.strip() for item in allowed_origin.split(",") if item.strip()]
        self.limiter = limiter or RateLimiter()

    def _own_origin(self, headers: Headers, origin: str) -> bool:
        return headers.get("sec-fetch-site") == "same-origin" or urlsplit(origin).netloc == headers.get("host")

    def _cors_headers(self, headers: Headers, origin: str | None) -> dict[str, str]:
        if not origin or not ("*" in self.allowed or origin in self.allowed):
            return {}
        found = {
            "Access-Control-Allow-Origin": "*" if "*" in self.allowed else origin,
            "Access-Control-Allow-Methods": "POST",
            "Access-Control-Max-Age": "600",
            "Access-Control-Expose-Headers": "mcp-session-id",
        }
        if "*" not in self.allowed:
            found["Vary"] = "Origin"
        # Allowed as named: the client sends mcp-method, mcp-name and Mcp-Param headers, so a fixed list breaks.
        if requested := headers.get("access-control-request-headers"):
            found["Access-Control-Allow-Headers"] = requested
        return found

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["path"] != self.path:
            return await self.app(scope, receive, send)

        headers = Headers(scope=scope)
        origin = headers.get("origin")
        cors = self._cors_headers(headers, origin)
        if origin and not cors and not self._own_origin(headers, origin):
            return await Response(status_code=403)(scope, receive, send)
        if scope["method"] == "OPTIONS":
            return await Response(status_code=204, headers=cors)(scope, receive, send)
        if scope["method"] != "POST":
            return await Response(status_code=405, headers={"Allow": "POST, OPTIONS", **cors})(scope, receive, send)

        wait = self.limiter.retry_after(scope["client"][0] if scope.get("client") else "unknown")
        if wait is not None:
            answer = PlainTextResponse("Too many requests", 429, {"Retry-After": str(wait), **cors})
            return await answer(scope, receive, send)

        async def send_with_cors(message):
            if message["type"] == "http.response.start":
                MutableHeaders(scope=message).update(cors)
            await send(message)

        await self.app(scope, receive, send_with_cors)
