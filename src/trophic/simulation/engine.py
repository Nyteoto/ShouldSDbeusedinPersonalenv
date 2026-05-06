from __future__ import annotations

from trophic.domain.events import DefinitionValueChanged, DomainEvent
from trophic.domain.project import Project
from trophic.simulation.clock import Clock
from trophic.simulation.scheduler import Scheduler


class Engine:
    """Discrete-event simulation engine.

    On `start`, every relationship is seeded with `fire_at = clock + period`.
    Each `step` advances the clock one tick, pops all due events, applies the
    effect to the target Definition, and reschedules.

    The engine is *single-threaded and pull-driven*. The UI drives it with a
    QTimer (or a worker QThread later); the engine never owns a thread."""

    def __init__(self, project: Project):
        self.project = project
        self.clock = Clock()
        self.scheduler = Scheduler()
        self._running = False

    # ---- lifecycle ------------------------------------------------------
    def start(self) -> None:
        self.clock.reset()
        self.scheduler.clear()
        for rel in self.project.relationships.values():
            self.scheduler.schedule(rel.id, self.clock.tick + rel.period)
        self._running = True

    def stop(self) -> None:
        self._running = False
        self.scheduler.clear()

    @property
    def running(self) -> bool:
        return self._running

    # ---- stepping -------------------------------------------------------
    def step(self) -> list[DomainEvent]:
        if not self._running:
            return []
        now = self.clock.advance(1)
        due = self.scheduler.pop_due(now)
        for rel_id in due:
            rel = self.project.relationships.get(rel_id)
            if rel is None:
                continue
            target = self.project.definitions.get(rel.target)
            if target is None:
                continue
            new_value = rel.operator.apply(target.value, rel.magnitude)
            self.project.set_definition_value(rel.target, new_value, tick=now, caused_by=rel.id)
            self.scheduler.schedule(rel.id, now + rel.period)
        return self.project.drain_events()

    def step_many(self, n: int) -> list[DomainEvent]:
        merged: list[DomainEvent] = []
        for _ in range(n):
            merged.extend(self.step())
        return merged

    # ---- helpers --------------------------------------------------------
    def value_of(self, def_id: str) -> float | None:
        d = self.project.definitions.get(def_id)
        return d.value if d else None


__all__ = ["Engine", "DefinitionValueChanged"]
