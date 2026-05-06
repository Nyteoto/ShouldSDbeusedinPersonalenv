from __future__ import annotations

from trophic.application.commands import Command
from trophic.application.event_bus import EventBus
from trophic.domain.project import Project


class CommandBus:
    """Single mutation entrypoint. Drives a project, drains its events after
    every command, and pushes them through the EventBus so the UI updates.
    Maintains undo/redo stacks. Redo stack is cleared on a fresh execute."""

    def __init__(self, project: Project, event_bus: EventBus):
        self.project = project
        self.events = event_bus
        self._undo: list[Command] = []
        self._redo: list[Command] = []

    def dispatch(self, command: Command) -> None:
        command.execute(self.project)
        self._undo.append(command)
        self._redo.clear()
        self.events.publish_many(self.project.drain_events())

    def can_undo(self) -> bool:
        return bool(self._undo)

    def can_redo(self) -> bool:
        return bool(self._redo)

    def undo(self) -> None:
        if not self._undo:
            return
        cmd = self._undo.pop()
        cmd.undo(self.project)
        self._redo.append(cmd)
        self.events.publish_many(self.project.drain_events())

    def redo(self) -> None:
        if not self._redo:
            return
        cmd = self._redo.pop()
        cmd.execute(self.project)
        self._undo.append(cmd)
        self.events.publish_many(self.project.drain_events())
