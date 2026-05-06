from __future__ import annotations

from trophic.codex.diagnostics import Diagnostic, Severity, SourceSpan
from trophic.codex.tokens import KEYWORDS, Token, TokenKind


class LexError(Exception):
    def __init__(self, diagnostic: Diagnostic):
        super().__init__(diagnostic.message)
        self.diagnostic = diagnostic


def tokenize(source: str) -> tuple[list[Token], list[Diagnostic]]:
    """Single-pass scanner. Skips // line comments and whitespace. Recovers
    from unknown characters by emitting a diagnostic and advancing one byte
    so the parser can still see the rest of the program."""
    tokens: list[Token] = []
    diags: list[Diagnostic] = []
    i, n = 0, len(source)

    while i < n:
        c = source[i]
        if c.isspace():
            i += 1
            continue
        if c == "/" and i + 1 < n and source[i + 1] == "/":
            while i < n and source[i] != "\n":
                i += 1
            continue
        start = i
        if c.isalpha() or c == "_":
            j = i
            while j < n and (source[j].isalnum() or source[j] == "_"):
                j += 1
            lex = source[i:j]
            kind = KEYWORDS.get(lex, TokenKind.IDENT)
            tokens.append(Token(kind, lex, SourceSpan(start, j)))
            i = j
            continue
        if c.isdigit():
            j = i
            seen_dot = False
            while j < n and (source[j].isdigit() or (source[j] == "." and not seen_dot)):
                if source[j] == ".":
                    seen_dot = True
                j += 1
            tokens.append(Token(TokenKind.NUMBER, source[i:j], SourceSpan(start, j)))
            i = j
            continue
        if c == "+" and i + 1 < n and source[i + 1] == "=":
            tokens.append(Token(TokenKind.PLUS_EQ, "+=", SourceSpan(start, i + 2)))
            i += 2
            continue
        if c == "-" and i + 1 < n and source[i + 1] == "=":
            tokens.append(Token(TokenKind.MINUS_EQ, "-=", SourceSpan(start, i + 2)))
            i += 2
            continue
        single = {"(": TokenKind.LPAREN, ")": TokenKind.RPAREN, ",": TokenKind.COMMA, ";": TokenKind.SEMI}
        if c in single:
            tokens.append(Token(single[c], c, SourceSpan(start, i + 1)))
            i += 1
            continue

        diags.append(Diagnostic(Severity.ERROR, f"unexpected character {c!r}", SourceSpan(start, i + 1)))
        i += 1

    tokens.append(Token(TokenKind.EOF, "", SourceSpan(n, n)))
    return tokens, diags
