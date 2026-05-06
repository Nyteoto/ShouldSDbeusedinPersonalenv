from __future__ import annotations

from dataclasses import dataclass, field

from trophic.domain.events import DefinitionValueChanged
from trophic.domain.ids import DefinitionId, RelationshipId
from trophic.domain.project import Project
from trophic.domain.relationship import Operator, Relationship
from trophic.scenarios.trajectory import Trajectory
from trophic.simulation.engine import Engine
from trophic.vcs.snapshot import apply_tree, project_to_tree


@dataclass(slots=True)
class ScenarioOverride:
    """User-supplied changes to apply to the *forked* project before running.

    `set_values`:    map definition_id → new starting value.
    `tune_rels`:     map relationship_id → (operator, magnitude, period)
                     overrides; missing fields keep their previous value.
    `disable_rels`:  set of relationship_ids to remove entirely.
    """

    set_values: dict[DefinitionId, float] = field(default_factory=dict)
    tune_rels: dict[RelationshipId, tuple[Operator | None, float | None, int | None]] = field(default_factory=dict)
    disable_rels: set[RelationshipId] = field(default_factory=set)


@dataclass(slots=True)
class ScenarioResult:
    horizon: int
    trajectory: Trajectory


def _fork(project: Project) -> Project:
    """Pure-data clone via canonical tree round-trip. Avoids deep-copy
    pitfalls (events list, slots, etc.) and is the same code path as VCS
    checkout, so divergence between fork-for-scenario and
    fork-for-history-checkout is impossible."""
    tree = project_to_tree(project)
    fresh = Project(name=project.name, leverage_metric=project.leverage_metric)
    apply_tree(fresh, tree)
    fresh.drain_events()  # caller doesn't care about synthetic rebuild events
    return fresh


def _apply_overrides(project: Project, override: ScenarioOverride) -> None:
    for rid in override.disable_rels:
        project.remove_relationship(rid)
    for rid, (op, mag, per) in override.tune_rels.items():
        rel = project.relationships.get(rid)
        if rel is None:
            continue
        new_rel = Relationship(
            id=rel.id,
            source=rel.source,
            target=rel.target,
            operator=op if op is not None else rel.operator,
            magnitude=mag if mag is not None else rel.magnitude,
            period=per if per is not None else rel.period,
        )
        project.relationships[rid] = new_rel
    for did, val in override.set_values.items():
        if did in project.definitions:
            project.set_definition_value(did, val)
    project.drain_events()


def run_scenario(project: Project, override: ScenarioOverride, horizon: int) -> ScenarioResult:
    """Fork the project, apply overrides, simulate `horizon` ticks, and
    return a captured Trajectory. The original `project` is never mutated.

    Trajectory is recorded by subscribing the engine's event drain — the
    engine already emits `DefinitionValueChanged` with `tick` filled in."""
    fork = _fork(project)
    _apply_overrides(fork, override)

    initial = {d.id: d.value for d in fork.definitions.values()}
    series: dict[DefinitionId, list[tuple[int, float]]] = {}

    engine = Engine(fork)
    engine.start()
    fork.drain_events()  # engine.start can also push some

    for _ in range(horizon):
        events = engine.step()
        for e in events:
            if isinstance(e, DefinitionValueChanged):
                series.setdefault(e.definition_id, []).append((e.tick, e.value))

    return ScenarioResult(
        horizon=horizon, trajectory=Trajectory(horizon=horizon, initial=initial, series=series)
    )
