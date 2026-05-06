from __future__ import annotations

from trophic.domain.definition import Definition
from trophic.domain.ids import DefinitionId, LayerId, NodeId, RelationshipId
from trophic.domain.layer import Layer
from trophic.domain.node import Node
from trophic.domain.project import Project
from trophic.domain.relationship import Operator, Relationship
from trophic.vcs.objects import ProjectTree


def project_to_tree(project: Project) -> ProjectTree:
    """Snapshot the live Project as a canonical ProjectTree. Sorted-by-id
    everywhere so two semantically equivalent projects produce equal trees
    and therefore equal hashes."""
    layers = tuple(
        sorted(
            (
                {"id": l.id, "name": l.name, "z": l.z, "visible": l.visible, "locked": l.locked}
                for l in project.layers.values()
            ),
            key=lambda d: d["id"],
        )
    )
    nodes = tuple(
        sorted(
            (
                {
                    "id": n.id,
                    "name": n.name,
                    "layer_id": n.layer_id,
                    "x": n.x,
                    "y": n.y,
                    "definition_ids": list(n.definition_ids),
                }
                for n in project.nodes.values()
            ),
            key=lambda d: d["id"],
        )
    )
    definitions = tuple(
        sorted(
            (
                {"id": d.id, "name": d.name, "node_id": d.node_id, "value": d.value}
                for d in project.definitions.values()
            ),
            key=lambda d: d["id"],
        )
    )
    relationships = tuple(
        sorted(
            (
                {
                    "id": r.id,
                    "source": r.source,
                    "target": r.target,
                    "operator": r.operator.value,
                    "magnitude": r.magnitude,
                    "period": r.period,
                }
                for r in project.relationships.values()
            ),
            key=lambda d: d["id"],
        )
    )
    return ProjectTree(
        name=project.name, layers=layers, nodes=nodes, definitions=definitions, relationships=relationships
    )


def apply_tree(project: Project, tree: ProjectTree) -> None:
    """In-place restore: replace the project's contents with `tree` and
    enqueue a synthetic event stream so observers (the canvas) can rebuild
    visuals. We don't drain the queue — caller does."""
    from trophic.domain.events import (
        DefinitionAdded,
        LayerAdded,
        NodeAdded,
        RelationshipAdded,
        WeightsRecomputed,
    )

    project.layers.clear()
    project.nodes.clear()
    project.definitions.clear()
    project.relationships.clear()
    project._pending.clear()  # drop pending events from prior state

    project.name = tree.name
    for l in tree.layers:
        layer = Layer(id=LayerId(l["id"]), name=l["name"], z=l["z"], visible=l["visible"], locked=l["locked"])
        project.layers[layer.id] = layer
        project._emit(LayerAdded(layer.id))
    for n in tree.nodes:
        node = Node(
            id=NodeId(n["id"]),
            name=n["name"],
            layer_id=LayerId(n["layer_id"]),
            x=n["x"],
            y=n["y"],
            definition_ids=[DefinitionId(x) for x in n.get("definition_ids", [])],
        )
        project.nodes[node.id] = node
        project._emit(NodeAdded(node.id))
    for d in tree.definitions:
        defi = Definition(id=DefinitionId(d["id"]), name=d["name"], node_id=NodeId(d["node_id"]), value=d["value"])
        project.definitions[defi.id] = defi
        project._emit(DefinitionAdded(defi.node_id, defi.id))
    for r in tree.relationships:
        rel = Relationship(
            id=RelationshipId(r["id"]),
            source=DefinitionId(r["source"]),
            target=DefinitionId(r["target"]),
            operator=Operator(r["operator"]),
            magnitude=r["magnitude"],
            period=r["period"],
        )
        project.relationships[rel.id] = rel
        project._emit(RelationshipAdded(rel.id))
    project.recompute_weights()
    project._emit(WeightsRecomputed())
