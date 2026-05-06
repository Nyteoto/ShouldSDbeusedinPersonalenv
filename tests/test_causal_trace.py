from __future__ import annotations

from trophic.analytics.causal_trace import CausalLog, backtrace
from trophic.domain.definition import Definition
from trophic.domain.layer import Layer
from trophic.domain.node import Node
from trophic.domain.project import Project
from trophic.domain.relationship import Operator, Relationship
from trophic.simulation.engine import Engine


def test_backtrace_walks_through_cause_chain():
    p = Project()
    layer = p.add_layer(Layer(name="Base"))
    n = p.add_node(Node(name="N", layer_id=layer.id))
    a = p.add_definition(Definition(name="A", node_id=n.id, value=5.0))
    b = p.add_definition(Definition(name="B", node_id=n.id, value=0.0))
    c = p.add_definition(Definition(name="C", node_id=n.id, value=0.0))
    p.add_relationship(Relationship(source=a.id, target=b.id,
                                    operator=Operator.ADD, magnitude=2.0, period=1))
    p.add_relationship(Relationship(source=b.id, target=c.id,
                                    operator=Operator.ADD, magnitude=3.0, period=1))
    engine = Engine(p)
    engine.start()
    log = CausalLog()
    log.consume(p.drain_events())
    for _ in range(4):
        log.consume(engine.step())

    steps = backtrace(log, p.relationships, c.id)
    # most recent C-write first, then a B-write that caused it
    assert steps[0].definition == c.id
    assert steps[0].cause is not None
    assert any(s.definition == b.id for s in steps)
