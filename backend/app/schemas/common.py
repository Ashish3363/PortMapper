from enum import StrEnum

from pydantic import BaseModel


class Group(StrEnum):
    PROJECTS = "projects"
    DOCKER = "docker"
    SERVICES = "services"
    APPS = "apps"
    SYSTEM = "system"


class Role(StrEnum):
    FRONTEND = "frontend"
    BACKEND = "backend"
    DATABASE = "database"
    SERVICE = "service"


class Project(BaseModel):
    """A whole project, which may have several parts running."""

    name: str
    folder: str
