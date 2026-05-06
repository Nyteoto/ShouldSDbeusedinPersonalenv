from __future__ import annotations

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QBrush, QColor, QFont, QPen
from PyQt6.QtWidgets import QGraphicsItem, QGraphicsObject, QStyleOptionGraphicsItem, QWidget

from trophic.domain.ids import NodeId


class NodeItem(QGraphicsObject):
    """QGraphicsObject so we can use signals & moveable behavior. Children
    are DefinitionItems laid out vertically inside the node body. The node
    is itself the *coordinate origin* for its definitions, so chains can
    track them as the node is dragged."""

    HEADER_H = 28
    ROW_H = 22
    WIDTH = 180
    PADDING = 8

    def __init__(self, node_id: NodeId, name: str):
        super().__init__()
        self.node_id = node_id
        self.name = name
        self.weight = 0.0
        self._row_count = 0
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, True)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable, True)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemSendsScenePositionChanges, True)

    def set_name(self, name: str) -> None:
        self.name = name
        self.update()

    def set_weight(self, weight: float) -> None:
        self.weight = weight
        self.update()

    def set_row_count(self, n: int) -> None:
        self._row_count = n
        self.prepareGeometryChange()
        self.update()

    def boundingRect(self) -> QRectF:
        height = self.HEADER_H + max(self._row_count, 0) * self.ROW_H + self.PADDING
        return QRectF(0, 0, self.WIDTH, height)

    def paint(self, painter, option: QStyleOptionGraphicsItem, widget: QWidget | None = None) -> None:  # type: ignore[override]
        rect = self.boundingRect()
        painter.setRenderHint(painter.RenderHint.Antialiasing)

        body = QColor("#23262b")
        border = QColor("#7aa2ff") if self.isSelected() else QColor("#3a3d44")
        painter.setPen(QPen(border, 1.5))
        painter.setBrush(QBrush(body))
        painter.drawRoundedRect(rect, 8, 8)

        header = QRectF(0, 0, rect.width(), self.HEADER_H)
        painter.setBrush(QBrush(QColor("#2b2f36")))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(header, 8, 8)
        painter.fillRect(QRectF(0, self.HEADER_H - 8, rect.width(), 8), QBrush(QColor("#2b2f36")))

        painter.setPen(QPen(QColor("#e6e6e6")))
        f = QFont()
        f.setBold(True)
        painter.setFont(f)
        painter.drawText(header.adjusted(self.PADDING, 0, -self.PADDING, 0),
                         int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft),
                         self.name)

        f.setBold(False)
        painter.setFont(f)
        painter.setPen(QPen(QColor("#9aa0a6")))
        painter.drawText(header.adjusted(self.PADDING, 0, -self.PADDING, 0),
                         int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight),
                         f"w={self.weight:g}")
