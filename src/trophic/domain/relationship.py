from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from trophic.domain.ids import DefinitionId, RelationshipId, new_id


class Operator(str, Enum):
    ADD = "+="
    SUB = "-="

    def apply(self, current: float, magnitude: float) -> float:
        if self is Operator.ADD:
            return current + magnitude
        return current - magnitude


@dataclass(slots=True)
class Relationship:
    """A periodic causal effect: every `period` ticks, apply `operator magnitude`
    to `target` whenever `source` is "active". Linkage is tag→tag, never
    node→node — Nodes are visual containers."""

    source: DefinitionId
    target: DefinitionId
    operator: Operator
    magnitude: float
    period: int  # ticks between firings
    id: RelationshipId = field(default_factory=lambda: RelationshipId(new_id()))

    def __post_init__(self) -> None:
        if self.period <= 0:
            raise ValueError("period must be positive")
