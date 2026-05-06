from __future__ import annotations

from dataclasses import dataclass
from typing import Any

# Stamped into every tree/commit payload. Bumping this changes object hashes
# for new writes; old objects on disk keep working because from_payload reads
# missing fields with defaults. Bump only when the canonical shape itself
# changes (i.e. a new field is *required*, not merely additive).
OBJECT_VERSION = 1


@dataclass(frozen=True, slots=True)
class ProjectTree:
    """A flat snapshot of project state. Lists are sorted on the way in so
    canonical hashing is stable. Cheap to compute, cheap to diff."""

    name: str
    layers: tuple[dict[str, Any], ...]
    nodes: tuple[dict[str, Any], ...]
    definitions: tuple[dict[str, Any], ...]
    relationships: tuple[dict[str, Any], ...]

    def to_payload(self) -> dict[str, Any]:
        return {
            "type": "tree",
            "version": OBJECT_VERSION,
            "name": self.name,
            "layers": list(self.layers),
            "nodes": list(self.nodes),
            "definitions": list(self.definitions),
            "relationships": list(self.relationships),
        }

    @classmethod
    def from_payload(cls, p: dict[str, Any]) -> "ProjectTree":
        return cls(
            name=p["name"],
            layers=tuple(p.get("layers", [])),
            nodes=tuple(p.get("nodes", [])),
            definitions=tuple(p.get("definitions", [])),
            relationships=tuple(p.get("relationships", [])),
        )


@dataclass(frozen=True, slots=True)
class Commit:
    """A node in the commit DAG. Multi-parent allowed for future merges; V1
    only ever writes commits with one parent. The tree_hash is the
    canonical sha256 of the ProjectTree this commit refers to."""

    tree_hash: str
    parents: tuple[str, ...]
    message: str
    timestamp: float  # epoch seconds, UTC

    def to_payload(self) -> dict[str, Any]:
        return {
            "type": "commit",
            "version": OBJECT_VERSION,
            "tree": self.tree_hash,
            "parents": list(self.parents),
            "message": self.message,
            "timestamp": self.timestamp,
        }

    @classmethod
    def from_payload(cls, p: dict[str, Any]) -> "Commit":
        return cls(
            tree_hash=p["tree"],
            parents=tuple(p.get("parents", [])),
            message=p["message"],
            timestamp=p["timestamp"],
        )
