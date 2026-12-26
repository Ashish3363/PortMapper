from pathlib import Path

import pytest

from app.schemas import Group
from app.services.projects.detector import find_framework, find_project
from app.services.scanning.platforms import application_name, is_application
from app.services.scanning.scanner import describe
from app.services.scanning.system import Process, Socket

SOCKET = Socket("tcp", 3000, 999999)
PYTHON = "/opt/homebrew/Frameworks/Python.framework/Resources/Python.app/Contents/MacOS/Python"


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    return tmp_path


def test_project_name_comes_from_package_json(home):
    root = home / "code" / "shop"
    (root / "src").mkdir(parents=True)
    (root / "package.json").write_text('{"name": "my-shop"}')
    assert find_project(str(root / "src")) == ("my-shop", str(root))


def test_generic_name_includes_parent(home):
    root = home / "shop" / "frontend"
    root.mkdir(parents=True)
    (root / "package.json").write_text('{"name": "frontend"}')
    assert find_project(str(root))[0] == "shop/frontend"


def test_broken_package_json_uses_folder_name(home):
    root = home / "shop"
    root.mkdir()
    (root / "package.json").write_text("not json")
    assert find_project(str(root))[0] == "shop"


def test_home_and_system_folders_are_not_projects(home):
    assert find_project(str(home)) is None
    assert find_project(str(home / "Library" / "thing")) is None
    assert find_project("/") is None
    assert find_project("/opt/homebrew/var") is None


@pytest.mark.parametrize(
    "path, args, expected",
    [
        ("node", "node /x/node_modules/.bin/vite --port 3000", "Vite"),
        ("node", "next-server (v16.0.0)", "Next.js"),
        (PYTHON, "Python manage.py runserver", "Django"),
        ("/usr/bin/python3.13", "python3.13 -m http.server", "Python"),
        (r"C:\Program Files\nodejs\node.exe", r"node.exe C:\x\vite\bin\vite.js", "Vite"),
        ("/x/other", "other", None),
    ],
)
def test_framework(path, args, expected):
    assert find_framework(path, args) == expected


@pytest.mark.parametrize(
    "path, group, can_stop",
    [
        ("node", Group.PROJECTS, True),
        (PYTHON, Group.PROJECTS, True),
        ("/opt/homebrew/bin/postgres", Group.SERVICES, True),
        ("/Applications/Visual Studio Code.app/Contents/MacOS/Code", Group.APPS, True),
        ("/System/Applications/Music.app/Contents/MacOS/Music", Group.APPS, True),
        (r"C:\Program Files\Google\Chrome\chrome.exe", Group.APPS, True),
        (r"C:\Windows\System32\svchost.exe", Group.SYSTEM, False),
        ("/usr/lib/systemd/systemd-resolved", Group.SYSTEM, False),
        ("/System/Library/CoreServices/AirPlay Receiver.app/x", Group.SYSTEM, False),
        ("/usr/libexec/rapportd", Group.SYSTEM, False),
    ],
)
def test_group(home, path, group, can_stop):
    folder = home / "shop"
    folder.mkdir()
    entry = describe(SOCKET, Process(path, path, "2026-01-01T00:00:00", str(folder)))
    assert (entry.group, entry.can_stop) == (group, can_stop)


def test_process_that_cannot_be_read_is_still_listed():
    entry = describe(SOCKET, None)
    assert (entry.name, entry.group, entry.can_stop) == ("Unknown", Group.SYSTEM, False)


@pytest.mark.parametrize(
    "path, expected",
    [
        # macOS
        ("/Applications/Xcode.app/x/Python.app/Contents/MacOS/Python", False),
        ("/x/shop/node_modules/electron/dist/Electron.app/Contents/MacOS/Electron", False),
        ("/Applications/Code.app/Contents/Resources/app/node_modules/x/bin/tool", True),
        ("/opt/homebrew/bin/hugo", False),
        # Linux
        ("/usr/bin/node", False),
        ("/usr/lib/jvm/java-21/bin/java", False),
        ("/usr/lib/systemd/systemd-resolved", True),
        ("/opt/google/chrome/chrome", True),
        ("/home/me/.vscode-server/bin/abc/node", True),
        # Windows
        (r"C:\Program Files\nodejs\node.exe", False),
        (r"C:\Users\me\AppData\Local\Programs\Python\Python313\python.exe", False),
        (r"C:\Users\me\AppData\Local\Temp\go-build1\exe\main.exe", False),
        (r"C:\Users\me\AppData\Local\Programs\Microsoft VS Code\Code.exe", True),
        (r"C:\Windows\System32\svchost.exe", True),
        (r"C:\Program Files\JetBrains\IDEA\jbr\bin\java.exe", True),
    ],
)
def test_applications_on_each_os(path, expected):
    assert is_application(path) is expected


def test_application_names():
    assert application_name("/Applications/Google Chrome.app/x/Helper.app/x/Helper") == "Google Chrome"
    assert application_name(r"C:\Windows\System32\svchost.exe") == "svchost"
