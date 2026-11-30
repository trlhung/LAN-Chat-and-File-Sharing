"""
gui/widgets/file_transfer.py - Khay tiến độ truyền nhiều file song song (↑ Gửi / ↓ Nhận).
"""

import html
import os
import subprocess
import sys
import time
from typing import List, Optional, Set

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QFontMetrics
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from gui.icons import get_icon, get_pixmap
from gui.theme import LIGHT_PALETTE, ThemePalette, format_bytes


def _open_target(path: str, folder_only: bool = False) -> None:
    if not path:
        return
    target = os.path.dirname(path) if folder_only and not os.path.isdir(path) else path
    if not os.path.exists(target):
        return
    try:
        if sys.platform == "win32":
            os.startfile(target)  # type: ignore[attr-defined]
        else:
            subprocess.Popen(["xdg-open", target])
    except OSError:
        pass


class TransferRowWidget(QFrame):
    """Một dòng hiển thị tiến độ gửi hoặc nhận cho một tập tin cụ thể."""

    dismissed = pyqtSignal(object)

    def __init__(
        self,
        filename: str,
        direction: str = "download",  # "upload" | "download"
        total_bytes: int = 0,
        local_path: str = "",
        palette: ThemePalette = LIGHT_PALETTE,
        parent: Optional[QWidget] = None,
        transfer_id: str = "",
    ):
        super().__init__(parent)
        self.transfer_id = transfer_id
        self.filename = filename
        self.direction = direction
        self.total_bytes = max(0, total_bytes)
        self.current_bytes = 0
        self.local_path = local_path
        self.state = "running"  # "running" | "success" | "error"
        self.message = ""
        self._palette = palette

        self._last_time = time.monotonic()
        self._last_bytes = 0
        self._speed_bps = 0.0

        self.setObjectName("TransferRowCard")
        self._build_ui()
        self.apply_theme(palette)
        self.update_progress(0, self.total_bytes)

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(10, 7, 10, 7)
        root.setSpacing(5)

        top_row = QHBoxLayout()
        top_row.setSpacing(8)

        self.lbl_dir_icon = QLabel()
        self.lbl_dir_icon.setFixedSize(22, 22)
        self.lbl_dir_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        top_row.addWidget(self.lbl_dir_icon, 0, Qt.AlignmentFlag.AlignVCenter)

        self.lbl_title = QLabel()
        self.lbl_title.setTextFormat(Qt.TextFormat.PlainText)
        t_font = QFont(self.font())
        t_font.setWeight(QFont.Weight.DemiBold)
        t_font.setPixelSize(13)
        self.lbl_title.setFont(t_font)
        self.lbl_title.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.lbl_title.setFixedHeight(18)
        self.lbl_title.setToolTip(f"<span>{html.escape(self.filename)}</span>")
        top_row.addWidget(self.lbl_title, 1)

        self.lbl_meta = QLabel()
        self.lbl_meta.setTextFormat(Qt.TextFormat.PlainText)
        m_font = QFont(self.font())
        m_font.setPixelSize(11)
        self.lbl_meta.setFont(m_font)
        top_row.addWidget(self.lbl_meta, 0)

        self.btn_open_file = QPushButton("Mở file")
        self.btn_open_file.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_open_file.setVisible(False)
        self.btn_open_file.clicked.connect(lambda: _open_target(self.local_path, folder_only=False))
        top_row.addWidget(self.btn_open_file)

        self.btn_open_folder = QPushButton("Thư mục")
        self.btn_open_folder.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_open_folder.setVisible(False)
        self.btn_open_folder.clicked.connect(lambda: _open_target(self.local_path, folder_only=True))
        top_row.addWidget(self.btn_open_folder)

        self.btn_close = QPushButton()
        self.btn_close.setFixedSize(20, 20)
        self.btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_close.setToolTip("Ẩn dòng này")
        self.btn_close.clicked.connect(lambda: self.dismissed.emit(self))
        top_row.addWidget(self.btn_close)

        root.addLayout(top_row)

        self.progress_bar = QProgressBar()
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setFixedHeight(6)
        root.addWidget(self.progress_bar)

        self._refresh_elided_title()

    def _refresh_elided_title(self) -> None:
        prefix = "↑ Gửi: " if self.direction == "upload" else "↓ Nhận: "
        avail = max(120, self.lbl_title.width() if self.lbl_title.width() > 40 else 210)
        fm = QFontMetrics(self.lbl_title.font())
        elided = fm.elidedText(prefix + self.filename, Qt.TextElideMode.ElideMiddle, avail)
        if self.lbl_title.text() != elided:
            self.lbl_title.setText(elided)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if event.size().width() != event.oldSize().width():
            self._refresh_elided_title()

    def update_progress(self, current_bytes: int, total_bytes: int) -> None:
        prev_state = self.state
        self.state = "running"
        self.current_bytes = max(0, current_bytes)
        self.total_bytes = max(0, total_bytes)

        now = time.monotonic()
        dt = now - self._last_time
        delta_b = self.current_bytes - self._last_bytes
        if dt >= 0.15 and delta_b > 0:
            inst_speed = delta_b / dt
            self._speed_bps = inst_speed if self._speed_bps == 0.0 else (0.35 * inst_speed + 0.65 * self._speed_bps)
            self._last_time = now
            self._last_bytes = self.current_bytes

        pct = 100 if self.total_bytes == 0 and self.current_bytes == 0 else (
            min(100, int(self.current_bytes * 100 / self.total_bytes)) if self.total_bytes > 0 else 0
        )
        self.progress_bar.setValue(pct)

        speed_part = f" · {format_bytes(int(self._speed_bps))}/s" if self._speed_bps >= 1024 else ""
        self.lbl_meta.setText(
            f"{format_bytes(self.current_bytes)} / {format_bytes(self.total_bytes)}{speed_part} · {pct}%"
        )
        if prev_state != "running":
            self._sync_colors()

    def mark_finished(self, is_success: bool, message: str, local_path: str = "") -> None:
        if local_path:
            self.local_path = local_path
        self.message = message
        if is_success:
            self.state = "success"
            self.progress_bar.setValue(100)
            size_part = f"{format_bytes(self.total_bytes)} · " if self.total_bytes > 0 else ""
            self.lbl_meta.setText(f"{size_part}Hoàn tất")
        else:
            self.state = "error"
            detail = message[:42] + ("…" if len(message) > 42 else "") if message else "Thất bại"
            self.lbl_meta.setText(f"Lỗi: {detail}")
            self.lbl_meta.setToolTip(f"<span>{html.escape(message)}</span>")

        has_file = bool(self.local_path and os.path.isfile(self.local_path))
        has_folder = bool(self.local_path and os.path.exists(self.local_path))
        self.btn_open_file.setVisible(is_success and has_file)
        self.btn_open_folder.setVisible(is_success and has_folder)
        self._sync_colors()

    def _sync_colors(self) -> None:
        p = self._palette
        self.setStyleSheet(
            f"#TransferRowCard {{"
            f"  background-color: {p.bg_surface};"
            f"  border: 1px solid {p.border};"
            f"  border-radius: 9px;"
            f"}}"
        )

        if self.state == "success":
            bar_color = p.success
            icon_name = "check"
            icon_color = p.success
            meta_color = p.success
        elif self.state == "error":
            bar_color = p.error
            icon_name = "alert"
            icon_color = p.error
            meta_color = p.error
        else:
            bar_color = f"qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {p.bubble_out_start}, stop:1 {p.bubble_out_end})"
            icon_name = "upload" if self.direction == "upload" else "download"
            icon_color = p.accent
            meta_color = p.text_secondary

        self.lbl_dir_icon.setPixmap(get_pixmap(icon_name, icon_color, 14))
        self.lbl_dir_icon.setStyleSheet(
            f"background-color: {p.bg_surface_alt}; border-radius: 6px;"
        )
        self.lbl_title.setStyleSheet(f"color: {p.text_primary}; background: transparent;")
        self.lbl_meta.setStyleSheet(f"color: {meta_color}; background: transparent;")

        self.progress_bar.setStyleSheet(
            f"QProgressBar {{ background-color: {p.bg_app}; border: none; border-radius: 3px; }}"
            f"QProgressBar::chunk {{ background: {bar_color}; border-radius: 3px; }}"
        )

        action_btn_qss = (
            f"QPushButton {{ background-color: {p.bg_surface_alt}; color: {p.accent}; "
            f"border: 1px solid {p.border}; border-radius: 6px; padding: 2px 8px; font-size: 11px; font-weight: 600; }}"
            f"QPushButton:hover {{ background-color: {p.accent}; color: #FFFFFF; border-color: {p.accent}; }}"
        )
        self.btn_open_file.setStyleSheet(action_btn_qss)
        self.btn_open_folder.setStyleSheet(action_btn_qss)

        self.btn_close.setIcon(get_icon("x", p.text_muted, 13))
        self.btn_close.setStyleSheet(
            f"QPushButton {{ background: transparent; border: none; border-radius: 5px; }}"
            f"QPushButton:hover {{ background-color: {p.bg_hover}; }}"
        )

    def apply_theme(self, palette: ThemePalette) -> None:
        self._palette = palette
        self._sync_colors()


class FileTransferTray(QFrame):
    """Khay quản lý nhiều phiên truyền file song song phía trên khung nhập tin nhắn."""

    def __init__(self, palette: ThemePalette = LIGHT_PALETTE, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._palette = palette
        self._rows: List[TransferRowWidget] = []
        self._dismissed_ids: Set[str] = set()

        self.setObjectName("FileTransferTray")
        self._build_ui()
        self.apply_theme(palette)
        self.setVisible(False)

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 8, 12, 8)
        root.setSpacing(6)

        header = QHBoxLayout()
        header.setSpacing(8)
        self.lbl_header_icon = QLabel()
        self.lbl_header_title = QLabel("Truyền tập tin")
        h_font = QFont(self.font())
        h_font.setWeight(QFont.Weight.DemiBold)
        h_font.setPixelSize(12)
        self.lbl_header_title.setFont(h_font)

        self.btn_clear_done = QPushButton("Xóa đã xong")
        self.btn_clear_done.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_clear_done.clicked.connect(self.clear_completed)

        header.addWidget(self.lbl_header_icon, 0, Qt.AlignmentFlag.AlignVCenter)
        header.addWidget(self.lbl_header_title, 1)
        header.addWidget(self.btn_clear_done)
        root.addLayout(header)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setMaximumHeight(156)

        self.rows_host = QWidget()
        self.rows_layout = QVBoxLayout(self.rows_host)
        self.rows_layout.setContentsMargins(0, 0, 2, 0)
        self.rows_layout.setSpacing(5)

        self.scroll.setWidget(self.rows_host)
        root.addWidget(self.scroll)

    @property
    def rows(self) -> List[TransferRowWidget]:
        return list(self._rows)

    def _find_row_by_id(self, transfer_id: str) -> Optional[TransferRowWidget]:
        if not transfer_id:
            return None
        for row in reversed(self._rows):
            if row.transfer_id == transfer_id:
                return row
        return None

    def _find_active_row(self, filename: str, prefer_direction: Optional[str] = None) -> Optional[TransferRowWidget]:
        for row in reversed(self._rows):
            if row.state == "running" and row.filename == filename:
                if prefer_direction is None or row.direction == prefer_direction:
                    return row
        for row in reversed(self._rows):
            if row.state == "running" and row.filename == filename:
                return row
        return None

    def register_outbound(
        self,
        filename: str,
        total_bytes: int,
        local_path: str,
        transfer_id: str = "",
    ) -> TransferRowWidget:
        row = TransferRowWidget(
            filename=filename,
            direction="upload",
            total_bytes=total_bytes,
            local_path=local_path,
            palette=self._palette,
            transfer_id=transfer_id,
        )
        row.dismissed.connect(self._remove_row)
        self._rows.append(row)
        self.rows_layout.addWidget(row)
        self._sync_tray_state()
        return row

    def update_progress_by_id(
        self,
        transfer_id: str,
        direction: str,
        filename: str,
        current_bytes: int,
        total_bytes: int,
    ) -> Optional[TransferRowWidget]:
        if transfer_id and transfer_id in self._dismissed_ids:
            return None
        row = self._find_row_by_id(transfer_id) if transfer_id else self._find_active_row(filename, direction)
        if row is None:
            row = TransferRowWidget(
                filename=filename,
                direction=direction,
                total_bytes=total_bytes,
                local_path="",
                palette=self._palette,
                transfer_id=transfer_id,
            )
            row.dismissed.connect(self._remove_row)
            self._rows.append(row)
            self.rows_layout.addWidget(row)

        row.update_progress(current_bytes, total_bytes)
        self._sync_tray_state()
        return row

    def mark_finished_by_id(
        self,
        transfer_id: str,
        direction: str,
        filename: str,
        is_success: bool,
        message: str,
        fallback_dir: str,
        local_path: str = "",
    ) -> Optional[TransferRowWidget]:
        if transfer_id and transfer_id in self._dismissed_ids:
            self._dismissed_ids.discard(transfer_id)
            return None
        row = self._find_row_by_id(transfer_id) if transfer_id else self._find_active_row(filename, direction)
        if row is None:
            row = TransferRowWidget(
                filename=filename,
                direction=direction,
                total_bytes=0,
                local_path=local_path,
                palette=self._palette,
                transfer_id=transfer_id,
            )
            row.dismissed.connect(self._remove_row)
            self._rows.append(row)
            self.rows_layout.addWidget(row)

        resolved_path = local_path or row.local_path
        if not resolved_path or not os.path.exists(resolved_path):
            candidate = os.path.join(fallback_dir, filename)
            if os.path.exists(candidate):
                resolved_path = candidate
            elif is_success and os.path.isdir(fallback_dir):
                resolved_path = fallback_dir

        row.mark_finished(is_success, message, local_path=resolved_path)
        self._sync_tray_state()
        return row

    def update_progress(self, filename: str, current_bytes: int, total_bytes: int) -> TransferRowWidget:
        row = self._find_active_row(filename)
        if row is None:
            row = TransferRowWidget(
                filename=filename,
                direction="download",
                total_bytes=total_bytes,
                local_path="",
                palette=self._palette,
            )
            row.dismissed.connect(self._remove_row)
            self._rows.append(row)
            self.rows_layout.addWidget(row)

        row.update_progress(current_bytes, total_bytes)
        self._sync_tray_state()
        return row

    def mark_finished(
        self,
        filename: str,
        is_success: bool,
        message: str,
        fallback_dir: str,
    ) -> TransferRowWidget:
        row = self._find_active_row(filename)
        if row is None:
            row = TransferRowWidget(
                filename=filename,
                direction="download",
                total_bytes=0,
                local_path="",
                palette=self._palette,
            )
            row.dismissed.connect(self._remove_row)
            self._rows.append(row)
            self.rows_layout.addWidget(row)

        resolved_path = row.local_path
        if not resolved_path or not os.path.exists(resolved_path):
            candidate = os.path.join(fallback_dir, filename)
            if os.path.exists(candidate):
                resolved_path = candidate
            elif is_success and os.path.isdir(fallback_dir):
                resolved_path = fallback_dir

        row.mark_finished(is_success, message, local_path=resolved_path)
        self._sync_tray_state()
        return row

    def clear_completed(self) -> None:
        to_remove = [r for r in self._rows if r.state != "running"]
        for row in to_remove:
            self._remove_row(row)

    def _remove_row(self, row: TransferRowWidget) -> None:
        if row.state == "running" and row.transfer_id:
            self._dismissed_ids.add(row.transfer_id)
        if row in self._rows:
            self._rows.remove(row)
        self.rows_layout.removeWidget(row)
        row.hide()
        row.setParent(None)
        row.deleteLater()
        self._sync_tray_state()

    def _sync_tray_state(self) -> None:
        count = len(self._rows)
        self.setVisible(count > 0)
        if count == 0:
            return

        running = sum(1 for r in self._rows if r.state == "running")
        done = count - running
        if running > 0:
            self.lbl_header_title.setText(f"Đang truyền {running} tập tin")
        else:
            self.lbl_header_title.setText(f"Phiên truyền gần đây ({done})")

        self.btn_clear_done.setVisible(done > 0)

        # Điều chỉnh chiều cao scroll vừa khít 1..3 dòng
        row_h = 54
        target_h = min(168, count * row_h + max(0, count - 1) * 5 + 4)
        self.scroll.setFixedHeight(target_h)

    def apply_theme(self, palette: ThemePalette) -> None:
        self._palette = palette
        self.setStyleSheet(
            f"#FileTransferTray {{"
            f"  background-color: {palette.bg_surface_alt};"
            f"  border-top: 1px solid {palette.border};"
            f"}}"
        )
        self.scroll.setStyleSheet("background: transparent;")
        self.rows_host.setStyleSheet("background: transparent;")
        self.lbl_header_icon.setPixmap(get_pixmap("file", palette.accent, 14))
        self.lbl_header_title.setStyleSheet(f"color: {palette.text_primary}; background: transparent;")
        self.btn_clear_done.setStyleSheet(
            f"QPushButton {{ background: transparent; color: {palette.accent}; border: none; font-size: 11.5px; font-weight: 600; }}"
            f"QPushButton:hover {{ text-decoration: underline; }}"
        )
        for row in self._rows:
            row.apply_theme(palette)
