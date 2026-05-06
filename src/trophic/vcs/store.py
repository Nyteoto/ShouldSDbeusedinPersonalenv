from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from trophic.vcs.hashing import canonical_bytes, sha256_hex


class ObjectStore:
    """Content-addressed key-value store. In-memory dict + optional disk
    persistence under `<root>/.trophic/objects/<hh>/<rest>` mirroring git's
    fan-out scheme. Identical content is stored once."""

    def __init__(self, root: str | None = None):
        self._mem: dict[str, bytes] = {}
        self._root: Path | None = Path(root) if root else None
        if self._root is not None:
            (self._root / ".trophic" / "objects").mkdir(parents=True, exist_ok=True)

    def put(self, payload: Any) -> str:
        data = canonical_bytes(payload)
        h = sha256_hex(payload)
        if h not in self._mem:
            self._mem[h] = data
            if self._root is not None:
                self._write_disk(h, data)
        return h

    def get(self, h: str) -> dict[str, Any]:
        if h in self._mem:
            return json.loads(self._mem[h].decode("utf-8"))
        if self._root is not None:
            p = self._path(h)
            if p.exists():
                data = p.read_bytes()
                self._mem[h] = data
                return json.loads(data.decode("utf-8"))
        raise KeyError(f"unknown object {h}")

    def has(self, h: str) -> bool:
        if h in self._mem:
            return True
        if self._root is not None and self._path(h).exists():
            return True
        return False

    # ---- disk helpers ---------------------------------------------------
    def _path(self, h: str) -> Path:
        assert self._root is not None
        return self._root / ".trophic" / "objects" / h[:2] / h[2:]

    def _write_disk(self, h: str, data: bytes) -> None:
        p = self._path(h)
        p.parent.mkdir(parents=True, exist_ok=True)
        if not p.exists():
            tmp = p.with_suffix(".tmp")
            tmp.write_bytes(data)
            os.replace(tmp, p)
