from __future__ import annotations

import re

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QSyntaxHighlighter, QTextCharFormat, QTextDocument


def _fmt(color: str, *, bold: bool = False, italic: bool = False) -> QTextCharFormat:
    f = QTextCharFormat()
    f.setForeground(QColor(color))
    if bold:
        f.setFontWeight(700)
    if italic:
        f.setFontItalic(True)
    return f


KEYWORD = _fmt("#c586c0", bold=True)
OPERATOR = _fmt("#d4d4d4", bold=True)
NUMBER = _fmt("#b5cea8")
IDENT = _fmt("#9cdcfe")
COMMENT = _fmt("#6a9955", italic=True)


class CodexHighlighter(QSyntaxHighlighter):
    """Regex-rule highlighter — tokenizing in QSyntaxHighlighter is overkill
    for the tiny grammar. Keep one rule list, applied left-to-right; comments
    win last so they shadow earlier matches."""

    RULES = [
        (re.compile(r"\b(increases|decreases)\b"), KEYWORD),
        (re.compile(r"\+=|-="), OPERATOR),
        (re.compile(r"\b\d+(?:\.\d+)?\b"), NUMBER),
        (re.compile(r"\b[A-Za-z_][A-Za-z0-9_]*\b"), IDENT),
        (re.compile(r"//[^\n]*"), COMMENT),
    ]

    def __init__(self, parent: QTextDocument):
        super().__init__(parent)

    def highlightBlock(self, text: str) -> None:  # type: ignore[override]
        for pattern, fmt in self.RULES:
            for m in pattern.finditer(text):
                # don't override KEYWORD with IDENT
                if fmt is IDENT and self.format(m.start()).foreground().color() == KEYWORD.foreground().color():
                    continue
                self.setFormat(m.start(), m.end() - m.start(), fmt)
