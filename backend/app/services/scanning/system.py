"""Reads ports and processes with psutil, on macOS, Windows and Linux."""

import socket
from datetime import datetime
from typing import NamedTuple

import psutil


class Socket(NamedTuple):
    protocol: str
    port: int
    pid: int | None


class Process(NamedTuple):
    path: str
    args: str
    started: str
    folder: str | None
    parent: int | None = None


def read_connections() -> list[tuple[int | None, object]]:
    """Every connection as (pid, connection)."""
    if not psutil.MACOS:
        return [(c.pid, c) for c in psutil.net_connections("inet")]

    # macOS needs sudo to list everything at once, so ask each process instead.
    connections = []
    for process in psutil.process_iter():
        try:
            connections += [(process.pid, c) for c in process.net_connections("inet")]
        except psutil.Error:
            continue  # another user's process, or it has just exited
    return connections


def get_sockets() -> set[Socket]:
    """Listening TCP ports and open UDP ports, without outgoing connections."""
    sockets = set()
    for pid, connection in read_connections():
        if not connection.laddr or not connection.laddr.port:
            continue
        if connection.type == socket.SOCK_STREAM:
            if connection.status == psutil.CONN_LISTEN:
                sockets.add(Socket("tcp", connection.laddr.port, pid))
        elif not connection.raddr:
            sockets.add(Socket("udp", connection.laddr.port, pid))
    return sockets


def read(method):
    """Call a psutil method, returning None for details we may not see."""
    try:
        return method()
    except (psutil.Error, OSError):
        return None


def get_process(pid: int) -> Process | None:
    try:
        process = psutil.Process(pid)
        with process.oneshot():
            started = datetime.fromtimestamp(process.create_time())
            return Process(
                path=read(process.exe) or process.name(),
                args=" ".join(read(process.cmdline) or []).strip(),
                started=started.isoformat(timespec="seconds"),
                folder=read(process.cwd),
                parent=read(process.ppid),
            )
    except psutil.Error:
        return None


def find_free_port(first: int, attempts: int = 50) -> int | None:
    """The first free port, starting from the given one."""
    for port in range(first, first + attempts):
        with socket.socket() as test:
            if not psutil.WINDOWS:  # on Windows this would allow a port already in use
                test.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                test.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    return None
