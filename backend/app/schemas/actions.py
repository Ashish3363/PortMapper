"""Requests and results for stopping and starting."""

from pydantic import BaseModel


class Session(BaseModel):
    token: str


class StopRequest(BaseModel):
    port: int
    protocol: str
    pid: int | None = None
    started: str | None = None
    container_id: str | None = None
    force: bool = False


class StopResult(BaseModel):
    stopped: bool
    message: str
    can_force: bool = False


class StartResult(BaseModel):
    started: bool
    message: str
