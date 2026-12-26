"""Tells development tools apart from installed apps, by path, on every OS."""

import re

# Tools that run projects. They may be installed next to normal apps.
RUNTIMES = {
    "node": "Node.js", "python": "Python", "pythonw": "Python", "ruby": "Ruby",
    "php": "PHP", "java": "Java", "deno": "Deno", "bun": "Bun", "dotnet": ".NET",
}

# All paths are compared in lower case with forward slashes.
EDITORS = re.compile(r"/\.(vscode|vscode-server|cursor|cursor-server|windsurf)/|/jbr/|/claude/versions/")
MAC_APP = re.compile(r"/([^/]+)\.app/", re.IGNORECASE)
INSTALLED = re.compile(
    r"^/(system|library|sbin|snap|usr/(sbin|lib|lib64|libexec))/"  # macOS and Linux
    r"|^/opt/(?!homebrew/|local/)"  # Linux apps, but not Homebrew or MacPorts tools
    r"|^[a-z]:/(windows|program files|program files \(x86\))/"
    r"|/appdata/(?!local/temp/)"  # "go run" builds into Temp
)
# Parts of the operating system. These are the only processes that cannot be stopped.
SYSTEM = re.compile(
    r"^/(system/(?!applications/)|sbin/|usr/(sbin|libexec|lib/systemd|lib/polkit-1|lib/snapd)/)"
    r"|^[a-z]:/windows/"
)
NOT_PROJECTS = re.compile(
    r"^/(system|library|opt|etc|snap|usr/(?!src/))"
    r"|^[a-z]:/(windows|program files|program files \(x86\)|programdata)/"
)
DOCKER = ("docker", "orbstack", "lima", "wslrelay")


def normalize(path: str) -> str:
    return path.replace("\\", "/").lower()


def executable_name(path: str) -> str:
    name = path.replace("\\", "/").rsplit("/", 1)[-1]
    return name[:-4] if name.lower().endswith(".exe") else name


def runtime_name(path: str) -> str | None:
    return RUNTIMES.get(executable_name(path).lower().rstrip("0123456789."))


def find_mac_app(path: str) -> str | None:
    """The outermost .app bundle, ignoring Python's own and those in node_modules."""
    app = MAC_APP.search(path)
    if not app or "/python.app/" in path.lower() or "/node_modules/" in path[: app.start() + 1]:
        return None
    return app.group(1)


def is_application(path: str) -> bool:
    """True for system processes, desktop apps and editor helpers."""
    text = normalize(path)
    if EDITORS.search(text) or executable_name(text) == "claude" or find_mac_app(path):
        return True
    return runtime_name(path) is None and bool(INSTALLED.search(text))


def is_system(path: str) -> bool:
    """True for parts of the operating system, and when the path could not be read."""
    text = normalize(path)
    return "/" not in text or bool(SYSTEM.search(text))


def application_name(path: str) -> str:
    if "/claude/versions/" in normalize(path):
        return "claude"
    return find_mac_app(path) or executable_name(path)


def is_docker_process(path: str) -> bool:
    return any(name in normalize(path) for name in DOCKER)


def can_contain_projects(folder: str) -> bool:
    return not NOT_PROJECTS.search(f"{normalize(folder)}/")
