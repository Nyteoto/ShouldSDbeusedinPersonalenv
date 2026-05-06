from __future__ import annotations

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QBrush, QColor, QPen
from PyQt6.QtWidgets import QGraphicsObject, QStyleOptionGraphicsItem, QWidget

from trophic.domain.ids import DefinitionId
from trophic.ui.canvas.node_item import NodeItem


class DefinitionItem(QGraphicsObject):
    """A row inside a NodeItem. Lives as a child of NodeItem so its scene
    position tracks node movement automatically. ChainItems read its
    `port_scene_pos()` to draw the bezier endpoints."""

    HEIGHT = NodeItem.ROW_H
    PORT_INSET = 6

    def __init__(self, definition_id: DefinitionId, name: str, parent: NodeItem):
        super().__init__(parent)
        self.definition_id = definition_id
        self.name = name
        self.value = 0.0

    def set_name(self, name: str) -> None:
        self.name = name
        self.update()

    def set_value(self, value: float) -> None:
        self.value = value
        self.update()

    def boundingRect(self) -> QRectF:
        return QRectF(0, 0, NodeItem.WIDTH, self.HEIGHT)

    def paint(self, painter, option: QStyleOptionGraphicsItem, widget: QWidget | None = None) -> None:  # type: ignore[override]
        rect = self.boundingRect()
        painter.setRenderHint(painter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor("#3a3d44"), 0.5))
        painter.drawLine(int(rect.left()), int(rect.bottom()), int(rect.right()), int(rect.bottom()))
        painter.setPen(QPen(QColor("#e6e6e6")))
        painter.drawText(rect.adjusted(NodeItem.PADDING, 0, -NodeItem.PADDING, 0),
                         int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft),
                         self.name)
        painter.setPen(QPen(QColor("#9aa0a6")))
        painter.drawText(rect.adjusted(NodeItem.PADDING, 0, -NodeItem.PADDING, 0),
                         int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight),
                         f"{self.value:g}")
        # left port
        painter.setBrush(QBrush(QColor("#7aa2ff")))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(self.left_port_local(), 3, 3)
        painter.drawEllipse(self.right_port_local(), 3, 3)

    def left_port_local(self):
        from PyQt6.QtCore import QPointF
        return QPointF(self.PORT_INSET, self.HEIGHT / 2)

    def right_port_local(self):
        from PyQt6.QtCore import QPointF
        return QPointF(NodeItem.WIDTH - self.PORT_INSET, self.HEIGHT / 2)

    def left_port_scene(self):
        return self.mapToScene(self.left_port_local())

    def right_port_scene(self):
        return self.mapToScene(self.right_port_local())
