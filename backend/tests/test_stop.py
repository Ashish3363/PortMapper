import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.schemas import Group, PortEntry, PortList, StopRequest
from app.core.security import TOKEN
from app.services.control import stopper

HEADERS = {"Origin": "http://localhost:7077", "X-PortMapper-Token": TOKEN}
ENTRY = PortEntry(port=3000, protocol="tcp", pid=999999, started="then", name="x", group=Group.SYSTEM)
client = TestClient(app, base_url="http://localhost:7077")


@pytest.fixture(autouse=True)
def no_kill(monkeypatch):
    def fail(*args):
        raise AssertionError("a process would have been stopped")

    monkeypatch.setattr(stopper.psutil, "Process", fail)
    monkeypatch.setattr(stopper, "scan", lambda: PortList(ports=[ENTRY], notices=[]))


@pytest.mark.parametrize(
    "changes, status",
    [
        ({"X-PortMapper-Token": "wrong"}, 403),
        ({"Origin": "http://evil.example"}, 403),
        ({"Origin": "http://localhost:3000"}, 403),
        ({"Host": "evil.example", "Origin": "http://evil.example"}, 400),
    ],
)
def test_untrusted_requests_are_rejected(changes, status):
    body = {"port": 3000, "protocol": "tcp"}
    assert client.post("/api/stop", json=body, headers=HEADERS | changes).status_code == status


@pytest.mark.parametrize("method, url", [("POST", "/api/history/x/start"), ("DELETE", "/api/history/x")])
def test_history_requests_need_the_token(method, url):
    headers = HEADERS | {"X-PortMapper-Token": "wrong"}
    assert client.request(method, url, headers=headers).status_code == 403


def test_system_process_is_protected():
    response = client.post("/api/stop", json=ENTRY.model_dump(), headers=HEADERS)
    assert response.status_code == 409
    assert "protected" in response.json()["detail"]


def test_reused_pid_is_refused():
    request = StopRequest(port=3000, protocol="tcp", pid=999999, started="later")
    with pytest.raises(stopper.StopError, match="no longer"):
        stopper.stop(request)
