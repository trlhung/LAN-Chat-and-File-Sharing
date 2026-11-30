"""
gui/widgets/chat_bubble.py - Bong bóng tin nhắn & Thẻ file inline với gom cụm chuẩn Messenger/Telegram.
"""

import html
import math
import os
import re
import subprocess
import sys
from typing import Dict, Optional, Tuple

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import (
    QColor,
    QFont,
    QFontMetrics,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QTextDocument,
)
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from gui.icons import get_icon, get_pixmap
from gui.theme import LIGHT_PALETTE, ThemePalette, format_bytes
from gui.widgets.avatar import AvatarWidget
from gui.widgets.video_player import (
    InlineVideoPlayerWidget,
    is_multimedia_available,
    is_playable_video,
)

_URL_RE = re.compile(r"""(https?://[^\s<>"']+)""")


def _format_message_html(raw_text: str, link_color: str) -> str:
    """Escape HTML an toàn, giữ xuống dòng và làm nổi bật URL http/https (không hỏng '&')."""
    parts = _URL_RE.split(raw_text or "")
    out = []
    for idx, part in enumerate(parts):
        if idx % 2 == 1:
            href = html.escape(part, quote=True)
            label = html.escape(part)
            out.append(
                f'<a href="{href}" style="color: {link_color}; text-decoration: underline;">{label}</a>'
            )
        else:
            out.append(html.escape(part))
    return "".join(out).replace("\r\n", "\n").replace("\r", "\n").replace("\n", "<br>")


def _corner_radii(is_me: bool, group_pos: str) -> Tuple[float, float, float, float]:
    """Trả về bán kính 4 góc (tl, tr, br, bl) theo hướng tin nhắn và vị trí trong cụm."""
    big = 16.0
    small = 5.0
    if is_me:
        if group_pos == "first":
            return (big, big, small, big)
        if group_pos == "middle":
            return (big, small, small, big)
        if group_pos == "last":
            return (big, small, big, big)
        return (big, big, small, big)  # solo
    else:
        if group_pos == "first":
            return (big, big, big, small)
        if group_pos == "middle":
            return (small, big, big, small)
        if group_pos == "last":
            return (small, big, big, big)
        return (big, big, big, small)  # solo


def _open_local_path(path: str, folder_only: bool = False) -> None:
    """Mở file hoặc thư mục chứa file một cách an toàn."""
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


class _BubbleSurface(QFrame):
    """Nền bong bóng vẽ tùy chỉnh bằng QPainterPath hỗ trợ bo từng góc và gradient."""

    def __init__(
        self,
        is_me: bool,
        group_pos: str = "solo",
        card_mode: bool = False,
        palette: ThemePalette = LIGHT_PALETTE,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self._is_me = is_me
        self._group_pos = group_pos
        self._card_mode = card_mode
        self._palette = palette
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

    def set_group_pos(self, group_pos: str) -> None:
        if self._group_pos != group_pos:
            self._group_pos = group_pos
            self.update()

    def apply_theme(self, palette: ThemePalette) -> None:
        self._palette = palette
        self.update()

    def paintEvent(self, event) -> None:
        w = float(self.width())
        h = float(self.height())
        if w <= 2 or h <= 2:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        inset = 0.5
        x, y = inset, inset
        rw = w - 2.0 * inset
        rh = h - 2.0 * inset
        right = x + rw
        bottom = y + rh

        tl, tr, br, bl = _corner_radii(self._is_me, self._group_pos)
        cap = min(rw / 2.0, rh / 2.0)
        tl, tr, br, bl = min(tl, cap), min(tr, cap), min(br, cap), min(bl, cap)

        path = QPainterPath()
        path.moveTo(x + tl, y)
        path.lineTo(right - tr, y)
        if tr > 0:
            path.arcTo(right - 2 * tr, y, 2 * tr, 2 * tr, 90, -90)
        path.lineTo(right, bottom - br)
        if br > 0:
            path.arcTo(right - 2 * br, bottom - 2 * br, 2 * br, 2 * br, 0, -90)
        path.lineTo(x + bl, bottom)
        if bl > 0:
            path.arcTo(x, bottom - 2 * bl, 2 * bl, 2 * bl, 270, -90)
        path.lineTo(x, y + tl)
        if tl > 0:
            path.arcTo(x, y, 2 * tl, 2 * tl, 180, -90)
        path.closeSubpath()

        p = self._palette
        if self._card_mode:
            if self._is_me:
                painter.setBrush(QColor(p.bg_surface_alt))
                painter.setPen(QPen(QColor(p.border_strong), 1.0))
            else:
                painter.setBrush(QColor(p.bg_surface))
                painter.setPen(QPen(QColor(p.border), 1.0))
        elif self._is_me:
            grad = QLinearGradient(0.0, 0.0, w, h)
            grad.setColorAt(0.0, QColor(p.bubble_out_start))
            grad.setColorAt(1.0, QColor(p.bubble_out_end))
            painter.setBrush(grad)
            painter.setPen(Qt.PenStyle.NoPen)
        else:
            painter.setBrush(QColor(p.bubble_in_bg))
            painter.setPen(QPen(QColor(p.bubble_in_border), 1.0))

        painter.drawPath(path)
        painter.end()


class ChatMessageWidget(QWidget):
    """Widget hiển thị một tin nhắn văn bản dưới dạng bong bóng căn trái/phải."""

    def __init__(
        self,
        msg: Dict,
        group_pos: str = "solo",
        palette: ThemePalette = LIGHT_PALETTE,
        max_bubble_width: int = 440,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self._msg = msg
        self._is_me = bool(msg.get("is_me", False))
        self._sender = str(msg.get("sender", "Unknown"))
        self._raw_text = str(msg.get("text", ""))
        self._time_str = str(msg.get("time", ""))
        self._group_pos = group_pos
        self._palette = palette
        self._max_bubble_width = max(200, max_bubble_width)

        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        self._build_ui()
        self.apply_theme(palette)
        self._update_group_visibility()
        self._update_text_geometry()

    def _build_ui(self) -> None:
        self._root_layout = QHBoxLayout(self)
        self._root_layout.setContentsMargins(16, 2, 16, 2)
        self._root_layout.setSpacing(8)

        if self._is_me:
            self._root_layout.addStretch(1)

        # Cột avatar cố định 28px cho tin nhắn đến
        self._avatar_col: Optional[QVBoxLayout] = None
        self.avatar: Optional[AvatarWidget] = None
        if not self._is_me:
            self._avatar_holder = QWidget()
            self._avatar_holder.setFixedWidth(28)
            av_layout = QVBoxLayout(self._avatar_holder)
            av_layout.setContentsMargins(0, 0, 0, 0)
            av_layout.addStretch(1)
            self.avatar = AvatarWidget(
                name=self._sender,
                size=28,
                status=None,
                palette=self._palette,
            )
            av_layout.addWidget(self.avatar, 0, Qt.AlignmentFlag.AlignBottom)
            self._root_layout.addWidget(self._avatar_holder)

        # Cột nội dung (Tên người gửi + Bong bóng)
        bubble_col = QVBoxLayout()
        bubble_col.setContentsMargins(0, 0, 0, 0)
        bubble_col.setSpacing(3)

        self.lbl_sender: Optional[QLabel] = None
        if not self._is_me:
            self.lbl_sender = QLabel(self._sender)
            self.lbl_sender.setTextFormat(Qt.TextFormat.PlainText)
            s_font = QFont(self.font())
            s_font.setWeight(QFont.Weight.DemiBold)
            s_font.setPixelSize(11)
            self.lbl_sender.setFont(s_font)
            bubble_col.addWidget(self.lbl_sender, 0, Qt.AlignmentFlag.AlignLeft)

        self.surface = _BubbleSurface(
            is_me=self._is_me,
            group_pos=self._group_pos,
            card_mode=False,
            palette=self._palette,
        )
        self.surface.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Minimum)

        surf_layout = QVBoxLayout(self.surface)
        surf_layout.setContentsMargins(13, 8, 13, 7)
        surf_layout.setSpacing(3)

        self.lbl_text = QLabel()
        self.lbl_text.setTextFormat(Qt.TextFormat.RichText)
        self.lbl_text.setOpenExternalLinks(True)
        self.lbl_text.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
            | Qt.TextInteractionFlag.LinksAccessibleByMouse
        )
        msg_font = QFont(self.font())
        msg_font.setPixelSize(13)
        self.lbl_text.setFont(msg_font)
        surf_layout.addWidget(self.lbl_text)

        short_time = self._time_str[:5] if len(self._time_str) >= 5 else self._time_str
        self.lbl_time = QLabel(short_time)
        t_font = QFont(self.font())
        t_font.setPixelSize(10)
        self.lbl_time.setFont(t_font)
        self.lbl_time.setAlignment(Qt.AlignmentFlag.AlignRight)
        surf_layout.addWidget(self.lbl_time, 0, Qt.AlignmentFlag.AlignRight)

        bubble_col.addWidget(
            self.surface,
            0,
            Qt.AlignmentFlag.AlignRight if self._is_me else Qt.AlignmentFlag.AlignLeft,
        )

        self._root_layout.addLayout(bubble_col)

        if not self._is_me:
            self._root_layout.addStretch(1)

    @property
    def is_me(self) -> bool:
        return self._is_me

    @property
    def sender_name(self) -> str:
        return self._sender

    def set_group_pos(self, group_pos: str) -> None:
        """Cập nhật vị trí trong cụm (solo/first/middle/last) mà không tạo lại widget."""
        if self._group_pos != group_pos:
            self._group_pos = group_pos
            self.surface.set_group_pos(group_pos)
            self._update_group_visibility()

    def _update_group_visibility(self) -> None:
        top_m = 7 if self._group_pos in ("solo", "first") else 1
        bot_m = 6 if self._group_pos in ("solo", "last") else 1
        self._root_layout.setContentsMargins(16, top_m, 16, bot_m)

        if self.lbl_sender is not None:
            self.lbl_sender.setVisible(self._group_pos in ("solo", "first"))
        if self.avatar is not None:
            self.avatar.setVisible(self._group_pos in ("solo", "last"))

    def set_max_bubble_width(self, max_w: int) -> None:
        clamped = max(200, max_w)
        if self._max_bubble_width != clamped:
            self._max_bubble_width = clamped
            self._update_text_geometry()

    def _update_text_geometry(self) -> None:
        max_text_w = max(140, self._max_bubble_width - 28)
        doc = QTextDocument()
        doc.setDocumentMargin(0)
        doc.setDefaultFont(self.lbl_text.font())
        doc.setHtml(self._rendered_html())
        doc.setTextWidth(-1)
        ideal_w = math.ceil(doc.idealWidth()) + 2

        if ideal_w <= max_text_w:
            self.lbl_text.setWordWrap(False)
            self.lbl_text.setMinimumWidth(0)
            self.lbl_text.setMaximumWidth(max_text_w)
            self.lbl_text.setMinimumHeight(0)
            self.lbl_text.setMaximumHeight(16777215)
        else:
            self.lbl_text.setWordWrap(True)
            self.lbl_text.setFixedWidth(max_text_w)
            doc.setTextWidth(float(max_text_w))
            needed_h = math.ceil(doc.size().height()) + 2
            self.lbl_text.setMinimumHeight(needed_h)
            self.lbl_text.setMaximumHeight(needed_h + 24)

        self.lbl_text.updateGeometry()
        self.surface.updateGeometry()
        self.updateGeometry()

    def _rendered_html(self) -> str:
        link_color = "#FFFFFF" if self._is_me else self._palette.accent
        return _format_message_html(self._raw_text, link_color)

    def apply_theme(self, palette: ThemePalette) -> None:
        self._palette = palette
        self.surface.apply_theme(palette)
        if self.avatar is not None:
            self.avatar.apply_theme(palette)
        if self.lbl_sender is not None:
            self.lbl_sender.setStyleSheet(f"color: {palette.text_secondary}; background: transparent;")

        self.lbl_text.setText(self._rendered_html())
        text_color = palette.bubble_out_text if self._is_me else palette.bubble_in_text
        self.lbl_text.setStyleSheet(f"color: {text_color}; background: transparent;")

        time_color = palette.bubble_out_time if self._is_me else palette.text_muted
        self.lbl_time.setStyleSheet(f"color: {time_color}; background: transparent;")
        self._update_text_geometry()


class FileBubbleWidget(QWidget):
    """Card hiển thị tập tin đã/đang gửi ngay trong khung chat."""

    def __init__(
        self,
        filename: str,
        total_bytes: int,
        local_path: str = "",
        time_str: str = "",
        is_me: bool = True,
        sender_name: str = "Tôi",
        status: str = "sending",
        detail: str = "",
        palette: ThemePalette = LIGHT_PALETTE,
        max_bubble_width: int = 360,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self._filename = filename
        self._total_bytes = total_bytes
        self._local_path = local_path
        self._time_str = time_str
        self._is_me = is_me
        self._sender = sender_name
        self._status = status  # "sending", "success", "error"
        self._detail = detail
        self._palette = palette
        self._max_bubble_width = min(360, max(260, max_bubble_width))
        self._video_player: Optional[InlineVideoPlayerWidget] = None

        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        self._build_ui()
        self.apply_theme(palette)
        self._sync_status_text()

    def _build_ui(self) -> None:
        root = QHBoxLayout(self)
        root.setContentsMargins(16, 6, 16, 6)
        root.setSpacing(8)

        if self._is_me:
            root.addStretch(1)
        else:
            av_holder = QWidget()
            av_holder.setFixedWidth(28)
            av_l = QVBoxLayout(av_holder)
            av_l.setContentsMargins(0, 0, 0, 0)
            av_l.addStretch(1)
            self.avatar = AvatarWidget(name=self._sender, size=28, status=None, palette=self._palette)
            av_l.addWidget(self.avatar)
            root.addWidget(av_holder)

        self.surface = _BubbleSurface(
            is_me=self._is_me,
            group_pos="solo",
            card_mode=True,
            palette=self._palette,
        )
        self.surface.setFixedWidth(self._max_bubble_width)

        card_layout = QVBoxLayout(self.surface)
        card_layout.setContentsMargins(12, 10, 12, 9)
        card_layout.setSpacing(8)
        self._card_layout = card_layout

        # Hàng trên: icon file + tên + thông tin dung lượng/trạng thái
        top_row = QHBoxLayout()
        top_row.setSpacing(10)

        self.icon_box = QLabel()
        self.icon_box.setFixedSize(40, 40)
        self.icon_box.setAlignment(Qt.AlignmentFlag.AlignCenter)
        top_row.addWidget(self.icon_box, 0, Qt.AlignmentFlag.AlignVCenter)

        info_col = QVBoxLayout()
        info_col.setContentsMargins(0, 0, 0, 0)
        info_col.setSpacing(2)

        self.lbl_filename = QLabel()
        self.lbl_filename.setTextFormat(Qt.TextFormat.PlainText)
        fn_font = QFont(self.font())
        fn_font.setWeight(QFont.Weight.DemiBold)
        fn_font.setPixelSize(13)
        self.lbl_filename.setFont(fn_font)
        self.lbl_filename.setToolTip(f"<span>{html.escape(self._filename)}</span>")

        self.lbl_status = QLabel()
        self.lbl_status.setTextFormat(Qt.TextFormat.PlainText)
        st_font = QFont(self.font())
        st_font.setPixelSize(12)
        self.lbl_status.setFont(st_font)
        self.lbl_status.setWordWrap(True)

        info_col.addWidget(self.lbl_filename)
        info_col.addWidget(self.lbl_status)
        top_row.addLayout(info_col, 1)
        card_layout.addLayout(top_row)

        # Hàng dưới: nút Phát video / Mở file / Thư mục + giờ gửi
        bottom_row = QHBoxLayout()
        bottom_row.setSpacing(6)

        self.btn_play_video = QPushButton("Phát")
        self.btn_play_video.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_play_video.setVisible(False)
        self.btn_play_video.clicked.connect(self._on_toggle_video_player)

        self.btn_open_file = QPushButton("Mở file")
        self.btn_open_file.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_open_file.clicked.connect(lambda: _open_local_path(self._local_path, folder_only=False))

        self.btn_open_folder = QPushButton("Thư mục")
        self.btn_open_folder.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_open_folder.clicked.connect(lambda: _open_local_path(self._local_path, folder_only=True))

        short_time = self._time_str[:5] if len(self._time_str) >= 5 else self._time_str
        self.lbl_time = QLabel(short_time)
        t_font = QFont(self.font())
        t_font.setPixelSize(11)
        self.lbl_time.setFont(t_font)

        bottom_row.addWidget(self.btn_play_video)
        bottom_row.addWidget(self.btn_open_file)
        bottom_row.addWidget(self.btn_open_folder)
        bottom_row.addStretch(1)
        bottom_row.addWidget(self.lbl_time)
        card_layout.addLayout(bottom_row)

        root.addWidget(self.surface)
        if not self._is_me:
            root.addStretch(1)

        self._refresh_elided_filename()

    def set_max_bubble_width(self, max_w: int) -> None:
        w = min(360, max(250, max_w))
        if self._max_bubble_width != w:
            self._max_bubble_width = w
            self.surface.setFixedWidth(w)
            self._refresh_elided_filename()

    def update_status(self, status: str, detail: str = "", local_path: Optional[str] = None) -> None:
        self._status = status
        if detail:
            self._detail = detail
        if local_path is not None:
            self._local_path = local_path
        self._sync_status_text()
        self._sync_theme_colors()

    def _refresh_elided_filename(self) -> None:
        avail = max(120, self._max_bubble_width - 86)
        fm = QFontMetrics(self.lbl_filename.font())
        self.lbl_filename.setText(fm.elidedText(self._filename, Qt.TextElideMode.ElideMiddle, avail))

    def _sync_status_text(self) -> None:
        size_str = format_bytes(self._total_bytes)
        if self._status == "sending":
            verb = "Đang gửi..." if self._is_me else "Đang nhận..."
            text = f"{size_str} · {verb}"
        elif self._status == "success":
            verb = "Đã gửi thành công" if self._is_me else "Đã nhận thành công"
            text = f"{size_str} · {verb}"
        else:
            reason = f" ({self._detail})" if self._detail else ""
            verb = "Gửi thất bại" if self._is_me else "Nhận thất bại"
            text = f"{size_str} · {verb}{reason}"
        self.lbl_status.setText(text)

        has_path = bool(self._local_path and os.path.exists(self._local_path))
        has_file = has_path and os.path.isfile(self._local_path)
        self.btn_open_file.setVisible(has_file)
        self.btn_open_folder.setVisible(has_path)

        can_play = (
            self._status == "success"
            and has_file
            and is_playable_video(self._local_path)
            and is_multimedia_available()
        )
        self.btn_play_video.setVisible(can_play)
        if not can_play and self._video_player is not None:
            self.cleanup_media()

    def _on_toggle_video_player(self) -> None:
        if self._video_player is not None:
            self.cleanup_media()
            return
        if not (self._local_path and os.path.isfile(self._local_path)):
            self._sync_status_text()
            return
        player = InlineVideoPlayerWidget(palette=self._palette, parent=self.surface)
        player.closed.connect(self.cleanup_media)
        self._card_layout.insertWidget(1, player)
        self._video_player = player
        self.btn_play_video.setText("Ẩn video")
        self._sync_theme_colors()
        player.load_and_play(self._local_path)
        self.updateGeometry()

    def cleanup_media(self) -> None:
        """Dừng trình phát video nội tuyến và giải phóng khóa file trên đĩa."""
        if self._video_player is None:
            return
        player = self._video_player
        self._video_player = None
        player.stop_and_release()
        self._card_layout.removeWidget(player)
        player.hide()
        player.setParent(None)
        player.deleteLater()
        self.btn_play_video.setText("Phát")
        self._sync_theme_colors()
        self.updateGeometry()

    def _sync_theme_colors(self) -> None:
        p = self._palette
        self.lbl_filename.setStyleSheet(f"color: {p.text_primary}; background: transparent;")
        self.lbl_time.setStyleSheet(f"color: {p.text_muted}; background: transparent;")

        if self._status == "success":
            st_color = p.success
            icon_name = "check"
        elif self._status == "error":
            st_color = p.error
            icon_name = "alert"
        else:
            st_color = p.accent
            icon_name = "file"

        self.lbl_status.setStyleSheet(f"color: {st_color}; background: transparent;")
        self.icon_box.setPixmap(get_pixmap(icon_name, st_color, 20))
        self.icon_box.setStyleSheet(
            f"background-color: {p.bg_surface}; border: 1px solid {p.border}; border-radius: 10px;"
        )

        btn_style = (
            f"QPushButton {{"
            f"  background-color: {p.bg_surface};"
            f"  color: {p.accent};"
            f"  border: 1px solid {p.border};"
            f"  border-radius: 7px;"
            f"  padding: 3px 9px;"
            f"  font-size: 11px;"
            f"  font-weight: 600;"
            f"}}"
            f"QPushButton:hover {{"
            f"  background-color: {p.accent};"
            f"  color: #FFFFFF;"
            f"  border-color: {p.accent};"
            f"}}"
        )
        self.btn_open_file.setStyleSheet(btn_style)
        self.btn_open_file.setIcon(get_icon("external_link", p.accent, 12))
        self.btn_open_folder.setStyleSheet(btn_style)
        self.btn_open_folder.setIcon(get_icon("folder", p.accent, 12))

        play_btn_style = (
            f"QPushButton {{"
            f"  background-color: {p.accent};"
            f"  color: #FFFFFF;"
            f"  border: 1px solid {p.accent};"
            f"  border-radius: 7px;"
            f"  padding: 3px 10px;"
            f"  font-size: 11px;"
            f"  font-weight: 600;"
            f"}}"
            f"QPushButton:hover {{"
            f"  background-color: {p.accent_bright};"
            f"  border-color: {p.accent_bright};"
            f"}}"
        )
        self.btn_play_video.setStyleSheet(play_btn_style)
        play_icon_name = "x" if self._video_player is not None else "play"
        self.btn_play_video.setIcon(get_icon(play_icon_name, "#FFFFFF", 12))

    def apply_theme(self, palette: ThemePalette) -> None:
        self._palette = palette
        self.surface.apply_theme(palette)
        if not self._is_me and hasattr(self, "avatar"):
            self.avatar.apply_theme(palette)
        self._sync_theme_colors()
        if self._video_player is not None:
            self._video_player.apply_theme(palette)
