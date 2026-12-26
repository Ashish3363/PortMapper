"""Stops macOS background services, such as those started by "brew services".

macOS restarts these when their process is killed, so the service itself must be stopped.
"""

import os
import subprocess

import psutil

NOT_SERVICES = ("com.apple.", "application.")  # macOS itself and open apps


def run(*args: str) -> str:
    try:
        result = subprocess.run(
            ["launchctl", *args], capture_output=True, encoding="utf-8", errors="replace", timeout=10
        )
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return result.stdout


def parse_service(output: str, pid: int) -> str | None:
    """Find the service for a PID in "launchctl list" (columns: PID, status, label)."""
    for line in output.splitlines():
        columns = line.split("\t")
        if len(columns) == 3 and columns[0] == str(pid):
            return None if columns[2].startswith(NOT_SERVICES) else columns[2]
    return None


def find_service(pid: int) -> str | None:
    return parse_service(run("list"), pid) if psutil.MACOS else None


def stop_service(label: str) -> None:
    run("bootout", f"gui/{os.getuid()}/{label}")


def start_command(label: str) -> list[str] | None:
    for line in run("print", f"gui/{os.getuid()}/{label}").splitlines():
        name, _, path = line.strip().partition(" = ")
        if name == "path" and path.endswith(".plist"):
            return ["launchctl", "bootstrap", f"gui/{os.getuid()}", path]
    return None


def restart_hint(label: str) -> str:
    for prefix in ("sh.brew.", "homebrew.mxcl."):
        if label.startswith(prefix):
            return f" To start it again, run: brew services start {label.removeprefix(prefix)}"
    return " It may start again the next time you log in."
