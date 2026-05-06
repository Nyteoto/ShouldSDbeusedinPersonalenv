from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from trophic.vcs.objects import ProjectTree


@dataclass(slots=True)
class GraphDiff:
    """Categorized changes between two ProjectTrees. The lists hold the raw
    payload dicts (and the previous one for changes) so the UI can render
    side-by-side without consulting the trees again."""

    layers_added: list[dict[str, Any]] = field(default_factory=list)
    layers_removed: list[dict[str, Any]] = field(default_factory=list)
    layers_changed: list[tuple[dict[str, Any], dict[str, Any]]] = field(default_factory=list)

    nodes_added: list[dict[str, Any]] = field(default_factory=list)
    nodes_removed: list[dict[str, Any]] = field(default_factory=list)
    nodes_renamed: list[tuple[dict[str, Any], dict[str, Any]]] = field(default_factory=list)
    nodes_moved: list[tuple[dict[str, Any], dict[str, Any]]] = field(default_factory=list)

    definitions_added: list[dict[str, Any]] = field(default_factory=list)
    definitions_removed: list[dict[str, Any]] = field(default_factory=list)
    definitions_renamed: list[tuple[dict[str, Any], dict[str, Any]]] = field(default_factory=list)
    definition_values_changed: list[tuple[dict[str, Any], dict[str, Any]]] = field(default_factory=list)

    relationships_added: list[dict[str, Any]] = field(default_factory=list)
    relationships_removed: list[dict[str, Any]] = field(default_factory=list)
    relationships_retargeted: list[tuple[dict[str, Any], dict[str, Any]]] = field(default_factory=list)
    relationships_tuned: list[tuple[dict[str, Any], dict[str, Any]]] = field(default_factory=list)

    def is_empty(self) -> bool:
        return not any(
            (
                self.layers_added,
                self.layers_removed,
                self.layers_changed,
                self.nodes_added,
                self.nodes_removed,
                self.nodes_renamed,
                self.nodes_moved,
                self.definitions_added,
                self.definitions_removed,
                self.definitions_renamed,
                self.definition_values_changed,
                self.relationships_added,
                self.relationships_removed,
                self.relationships_retargeted,
                self.relationships_tuned,
            )
        )

    def summary(self) -> str:
        parts = []
        for label, lst in [
            ("+nodes", self.nodes_added), ("-nodes", self.nodes_removed),
            ("+defs", self.definitions_added), ("-defs", self.definitions_removed),
            ("+rels", self.relationships_added), ("-rels", self.relationships_removed),
            ("retargeted", self.relationships_retargeted), ("tuned", self.relationships_tuned),
            ("renamed_defs", self.definitions_renamed), ("renamed_nodes", self.nodes_renamed),
            ("moved", self.nodes_moved),
        ]:
            if lst:
                parts.append(f"{label}={len(lst)}")
        return ", ".join(parts) or "no changes"


def _index(items, key="id") -> dict:
    return {it[key]: it for it in items}


def diff_projects(old: ProjectTree, new: ProjectTree) -> GraphDiff:
    """Pairwise id-keyed diff. Identity is preserved across commits because
    domain ids are uuid4 and never reused, so renames/moves are tracked as
    `changed` rather than `removed+added`. The split between
    `relationships_retargeted` (source/target changed) and `_tuned`
    (magnitude/period/operator changed) makes the UI simpler."""
    diff = GraphDiff()

    # ---- layers --------------------------------------------------------
    old_l = _index(old.layers)
    new_l = _index(new.layers)
    for lid, l in new_l.items():
        if lid not in old_l:
            diff.layers_added.append(l)
        elif old_l[lid] != l:
            diff.layers_changed.append((old_l[lid], l))
    for lid, l in old_l.items():
        if lid not in new_l:
            diff.layers_removed.append(l)

    # ---- nodes ---------------------------------------------------------
    old_n = _index(old.nodes)
    new_n = _index(new.nodes)
    for nid, n in new_n.items():
        prev = old_n.get(nid)
        if prev is None:
            diff.nodes_added.append(n)
            continue
        if prev["name"] != n["name"]:
            diff.nodes_renamed.append((prev, n))
        if (prev["x"], prev["y"]) != (n["x"], n["y"]) or prev["layer_id"] != n["layer_id"]:
            diff.nodes_moved.append((prev, n))
    for nid, n in old_n.items():
        if nid not in new_n:
            diff.nodes_removed.append(n)

    # ---- definitions ---------------------------------------------------
    old_d = _index(old.definitions)
    new_d = _index(new.definitions)
    for did, d in new_d.items():
        prev = old_d.get(did)
        if prev is None:
            diff.definitions_added.append(d)
            continue
        if prev["name"] != d["name"]:
            diff.definitions_renamed.append((prev, d))
        if prev["value"] != d["value"]:
            diff.definition_values_changed.append((prev, d))
    for did, d in old_d.items():
        if did not in new_d:
            diff.definitions_removed.append(d)

    # ---- relationships -------------------------------------------------
    old_r = _index(old.relationships)
    new_r = _index(new.relationships)
    for rid, r in new_r.items():
        prev = old_r.get(rid)
        if prev is None:
            diff.relationships_added.append(r)
            continue
        retargeted = prev["source"] != r["source"] or prev["target"] != r["target"]
        tuned = (
            prev["operator"] != r["operator"]
            or prev["magnitude"] != r["magnitude"]
            or prev["period"] != r["period"]
        )
        if retargeted:
            diff.relationships_retargeted.append((prev, r))
        if tuned and not retargeted:
            diff.relationships_tuned.append((prev, r))
    for rid, r in old_r.items():
        if rid not in new_r:
            diff.relationships_removed.append(r)

    return diff
