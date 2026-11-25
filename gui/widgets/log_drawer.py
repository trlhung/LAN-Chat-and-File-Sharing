"""
gui/widgets/log_drawer.py - Ngăn Nhật ký hệ thống & mạng có thể đóng/mở gọn ở cạnh dưới.
"""

from collections import deque
import html
import time
from typing import Deque, Optional, Tuple

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from gui.icons import get_icon, get_pixmap
from gui.theme import LIGHT_PALETTE, ThemePalette


def _classify_log_level(text: str) -> str:
    lower = (text or "").lower()
    if any(k in lower for k in ("lỗi", "error", "thất bại", "không thể", "failed")):
        return "error"
    if any(k in lower for k in ("offline", "ngắt", "mất", "cảnh báo", "warn")):
        return "warning"
    if any(k in lower for k in ("hoàn tất", "thành công", "khởi động")):
        return "success"
    if any(k in lower for k in ("peer", "tin nhắn mới", "trạng thái")):
        return "peer"
    return "info"


class SystemLogDrawer(QFrame):
    """Ngăn Nhật ký hệ thống trượt mở ở cạnh dưới khung Chat."""

    closed = pyqtSignal()
    count_changed = pyqtSignal(int)

    def __init__(self, palette: ThemePalette = LIGHT_PALETTE, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._palette = palette
        self._entries: Deque[Tuple[str, str, str]] = deque(maxlen=500)

        self.setObjectName("LogDrawer")
        self.setFixedHeight(176)
        self._build_ui()
        self.apply_theme(palette)
        self.setVisible(False)

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.header = QFrame()
        self.header.setObjectName("LogDrawerHeader")
        h_layout = QHBoxLayout(self.header)
        h_layout.setContentsMargins(12, 6, 10, 6)
        h_layout.setSpacing(8)

        self.lbl_icon = QLabel()
        self.lbl_title = QLabel("Nhật ký hệ thống & Mạng")
        t_font = QFont(self.font())
        t_font.setWeight(QFont.Weight.DemiBold)
        t_font.setPixelSize(12)
        self.lbl_title.setFont(t_font)

        self.lbl_count = QLabel("0")
        c_font = QFont(self.font())
        c_font.setBold(True)
        c_font.setPixelSize(11)
        self.lbl_count.setFont(c_font)
        self.lbl_count.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.btn_clear = QPushButton(" Xóa")
        self.btn_clear.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_clear.clicked.connect(self.clear_logs)

        self.btn_close = QPushButton()
        self.btn_close.setFixedSize(24, 24)
        self.btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_close.setToolTip("Đóng nhật ký")
        self.btn_close.clicked.connect(self._on_close)

        h_layout.addWidget(self.lbl_icon, 0, Qt.AlignmentFlag.AlignVCenter)
        h_layout.addWidget(self.lbl_title)
        h_layout.addWidget(self.lbl_count)
        h_layout.addStretch(1)
        h_layout.addWidget(self.btn_clear)
        h_layout.addWidget(self.btn_close)

        root.addWidget(self.header)

        self.log_view = QPlainTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setMaximumBlockCount(500)
        self.log_view.setFrameShape(QFrame.Shape.NoFrame)
        mono = QFont("Cascadia Code")
        mono.setStyleHint(QFont.StyleHint.Monospace)
        mono.setPixelSize(12)
        self.log_view.setFont(mono)
        root.addWidget(self.log_view, 1)

    @property
    def log_count(self) -> int:
        return len(self._entries)

    def _on_close(self) -> None:
        self.setVisible(False)
        self.closed.emit()

    def append_log(self, text: str, level: Optional[str] = None) -> None:
        lvl = level or _classify_log_level(text)
        ts = time.strftime("%H:%M:%S")
        self._entries.append((ts, lvl, text))
        self.log_view.appendHtml(self._format_entry_html(ts, lvl, text))
        sb = self.log_view.verticalScrollBar()
        sb.setValue(sb.maximum())
        self._sync_count_label()
        self.count_changed.emit(len(self._entries))

    def clear_logs(self) -> None:
        self._entries.clear()
        self.log_view.clear()
        self._sync_count_label()
        self.count_changed.emit(0)

    def _sync_count_label(self) -> None:
        self.lbl_count.setText(str(len(self._entries)))

    def _format_entry_html(self, ts: str, level: str, text: str) -> str:
        p = self._palette
        tag_map = {
            "error": ("ERR", p.error),
            "warning": ("WARN", p.warning),
            "success": ("OK", p.success),
            "peer": ("PEER", p.accent),
            "info": ("INFO", p.text_secondary),
        }
        tag, color = tag_map.get(level, ("INFO", p.text_secondary))
        safe = html.escape(text)
        return (
            f'<span style="color:{p.text_muted};">[{ts}]</span> '
            f'<b style="color:{color};">[{tag}]</b> '
            f'<span style="color:{p.drawer_text};">{safe}</span>'
        )

    def apply_theme(self, palette: ThemePalette) -> None:
        self._palette = palette
        self.setStyleSheet(
            f"#LogDrawer {{"
            f"  background-color: {palette.drawer_bg};"
            f"  border-top: 1px solid {palette.border_strong};"
            f"}}"
            f"#LogDrawerHeader {{"
            f"  background-color: {palette.bg_surface_alt};"
            f"  border-bottom: 1px solid {palette.border};"
            f"}}"
        )
        self.lbl_icon.setPixmap(get_pixmap("terminal", palette.accent, 14))
        self.lbl_title.setStyleSheet(f"color: {palette.text_primary}; background: transparent;")
        self.lbl_count.setStyleSheet(
            f"background-color: {palette.bg_surface}; color: {palette.accent}; "
            f"border: 1px solid {palette.border}; border-radius: 8px; padding: 1px 7px;"
        )
        self.btn_clear.setIcon(get_icon("trash", palette.text_secondary, 13))
        self.btn_clear.setStyleSheet(
            f"QPushButton {{ background: transparent; color: {palette.text_secondary}; border: none; border-radius: 6px; padding: 3px 7px; font-size: 11.5px; }}"
            f"QPushButton:hover {{ background-color: {palette.bg_hover}; color: {palette.text_primary}; }}"
        )
        self.btn_close.setIcon(get_icon("x", palette.text_secondary, 14))
        self.btn_close.setStyleSheet(
            f"QPushButton {{ background: transparent; border: none; border-radius: 6px; }}"
            f"QPushButton:hover {{ background-color: {palette.bg_hover}; }}"
        )
        self.log_view.setStyleSheet(
            f"QPlainTextEdit {{ background-color: {palette.drawer_bg}; color: {palette.drawer_text}; padding: 6px 10px; border: none; }}"
        )

        # Render lại toàn bộ log theo palette mới để màu sắc luôn sắc nét
        if self._entries:
            self.log_view.clear()
            for ts, lvl, text in self._entries:
                self.log_view.appendHtml(self._format_entry_html(ts, lvl, text))
            sb = self.log_view.verticalScrollBar()
            sb.setValue(sb.maximum())
