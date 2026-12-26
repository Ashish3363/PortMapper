"""Stops the process or container that is using a port."""

import threading
import time

import psutil

from app.schemas import HistoryRecord, PortEntry, StopRequest, StopResult
from app.services.control import history
from app.services.control.starter import get_launch
from app.services.integrations.docker import stop_container
from app.services.integrations.launchd import find_service, restart_hint, stop_service
from app.services.scanning.scanner import scan
from app.services.scanning.system import get_sockets

WAIT_SECONDS = 5


class StopError(Exception):
    """The request was refused or could not be carried out."""


def find_entry(request: StopRequest) -> PortEntry:
    """Find the exact same process again, in case its PID has been reused since."""
    for entry in scan().ports:
        if (
            entry.port == request.port
            and entry.protocol == request.protocol
            and entry.pid == request.pid
            and entry.started == request.started
            and entry.container_id == request.container_id
        ):
            return entry
    raise StopError("That process is no longer using this port. Refresh and try again.")


def pids_on_port(protocol: str, port: int) -> set[int | None]:
    return {s.pid for s in get_sockets() if s.protocol == protocol and s.port == port}


def stop(request: StopRequest) -> StopResult:
    entry = find_entry(request)
    if entry.can_stop and not entry.is_backend:
        service = find_service(entry.pid) if entry.pid else None
        launch = get_launch(entry, service)  # must be read while it is still running
        result = stop_entry(entry, service, request.force)
        if result.stopped:
            details = entry.model_dump(include=set(HistoryRecord.model_fields))
            history.add(HistoryRecord(**details, can_start=launch is not None, launch=launch))
        return result
    return stop_entry(entry, None, request.force)


def stop_entry(entry: PortEntry, service: str | None, force: bool) -> StopResult:
    if not entry.can_stop:
        raise StopError(f"{entry.name} is part of the operating system, so it is protected.")

    if entry.container_id:
        if error := stop_container(entry.container_id):
            raise StopError(error)
        return StopResult(stopped=True, message=f"Stopped container {entry.name}.")

    if entry.is_backend:
        # Reply first: this server cannot answer once it has stopped itself.
        threading.Timer(0.5, psutil.Process(entry.pid).terminate).start()
        return StopResult(
            stopped=True, message="PortMapper's backend is stopping. Start it again to use this page."
        )

    try:
        process = psutil.Process(entry.pid)
        if service:
            stop_service(service)
        if force:
            process.kill()
        elif service:
            pass  # macOS is already closing it
        else:
            process.terminate()  # asks politely, except on Windows, where it is the same as kill
    except psutil.NoSuchProcess:
        pass  # it exited on its own just now
    except psutil.AccessDenied:
        raise StopError(f"{entry.name} belongs to another user, so it cannot be stopped.")

    deadline = time.monotonic() + WAIT_SECONDS
    while entry.pid in pids_on_port(entry.protocol, entry.port):
        if time.monotonic() > deadline:
            return StopResult(
                stopped=False,
                message=f"{entry.name} is still running on port {entry.port}.",
                can_force=not force and not psutil.WINDOWS,
            )
        time.sleep(0.2)

    time.sleep(1)  # give tools like nodemon or launchd time to restart it
    if others := pids_on_port(entry.protocol, entry.port):
        pid_list = ", ".join(sorted(str(pid or "unknown") for pid in others))
        return StopResult(
            stopped=False,
            message=(
                f"Stopped {entry.name}, but port {entry.port} is still used by PID {pid_list}. "
                "Something may be restarting it."
            ),
        )
    message = f"Stopped {entry.name}. Port {entry.port} is free."
    if service:
        message += restart_hint(service)
    return StopResult(stopped=True, message=message)
