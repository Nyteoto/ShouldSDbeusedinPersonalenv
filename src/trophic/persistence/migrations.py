from __future__ import annotations

from typing import Callable

# Registry of forward migrations: key N means "convert a v{N} payload to
# v{N+1}". Migrations chain — load runs them in order from the file's
# schema up to the current SCHEMA_VERSION. Backwards compat is maintained
# by *never deleting a migration*: once shipped, the rung stays.
_MIGRATIONS: dict[int, Callable[[dict], dict]] = {}


def migration(from_version: int) -> Callable[[Callable[[dict], dict]], Callable[[dict], dict]]:
    """Decorator. The wrapped function receives the raw dict at v{from_version}
    and must return a dict at v{from_version+1} with `schema` bumped."""
    def deco(fn: Callable[[dict], dict]) -> Callable[[dict], dict]:
        if from_version in _MIGRATIONS:
            raise RuntimeError(f"duplicate migration from v{from_version}")
        _MIGRATIONS[from_version] = fn
        return fn
    return deco


def migrate(data: dict, target: int) -> dict:
    """Walk the chain. Raises if a rung is missing — that's an unshipped
    migration, which is a bug we want loud, not silent."""
    cur = int(data.get("schema", 1))
    if cur > target:
        raise ValueError(f"file schema v{cur} is newer than this build (v{target})")
    while cur < target:
        if cur not in _MIGRATIONS:
            raise ValueError(f"no migration registered from v{cur}")
        data = _MIGRATIONS[cur](data)
        cur = int(data.get("schema", cur + 1))
    return data


# Example placeholder for the day v2 lands — left here as a template, not
# active until SCHEMA_VERSION moves:
#
# @migration(1)
# def _v1_to_v2(d: dict) -> dict:
#     for n in d.get("nodes", []):
#         n.setdefault("color", "#7aa2ff")
#     d["schema"] = 2
#     return d
