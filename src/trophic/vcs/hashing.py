from __future__ import annotations

import hashlib
import json
from typing import Any


def canonical_bytes(payload: Any) -> bytes:
    """Deterministic canonical encoding used by the object store. Sorted
    keys, no whitespace, ascii-escaped — this guarantees a project that's
    structurally identical hashes to the same bytes regardless of insertion
    order. Floats use Python's repr via json which is platform-stable for
    finite values, which is enough for V1."""
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")


def sha256_hex(payload: Any) -> str:
    return hashlib.sha256(canonical_bytes(payload)).hexdigest()
