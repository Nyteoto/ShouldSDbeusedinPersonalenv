from __future__ import annotations

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from trophic.domain.ids import DefinitionId
from trophic.domain.project import Project
from trophic.scenarios.runner import ScenarioOverride, run_scenario
from trophic.scenarios.trajectory import TrajectoryDiff, diff_trajectories


class _LineChart(QWidget):
    """Minimal two-line chart drawn directly with QPainter — no matplotlib
    dependency. X axis is the sample index (uniform across horizon); Y is
    auto-scaled to the union of both series."""

    def __init__(self):
        super().__init__()
        self._baseline: list[float] = []
        self._counter: list[float] = []
        self.setMinimumHeight(160)

    def set_data(self, baseline: list[float], counter: list[float]) -> None:
        self._baseline = list(baseline)
        self._counter = list(counter)
        self.update()

    def paintEvent(self, _) -> None:  # type: ignore[override]
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(8, 8, -8, -8)
        p.fillRect(self.rect(), QColor("#16171a"))
        p.setPen(QPen(QColor("#2b2d31"), 1))
        p.drawRect(rect)

        if not self._baseline and not self._counter:
            p.setPen(QColor("#6a6e76"))
            p.drawText(rect, int(Qt.AlignmentFlag.AlignCenter), "(run a scenario)")
            return

        ys = (self._baseline + self._counter) or [0.0, 1.0]
        y_min, y_max = min(ys), max(ys)
        if y_min == y_max:
            y_min -= 0.5
            y_max += 0.5
        n = max(len(self._baseline), len(self._counter))

        def to_pt(i: int, y: float, series: list[float]) -> QPointF:
            xs = max(len(series) - 1, 1)
            x = rect.left() + (i / xs) * rect.width()
            ny = (y - y_min) / (y_max - y_min)
            yp = rect.bottom() - ny * rect.height()
            return QPointF(x, yp)

        # baseline (cool)
        if len(self._baseline) >= 2:
            p.setPen(QPen(QColor("#7aa2ff"), 2))
            for i in range(len(self._baseline) - 1):
                p.drawLine(to_pt(i, self._baseline[i], self._baseline),
                           to_pt(i + 1, self._baseline[i + 1], self._baseline))
        # counterfactual (warm)
        if len(self._counter) >= 2:
            p.setPen(QPen(QColor("#f0b35e"), 2))
            for i in range(len(self._counter) - 1):
                p.drawLine(to_pt(i, self._counter[i], self._counter),
                           to_pt(i + 1, self._counter[i + 1], self._counter))

        # axis labels
        p.setPen(QColor("#9aa0a6"))
        p.drawText(int(rect.left()), int(rect.top() - 2), f"max {y_max:g}")
        p.drawText(int(rect.left()), int(rect.bottom() + 14), f"min {y_min:g}")
        p.drawText(int(rect.right() - 80), int(rect.top() - 2), "■ baseline  ■ counter")


class ScenarioPanel(QWidget):
    """Pick a definition + override starting value, run N ticks, and see the
    baseline vs counterfactual trajectory side-by-side. Pure read — does
    NOT mutate the live project."""

    def __init__(self, project: Project):
        super().__init__()
        self.project = project

        self.def_box = QComboBox()
        self.value_spin = QDoubleSpinBox()
        self.value_spin.setRange(-1e12, 1e12)
        self.value_spin.setDecimals(3)
        self.horizon_spin = QSpinBox()
        self.horizon_spin.setRange(1, 100000)
        self.horizon_spin.setValue(100)
        self.run_btn = QPushButton("Run scenario")
        self.run_btn.clicked.connect(self.run)
        self.plot_def = QComboBox()
        self.plot_def.currentIndexChanged.connect(self._replot)
        self.chart = _LineChart()
        self._last_diff: TrajectoryDiff | None = None

        form = QFormLayout()
        form.addRow("Definition", self.def_box)
        form.addRow("Override start value", self.value_spin)
        form.addRow("Horizon (ticks)", self.horizon_spin)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.addWidget(QLabel("What-if scenario"))
        layout.addLayout(form)
        layout.addWidget(self.run_btn)
        row = QHBoxLayout()
        row.addWidget(QLabel("Plot"))
        row.addWidget(self.plot_def, 1)
        layout.addLayout(row)
        layout.addWidget(self.chart, 1)

        self._refresh_combos()

    def on_domain_event(self, event) -> None:
        from trophic.domain.events import DefinitionAdded, DefinitionRemoved
        if isinstance(event, (DefinitionAdded, DefinitionRemoved)):
            self._refresh_combos()

    def _refresh_combos(self) -> None:
        self.def_box.clear()
        self.plot_def.clear()
        for d in sorted(self.project.definitions.values(), key=lambda d: d.name.lower()):
            self.def_box.addItem(d.name, d.id)
            self.plot_def.addItem(d.name, d.id)

    def run(self) -> None:
        if self.def_box.count() == 0:
            return
        target_id: DefinitionId = self.def_box.currentData()
        baseline = run_scenario(self.project, ScenarioOverride(), self.horizon_spin.value())
        override = ScenarioOverride(set_values={target_id: float(self.value_spin.value())})
        counter = run_scenario(self.project, override, self.horizon_spin.value())
        self._last_diff = diff_trajectories(baseline.trajectory, counter.trajectory, samples=64)
        self._replot()

    def _replot(self) -> None:
        if self._last_diff is None:
            return
        plot_id = self.plot_def.currentData()
        if plot_id is None:
            return
        series = self._last_diff.per_definition.get(plot_id)
        if series is None:
            self.chart.set_data([], [])
            return
        self.chart.set_data(series["baseline"], series["counter"])
