from __future__ import annotations

from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtGui import QAction, QKeySequence
from PyQt6.QtWidgets import (
    QComboBox,
    QDockWidget,
    QFileDialog,
    QLabel,
    QMainWindow,
    QStackedWidget,
    QStatusBar,
    QToolBar,
)

from trophic.application.command_bus import CommandBus
from trophic.application.event_bus import EventBus
from trophic.domain.events import (
    DefinitionAdded,
    DomainEvent,
    LayerAdded,
    NodeAdded,
    RelationshipAdded,
    WeightsRecomputed,
)
from trophic.domain.project import LeverageMetric, Project
from trophic.persistence.repository import ProjectRepository
from trophic.simulation.engine import Engine
from trophic.ui.canvas.canvas_screen import CanvasScreen
from trophic.ui.panels import CausalPanel, LoopsPanel, ScenarioPanel, VCSPanel
from trophic.ui.qt_event_bridge import QtEventBridge
from trophic.ui.relationship.relationship_screen import RelationshipScreen
from trophic.ui.theme import DARK_QSS
from trophic.vcs.repo import Repo


class MainWindow(QMainWindow):
    """Top-level shell. Two screens (canvas + relationship editor) in a
    QStackedWidget; four dockable panels (loops, causal, VCS, scenarios)
    around it. One CommandBus + one EventBus span the whole app, with a
    QtEventBridge fanning domain events out to every panel via a single
    Qt signal."""

    SIM_TICK_MS = 200

    def __init__(
        self,
        project: Project,
        command_bus: CommandBus,
        event_bus: EventBus,
        engine: Engine,
        repo_root: str | None = None,
    ):
        super().__init__()
        self.project = project
        self.bus = command_bus
        self.events = event_bus
        self.engine = engine
        self.file_repo = ProjectRepository()
        self.vcs_repo = Repo(project, root=repo_root)

        self.setWindowTitle("Trophic")
        self.resize(1500, 950)
        self.setStyleSheet(DARK_QSS)

        self.bridge = QtEventBridge(event_bus, self)

        self.canvas = CanvasScreen(project, command_bus)
        self.relationship = RelationshipScreen(project, command_bus)
        self.loops_panel = LoopsPanel(project)
        self.causal_panel = CausalPanel(project)
        self.scenario_panel = ScenarioPanel(project)
        self.vcs_panel = VCSPanel(self.vcs_repo)

        # Fan the single domainEvent signal out to every interested widget.
        self.bridge.domainEvent.connect(self.canvas.on_domain_event)
        self.bridge.domainEvent.connect(self.loops_panel.on_domain_event)
        self.bridge.domainEvent.connect(self.causal_panel.on_domain_event)
        self.bridge.domainEvent.connect(self.scenario_panel.on_domain_event)
        self.vcs_panel.checkoutRequested.connect(self._on_checkout)

        self.stack = QStackedWidget()
        self.stack.addWidget(self.canvas)
        self.stack.addWidget(self.relationship)
        self.setCentralWidget(self.stack)

        self._build_docks()
        self._build_toolbar()
        self._build_status_bar()

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._on_tick)

    # ---- chrome --------------------------------------------------------
    def _build_docks(self) -> None:
        self.dock_loops = QDockWidget("Loops", self)
        self.dock_loops.setWidget(self.loops_panel)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.dock_loops)

        self.dock_causal = QDockWidget("Causal", self)
        self.dock_causal.setWidget(self.causal_panel)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.dock_causal)

        self.dock_scenarios = QDockWidget("Scenarios", self)
        self.dock_scenarios.setWidget(self.scenario_panel)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.dock_scenarios)

        self.dock_vcs = QDockWidget("Version control", self)
        self.dock_vcs.setWidget(self.vcs_panel)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.dock_vcs)

        # Stack the right-side docks so they tab when collapsed
        self.tabifyDockWidget(self.dock_loops, self.dock_causal)
        self.tabifyDockWidget(self.dock_causal, self.dock_scenarios)
        self.dock_loops.raise_()

    def _build_toolbar(self) -> None:
        tb = QToolBar("Main")
        tb.setMovable(False)
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, tb)

        self.act_canvas = QAction("Canvas", self)
        self.act_canvas.triggered.connect(lambda: self.stack.setCurrentIndex(0))
        self.act_relationship = QAction("Relationships", self)
        self.act_relationship.triggered.connect(lambda: self.stack.setCurrentIndex(1))
        tb.addAction(self.act_canvas)
        tb.addAction(self.act_relationship)
        tb.addSeparator()

        self.act_undo = QAction("Undo", self)
        self.act_undo.setShortcut(QKeySequence.StandardKey.Undo)
        self.act_undo.triggered.connect(self.bus.undo)
        self.act_redo = QAction("Redo", self)
        self.act_redo.setShortcut(QKeySequence.StandardKey.Redo)
        self.act_redo.triggered.connect(self.bus.redo)
        tb.addAction(self.act_undo)
        tb.addAction(self.act_redo)
        tb.addSeparator()

        self.act_save = QAction("Save…", self)
        self.act_save.triggered.connect(self._on_save)
        self.act_open = QAction("Open…", self)
        self.act_open.triggered.connect(self._on_open)
        tb.addAction(self.act_save)
        tb.addAction(self.act_open)
        tb.addSeparator()

        self.act_run = QAction("Run", self)
        self.act_run.setCheckable(True)
        self.act_run.toggled.connect(self._on_run_toggled)
        tb.addAction(self.act_run)
        tb.addSeparator()

        # Leverage metric switcher
        tb.addWidget(QLabel("  Leverage:"))
        self.metric_combo = QComboBox()
        self.metric_combo.addItem("out-degree", LeverageMetric.OUT_DEGREE)
        self.metric_combo.addItem("influence",  LeverageMetric.INFLUENCE)
        self.metric_combo.currentIndexChanged.connect(self._on_metric_changed)
        tb.addWidget(self.metric_combo)

    def _build_status_bar(self) -> None:
        self.status = QStatusBar()
        self.tick_label = QLabel("tick 0")
        self.status.addPermanentWidget(self.tick_label)
        self.setStatusBar(self.status)

    # ---- handlers ------------------------------------------------------
    def _on_metric_changed(self, _: int) -> None:
        self.project.leverage_metric = self.metric_combo.currentData()
        self.project.recompute_weights()
        self.events.publish_many(self.project.drain_events())

    def _on_run_toggled(self, on: bool) -> None:
        if on:
            self.engine.start()
            self._timer.start(self.SIM_TICK_MS)
            self.status.showMessage("Simulation running")
        else:
            self._timer.stop()
            self.engine.stop()
            self.status.showMessage("Simulation stopped", 2000)

    def _on_tick(self) -> None:
        events: list[DomainEvent] = self.engine.step()
        if events:
            self.events.publish_many(events)
        self.tick_label.setText(f"tick {self.engine.clock.tick}")

    def _on_save(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Save project", filter="Trophic project (*.trophic.json)")
        if not path:
            return
        self.file_repo.save(self.project, path)
        self.status.showMessage(f"Saved {path}", 3000)

    def _on_open(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Open project", filter="Trophic project (*.trophic.json)")
        if not path:
            return
        loaded = self.file_repo.load(path)
        # In-place replace so existing observers stay attached.
        self.project.name = loaded.name
        self.project.layers = loaded.layers
        self.project.nodes = loaded.nodes
        self.project.definitions = loaded.definitions
        self.project.relationships = loaded.relationships
        self.project.recompute_weights()
        self._rebuild_canvas_from_state()
        self.status.showMessage(f"Opened {path}", 3000)

    def _on_checkout(self) -> None:
        """VCS checkout already mutated `project` and enqueued events. Drain
        them through the bus so the canvas rebuilds and panels refresh."""
        self.canvas.scene.clear()
        self.canvas.scene._nodes.clear()
        self.canvas.scene._defs.clear()
        self.canvas.scene._chains.clear()
        self.events.publish_many(self.project.drain_events())
        self.status.showMessage(f"Checked out {self.vcs_repo.current_branch()}", 3000)

    def _rebuild_canvas_from_state(self) -> None:
        """Used after non-event-driven loads. Synthesizes events so the canvas
        and panels can react via the same path as a fresh project."""
        self.canvas.scene.clear()
        self.canvas.scene._nodes.clear()
        self.canvas.scene._defs.clear()
        self.canvas.scene._chains.clear()
        events: list[DomainEvent] = []
        events.extend(LayerAdded(l.id) for l in self.project.layers.values())
        events.extend(NodeAdded(n.id) for n in self.project.nodes.values())
        events.extend(DefinitionAdded(d.node_id, d.id) for d in self.project.definitions.values())
        events.extend(RelationshipAdded(r.id) for r in self.project.relationships.values())
        events.append(WeightsRecomputed())
        self.events.publish_many(events)
