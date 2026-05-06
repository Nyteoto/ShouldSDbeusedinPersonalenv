from __future__ import annotations

from dataclasses import dataclass

from trophic.domain.ids import DefinitionId, LayerId, NodeId, RelationshipId


class DomainEvent:
    """Marker base class. Concrete events are simple immutable records that
    describe a state change *that already happened*."""


@dataclass(frozen=True, slots=True)
class NodeAdded(DomainEvent):
    node_id: NodeId


@dataclass(frozen=True, slots=True)
class NodeRemoved(DomainEvent):
    node_id: NodeId


@dataclass(frozen=True, slots=True)
class NodeMoved(DomainEvent):
    node_id: NodeId
    x: float
    y: float


@dataclass(frozen=True, slots=True)
class DefinitionAdded(DomainEvent):
    node_id: NodeId
    definition_id: DefinitionId


@dataclass(frozen=True, slots=True)
class DefinitionRemoved(DomainEvent):
    node_id: NodeId
    definition_id: DefinitionId


@dataclass(frozen=True, slots=True)
class DefinitionValueChanged(DomainEvent):
    definition_id: DefinitionId
    value: float
    tick: int = 0
    caused_by: RelationshipId | None = None  # None => exogenous (user / scenario override)


@dataclass(frozen=True, slots=True)
class RelationshipAdded(DomainEvent):
    relationship_id: RelationshipId


@dataclass(frozen=True, slots=True)
class RelationshipRemoved(DomainEvent):
    relationship_id: RelationshipId


@dataclass(frozen=True, slots=True)
class LayerAdded(DomainEvent):
    layer_id: LayerId


@dataclass(frozen=True, slots=True)
class WeightsRecomputed(DomainEvent):
    pass
