from __future__ import annotations

from PyQt6.QtCore import QRect, QSize, Qt
from PyQt6.QtGui import QColor, QPainter, QTextCursor
from PyQt6.QtWidgets import QPlainTextEdit, QWidget

from trophic.ui.relationship.highlighter import CodexHighlighter


class _LineNumberArea(QWidget):
    def __init__(self, editor: "CodexEditor"):
        super().__init__(editor)
        self.editor = editor

    def sizeHint(self) -> QSize:
        return QSize(self.editor.line_number_area_width(), 0)

    def paintEvent(self, event) -> None:  # type: ignore[override]
        self.editor.paint_line_numbers(event)


class CodexEditor(QPlainTextEdit):
    """Code editor with a gutter, a syntax highlighter, and current-line
    highlighting. Diagnostic underlines come later via QTextCharFormat selections."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._line_area = _LineNumberArea(self)
        self.setTabStopDistance(4 * self.fontMetrics().horizontalAdvance(" "))
        self.highlighter = CodexHighlighter(self.document())

        self.blockCountChanged.connect(self._update_margins)
        self.updateRequest.connect(self._on_update_request)
        self.cursorPositionChanged.connect(self._highlight_current_line)
        self._update_margins(0)
        self._highlight_current_line()

    # ---- gutter sizing -------------------------------------------------
    def line_number_area_width(self) -> int:
        digits = max(2, len(str(max(1, self.blockCount()))))
        return 12 + self.fontMetrics().horizontalAdvance("9") * digits

    def _update_margins(self, _: int) -> None:
        self.setViewportMargins(self.line_number_area_width(), 0, 0, 0)

    def _on_update_request(self, rect: QRect, dy: int) -> None:
        if dy:
            self._line_area.scroll(0, dy)
        else:
            self._line_area.update(0, rect.y(), self._line_area.width(), rect.height())
        if rect.contains(self.viewport().rect()):
            self._update_margins(0)

    def resizeEvent(self, event) -> None:  # type: ignore[override]
        super().resizeEvent(event)
        cr = self.contentsRect()
        self._line_area.setGeometry(QRect(cr.left(), cr.top(), self.line_number_area_width(), cr.height()))

    def paint_line_numbers(self, event) -> None:
        painter = QPainter(self._line_area)
        painter.fillRect(event.rect(), QColor("#16171a"))
        block = self.firstVisibleBlock()
        n = block.blockNumber()
        top = self.blockBoundingGeometry(block).translated(self.contentOffset()).top()
        bottom = top + self.blockBoundingRect(block).height()
        while block.isValid() and top <= event.rect().bottom():
            if block.isVisible() and bottom >= event.rect().top():
                painter.setPen(QColor("#5b6068"))
                painter.drawText(0, int(top), self._line_area.width() - 6,
                                 self.fontMetrics().height(),
                                 int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter),
                                 str(n + 1))
            block = block.next()
            top = bottom
            bottom = top + self.blockBoundingRect(block).height()
            n += 1

    def _highlight_current_line(self) -> None:
        from PyQt6.QtWidgets import QTextEdit as _QTE
        sel = _QTE.ExtraSelection()
        sel.format.setBackground(QColor("#1d1f25"))
        sel.format.setProperty(0x100, True)  # full-width selection
        sel.cursor = self.textCursor()
        sel.cursor.clearSelection()
        self.setExtraSelections([sel])
