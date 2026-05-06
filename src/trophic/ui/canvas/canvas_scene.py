from __future__ import annotations

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QBrush, QColor, QPainter, QPen
from PyQt6.QtWidgets import QGraphicsScene

from trophic.application.command_bus import CommandBus
from trophic.domain.events import (
    DefinitionAdded,
    DefinitionRemoved,
    DefinitionValueChanged,
    DomainEvent,
    NodeAdded,
    NodeMoved,
    NodeRemoved,
    RelationshipAdded,
    RelationshipRemoved,
    WeightsRecomputed,
)
from trophic.domain.ids import DefinitionId, NodeId, RelationshipId
from trophic.domain.project import Project
from trophic.ui.canvas.chain_item import ChainItem
from trophic.ui.canvas.definition_item import DefinitionItem
from trophic.ui.canvas.node_item import NodeItem


class CanvasScene(QGraphicsScene):
    """View synchronizer. Owns no domain state — keeps a NodeId→item index and
    rebuilds visuals in response to domain events. Drag-end persists position
    via a MoveNodeCommand so it lands on the undo stack."""

    GRID = 40

    def __init__(self, project: Project, bus: CommandBus):
        super().__init__()
        self.project = project
        self.bus = bus
        self._nodes: dict[NodeId, NodeItem] = {}
        self._defs: dict[DefinitionId, DefinitionItem] = {}
        self._chains: dict[RelationshipId, ChainItem] = {}
        self.setSceneRect(QRectF(-5000, -5000, 10000, 10000))
        self.setBackgroundBrush(QBrush(QColor("#121316")))

    # ---- background grid ------------------------------------------------
    def drawBackground(self, painter: QPainter, rect: QRectF) -> None:  # type: ignore[override]
        super().drawBackground(painter, rect)
        pen = QPen(QColor("#1b1d21"), 1)
        painter.setPen(pen)
        left = int(rect.left()) - (int(rect.left()) % self.GRID)
        top = int(rect.top()) - (int(rect.top()) % self.GRID)
        x = left
        while x < rect.right():
            painter.drawLine(x, int(rect.top()), x, int(rect.bottom()))
            x += self.GRID
        y = top
        while y < rect.bottom():
            painter.drawLine(int(rect.left()), y, int(rect.right()), y)
            y += self.GRID

    # ---- event-driven sync ---------------------------------------------
    def apply(self, event: DomainEvent) -> None:
        if isinstance(event, NodeAdded):
            self._add_node(event.node_id)
        elif isinstance(event, NodeRemoved):
            self._remove_node(event.node_id)
        elif isinstance(event, NodeMoved):
            item = self._nodes.get(event.node_id)
            if item and (item.x() != event.x or item.y() != event.y):
                item.setPos(event.x, event.y)
        elif isinstance(event, DefinitionAdded):
            self._add_definition(event.node_id, event.definition_id)
        elif isinstance(event, DefinitionRemoved):
            self._remove_definition(event.definition_id)
        elif isinstance(event, DefinitionValueChanged):
            d = self._defs.get(event.definition_id)
            if d:
                d.set_value(event.value)
        elif isinstance(event, RelationshipAdded):
            self._add_chain(event.relationship_id)
            self._reclassify_loops()
        elif isinstance(event, RelationshipRemoved):
            self._remove_chain(event.relationship_id)
            self._reclassify_loops()
        elif isinstance(event, WeightsRecomputed):
            for nid, item in self._nodes.items():
                node = self.project.nodes.get(nid)
                if node:
                    item.set_weight(node.weight)

    # ---- helpers --------------------------------------------------------
    def _add_node(self, node_id: NodeId) -> None:
        node = self.project.nodes[node_id]
        item = NodeItem(node.id, node.name)
        item.setPos(node.x, node.y)
        item.set_weight(node.weight)
        self.addItem(item)
        self._nodes[node_id] = item
        self._relayout_definitions(node_id)

    def _remove_node(self, node_id: NodeId) -> None:
        item = self._nodes.pop(node_id, None)
        if item is not None:
            self.removeItem(item)

    def _add_definition(self, node_id: NodeId, def_id: DefinitionId) -> None:
        node_item = self._nodes.get(node_id)
        if node_item is None:
            return
        d = self.project.definitions[def_id]
        d_item = DefinitionItem(def_id, d.name, parent=node_item)
        d_item.set_value(d.value)
        self._defs[def_id] = d_item
        self._relayout_definitions(node_id)

    def _remove_definition(self, def_id: DefinitionId) -> None:
        item = self._defs.pop(def_id, None)
        if item is not None and item.scene() is not None:
            self.removeItem(item)

    def _relayout_definitions(self, node_id: NodeId) -> None:
        node_item = self._nodes.get(node_id)
        if node_item is None:
            return
        node = self.project.nodes[node_id]
        node_item.set_row_count(len(node.definition_ids))
        y = NodeItem.HEADER_H
        for def_id in node.definition_ids:
            child = self._defs.get(def_id)
            if child is not None:
                child.setPos(0, y)
                y += DefinitionItem.HEIGHT

    def _add_chain(self, rel_id: RelationshipId) -> None:
        rel = self.project.relationships.get(rel_id)
        if rel is None:
            return
        src = self._defs.get(rel.source)
        tgt = self._defs.get(rel.target)
        if src is None or tgt is None:
            return
        chain = ChainItem(rel_id, src, tgt, rel.operator)
        self.addItem(chain)
        self._chains[rel_id] = chain

    def _remove_chain(self, rel_id: RelationshipId) -> None:
        item = self._chains.pop(rel_id, None)
        if item is not None:
            self.removeItem(item)

    def _reclassify_loops(self) -> None:
        """Recompute Tarjan + sign on the current relationship graph and tag
        each chain with its loop kind so paint() can color it. O(V+E) plus a
        cycle enumeration that is fine for prototype-scale graphs."""
        from trophic.analytics.loops import find_loops

        kind_by_rel: dict[RelationshipId, str] = {}
        for loop in find_loops(self.project):
            for rid in loop.relationships:
                # If a relationship participates in both R and B loops (rare),
                # the last one wins — surfacing this would need per-loop UI.
                kind_by_rel[rid] = loop.kind.value
        for rid, chain in self._chains.items():
            chain.set_loop_kind(kind_by_rel.get(rid))
