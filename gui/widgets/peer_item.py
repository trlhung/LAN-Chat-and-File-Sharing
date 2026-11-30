"""
gui/widgets/peer_item.py - Card hiển thị thông tin từng Peer trong Sidebar kiểu Telegram.
"""

import html
from typing import Optional

from PyQt6.QtCore import QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from core.models import PeerInfo
from gui.theme import LIGHT_PALETTE, ThemePalette
from gui.widgets.avatar import AvatarWidget


class PeerItemWidget(QFrame):
    """
    Thẻ 2 dòng đại diện một Peer trực tuyến:
      - Trái: Avatar chữ cái + chấm Online/Away
      - Dòng 1: Tên Peer + Thời gian tin gần nhất
      - Dòng 2: Preview tin nhắn (hoặc IP:Port) + Badge unread đỏ
    Cập nhật tại chỗ không tạo lại widget để tránh nhấp nháy mỗi chu kỳ heartbeat 3s.
    """

    clicked = pyqtSignal(str)

    def __init__(
        self,
        peer: PeerInfo,
        palette: ThemePalette = LIGHT_PALETTE,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self._peer = peer
        self._palette = palette
        self._selected = False
        self._hovered = False

        self._raw_name = peer.name
        self._raw_preview = f"{peer.ip}:{peer.tcp_port}"
        self._raw_time = ""
        self._has_chat_preview = False
        self._unread_count = 0

        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(64)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        self._build_ui()
        self.update_peer(peer)
        self.apply_theme(palette)

    def _build_ui(self) -> None:
        root = QHBoxLayout(self)
        root.setContentsMargins(10, 8, 10, 8)
        root.setSpacing(10)

        self.avatar = AvatarWidget(
            name=self._peer.name,
            size=42,
            status=self._peer.status,
            ring_color=self._palette.bg_sidebar,
            palette=self._palette,
        )
        root.addWidget(self.avatar, 0, Qt.AlignmentFlag.AlignVCenter)

        right_col = QVBoxLayout()
        right_col.setContentsMargins(0, 1, 0, 1)
        right_col.setSpacing(3)

        # Dòng 1: Tên + Giờ
        top_row = QHBoxLayout()
        top_row.setContentsMargins(0, 0, 0, 0)
        top_row.setSpacing(6)

        self.lbl_name = QLabel()
        self.lbl_name.setTextFormat(Qt.TextFormat.PlainText)
        name_font = QFont(self.font())
        name_font.setWeight(QFont.Weight.DemiBold)
        name_font.setPixelSize(13)
        self.lbl_name.setFont(name_font)
        self.lbl_name.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.lbl_name.setFixedHeight(18)

        self.lbl_time = QLabel()
        time_font = QFont(self.font())
        time_font.setPixelSize(11)
        self.lbl_time.setFont(time_font)
        self.lbl_time.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        top_row.addWidget(self.lbl_name, 1)
        top_row.addWidget(self.lbl_time, 0)
        right_col.addLayout(top_row)

        # Dòng 2: Preview + Unread badge
        bottom_row = QHBoxLayout()
        bottom_row.setContentsMargins(0, 0, 0, 0)
        bottom_row.setSpacing(6)

        self.lbl_preview = QLabel()
        self.lbl_preview.setTextFormat(Qt.TextFormat.PlainText)
        prev_font = QFont(self.font())
        prev_font.setPixelSize(12)
        self.lbl_preview.setFont(prev_font)
        self.lbl_preview.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.lbl_preview.setFixedHeight(17)

        self.lbl_badge = QLabel()
        badge_font = QFont(self.font())
        badge_font.setBold(True)
        badge_font.setPixelSize(10)
        self.lbl_badge.setFont(badge_font)
        self.lbl_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_badge.setFixedHeight(18)
        self.lbl_badge.setMinimumWidth(18)
        self.lbl_badge.setVisible(False)

        bottom_row.addWidget(self.lbl_preview, 1)
        bottom_row.addWidget(self.lbl_badge, 0, Qt.AlignmentFlag.AlignVCenter)
        right_col.addLayout(bottom_row)

        root.addLayout(right_col, 1)

    @property
    def peer_name(self) -> str:
        return self._peer.name

    def update_peer(self, peer: PeerInfo) -> None:
        """Cập nhật thông tin peer tại chỗ (IP, Port, status) không tạo lại widget."""
        self._peer = peer
        self._raw_name = peer.name
        self.avatar.set_name(peer.name)
        self.avatar.set_status(peer.status)

        status_label = "Away" if peer.status == "away" else "Online"
        safe_name = html.escape(peer.name)
        safe_ip = html.escape(peer.ip)
        self.setToolTip(
            f"<span>{safe_name} ({status_label})<br/>"
            f"TCP: {safe_ip}:{peer.tcp_port}</span>"
        )

        if not self._has_chat_preview:
            self._raw_preview = f"{peer.ip}:{peer.tcp_port}"

        self._refresh_elided_texts()

    def set_last_message(self, preview_text: str, time_str: str) -> None:
        """Cập nhật dòng preview tin nhắn mới nhất và mốc thời gian."""
        clean = " ".join((preview_text or "").splitlines()).strip()
        if clean:
            self._has_chat_preview = True
            self._raw_preview = clean
        if time_str:
            # Rút gọn HH:MM:SS -> HH:MM cho thẻ peer gọn gàng
            self._raw_time = time_str[:5] if len(time_str) >= 5 else time_str
        self._refresh_elided_texts()

    def set_unread(self, count: int) -> None:
        """Cập nhật badge số tin nhắn chưa đọc."""
        self._unread_count = max(0, int(count))
        if self._unread_count > 0:
            text = "99+" if self._unread_count > 99 else str(self._unread_count)
            self.lbl_badge.setText(text)
            pad = 12 if len(text) > 1 else 6
            self.lbl_badge.setFixedWidth(max(18, self.lbl_badge.fontMetrics().horizontalAdvance(text) + pad))
            self.lbl_badge.setVisible(True)
        else:
            self.lbl_badge.setVisible(False)
        self._refresh_elided_texts()

    def set_selected(self, selected: bool) -> None:
        if self._selected != selected:
            self._selected = selected
            self._sync_colors()
            self.update()

    def apply_theme(self, palette: ThemePalette) -> None:
        self._palette = palette
        self._sync_colors()
        self.update()

    def _current_bg_hex(self) -> str:
        if self._selected:
            return self._palette.bg_selected
        if self._hovered:
            return self._palette.bg_hover
        return self._palette.bg_sidebar

    def _sync_colors(self) -> None:
        p = self._palette
        bg_hex = self._current_bg_hex()
        self.avatar.apply_theme(p, ring_color=bg_hex)

        name_color = p.accent if (self._selected and p.mode == "light") else p.text_primary
        self.lbl_name.setStyleSheet(f"color: {name_color}; background: transparent;")
        self.lbl_time.setStyleSheet(f"color: {p.text_muted}; background: transparent;")

        preview_color = p.text_primary if self._unread_count > 0 else p.text_secondary
        self.lbl_preview.setStyleSheet(f"color: {preview_color}; background: transparent;")
        self.lbl_badge.setStyleSheet(
            f"background-color: {p.badge_bg}; color: {p.badge_text}; "
            f"border-radius: 9px; padding: 0px 4px;"
        )

    def _refresh_elided_texts(self) -> None:
        name_avail = max(60, self.lbl_name.width() if self.lbl_name.width() > 20 else 130)
        prev_avail = max(60, self.lbl_preview.width() if self.lbl_preview.width() > 20 else 145)

        fm_name = QFontMetrics(self.lbl_name.font())
        elided_name = fm_name.elidedText(self._raw_name, Qt.TextElideMode.ElideRight, name_avail)
        if self.lbl_name.text() != elided_name:
            self.lbl_name.setText(elided_name)

        fm_prev = QFontMetrics(self.lbl_preview.font())
        elided_prev = fm_prev.elidedText(self._raw_preview, Qt.TextElideMode.ElideRight, prev_avail)
        if self.lbl_preview.text() != elided_prev:
            self.lbl_preview.setText(elided_prev)

        if self.lbl_time.text() != self._raw_time:
            self.lbl_time.setText(self._raw_time)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if event.size().width() != event.oldSize().width():
            self._refresh_elided_texts()

    def enterEvent(self, event) -> None:
        self._hovered = True
        self._sync_colors()
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self._hovered = False
        self._sync_colors()
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self._peer.name)
            event.accept()
            return
        super().mousePressEvent(event)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        p = self._palette
        rect = QRectF(1.0, 1.0, self.width() - 2.0, self.height() - 2.0)

        if self._selected or self._hovered:
            bg_color = QColor(p.bg_selected if self._selected else p.bg_hover)
            painter.setBrush(bg_color)
            if self._selected:
                painter.setPen(QPen(QColor(p.border_strong), 1.0))
            else:
                painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(rect, 10.0, 10.0)

        # Thanh nhấn trái màu accent khi đang chọn
        if self._selected:
            path = QPainterPath()
            bar_rect = QRectF(1.0, 12.0, 3.5, self.height() - 24.0)
            path.addRoundedRect(bar_rect, 1.75, 1.75)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(p.accent_bright))
            painter.drawPath(path)

        painter.end()
