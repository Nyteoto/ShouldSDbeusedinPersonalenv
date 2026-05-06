from __future__ import annotations

from collections import defaultdict
from typing import TYPE_CHECKING

from trophic.domain.ids import NodeId

if TYPE_CHECKING:
    from trophic.domain.project import Project


def compute_out_degree(project: Project) -> dict[NodeId, float]:
    """Counts relationships whose *source* definition lives in each node.
    Aggregating to node granularity matches what the user sees on the canvas
    (the badge sits on the node, not on individual tags)."""
    out: dict[NodeId, float] = defaultdict(float)
    for rel in project.relationships.values():
        src = project.definitions.get(rel.source)
        if src is None:
            continue
        out[src.node_id] += 1.0
    return dict(out)


def compute_influence_rank(
    project: Project,
    *,
    decay: float = 0.5,
    iterations: int = 32,
    tol: float = 1e-6,
) -> dict[NodeId, float]:
    """Katz-like iterated influence at *node* granularity.

    Builds a node→node weighted adjacency where each relationship contributes
    `magnitude / period` (effective "rate") to the edge from source-node to
    target-node. Then iterates `r = 1 + decay * Aᵀ r` until convergence.

    Why Katz instead of pure PageRank: PageRank's column-stochastic
    normalization throws away absolute fan-out, but for "leverage" we *want*
    nodes that affect many things to score higher in absolute terms, not
    relative-to-degree. Katz preserves that.
    """
    nodes = list(project.nodes.keys())
    if not nodes:
        return {}
    idx = {nid: i for i, nid in enumerate(nodes)}

    # weighted adjacency: A[u][v] = sum of magnitude/period for u→v
    adj: dict[int, dict[int, float]] = defaultdict(lambda: defaultdict(float))
    for rel in project.relationships.values():
        src_def = project.definitions.get(rel.source)
        tgt_def = project.definitions.get(rel.target)
        if src_def is None or tgt_def is None:
            continue
        u = idx[src_def.node_id]
        v = idx[tgt_def.node_id]
        if u == v:
            continue  # self-loops don't propagate "outward"
        weight = abs(rel.magnitude) / max(rel.period, 1)
        adj[u][v] += weight

    n = len(nodes)
    rank = [1.0] * n
    # Broadcast iteration: r_u = 1 + decay * sum_{u→v} w(u,v) * r_v
    # i.e., a node's leverage is high if it points at high-leverage nodes.
    # This is alpha-centrality on the *reversed* edge direction, which is
    # the right semantics for "perturbing this node propagates outward".
    for _ in range(iterations):
        new_rank = [1.0] * n
        for u, neigh in adj.items():
            acc = 0.0
            for v, w in neigh.items():
                acc += w * rank[v]
            new_rank[u] += decay * acc
        delta = max(abs(new_rank[i] - rank[i]) for i in range(n))
        rank = new_rank
        if delta < tol:
            break

    return {nodes[i]: rank[i] for i in range(n)}
