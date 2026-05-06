from __future__ import annotations

from trophic.domain.definition import Definition
from trophic.domain.layer import Layer
from trophic.domain.node import Node
from trophic.domain.project import Project
from trophic.domain.relationship import Operator, Relationship
from trophic.simulation.engine import Engine


def test_engine_applies_relationships_periodically():
    p = Project()
    layer = p.add_layer(Layer(name="Base"))
    person = p.add_node(Node(name="Person", layer_id=layer.id))
    income = p.add_definition(Definition(name="Income", node_id=person.id, value=0.0))
    anxiety = p.add_definition(Definition(name="Anxiety", node_id=person.id, value=100.0))
    p.add_relationship(Relationship(source=income.id, target=anxiety.id,
                                    operator=Operator.SUB, magnitude=5.0, period=2))

    engine = Engine(p)
    engine.start()
    engine.step_many(6)  # ticks 1..6 → fires at 2, 4, 6 → -15
    assert anxiety.value == 85.0


def test_scheduler_is_deterministic_for_simultaneous_events():
    p = Project()
    layer = p.add_layer(Layer(name="Base"))
    n = p.add_node(Node(name="N", layer_id=layer.id))
    a = p.add_definition(Definition(name="A", node_id=n.id, value=0.0))
    b = p.add_definition(Definition(name="B", node_id=n.id, value=0.0))
    p.add_relationship(Relationship(source=a.id, target=b.id,
                                    operator=Operator.ADD, magnitude=1.0, period=1))
    p.add_relationship(Relationship(source=a.id, target=b.id,
                                    operator=Operator.ADD, magnitude=2.0, period=1))
    engine = Engine(p)
    engine.start()
    engine.step_many(3)
    assert b.value == 9.0  # (1+2) * 3 ticks
