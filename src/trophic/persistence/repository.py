from __future__ import annotations

from trophic.domain.project import Project
from trophic.persistence.serialization import load_project, save_project


class ProjectRepository:
    """Thin file-system repository. Decouples UI/save-buttons from the JSON
    schema; the rest of the app only sees `load`/`save`. Future: add backend
    indirection (sqlite, cloud) without touching callers."""

    def save(self, project: Project, path: str) -> None:
        save_project(project, path)

    def load(self, path: str) -> Project:
        return load_project(path)
