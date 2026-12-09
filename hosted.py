import re
from secrets import token_urlsafe

from fastapi import Request


COOKIE_NAME = "__Host-chemlab-workspace"
SESSION_TOKEN = re.compile(r"[A-Za-z0-9_-]{43}")


async def isolate_visitor(request: Request, call_next):
    path = request.url.path
    response_is_api = path.startswith("/api/")
    if path == "/api/health" or path.startswith("/assets/") or path in {"/favicon.svg", "/hero-molecule.webp"}:
        return await call_next(request)

    cookie = request.cookies.get(COOKIE_NAME, "")
    new_visitor = SESSION_TOKEN.fullmatch(cookie) is None
    request.state.workspace_owner = token_urlsafe(32) if new_visitor else cookie
    response = await call_next(request)
    if response_is_api or response.headers.get("content-type", "").startswith("text/html"):
        response.headers["Cache-Control"] = "private, no-store"
        if new_visitor:
            response.set_cookie(COOKIE_NAME, request.state.workspace_owner, max_age=31_536_000,
                                path="/", secure=True, httponly=True, samesite="lax")
    return response
