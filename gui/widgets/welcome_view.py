"""
gui/widgets/welcome_view.py - Màn hình chào mừng khi chưa chọn người trò chuyện.
"""

import html
from typing import Optional

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPen
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

import config
from gui.icons import get_pixmap
from gui.theme import LIGHT_PALETTE, ThemePalette


class _GradientLogoWidget(QWidget):
    """Biểu tượng tròn phủ dải màu 45° đặc trưng (#00171F → #003459 → #007EA7 → #00A8E8 → #E6F9FF)."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._palette = LIGHT_PALETTE
        self.setFixedSize(84, 84)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

    def apply_theme(self, palette: ThemePalette) -> None:
        self._palette = palette
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Vòng hào quang Ice Cyan nhẹ bao quanh
        halo_color = QColor("#00A8E8")
        halo_color.setAlpha(45 if self._palette.mode == "light" else 60)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(halo_color)
        painter.drawEllipse(QRectF(2, 2, 80, 80))

        # Lõi gradient 45 độ từ dưới trái lên trên phải
        grad = QLinearGradient(8, 76, 76, 8)
        grad.setColorAt(0.0, QColor("#00171F"))
        grad.setColorAt(0.32, QColor("#003459"))
        grad.setColorAt(0.68, QColor("#007EA7"))
        grad.setColorAt(0.92, QColor("#00A8E8"))
        grad.setColorAt(1.0, QColor("#E6F9FF"))

        painter.setBrush(grad)
        painter.setPen(QPen(QColor("#E6F9FF"), 1.5))
        painter.drawEllipse(QRectF(9, 9, 66, 66))

        # Icon chat ở tâm
        pm = get_pixmap("message_circle", "#FFFFFF", 30)
        px_x = (self.width() - 30) // 2
        px_y = (self.height() - 30) // 2
        painter.drawPixmap(px_x, px_y, pm)
        painter.end()


class WelcomeView(QWidget):
    """Giao diện trống (Empty State) hiển thị thông tin kết nối LAN và hướng dẫn nhanh."""

    def __init__(
        self,
        username: str,
        my_ip: str,
        my_tcp_port: int,
        palette: ThemePalette = LIGHT_PALETTE,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self._username = username
        self._my_ip = my_ip
        self._my_tcp_port = my_tcp_port
        self._palette = palette
        self._peer_count = 0

        self._build_ui()
        self.apply_theme(palette)

    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(32, 32, 32, 32)
        outer.setAlignment(Qt.AlignmentFlag.AlignCenter)

        center_col = QVBoxLayout()
        center_col.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        center_col.setSpacing(12)

        self.logo = _GradientLogoWidget()
        center_col.addWidget(self.logo, 0, Qt.AlignmentFlag.AlignHCenter)

        self.lbl_title = QLabel("LAN Chat & File Sharing")
        title_font = QFont(self.font())
        title_font.setBold(True)
        title_font.setPixelSize(22)
        self.lbl_title.setFont(title_font)
        self.lbl_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        center_col.addWidget(self.lbl_title)

        self.lbl_desc = QLabel(
            "Chọn một người dùng ở danh sách bên trái để bắt đầu trò chuyện\n"
            "hoặc kéo thả tập tin gửi trực tiếp qua mạng nội bộ."
        )
        self.lbl_desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_desc.setWordWrap(True)
        self.lbl_desc.setMaximumWidth(440)
        center_col.addWidget(self.lbl_desc)

        # Card thông tin mạng LAN
        self.net_card = QFrame()
        self.net_card.setObjectName("WelcomeNetCard")
        self.net_card.setFixedWidth(410)
        card_layout = QVBoxLayout(self.net_card)
        card_layout.setContentsMargins(18, 14, 18, 14)
        card_layout.setSpacing(8)

        row_top = QHBoxLayout()
        row_top.setSpacing(8)
        self.lbl_wifi_icon = QLabel()
        self.lbl_scan_status = QLabel("Đang quét thiết bị trong mạng LAN...")
        scan_font = QFont(self.font())
        scan_font.setWeight(QFont.Weight.DemiBold)
        scan_font.setPixelSize(13)
        self.lbl_scan_status.setFont(scan_font)
        row_top.addWidget(self.lbl_wifi_icon, 0, Qt.AlignmentFlag.AlignVCenter)
        row_top.addWidget(self.lbl_scan_status, 1)
        card_layout.addLayout(row_top)

        safe_user = html.escape(self._username)
        safe_ip = html.escape(self._my_ip)
        self.lbl_meta = QLabel(
            f"Tài khoản: <b>{safe_user}</b>  ·  "
            f"TCP: <b>{safe_ip}:{self._my_tcp_port}</b>  ·  "
            f"UDP Broadcast: <b>{config.DEFAULT_UDP_PORT}</b>"
        )
        self.lbl_meta.setTextFormat(Qt.TextFormat.RichText)
        self.lbl_meta.setWordWrap(True)
        self.lbl_meta.setAlignment(Qt.AlignmentFlag.AlignLeft)
        card_layout.addWidget(self.lbl_meta)

        center_col.addSpacing(4)
        center_col.addWidget(self.net_card, 0, Qt.AlignmentFlag.AlignHCenter)

        # Các chip gợi ý thao tác
        chips_row = QHBoxLayout()
        chips_row.setSpacing(8)
        chips_row.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._chips = []
        for label_text in ("Kéo & thả file để gửi", "Shift+Enter xuống dòng", "Truyền đa file song song"):
            chip = QLabel(label_text)
            chip.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self._chips.append(chip)
            chips_row.addWidget(chip)

        center_col.addSpacing(4)
        center_col.addLayout(chips_row)

        outer.addLayout(center_col)

    def update_peer_count(self, count: int) -> None:
        self._peer_count = max(0, count)
        if self._peer_count == 0:
            self.lbl_scan_status.setText("Đang phát hiện thiết bị trong mạng LAN (chu kỳ 3s)...")
        else:
            self.lbl_scan_status.setText(f"Đã phát hiện {self._peer_count} thiết bị đang hoạt động")

    def apply_theme(self, palette: ThemePalette) -> None:
        self._palette = palette
        self.logo.apply_theme(palette)
        self.setStyleSheet(f"background-color: {palette.bg_chat_canvas};")

        self.lbl_title.setStyleSheet(f"color: {palette.text_primary}; background: transparent;")
        self.lbl_desc.setStyleSheet(f"color: {palette.text_secondary}; font-size: 13px; background: transparent;")

        self.net_card.setStyleSheet(
            f"#WelcomeNetCard {{"
            f"  background-color: {palette.bg_surface};"
            f"  border: 1px solid {palette.border};"
            f"  border-radius: 14px;"
            f"}}"
        )
        self.lbl_wifi_icon.setPixmap(get_pixmap("wifi", palette.accent, 16))
        self.lbl_scan_status.setStyleSheet(f"color: {palette.accent}; background: transparent;")
        self.lbl_meta.setStyleSheet(f"color: {palette.text_secondary}; font-size: 12px; background: transparent;")

        chip_style = (
            f"background-color: {palette.bg_surface_alt};"
            f"color: {palette.text_secondary};"
            f"border: 1px solid {palette.border};"
            f"border-radius: 12px;"
            f"padding: 4px 11px;"
            f"font-size: 11.5px;"
        )
        for chip in self._chips:
            chip.setStyleSheet(chip_style)
