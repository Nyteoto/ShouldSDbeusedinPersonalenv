from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

from trophic.codex.compiler import CompiledRelationship, materialize
from trophic.domain.definition import Definition
from trophic.domain.ids import DefinitionId, NodeId, RelationshipId
from trophic.domain.node import Node
from trophic.domain.project import Project
from trophic.domain.relationship import Relationship


class Command(Protocol):
    """Command pattern: every user-driven mutation is a do/undo pair so the
    CommandBus can build an undo stack. Commands hold their own inverse state
    after `execute` so undo is O(1)."""

    def execute(self, project: Project) -> None: ...
    def undo(self, project: Project) -> None: ...


@dataclass(slots=True)
class AddNodeCommand:
    node: Node

    def execute(self, project: Project) -> None:
        project.add_node(self.node)
        project.recompute_weights()

    def undo(self, project: Project) -> None:
        project.remove_node(self.node.id)
        project.recompute_weights()


@dataclass(slots=True)
class AddDefinitionCommand:
    definition: Definition

    def execute(self, project: Project) -> None:
        project.add_definition(self.definition)

    def undo(self, project: Project) -> None:
        project.remove_definition(self.definition.id)


@dataclass(slots=True)
class MoveNodeCommand:
    node_id: NodeId
    x: float
    y: float
    _prev: tuple[float, float] = (0.0, 0.0)

    def execute(self, project: Project) -> None:
        n = project.nodes[self.node_id]
        self._prev = (n.x, n.y)
        project.move_node(self.node_id, self.x, self.y)

    def undo(self, project: Project) -> None:
        project.move_node(self.node_id, self._prev[0], self._prev[1])


@dataclass(slots=True)
class ReplaceRelationshipsCommand:
    """Codex compile-and-apply is atomic: all old relationships go, the new
    set replaces them. Captured snapshots make undo trivial."""

    compiled: list[CompiledRelationship]
    _previous: list[Relationship] = field(default_factory=list)
    _new_ids: list[RelationshipId] = field(default_factory=list)

    def execute(self, project: Project) -> None:
        self._previous = list(project.relationships.values())
        for rid in list(project.relationships.keys()):
            project.remove_relationship(rid)
        new_rels = materialize(self.compiled)
        self._new_ids = [r.id for r in new_rels]
        for rel in new_rels:
            project.add_relationship(rel)
        project.recompute_weights()

    def undo(self, project: Project) -> None:
        for rid in self._new_ids:
            project.remove_relationship(rid)
        for rel in self._previous:
            project.add_relationship(rel)
        project.recompute_weights()
