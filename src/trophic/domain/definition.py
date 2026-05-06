from __future__ import annotations

from dataclasses import dataclass, field

from trophic.domain.ids import DefinitionId, NodeId, new_id


@dataclass(slots=True)
class Definition:
    """A tag that lives inside a Node. Holds a scalar state and is the
    addressable unit of a causal chain."""

    name: str
    node_id: NodeId
    value: float = 0.0
    id: DefinitionId = field(default_factory=lambda: DefinitionId(new_id()))
