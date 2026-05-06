from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QTextCharFormat, QTextCursor
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from trophic.application.command_bus import CommandBus
from trophic.application.commands import ReplaceRelationshipsCommand
from trophic.codex.compiler import compile_source
from trophic.codex.diagnostics import Diagnostic, Severity
from trophic.domain.project import Project
from trophic.ui.relationship.editor import CodexEditor


class RelationshipScreen(QWidget):
    """Editor + diagnostics list + Compile button. The compile pipeline runs
    purely on the in-memory project, produces an IR list and diagnostics, and
    only commits via a Command if the user clicks Apply."""

    PLACEHOLDER = (
        "// Codex — relationships between tags.\n"
        "// Sugar form: `Source increases Target;`\n"
        "// Explicit:   `Source increases (Target += magnitude, period_in_ticks);`\n"
        "//\n"
        "// e.g.:\n"
        "// Income increases Autonomy;\n"
        "// Job increases (Income += 10000000, 10);\n"
    )

    def __init__(self, project: Project, bus: CommandBus):
        super().__init__()
        self.project = project
        self.bus = bus

        self.editor = CodexEditor()
        self.editor.setPlainText(self.PLACEHOLDER)

        self.diagnostics_list = QListWidget()
        self.compile_btn = QPushButton("Compile")
        self.apply_btn = QPushButton("Apply")
        self.compile_btn.clicked.connect(self._on_compile)
        self.apply_btn.clicked.connect(self._on_apply)
        self.apply_btn.setEnabled(False)
        self._last_compiled = None

        right = QWidget()
        rl = QVBoxLayout(right)
        rl.setContentsMargins(6, 6, 6, 6)
        rl.addWidget(QLabel("Diagnostics"))
        rl.addWidget(self.diagnostics_list, 1)
        bl = QHBoxLayout()
        bl.addWidget(self.compile_btn)
        bl.addWidget(self.apply_btn)
        rl.addLayout(bl)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(self.editor)
        splitter.addWidget(right)
        splitter.setStretchFactor(0, 1)
        splitter.setSizes([900, 300])

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(splitter)

    # ---- handlers -------------------------------------------------------
    def _on_compile(self) -> None:
        source = self.editor.toPlainText()
        compiled, diagnostics = compile_source(source, self.project)
        self._render_diagnostics(diagnostics, source)
        if any(d.severity is Severity.ERROR for d in diagnostics):
            self.apply_btn.setEnabled(False)
            self._last_compiled = None
            return
        self._last_compiled = compiled
        self.apply_btn.setEnabled(True)

    def _on_apply(self) -> None:
        if self._last_compiled is None:
            return
        self.bus.dispatch(ReplaceRelationshipsCommand(self._last_compiled))
        self._last_compiled = None
        self.apply_btn.setEnabled(False)

    # ---- diagnostic rendering ------------------------------------------
    def _render_diagnostics(self, diagnostics: list[Diagnostic], source: str) -> None:
        self.diagnostics_list.clear()
        if not diagnostics:
            self.diagnostics_list.addItem("(no diagnostics)")
        for d in diagnostics:
            line, col = self._line_col(source, d.span.start)
            item = QListWidgetItem(f"[{d.severity.value}] {line}:{col}  {d.message}")
            self.diagnostics_list.addItem(item)
        self._underline_errors(diagnostics)

    def _underline_errors(self, diagnostics: list[Diagnostic]) -> None:
        sels = []
        from PyQt6.QtWidgets import QTextEdit as _QTE
        for d in diagnostics:
            if d.severity is not Severity.ERROR:
                continue
            sel = _QTE.ExtraSelection()
            fmt = QTextCharFormat()
            fmt.setUnderlineStyle(QTextCharFormat.UnderlineStyle.WaveUnderline)
            fmt.setUnderlineColor(QColor("#ef6f6c"))
            sel.format = fmt
            cursor = QTextCursor(self.editor.document())
            cursor.setPosition(d.span.start)
            cursor.setPosition(d.span.end, QTextCursor.MoveMode.KeepAnchor)
            sel.cursor = cursor
            sels.append(sel)
        # combined with current-line: keep simple, replace
        self.editor.setExtraSelections(sels)

    @staticmethod
    def _line_col(source: str, offset: int) -> tuple[int, int]:
        line = source.count("\n", 0, offset) + 1
        last_nl = source.rfind("\n", 0, offset)
        col = offset - (last_nl + 1) + 1
        return line, col
