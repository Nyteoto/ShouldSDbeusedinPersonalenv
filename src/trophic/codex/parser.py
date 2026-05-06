from __future__ import annotations

from trophic.codex.ast import Effect, Identifier, Program, Statement
from trophic.codex.diagnostics import Diagnostic, Severity, SourceSpan
from trophic.codex.tokens import Token, TokenKind


# Default time-lag period used when sugar form `A increases B;` is written.
DEFAULT_PERIOD = 1
DEFAULT_MAGNITUDE = 1.0


class Parser:
    """Hand-written recursive-descent parser. Errors are collected into a
    diagnostics list and the parser resyncs at the next ';' so multiple
    errors can be reported per compile."""

    def __init__(self, tokens: list[Token]):
        self.tokens = tokens
        self.pos = 0
        self.diagnostics: list[Diagnostic] = []

    # ---- token cursor helpers ------------------------------------------
    def _peek(self, offset: int = 0) -> Token:
        return self.tokens[min(self.pos + offset, len(self.tokens) - 1)]

    def _advance(self) -> Token:
        tok = self.tokens[self.pos]
        if tok.kind is not TokenKind.EOF:
            self.pos += 1
        return tok

    def _match(self, *kinds: TokenKind) -> Token | None:
        if self._peek().kind in kinds:
            return self._advance()
        return None

    def _expect(self, kind: TokenKind, message: str) -> Token | None:
        if self._peek().kind is kind:
            return self._advance()
        self._error(message, self._peek().span)
        return None

    def _error(self, message: str, span: SourceSpan) -> None:
        self.diagnostics.append(Diagnostic(Severity.ERROR, message, span))

    def _sync_to_semi(self) -> None:
        while self._peek().kind not in (TokenKind.SEMI, TokenKind.EOF):
            self._advance()
        self._match(TokenKind.SEMI)

    # ---- grammar --------------------------------------------------------
    def parse(self) -> Program:
        statements: list[Statement] = []
        while self._peek().kind is not TokenKind.EOF:
            stmt = self._statement()
            if stmt is not None:
                statements.append(stmt)
        return Program(statements)

    def _statement(self) -> Statement | None:
        source_tok = self._match(TokenKind.IDENT)
        if source_tok is None:
            self._error("expected identifier at start of statement", self._peek().span)
            self._sync_to_semi()
            return None
        verb = self._match(TokenKind.KW_INCREASES, TokenKind.KW_DECREASES)
        if verb is None:
            self._error("expected 'increases' or 'decreases'", self._peek().span)
            self._sync_to_semi()
            return None

        target_simple: Identifier | None = None
        effects: list[Effect] = []
        if self._peek().kind is TokenKind.LPAREN:
            effects = self._effect_block()
        else:
            target_tok = self._expect(TokenKind.IDENT, "expected target identifier")
            if target_tok is None:
                self._sync_to_semi()
                return None
            target_simple = Identifier(target_tok.lexeme, target_tok.span)

        semi = self._expect(TokenKind.SEMI, "expected ';'")
        end = semi.span.end if semi else self._peek().span.start
        return Statement(
            source=Identifier(source_tok.lexeme, source_tok.span),
            verb=verb.kind,
            target_simple=target_simple,
            effects=effects,
            span=SourceSpan(source_tok.span.start, end),
        )

    def _effect_block(self) -> list[Effect]:
        self._expect(TokenKind.LPAREN, "expected '('")
        effects: list[Effect] = []
        while True:
            eff = self._effect()
            if eff is not None:
                effects.append(eff)
            if self._match(TokenKind.COMMA):
                continue
            break
        self._expect(TokenKind.RPAREN, "expected ')'")
        return effects

    def _effect(self) -> Effect | None:
        target_tok = self._expect(TokenKind.IDENT, "expected target identifier")
        if target_tok is None:
            return None
        op_tok = self._match(TokenKind.PLUS_EQ, TokenKind.MINUS_EQ)
        if op_tok is None:
            self._error("expected '+=' or '-='", self._peek().span)
            return None
        mag_tok = self._expect(TokenKind.NUMBER, "expected magnitude")
        if mag_tok is None:
            return None
        self._expect(TokenKind.COMMA, "expected ',' before period")
        per_tok = self._expect(TokenKind.NUMBER, "expected period (integer ticks)")
        if per_tok is None:
            return None
        try:
            magnitude = float(mag_tok.lexeme)
        except ValueError:
            self._error("malformed magnitude", mag_tok.span)
            return None
        try:
            period = int(float(per_tok.lexeme))
        except ValueError:
            self._error("malformed period", per_tok.span)
            return None
        return Effect(
            target=Identifier(target_tok.lexeme, target_tok.span),
            op=op_tok.kind,
            magnitude=magnitude,
            period=period,
            span=SourceSpan(target_tok.span.start, per_tok.span.end),
        )
