import mimetypes
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.routers import ports

FRONTEND = Path(__file__).resolve().parents[2] / "frontend" / "dist"

# Windows can have the wrong type for .js registered, which stops the page from loading.
mimetypes.add_type("text/javascript", ".js")

app = FastAPI(title="PortMapper")
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])

# API routes: see app/routers/ports.py, or /docs while the backend is running.
app.include_router(ports.router)


@app.middleware("http")
async def always_check_for_updates(request: Request, call_next):
    """Without this, browsers may keep showing an old dashboard after an update."""
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-cache"
    return response


# The dashboard page itself, once it has been built with "npm run build".
if FRONTEND.exists():
    app.mount("/", StaticFiles(directory=FRONTEND, html=True), name="frontend")
