"""Reads published container ports from the Docker CLI."""

import json
import re
import subprocess

from app.schemas import Group, PortEntry

# Examples: 0.0.0.0:8080->80/tcp   [::]:8000-8001->8000-8001/tcp
PUBLISHED_PORT = re.compile(r":(\d+)(?:-(\d+))?->[\d-]+/(tcp|udp)")


def parse_containers(output: str) -> list[PortEntry]:
    entries = []
    for line in output.splitlines():
        container = json.loads(line)
        labels = dict(
            label.split("=", 1) for label in container["Labels"].split(",") if "=" in label
        )
        project = labels.get("com.docker.compose.project")
        folder = labels.get("com.docker.compose.project.working_dir")
        # With a folder, the container is shown inside its project, so its own name is enough.
        name = container["Names"] if folder or not project else f"{project} / {container['Names']}"

        published = set()
        for first, last, protocol in PUBLISHED_PORT.findall(container["Ports"]):
            for port in range(int(first), int(last or first) + 1):
                published.add((port, protocol))

        for port, protocol in published:
            entries.append(
                PortEntry(
                    port=port,
                    protocol=protocol,
                    name=name,
                    group=Group.DOCKER,
                    framework=container["Image"],
                    folder=folder,
                    container_id=container["ID"],
                    can_stop=True,
                )
            )
    return entries


def get_containers() -> tuple[list[PortEntry], str | None]:
    """Return (container ports, notice to show when Docker cannot be read)."""
    try:
        result = subprocess.run(
            ["docker", "ps", "--no-trunc", "--format", "{{json .}}"],
            capture_output=True, encoding="utf-8", errors="replace", timeout=3,
        )
    except FileNotFoundError:
        return [], None
    except subprocess.TimeoutExpired:
        return [], "Docker did not respond, so containers are not shown."
    if result.returncode != 0:
        return [], "Docker is not running, so containers are not shown."
    return parse_containers(result.stdout), None


def stop_container(container_id: str) -> str | None:
    """Stop a container. Returns an error message if it failed."""
    try:
        result = subprocess.run(
            ["docker", "stop", container_id],
            capture_output=True, encoding="utf-8", errors="replace", timeout=30,
        )
    except subprocess.TimeoutExpired:
        return "Docker took too long to stop the container."
    return result.stderr.strip() or "Docker could not stop it." if result.returncode else None
