from __future__ import annotations

import time

from trophic.domain.project import Project
from trophic.vcs.objects import Commit, ProjectTree
from trophic.vcs.refs import Refs
from trophic.vcs.snapshot import apply_tree, project_to_tree
from trophic.vcs.store import ObjectStore


class Repo:
    """High-level Git-ish facade over the object store + refs.

    Vocabulary:
      - `commit(msg)` snapshots the live Project, advances HEAD's branch.
      - `branch(name)` creates a branch pointing at HEAD's commit.
      - `checkout(name)` switches HEAD's branch and restores the project to
        that branch's tip tree.
      - `log()` walks the commit DAG from HEAD to the root.

    No working-tree concept — the live Project *is* the working tree, and
    the canvas renders it directly. Index/staging is also elided: every
    commit is `commit -a` semantics."""

    DEFAULT_BRANCH = "main"

    def __init__(self, project: Project, root: str | None = None):
        self.project = project
        self.store = ObjectStore(root)
        self.refs = Refs(root)
        if not self.refs.branches() and self.refs.head_branch() == self.DEFAULT_BRANCH:
            # initial state: HEAD points at "main" but main has no commit yet
            pass

    # ---- queries -------------------------------------------------------
    def head_commit(self) -> str | None:
        return self.refs.head_commit()

    def current_branch(self) -> str | None:
        return self.refs.head_branch()

    def list_branches(self) -> dict[str, str]:
        return self.refs.branches()

    def get_commit(self, h: str) -> Commit:
        return Commit.from_payload(self.store.get(h))

    def get_tree(self, h: str) -> ProjectTree:
        return ProjectTree.from_payload(self.store.get(h))

    def log(self, head: str | None = None, *, limit: int = 200) -> list[tuple[str, Commit]]:
        """Linear walk back through first-parent. Returns (hash, Commit)
        pairs newest-first. Honors `limit` so a long history doesn't pin the
        UI thread."""
        out: list[tuple[str, Commit]] = []
        seen: set[str] = set()
        cursor = head if head is not None else self.head_commit()
        while cursor and cursor not in seen and len(out) < limit:
            seen.add(cursor)
            c = self.get_commit(cursor)
            out.append((cursor, c))
            cursor = c.parents[0] if c.parents else None
        return out

    # ---- write paths ---------------------------------------------------
    def commit(self, message: str, *, timestamp: float | None = None) -> str:
        """Snapshot the live project, write the tree+commit objects, and
        advance the current branch to point at the new commit."""
        tree = project_to_tree(self.project)
        tree_hash = self.store.put(tree.to_payload())
        parents: tuple[str, ...] = ()
        head_commit = self.head_commit()
        if head_commit is not None:
            parents = (head_commit,)
        commit = Commit(
            tree_hash=tree_hash,
            parents=parents,
            message=message,
            timestamp=timestamp if timestamp is not None else time.time(),
        )
        commit_hash = self.store.put(commit.to_payload())
        branch = self.refs.head_branch() or self.DEFAULT_BRANCH
        self.refs.set_branch(branch, commit_hash)
        if self.refs.head_branch() is None:
            self.refs.set_head_branch(branch)
        return commit_hash

    def branch(self, name: str, *, from_commit: str | None = None) -> None:
        """Create a branch. Defaults to current HEAD's commit. Errors if the
        branch already exists. Does *not* switch HEAD — caller chooses."""
        if name in self.refs.branches():
            raise ValueError(f"branch '{name}' already exists")
        commit = from_commit if from_commit is not None else self.head_commit()
        if commit is None:
            raise RuntimeError("cannot create a branch before the first commit")
        self.refs.set_branch(name, commit)

    def checkout(self, branch_name: str) -> None:
        """Move HEAD to `branch_name` and restore the project to that
        branch's tip tree. The caller is responsible for draining/publishing
        the events the snapshot apply enqueues — typically the UI shell."""
        commit_hash = self.refs.get_branch(branch_name)
        if commit_hash is None:
            raise KeyError(f"unknown branch '{branch_name}'")
        commit = self.get_commit(commit_hash)
        tree = self.get_tree(commit.tree_hash)
        apply_tree(self.project, tree)
        self.refs.set_head_branch(branch_name)
