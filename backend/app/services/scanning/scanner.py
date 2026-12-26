"""Combines sockets, processes and containers into one list of ports."""

import os
import re
from pathlib import Path

import psutil

from app.schemas import Group, PortEntry, PortList
from app.services.integrations.docker import get_containers
from app.services.projects.detector import find_framework, find_project
from app.services.projects.workspaces import add_projects
from app.services.scanning.platforms import (
    application_name,
    executable_name,
    is_application,
    is_docker_process,
    is_system,
)
from app.services.scanning.system import Process, Socket, get_process, get_sockets

SERVICES = {
    "postgres": "PostgreSQL", "redis-server": "Redis", "mysqld": "MySQL",
    "mariadbd": "MariaDB", "mongod": "MongoDB", "nginx": "nginx", "httpd": "Apache",
    "memcached": "Memcached", "ollama": "Ollama", "rabbitmq-server": "RabbitMQ",
}
GROUP_ORDER = list(Group)
OWN_FOLDER = str(Path(__file__).resolve().parents[3])
OWN_COMMAND = re.compile(r"[/\\]ports(\.exe)? ui$")


def describe(socket: Socket, process: Process | None) -> PortEntry:
    entry = PortEntry(
        port=socket.port,
        protocol=socket.protocol,
        pid=socket.pid,
        name="Unknown",
        group=Group.SYSTEM,
    )
    if process is None:
        return entry

    entry.started = process.started
    entry.command = process.args
    entry.name = application_name(process.path)
    executable = executable_name(process.path)

    entry.is_backend = socket.pid in (os.getpid(), os.getppid())  # the parent, with --reload

    if OWN_COMMAND.search(process.args):
        entry.name = "PortMapper"
        entry.folder = OWN_FOLDER
        entry.group = Group.PROJECTS
    elif executable in SERVICES:
        entry.name = SERVICES[executable]
        entry.group = Group.SERVICES
    elif (
        process.folder
        and not is_application(process.path)
        and (project := find_project(process.folder))
    ):
        entry.name, entry.folder = project
        entry.group = Group.PROJECTS
        entry.framework = find_framework(process.path, process.args)
    elif not is_system(process.path):
        entry.group = Group.APPS

    entry.can_stop = entry.group != Group.SYSTEM
    return entry


def scan() -> PortList:
    sockets = get_sockets()
    processes = {pid: get_process(pid) for pid in {s.pid for s in sockets} if pid is not None}
    containers, docker_notice = get_containers()
    container_ports = {(entry.protocol, entry.port) for entry in containers}

    entries = list(containers)
    for socket in sockets:
        process = processes.get(socket.pid)
        published = (socket.protocol, socket.port) in container_ports
        if published and (process is None or is_docker_process(process.path)):
            continue  # already listed under the container's own name
        if process and socket._replace(pid=process.parent) in sockets:
            continue  # a worker sharing its parent's port, as with "uvicorn --reload"
        entries.append(describe(socket, process))

    add_projects(entries)
    notices = [docker_notice] if docker_notice else []
    if psutil.MACOS:
        notices.append("Ports used by other users, including macOS itself (root), are not shown.")
    elif any(entry.name == "Unknown" for entry in entries):
        notices.append("Unknown ports belong to other users, so their details cannot be read.")

    entries.sort(key=lambda e: (GROUP_ORDER.index(e.group), e.port, e.protocol, e.pid or 0))
    return PortList(ports=entries, notices=notices)
