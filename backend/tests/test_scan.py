from app.schemas import Group, PortEntry
from app.services.scanning import scanner
from app.services.scanning.system import Process, Socket


def test_container_replaces_unreadable_docker_proxy(monkeypatch):
    container = PortEntry(port=8080, protocol="tcp", name="web", group=Group.DOCKER)
    monkeypatch.setattr(scanner, "get_containers", lambda: ([container], None))
    monkeypatch.setattr(scanner, "get_sockets", lambda: {Socket("tcp", 8080, None)})
    assert [entry.name for entry in scanner.scan().ports] == ["web"]


def test_worker_is_listed_under_its_parent(monkeypatch):
    processes = {
        1000001: Process("python", "uvicorn --reload", "then", None, parent=1),
        1000002: Process("python", "worker", "then", None, parent=1000001),
    }
    monkeypatch.setattr(scanner, "get_containers", lambda: ([], None))
    monkeypatch.setattr(scanner, "get_sockets", lambda: {Socket("tcp", 8000, p) for p in processes})
    monkeypatch.setattr(scanner, "get_process", processes.get)
    assert [entry.pid for entry in scanner.scan().ports] == [1000001]
