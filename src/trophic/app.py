from __future__ import annotations

import os
import sys
from pathlib import Path

from PyQt6.QtWidgets import QApplication

from trophic.application.command_bus import CommandBus
from trophic.application.event_bus import EventBus
from trophic.domain.layer import Layer
from trophic.domain.project import Project
from trophic.simulation.engine import Engine
from trophic.ui.main_window import MainWindow


def build_default_project() -> Project:
    p = Project(name="Untitled")
    p.add_layer(Layer(name="Base"))
    p.drain_events()
    return p


def default_repo_root() -> str:
    """Local-first default: ~/.trophic/workspace. The user can later open
    other workspaces; for V1 we keep one global repo on disk."""
    base = Path(os.environ.get("TROPHIC_HOME", str(Path.home() / ".trophic")))
    workspace = base / "workspace"
    workspace.mkdir(parents=True, exist_ok=True)
    return str(workspace)


def run(argv: list[str]) -> int:
    app = QApplication(argv)
    app.setApplicationName("Trophic")

    project = build_default_project()
    events = EventBus()
    bus = CommandBus(project, events)
    engine = Engine(project)

    win = MainWindow(
        project=project,
        command_bus=bus,
        event_bus=events,
        engine=engine,
        repo_root=default_repo_root(),
    )
    win.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(run(sys.argv))
