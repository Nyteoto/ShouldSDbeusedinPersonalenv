from __future__ import annotations

import json
from typing import Any

from trophic.domain.definition import Definition
from trophic.domain.ids import DefinitionId, LayerId, NodeId, RelationshipId
from trophic.domain.layer import Layer
from trophic.domain.node import Node
from trophic.domain.project import Project
from trophic.domain.relationship import Operator, Relationship

SCHEMA_VERSION = 1


def _project_to_dict(project: Project) -> dict[str, Any]:
    return {
        "schema": SCHEMA_VERSION,
        "name": project.name,
        "layers": [
            {"id": l.id, "name": l.name, "z": l.z, "visible": l.visible, "locked": l.locked}
            for l in project.layers.values()
        ],
        "nodes": [
            {
                "id": n.id,
                "name": n.name,
                "layer_id": n.layer_id,
                "x": n.x,
                "y": n.y,
                "weight": n.weight,
                "definition_ids": list(n.definition_ids),
            }
            for n in project.nodes.values()
        ],
        "definitions": [
            {"id": d.id, "name": d.name, "node_id": d.node_id, "value": d.value}
            for d in project.definitions.values()
        ],
        "relationships": [
            {
                "id": r.id,
                "source": r.source,
                "target": r.target,
                "operator": r.operator.value,
                "magnitude": r.magnitude,
                "period": r.period,
            }
            for r in project.relationships.values()
        ],
    }


def _project_from_dict(data: dict[str, Any]) -> Project:
    from trophic.persistence.migrations import migrate
    data = migrate(data, SCHEMA_VERSION)
    p = Project(name=data.get("name", "Untitled"))
    for l in data.get("layers", []):
        p.layers[LayerId(l["id"])] = Layer(
            id=LayerId(l["id"]), name=l["name"], z=l["z"], visible=l["visible"], locked=l["locked"]
        )
    for n in data.get("nodes", []):
        p.nodes[NodeId(n["id"])] = Node(
            id=NodeId(n["id"]),
            name=n["name"],
            layer_id=LayerId(n["layer_id"]),
            x=n["x"],
            y=n["y"],
            weight=n.get("weight", 0.0),
            definition_ids=[DefinitionId(x) for x in n.get("definition_ids", [])],
        )
    for d in data.get("definitions", []):
        p.definitions[DefinitionId(d["id"])] = Definition(
            id=DefinitionId(d["id"]), name=d["name"], node_id=NodeId(d["node_id"]), value=d["value"]
        )
    for r in data.get("relationships", []):
        p.relationships[RelationshipId(r["id"])] = Relationship(
            id=RelationshipId(r["id"]),
            source=DefinitionId(r["source"]),
            target=DefinitionId(r["target"]),
            operator=Operator(r["operator"]),
            magnitude=r["magnitude"],
            period=r["period"],
        )
    p.drain_events()
    return p


def save_project(project: Project, path: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(_project_to_dict(project), f, indent=2)


def load_project(path: str) -> Project:
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return _project_from_dict(data)
