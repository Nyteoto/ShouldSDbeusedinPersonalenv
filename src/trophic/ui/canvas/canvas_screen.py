from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from trophic.application.command_bus import CommandBus
from trophic.application.commands import AddDefinitionCommand, AddNodeCommand
from trophic.domain.definition import Definition
from trophic.domain.events import DomainEvent
from trophic.domain.layer import Layer
from trophic.domain.node import Node
from trophic.domain.project import Project
from trophic.ui.canvas.canvas_scene import CanvasScene
from trophic.ui.canvas.canvas_view import CanvasView


class LayerPanel(QWidget):
    """Photoshop-style stack: visible layers in z-order. For the prototype this
    is a list with add/visibility-toggle. Membership lookup is O(1) because
    each Node carries `layer_id` directly."""

    def __init__(self, project: Project):
        super().__init__()
        self.project = project
        self.list = QListWidget()
        self.add_btn = QPushButton("+ Layer")
        self.add_btn.clicked.connect(self._on_add)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.addWidget(QLabel("Layers"))
        layout.addWidget(self.list, 1)
        layout.addWidget(self.add_btn)
        self.refresh()

    def refresh(self) -> None:
        self.list.clear()
        for layer in sorted(self.project.layers.values(), key=lambda l: -l.z):
            item = QListWidgetItem(layer.name)
            item.setData(Qt.ItemDataRole.UserRole, layer.id)
            self.list.addItem(item)

    def _on_add(self) -> None:
        name, ok = QInputDialog.getText(self, "New layer", "Name:")
        if ok and name.strip():
            top_z = max((l.z for l in self.project.layers.values()), default=-1) + 1
            self.project.add_layer(Layer(name=name.strip(), z=top_z))
            self.project.drain_events()
            self.refresh()

    def current_layer_id(self) -> str | None:
        item = self.list.currentItem()
        if item is None:
            return None
        return item.data(Qt.ItemDataRole.UserRole)


class CanvasScreen(QWidget):
    def __init__(self, project: Project, bus: CommandBus):
        super().__init__()
        self.project = project
        self.bus = bus

        self.scene = CanvasScene(project, bus)
        self.view = CanvasView(self.scene, bus)
        self.layer_panel = LayerPanel(project)

        toolbar = QWidget()
        tb_layout = QHBoxLayout(toolbar)
        tb_layout.setContentsMargins(6, 6, 6, 6)
        self.add_node_btn = QPushButton("+ Node")
        self.add_node_btn.clicked.connect(self._on_add_node)
        self.add_def_btn = QPushButton("+ Tag (on selected node)")
        self.add_def_btn.clicked.connect(self._on_add_definition)
        tb_layout.addWidget(self.add_node_btn)
        tb_layout.addWidget(self.add_def_btn)
        tb_layout.addStretch(1)

        center = QWidget()
        center_l = QVBoxLayout(center)
        center_l.setContentsMargins(0, 0, 0, 0)
        center_l.setSpacing(0)
        center_l.addWidget(toolbar)
        center_l.addWidget(self.view, 1)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(self.layer_panel)
        splitter.addWidget(center)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([200, 1000])

        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(splitter)

    # ---- event hookup --------------------------------------------------
    def on_domain_event(self, event: DomainEvent) -> None:
        self.scene.apply(event)

    # ---- toolbar handlers ----------------------------------------------
    def _on_add_node(self) -> None:
        layer_id = self.layer_panel.current_layer_id()
        if layer_id is None and self.project.layers:
            layer_id = next(iter(self.project.layers.keys()))
        if layer_id is None:
            QMessageBox.information(self, "No layer", "Add a layer first.")
            return
        name, ok = QInputDialog.getText(self, "New node", "Name:")
        if not ok or not name.strip():
            return
        center = self.view.mapToScene(self.view.viewport().rect().center())
        self.bus.dispatch(AddNodeCommand(Node(name=name.strip(), layer_id=layer_id, x=center.x(), y=center.y())))

    def _on_add_definition(self) -> None:
        sel = self.scene.selectedItems()
        if not sel:
            QMessageBox.information(self, "No selection", "Select a node first.")
            return
        from trophic.ui.canvas.node_item import NodeItem

        node_item = next((s for s in sel if isinstance(s, NodeItem)), None)
        if node_item is None:
            QMessageBox.information(self, "No node", "Select a node first.")
            return
        name, ok = QInputDialog.getText(self, "New tag/definition", "Name:")
        if not ok or not name.strip():
            return
        self.bus.dispatch(AddDefinitionCommand(Definition(name=name.strip(), node_id=node_item.node_id)))
