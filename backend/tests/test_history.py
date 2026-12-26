import sys
from datetime import datetime
from pathlib import Path

import pytest

from app.schemas import Group, HistoryRecord, Launch, PortEntry, PortList
from app.services.control import history
from app.services.control.starter import StartError, find_command, start


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    return tmp_path


def record(port=3000, **changes):
    return HistoryRecord(port=port, protocol="tcp", name="shop", group=Group.PROJECTS, **changes)


def test_newest_first_without_duplicates():
    history.add(record(3000))
    history.add(record(4000))
    latest = record(3000)
    history.add(latest)
    assert [r.port for r in history.load()] == [3000, 4000]
    assert history.load()[0].id == latest.id


def test_remove():
    history.add(record())
    history.remove(history.load()[0].id)
    assert history.load() == []


def test_damaged_file_is_ignored(home):
    history.data_folder().joinpath("history.json").write_text("not json")
    assert history.load() == []


def test_launch_details_are_not_sent_to_the_browser():
    launch = Launch(command=["secret"], variables={"PATH": "secret"})
    page = PortList(ports=[], notices=[], history=[record(launch=launch)])
    assert "secret" not in page.model_dump_json()


def test_find_command(tmp_path):
    folder = str(tmp_path)
    assert find_command([sys.executable, "-m", "x", "", ""], folder, None)[1:] == ["-m", "x"]
    assert find_command(["next-server (v16.0.0)", ""], folder, None) is None
    assert find_command(["no-such-program"], folder, None) is None


def test_failed_start_shows_the_reason(tmp_path):
    code = "import sys; sys.exit('database missing')"
    launch = Launch(command=[sys.executable, "-c", code], folder=str(tmp_path), is_server=True)
    history.add(record(59999, launch=launch, can_start=True))
    with pytest.raises(StartError, match="database missing"):
        start(history.load()[0].id)


STOPPED_AT = datetime(2026, 1, 1, 12, 0)
BEFORE, AFTER = "2026-01-01T11:00:00", "2026-01-01T13:00:00"


@pytest.mark.parametrize(
    "running, still_stopped",
    [
        ({"port": 3000}, False),
        ({"port": 3000, "name": "renamed"}, False),
        ({"port": 3001, "started": AFTER}, False),  # came back on another port
        ({"port": 3001, "started": BEFORE}, True),  # a second copy that was already running
        ({"port": 3000, "name": "blog", "folder": "/x/blog"}, True),  # another project took the port
    ],
)
def test_only_stopped_servers_are_shown(running, still_stopped):
    history.add(record(3000, folder="/x/shop", stopped_at=STOPPED_AT))
    details = {"protocol": "tcp", "name": "shop", "group": Group.PROJECTS, "folder": "/x/shop"}
    entry = PortEntry(**(details | running))
    assert bool(history.not_running([entry])) is still_stopped


def test_same_server_saved_under_two_names_is_shown_once():
    history.save([record(folder="/x"), record(folder="/x").model_copy(update={"name": "old name"})])
    assert [r.name for r in history.not_running([])] == ["shop"]
