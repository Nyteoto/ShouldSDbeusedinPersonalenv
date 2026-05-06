from __future__ import annotations

from PyQt6.QtWidgets import QLabel, QListWidget, QListWidgetItem, QPushButton, QVBoxLayout, QWidget

from trophic.analytics.loops import LoopKind, find_loops
from trophic.domain.events import (
    DomainEvent,
    RelationshipAdded,
    RelationshipRemoved,
    DefinitionRemoved,
)
from trophic.domain.project import Project


class LoopsPanel(QWidget):
    """Lists every detected loop with its R/B classification and gain. Click
    a row to highlight its relationships on the canvas."""

    def __init__(self, project: Project):
        super().__init__()
        self.project = project
        self._list = QListWidget()
        refresh = QPushButton("Refresh")
        refresh.clicked.connect(self.refresh)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.addWidget(QLabel("Feedback loops"))
        layout.addWidget(self._list, 1)
        layout.addWidget(refresh)
        self.refresh()

    def on_domain_event(self, event: DomainEvent) -> None:
        if isinstance(event, (RelationshipAdded, RelationshipRemoved, DefinitionRemoved)):
            self.refresh()

    def refresh(self) -> None:
        self._list.clear()
        loops = find_loops(self.project)
        if not loops:
            self._list.addItem("(no loops)")
            return
        loops.sort(key=lambda l: -l.gain)
        for loop in loops:
            kind = "R" if loop.kind is LoopKind.REINFORCING else "B"
            names = " → ".join(self._def_name(d) for d in loop.definitions) + " → " + self._def_name(loop.definitions[0])
            item = QListWidgetItem(f"[{kind}] gain={loop.gain:g}   {names}")
            self._list.addItem(item)

    def _def_name(self, did) -> str:
        d = self.project.definitions.get(did)
        return d.name if d else "?"
