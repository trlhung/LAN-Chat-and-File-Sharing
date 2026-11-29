"""
gui/startup_dialog.py - Hộp thoại thiết lập phiên làm việc (Username & TCP Port) khi khởi chạy.
Cho phép chọn nhanh profile cũ, quét các cổng đang bận trong dải mặc định (5000–5020),
kiểm tra trạng thái cổng theo thời gian thực và bật chế độ phiên sạch không lưu lịch sử.
"""

from dataclasses import dataclass
import os
import socket
import sys
from typing import List, Optional

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QIcon, QLinearGradient, QPainter, QPen
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

import config
from gui.icons import get_icon, get_pixmap
from gui.theme import LIGHT_PALETTE, ThemePalette, build_stylesheet
from network.protocol import DELIMITER, sanitize_name


@dataclass(frozen=True)
class StartupConfig:
    """Cấu hình phiên làm việc người dùng đã chọn từ StartupDialog."""

    username: str
    tcp_port: int
    persist_history: bool = True


def _clean_raw_username(value: str) -> str:
    """Làm sạch tên người dùng nhưng trả về chuỗi rỗng nếu người dùng chưa nhập gì."""
    cleaned = (value or "").replace(DELIMITER, "_").replace("\r", "").replace("\n", "").strip()
    return cleaned


def is_tcp_port_available(port: int, bind_ip: str = "0.0.0.0") -> bool:
    """
    Kiểm tra nhanh một cổng TCP có thể bind được hay không bằng đúng cờ socket của TCPServer.
    Không gọi listen() để tránh tạo hàng đợi kết nối tạm.
    """
    if not (1 <= int(port) <= 65535):
        return False

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        if sys.platform == "win32" and hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        else:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind((bind_ip, int(port)))
        return True
    except OSError:
        return False
    finally:
        try:
            sock.close()
        except OSError:
            pass


def scan_busy_ports(
    start_port: int = config.PORT_SCAN_START,
    end_port: int = config.PORT_SCAN_END,
    bind_ip: str = "0.0.0.0",
) -> List[int]:
    """Quét nhanh và trả về danh sách các cổng TCP đang bận trong khoảng [start_port, end_port]."""
    lo = max(1, min(int(start_port), int(end_port)))
    hi = min(65535, max(int(start_port), int(end_port)))
    return [p for p in range(lo, hi + 1) if not is_tcp_port_available(p, bind_ip=bind_ip)]


def find_first_free_port(
    start_port: int = config.DEFAULT_TCP_PORT,
    max_tries: int = 200,
    bind_ip: str = "0.0.0.0",
) -> int:
    """Tìm cổng TCP trống đầu tiên tính từ start_port."""
    base = max(1, min(65535, int(start_port)))
    upper = min(65535, base + max(1, int(max_tries)) - 1)
    for port in range(base, upper + 1):
        if is_tcp_port_available(port, bind_ip=bind_ip):
            return port
    for port in range(1024, 65536):
        if is_tcp_port_available(port, bind_ip=bind_ip):
            return port
    return base


def load_saved_usernames(history_dir: Optional[str] = None) -> List[str]:
    """Đọc danh sách tên người dùng từng lưu lịch sử, sắp xếp theo lần dùng gần nhất."""
    target_dir = history_dir if history_dir is not None else config.HISTORY_DIR
    if not target_dir or not os.path.isdir(target_dir):
        return []

    entries = []
    try:
        for fname in os.listdir(target_dir):
            if not fname.lower().endswith(".json"):
                continue
            full_path = os.path.join(target_dir, fname)
            if not os.path.isfile(full_path):
                continue
            stem = fname[:-5].strip()
            if not stem:
                continue
            try:
                mtime = os.path.getmtime(full_path)
            except OSError:
                mtime = 0.0
            entries.append((mtime, stem))
    except OSError:
        return []

    entries.sort(key=lambda item: (-item[0], item[1].lower()))
    return [name for _, name in entries]


class _DialogLogoWidget(QWidget):
    """Logo tròn gradient đồng bộ với màn hình Welcome."""

    def __init__(self, size: int = 52, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setFixedSize(size, size)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = float(self.width())
        halo = QColor("#00A8E8")
        halo.setAlpha(45)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(halo)
        painter.drawEllipse(QRectF(1.5, 1.5, w - 3.0, w - 3.0))

        grad = QLinearGradient(5.0, w - 5.0, w - 5.0, 5.0)
        grad.setColorAt(0.0, QColor("#00171F"))
        grad.setColorAt(0.32, QColor("#003459"))
        grad.setColorAt(0.68, QColor("#007EA7"))
        grad.setColorAt(0.92, QColor("#00A8E8"))
        grad.setColorAt(1.0, QColor("#E6F9FF"))

        painter.setBrush(grad)
        painter.setPen(QPen(QColor("#E6F9FF"), 1.2))
        painter.drawEllipse(QRectF(5.0, 5.0, w - 10.0, w - 10.0))

        icon_sz = 20
        pm = get_pixmap("message_circle", "#FFFFFF", icon_sz)
        painter.drawPixmap((self.width() - icon_sz) // 2, (self.height() - icon_sz) // 2, pm)
        painter.end()


class StartupDialog(QDialog):
    """Hộp thoại nhập Tên hiển thị & Cổng TCP trước khi vào MainWindow."""

    def __init__(
        self,
        local_ip: str = "127.0.0.1",
        initial_username: Optional[str] = None,
        initial_port: Optional[int] = None,
        initial_persist_history: bool = True,
        error_message: Optional[str] = None,
        scan_range: tuple[int, int] = (config.PORT_SCAN_START, config.PORT_SCAN_END),
        palette: ThemePalette = LIGHT_PALETTE,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self._local_ip = local_ip
        self._scan_start, self._scan_end = scan_range
        self._palette = palette
        self._busy_in_range: List[int] = []
        self._result_config: Optional[StartupConfig] = None

        self.setWindowTitle("Khởi động — LAN Chat & File Sharing")
        if os.path.isfile(config.APP_ICON_PATH):
            self.setWindowIcon(QIcon(config.APP_ICON_PATH))
        self.setModal(True)
        self.setFixedWidth(470)

        self._build_ui(
            initial_username=initial_username,
            initial_port=initial_port,
            initial_persist_history=initial_persist_history,
            error_message=error_message,
        )
        self._apply_styles()
        self.refresh_ports(auto_pick_if_unset=(initial_port is None))
        self._validate_form()

    @property
    def result_config(self) -> Optional[StartupConfig]:
        return self._result_config

    def _build_ui(
        self,
        initial_username: Optional[str],
        initial_port: Optional[int],
        initial_persist_history: bool,
        error_message: Optional[str],
    ) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(22, 20, 22, 20)
        root.setSpacing(14)

        # 1. Header
        header_row = QHBoxLayout()
        header_row.setSpacing(12)
        self.logo = _DialogLogoWidget(50, self)
        header_row.addWidget(self.logo, 0, Qt.AlignmentFlag.AlignVCenter)

        title_col = QVBoxLayout()
        title_col.setSpacing(3)
        self.lbl_title = QLabel("LAN Chat & File Sharing")
        t_font = QFont(self.font())
        t_font.setBold(True)
        t_font.setPixelSize(18)
        self.lbl_title.setFont(t_font)

        self.lbl_subtitle = QLabel(
            f"Thiết lập phiên kết nối P2P  ·  IP máy: {self._local_ip}  ·  UDP: {config.DEFAULT_UDP_PORT}"
        )
        self.lbl_subtitle.setWordWrap(True)
        title_col.addWidget(self.lbl_title)
        title_col.addWidget(self.lbl_subtitle)
        header_row.addLayout(title_col, 1)
        root.addLayout(header_row)

        # 2. Banner báo lỗi (chỉ hiện khi bind thất bại do race condition và quay lại hộp thoại)
        self.error_banner = QFrame()
        self.error_banner.setObjectName("StartupErrorBanner")
        err_layout = QHBoxLayout(self.error_banner)
        err_layout.setContentsMargins(12, 9, 12, 9)
        err_layout.setSpacing(8)
        self.lbl_err_icon = QLabel()
        self.lbl_err_icon.setPixmap(get_pixmap("alert", self._palette.error, 16))
        self.lbl_err_text = QLabel(error_message or "")
        self.lbl_err_text.setWordWrap(True)
        err_layout.addWidget(self.lbl_err_icon, 0, Qt.AlignmentFlag.AlignTop)
        err_layout.addWidget(self.lbl_err_text, 1)
        self.error_banner.setVisible(bool(error_message))
        root.addWidget(self.error_banner)

        # 3. Card nhập thông tin
        self.form_card = QFrame()
        self.form_card.setObjectName("StartupFormCard")
        card_layout = QVBoxLayout(self.form_card)
        card_layout.setContentsMargins(16, 15, 16, 15)
        card_layout.setSpacing(12)

        # --- Ô Username ---
        user_col = QVBoxLayout()
        user_col.setSpacing(5)
        self.lbl_user = QLabel("Tên hiển thị (Session Username)")
        lbl_bold = QFont(self.font())
        lbl_bold.setWeight(QFont.Weight.DemiBold)
        lbl_bold.setPixelSize(12)
        self.lbl_user.setFont(lbl_bold)

        self.combo_username = QComboBox()
        self.combo_username.setObjectName("StartupUserCombo")
        self.combo_username.setEditable(True)
        self.combo_username.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.combo_username.setMinimumHeight(36)

        saved_users = load_saved_usernames()
        if saved_users:
            self.combo_username.addItems(saved_users)

        line_edit = self.combo_username.lineEdit()
        if line_edit is not None:
            line_edit.setPlaceholderText("Nhập tên mới hoặc chọn tài khoản cũ (VD: Alice)...")
            line_edit.returnPressed.connect(self._on_enter_pressed)

        if initial_username is not None and initial_username.strip():
            self.combo_username.setCurrentText(initial_username.strip())
        else:
            self.combo_username.setCurrentIndex(-1)
            self.combo_username.setEditText("")

        self.lbl_user_hint = QLabel(
            "Lịch sử trò chuyện được gắn theo tên hiển thị (đổi cổng không làm mất lịch sử)."
        )
        self.lbl_user_hint.setWordWrap(True)

        user_col.addWidget(self.lbl_user)
        user_col.addWidget(self.combo_username)
        user_col.addWidget(self.lbl_user_hint)
        card_layout.addLayout(user_col)

        # --- Ô TCP Port ---
        port_col = QVBoxLayout()
        port_col.setSpacing(5)
        self.lbl_port = QLabel("Cổng TCP lắng nghe (Port)")
        self.lbl_port.setFont(lbl_bold)

        port_row = QHBoxLayout()
        port_row.setSpacing(8)

        self.spin_port = QSpinBox()
        self.spin_port.setObjectName("StartupPortSpin")
        self.spin_port.setRange(1, 65535)
        self.spin_port.setMinimumHeight(36)
        self.spin_port.setMinimumWidth(115)
        start_val = initial_port if (initial_port and 1 <= initial_port <= 65535) else config.DEFAULT_TCP_PORT
        self.spin_port.setValue(start_val)

        self.lbl_port_badge = QLabel()
        self.lbl_port_badge.setObjectName("StartupPortBadge")
        self.lbl_port_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_port_badge.setMinimumHeight(30)

        self.btn_pick_free = QPushButton("Chọn cổng trống")
        self.btn_pick_free.setObjectName("StartupSecondaryBtn")
        self.btn_pick_free.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_pick_free.setMinimumHeight(34)
        self.btn_pick_free.setToolTip("Tự động nhảy sang cổng TCP trống tiếp theo")

        port_row.addWidget(self.spin_port, 0)
        port_row.addWidget(self.lbl_port_badge, 1)
        port_row.addWidget(self.btn_pick_free, 0)

        port_col.addWidget(self.lbl_port)
        port_col.addLayout(port_row)
        card_layout.addLayout(port_col)

        # --- Danh sách port đang sử dụng trong dải mặc định ---
        busy_col = QVBoxLayout()
        busy_col.setSpacing(6)

        busy_header = QHBoxLayout()
        self.lbl_busy_title = QLabel(
            f"Các cổng đang được sử dụng ({self._scan_start}–{self._scan_end})"
        )
        self.lbl_busy_title.setFont(lbl_bold)

        self.btn_refresh_ports = QPushButton(" Làm mới")
        self.btn_refresh_ports.setObjectName("StartupGhostBtn")
        self.btn_refresh_ports.setIcon(get_icon("refresh", self._palette.accent, 13))
        self.btn_refresh_ports.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_refresh_ports.setFixedHeight(26)

        busy_header.addWidget(self.lbl_busy_title, 1)
        busy_header.addWidget(self.btn_refresh_ports, 0)

        self.busy_list = QListWidget()
        self.busy_list.setObjectName("StartupBusyList")
        self.busy_list.setFixedHeight(86)
        self.busy_list.setSelectionMode(QListWidget.SelectionMode.NoSelection)
        self.busy_list.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        busy_col.addLayout(busy_header)
        busy_col.addWidget(self.busy_list)
        card_layout.addLayout(busy_col)

        # --- Checkbox chế độ không lưu lịch sử ---
        self.chk_no_history = QCheckBox("Không lưu lịch sử phiên này (chế độ demo sạch)")
        self.chk_no_history.setChecked(not initial_persist_history)
        self.chk_no_history.setCursor(Qt.CursorShape.PointingHandCursor)
        self.chk_no_history.setToolTip(
            "Khi bật: không tải lịch sử cũ và không lưu tin nhắn mới xuống ổ cứng.\n"
            "File lịch sử cũ của tài khoản vẫn được giữ nguyên."
        )
        card_layout.addWidget(self.chk_no_history)

        root.addWidget(self.form_card)

        # 4. Hàng nút hành động
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        btn_row.addStretch(1)

        self.btn_cancel = QPushButton("Thoát")
        self.btn_cancel.setObjectName("StartupSecondaryBtn")
        self.btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_cancel.setMinimumSize(96, 38)

        self.btn_start = QPushButton("Bắt đầu")
        self.btn_start.setObjectName("StartupPrimaryBtn")
        self.btn_start.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_start.setMinimumSize(136, 38)
        self.btn_start.setDefault(True)

        btn_row.addWidget(self.btn_cancel)
        btn_row.addWidget(self.btn_start)
        root.addLayout(btn_row)

        # Kết nối tín hiệu
        self.combo_username.currentTextChanged.connect(self._validate_form)
        self.spin_port.valueChanged.connect(self._on_port_changed)
        self.btn_pick_free.clicked.connect(self._on_pick_free_clicked)
        self.btn_refresh_ports.clicked.connect(lambda: self.refresh_ports(auto_pick_if_unset=False))
        self.btn_cancel.clicked.connect(self.reject)
        self.btn_start.clicked.connect(self._on_start_clicked)

        if self.combo_username.lineEdit() is not None:
            self.combo_username.lineEdit().setFocus()

    def _apply_styles(self) -> None:
        p = self._palette
        base_qss = build_stylesheet(p)
        dialog_qss = f"""
        QDialog {{
            background-color: {p.bg_app};
        }}
        #StartupFormCard {{
            background-color: {p.bg_surface};
            border: 1px solid {p.border};
            border-radius: 14px;
        }}
        #StartupErrorBanner {{
            background-color: #FEF2F2;
            border: 1px solid #FCA5A5;
            border-radius: 10px;
        }}
        #StartupUserCombo, #StartupPortSpin {{
            background-color: {p.bg_surface};
            color: {p.text_primary};
            border: 1.5px solid {p.border_strong};
            border-radius: 9px;
            padding: 4px 10px;
            font-size: 13px;
        }}
        #StartupUserCombo:focus, #StartupPortSpin:focus {{
            border: 1.5px solid {p.accent_bright};
        }}
        #StartupUserCombo::drop-down {{
            border: none;
            width: 26px;
        }}
        #StartupBusyList {{
            background-color: {p.bg_chat_canvas};
            border: 1px solid {p.border};
            border-radius: 9px;
            padding: 4px;
            font-size: 12px;
            color: {p.text_secondary};
        }}
        #StartupBusyList::item {{
            padding: 3px 6px;
            border-radius: 5px;
        }}
        #StartupPrimaryBtn {{
            background-color: {p.accent};
            color: #FFFFFF;
            border: none;
            border-radius: 9px;
            font-weight: 600;
            font-size: 13px;
            padding: 6px 16px;
        }}
        #StartupPrimaryBtn:hover:enabled {{
            background-color: {p.accent_bright};
        }}
        #StartupPrimaryBtn:disabled {{
            background-color: {p.border};
            color: {p.text_muted};
        }}
        #StartupSecondaryBtn {{
            background-color: {p.bg_surface_alt};
            color: {p.text_primary};
            border: 1px solid {p.border_strong};
            border-radius: 9px;
            font-weight: 500;
            font-size: 12.5px;
            padding: 5px 12px;
        }}
        #StartupSecondaryBtn:hover {{
            background-color: {p.bg_hover};
        }}
        #StartupGhostBtn {{
            background: transparent;
            color: {p.accent};
            border: 1px solid transparent;
            border-radius: 6px;
            font-weight: 600;
            font-size: 12px;
            padding: 2px 8px;
        }}
        #StartupGhostBtn:hover {{
            background-color: {p.bg_surface_alt};
            border: 1px solid {p.border};
        }}
        QCheckBox {{
            color: {p.text_secondary};
            font-size: 12.5px;
            spacing: 7px;
        }}
        """
        self.setStyleSheet(base_qss + dialog_qss)
        self.lbl_title.setStyleSheet(f"color: {p.text_primary}; background: transparent;")
        self.lbl_subtitle.setStyleSheet(
            f"color: {p.text_secondary}; font-size: 12px; background: transparent;"
        )
        self.lbl_err_text.setStyleSheet(
            f"color: {p.error}; font-size: 12px; font-weight: 500; background: transparent;"
        )
        for lbl in (self.lbl_user, self.lbl_port, self.lbl_busy_title):
            lbl.setStyleSheet(f"color: {p.text_primary}; background: transparent;")
        self.lbl_user_hint.setStyleSheet(
            f"color: {p.text_muted}; font-size: 11.5px; background: transparent;"
        )

    def refresh_ports(self, auto_pick_if_unset: bool = False) -> None:
        """Quét lại dải cổng mặc định và cập nhật trạng thái cổng đang chọn."""
        self._busy_in_range = scan_busy_ports(self._scan_start, self._scan_end)
        self.busy_list.clear()

        if not self._busy_in_range:
            ok_item = QListWidgetItem(
                f"✓ Không có cổng nào đang bận trong dải {self._scan_start}–{self._scan_end}."
            )
            ok_item.setForeground(QColor(self._palette.success))
            self.busy_list.addItem(ok_item)
        else:
            for busy_port in self._busy_in_range:
                item = QListWidgetItem(
                    f"● Port {busy_port} — Đang được sử dụng bởi tiến trình khác"
                )
                item.setForeground(QColor(self._palette.error))
                self.busy_list.addItem(item)

        if auto_pick_if_unset and not is_tcp_port_available(self.spin_port.value()):
            free_port = find_first_free_port(config.DEFAULT_TCP_PORT)
            self.spin_port.setValue(free_port)

        self._update_port_badge()
        self._validate_form()

    def _on_port_changed(self, _value: int) -> None:
        self._update_port_badge()
        self._validate_form()

    def _on_pick_free_clicked(self) -> None:
        current = self.spin_port.value()
        next_start = current + 1 if current < 65535 else config.DEFAULT_TCP_PORT
        free_port = find_first_free_port(next_start)
        if free_port == current and not is_tcp_port_available(free_port):
            free_port = find_first_free_port(config.DEFAULT_TCP_PORT)
        self.spin_port.setValue(free_port)
        self.refresh_ports(auto_pick_if_unset=False)

    def _update_port_badge(self) -> bool:
        port = self.spin_port.value()
        available = is_tcp_port_available(port)
        if available:
            self.lbl_port_badge.setText(f"● Port {port} khả dụng")
            self.lbl_port_badge.setStyleSheet(
                "background-color: #ECFDF5; color: #059669; border: 1px solid #A7F3D0;"
                "border-radius: 8px; padding: 4px 8px; font-size: 12px; font-weight: 600;"
            )
        else:
            self.lbl_port_badge.setText(f"● Port {port} đang bận")
            self.lbl_port_badge.setStyleSheet(
                "background-color: #FEF2F2; color: #DC2626; border: 1px solid #FECACA;"
                "border-radius: 8px; padding: 4px 8px; font-size: 12px; font-weight: 600;"
            )
        return available

    def _validate_form(self) -> bool:
        cleaned_name = _clean_raw_username(self.combo_username.currentText())
        port_ok = is_tcp_port_available(self.spin_port.value())
        valid = bool(cleaned_name) and port_ok
        self.btn_start.setEnabled(valid)
        return valid

    def _on_enter_pressed(self) -> None:
        if self.btn_start.isEnabled():
            self._on_start_clicked()

    def _on_start_clicked(self) -> None:
        raw_name = _clean_raw_username(self.combo_username.currentText())
        port = int(self.spin_port.value())

        # Kiểm tra lại lần cuối ngay trước khi đóng hộp thoại để tránh race condition
        if not raw_name or not is_tcp_port_available(port):
            self.refresh_ports(auto_pick_if_unset=False)
            return

        self._result_config = StartupConfig(
            username=sanitize_name(raw_name),
            tcp_port=port,
            persist_history=not self.chk_no_history.isChecked(),
        )
        self.accept()
