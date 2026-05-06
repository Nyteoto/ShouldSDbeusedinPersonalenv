from __future__ import annotations

from pathlib import Path

import pytest

from trophic.persistence.migrations import _MIGRATIONS, migrate, migration
from trophic.persistence.serialization import SCHEMA_VERSION, load_project

FIXTURES = Path(__file__).parent / "fixtures"


def test_v1_fixture_loads_under_current_schema():
    """The single most important test in the file. If this breaks, dev has
    silently changed v1's understanding of v1 data — never ship that build."""
    project = load_project(str(FIXTURES / "v1" / "sample.trophic.json"))
    assert project.name == "v1 Fixture"
    assert len(project.layers) == 1
    assert len(project.nodes) == 1
    assert len(project.definitions) == 2
    assert len(project.relationships) == 1
    income = next(d for d in project.definitions.values() if d.name == "Income")
    assert income.value == 10.0


def test_migrate_is_noop_when_already_at_target():
    out = migrate({"schema": SCHEMA_VERSION, "payload": "x"}, SCHEMA_VERSION)
    assert out["payload"] == "x"


def test_migrate_walks_chain(monkeypatch):
    """Register a synthetic v1→v2 migration into a fresh registry, then verify
    a chain of two migrations runs in order."""
    monkeypatch.setattr("trophic.persistence.migrations._MIGRATIONS", {})

    @migration(1)
    def _v1_to_v2(d: dict) -> dict:
        d["touched"] = ["v2"]
        d["schema"] = 2
        return d

    @migration(2)
    def _v2_to_v3(d: dict) -> dict:
        d["touched"].append("v3")
        d["schema"] = 3
        return d

    out = migrate({"schema": 1}, 3)
    assert out["touched"] == ["v2", "v3"]
    assert out["schema"] == 3


def test_migrate_refuses_future_files():
    with pytest.raises(ValueError, match="newer than this build"):
        migrate({"schema": 999}, SCHEMA_VERSION)
