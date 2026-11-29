"""
gui/widgets/drop_overlay.py - Lớp phủ khi người dùng kéo-thả tập tin vào khung chat.
"""

from typing import Optional

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QPainter, QPen
from PyQt6.QtWidgets import QFrame, QLabel, QVBoxLayout, QWidget

from gui.icons import get_pixmap
from gui.theme import LIGHT_PALETTE, ThemePalette


class DropOverlay(QFrame):
    """Lớp phủ trực quan hiển thị đích nhận file khi kéo thả vào khung trò chuyện."""

    def __init__(self, palette: ThemePalette = LIGHT_PALETTE, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._palette = palette
        self._partner_name = ""
        self._file_count = 1
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self._build_ui()
        self.apply_theme(palette)
        self.setVisible(False)

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(10)

        self.lbl_icon = QLabel()
        self.lbl_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.lbl_title = QLabel("Thả tập tin vào đây để gửi")
        t_font = QFont(self.font())
        t_font.setBold(True)
        t_font.setPixelSize(17)
        self.lbl_title.setFont(t_font)
        self.lbl_title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.lbl_sub = QLabel()
        self.lbl_sub.setTextFormat(Qt.TextFormat.PlainText)
        s_font = QFont(self.font())
        s_font.setPixelSize(13)
        self.lbl_sub.setFont(s_font)
        self.lbl_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout.addWidget(self.lbl_icon)
        layout.addWidget(self.lbl_title)
        layout.addWidget(self.lbl_sub)

    def set_context(self, partner_name: str, file_count: int = 1) -> None:
        self._partner_name = partner_name
        self._file_count = max(1, file_count)
        self.lbl_sub.setText(f"Gửi trực tiếp {self._file_count} tập tin tới {partner_name}")

    def apply_theme(self, palette: ThemePalette) -> None:
        self._palette = palette
        self.lbl_icon.setPixmap(get_pixmap("upload", palette.accent_bright, 42))
        self.lbl_title.setStyleSheet(f"color: {palette.text_primary}; background: transparent;")
        self.lbl_sub.setStyleSheet(f"color: {palette.accent}; background: transparent;")
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        r, g, b, a = self._palette.overlay_rgba
        painter.fillRect(self.rect(), QColor(r, g, b, a))

        pen = QPen(QColor(self._palette.accent_bright), 2.0, Qt.PenStyle.DashLine)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        inset = QRectF(18.0, 18.0, self.width() - 36.0, self.height() - 36.0)
        painter.drawRoundedRect(inset, 16.0, 16.0)
        painter.end()
