"""Remembers stopped servers in ~/.portmapper, so they can be started again."""

import json
import threading
from datetime import datetime
from pathlib import Path

from pydantic import TypeAdapter, ValidationError

from app.schemas import Group, HistoryRecord, PortEntry, StoppedEntry

MAX_RECORDS = 50
RECORDS = TypeAdapter(list[HistoryRecord])
lock = threading.Lock()


def data_folder() -> Path:
    folder = Path.home() / ".portmapper"
    folder.mkdir(mode=0o700, exist_ok=True)
    return folder


def load() -> list[HistoryRecord]:
    """Stopped servers, most recent first."""
    try:
        return RECORDS.validate_json((data_folder() / "history.json").read_bytes())
    except (OSError, ValidationError):
        return []  # no history yet, or a damaged file


def find_by_port(port: int) -> HistoryRecord | None:
    """The server most recently stopped on this port."""
    return next((record for record in load() if record.port == port), None)


def save(records: list[HistoryRecord]) -> None:
    file = data_folder() / "history.json"
    temporary = file.with_suffix(".tmp")
    temporary.touch(mode=0o600)
    temporary.write_text(json.dumps(RECORDS.dump_python(records, mode="json"), indent=2), "utf-8")
    temporary.replace(file)


def is_same(a: StoppedEntry | PortEntry, b: StoppedEntry | PortEntry) -> bool:
    """The same server on the same port. Its name alone may change, so the folder counts too."""
    same_folder = a.folder is not None and a.folder == b.folder
    return (a.port, a.protocol) == (b.port, b.protocol) and (same_folder or a.name == b.name)


def is_running_again(record: HistoryRecord, entry: PortEntry) -> bool:
    if is_same(record, entry):
        return True
    if (record.name, record.folder, record.group) != (entry.name, entry.folder, entry.group):
        return False
    # It may have come back on another port. Something that was already running when this
    # one was stopped is a different server, such as a second copy of the same project.
    started_later = entry.started and datetime.fromisoformat(entry.started) > record.stopped_at
    return entry.group == Group.DOCKER or bool(started_later)


def add(record: HistoryRecord) -> None:
    with lock:
        others = [old for old in load() if not is_same(old, record)]
        save([record, *others][:MAX_RECORDS])


def remove(record_id: str) -> None:
    with lock:
        save([record for record in load() if record.id != record_id])


def not_running(running: list[PortEntry]) -> list[HistoryRecord]:
    """Only what is still stopped, whichever way it may have been started again."""
    stopped: list[HistoryRecord] = []
    for record in load():
        if any(is_running_again(record, entry) for entry in running):
            continue
        if not any(is_same(record, newer) for newer in stopped):
            stopped.append(record)
    return stopped
