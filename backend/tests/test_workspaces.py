from pathlib import Path

import pytest

from app.schemas import Group, PortEntry, Project, Role
from app.services.projects.workspaces import find_role, find_workspace, group_by_project


@pytest.fixture
def code(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    return tmp_path / "code"


def workspace(folder):
    folder.mkdir(parents=True, exist_ok=True)
    project = find_workspace(str(folder))
    return project.name, Path(project.folder)


def test_frontend_and_backend_folders(code):
    shop = ("shop", code / "shop")
    assert workspace(code / "shop" / "frontend") == shop
    assert workspace(code / "shop" / "backend") == shop
    assert workspace(code / "shop") == shop


def test_everything_in_one_git_repository(code):
    (code / "shop" / ".git").mkdir(parents=True)
    assert workspace(code / "shop" / "apps" / "admin") == ("shop", code / "shop")


def test_separate_repositories_side_by_side(code):
    for name in ("shop-frontend", "shop-backend"):
        (code / name / ".git").mkdir(parents=True)
    assert workspace(code / "shop-frontend") == ("shop", code)
    assert workspace(code / "shop-backend") == ("shop", code)


def test_unrelated_projects_stay_apart(code):
    assert workspace(code / "weather-api") == ("weather-api", code / "weather-api")
    assert workspace(code / "blog-web") == ("blog-web", code / "blog-web")


def test_git_in_the_home_folder_is_ignored(code):
    (code.parent / ".git").mkdir()
    assert workspace(code / "blog") == ("blog", code / "blog")


@pytest.mark.parametrize(
    "group, framework, folder, role",
    [
        (Group.PROJECTS, "Vite", "/x/shop", Role.FRONTEND),
        (Group.PROJECTS, "Uvicorn", "/x/shop", Role.BACKEND),
        (Group.PROJECTS, "Python", "/x/shop/frontend", Role.FRONTEND),
        (Group.PROJECTS, "Node.js", "/x/shop-server", Role.BACKEND),
        (Group.PROJECTS, "Node.js", "/x/shop", Role.SERVICE),
        (Group.DOCKER, "postgres:16", "/x/shop", Role.DATABASE),
        (Group.DOCKER, "axllent/mailpit", "/x/shop", Role.SERVICE),
    ],
)
def test_role(group, framework, folder, role):
    entry = PortEntry(port=1, protocol="tcp", name="x", group=group, framework=framework, folder=folder)
    assert find_role(entry) == role


def test_express_is_a_backend(tmp_path):
    (tmp_path / "package.json").write_text('{"dependencies": {"express": "5"}}')
    entry = PortEntry(port=1, protocol="tcp", name="x", group=Group.PROJECTS, folder=str(tmp_path))
    assert find_role(entry) == Role.BACKEND


def test_projects_are_grouped_and_ordered():
    def part(port, project, role):
        project = Project(name=project, folder=f"/x/{project}")
        return PortEntry(
            port=port, protocol="tcp", name="x", group=Group.PROJECTS, project=project, role=role
        )

    entries = [
        part(5432, "shop", Role.DATABASE),
        part(8000, "shop", Role.BACKEND),
        part(3000, "Blog", Role.FRONTEND),
        part(5173, "shop", Role.FRONTEND),
        PortEntry(port=5000, protocol="tcp", name="AirPlay", group=Group.SYSTEM),
    ]
    grouped = [(project.name, [e.port for e in parts]) for project, parts in group_by_project(entries)]
    assert grouped == [("Blog", [3000]), ("shop", [5173, 8000, 5432])]
