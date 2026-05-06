from __future__ import annotations

from dataclasses import dataclass

from trophic.codex.diagnostics import Diagnostic
from trophic.codex.lexer import tokenize
from trophic.codex.parser import DEFAULT_MAGNITUDE, DEFAULT_PERIOD, Parser
from trophic.codex.resolver import Resolver
from trophic.codex.tokens import TokenKind
from trophic.domain.ids import DefinitionId
from trophic.domain.relationship import Operator, Relationship
from trophic.domain.project import Project


@dataclass(frozen=True, slots=True)
class CompiledRelationship:
    """Decoupled output of the compiler — *not* yet attached to a Project.
    Caller decides whether to materialize as a Relationship via a Command."""

    source: DefinitionId
    target: DefinitionId
    operator: Operator
    magnitude: float
    period: int


def _verb_to_op(verb: TokenKind) -> Operator:
    return Operator.ADD if verb is TokenKind.KW_INCREASES else Operator.SUB


def compile_source(source: str, project: Project) -> tuple[list[CompiledRelationship], list[Diagnostic]]:
    """End-to-end pipeline: lex → parse → resolve → emit IR. The function
    returns *all* diagnostics, never raises on user error. The caller decides
    whether to commit the result to the Project."""
    tokens, diagnostics = tokenize(source)
    parser = Parser(tokens)
    program = parser.parse()
    diagnostics.extend(parser.diagnostics)

    resolver = Resolver(project)
    out: list[CompiledRelationship] = []

    for stmt in program.statements:
        src_id = resolver.resolve(stmt.source, diagnostics)
        if stmt.target_simple is not None:
            tgt_id = resolver.resolve(stmt.target_simple, diagnostics)
            if src_id is None or tgt_id is None:
                continue
            out.append(
                CompiledRelationship(
                    source=src_id,
                    target=tgt_id,
                    operator=_verb_to_op(stmt.verb),
                    magnitude=DEFAULT_MAGNITUDE,
                    period=DEFAULT_PERIOD,
                )
            )
            continue
        for eff in stmt.effects:
            tgt_id = resolver.resolve(eff.target, diagnostics)
            if src_id is None or tgt_id is None:
                continue
            op = Operator.ADD if eff.op is TokenKind.PLUS_EQ else Operator.SUB
            out.append(
                CompiledRelationship(
                    source=src_id,
                    target=tgt_id,
                    operator=op,
                    magnitude=eff.magnitude,
                    period=eff.period,
                )
            )
    return out, diagnostics


def materialize(compiled: list[CompiledRelationship]) -> list[Relationship]:
    """Convenience: turn IR into domain Relationships (each with fresh id)."""
    return [
        Relationship(
            source=cr.source,
            target=cr.target,
            operator=cr.operator,
            magnitude=cr.magnitude,
            period=cr.period,
        )
        for cr in compiled
    ]
