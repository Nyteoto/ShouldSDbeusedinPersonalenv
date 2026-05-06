from __future__ import annotations

from collections.abc import Callable
from typing import Any

from trophic.domain.events import DomainEvent

Handler = Callable[[DomainEvent], None]


class EventBus:
    """Pure-Python in-process pub/sub. The UI layer adapts this to Qt signals
    (see ui/qt_event_bridge.py) so the domain stays Qt-free.

    Subscriptions are by event subclass. A subscriber registered for a base
    class also receives subclass events, mirroring `isinstance` semantics."""

    def __init__(self) -> None:
        self._subs: dict[type, list[Handler]] = {}

    def subscribe(self, event_type: type, handler: Handler) -> Callable[[], None]:
        bucket = self._subs.setdefault(event_type, [])
        bucket.append(handler)

        def unsubscribe() -> None:
            try:
                bucket.remove(handler)
            except ValueError:
                pass

        return unsubscribe

    def publish(self, event: DomainEvent) -> None:
        for cls, handlers in self._subs.items():
            if isinstance(event, cls):
                for h in list(handlers):
                    h(event)

    def publish_many(self, events: list[Any]) -> None:
        for e in events:
            self.publish(e)
