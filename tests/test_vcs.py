from __future__ import annotations

import os

from trophic.domain.definition import Definition
from trophic.domain.layer import Layer
from trophic.domain.node import Node
from trophic.domain.project import Project
from trophic.domain.relationship import Operator, Relationship
from trophic.vcs.diff import diff_projects
from trophic.vcs.repo import Repo
from trophic.vcs.snapshot import project_to_tree


def _seed_project():
    p = Project(name="Demo")
    layer = p.add_layer(Layer(name="Base"))
    n = p.add_node(Node(name="Person", layer_id=layer.id))
    income = p.add_definition(Definition(name="Income", node_id=n.id, value=10.0))
    anxiety = p.add_definition(Definition(name="Anxiety", node_id=n.id, value=100.0))
    p.add_relationship(Relationship(source=income.id, target=anxiety.id,
                                    operator=Operator.SUB, magnitude=1.0, period=1))
    p.recompute_weights()
    p.drain_events()
    return p, income, anxiety


def test_commit_branch_checkout_round_trip(tmp_path):
    p, income, anxiety = _seed_project()
    repo = Repo(p, root=str(tmp_path))
    h1 = repo.commit("initial")
    repo.branch("alt")
    p.set_definition_value(income.id, 50.0)
    p.drain_events()
    h2 = repo.commit("raise income on main")

    assert h1 != h2
    assert repo.head_commit() == h2
    assert repo.list_branches()["main"] == h2
    assert repo.list_branches()["alt"] == h1

    repo.checkout("alt")
    p.drain_events()
    assert p.definitions[income.id].value == 10.0
    repo.checkout("main")
    p.drain_events()
    assert p.definitions[income.id].value == 50.0


def test_identical_state_hashes_equal(tmp_path):
    p1, *_ = _seed_project()
    p2, *_ = _seed_project()
    # different instances, but the *content* is different (uuids differ)
    assert project_to_tree(p1) != project_to_tree(p2)
    # same instance committed twice with no changes → same tree hash
    repo = Repo(p1, root=str(tmp_path))
    h1 = repo.commit("a")
    h2 = repo.commit("b")
    c1 = repo.get_commit(h1)
    c2 = repo.get_commit(h2)
    assert c1.tree_hash == c2.tree_hash  # identical state, identical tree


def test_disk_persistence(tmp_path):
    p, income, _ = _seed_project()
    repo = Repo(p, root=str(tmp_path))
    repo.commit("initial")
    p.set_definition_value(income.id, 999.0)
    p.drain_events()
    repo.commit("change")

    # verify disk artefacts
    assert (tmp_path / ".trophic" / "HEAD").exists()
    assert (tmp_path / ".trophic" / "refs" / "heads" / "main").exists()
    objects_dir = tmp_path / ".trophic" / "objects"
    assert any(objects_dir.iterdir())


def test_semantic_diff_detects_retarget_and_tune(tmp_path):
    p, income, anxiety = _seed_project()
    # add another def to retarget to
    n = next(iter(p.nodes.values()))
    mood = p.add_definition(Definition(name="Mood", node_id=n.id, value=0.0))
    p.drain_events()
    repo = Repo(p, root=str(tmp_path))
    repo.commit("v1")
    base_tree = project_to_tree(p)

    rel_id = next(iter(p.relationships))
    old_rel = p.relationships[rel_id]
    p.relationships[rel_id] = Relationship(
        id=rel_id, source=old_rel.source, target=mood.id,
        operator=old_rel.operator, magnitude=old_rel.magnitude, period=old_rel.period,
    )
    new_tree = project_to_tree(p)

    d = diff_projects(base_tree, new_tree)
    assert len(d.relationships_retargeted) == 1
    assert not d.relationships_added
    assert not d.relationships_removed
