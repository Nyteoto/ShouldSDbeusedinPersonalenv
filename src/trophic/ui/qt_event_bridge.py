from __future__ import annotations

from PyQt6.QtCore import QObject, pyqtSignal

from trophic.application.event_bus import EventBus
from trophic.domain.events import DomainEvent


class QtEventBridge(QObject):
    """Adapter that forwards every domain event onto a Qt signal so widgets
    can use `connect`/`disconnect` and benefit from queued cross-thread
    delivery. Keeps the domain layer Qt-free."""

    domainEvent = pyqtSignal(object)

    def __init__(self, bus: EventBus, parent: QObject | None = None):
        super().__init__(parent)
        bus.subscribe(DomainEvent, lambda e: self.domainEvent.emit(e))
