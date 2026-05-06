from __future__ import annotations

from trophic.analytics.leverage import compute_influence_rank, compute_out_degree
from trophic.domain.definition import Definition
from trophic.domain.layer import Layer
from trophic.domain.node import Node
from trophic.domain.project import LeverageMetric, Project
from trophic.domain.relationship import Operator, Relationship


def _project_chain():
    """Income → Anxiety; Income → Mood. Income has out-degree 2."""
    p = Project()
    layer = p.add_layer(Layer(name="Base"))
    person = p.add_node(Node(name="Person", layer_id=layer.id))
    other = p.add_node(Node(name="Other", layer_id=layer.id))
    income = p.add_definition(Definition(name="Income", node_id=person.id))
    anxiety = p.add_definition(Definition(name="Anxiety", node_id=other.id))
    mood = p.add_definition(Definition(name="Mood", node_id=other.id))
    p.add_relationship(Relationship(source=income.id, target=anxiety.id,
                                    operator=Operator.SUB, magnitude=1.0, period=1))
    p.add_relationship(Relationship(source=income.id, target=mood.id,
                                    operator=Operator.ADD, magnitude=1.0, period=1))
    return p, person, other, income


def test_out_degree_aggregates_at_node():
    p, person, other, _ = _project_chain()
    scores = compute_out_degree(p)
    assert scores[person.id] == 2.0
    assert scores.get(other.id, 0.0) == 0.0


def test_recompute_weights_uses_metric():
    p, person, other, _ = _project_chain()
    p.recompute_weights()
    assert p.nodes[person.id].weight == 2.0
    p.leverage_metric = LeverageMetric.INFLUENCE
    p.recompute_weights()
    # influence: person has fan-out, other has none
    assert p.nodes[person.id].weight > p.nodes[other.id].weight


def test_influence_rank_decays():
    p = Project()
    layer = p.add_layer(Layer(name="Base"))
    a = p.add_node(Node(name="A", layer_id=layer.id))
    b = p.add_node(Node(name="B", layer_id=layer.id))
    c = p.add_node(Node(name="C", layer_id=layer.id))
    da = p.add_definition(Definition(name="da", node_id=a.id))
    db = p.add_definition(Definition(name="db", node_id=b.id))
    dc = p.add_definition(Definition(name="dc", node_id=c.id))
    p.add_relationship(Relationship(source=da.id, target=db.id,
                                    operator=Operator.ADD, magnitude=1.0, period=1))
    p.add_relationship(Relationship(source=db.id, target=dc.id,
                                    operator=Operator.ADD, magnitude=1.0, period=1))
    scores = compute_influence_rank(p)
    # A reaches B and C (transitively) → strictly greater than B which only reaches C
    assert scores[a.id] > scores[b.id] > scores[c.id]
