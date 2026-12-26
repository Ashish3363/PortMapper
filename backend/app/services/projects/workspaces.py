"""Groups the parts of one project, such as its frontend and backend."""

import json
import re
from pathlib import Path

from app.schemas import Group, PortEntry, Project, Role

ROLE_WORDS = {
    "frontend": Role.FRONTEND, "front-end": Role.FRONTEND, "client": Role.FRONTEND,
    "web": Role.FRONTEND, "ui": Role.FRONTEND, "fe": Role.FRONTEND,
    "backend": Role.BACKEND, "back-end": Role.BACKEND, "server": Role.BACKEND,
    "api": Role.BACKEND, "be": Role.BACKEND,
}
WORDS = "|".join(sorted(ROLE_WORDS, key=len, reverse=True))
ROLE_NAME = re.compile(rf"^(?:(?P<before>.+)[-_ ])?(?P<role>{WORDS})(?:[-_ ](?P<after>.+))?$", re.I)
SETUP_FOLDERS = {"docker", "deploy", "infra"}  # often hold docker-compose.yml

FRONTEND_TOOLS = {"Vite", "Next.js", "Nuxt", "Astro", "Angular", "React", "webpack"}
BACKEND_TOOLS = {"Django", "FastAPI", "Uvicorn", "Gunicorn", "Flask", "Rails", "Laravel"}
BACKEND_RUNTIMES = {"Python", "Ruby", "PHP", "Java", ".NET"}
NODE_BACKENDS = {"express", "fastify", "@nestjs/core", "koa", "hono"}
DATABASE_IMAGE = re.compile(r"postgres|postgis|pgvector|mysql|mariadb|mongo|redis|valkey|mssql")


def split_name(name: str) -> tuple[str, Role | None]:
    """Split "shop-frontend" into ("shop", frontend)."""
    match = ROLE_NAME.match(name)
    if not match:
        return name, None
    return match["before"] or match["after"] or "", ROLE_WORDS[match["role"].lower()]


def find_workspace(folder: str) -> Project:
    """The whole project that a frontend or backend folder belongs to."""
    path, home = Path(folder), Path.home()

    # A Git repository above this folder holds the whole project.
    for parent in (path, *path.parents):
        if parent in (home, parent.parent):
            break
        if (parent / ".git").exists():
            path = parent

    if path.parent in (home, path.parent.parent):
        return Project(name=path.name, folder=str(path))

    name, role = split_name(path.name)
    if path.name.lower() in SETUP_FOLDERS or (role and not name):  # shop/frontend
        return Project(name=path.parent.name, folder=str(path.parent))
    if role and has_sibling(path, name):  # shop-frontend next to shop-backend
        return Project(name=name, folder=str(path.parent))
    return Project(name=path.name, folder=str(path))


def has_sibling(path: Path, name: str) -> bool:
    try:
        siblings = [p for p in path.parent.iterdir() if p.name != path.name and p.is_dir()]
    except OSError:
        return False
    parts = (split_name(sibling.name) for sibling in siblings)
    return any(role and other.lower() == name.lower() for other, role in parts)


def find_role(entry: PortEntry) -> Role:
    if entry.group == Group.DOCKER:
        is_database = DATABASE_IMAGE.search((entry.framework or "").lower())
        return Role.DATABASE if is_database else Role.SERVICE
    if entry.framework in FRONTEND_TOOLS:
        return Role.FRONTEND
    if entry.framework in BACKEND_TOOLS:
        return Role.BACKEND
    if role := split_name(Path(entry.folder).name)[1]:
        return role
    if entry.framework in BACKEND_RUNTIMES or uses_node_backend(entry.folder):
        return Role.BACKEND
    return Role.SERVICE


def uses_node_backend(folder: str) -> bool:
    try:
        package = json.loads((Path(folder) / "package.json").read_text("utf-8"))
        return not NODE_BACKENDS.isdisjoint(package.get("dependencies", {}))
    except (OSError, ValueError, AttributeError, TypeError):
        return False


def add_projects(entries: list[PortEntry]) -> None:
    """Fill in the project and role of every development server and container."""
    for entry in entries:
        if entry.folder and entry.group in (Group.PROJECTS, Group.DOCKER):
            entry.project = find_workspace(entry.folder)
            entry.role = find_role(entry)


def group_by_project(entries: list[PortEntry]) -> list[tuple[Project, list[PortEntry]]]:
    """Projects by name, each with its frontend first, then backend, database and services."""
    groups: dict[tuple[str, str], list[PortEntry]] = {}
    for entry in entries:
        if entry.project:
            groups.setdefault((entry.project.name, entry.project.folder), []).append(entry)

    roles = list(Role)
    for parts in groups.values():
        parts.sort(key=lambda entry: (roles.index(entry.role), entry.port))
    ordered = sorted(groups.values(), key=lambda parts: parts[0].project.name.lower())
    return [(parts[0].project, parts) for parts in ordered]
