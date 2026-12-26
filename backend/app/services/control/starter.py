"""Saves how a server was started, and starts it again."""

import os
import shlex
import shutil
import subprocess
import threading
import time
from pathlib import Path

import psutil

from app.schemas import Group, HistoryRecord, Launch, PortEntry, StartResult
from app.services.control import history
from app.services.integrations.launchd import start_command
from app.services.scanning.scanner import scan
from app.services.scanning.system import get_sockets, read

WAIT_SECONDS = 20
lock = threading.Lock()

# Only these are saved. The full environment often contains passwords and API keys.
PYTHON_VARIABLES = ("VIRTUAL_ENV", "__PYVENV_LAUNCHER__", "PYTHONPATH")
SAVED_VARIABLES = (
    "PATH", "PORT", "HOST", "NODE_ENV", "FLASK_APP", "DJANGO_SETTINGS_MODULE", *PYTHON_VARIABLES,
)


class StartError(Exception):
    """The server could not be started."""


def get_launch(entry: PortEntry, service: str | None) -> Launch | None:
    """How to start this again, or None if that is not possible. Call before stopping it."""
    if entry.container_id:
        return Launch(command=["docker", "start", entry.container_id])
    if service:
        command = start_command(service)
        return Launch(command=command) if command else None
    if entry.group == Group.APPS:
        return None

    # Some servers rename themselves, such as "next-server (v16)", which cannot be run.
    # Their parent process still has the real command.
    process = read(lambda: psutil.Process(entry.pid))
    while process:
        folder = read(process.cwd)
        variables = read(process.environ) or {}
        command = find_command(read(process.cmdline) or [], folder, variables.get("PATH"))
        if folder and command:
            saved = {name: variables[name] for name in SAVED_VARIABLES if name in variables}
            return Launch(command=command, folder=folder, variables=saved, is_server=True)
        parent = read(process.parent)
        process = parent if parent and read(parent.cwd) == folder else None
    return None


def find_command(words: list[str], folder: str | None, path: str | None) -> list[str] | None:
    words = list(words)
    while words and not words[-1]:
        words.pop()  # renamed processes leave empty words behind
    if len(words) == 1 and " " in words[0] and not Path(words[0]).exists():
        try:
            words = shlex.split(words[0])  # npm renames itself to "npm run dev"
        except ValueError:
            return None
    if not words or not folder or any(word.startswith("(") for word in words[1:2]):
        return None
    if words[0].startswith("."):
        words[0] = str(Path(folder) / words[0])
    program = shutil.which(words[0], path=path)
    return [program, *words[1:]] if program else None


def start(record_id: str) -> StartResult:
    with lock:  # a double click must not start it twice
        record = next((r for r in history.load() if r.id == record_id), None)
        if record is None:
            raise StartError("That is no longer in the history.")
        if record.launch is None:
            raise StartError(f"{record.name} cannot be started from here.")
        for entry in scan().ports:
            if (entry.port, entry.protocol) == (record.port, record.protocol):
                raise StartError(f"Port {record.port} is already used by {entry.name}.")
        return start_server(record) if record.launch.is_server else run_command(record)


def run_command(record: HistoryRecord) -> StartResult:
    """For Docker and background services, which run on their own once started."""
    try:
        result = subprocess.run(
            record.launch.command,
            capture_output=True, encoding="utf-8", errors="replace", timeout=60,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise StartError(f"Could not start {record.name}: {error}")
    if result.returncode != 0:
        raise StartError(f"Could not start {record.name}: {result.stderr.strip()}")
    return wait_for_port(record)


def start_server(record: HistoryRecord) -> StartResult:
    launch = record.launch
    environment = {k: v for k, v in os.environ.items() if k not in PYTHON_VARIABLES}
    log = history.data_folder() / f"{record.port}.log"
    # Keep it running after PortMapper itself is closed.
    detach = (
        {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW}
        if psutil.WINDOWS
        else {"start_new_session": True}
    )
    try:
        with log.open("wb") as output:
            process = subprocess.Popen(
                launch.command,
                cwd=launch.folder,
                env=environment | launch.variables,
                stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT,
                **detach,
            )
    except OSError as error:
        raise StartError(f"Could not start {record.name}: {error}")
    return wait_for_port(record, process, log)


def wait_for_port(
    record: HistoryRecord, process: subprocess.Popen | None = None, log: Path | None = None
) -> StartResult:
    deadline = time.monotonic() + WAIT_SECONDS
    while time.monotonic() < deadline:
        if any((s.protocol, s.port) == (record.protocol, record.port) for s in get_sockets()):
            return StartResult(started=True, message=f"Started {record.name} on port {record.port}.")
        if process and process.poll() is not None:
            lines = log.read_text("utf-8", errors="replace").strip().splitlines()
            reason = lines[-1][:300] if lines else "no output"
            raise StartError(f"{record.name} closed right after starting: {reason} (full log: {log})")
        time.sleep(0.2)
    message = f"Started {record.name}, but it has not opened port {record.port} yet."
    return StartResult(started=False, message=f"{message} Log: {log}" if log else message)
