"""Serve the built frontend and API together on a public HTTPS host."""

import os
import re
from pathlib import Path
from secrets import token_urlsafe

import uvicorn
from fastapi import HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .main import app

FRONTEND = Path(__file__).resolve().parents[1] / "dist"
COOKIE_NAME = "__Host-chemlab-workspace"
SESSION_TOKEN = re.compile(r"[A-Za-z0-9_-]{43}")
PUBLIC_FILES = {"favicon.svg", "hero-molecule.webp"}

if not os.environ.get("CHEMLAB_DB_PATH"):
    raise RuntimeError("Set CHEMLAB_DB_PATH to a dedicated SQLite file on the hosting volume.")


@app.middleware("http")
async def isolate_visitor(request: Request, call_next):
    path = request.url.path
    if path == "/api/health" or path[1:] in PUBLIC_FILES or path.startswith("/assets/"):
        return await call_next(request)

    cookie = request.cookies.get(COOKIE_NAME, "")
    new_visitor = SESSION_TOKEN.fullmatch(cookie) is None
    request.state.workspace_owner = token_urlsafe(32) if new_visitor else cookie
    response = await call_next(request)
    if path.startswith("/api/") or response.headers.get("content-type", "").startswith("text/html"):
        response.headers["Cache-Control"] = "private, no-store"
        if new_visitor:
            response.set_cookie(COOKIE_NAME, request.state.workspace_owner, max_age=31_536_000,
                                path="/", secure=True, httponly=True, samesite="lax")
    return response


app.mount("/assets", StaticFiles(directory=FRONTEND / "assets"), name="assets")


@app.api_route("/{path:path}", methods=["GET", "HEAD"], include_in_schema=False)
def show_frontend(path: str):
    if path in PUBLIC_FILES:
        return FileResponse(FRONTEND / path)
    if path.partition("/")[0] == "api" or Path(path).suffix:
        raise HTTPException(404, "Resource not found.")
    return FileResponse(FRONTEND / "index.html")


def serve():
    # Mounted volumes may start root-owned. Give the app user write access and drop root before serving HTTP.
    container_uid = os.getenv("CHEMLAB_CONTAINER_UID")
    if container_uid and os.name == "posix" and os.geteuid() == 0:
        uid = int(container_uid)
        volume = Path("/data")
        volume.mkdir(exist_ok=True)
        os.chown(volume, uid, uid)
        os.setgroups([])
        os.setgid(uid)
        os.setuid(uid)
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "8080")))


if __name__ == "__main__":
    serve()
