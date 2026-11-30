"""
gui/widgets/command_popup.py - Hộp thoại nổi liệt kê các Slash Commands ngay trên ô nhập.
"""

from typing import List, Optional, Tuple

from PyQt6.QtCore import QPoint, Qt, pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from gui.icons import get_icon, get_pixmap
from gui.theme import LIGHT_PALETTE, ThemePalette

# (Nhãn hiển thị, template điền sẵn / thực thi, mô tả ngắn)
SLASH_COMMANDS: Tuple[Tuple[str, str, str], ...] = (
    ("/help", "/help", "Hiển thị danh sách lệnh nhanh"),
    ("/list", "/list", "Xem danh sách người dùng đang trực tuyến"),
    ("/chat <tên>", "/chat ", "Mở khung trò chuyện với peer"),
    ("/send <đường_dẫn>", "/send ", "Gửi tệp cho đối tác (để trống để chọn file)"),
    ("/status <online|away>", "/status ", "Đổi trạng thái trực tuyến của bạn"),
    ("/leave", "/leave", "Rời cuộc trò chuyện hiện tại"),
    ("/quit", "/quit", "Đóng ứng dụng an toàn"),
)


class _CommandRowButton(QPushButton):
    """Một dòng lệnh có thể bấm chọn trong CommandListPopup."""

    def __init__(
        self,
        cmd_label: str,
        template: str,
        desc: str,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.template = template
        self.setObjectName("CommandPopupRow")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFlat(True)
        self.setMinimumHeight(34)

        row = QHBoxLayout(self)
        row.setContentsMargins(10, 6, 10, 6)
        row.setSpacing(10)

        self.lbl_cmd = QLabel(cmd_label)
        self.lbl_cmd.setTextFormat(Qt.TextFormat.PlainText)
        self.lbl_cmd.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        cmd_font = QFont(self.font())
        cmd_font.setBold(True)
        cmd_font.setPixelSize(12)
        self.lbl_cmd.setFont(cmd_font)
        self.lbl_cmd.setMinimumWidth(148)

        self.lbl_desc = QLabel(desc)
        self.lbl_desc.setTextFormat(Qt.TextFormat.PlainText)
        self.lbl_desc.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        desc_font = QFont(self.font())
        desc_font.setPixelSize(12)
        self.lbl_desc.setFont(desc_font)

        row.addWidget(self.lbl_cmd, 0)
        row.addWidget(self.lbl_desc, 1)

    def apply_theme(self, palette: ThemePalette) -> None:
        self.setStyleSheet(
            f"#CommandPopupRow {{"
            f"  background-color: transparent;"
            f"  border: none;"
            f"  border-radius: 8px;"
            f"  text-align: left;"
            f"}}"
            f"#CommandPopupRow:hover {{"
            f"  background-color: {palette.bg_hover};"
            f"}}"
        )
        self.lbl_cmd.setStyleSheet(f"color: {palette.accent}; background: transparent;")
        self.lbl_desc.setStyleSheet(f"color: {palette.text_secondary}; background: transparent;")


class CommandListPopup(QFrame):
    """Popup hiển thị danh sách Slash Commands ngay phía trên ô nhập."""

    command_chosen = pyqtSignal(str)

    def __init__(
        self,
        palette: ThemePalette = LIGHT_PALETTE,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        self._palette = palette
        self._rows: List[_CommandRowButton] = []
        self.setObjectName("CommandPopup")
        self._build_ui()
        self.apply_theme(palette)

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(4)

        header = QHBoxLayout()
        header.setContentsMargins(6, 2, 4, 6)
        header.setSpacing(6)

        self.lbl_icon = QLabel()
        self.lbl_icon.setFixedSize(16, 16)
        self.lbl_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.lbl_title = QLabel("Danh sách lệnh (Slash Commands)")
        self.lbl_title.setTextFormat(Qt.TextFormat.PlainText)
        t_font = QFont(self.font())
        t_font.setBold(True)
        t_font.setPixelSize(12)
        self.lbl_title.setFont(t_font)

        self.lbl_hint = QLabel("Bấm để chọn")
        self.lbl_hint.setTextFormat(Qt.TextFormat.PlainText)
        h_font = QFont(self.font())
        h_font.setPixelSize(11)
        self.lbl_hint.setFont(h_font)

        self.btn_close = QPushButton()
        self.btn_close.setFixedSize(22, 22)
        self.btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_close.setToolTip("Đóng")
        self.btn_close.clicked.connect(self.hide)

        header.addWidget(self.lbl_icon)
        header.addWidget(self.lbl_title)
        header.addStretch(1)
        header.addWidget(self.lbl_hint)
        header.addWidget(self.btn_close)
        root.addLayout(header)

        for cmd_label, template, desc in SLASH_COMMANDS:
            btn = _CommandRowButton(cmd_label, template, desc, parent=self)
            btn.clicked.connect(lambda _checked=False, tpl=template: self._pick(tpl))
            self._rows.append(btn)
            root.addWidget(btn)

    def _pick(self, template: str) -> None:
        self.hide()
        self.command_chosen.emit(template)

    def show_above(self, anchor: QWidget) -> None:
        """Hiển thị hộp thoại ngay phía trên ô nhập anchor và kẹp trong màn hình."""
        target_w = max(360, min(520, anchor.width()))
        self.setFixedWidth(target_w)
        if self.layout() is not None:
            self.layout().activate()
        self.adjustSize()

        popup_w = max(self.width(), self.sizeHint().width())
        popup_h = max(self.height(), self.sizeHint().height())

        anchor_top_left = anchor.mapToGlobal(QPoint(0, 0))
        anchor_bottom_left = anchor.mapToGlobal(QPoint(0, anchor.height()))
        x = anchor_top_left.x()
        y = anchor_top_left.y() - popup_h - 8

        screen = QApplication.screenAt(anchor_top_left) or QApplication.primaryScreen()
        if screen is not None:
            avail = screen.availableGeometry()
            if y < avail.top() + 8:
                y = anchor_bottom_left.y() + 8
            max_x = max(avail.left() + 4, avail.right() - popup_w - 4)
            max_y = max(avail.top() + 4, avail.bottom() - popup_h - 4)
            x = max(avail.left() + 4, min(x, max_x))
            y = max(avail.top() + 4, min(y, max_y))

        self.move(QPoint(x, y))
        self.show()
        self.raise_()

    def apply_theme(self, palette: ThemePalette) -> None:
        self._palette = palette
        self.setStyleSheet(
            f"#CommandPopup {{"
            f"  background-color: {palette.bg_surface};"
            f"  border: 1px solid {palette.border_strong};"
            f"  border-radius: 12px;"
            f"}}"
        )
        self.lbl_icon.setPixmap(get_pixmap("terminal", palette.accent, 14))
        self.lbl_title.setStyleSheet(f"color: {palette.text_primary}; background: transparent;")
        self.lbl_hint.setStyleSheet(f"color: {palette.text_muted}; background: transparent;")
        self.btn_close.setIcon(get_icon("x", palette.text_muted, 13))
        self.btn_close.setStyleSheet(
            f"QPushButton {{ background: transparent; border: none; border-radius: 5px; }}"
            f"QPushButton:hover {{ background-color: {palette.bg_hover}; }}"
        )
        for row in self._rows:
            row.apply_theme(palette)
