"""Serve the built frontend and API together on a public HTTPS host."""

import os
from pathlib import Path

import uvicorn
from fastapi import HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .main import app
from .hosted import isolate_visitor

FRONTEND = Path(__file__).resolve().parents[1] / "dist"
PUBLIC_FILES = {"favicon.svg", "hero-molecule.webp"}

if not os.environ.get("CHEMLAB_DB_PATH"):
    raise RuntimeError("Set CHEMLAB_DB_PATH to a dedicated SQLite file on the hosting volume.")


app.middleware("http")(isolate_visitor)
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
