from __future__ import annotations

from PyQt6.QtCore import QPointF, QRectF
from PyQt6.QtGui import QColor, QPainterPath, QPen
from PyQt6.QtWidgets import QGraphicsItem, QStyleOptionGraphicsItem, QWidget

from trophic.domain.ids import RelationshipId
from trophic.domain.relationship import Operator
from trophic.ui.canvas.definition_item import DefinitionItem


class ChainItem(QGraphicsItem):
    """A bezier link between two DefinitionItem ports. The chain is purely a
    *view* — the source-of-truth is the Relationship in the domain. The item
    queries its endpoints from the linked DefinitionItems each paint, so it
    follows the nodes when they're dragged."""

    def __init__(self, rel_id: RelationshipId, source: DefinitionItem, target: DefinitionItem, op: Operator):
        super().__init__()
        self.rel_id = rel_id
        self.source = source
        self.target = target
        self.op = op
        self.loop_kind: str | None = None  # "R", "B", or None
        self.setZValue(-1.0)  # below nodes

    def set_loop_kind(self, kind: str | None) -> None:
        if self.loop_kind == kind:
            return
        self.loop_kind = kind
        self.update()

    def boundingRect(self) -> QRectF:
        a = self.source.right_port_scene()
        b = self.target.left_port_scene()
        x1, y1, x2, y2 = a.x(), a.y(), b.x(), b.y()
        pad = 24
        return QRectF(min(x1, x2) - pad, min(y1, y2) - pad, abs(x2 - x1) + 2 * pad, abs(y2 - y1) + 2 * pad)

    def shape(self) -> QPainterPath:  # type: ignore[override]
        return self._path()

    def paint(self, painter, option: QStyleOptionGraphicsItem, widget: QWidget | None = None) -> None:  # type: ignore[override]
        painter.setRenderHint(painter.RenderHint.Antialiasing)
        if self.loop_kind == "R":
            color = QColor("#f0b35e")  # reinforcing — warm
            width = 2.4
        elif self.loop_kind == "B":
            color = QColor("#7aa2ff")  # balancing — cool
            width = 2.4
        else:
            color = QColor("#73d39a") if self.op is Operator.ADD else QColor("#ef6f6c")
            width = 1.5
        pen = QPen(color, width)
        painter.setPen(pen)
        painter.drawPath(self._path())

    def _path(self) -> QPainterPath:
        a = self.source.right_port_scene()
        b = self.target.left_port_scene()
        dx = max(40.0, abs(b.x() - a.x()) * 0.5)
        c1 = QPointF(a.x() + dx, a.y())
        c2 = QPointF(b.x() - dx, b.y())
        path = QPainterPath(a)
        path.cubicTo(c1, c2, b)
        return path
