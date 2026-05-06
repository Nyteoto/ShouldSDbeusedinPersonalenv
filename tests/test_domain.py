from __future__ import annotations

from trophic.domain.definition import Definition
from trophic.domain.layer import Layer
from trophic.domain.node import Node
from trophic.domain.project import Project
from trophic.domain.relationship import Operator, Relationship


def _seed():
    p = Project()
    layer = p.add_layer(Layer(name="Base"))
    a = p.add_node(Node(name="Person", layer_id=layer.id))
    b = p.add_node(Node(name="Job", layer_id=layer.id))
    income = p.add_definition(Definition(name="Income", node_id=a.id))
    anxiety = p.add_definition(Definition(name="Anxiety", node_id=a.id))
    job = p.add_definition(Definition(name="JobIntensity", node_id=b.id))
    return p, income, anxiety, job


def test_recompute_weights_counts_outbound_relationships():
    """Out-degree at node granularity: each node's weight = number of
    relationships originating from any of its definitions."""
    p, income, anxiety, job = _seed()
    p.add_relationship(Relationship(source=income.id, target=anxiety.id,
                                    operator=Operator.SUB, magnitude=1.0, period=1))
    p.add_relationship(Relationship(source=job.id, target=income.id,
                                    operator=Operator.ADD, magnitude=10.0, period=2))
    p.recompute_weights()
    person = next(n for n in p.nodes.values() if n.name == "Person")
    job_node = next(n for n in p.nodes.values() if n.name == "Job")
    # Income (on Person) sources 1 rel; JobIntensity (on Job) sources 1 rel.
    assert person.weight == 1.0
    assert job_node.weight == 1.0


def test_remove_definition_cascades_to_relationships():
    p, income, anxiety, _ = _seed()
    rel = p.add_relationship(Relationship(source=income.id, target=anxiety.id,
                                          operator=Operator.SUB, magnitude=1.0, period=1))
    p.remove_definition(income.id)
    assert rel.id not in p.relationships
