"""Works out which project a process belongs to."""

import json
import tomllib
from pathlib import Path

from app.services.scanning.platforms import can_contain_projects, executable_name, runtime_name

PROJECT_FILES = ("package.json", "pyproject.toml", "Cargo.toml", "go.mod", ".git")
APP_DATA_FOLDERS = {"Library", "AppData", "snap"}  # inside the home folder

# Names that say little on their own, so the parent folder is shown too.
GENERIC_NAMES = {
    "frontend", "backend", "client", "server", "api", "web", "app", "ui",
    "my-app", "vite-project",
}

FRAMEWORKS = {
    "next": "Next.js", "next-server": "Next.js", "vite": "Vite", "nuxt": "Nuxt",
    "nuxi": "Nuxt", "astro": "Astro", "ng": "Angular", "react-scripts": "React",
    "webpack": "webpack", "webpack-dev-server": "webpack", "manage.py": "Django",
    "fastapi": "FastAPI", "uvicorn": "Uvicorn", "gunicorn": "Gunicorn",
    "flask": "Flask", "streamlit": "Streamlit", "rails": "Rails", "puma": "Rails",
    "artisan": "Laravel",
}


def find_project(folder: str) -> tuple[str, str] | None:
    """Return (project name, project folder), or None if it is not a project."""
    path, home = Path(folder), Path.home()
    if path == home or not can_contain_projects(folder):
        return None

    in_home = path.is_relative_to(home)
    if in_home:
        top_folder = path.relative_to(home).parts[0]
        if top_folder in APP_DATA_FOLDERS or top_folder.startswith("."):
            return None

    for parent in (path, *path.parents):
        if parent in (home, parent.parent):  # parent.parent: the top of the disk
            break
        if any((parent / name).exists() for name in PROJECT_FILES):
            return project_name(parent), str(parent)

    # A plain folder, such as one served with "python -m http.server".
    return (path.name, str(path)) if in_home else None


def project_name(folder: Path) -> str:
    name = None
    try:
        if (folder / "package.json").exists():
            name = json.loads((folder / "package.json").read_text("utf-8")).get("name")
        elif (folder / "pyproject.toml").exists():
            name = tomllib.loads((folder / "pyproject.toml").read_text("utf-8"))["project"]["name"]
    except (OSError, ValueError, KeyError, AttributeError):
        pass  # unreadable or unusual file: use the folder name

    if not isinstance(name, str) or not name:
        name = folder.name
    if name in GENERIC_NAMES:
        return f"{folder.parent.name}/{folder.name}"
    return name


def find_framework(path: str, args: str) -> str | None:
    for word in args.split()[:6]:
        name = executable_name(word).removesuffix(".js").removesuffix(".mjs")
        if name in FRAMEWORKS:
            return FRAMEWORKS[name]
    return runtime_name(path)
