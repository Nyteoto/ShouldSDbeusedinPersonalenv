from __future__ import annotations

from dataclasses import dataclass

from trophic.codex.diagnostics import SourceSpan
from trophic.codex.tokens import TokenKind


@dataclass(frozen=True, slots=True)
class Identifier:
    name: str
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class Effect:
    """Explicit form: `target += magnitude, period`. Used inside an effect block
    when a statement specifies precise numbers, e.g. `Job increases (Income += 10, 10)`."""

    target: Identifier
    op: TokenKind            # PLUS_EQ or MINUS_EQ
    magnitude: float
    period: int
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class Statement:
    """`<source> <verb> <rhs>;` where rhs is either a bare identifier (sugar form)
    or a parenthesized list of Effects (explicit form)."""

    source: Identifier
    verb: TokenKind          # KW_INCREASES or KW_DECREASES
    target_simple: Identifier | None
    effects: list[Effect]
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class Program:
    statements: list[Statement]
