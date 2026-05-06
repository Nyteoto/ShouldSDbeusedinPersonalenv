from __future__ import annotations

from trophic.analytics.loops import LoopKind, find_loops
from trophic.domain.definition import Definition
from trophic.domain.layer import Layer
from trophic.domain.node import Node
from trophic.domain.project import Project
from trophic.domain.relationship import Operator, Relationship


def _seed():
    p = Project()
    layer = p.add_layer(Layer(name="Base"))
    n = p.add_node(Node(name="N", layer_id=layer.id))
    a = p.add_definition(Definition(name="A", node_id=n.id))
    b = p.add_definition(Definition(name="B", node_id=n.id))
    c = p.add_definition(Definition(name="C", node_id=n.id))
    return p, a, b, c


def test_acyclic_finds_no_loops():
    p, a, b, c = _seed()
    p.add_relationship(Relationship(source=a.id, target=b.id, operator=Operator.ADD, magnitude=1.0, period=1))
    p.add_relationship(Relationship(source=b.id, target=c.id, operator=Operator.ADD, magnitude=1.0, period=1))
    assert find_loops(p) == []


def test_two_node_balancing_loop():
    """A increases B, B decreases A → odd negation count → balancing."""
    p, a, b, _ = _seed()
    p.add_relationship(Relationship(source=a.id, target=b.id, operator=Operator.ADD, magnitude=1.0, period=1))
    p.add_relationship(Relationship(source=b.id, target=a.id, operator=Operator.SUB, magnitude=1.0, period=1))
    loops = find_loops(p)
    assert len(loops) == 1
    assert loops[0].kind is LoopKind.BALANCING
    assert set(loops[0].definitions) == {a.id, b.id}


def test_two_node_reinforcing_loop():
    """A increases B, B increases A → zero negations → reinforcing."""
    p, a, b, _ = _seed()
    p.add_relationship(Relationship(source=a.id, target=b.id, operator=Operator.ADD, magnitude=2.0, period=1))
    p.add_relationship(Relationship(source=b.id, target=a.id, operator=Operator.ADD, magnitude=3.0, period=2))
    loops = find_loops(p)
    assert len(loops) == 1
    assert loops[0].kind is LoopKind.REINFORCING
    # gain is product of |magnitude|/period: 2/1 * 3/2 = 3.0
    assert abs(loops[0].gain - 3.0) < 1e-9


def test_three_node_cycle_two_negs_is_reinforcing():
    p, a, b, c = _seed()
    p.add_relationship(Relationship(source=a.id, target=b.id, operator=Operator.SUB, magnitude=1.0, period=1))
    p.add_relationship(Relationship(source=b.id, target=c.id, operator=Operator.SUB, magnitude=1.0, period=1))
    p.add_relationship(Relationship(source=c.id, target=a.id, operator=Operator.ADD, magnitude=1.0, period=1))
    loops = find_loops(p)
    assert len(loops) == 1
    assert loops[0].kind is LoopKind.REINFORCING
