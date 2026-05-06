from __future__ import annotations

import json
from pathlib import Path


class Refs:
    """Branch refs and HEAD. In-memory by default, optionally synced to
    `<root>/.trophic/refs/heads/<branch>` and `<root>/.trophic/HEAD`.

    HEAD format: `ref: <branch>` (symbolic) or a raw commit hash (detached).
    For V1 only symbolic HEADs are produced from commands."""

    def __init__(self, root: str | None = None):
        self._heads: dict[str, str] = {}
        self._head: str = "ref: main"
        self._root: Path | None = Path(root) if root else None
        if self._root is not None:
            (self._root / ".trophic" / "refs" / "heads").mkdir(parents=True, exist_ok=True)
            self._load()
            # Always materialize HEAD on disk so a fresh repo has the file
            # even before the first commit.
            self._persist_head()

    # ---- branch ops ----------------------------------------------------
    def set_branch(self, name: str, commit_hash: str) -> None:
        self._heads[name] = commit_hash
        self._persist_branch(name)

    def get_branch(self, name: str) -> str | None:
        return self._heads.get(name)

    def branches(self) -> dict[str, str]:
        return dict(self._heads)

    def delete_branch(self, name: str) -> None:
        self._heads.pop(name, None)
        if self._root is not None:
            p = self._root / ".trophic" / "refs" / "heads" / name
            if p.exists():
                p.unlink()

    # ---- HEAD ----------------------------------------------------------
    def head(self) -> str:
        return self._head

    def head_branch(self) -> str | None:
        if self._head.startswith("ref: "):
            return self._head[5:]
        return None

    def head_commit(self) -> str | None:
        b = self.head_branch()
        if b is None:
            return self._head or None
        return self._heads.get(b)

    def set_head_branch(self, name: str) -> None:
        self._head = f"ref: {name}"
        self._persist_head()

    def set_head_detached(self, commit_hash: str) -> None:
        self._head = commit_hash
        self._persist_head()

    # ---- persistence ---------------------------------------------------
    def _persist_branch(self, name: str) -> None:
        if self._root is None:
            return
        p = self._root / ".trophic" / "refs" / "heads" / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(self._heads[name], encoding="utf-8")

    def _persist_head(self) -> None:
        if self._root is None:
            return
        (self._root / ".trophic" / "HEAD").write_text(self._head, encoding="utf-8")

    def _load(self) -> None:
        assert self._root is not None
        head_p = self._root / ".trophic" / "HEAD"
        if head_p.exists():
            self._head = head_p.read_text(encoding="utf-8").strip()
        heads_dir = self._root / ".trophic" / "refs" / "heads"
        if heads_dir.exists():
            for f in heads_dir.iterdir():
                if f.is_file():
                    self._heads[f.name] = f.read_text(encoding="utf-8").strip()
