from __future__ import annotations

from trophic.codex.compiler import compile_source
from trophic.codex.diagnostics import Severity
from trophic.domain.definition import Definition
from trophic.domain.layer import Layer
from trophic.domain.node import Node
from trophic.domain.project import Project
from trophic.domain.relationship import Operator


def _seed_project():
    p = Project()
    layer = p.add_layer(Layer(name="Base"))
    person = p.add_node(Node(name="Person", layer_id=layer.id))
    job = p.add_node(Node(name="Job", layer_id=layer.id))
    p.add_definition(Definition(name="Income", node_id=person.id))
    p.add_definition(Definition(name="Anxiety", node_id=person.id))
    p.add_definition(Definition(name="JobIntensity", node_id=job.id))
    return p


def test_sugar_form_compiles():
    p = _seed_project()
    compiled, diags = compile_source("Income decreases Anxiety;", p)
    assert not [d for d in diags if d.severity is Severity.ERROR]
    assert len(compiled) == 1
    assert compiled[0].operator is Operator.SUB
    assert compiled[0].period == 1


def test_explicit_form_compiles():
    p = _seed_project()
    src = "JobIntensity increases (Income += 10000000, 10);"
    compiled, diags = compile_source(src, p)
    assert not [d for d in diags if d.severity is Severity.ERROR]
    assert len(compiled) == 1
    assert compiled[0].magnitude == 10000000.0
    assert compiled[0].period == 10


def test_unknown_identifier_diagnostic():
    p = _seed_project()
    _, diags = compile_source("Wage increases Anxiety;", p)
    assert any(d.severity is Severity.ERROR and "unknown" in d.message.lower() for d in diags)
