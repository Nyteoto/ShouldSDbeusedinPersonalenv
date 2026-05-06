from __future__ import annotations

from dataclasses import dataclass, field

from trophic.domain.ids import DefinitionId


@dataclass(slots=True)
class Trajectory:
    """Per-definition timeseries. Sparse: only ticks where the value
    changed. Add `start_value` so the renderer can extend horizontally
    between events without reconstructing state."""

    horizon: int  # number of ticks the run covered (inclusive of tick 0)
    initial: dict[DefinitionId, float] = field(default_factory=dict)
    series: dict[DefinitionId, list[tuple[int, float]]] = field(default_factory=dict)

    def value_at(self, def_id: DefinitionId, tick: int) -> float:
        """Returns the value of `def_id` at `tick`, walking forward through
        recorded changes (zero-order hold)."""
        v = self.initial.get(def_id, 0.0)
        for t, val in self.series.get(def_id, ()):
            if t > tick:
                break
            v = val
        return v

    def all_definitions(self) -> set[DefinitionId]:
        return set(self.initial.keys()) | set(self.series.keys())


@dataclass(slots=True)
class TrajectoryDiff:
    """Per-definition delta over the run horizon: end values + per-tick
    sample of the difference at fixed sample points so the line chart can
    plot baseline vs counterfactual without storing full trajectories."""

    horizon: int
    samples: int
    per_definition: dict[DefinitionId, dict[str, list[float]]]
    # per_definition[id] = {"baseline": [...samples], "counter": [...samples]}


def diff_trajectories(
    baseline: Trajectory,
    counter: Trajectory,
    *,
    samples: int = 64,
) -> TrajectoryDiff:
    """Resample both trajectories at `samples` evenly spaced ticks and pair
    them up for plotting. The horizons may differ; we sample over the shared
    prefix `min(b.horizon, c.horizon)`."""
    horizon = max(0, min(baseline.horizon, counter.horizon))
    samples = max(2, samples)
    sample_points = [int(i * horizon / (samples - 1)) for i in range(samples)] if horizon > 0 else [0] * samples

    keys = baseline.all_definitions() | counter.all_definitions()
    out: dict[DefinitionId, dict[str, list[float]]] = {}
    for k in keys:
        b = [baseline.value_at(k, t) for t in sample_points]
        c = [counter.value_at(k, t) for t in sample_points]
        out[k] = {"baseline": b, "counter": c}
    return TrajectoryDiff(horizon=horizon, samples=samples, per_definition=out)
