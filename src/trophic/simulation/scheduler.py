from __future__ import annotations

import heapq
import itertools
from dataclasses import dataclass, field

from trophic.domain.ids import RelationshipId


@dataclass(order=True)
class _Entry:
    fire_at: int
    seq: int
    rel_id: RelationshipId = field(compare=False)


class Scheduler:
    """Min-heap discrete-event scheduler. O(log n) per insert/pop. Each
    Relationship sits in the heap with its next firing tick; the engine pops
    every entry whose `fire_at` is <= now, applies the effect, and reinserts
    `fire_at + period` to model the periodic time-lag.

    A monotonic `seq` tiebreaker keeps ordering stable when two events share
    a tick, which makes simulation runs deterministic."""

    def __init__(self) -> None:
        self._heap: list[_Entry] = []
        self._seq = itertools.count()

    def schedule(self, rel_id: RelationshipId, fire_at: int) -> None:
        heapq.heappush(self._heap, _Entry(fire_at, next(self._seq), rel_id))

    def pop_due(self, now: int) -> list[RelationshipId]:
        out: list[RelationshipId] = []
        while self._heap and self._heap[0].fire_at <= now:
            out.append(heapq.heappop(self._heap).rel_id)
        return out

    def clear(self) -> None:
        self._heap.clear()

    def __len__(self) -> int:
        return len(self._heap)
