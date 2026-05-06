from __future__ import annotations

from dataclasses import dataclass, field

from trophic.domain.ids import DefinitionId, LayerId, NodeId, new_id


@dataclass(slots=True)
class Node:
    """A container of Definitions. Position is stored in canvas (scene) units.
    `weight` is a derived metric — recomputed by Project, not user-set."""

    name: str
    layer_id: LayerId
    x: float = 0.0
    y: float = 0.0
    definition_ids: list[DefinitionId] = field(default_factory=list)
    weight: float = 0.0
    id: NodeId = field(default_factory=lambda: NodeId(new_id()))
