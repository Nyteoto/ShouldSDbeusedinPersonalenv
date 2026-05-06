from __future__ import annotations

from trophic.domain.definition import Definition
from trophic.domain.layer import Layer
from trophic.domain.node import Node
from trophic.domain.project import Project
from trophic.domain.relationship import Operator, Relationship
from trophic.scenarios.runner import ScenarioOverride, run_scenario
from trophic.scenarios.trajectory import diff_trajectories


def _seed():
    p = Project()
    layer = p.add_layer(Layer(name="Base"))
    n = p.add_node(Node(name="Person", layer_id=layer.id))
    income = p.add_definition(Definition(name="Income", node_id=n.id, value=0.0))
    anxiety = p.add_definition(Definition(name="Anxiety", node_id=n.id, value=100.0))
    rel = p.add_relationship(Relationship(source=income.id, target=anxiety.id,
                                          operator=Operator.SUB, magnitude=1.0, period=2))
    p.drain_events()
    return p, income, anxiety, rel


def test_scenario_does_not_mutate_original():
    p, income, anxiety, _ = _seed()
    before = p.definitions[anxiety.id].value
    override = ScenarioOverride(set_values={income.id: 5.0})
    run_scenario(p, override, horizon=10)
    assert p.definitions[anxiety.id].value == before
    assert p.definitions[income.id].value == 0.0


def test_scenario_records_trajectory():
    p, income, anxiety, _ = _seed()
    res = run_scenario(p, ScenarioOverride(set_values={income.id: 5.0}), horizon=10)
    series = res.trajectory.series.get(anxiety.id, [])
    # anxiety fires at ticks 2,4,6,8,10 → 5 changes
    assert len(series) == 5
    assert res.trajectory.value_at(anxiety.id, 10) == 95.0


def test_trajectory_diff_distinguishes_branches():
    p, income, anxiety, _ = _seed()
    base = run_scenario(p, ScenarioOverride(), horizon=10)
    counter = run_scenario(p, ScenarioOverride(disable_rels={next(iter(p.relationships))}), horizon=10)
    d = diff_trajectories(base.trajectory, counter.trajectory, samples=11)
    plot = d.per_definition[anxiety.id]
    # baseline drops, counterfactual stays put
    assert plot["baseline"][-1] < plot["counter"][-1]
    assert plot["counter"][-1] == plot["counter"][0] == 100.0
