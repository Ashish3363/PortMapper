"""Starts a real server, then finds and stops it. Runs the same way on every OS."""

import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest

from app.schemas import Group, StopRequest
from app.services.control import history
from app.services.control.starter import StartError, start
from app.services.control.stopper import stop
from app.services.scanning.scanner import scan

# Not "python -m http.server": it looks up the computer's name before it opens the port,
# which can take very long on GitHub's macOS machines.
SERVER = """
import socketserver, sys
address = ("127.0.0.1", int(sys.argv[1]))
socketserver.TCPServer(address, socketserver.BaseRequestHandler).serve_forever()
"""


def find(port):
    return next((e for e in scan().ports if e.port == port and e.protocol == "tcp"), None)


@pytest.fixture
def server(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    project = tmp_path / "shop"
    project.mkdir()
    (project / "package.json").write_text('{"name": "my-shop"}')
    (project / "server.py").write_text(SERVER)
    with socket.socket() as free:
        free.bind(("127.0.0.1", 0))
        port = free.getsockname()[1]
    process = subprocess.Popen([sys.executable, "server.py", str(port)], cwd=project)
    yield port
    process.kill()
    process.wait()


def test_find_stop_and_start_a_project(server):
    deadline = time.monotonic() + 15
    while not (entry := find(server)) and time.monotonic() < deadline:
        time.sleep(0.2)

    assert entry is not None
    assert (entry.name, entry.group, entry.framework) == ("my-shop", Group.PROJECTS, "Python")

    result = stop(StopRequest(**entry.model_dump()))
    assert result.stopped, result.message
    assert find(server) is None

    (record,) = history.not_running(scan().ports)
    assert (record.name, record.can_start) == ("my-shop", True)

    assert start(record.id).started
    entry = find(server)
    assert entry.name == "my-shop"
    assert history.not_running(scan().ports) == []
    with pytest.raises(StartError, match="already used by my-shop"):
        start(record.id)

    assert stop(StopRequest(**entry.model_dump())).stopped
