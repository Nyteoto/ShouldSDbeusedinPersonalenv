from __future__ import annotations

import math
import sys
from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING

from trophic.domain.ids import DefinitionId, RelationshipId
from trophic.domain.relationship import Operator

if TYPE_CHECKING:
    from trophic.domain.project import Project


class LoopKind(str, Enum):
    """Classical SD distinction.

    REINFORCING: even number of negating edges around the cycle. The loop
                 amplifies perturbations (vicious / virtuous spirals).
    BALANCING:   odd number of negating edges. The loop counteracts
                 perturbations and pulls the system toward equilibrium.
    """

    REINFORCING = "R"
    BALANCING = "B"


@dataclass(frozen=True, slots=True)
class Loop:
    """One detected feedback loop.

    `definitions` is an ordered list of definition ids around the cycle (no
    repeat of the start node). `relationships` are the edges in the same
    order. `gain` is the loop product of (magnitude / period); a rough proxy
    for how strong the loop is at influencing system behavior."""

    kind: LoopKind
    definitions: tuple[DefinitionId, ...]
    relationships: tuple[RelationshipId, ...]
    gain: float


def _build_def_graph(project: Project) -> tuple[dict[DefinitionId, list[tuple[DefinitionId, RelationshipId]]], dict]:
    """Definition→Definition adjacency. Multi-edges are preserved because two
    different relationships between the same pair are different cycles."""
    adj: dict[DefinitionId, list[tuple[DefinitionId, RelationshipId]]] = {
        d: [] for d in project.definitions
    }
    rels = project.relationships
    for rel in rels.values():
        if rel.source in adj and rel.target in project.definitions:
            adj[rel.source].append((rel.target, rel.id))
    return adj, rels


def _tarjan_sccs(
    adj: dict[DefinitionId, list[tuple[DefinitionId, RelationshipId]]],
) -> list[list[DefinitionId]]:
    """Standard iterative Tarjan SCC. Iterative form so we don't blow the
    Python recursion limit on long chains."""
    index_counter = [0]
    stack: list[DefinitionId] = []
    on_stack: set[DefinitionId] = set()
    indices: dict[DefinitionId, int] = {}
    lowlink: dict[DefinitionId, int] = {}
    sccs: list[list[DefinitionId]] = []

    sys.setrecursionlimit(max(sys.getrecursionlimit(), 10000))

    def strongconnect_iter(root: DefinitionId) -> None:
        # work stack frames: (node, neighbor_iter, parent_or_None)
        work: list[tuple[DefinitionId, int]] = [(root, 0)]
        indices[root] = index_counter[0]
        lowlink[root] = index_counter[0]
        index_counter[0] += 1
        stack.append(root)
        on_stack.add(root)

        while work:
            node, i = work[-1]
            neighbors = adj.get(node, ())
            if i < len(neighbors):
                w, _ = neighbors[i]
                work[-1] = (node, i + 1)
                if w not in indices:
                    indices[w] = index_counter[0]
                    lowlink[w] = index_counter[0]
                    index_counter[0] += 1
                    stack.append(w)
                    on_stack.add(w)
                    work.append((w, 0))
                elif w in on_stack:
                    lowlink[node] = min(lowlink[node], indices[w])
            else:
                # done visiting node
                if lowlink[node] == indices[node]:
                    component: list[DefinitionId] = []
                    while True:
                        x = stack.pop()
                        on_stack.discard(x)
                        component.append(x)
                        if x == node:
                            break
                    sccs.append(component)
                work.pop()
                if work:
                    parent, _ = work[-1]
                    lowlink[parent] = min(lowlink[parent], lowlink[node])

    for v in adj:
        if v not in indices:
            strongconnect_iter(v)
    return sccs


def _find_cycles_in_scc(
    component: list[DefinitionId],
    adj: dict[DefinitionId, list[tuple[DefinitionId, RelationshipId]]],
    rels,
) -> list[Loop]:
    """Within an SCC of size > 1, enumerate simple cycles by DFS from each
    node, taking only edges that stay within the component, and reporting
    cycles in canonical (rotation-minimal) form to dedupe.

    For the V1 prototype this is fine — projects will have dozens of
    relationships, not thousands. If it ever matters, swap in Johnson's
    algorithm.
    """
    in_scc = set(component)
    found: dict[tuple[DefinitionId, ...], Loop] = {}

    def canonical(seq: list[DefinitionId]) -> tuple[DefinitionId, ...]:
        # rotate so the smallest id comes first → stable dedupe key
        i_min = min(range(len(seq)), key=lambda i: seq[i])
        return tuple(seq[i_min:] + seq[:i_min])

    def dfs(start: DefinitionId, current: DefinitionId, path: list[DefinitionId], rel_path: list[RelationshipId]) -> None:
        for nxt, rel_id in adj.get(current, ()):
            if nxt not in in_scc:
                continue
            if nxt == start and len(path) >= 1:
                key = canonical(path)
                if key not in found:
                    rel = rels[rel_id]
                    edges = rel_path + [rel_id]
                    # classify by sign parity
                    negs = sum(1 for r_id in edges if rels[r_id].operator is Operator.SUB)
                    kind = LoopKind.REINFORCING if negs % 2 == 0 else LoopKind.BALANCING
                    gain = 1.0
                    for r_id in edges:
                        r = rels[r_id]
                        gain *= abs(r.magnitude) / max(r.period, 1)
                    if math.isnan(gain) or math.isinf(gain):
                        gain = 0.0
                    found[key] = Loop(
                        kind=kind,
                        definitions=tuple(path),
                        relationships=tuple(edges),
                        gain=gain,
                    )
                continue
            if nxt in path:
                continue
            path.append(nxt)
            rel_path.append(rel_id)
            dfs(start, nxt, path, rel_path)
            path.pop()
            rel_path.pop()

    for start in component:
        dfs(start, start, [start], [])
    return list(found.values())


def find_loops(project: Project) -> list[Loop]:
    """Top-level: SCCs first, then enumerate simple cycles inside each SCC."""
    adj, rels = _build_def_graph(project)
    loops: list[Loop] = []
    for scc in _tarjan_sccs(adj):
        if len(scc) == 1:
            # self-loop only if a definition has an edge to itself
            v = scc[0]
            for nxt, rel_id in adj.get(v, ()):
                if nxt == v:
                    rel = rels[rel_id]
                    kind = LoopKind.REINFORCING if rel.operator is Operator.ADD else LoopKind.BALANCING
                    loops.append(
                        Loop(
                            kind=kind,
                            definitions=(v,),
                            relationships=(rel_id,),
                            gain=abs(rel.magnitude) / max(rel.period, 1),
                        )
                    )
            continue
        loops.extend(_find_cycles_in_scc(scc, adj, rels))
    return loops
