from datetime import datetime
from uuid import uuid4

from pydantic import BaseModel, Field

from app.schemas.common import Group


class StoppedEntry(BaseModel):
    """A server stopped with PortMapper, as shown in the history."""

    id: str = Field(default_factory=lambda: uuid4().hex)
    port: int
    protocol: str
    name: str
    group: Group
    framework: str | None = None
    folder: str | None = None
    stopped_at: datetime = Field(default_factory=datetime.now)
    can_start: bool = False


class Launch(BaseModel):
    """What to run to start a server again."""

    command: list[str]
    folder: str | None = None
    variables: dict[str, str] = {}
    is_server: bool = False  # the command keeps running, instead of starting something and exiting


class HistoryRecord(StoppedEntry):
    """What is saved on disk. The launch details are never sent to the browser."""

    launch: Launch | None = None
