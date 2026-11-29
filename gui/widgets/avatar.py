"""
gui/widgets/avatar.py - Avatar chữ cái hình tròn với gradient và chấm trạng thái.
"""

from typing import Optional

from PyQt6.QtCore import QRect, QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPen
from PyQt6.QtWidgets import QWidget

from gui.theme import LIGHT_PALETTE, ThemePalette, avatar_colors_for_name


def _initials_from_name(name: str) -> str:
    """Trích xuất 1-2 ký tự viết tắt từ tên hiển thị."""
    parts = [p for p in (name or "").strip().split() if p]
    if not parts:
        return "?"
    if len(parts) >= 2:
        return (parts[0][0] + parts[-1][0]).upper()
    word = parts[0]
    return word[:2].upper()


class AvatarWidget(QWidget):
    """Widget vẽ avatar tròn gradient theo tên, tùy chọn chấm trạng thái Online/Away/Offline."""

    def __init__(
        self,
        name: str = "?",
        size: int = 40,
        status: Optional[str] = None,
        ring_color: str = "#FFFFFF",
        palette: ThemePalette = LIGHT_PALETTE,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self._name = name
        self._size = size
        self._status = status
        self._ring_color = ring_color
        self._palette = palette
        self.setFixedSize(size, size)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

    def set_name(self, name: str) -> None:
        if self._name != name:
            self._name = name
            self.update()

    def set_status(self, status: Optional[str]) -> None:
        normalized = status.lower() if isinstance(status, str) else None
        if self._status != normalized:
            self._status = normalized
            self.update()

    def set_ring_color(self, color: str) -> None:
        if self._ring_color != color:
            self._ring_color = color
            self.update()

    def apply_theme(self, palette: ThemePalette, ring_color: Optional[str] = None) -> None:
        self._palette = palette
        if ring_color is not None:
            self._ring_color = ring_color
        self.update()

    def _status_color(self) -> QColor:
        if self._status == "away":
            return QColor(self._palette.status_away)
        if self._status == "offline":
            return QColor(self._palette.status_offline)
        return QColor(self._palette.status_online)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        s = self._size
        c1, c2 = avatar_colors_for_name(self._name)
        grad = QLinearGradient(0, 0, s, s)
        grad.setColorAt(0.0, QColor(c1))
        grad.setColorAt(1.0, QColor(c2))

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(grad)
        painter.drawEllipse(QRectF(0.5, 0.5, s - 1.0, s - 1.0))

        # Chữ cái viết tắt căn giữa
        initials = _initials_from_name(self._name)
        font = QFont(self.font())
        font.setBold(True)
        font.setPixelSize(max(10, int(s * 0.36)))
        painter.setFont(font)
        painter.setPen(QColor("#FFFFFF"))
        painter.drawText(QRect(0, 0, s, s), Qt.AlignmentFlag.AlignCenter, initials)

        # Chấm trạng thái ở góc dưới phải
        if self._status is not None:
            dot_d = max(10.0, round(s * 0.28))
            ring_w = 2.0
            cx = s - dot_d / 2.0 - 0.5
            cy = s - dot_d / 2.0 - 0.5
            dot_rect = QRectF(cx - dot_d / 2.0, cy - dot_d / 2.0, dot_d, dot_d)

            painter.setPen(QPen(QColor(self._ring_color), ring_w))
            painter.setBrush(self._status_color())
            painter.drawEllipse(dot_rect)

        painter.end()
