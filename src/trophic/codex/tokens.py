from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto

from trophic.codex.diagnostics import SourceSpan


class TokenKind(Enum):
    IDENT = auto()
    NUMBER = auto()
    KW_INCREASES = auto()
    KW_DECREASES = auto()
    PLUS_EQ = auto()      # +=
    MINUS_EQ = auto()     # -=
    LPAREN = auto()
    RPAREN = auto()
    COMMA = auto()
    SEMI = auto()
    EOF = auto()


KEYWORDS = {
    "increases": TokenKind.KW_INCREASES,
    "decreases": TokenKind.KW_DECREASES,
}


@dataclass(frozen=True, slots=True)
class Token:
    kind: TokenKind
    lexeme: str
    span: SourceSpan
