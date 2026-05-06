from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from trophic.domain.definition import Definition
from trophic.domain.events import (
    DefinitionAdded,
    DefinitionRemoved,
    DefinitionValueChanged,
    DomainEvent,
    LayerAdded,
    NodeAdded,
    NodeMoved,
    NodeRemoved,
    RelationshipAdded,
    RelationshipRemoved,
    WeightsRecomputed,
)
from trophic.domain.ids import DefinitionId, LayerId, NodeId, RelationshipId
from trophic.domain.layer import Layer
from trophic.domain.node import Node
from trophic.domain.relationship import Relationship


class LeverageMetric(str, Enum):
    """Which derived metric drives Node.weight (the badge on each node).

    OUT_DEGREE: how many distinct relationships originate from definitions in
                this node (cheap, O(R), correct for "what does this affect").
    INFLUENCE:  iterated influence rank, Katz-style. Roughly captures how far
                a perturbation propagates through the graph.
    """

    OUT_DEGREE = "out_degree"
    INFLUENCE = "influence"


@dataclass(slots=True)
class Project:
    """Aggregate root. Single mutable in-memory state container, indexed by id
    so callers don't have to scan lists. All mutations route through here so
    invariants and event emission stay in one place."""

    name: str = "Untitled"
    nodes: dict[NodeId, Node] = field(default_factory=dict)
    definitions: dict[DefinitionId, Definition] = field(default_factory=dict)
    relationships: dict[RelationshipId, Relationship] = field(default_factory=dict)
    layers: dict[LayerId, Layer] = field(default_factory=dict)
    leverage_metric: LeverageMetric = LeverageMetric.OUT_DEGREE
    _pending: list[DomainEvent] = field(default_factory=list)

    # ---- event bookkeeping ----------------------------------------------
    def drain_events(self) -> list[DomainEvent]:
        out, self._pending = self._pending, []
        return out

    def _emit(self, event: DomainEvent) -> None:
        self._pending.append(event)

    # ---- layers ---------------------------------------------------------
    def add_layer(self, layer: Layer) -> Layer:
        self.layers[layer.id] = layer
        self._emit(LayerAdded(layer.id))
        return layer

    # ---- nodes ----------------------------------------------------------
    def add_node(self, node: Node) -> Node:
        if node.layer_id not in self.layers:
            raise KeyError(f"layer {node.layer_id} not in project")
        self.nodes[node.id] = node
        self._emit(NodeAdded(node.id))
        return node

    def remove_node(self, node_id: NodeId) -> None:
        node = self.nodes.pop(node_id)
        for def_id in list(node.definition_ids):
            self.remove_definition(def_id)
        self._emit(NodeRemoved(node_id))

    def move_node(self, node_id: NodeId, x: float, y: float) -> None:
        n = self.nodes[node_id]
        n.x, n.y = x, y
        self._emit(NodeMoved(node_id, x, y))

    # ---- definitions ----------------------------------------------------
    def add_definition(self, definition: Definition) -> Definition:
        if definition.node_id not in self.nodes:
            raise KeyError(f"node {definition.node_id} not in project")
        self.definitions[definition.id] = definition
        self.nodes[definition.node_id].definition_ids.append(definition.id)
        self._emit(DefinitionAdded(definition.node_id, definition.id))
        return definition

    def remove_definition(self, def_id: DefinitionId) -> None:
        definition = self.definitions.pop(def_id)
        node = self.nodes.get(definition.node_id)
        if node is not None:
            try:
                node.definition_ids.remove(def_id)
            except ValueError:
                pass
        # cascade to relationships
        dead = [r.id for r in self.relationships.values() if r.source == def_id or r.target == def_id]
        for rid in dead:
            self.remove_relationship(rid)
        self._emit(DefinitionRemoved(definition.node_id, def_id))

    def set_definition_value(
        self,
        def_id: DefinitionId,
        value: float,
        *,
        tick: int = 0,
        caused_by: RelationshipId | None = None,
    ) -> None:
        d = self.definitions[def_id]
        if d.value == value and caused_by is None:
            return
        d.value = value
        self._emit(DefinitionValueChanged(def_id, value, tick=tick, caused_by=caused_by))

    # ---- relationships --------------------------------------------------
    def add_relationship(self, relationship: Relationship) -> Relationship:
        if relationship.source not in self.definitions:
            raise KeyError("source definition missing")
        if relationship.target not in self.definitions:
            raise KeyError("target definition missing")
        self.relationships[relationship.id] = relationship
        self._emit(RelationshipAdded(relationship.id))
        return relationship

    def remove_relationship(self, rel_id: RelationshipId) -> None:
        self.relationships.pop(rel_id, None)
        self._emit(RelationshipRemoved(rel_id))

    # ---- derived metrics -----------------------------------------------
    def recompute_weights(self) -> None:
        """Recompute Node.weight under the project's current LeverageMetric.

        OUT_DEGREE: count of relationships whose source-definition lives in this
        node. This is the prototype's "leverage" — how many other things this
        node directly drives.

        INFLUENCE: Katz-like iterated rank that decays through the graph.
        """
        from trophic.analytics.leverage import compute_influence_rank, compute_out_degree

        if self.leverage_metric is LeverageMetric.OUT_DEGREE:
            scores = compute_out_degree(self)
        else:
            scores = compute_influence_rank(self)
        for node in self.nodes.values():
            node.weight = float(scores.get(node.id, 0.0))
        self._emit(WeightsRecomputed())
