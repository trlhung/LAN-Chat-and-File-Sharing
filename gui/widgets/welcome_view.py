"""
gui/widgets/welcome_view.py - Màn hình chào mừng khi chưa chọn người trò chuyện.
"""

import html
from typing import Optional

from PyQt6.QtCore import QEvent, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPen
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

import config
from gui.icons import get_icon, get_pixmap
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
    """Giao diện trống (Empty State) hiển thị thông tin kết nối LAN, hướng dẫn và thanh Slash Command."""

    command_submitted = pyqtSignal(str)

    def __init__(
        self,
        username: str,
        my_ip: str,
        my_tcp_port: int,
        palette: ThemePalette = LIGHT_PALETTE,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.setObjectName("WelcomeViewRoot")
        self._username = username
        self._my_ip = my_ip
        self._my_tcp_port = my_tcp_port
        self._palette = palette
        self._peer_count = 0
        self._cmd_focused = False

        self._build_ui()
        self.apply_theme(palette)

    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        body_container = QWidget()
        body_layout = QVBoxLayout(body_container)
        body_layout.setContentsMargins(32, 24, 32, 16)
        body_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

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

        body_layout.addLayout(center_col)
        outer.addWidget(body_container, 1)

        # Thanh Slash Command ở cạnh dưới giống MessageComposer
        cmd_container = QWidget()
        cmd_outer = QVBoxLayout(cmd_container)
        cmd_outer.setContentsMargins(14, 8, 14, 12)
        cmd_outer.setSpacing(0)

        self.cmd_pill = QFrame()
        self.cmd_pill.setObjectName("WelcomeCmdPill")
        pill_layout = QHBoxLayout(self.cmd_pill)
        pill_layout.setContentsMargins(14, 5, 8, 5)
        pill_layout.setSpacing(0)

        self.lbl_slash = QLabel("/")
        self.lbl_slash.setTextFormat(Qt.TextFormat.PlainText)
        slash_font = QFont(self.font())
        slash_font.setBold(True)
        slash_font.setPixelSize(14)
        self.lbl_slash.setFont(slash_font)

        self.cmd_input = QLineEdit()
        self.cmd_input.setObjectName("WelcomeCmdInput")
        self.cmd_input.setFrame(False)
        self.cmd_input.setPlaceholderText("help để xem danh sách lệnh")
        inp_font = QFont(self.font())
        inp_font.setPixelSize(13)
        self.cmd_input.setFont(inp_font)
        self.cmd_input.setMinimumHeight(34)
        self.cmd_input.installEventFilter(self)
        self.cmd_input.textEdited.connect(self._on_cmd_text_edited)
        self.cmd_input.returnPressed.connect(self._submit_command)

        self.btn_cmd_send = QPushButton()
        self.btn_cmd_send.setObjectName("WelcomeCmdSendBtn")
        self.btn_cmd_send.setFixedSize(36, 36)
        self.btn_cmd_send.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_cmd_send.setToolTip("Thực thi lệnh (Enter)")
        self.btn_cmd_send.clicked.connect(self._submit_command)

        pill_layout.addWidget(self.lbl_slash, 0, Qt.AlignmentFlag.AlignVCenter)
        pill_layout.addWidget(self.cmd_input, 1, Qt.AlignmentFlag.AlignVCenter)
        pill_layout.addSpacing(6)
        pill_layout.addWidget(self.btn_cmd_send, 0, Qt.AlignmentFlag.AlignVCenter)

        cmd_outer.addWidget(self.cmd_pill)
        outer.addWidget(cmd_container, 0)

    def _on_cmd_text_edited(self, text: str) -> None:
        if text.startswith("/"):
            cleaned = text.lstrip("/")
            if cleaned != text:
                pos = self.cmd_input.cursorPosition()
                removed = len(text) - len(cleaned)
                self.cmd_input.setText(cleaned)
                self.cmd_input.setCursorPosition(max(0, pos - removed))

    def _submit_command(self) -> None:
        raw = self.cmd_input.text().strip()
        if not raw:
            return
        cmd = "/" + raw.lstrip("/")
        self.cmd_input.clear()
        self.command_submitted.emit(cmd)

    def set_command_text(self, cmd: str) -> None:
        cleaned = (cmd or "").lstrip("/")
        self.cmd_input.setText(cleaned)
        self.cmd_input.setCursorPosition(len(cleaned))
        self.cmd_input.setFocus()

    def focus_command_input(self) -> None:
        self.cmd_input.setFocus()

    def eventFilter(self, obj, event) -> bool:
        if obj is self.cmd_input:
            if event.type() == QEvent.Type.FocusIn:
                self._cmd_focused = True
                self._sync_cmd_pill_style()
            elif event.type() == QEvent.Type.FocusOut:
                self._cmd_focused = False
                self._sync_cmd_pill_style()
        return super().eventFilter(obj, event)

    def update_peer_count(self, count: int) -> None:
        self._peer_count = max(0, count)
        if self._peer_count == 0:
            self.lbl_scan_status.setText("Đang phát hiện thiết bị trong mạng LAN (chu kỳ 3s)...")
        else:
            self.lbl_scan_status.setText(f"Đã phát hiện {self._peer_count} thiết bị đang hoạt động")

    def _sync_cmd_pill_style(self) -> None:
        p = self._palette
        border_col = p.accent_bright if self._cmd_focused else p.border_strong
        self.cmd_pill.setStyleSheet(
            f"#WelcomeCmdPill {{"
            f"  background-color: {p.bg_surface};"
            f"  border: 1.5px solid {border_col};"
            f"  border-radius: 20px;"
            f"}}"
        )

    def apply_theme(self, palette: ThemePalette) -> None:
        self._palette = palette
        self.logo.apply_theme(palette)
        self.setStyleSheet(f"#WelcomeViewRoot {{ background-color: {palette.bg_chat_canvas}; }}")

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

        self._sync_cmd_pill_style()
        self.lbl_slash.setStyleSheet(f"color: {palette.accent}; background: transparent;")
        self.cmd_input.setStyleSheet(
            f"#WelcomeCmdInput {{"
            f"  background: transparent;"
            f"  color: {palette.text_primary};"
            f"  border: none;"
            f"  padding: 4px 2px;"
            f"}}"
        )
        self.btn_cmd_send.setIcon(get_icon("send", "#FFFFFF", 16))
        self.btn_cmd_send.setStyleSheet(
            f"#WelcomeCmdSendBtn {{"
            f"  background-color: {palette.accent};"
            f"  border: none;"
            f"  border-radius: 18px;"
            f"}}"
            f"#WelcomeCmdSendBtn:hover {{ background-color: {palette.accent_bright}; }}"
        )
