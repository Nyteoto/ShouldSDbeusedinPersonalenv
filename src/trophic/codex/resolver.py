from __future__ import annotations

from trophic.codex.ast import Identifier
from trophic.codex.diagnostics import Diagnostic, Severity
from trophic.domain.ids import DefinitionId
from trophic.domain.project import Project


class Resolver:
    """Maps user-written identifiers to DefinitionIds.

    Names are unique within a Node but not across the project. We resolve by a
    case-sensitive global lookup; collisions yield an "ambiguous" diagnostic.
    A future revision can introduce dotted names (`Person.Income`) without
    breaking callers — the public API stays `resolve(Identifier) -> id|None`."""

    def __init__(self, project: Project):
        self._project = project
        self._index: dict[str, list[DefinitionId]] = {}
        for d in project.definitions.values():
            self._index.setdefault(d.name, []).append(d.id)

    def resolve(self, ident: Identifier, diagnostics: list[Diagnostic]) -> DefinitionId | None:
        matches = self._index.get(ident.name)
        if not matches:
            diagnostics.append(Diagnostic(Severity.ERROR, f"unknown definition '{ident.name}'", ident.span))
            return None
        if len(matches) > 1:
            diagnostics.append(
                Diagnostic(Severity.ERROR, f"ambiguous definition '{ident.name}' — qualify by node", ident.span)
            )
            return None
        return matches[0]
