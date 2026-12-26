"""The "ports" terminal command."""

import argparse
import sys
import threading
import webbrowser
from datetime import datetime
from pathlib import Path

import psutil

from app.schemas import Group, PortEntry, StopRequest
from app.services.control import history
from app.services.control.overview import get_overview
from app.services.control.starter import StartError, start
from app.services.control.stopper import StopError, stop
from app.services.projects.workspaces import group_by_project
from app.services.scanning.scanner import scan
from app.services.scanning.system import find_free_port

DASHBOARD_PORT = 7077
TITLES = {
    Group.PROJECTS: "OTHER PROJECTS",
    Group.DOCKER: "DOCKER",
    Group.SERVICES: "DATABASES & SERVICES",
    Group.APPS: "APPS",
    Group.SYSTEM: "SYSTEM (PROTECTED)",
}
USAGE = """ports                list every port in use
       ports --projects     list only your projects
       ports 3000           show what is using port 3000
       ports open 3000      open port 3000 in the browser
       ports stop 3000      stop what is using port 3000
       ports stop 3000 5173 -y   stop several, without asking
       ports history        list what you stopped
       ports start 3000     start what you stopped on port 3000
       ports ui             open the dashboard"""


def uptime(started: str | None) -> str:
    if not started:
        return "-"
    minutes = int((datetime.now() - datetime.fromisoformat(started)).total_seconds() // 60)
    if minutes < 60:
        return f"{minutes}m"
    if minutes < 24 * 60:
        return f"{minutes // 60}h {minutes % 60}m"
    return f"{minutes // 1440}d {minutes % 1440 // 60}h"


def short_folder(folder: str | None) -> str:
    return (folder or "").replace(str(Path.home()), "~", 1)


def print_projects(entries: list[PortEntry]) -> None:
    for project, parts in group_by_project(entries):
        print(f"\n{project.name}  ({short_folder(project.folder)})")
        for e in parts:
            print(
                f"  {e.port:<6} {e.protocol}  {e.role.capitalize():<9} {e.name[:36]:<36}  "
                f"{(e.framework or '')[:20]:<20}  {e.pid or '-':<7} {uptime(e.started)}"
            )


def print_table(entries: list[PortEntry]) -> None:
    print_projects(entries)
    entries = [entry for entry in entries if not entry.project]
    for group, title in TITLES.items():
        rows = [entry for entry in entries if entry.group == group]
        if not rows:
            continue
        print(f"\n{title}")
        for e in rows:
            line = (
                f"  {e.port:<6} {e.protocol}  {e.name[:32]:<32}  {(e.framework or '')[:16]:<16}  "
                f"{e.pid or '-':<7} {uptime(e.started):<8} {short_folder(e.folder)}"
            )
            print(line.rstrip())


def print_details(entry: PortEntry) -> None:
    print(f"\nPort {entry.port} ({entry.protocol}): {entry.name}")
    details = {
        "Project": entry.project and entry.project.name,
        "Part": entry.role and entry.role.capitalize(),
        "Type": entry.framework,
        "Folder": short_folder(entry.folder),
        "PID": entry.pid,
        "Running": uptime(entry.started) if entry.started else None,
        "Command": entry.command,
        "Container": entry.container_id and entry.container_id[:12],
    }
    for label, value in details.items():
        if value:
            print(f"  {label:<10} {value}")


def confirm(question: str) -> bool:
    try:
        return input(f"{question} [y/N] ").strip().lower() in ("y", "yes")
    except EOFError:
        return False


def stop_entries(entries: list[PortEntry], ask: bool) -> int:
    failed = False
    warning = " Windows will end it immediately." if psutil.WINDOWS else ""
    for entry in entries:
        if not entry.can_stop:
            print(f"{entry.name} is part of the operating system, so it is protected.")
            failed = True
            continue
        owner = f"PID {entry.pid}" if entry.pid else "container"
        if ask and entry.group == Group.APPS:
            print(f"{entry.name} is an app: it may close, lose unsaved work or reopen the port.")
        if ask and not confirm(f"Stop {entry.name} on port {entry.port} ({owner})?{warning}"):
            print("Left running.")
            continue
        request = StopRequest(**entry.model_dump())
        try:
            result = stop(request)
            if result.can_force and ask and confirm(f"{result.message} Force stop?"):
                result = stop(request.model_copy(update={"force": True}))
            print(result.message)
            failed = failed or not result.stopped
        except StopError as error:
            print(error, file=sys.stderr)
            failed = True
    return int(failed)


def print_history() -> None:
    records = get_overview().history
    if not records:
        print("Nothing in the history. Servers you stop with PortMapper appear here.")
    for r in records:
        note = "" if r.can_start else "  (cannot be started from here)"
        stopped = f"{r.stopped_at:%d %b %H:%M}"
        print(f"  {r.port:<6} {r.protocol}  {r.name[:32]:<32}  {stopped}  {short_folder(r.folder)}{note}")


def start_ports(ports: list[int]) -> int:
    failed = False
    for port in ports:
        record = history.find_by_port(port)
        if record is None:
            print(f"Nothing stopped on port {port} is in the history.", file=sys.stderr)
            failed = True
            continue
        print(f"Starting {record.name}...")
        try:
            result = start(record.id)
            print(result.message)
            failed = failed or not result.started
        except StartError as error:
            print(error, file=sys.stderr)
            failed = True
    return int(failed)


def run_dashboard() -> int:
    import uvicorn

    from app.main import FRONTEND, app

    if not FRONTEND.exists():
        sys.exit("The dashboard is not built. Run: cd frontend && npm install && npm run build")
    port = find_free_port(DASHBOARD_PORT)
    if port is None:
        sys.exit(f"No free port found near {DASHBOARD_PORT}.")
    url = f"http://localhost:{port}"
    print(f"PortMapper is running at {url} (Ctrl+C to quit)")
    threading.Timer(1, webbrowser.open, [url]).start()
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")
    return 0


def main() -> int:
    sys.stdout.reconfigure(errors="replace")  # some Windows terminals lack Unicode
    parser = argparse.ArgumentParser(prog="ports", usage=USAGE)
    parser.add_argument("action", nargs="?", help="a port number, open, stop, start, history or ui")
    parser.add_argument("ports", nargs="*", type=int)
    parser.add_argument("--projects", action="store_true", help="only development projects")
    parser.add_argument("-y", "--yes", action="store_true", help="stop without asking")
    parser.add_argument("--json", action="store_true", help="print JSON")
    args = parser.parse_args()

    if args.action == "ui":
        return run_dashboard()
    if args.action == "history":
        print_history()
        return 0
    if args.action and args.action.isdigit():
        args.action, args.ports = "show", [int(args.action), *args.ports]
    if args.action not in (None, "show", "open", "stop", "start"):
        parser.error(f"unknown command: {args.action}")
    if args.action in ("open", "stop", "start") and not args.ports:
        parser.error(f"{args.action} needs a port number, for example: ports {args.action} 3000")

    if args.action == "start":
        return start_ports(args.ports)

    result = scan()
    entries = result.ports
    if args.projects:
        entries = [entry for entry in entries if entry.group == Group.PROJECTS or entry.project]
    if args.ports:
        entries = [entry for entry in entries if entry.port in args.ports]

    if args.json:
        print(result.model_copy(update={"ports": entries}).model_dump_json(indent=2))
        return 0
    unused = [port for port in args.ports if port not in {entry.port for entry in entries}]
    for port in unused:
        print(f"Nothing is using port {port}.")
    if not entries:
        if not unused:
            print("No ports found.")
        return int(bool(unused))

    if args.action == "open":
        for port in sorted({entry.port for entry in entries}):
            webbrowser.open(f"http://localhost:{port}")
    elif args.action == "stop":
        return stop_entries(entries, ask=not args.yes)
    elif args.action == "show":
        for entry in entries:
            print_details(entry)
    else:
        print_table(entries)
        for notice in result.notices:
            print(f"\n{notice}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
