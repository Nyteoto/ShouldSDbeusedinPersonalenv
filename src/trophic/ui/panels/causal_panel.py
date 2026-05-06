from __future__ import annotations

from PyQt6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from trophic.analytics.causal_trace import CausalLog, backtrace
from trophic.domain.events import DefinitionAdded, DefinitionRemoved, DefinitionValueChanged, DomainEvent
from trophic.domain.project import Project


class CausalPanel(QWidget):
    """Pick a Definition, hit Trace, and see the most recent chain of
    relationship firings that produced its current value. The log is fed
    by the same DomainEvent stream the canvas listens to."""

    def __init__(self, project: Project):
        super().__init__()
        self.project = project
        self.log = CausalLog()

        self.def_box = QComboBox()
        self.def_box.setMinimumWidth(180)
        trace_btn = QPushButton("Trace")
        trace_btn.clicked.connect(self.trace)
        clear_btn = QPushButton("Clear log")
        clear_btn.clicked.connect(self._clear_log)

        self.list = QListWidget()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.addWidget(QLabel("Causal trace"))
        row = QHBoxLayout()
        row.addWidget(self.def_box, 1)
        row.addWidget(trace_btn)
        layout.addLayout(row)
        layout.addWidget(self.list, 1)
        layout.addWidget(clear_btn)

        self._refresh_combo()

    # ---- event hookup --------------------------------------------------
    def on_domain_event(self, event: DomainEvent) -> None:
        if isinstance(event, DefinitionValueChanged):
            self.log.consume([event])
        elif isinstance(event, (DefinitionAdded, DefinitionRemoved)):
            self._refresh_combo()

    # ---- helpers -------------------------------------------------------
    def _refresh_combo(self) -> None:
        prev = self.def_box.currentData()
        self.def_box.clear()
        for d in sorted(self.project.definitions.values(), key=lambda d: d.name.lower()):
            self.def_box.addItem(d.name, d.id)
        if prev is not None:
            i = self.def_box.findData(prev)
            if i >= 0:
                self.def_box.setCurrentIndex(i)

    def _clear_log(self) -> None:
        self.log.clear()
        self.list.clear()

    def trace(self) -> None:
        did = self.def_box.currentData()
        if did is None:
            return
        steps = backtrace(self.log, self.project.relationships, did)
        self.list.clear()
        if not steps:
            self.list.addItem("(no recorded writes — run the simulation, or change a value)")
            return
        for step in steps:
            d = self.project.definitions.get(step.definition)
            d_name = d.name if d else "?"
            if step.cause is None:
                self.list.addItem(f"t={step.tick}  {d_name} ← {step.value:g}  (exogenous)")
                continue
            rel = self.project.relationships.get(step.cause)
            if rel is None:
                self.list.addItem(f"t={step.tick}  {d_name} ← {step.value:g}  (cause removed)")
                continue
            src_def = self.project.definitions.get(rel.source)
            src_name = src_def.name if src_def else "?"
            op = "+=" if rel.operator.value == "+=" else "-="
            self.list.addItem(
                f"t={step.tick}  {d_name} {op} {rel.magnitude:g} ← from {src_name} → {step.value:g}"
            )
