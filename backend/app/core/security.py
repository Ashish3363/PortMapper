"""Stops other websites from using this API to stop processes."""

import secrets

from fastapi import Header, HTTPException

TOKEN = secrets.token_urlsafe(32)  # new on every start


def require_dashboard(
    host: str = Header(),
    origin: str = Header(default=""),
    x_portmapper_token: str = Header(default=""),
) -> None:
    same_origin = origin == f"http://{host}"
    if not same_origin or not secrets.compare_digest(x_portmapper_token.encode(), TOKEN.encode()):
        raise HTTPException(status_code=403, detail="Not allowed. Reload the page and try again.")
