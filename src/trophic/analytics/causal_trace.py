from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass
from typing import Iterable

from trophic.domain.events import DefinitionValueChanged, DomainEvent
from trophic.domain.ids import DefinitionId, RelationshipId


@dataclass(frozen=True, slots=True)
class TraceStep:
    """One step on a causal walk backwards from a definition's current value.
    `cause` is the relationship that did the change; `previous` is the
    *source* definition of that relationship (the thing whose movement
    caused this movement). Both can be None at the boundary (exogenous)."""

    tick: int
    definition: DefinitionId
    value: float
    cause: RelationshipId | None
    previous: DefinitionId | None


class CausalLog:
    """A bounded ring of every DefinitionValueChanged ever emitted, keyed by
    definition id. The simulation can run indefinitely so we cap the ring
    per-definition. Backtrace walks back from `now` finding the most recent
    write to each definition on the cause chain."""

    def __init__(self, capacity_per_def: int = 1024):
        self._cap = capacity_per_def
        self._by_def: dict[DefinitionId, deque[DefinitionValueChanged]] = defaultdict(lambda: deque(maxlen=capacity_per_def))
        # latest write per definition, used by backtrace as starting point
        self._latest: dict[DefinitionId, DefinitionValueChanged] = {}

    def consume(self, events: Iterable[DomainEvent]) -> None:
        for e in events:
            if isinstance(e, DefinitionValueChanged):
                self._by_def[e.definition_id].append(e)
                self._latest[e.definition_id] = e

    def latest(self, def_id: DefinitionId) -> DefinitionValueChanged | None:
        return self._latest.get(def_id)

    def writes_for(self, def_id: DefinitionId) -> list[DefinitionValueChanged]:
        return list(self._by_def.get(def_id, ()))

    def write_at_or_before(self, def_id: DefinitionId, tick: int) -> DefinitionValueChanged | None:
        """Most recent write to `def_id` whose tick <= the given tick. Linear
        in the ring; ring is small so this is fine."""
        latest = None
        for e in self._by_def.get(def_id, ()):
            if e.tick <= tick:
                latest = e
            else:
                break
        return latest

    def clear(self) -> None:
        self._by_def.clear()
        self._latest.clear()


def backtrace(
    log: CausalLog,
    relationships: dict[RelationshipId, "object"],  # relationships dict from project
    def_id: DefinitionId,
    *,
    max_depth: int = 16,
) -> list[TraceStep]:
    """Walk backwards from the latest write to `def_id`, hopping through
    `caused_by` to the source definition's most-recent prior write. Stops at
    the first exogenous write (caused_by=None) or when max_depth is hit.

    Cycles are inevitable in a feedback graph — guard with `seen` so we
    surface a finite trace even when the loop is reinforcing."""
    steps: list[TraceStep] = []
    seen: set[tuple[DefinitionId, int]] = set()
    head = log.latest(def_id)
    while head is not None and len(steps) < max_depth:
        key = (head.definition_id, head.tick)
        if key in seen:
            break
        seen.add(key)
        prev_def: DefinitionId | None = None
        if head.caused_by is not None:
            rel = relationships.get(head.caused_by)
            if rel is not None:
                prev_def = rel.source  # type: ignore[attr-defined]
        steps.append(
            TraceStep(
                tick=head.tick,
                definition=head.definition_id,
                value=head.value,
                cause=head.caused_by,
                previous=prev_def,
            )
        )
        if prev_def is None:
            break
        # walk to the most recent write to the source definition that
        # happened at or before this tick
        head = log.write_at_or_before(prev_def, head.tick)
    return steps
