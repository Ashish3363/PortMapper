from pydantic import BaseModel

from app.schemas.common import Group, Project, Role
from app.schemas.history import StoppedEntry


class PortEntry(BaseModel):
    port: int
    protocol: str
    name: str
    group: Group
    pid: int | None = None
    started: str | None = None
    framework: str | None = None
    folder: str | None = None
    command: str | None = None
    container_id: str | None = None
    project: Project | None = None
    role: Role | None = None
    can_stop: bool = False
    is_backend: bool = False  # the PortMapper server answering this request


class PortList(BaseModel):
    ports: list[PortEntry]
    notices: list[str]
    history: list[StoppedEntry] = []
