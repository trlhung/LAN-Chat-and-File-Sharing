"""
gui/main_window.py - Giao diện đồ họa chính (PyQt6) cho ứng dụng LAN Chat & File Sharing.
Thiết kế hiện đại Light/Dark Mode, giữ nguyên 100% hợp đồng Signal/Slot và Callback
với tầng Network của Member A (Sender) và Member B (Receiver).
"""

from collections import defaultdict, deque
import inspect
import json
import os
import re
import subprocess
import sys
import threading
import time
import uuid
from typing import Callable, Deque, Dict, List, Optional, Tuple

# Cho phép chạy trực tiếp `python gui/main_window.py` mà vẫn import được config/core/gui
if __package__ in (None, ""):
    _PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if _PROJECT_ROOT not in sys.path:
        sys.path.insert(0, _PROJECT_ROOT)

from PyQt6.QtCore import QEvent, Qt, QTimer, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QFont, QIcon, QPainter
from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSplitter,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

import config
from core.models import PeerInfo
from gui.icons import get_icon, get_pixmap, status_dot_icon
from gui.theme import ThemePalette, build_stylesheet, get_palette
from gui.widgets.avatar import AvatarWidget
from gui.widgets.chat_bubble import ChatMessageWidget, FileBubbleWidget
from gui.widgets.command_popup import CommandListPopup
from gui.widgets.composer import MessageComposer
from gui.widgets.drop_overlay import DropOverlay
from gui.widgets.file_transfer import FileTransferTray
from gui.widgets.log_drawer import SystemLogDrawer
from gui.widgets.peer_item import PeerItemWidget
from gui.widgets.toast import ToastManager
from gui.widgets.welcome_view import WelcomeView


class _StatusComboBox(QComboBox):
    """QComboBox chọn trạng thái có vẽ mũi tên vector sắc nét bên phải."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._chevron_color = "#35596B"

    def set_chevron_color(self, color: str) -> None:
        if self._chevron_color != color:
            self._chevron_color = color
            self.update()

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        pm = get_pixmap("chevron_down", self._chevron_color, 12)
        x = self.width() - 18
        y = (self.height() - 12) // 2
        painter.drawPixmap(x, y, pm)
        painter.end()


class MainWindow(QMainWindow):
    """
    Cửa sổ chính của ứng dụng LAN Chat & File Sharing.
    Cung cấp giao diện 2 cột kiểu Telegram/Messenger và cầu nối Signal/Slot thread-safe
    cho các module mạng của Member A (Sender) và Member B (Receiver).
    """

    # ==========================================================================
    # PYQT SIGNALS (GIỮ NGUYÊN CHỮ KÝ TƯƠNG THÍCH 100% VỚI NETWORK & APP.PY)
    # ==========================================================================
    sig_peer_list_updated = pyqtSignal(list)                    # List[PeerInfo]
    sig_peer_updated = pyqtSignal(object)                       # PeerInfo (cập nhật 1 peer)
    sig_peer_offline = pyqtSignal(str)                          # peer_name (peer bị xóa do timeout)
    sig_chat_message_received = pyqtSignal(str, str)            # sender_name, text
    sig_unread_updated = pyqtSignal(str, int)                   # sender_name, unread_count
    sig_file_progress = pyqtSignal(str, int, int)               # filename, current_bytes, total_bytes
    sig_file_completed = pyqtSignal(str, bool, str)             # filename, is_success, message
    sig_system_log = pyqtSignal(str)                            # thông báo hệ thống
    sig_send_message_result = pyqtSignal(str, str, bool, str)   # target, text, is_sent, error_msg
    sig_file_transfer_progress = pyqtSignal(str, str, str, str, int, int)
    sig_file_transfer_finished = pyqtSignal(str, str, str, str, bool, str, str)

    def __init__(self, username: str, my_ip: str, my_tcp_port: int, persist_history: bool = True):
        super().__init__()
        self.username = username
        self.my_ip = my_ip
        self.my_tcp_port = my_tcp_port
        self.persist_history = bool(persist_history)

        # Trạng thái dữ liệu & theme
        self._theme_mode = "light"
        self._palette: ThemePalette = get_palette(self._theme_mode)

        self.current_partner: Optional[PeerInfo] = None
        self._current_partner_online: bool = False
        self.peers: Dict[str, PeerInfo] = {}
        self.chat_history: Dict[str, List[Dict]] = defaultdict(list)
        self.unread_counts: Dict[str, int] = defaultdict(int)

        # Quản lý widget nội bộ tránh giật khi heartbeat cập nhật
        self._peer_widgets: Dict[str, PeerItemWidget] = {}
        self._peer_last_activity: Dict[str, float] = {}
        self._peer_last_preview: Dict[str, Tuple[str, str]] = {}
        self._displayed_items: List[Tuple[Dict, QWidget]] = []
        self._active_file_bubbles: Dict[str, Deque[Tuple[Dict, FileBubbleWidget]]] = defaultdict(deque)
        self._file_entries_by_id: Dict[str, Tuple[str, Dict]] = {}
        self._unseen_logs = 0
        self._stick_to_bottom: bool = True
        self._chat_viewport: Optional[QWidget] = None
        self.chat_workspace: Optional[QWidget] = None

        self._resize_debounce_timer = QTimer(self)
        self._resize_debounce_timer.setSingleShot(True)
        self._resize_debounce_timer.setInterval(90)
        self._resize_debounce_timer.timeout.connect(self._update_all_bubble_widths)

        # Callbacks nối ra ngoài cho tầng Network của Member A & B
        self.send_message_callback: Optional[Callable[[str, str], bool]] = None
        self.send_file_callback: Optional[Callable[..., None]] = None
        self.status_change_callback: Optional[Callable[[str], None]] = None
        self.select_peer_callback: Optional[Callable[[str], List[str]]] = None

        self._init_ui()
        self._connect_signals()
        self._load_chat_history()
        self.apply_theme(self._theme_mode)

        self.append_system_log(
            f"Ứng dụng đã khởi động thành công. Lắng nghe TCP tại {self.my_ip}:{self.my_tcp_port} "
            f"(UDP Discovery: {config.DEFAULT_UDP_PORT})"
        )

    # ==========================================================================
    # THIẾT KẾ BỐ CỤC GIAO DIỆN 2 CỘT (UI INITIALIZATION)
    # ==========================================================================
    def _init_ui(self) -> None:
        self.setWindowTitle(f"LAN Chat & File Sharing — {self.username}")
        if os.path.isfile(config.APP_ICON_PATH):
            self.setWindowIcon(QIcon(config.APP_ICON_PATH))
        self.resize(1060, 700)
        self.setMinimumSize(820, 560)
        self.setAcceptDrops(True)

        central_widget = QWidget(self)
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(1)
        splitter.setChildrenCollapsible(False)

        self.sidebar_widget = self._create_sidebar()
        self.chat_workspace = self._create_chat_workspace()

        splitter.addWidget(self.sidebar_widget)
        splitter.addWidget(self.chat_workspace)
        splitter.setSizes([305, 755])
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)

        main_layout.addWidget(splitter)

    def _create_sidebar(self) -> QWidget:
        sidebar = QWidget()
        sidebar.setObjectName("MainSidebar")
        sidebar.setMinimumWidth(260)
        sidebar.setMaximumWidth(400)

        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(12, 12, 12, 10)
        layout.setSpacing(10)

        # 1. Thẻ Hồ sơ Cá nhân (gồm trạng thái, IP:Port & nút tiện ích)
        profile_card = QFrame()
        profile_card.setObjectName("ProfileCard")
        prof_layout = QVBoxLayout(profile_card)
        prof_layout.setContentsMargins(12, 10, 12, 10)
        prof_layout.setSpacing(9)

        top_prof = QHBoxLayout()
        top_prof.setSpacing(10)

        self.profile_avatar = AvatarWidget(
            name=self.username,
            size=42,
            status="online",
            ring_color=self._palette.bg_surface_alt,
            palette=self._palette,
        )
        top_prof.addWidget(self.profile_avatar, 0, Qt.AlignmentFlag.AlignVCenter)

        user_meta = QVBoxLayout()
        user_meta.setSpacing(4)

        name_row = QHBoxLayout()
        name_row.setSpacing(6)
        self.lbl_username = QLabel(self.username)
        self.lbl_username.setTextFormat(Qt.TextFormat.PlainText)
        self.lbl_username.setObjectName("UserDisplayName")

        self.combo_status = _StatusComboBox()
        self.combo_status.setObjectName("StatusCombo")
        self.combo_status.addItem("Online")
        self.combo_status.addItem("Away")
        self.combo_status.currentIndexChanged.connect(self.on_change_status)

        name_row.addWidget(self.lbl_username, 1)
        name_row.addWidget(self.combo_status, 0)
        user_meta.addLayout(name_row)

        self.lbl_net_badge = QLabel(f"{self.my_ip}:{self.my_tcp_port}  ·  UDP {config.DEFAULT_UDP_PORT}")
        self.lbl_net_badge.setObjectName("NetworkAddressBadge")
        user_meta.addWidget(self.lbl_net_badge, 0, Qt.AlignmentFlag.AlignLeft)

        top_prof.addLayout(user_meta, 1)
        prof_layout.addLayout(top_prof)

        # Hàng nút công cụ nhanh
        tools_row = QHBoxLayout()
        tools_row.setSpacing(6)

        self.btn_open_downloads = QPushButton(" Downloads")
        self.btn_open_downloads.setObjectName("IconToolBtn")
        self.btn_open_downloads.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_open_downloads.setToolTip(f"Mở thư mục lưu tệp: {config.DOWNLOAD_DIR}")
        self.btn_open_downloads.clicked.connect(self._on_click_open_downloads)

        self.btn_toggle_log = QPushButton(" Log")
        self.btn_toggle_log.setObjectName("IconToolBtn")
        self.btn_toggle_log.setCheckable(True)
        self.btn_toggle_log.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_toggle_log.setToolTip("Mở/ẩn ngăn nhật ký hệ thống & mạng")
        self.btn_toggle_log.clicked.connect(self.toggle_log_drawer)

        self.btn_toggle_theme = QPushButton()
        self.btn_toggle_theme.setObjectName("IconToolBtn")
        self.btn_toggle_theme.setFixedWidth(36)
        self.btn_toggle_theme.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_toggle_theme.setToolTip("Chuyển giao diện Sáng / Tối")
        self.btn_toggle_theme.clicked.connect(self.toggle_theme)

        tools_row.addWidget(self.btn_open_downloads, 1)
        tools_row.addWidget(self.btn_toggle_log, 1)
        tools_row.addWidget(self.btn_toggle_theme, 0)
        prof_layout.addLayout(tools_row)

        layout.addWidget(profile_card)

        # 2. Thanh tìm kiếm Peer
        search_frame = QFrame()
        search_frame.setObjectName("SearchBoxFrame")
        s_layout = QHBoxLayout(search_frame)
        s_layout.setContentsMargins(10, 4, 8, 4)
        s_layout.setSpacing(6)

        self.lbl_search_icon = QLabel()
        self.search_input = QLineEdit()
        self.search_input.setObjectName("PeerSearchInput")
        self.search_input.setPlaceholderText("Tìm theo tên hoặc IP...")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.textChanged.connect(self._apply_peer_filter)

        s_layout.addWidget(self.lbl_search_icon, 0, Qt.AlignmentFlag.AlignVCenter)
        s_layout.addWidget(self.search_input, 1)
        layout.addWidget(search_frame)

        # 3. Header danh sách Peer
        sec_row = QHBoxLayout()
        sec_row.setContentsMargins(4, 2, 4, 0)
        self.lbl_peer_count = QLabel("ĐANG TRỰC TUYẾN (0)")
        self.lbl_peer_count.setObjectName("SidebarSectionLabel")
        sec_row.addWidget(self.lbl_peer_count)
        sec_row.addStretch(1)
        layout.addLayout(sec_row)

        # 4. Danh sách Peer cuộn mượt
        self.peer_scroll = QScrollArea()
        self.peer_scroll.setObjectName("PeerScrollArea")
        self.peer_scroll.setWidgetResizable(True)
        self.peer_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.peer_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self.peer_list_container = QWidget()
        self.peer_list_container.setObjectName("PeerListContainer")
        self.peer_list_layout = QVBoxLayout(self.peer_list_container)
        self.peer_list_layout.setContentsMargins(0, 2, 2, 2)
        self.peer_list_layout.setSpacing(4)

        self.lbl_empty_peers = QLabel("Chưa có thiết bị nào trên mạng LAN.\nĐang lắng nghe tín hiệu UDP...")
        self.lbl_empty_peers.setTextFormat(Qt.TextFormat.PlainText)
        self.lbl_empty_peers.setObjectName("EmptyPeerHint")
        self.lbl_empty_peers.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_empty_peers.setWordWrap(True)
        self.lbl_empty_peers.setContentsMargins(12, 28, 12, 28)

        self.peer_list_layout.addWidget(self.lbl_empty_peers)
        self.peer_list_layout.addStretch(1)

        self.peer_scroll.setWidget(self.peer_list_container)
        layout.addWidget(self.peer_scroll, 1)

        return sidebar

    def _create_chat_workspace(self) -> QWidget:
        workspace = QWidget()
        workspace.setObjectName("ChatWorkspace")
        workspace.setAcceptDrops(True)

        ws_layout = QVBoxLayout(workspace)
        ws_layout.setContentsMargins(0, 0, 0, 0)
        ws_layout.setSpacing(0)

        # Stacked: Trang 0 Welcome, Trang 1 Active Chat
        self.chat_stack = QStackedWidget()

        self.welcome_view = WelcomeView(
            username=self.username,
            my_ip=self.my_ip,
            my_tcp_port=self.my_tcp_port,
            palette=self._palette,
        )
        self.welcome_view.command_submitted.connect(self._on_welcome_command_submitted)
        self.chat_stack.addWidget(self.welcome_view)

        active_page = QWidget()
        active_layout = QVBoxLayout(active_page)
        active_layout.setContentsMargins(0, 0, 0, 0)
        active_layout.setSpacing(0)

        # 1. Chat Header
        self.chat_header = self._create_chat_header()
        active_layout.addWidget(self.chat_header)

        # 2. Banner báo partner đang offline
        self.offline_banner = QFrame()
        self.offline_banner.setObjectName("OfflineBanner")
        ob_layout = QHBoxLayout(self.offline_banner)
        ob_layout.setContentsMargins(16, 7, 16, 7)
        ob_layout.setSpacing(8)
        self.lbl_offline_icon = QLabel()
        self.lbl_offline_text = QLabel("Người dùng này đã ngoại tuyến. Lịch sử trò chuyện vẫn được giữ lại.")
        self.lbl_offline_text.setObjectName("OfflineBannerText")
        self.lbl_offline_text.setWordWrap(True)
        ob_layout.addWidget(self.lbl_offline_icon, 0, Qt.AlignmentFlag.AlignVCenter)
        ob_layout.addWidget(self.lbl_offline_text, 1)
        self.offline_banner.setVisible(False)
        active_layout.addWidget(self.offline_banner)

        # 3. Khung hiển thị tin nhắn (QScrollArea chứa các bong bóng thật)
        self.chat_canvas_frame = QFrame()
        canvas_layout = QVBoxLayout(self.chat_canvas_frame)
        canvas_layout.setContentsMargins(0, 0, 0, 0)
        canvas_layout.setSpacing(0)

        self.chat_scroll = QScrollArea()
        self.chat_scroll.setObjectName("ChatScrollArea")
        self.chat_scroll.setWidgetResizable(True)
        self.chat_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.chat_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._chat_viewport = self.chat_scroll.viewport()
        self._chat_viewport.installEventFilter(self)
        sb = self.chat_scroll.verticalScrollBar()
        sb.valueChanged.connect(self._on_chat_scrolled)
        sb.rangeChanged.connect(self._on_chat_range_changed)

        self.chat_container = QWidget()
        self.chat_container.setObjectName("ChatCanvasContainer")
        self.chat_layout = QVBoxLayout(self.chat_container)
        self.chat_layout.setContentsMargins(0, 12, 0, 12)
        self.chat_layout.setSpacing(0)
        self.chat_layout.addStretch(1)

        self.chat_scroll.setWidget(self.chat_container)
        canvas_layout.addWidget(self.chat_scroll, 1)

        # Nút nổi cuộn xuống tin mới nhất
        self.btn_scroll_bottom = QPushButton(" Tin mới", self.chat_canvas_frame)
        self.btn_scroll_bottom.setObjectName("ScrollBottomBtn")
        self.btn_scroll_bottom.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_scroll_bottom.clicked.connect(self._scroll_chat_to_bottom)
        self.btn_scroll_bottom.setVisible(False)

        active_layout.addWidget(self.chat_canvas_frame, 1)

        # 4. Khay tiến độ truyền đa file
        self.transfer_tray = FileTransferTray(palette=self._palette)
        active_layout.addWidget(self.transfer_tray)

        # 5. Thanh nhập tin nhắn đa dòng
        self.composer = MessageComposer(palette=self._palette)
        self.composer.message_submitted.connect(self._handle_composer_submit)
        self.composer.message_too_long.connect(self._on_message_too_long)
        self.composer.attach_clicked.connect(self.on_click_send_file)
        active_layout.addWidget(self.composer)

        self.chat_stack.addWidget(active_page)
        self.chat_stack.setCurrentIndex(0)
        ws_layout.addWidget(self.chat_stack, 1)

        # 6. Ngăn Nhật ký hệ thống ở cạnh dưới (ẩn mặc định)
        self.log_drawer = SystemLogDrawer(palette=self._palette)
        self.log_drawer.closed.connect(self._on_log_drawer_closed)
        self.log_drawer.count_changed.connect(self._on_log_count_changed)
        ws_layout.addWidget(self.log_drawer)

        # 7. Lớp phủ Kéo-thả file, Popup Slash Commands & Toast thông báo nổi
        self.drop_overlay = DropOverlay(palette=self._palette, parent=workspace)
        self.command_popup = CommandListPopup(palette=self._palette, parent=self)
        self.command_popup.command_chosen.connect(self._on_command_popup_chosen)
        self._command_popup_from_welcome = False
        self.toast_manager = ToastManager(workspace, palette=self._palette, top_offset=16)

        workspace.installEventFilter(self)
        return workspace

    def _create_chat_header(self) -> QFrame:
        header = QFrame()
        header.setObjectName("ChatHeader")
        layout = QHBoxLayout(header)
        layout.setContentsMargins(16, 10, 16, 10)
        layout.setSpacing(12)

        self.chat_avatar = AvatarWidget(
            name="?",
            size=40,
            status="online",
            ring_color=self._palette.bg_surface,
            palette=self._palette,
        )
        layout.addWidget(self.chat_avatar, 0, Qt.AlignmentFlag.AlignVCenter)

        info_col = QVBoxLayout()
        info_col.setSpacing(2)

        title_row = QHBoxLayout()
        title_row.setSpacing(8)
        self.lbl_chat_title = QLabel("Chưa chọn đối tác")
        self.lbl_chat_title.setTextFormat(Qt.TextFormat.PlainText)
        self.lbl_chat_title.setObjectName("ChatTargetName")

        self.lbl_chat_status_pill = QLabel("Online")
        self.lbl_chat_status_pill.setObjectName("StatusPill")

        title_row.addWidget(self.lbl_chat_title)
        title_row.addWidget(self.lbl_chat_status_pill)
        title_row.addStretch(1)

        self.lbl_chat_subtitle = QLabel("TCP —")
        self.lbl_chat_subtitle.setTextFormat(Qt.TextFormat.PlainText)
        self.lbl_chat_subtitle.setObjectName("ChatTargetSub")

        info_col.addLayout(title_row)
        info_col.addWidget(self.lbl_chat_subtitle)
        layout.addLayout(info_col, 1)

        self.btn_header_send_file = QPushButton(" Gửi File")
        self.btn_header_send_file.setObjectName("HeaderActionBtn")
        self.btn_header_send_file.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_header_send_file.setEnabled(False)
        self.btn_header_send_file.clicked.connect(self.on_click_send_file)
        layout.addWidget(self.btn_header_send_file)

        return header

    def _connect_signals(self) -> None:
        """Kết nối các PyQt Signals nội bộ và ngoại vi với các hàm xử lý Slots."""
        self.sig_peer_list_updated.connect(self.update_peer_list)
        self.sig_peer_updated.connect(self.handle_peer_updated)
        self.sig_peer_offline.connect(self.handle_peer_offline)
        self.sig_chat_message_received.connect(self.display_incoming_message)
        self.sig_unread_updated.connect(self.update_unread_badge)
        self.sig_file_progress.connect(self.update_file_progress)
        self.sig_file_completed.connect(self.on_file_transfer_finished)
        self.sig_system_log.connect(self.append_system_log)
        self.sig_send_message_result.connect(self._on_send_message_result)
        self.sig_file_transfer_progress.connect(self._on_file_transfer_progress_by_id)
        self.sig_file_transfer_finished.connect(self._on_file_transfer_finished_by_id)

    # ==========================================================================
    # THEME & LAYOUT HELPERS
    # ==========================================================================
    def toggle_theme(self) -> None:
        next_mode = "dark" if self._theme_mode == "light" else "light"
        self.apply_theme(next_mode)

    def set_theme(self, mode: str) -> None:
        self.apply_theme(mode)

    def apply_theme(self, mode: str) -> None:
        self._theme_mode = "dark" if str(mode).lower() == "dark" else "light"
        p = get_palette(self._theme_mode)
        self._palette = p

        self.setStyleSheet(build_stylesheet(p))

        # Status combo icons
        self.combo_status.setItemIcon(0, status_dot_icon(p.status_online, 10))
        self.combo_status.setItemIcon(1, status_dot_icon(p.status_away, 10))
        if hasattr(self.combo_status, "set_chevron_color"):
            self.combo_status.set_chevron_color(p.text_secondary)

        # Profile & Sidebar icons
        self.profile_avatar.apply_theme(p, ring_color=p.bg_surface_alt)
        self.btn_open_downloads.setIcon(get_icon("folder", p.text_secondary, 15))
        self.btn_toggle_log.setIcon(
            get_icon("terminal", p.accent if self.log_drawer.isVisible() else p.text_secondary, 15)
        )
        theme_icon = "sun" if self._theme_mode == "dark" else "moon"
        self.btn_toggle_theme.setIcon(get_icon(theme_icon, p.accent, 15))
        self.btn_toggle_theme.setToolTip(
            "Chuyển sang Light Mode" if self._theme_mode == "dark" else "Chuyển sang Dark Mode"
        )
        self.lbl_search_icon.setPixmap(get_pixmap("search", p.text_muted, 15))

        for widget in self._peer_widgets.values():
            widget.apply_theme(p)

        # Chat header & offline banner
        self.chat_avatar.apply_theme(p, ring_color=p.bg_surface)
        self._sync_header_send_file_icon()
        self.lbl_offline_icon.setPixmap(get_pixmap("alert", p.banner_warn_text, 16))
        self.btn_scroll_bottom.setIcon(get_icon("chevron_down", p.accent, 14))
        self._sync_chat_header_status_pill()

        # Subcomponents
        self.welcome_view.apply_theme(p)
        self.command_popup.apply_theme(p)
        self.transfer_tray.apply_theme(p)
        self.composer.apply_theme(p)
        self.log_drawer.apply_theme(p)
        self.drop_overlay.apply_theme(p)
        self.toast_manager.apply_theme(p)

        for _, bubble in self._displayed_items:
            if hasattr(bubble, "apply_theme"):
                bubble.apply_theme(p)

    def toggle_log_drawer(self) -> None:
        show = not self.log_drawer.isVisible()
        self.log_drawer.setVisible(show)
        self.btn_toggle_log.setChecked(show)
        self.btn_toggle_log.setProperty("active", "true" if show else "false")
        self.btn_toggle_log.style().unpolish(self.btn_toggle_log)
        self.btn_toggle_log.style().polish(self.btn_toggle_log)
        if show:
            self._unseen_logs = 0
            self.btn_toggle_log.setText(" Log")
        self.btn_toggle_log.setIcon(
            get_icon("terminal", self._palette.accent if show else self._palette.text_secondary, 15)
        )

    def _on_log_drawer_closed(self) -> None:
        self.btn_toggle_log.setChecked(False)
        self.btn_toggle_log.setProperty("active", "false")
        self.btn_toggle_log.style().unpolish(self.btn_toggle_log)
        self.btn_toggle_log.style().polish(self.btn_toggle_log)
        self.btn_toggle_log.setIcon(get_icon("terminal", self._palette.text_secondary, 15))

    def _on_log_count_changed(self, total: int) -> None:
        if total == 0:
            self._unseen_logs = 0
            self.btn_toggle_log.setText(" Log")

    # ==========================================================================
    # DRAG & DROP FILE + SỰ KIỆN RESIZE
    # ==========================================================================
    def _extract_drop_items(self, mime_data) -> Tuple[List[str], List[str]]:
        if not mime_data or not mime_data.hasUrls():
            return [], []
        files: List[str] = []
        dirs: List[str] = []
        for url in mime_data.urls():
            if url.isLocalFile():
                local = url.toLocalFile()
                if not local:
                    continue
                if os.path.isfile(local):
                    files.append(local)
                elif os.path.isdir(local):
                    dirs.append(local)
        return files, dirs

    def _extract_drop_files(self, mime_data) -> List[str]:
        files, _ = self._extract_drop_items(mime_data)
        return files

    def dragEnterEvent(self, event) -> None:
        files, dirs = self._extract_drop_items(event.mimeData())
        if (files or dirs) and self.current_partner and self._current_partner_online:
            if files:
                self.drop_overlay.set_context(self.current_partner.name, len(files))
                self.drop_overlay.setGeometry(self.chat_workspace.rect())
                self.drop_overlay.show()
                self.drop_overlay.raise_()
            event.acceptProposedAction()
            return
        event.ignore()

    def dragLeaveEvent(self, event) -> None:
        self.drop_overlay.hide()
        super().dragLeaveEvent(event)

    def dropEvent(self, event) -> None:
        self.drop_overlay.hide()
        files, dirs = self._extract_drop_items(event.mimeData())
        if dirs:
            dir_names = ", ".join(os.path.basename(d.rstrip("\\/")) or d for d in dirs[:2])
            self.toast_manager.show_toast(
                "Không hỗ trợ gửi thư mục",
                f"Chỉ hỗ trợ gửi tập tin, đã bỏ qua thư mục: {dir_names}",
                level="warning",
            )
        if not files:
            event.ignore()
            return
        if not self.current_partner or not self._current_partner_online:
            self.toast_manager.show_toast(
                "Chưa thể gửi file",
                "Vui lòng chọn một người dùng đang trực tuyến trước khi thả tệp.",
                level="warning",
            )
            event.ignore()
            return

        if len(files) == 1:
            prompt = f"Bạn có muốn gửi tập tin '{os.path.basename(files[0])}' tới {self.current_partner.name}?"
        else:
            prompt = f"Bạn có muốn gửi {len(files)} tập tin tới {self.current_partner.name}?"
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Question)
        box.setWindowTitle("Xác nhận gửi tập tin")
        box.setTextFormat(Qt.TextFormat.PlainText)
        box.setText(prompt)
        box.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        box.setDefaultButton(QMessageBox.StandardButton.Yes)
        if box.exec() != QMessageBox.StandardButton.Yes:
            event.ignore()
            return

        for fpath in files:
            self._send_file_to_current_partner(fpath)
        event.acceptProposedAction()

    def eventFilter(self, obj, event) -> bool:
        etype = event.type()
        if self._chat_viewport is not None and obj is self._chat_viewport and etype == QEvent.Type.Resize:
            self._resize_debounce_timer.start()
            self._position_scroll_bottom_btn()
        elif self.chat_workspace is not None and obj is self.chat_workspace and etype == QEvent.Type.Resize:
            overlay = getattr(self, "drop_overlay", None)
            if overlay is not None and overlay.isVisible():
                overlay.setGeometry(self.chat_workspace.rect())
            self._position_scroll_bottom_btn()
        return super().eventFilter(obj, event)

    def _current_max_bubble_width(self) -> int:
        vw = self.chat_scroll.viewport().width()
        if vw <= 100:
            vw = 640
        return max(240, min(520, int(vw * 0.68)))

    def _update_all_bubble_widths(self) -> None:
        max_w = self._current_max_bubble_width()
        for _, widget in self._displayed_items:
            if hasattr(widget, "set_max_bubble_width"):
                widget.set_max_bubble_width(max_w)

    def _position_scroll_bottom_btn(self) -> None:
        if not self.btn_scroll_bottom.isVisible():
            return
        self.btn_scroll_bottom.adjustSize()
        cw = self.chat_canvas_frame.width()
        ch = self.chat_canvas_frame.height()
        x = max(12, cw - self.btn_scroll_bottom.width() - 18)
        y = max(12, ch - self.btn_scroll_bottom.height() - 12)
        self.btn_scroll_bottom.move(x, y)
        self.btn_scroll_bottom.raise_()

    def _on_chat_scrolled(self, value: int) -> None:
        sb = self.chat_scroll.verticalScrollBar()
        near_bottom = value >= sb.maximum() - 28
        self._stick_to_bottom = near_bottom
        self.btn_scroll_bottom.setVisible(not near_bottom and sb.maximum() > 0)
        if self.btn_scroll_bottom.isVisible():
            self._position_scroll_bottom_btn()

    def _on_chat_range_changed(self, _min_val: int, max_val: int) -> None:
        if self._stick_to_bottom and max_val > 0:
            self.chat_scroll.verticalScrollBar().setValue(max_val)
            self.btn_scroll_bottom.setVisible(False)

    def _sync_header_send_file_icon(self) -> None:
        color = self._palette.accent if self.btn_header_send_file.isEnabled() else self._palette.text_muted
        self.btn_header_send_file.setIcon(get_icon("paperclip", color, 15))

    # ==========================================================================
    # SLOTS XỬ LÝ SỰ KIỆN TƯƠNG TÁC NGƯỜI DÙNG (USER ACTIONS)
    # ==========================================================================
    def _handle_composer_submit(self, _text: str) -> None:
        self.on_click_send_message()

    def _on_welcome_command_submitted(self, cmd: str) -> None:
        self._execute_slash_command(cmd, anchor=self.welcome_view.cmd_pill, from_welcome=True)

    def _on_command_popup_chosen(self, template: str) -> None:
        if template.endswith(" "):
            if self._command_popup_from_welcome or self.current_partner is None:
                self.welcome_view.set_command_text(template)
            else:
                self.composer.set_text(template)
                cursor = self.composer.text_input.textCursor()
                cursor.movePosition(cursor.MoveOperation.End)
                self.composer.text_input.setTextCursor(cursor)
                self.composer.focus_input()
        else:
            anchor = self.welcome_view.cmd_pill if self._command_popup_from_welcome else self.composer.pill
            self._execute_slash_command(template, anchor=anchor, from_welcome=self._command_popup_from_welcome)

    def _leave_current_chat(self) -> None:
        """Đóng khung chat hiện tại và quay về WelcomeView."""
        self._clear_chat_canvas()
        self.current_partner = None
        self._current_partner_online = False
        for widget in self._peer_widgets.values():
            widget.set_selected(False)
        self.offline_banner.setVisible(False)
        self.composer.clear()
        self.composer.set_enabled_state(False)
        self.btn_header_send_file.setEnabled(False)
        self._sync_header_send_file_icon()
        self.chat_stack.setCurrentIndex(0)
        self.welcome_view.focus_command_input()

    def _execute_slash_command(
        self,
        raw_cmd: str,
        anchor: Optional[QWidget] = None,
        from_welcome: bool = False,
    ) -> None:
        """Phân tích và thực thi Slash Command (/help, /list, /chat, /send, /status, /leave, /quit)."""
        parts = raw_cmd.strip().split(maxsplit=1)
        if not parts:
            return
        cmd = parts[0].lower()
        arg = parts[1].strip() if len(parts) > 1 else ""

        if cmd in ("/help", "/commands"):
            self._command_popup_from_welcome = from_welcome or (self.current_partner is None)
            target_anchor = anchor or (
                self.welcome_view.cmd_pill if self._command_popup_from_welcome else self.composer.pill
            )
            self.command_popup.show_above(target_anchor)
            self.append_system_log("Đã mở danh sách Slash Commands (/help).")
            return

        if cmd == "/list":
            if not self.peers:
                self.append_system_log("[/list] Hiện chưa có thiết bị nào trực tuyến.")
                self.toast_manager.show_toast(
                    "Danh sách trực tuyến (0)",
                    "Chưa phát hiện thiết bị nào trên mạng LAN.",
                    level="info",
                )
            else:
                lines = [
                    f"{p.name} ({p.ip}:{p.tcp_port}, {p.status})"
                    for p in self.peers.values()
                ]
                summary = " · ".join(lines[:4]) + (" …" if len(lines) > 4 else "")
                self.append_system_log(f"[/list] {len(lines)} peer: " + "; ".join(lines))
                self.toast_manager.show_toast(
                    f"Đang trực tuyến ({len(lines)})",
                    summary,
                    level="info",
                    duration_ms=4500,
                )
            return

        if cmd == "/chat":
            if not arg:
                self.toast_manager.show_toast(
                    "Thiếu tên người dùng",
                    "Cú pháp: /chat <tên_peer>",
                    level="warning",
                )
                return
            matched = None
            if arg in self.peers:
                matched = arg
            else:
                arg_low = arg.lower()
                for pname in self.peers:
                    if pname.lower() == arg_low:
                        matched = pname
                        break
            if matched is None:
                self.toast_manager.show_toast(
                    "Không tìm thấy peer",
                    f"Không thấy '{arg}' trong danh sách trực tuyến. Dùng /list để xem.",
                    level="warning",
                )
                return
            self.on_peer_selected(matched)
            self.append_system_log(f"[/chat] Đã mở trò chuyện với {matched}.")
            return

        if cmd == "/send":
            if not self.current_partner:
                self.toast_manager.show_toast(
                    "Chưa chọn đối tác",
                    "Hãy chọn peer hoặc dùng /chat <tên> trước khi /send.",
                    level="warning",
                )
                return
            if not self._current_partner_online:
                self.toast_manager.show_toast(
                    "Không thể gửi file",
                    f"{self.current_partner.name} hiện đang ngoại tuyến.",
                    level="warning",
                )
                return
            if not arg:
                self.on_click_send_file()
                return
            fpath = arg.strip().strip('"').strip("'")
            if not os.path.isfile(fpath):
                self.toast_manager.show_toast(
                    "Không tìm thấy tập tin",
                    f"Đường dẫn không hợp lệ: {fpath}",
                    level="warning",
                )
                return
            self._send_file_to_current_partner(fpath)
            return

        if cmd == "/status":
            target_status = arg.lower()
            if target_status not in ("online", "away"):
                self.toast_manager.show_toast(
                    "Sai cú pháp /status",
                    "Vui lòng dùng: /status online hoặc /status away",
                    level="warning",
                )
                return
            target_idx = 0 if target_status == "online" else 1
            if self.combo_status.currentIndex() != target_idx:
                self.combo_status.setCurrentIndex(target_idx)
            self.toast_manager.show_toast(
                "Đã cập nhật trạng thái",
                f"Trạng thái hiện tại: {target_status.upper()}",
                level="success",
            )
            return

        if cmd == "/leave":
            if self.current_partner is None:
                self.toast_manager.show_toast(
                    "Thông báo",
                    "Bạn hiện đang ở màn hình chính.",
                    level="info",
                )
                return
            left_name = self.current_partner.name
            self._leave_current_chat()
            self.append_system_log(f"[/leave] Đã rời cuộc trò chuyện với {left_name}.")
            self.toast_manager.show_toast(
                "Đã rời cuộc trò chuyện",
                f"Đã đóng khung chat với {left_name}.",
                level="info",
            )
            return

        if cmd in ("/quit", "/exit"):
            self.append_system_log("[/quit] Đang đóng ứng dụng theo lệnh người dùng.")
            self.close()
            return

        self.append_system_log(f"Lệnh không hợp lệ: {raw_cmd} (gõ /help để xem hướng dẫn).")
        self.toast_manager.show_toast(
            "Lệnh không hợp lệ",
            f"Không hiểu '{cmd}'. Gõ /help để xem danh sách lệnh.",
            level="warning",
            duration_ms=4200,
        )

    def _on_message_too_long(self, actual_len: int, max_len: int) -> None:
        self.toast_manager.show_toast(
            "Tin nhắn quá dài",
            f"Tin nhắn ({actual_len:,} ký tự) vượt giới hạn {max_len:,} ký tự. Vui lòng chia nhỏ hoặc gửi bằng file.",
            level="warning",
            duration_ms=4500,
        )

    def on_click_send_message(self) -> None:
        """Gửi tin nhắn văn bản (hoặc thực thi Slash Command) tới peer đang chọn."""
        text = self.composer.text().strip()
        if text.startswith("/"):
            self.composer.clear()
            self._execute_slash_command(text, anchor=self.composer.pill, from_welcome=False)
            return

        if not self.current_partner:
            QMessageBox.warning(self, "Thông báo", "Vui lòng chọn một người trong danh sách để nhắn tin.")
            return

        if not self._current_partner_online:
            self.toast_manager.show_toast(
                "Không thể gửi tin",
                f"{self.current_partner.name} hiện đang ngoại tuyến.",
                level="warning",
            )
            return

        if not text:
            return
        if len(text) > config.MAX_MESSAGE_CHARS:
            self._on_message_too_long(len(text), config.MAX_MESSAGE_CHARS)
            return

        target_name = self.current_partner.name
        if not self.send_message_callback:
            self._on_send_message_result(target_name, text, True, "")
            return

        cb = self.send_message_callback

        def _send_worker() -> None:
            try:
                ok = bool(cb(target_name, text))
                self.sig_send_message_result.emit(target_name, text, ok, "")
            except Exception as e:
                self.sig_send_message_result.emit(target_name, text, False, str(e))

        threading.Thread(target=_send_worker, daemon=True).start()

    @pyqtSlot(str, str, bool, str)
    def _on_send_message_result(self, target_name: str, text: str, is_sent: bool, err_msg: str) -> None:
        if err_msg:
            self.append_system_log(f"Lỗi gửi tin tới {target_name}: {err_msg}")

        if is_sent:
            if self.composer.text().strip() == text:
                self.composer.clear()
            now_str = time.strftime("%H:%M:%S")
            msg_data = {
                "kind": "text",
                "sender": self.username,
                "text": text,
                "time": now_str,
                "ts": time.time(),
                "is_me": True,
            }
            self.chat_history[target_name].append(msg_data)
            self._save_chat_history()
            if self.current_partner and self.current_partner.name == target_name:
                self._append_history_item(msg_data)
            self._update_peer_preview(target_name, text, now_str)
            self.composer.focus_input()
        else:
            box = QMessageBox(self)
            box.setIcon(QMessageBox.Icon.Critical)
            box.setWindowTitle("Lỗi kết nối")
            box.setTextFormat(Qt.TextFormat.PlainText)
            box.setText(f"Không thể gửi tin nhắn tới {target_name}. Peer có thể đã offline.")
            box.exec()

    def on_click_send_file(self) -> None:
        """Mở hộp thoại chọn file và gọi luồng FileSenderThread của Member A."""
        if not self.current_partner:
            QMessageBox.warning(self, "Thông báo", "Vui lòng chọn một người trong danh sách để gửi file.")
            return

        if not self._current_partner_online:
            self.toast_manager.show_toast(
                "Không thể gửi file",
                f"{self.current_partner.name} hiện đang ngoại tuyến.",
                level="warning",
            )
            return

        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Chọn file gửi trong mạng LAN",
            "",
            "Tất cả các file (*.*)",
        )
        if not file_path:
            return
        if not os.path.isfile(file_path):
            QMessageBox.warning(self, "Lỗi", "File không hợp lệ hoặc không tồn tại.")
            return

        self._send_file_to_current_partner(file_path)

    def _send_file_to_current_partner(self, file_path: str) -> None:
        if not self.current_partner or not self._current_partner_online:
            return
        if not os.path.isfile(file_path):
            return

        target_name = self.current_partner.name
        filename = os.path.basename(file_path)
        filesize = os.path.getsize(file_path)
        now_str = time.strftime("%H:%M:%S")
        transfer_id = f"ul-{uuid.uuid4().hex[:10]}"

        # Đăng ký vào khay tiến độ đa file
        self.transfer_tray.register_outbound(filename, filesize, file_path, transfer_id=transfer_id)

        # Chèn thẻ file vào lịch sử chat
        file_entry = {
            "kind": "file",
            "transfer_id": transfer_id,
            "sender": self.username,
            "filename": filename,
            "total_bytes": filesize,
            "local_path": file_path,
            "status": "sending",
            "detail": "",
            "time": now_str,
            "ts": time.time(),
            "is_me": True,
        }
        self.chat_history[target_name].append(file_entry)
        self._file_entries_by_id[transfer_id] = (target_name, file_entry)
        self._save_chat_history()
        bubble = self._append_history_item(file_entry)
        if isinstance(bubble, FileBubbleWidget):
            self._active_file_bubbles[filename].append((file_entry, bubble))

        self._update_peer_preview(target_name, f"[Tệp] {filename}", now_str)

        if self.send_file_callback:
            try:
                sig_params = inspect.signature(self.send_file_callback).parameters
                if len(sig_params) >= 3:
                    self.send_file_callback(target_name, file_path, transfer_id)
                else:
                    self.send_file_callback(target_name, file_path)
                self.append_system_log(f"Bắt đầu gửi file '{filename}' tới {target_name}...")
            except Exception as e:
                self._on_file_transfer_finished_by_id(
                    transfer_id, "upload", target_name, filename, False, str(e), file_path
                )
        else:
            self.append_system_log(f"[MOCK] Đang mô phỏng gửi file '{filename}' tới {target_name}...")

    def on_change_status(self, index: int) -> None:
        """Xử lý khi người dùng thay đổi trạng thái cá nhân Online/Away."""
        status_map = {0: "online", 1: "away"}
        new_status = status_map.get(index, "online")
        self.profile_avatar.set_status(new_status)

        if self.status_change_callback:
            try:
                self.status_change_callback(new_status)
            except Exception as e:
                self.append_system_log(f"Lỗi cập nhật trạng thái: {e}")

        self.append_system_log(f"Trạng thái cá nhân được đổi thành: {new_status.upper()}")

    def on_peer_selected(self, peer_or_item) -> None:
        """Khi người dùng nhấp vào một peer trên danh sách bên trái (nhận str hoặc QListWidgetItem)."""
        if isinstance(peer_or_item, str):
            peer_name = peer_or_item
        elif isinstance(peer_or_item, QListWidgetItem):
            peer_name = peer_or_item.data(Qt.ItemDataRole.UserRole) or peer_or_item.text()
        else:
            return

        if not peer_name or peer_name not in self.peers:
            return

        if (
            self.current_partner
            and self.current_partner.name == peer_name
            and self.chat_stack.currentIndex() == 1
            and self.unread_counts.get(peer_name, 0) == 0
        ):
            self.composer.focus_input()
            return

        peer = self.peers[peer_name]
        self.current_partner = peer
        self._current_partner_online = True

        self.chat_stack.setCurrentIndex(1)
        self.toast_manager.set_top_offset(72)
        self.offline_banner.setVisible(False)
        self._update_chat_header(peer, is_online=True)

        self.btn_header_send_file.setEnabled(True)
        self._sync_header_send_file_icon()
        self.composer.set_enabled_state(True)
        self.composer.focus_input()

        # Lấy tin nhắn chưa đọc từ UnreadStore nếu có callback
        if self.select_peer_callback:
            unread_msgs = self.select_peer_callback(peer_name)
            if unread_msgs:
                now_str = time.strftime("%H:%M:%S")
                now_ts = time.time()
                for text in unread_msgs:
                    self.chat_history[peer_name].append({
                        "kind": "text",
                        "sender": peer_name,
                        "text": text,
                        "time": now_str,
                        "ts": now_ts,
                        "is_me": False,
                    })
                self._update_peer_preview(peer_name, unread_msgs[-1], now_str)

        # Xóa badge unread count & cập nhật highlight trên sidebar
        self.unread_counts[peer_name] = 0
        if peer_name in self._peer_widgets:
            self._peer_widgets[peer_name].set_unread(0)
        for name, widget in self._peer_widgets.items():
            widget.set_selected(name == peer_name)

        self._reload_chat_display_for_current_partner()

    def _on_click_open_downloads(self) -> None:
        """Mở thư mục downloads trên máy tính."""
        folder = config.DOWNLOAD_DIR
        os.makedirs(folder, exist_ok=True)
        try:
            if sys.platform == "win32":
                os.startfile(folder)  # type: ignore[attr-defined]
            else:
                subprocess.Popen(["xdg-open", folder])
        except Exception as e:
            self.append_system_log(f"Không thể mở thư mục downloads: {e}")

    # ==========================================================================
    # SLOTS XỬ LÝ DỮ LIỆU TỪ SIGNALS MẠNG (THREAD-SAFE EVENT HANDLERS)
    # ==========================================================================
    @pyqtSlot(list)
    def update_peer_list(self, peers: List[PeerInfo]) -> None:
        """Cập nhật danh sách peers từ mảng dữ liệu mà không phá vỡ widget hiện có."""
        incoming_map = {p.name: p for p in peers}

        # Xóa những peer không còn trong danh sách mới
        for old_name in list(self.peers.keys()):
            if old_name not in incoming_map:
                self._remove_peer_widget(old_name)

        self.peers = dict(incoming_map)
        for peer in peers:
            self._upsert_peer_widget(peer)

        self._sync_peer_order_and_empty_state()

    @pyqtSlot(object)
    def handle_peer_updated(self, peer: PeerInfo) -> None:
        """Xử lý cập nhật thông tin 1 peer nhận được từ UDPListener (không gây nhấp nháy)."""
        prev = self.peers.get(peer.name)
        is_new = prev is None
        self.peers[peer.name] = peer

        if is_new:
            self._peer_last_activity.setdefault(peer.name, time.time())
            self._upsert_peer_widget(peer)
            self._sync_peer_order_and_empty_state()
            self.append_system_log(f"Phát hiện peer mới: {peer.name} [{peer.ip}:{peer.tcp_port}] ({peer.status})")
            self.toast_manager.show_toast(
                "Thiết bị mới trực tuyến",
                f"{peer.name} ({peer.ip}:{peer.tcp_port})",
                level="info",
            )
        else:
            changed = (
                prev.ip != peer.ip
                or prev.tcp_port != peer.tcp_port
                or prev.status != peer.status
            )
            if changed:
                self._upsert_peer_widget(peer)

        # Nếu đang mở khung chat với chính peer này (kể cả vừa online lại sau khi offline)
        if self.current_partner and self.current_partner.name == peer.name:
            was_offline = not self._current_partner_online
            self.current_partner = peer
            self._current_partner_online = True
            if was_offline:
                self.offline_banner.setVisible(False)
                self.btn_header_send_file.setEnabled(True)
                self._sync_header_send_file_icon()
                self.composer.set_enabled_state(True)
            if is_new or was_offline or (prev and (prev.ip != peer.ip or prev.tcp_port != peer.tcp_port or prev.status != peer.status)):
                self._update_chat_header(peer, is_online=True)

    @pyqtSlot(str)
    def handle_peer_offline(self, peer_name: str) -> None:
        """Xử lý khi một peer bị Reaper xóa do quá 10s không gửi heartbeat."""
        if peer_name not in self.peers:
            return

        del self.peers[peer_name]
        self._remove_peer_widget(peer_name)
        self._sync_peer_order_and_empty_state()

        self.append_system_log(f"Peer '{peer_name}' đã offline (quá 10s không có heartbeat).")
        self.toast_manager.show_toast(
            "Peer ngoại tuyến",
            f"{peer_name} không còn phản hồi trong mạng LAN.",
            level="warning",
        )

        # Nếu đang chọn chat với peer này -> giữ lịch sử, khóa gửi & bật banner cảnh báo
        if self.current_partner and self.current_partner.name == peer_name:
            self._current_partner_online = False
            self.offline_banner.setVisible(True)
            self._update_chat_header(self.current_partner, is_online=False)
            self.btn_header_send_file.setEnabled(False)
            self._sync_header_send_file_icon()
            self.composer.set_enabled_state(
                False,
                f"{peer_name} đã ngoại tuyến — không thể gửi tin nhắn lúc này.",
            )

    @pyqtSlot(str, str)
    def display_incoming_message(self, sender: str, text: str) -> None:
        """Xử lý tin nhắn TCP nhận được từ TCPServer."""
        if len(text) > config.MAX_MESSAGE_CHARS:
            orig_len = len(text)
            text = (
                text[: config.MAX_MESSAGE_CHARS]
                + f"\n… [Đã rút gọn: {orig_len:,} ký tự vượt giới hạn {config.MAX_MESSAGE_CHARS:,}]"
            )
        now_str = time.strftime("%H:%M:%S")
        msg_data = {
            "kind": "text",
            "sender": sender,
            "text": text,
            "time": now_str,
            "ts": time.time(),
            "is_me": False,
        }
        self.chat_history[sender].append(msg_data)
        self._save_chat_history()
        self._update_peer_preview(sender, text, now_str)

        if self.current_partner and self.current_partner.name == sender:
            self._append_history_item(msg_data)
        else:
            self.unread_counts[sender] += 1
            if sender in self._peer_widgets:
                self._peer_widgets[sender].set_unread(self.unread_counts[sender])
            self._sync_peer_order_and_empty_state()

            snippet = text[:48] + ("…" if len(text) > 48 else "")
            self.append_system_log(f"Tin nhắn mới từ {sender}: {snippet}")
            self.toast_manager.show_toast(f"Tin nhắn từ {sender}", snippet, level="info")

    @pyqtSlot(str, int)
    def update_unread_badge(self, sender: str, count: int) -> None:
        """Cập nhật số tin nhắn chưa đọc của một peer cụ thể."""
        if self.current_partner and self.current_partner.name == sender:
            return
        self.unread_counts[sender] = max(0, count)
        if sender in self._peer_widgets:
            self._peer_widgets[sender].set_unread(self.unread_counts[sender])
        self._sync_peer_order_and_empty_state()

    def _find_displayed_widget_for_entry(self, entry: Dict) -> Optional[QWidget]:
        for item, widget in self._displayed_items:
            if item is entry:
                return widget
        return None

    @pyqtSlot(str, str, str, str, int, int)
    def _on_file_transfer_progress_by_id(
        self,
        transfer_id: str,
        direction: str,
        _peer_name: str,
        filename: str,
        current: int,
        total: int,
    ) -> None:
        self.transfer_tray.update_progress_by_id(transfer_id, direction, filename, current, total)

    @pyqtSlot(str, str, str, str, bool, str, str)
    def _on_file_transfer_finished_by_id(
        self,
        transfer_id: str,
        direction: str,
        peer_name: str,
        filename: str,
        is_success: bool,
        msg: str,
        local_path: str,
    ) -> None:
        row = self.transfer_tray.mark_finished_by_id(
            transfer_id, direction, filename, is_success, msg, config.DOWNLOAD_DIR, local_path=local_path
        )
        resolved_path = local_path or (row.local_path if row else "")
        total_bytes = row.total_bytes if row else 0

        entry_pair = self._file_entries_by_id.pop(transfer_id, None)
        if entry_pair is not None:
            _, entry = entry_pair
            entry["status"] = "success" if is_success else "error"
            entry["detail"] = msg
            if resolved_path:
                entry["local_path"] = resolved_path
            widget = self._find_displayed_widget_for_entry(entry)
            if isinstance(widget, FileBubbleWidget):
                widget.update_status(entry["status"], msg, entry.get("local_path"))
        elif direction == "download" and peer_name:
            now_str = time.strftime("%H:%M:%S")
            if not total_bytes and resolved_path and os.path.isfile(resolved_path):
                total_bytes = os.path.getsize(resolved_path)
            in_entry = {
                "kind": "file",
                "transfer_id": transfer_id,
                "sender": peer_name,
                "filename": filename,
                "total_bytes": total_bytes,
                "local_path": resolved_path if is_success else "",
                "status": "success" if is_success else "error",
                "detail": msg,
                "time": now_str,
                "ts": time.time(),
                "is_me": False,
            }
            self.chat_history[peer_name].append(in_entry)
            self._update_peer_preview(peer_name, f"[Tệp] {filename}", now_str)
            if self.current_partner and self.current_partner.name == peer_name:
                self._append_history_item(in_entry)
            else:
                self.unread_counts[peer_name] += 1
                if peer_name in self._peer_widgets:
                    self._peer_widgets[peer_name].set_unread(self.unread_counts[peer_name])
                self._sync_peer_order_and_empty_state()

        self._save_chat_history()
        if is_success:
            self.append_system_log(f"Hoàn tất file '{filename}': {msg}")
            self.toast_manager.show_toast(
                "Truyền tệp hoàn tất",
                f"{filename}" + (f" — {msg}" if msg else ""),
                level="success",
            )
        else:
            self.append_system_log(f"Lỗi file '{filename}': {msg}")
            self.toast_manager.show_toast(
                "Lỗi truyền tệp",
                f"{filename}: {msg}",
                level="error",
                duration_ms=5000,
            )

    @pyqtSlot(str, int, int)
    def update_file_progress(self, filename: str, current: int, total: int) -> None:
        """Cập nhật tiến độ truyền file song song trên FileTransferTray (legacy fallback)."""
        self.transfer_tray.update_progress(filename, current, total)

    @pyqtSlot(str, bool, str)
    def on_file_transfer_finished(self, filename: str, is_success: bool, msg: str) -> None:
        """Xử lý khi hoàn thành hoặc có lỗi trong quá trình gửi/nhận file (legacy fallback)."""
        row = self.transfer_tray.mark_finished(filename, is_success, msg, config.DOWNLOAD_DIR)

        queue = self._active_file_bubbles.get(filename)
        if queue:
            entry, _old_bubble = queue.popleft()
            entry["status"] = "success" if is_success else "error"
            entry["detail"] = msg
            if row and row.local_path:
                entry["local_path"] = row.local_path
            widget = self._find_displayed_widget_for_entry(entry)
            if isinstance(widget, FileBubbleWidget):
                widget.update_status(entry["status"], msg, entry.get("local_path"))
        self._save_chat_history()

        if is_success:
            self.append_system_log(f"Hoàn tất file '{filename}': {msg}")
            self.toast_manager.show_toast(
                "Truyền tệp hoàn tất",
                f"{filename}" + (f" — {msg}" if msg else ""),
                level="success",
            )
        else:
            self.append_system_log(f"Lỗi file '{filename}': {msg}")
            self.toast_manager.show_toast(
                "Lỗi truyền tệp",
                f"{filename}: {msg}",
                level="error",
                duration_ms=5000,
            )

    @pyqtSlot(str)
    def append_system_log(self, text: str) -> None:
        """Ghi thông báo hệ thống vào ngăn SystemLogDrawer."""
        self.log_drawer.append_log(text)
        if not self.log_drawer.isVisible():
            self._unseen_logs += 1
            self.btn_toggle_log.setText(f" Log ({self._unseen_logs})")

    # ==========================================================================
    # CÁC HÀM TIỆN ÍCH SIDEBAR & CHAT CANVAS
    # ==========================================================================
    def _upsert_peer_widget(self, peer: PeerInfo) -> PeerItemWidget:
        widget = self._peer_widgets.get(peer.name)
        if widget is None:
            widget = PeerItemWidget(peer, palette=self._palette)
            widget.clicked.connect(self.on_peer_selected)
            unread = self.unread_counts.get(peer.name, 0)
            widget.set_unread(unread)
            if peer.name in self._peer_last_preview:
                prev_txt, prev_time = self._peer_last_preview[peer.name]
                widget.set_last_message(prev_txt, prev_time)
            if self.current_partner and self.current_partner.name == peer.name:
                widget.set_selected(True)
            self._peer_widgets[peer.name] = widget
            # Chèn trước spacer cuối
            self.peer_list_layout.insertWidget(max(0, self.peer_list_layout.count() - 1), widget)
        else:
            widget.update_peer(peer)
            widget.set_selected(bool(self.current_partner and self.current_partner.name == peer.name))
        return widget

    def _remove_peer_widget(self, peer_name: str) -> None:
        widget = self._peer_widgets.pop(peer_name, None)
        if widget is not None:
            self.peer_list_layout.removeWidget(widget)
            widget.hide()
            widget.setParent(None)
            widget.deleteLater()

    def _update_peer_preview(self, peer_name: str, preview_text: str, time_str: str) -> None:
        self._peer_last_activity[peer_name] = time.time()
        self._peer_last_preview[peer_name] = (preview_text, time_str)
        if peer_name in self._peer_widgets:
            self._peer_widgets[peer_name].set_last_message(preview_text, time_str)

    def _sync_peer_order_and_empty_state(self) -> None:
        count = len(self.peers)
        self.lbl_peer_count.setText(f"ĐANG TRỰC TUYẾN ({count})")
        self.welcome_view.update_peer_count(count)

        ordered_names = sorted(
            self._peer_widgets.keys(),
            key=lambda n: (
                0 if self.unread_counts.get(n, 0) > 0 else 1,
                -self._peer_last_activity.get(n, 0.0),
                n.lower(),
            ),
        )

        # Kiểm tra thứ tự hiện tại để tránh remove/insert lại không cần thiết
        current_order: List[str] = []
        for i in range(self.peer_list_layout.count()):
            w = self.peer_list_layout.itemAt(i).widget()
            if isinstance(w, PeerItemWidget):
                current_order.append(w.peer_name)

        if current_order != ordered_names:
            for name in ordered_names:
                w = self._peer_widgets[name]
                self.peer_list_layout.removeWidget(w)
            insert_idx = 0
            for name in ordered_names:
                self.peer_list_layout.insertWidget(insert_idx, self._peer_widgets[name])
                insert_idx += 1

        self._apply_peer_filter(self.search_input.text())

    def _apply_peer_filter(self, query: str) -> None:
        q = (query or "").strip().lower()
        visible_count = 0
        for name, widget in self._peer_widgets.items():
            peer = self.peers.get(name)
            matched = not q or q in name.lower() or (peer is not None and q in peer.ip.lower())
            widget.setVisible(matched)
            if matched:
                visible_count += 1

        if len(self._peer_widgets) == 0:
            self.lbl_empty_peers.setText("Chưa có thiết bị nào trên mạng LAN.\nĐang lắng nghe tín hiệu UDP...")
            self.lbl_empty_peers.setVisible(True)
        elif visible_count == 0:
            self.lbl_empty_peers.setText(f"Không tìm thấy thiết bị khớp với '{query.strip()}'.")
            self.lbl_empty_peers.setVisible(True)
        else:
            self.lbl_empty_peers.setVisible(False)

    def _update_chat_header(self, peer: PeerInfo, is_online: bool) -> None:
        self.chat_avatar.set_name(peer.name)
        self.chat_avatar.set_status(peer.status if is_online else "offline")
        self.lbl_chat_title.setText(peer.name)
        self.lbl_chat_subtitle.setText(f"Địa chỉ TCP: {peer.ip}:{peer.tcp_port}")
        self._sync_chat_header_status_pill(peer if is_online else None)

    def _sync_chat_header_status_pill(self, peer_override: Optional[PeerInfo] = None) -> None:
        p = self._palette
        if self.current_partner is None:
            return
        if not self._current_partner_online:
            color = p.status_offline
            label = "Offline"
        else:
            target = peer_override or self.current_partner
            if target.status == "away":
                color = p.status_away
                label = "Away"
            else:
                color = p.status_online
                label = "Online"

        self.lbl_chat_status_pill.setText(label)
        self.lbl_chat_status_pill.setStyleSheet(
            f"#StatusPill {{"
            f"  background-color: {p.bg_surface_alt};"
            f"  color: {color};"
            f"  border: 1px solid {p.border};"
            f"}}"
        )

    @staticmethod
    def _can_group(prev_msg: Optional[Dict], next_msg: Optional[Dict]) -> bool:
        if not prev_msg or not next_msg:
            return False
        if prev_msg.get("kind", "text") != "text" or next_msg.get("kind", "text") != "text":
            return False
        if bool(prev_msg.get("is_me")) != bool(next_msg.get("is_me")):
            return False
        if prev_msg.get("sender") != next_msg.get("sender"):
            return False
        t1 = float(prev_msg.get("ts", 0.0))
        t2 = float(next_msg.get("ts", 0.0))
        if t1 > 0 and t2 > 0 and abs(t2 - t1) > 120.0:
            return False
        return True

    def _clear_chat_canvas(self) -> None:
        for _, widget in self._displayed_items:
            if hasattr(widget, "cleanup_media"):
                widget.cleanup_media()
            self.chat_layout.removeWidget(widget)
            widget.hide()
            widget.setParent(None)
            widget.deleteLater()
        self._displayed_items.clear()
        self.btn_scroll_bottom.setVisible(False)

    def _reload_chat_display_for_current_partner(self) -> None:
        self._clear_chat_canvas()
        if not self.current_partner:
            return
        self._stick_to_bottom = True

        history = self.chat_history.get(self.current_partner.name, [])
        n = len(history)
        max_bw = self._current_max_bubble_width()

        for idx, item in enumerate(history):
            kind = item.get("kind", "text")
            if kind == "file":
                w: QWidget = FileBubbleWidget(
                    filename=item.get("filename", "file"),
                    total_bytes=item.get("total_bytes", 0),
                    local_path=item.get("local_path", ""),
                    time_str=item.get("time", ""),
                    is_me=bool(item.get("is_me", True)),
                    sender_name=item.get("sender", self.username),
                    status=item.get("status", "sending"),
                    detail=item.get("detail", ""),
                    palette=self._palette,
                    max_bubble_width=max_bw,
                )
            else:
                prev_m = history[idx - 1] if idx > 0 else None
                next_m = history[idx + 1] if idx + 1 < n else None
                same_prev = self._can_group(prev_m, item)
                same_next = self._can_group(item, next_m)
                if same_prev and same_next:
                    gpos = "middle"
                elif same_prev:
                    gpos = "last"
                elif same_next:
                    gpos = "first"
                else:
                    gpos = "solo"
                w = ChatMessageWidget(
                    msg=item,
                    group_pos=gpos,
                    palette=self._palette,
                    max_bubble_width=max_bw,
                )

            self.chat_layout.insertWidget(max(0, self.chat_layout.count() - 1), w)
            self._displayed_items.append((item, w))

        QTimer.singleShot(0, self._scroll_chat_to_bottom)

    def _append_history_item(self, item: Dict) -> QWidget:
        sb = self.chat_scroll.verticalScrollBar()
        was_near_bottom = sb.value() >= sb.maximum() - 48
        max_bw = self._current_max_bubble_width()

        kind = item.get("kind", "text")
        if kind == "file":
            widget: QWidget = FileBubbleWidget(
                filename=item.get("filename", "file"),
                total_bytes=item.get("total_bytes", 0),
                local_path=item.get("local_path", ""),
                time_str=item.get("time", ""),
                is_me=bool(item.get("is_me", True)),
                sender_name=item.get("sender", self.username),
                status=item.get("status", "sending"),
                detail=item.get("detail", ""),
                palette=self._palette,
                max_bubble_width=max_bw,
            )
        else:
            gpos = "solo"
            if self._displayed_items:
                prev_item, prev_widget = self._displayed_items[-1]
                if isinstance(prev_widget, ChatMessageWidget) and self._can_group(prev_item, item):
                    prev_gpos = prev_widget._group_pos
                    prev_widget.set_group_pos("first" if prev_gpos == "solo" else "middle")
                    gpos = "last"
            widget = ChatMessageWidget(
                msg=item,
                group_pos=gpos,
                palette=self._palette,
                max_bubble_width=max_bw,
            )

        self.chat_layout.insertWidget(max(0, self.chat_layout.count() - 1), widget)
        self._displayed_items.append((item, widget))

        if item.get("is_me") or was_near_bottom:
            self._stick_to_bottom = True
            QTimer.singleShot(0, self._scroll_chat_to_bottom)
        else:
            self._stick_to_bottom = False
            self.btn_scroll_bottom.setVisible(True)
            self._position_scroll_bottom_btn()

        return widget

    def _scroll_chat_to_bottom(self) -> None:
        self._stick_to_bottom = True
        sb = self.chat_scroll.verticalScrollBar()
        sb.setValue(sb.maximum())
        self.btn_scroll_bottom.setVisible(False)

    # ==========================================================================
    # LƯU / TẢI LỊCH SỬ TRÒ CHUYỆN CỤC BỘ (BUG-22)
    # ==========================================================================
    def _history_file_path(self) -> str:
        safe_user = re.sub(r"[^A-Za-z0-9._-]+", "_", self.username.strip()) or "User"
        return os.path.join(config.HISTORY_DIR, f"{safe_user}.json")

    def _load_chat_history(self) -> None:
        if not self.persist_history:
            return
        path = self._history_file_path()
        if not os.path.isfile(path):
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                return
            for peer_name, items in data.items():
                if not isinstance(items, list):
                    continue
                cleaned_items: List[Dict] = []
                for item in items:
                    if not isinstance(item, dict):
                        continue
                    if item.get("kind") == "file" and item.get("status") == "sending":
                        item["status"] = "error"
                        item["detail"] = "Bị gián đoạn khi đóng ứng dụng"
                    cleaned_items.append(item)
                if cleaned_items:
                    self.chat_history[peer_name] = cleaned_items
                    last = cleaned_items[-1]
                    prev_text = (
                        f"[Tệp] {last.get('filename', 'file')}"
                        if last.get("kind") == "file"
                        else str(last.get("text", ""))
                    )
                    self._peer_last_preview[peer_name] = (prev_text, str(last.get("time", "")))
        except Exception:
            pass

    def _save_chat_history(self) -> None:
        if not self.persist_history:
            return
        try:
            os.makedirs(config.HISTORY_DIR, exist_ok=True)
            path = self._history_file_path()
            tmp_path = f"{path}.tmp"
            serializable = {k: list(v[-500:]) for k, v in self.chat_history.items() if v}
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(serializable, f, ensure_ascii=False, indent=2)
            os.replace(tmp_path, path)
        except Exception:
            pass

    def closeEvent(self, event) -> None:
        for _, widget in self._displayed_items:
            if hasattr(widget, "cleanup_media"):
                widget.cleanup_media()
        self._save_chat_history()
        super().closeEvent(event)


# ==============================================================================
# CHẠY ĐỘC LẬP VÀ MÔ PHỎNG TEST GIAO DIỆN (STANDALONE MOCK RUNNER)
# ==============================================================================
if __name__ == "__main__":
    app = QApplication(sys.argv)

    window = MainWindow(username="Alice", my_ip="192.168.1.10", my_tcp_port=5000)

    # Mock callbacks để test tương tác gửi tin & gửi file đầy đủ ngay trong chế độ độc lập
    def _mock_send_message(target: str, text: str) -> bool:
        QTimer.singleShot(
            900,
            lambda t=target, msg=text: window.sig_chat_message_received.emit(
                t, f"Đã nhận được tin: \"{msg[:36]}\" 👍"
            ),
        )
        return True

    def _mock_send_file(_target: str, file_path: str) -> None:
        fname = os.path.basename(file_path)
        fsize = os.path.getsize(file_path)
        for step in range(1, 11):
            curr = int(fsize * step / 10)
            QTimer.singleShot(
                step * 140,
                lambda c=curr, n=fname, tot=fsize: window.sig_file_progress.emit(n, c, tot),
            )
        QTimer.singleShot(
            1550,
            lambda n=fname, p=file_path: window.sig_file_completed.emit(n, True, f"Đã gửi xong ({p})"),
        )

    window.send_message_callback = _mock_send_message
    window.send_file_callback = _mock_send_file
    window.show()

    # Kịch bản mô phỏng nhiều peer, tin nhắn gom cụm, truyền 2 file song song & peer offline
    peer_bob = PeerInfo(name="Bob", ip="192.168.1.15", tcp_port=5001, status="online")
    peer_charlie = PeerInfo(name="Charlie", ip="192.168.1.20", tcp_port=5002, status="away")
    peer_diana = PeerInfo(name="Diana", ip="192.168.1.24", tcp_port=5003, status="online")

    QTimer.singleShot(600, lambda: window.sig_peer_updated.emit(peer_bob))
    QTimer.singleShot(900, lambda: window.sig_peer_updated.emit(peer_charlie))
    QTimer.singleShot(1200, lambda: window.sig_peer_updated.emit(peer_diana))

    QTimer.singleShot(
        1700,
        lambda: window.sig_chat_message_received.emit(
            "Bob", "Chào Alice! Mình vừa kết nối vào mạng LAN nè."
        ),
    )
    QTimer.singleShot(
        2100,
        lambda: window.sig_chat_message_received.emit(
            "Bob", "Mình gửi bạn 2 tài liệu bài tập lớn để xem qua nhé!"
        ),
    )
    QTimer.singleShot(
        2600,
        lambda: window.sig_chat_message_received.emit(
            "Charlie", "Đang chạy Wireshark bắt gói UDP port 9999 rồi nha."
        ),
    )

    def _simulate_parallel_files() -> None:
        f1_total = 8 * 1024 * 1024
        f2_total = 3 * 1024 * 1024
        for i in range(1, 11):
            c1 = int(f1_total * i / 10)
            c2 = int(f2_total * i / 10)
            QTimer.singleShot(
                3200 + i * 220,
                lambda c=c1: window.sig_file_progress.emit("baocao_mang.pdf", c, f1_total),
            )
            QTimer.singleShot(
                3350 + i * 180,
                lambda c=c2: window.sig_file_progress.emit("wireshark_capture.pcapng", c, f2_total),
            )
        QTimer.singleShot(
            5250,
            lambda: window.sig_file_completed.emit(
                "wireshark_capture.pcapng", True, "Lưu tại downloads/wireshark_capture.pcapng"
            ),
        )
        QTimer.singleShot(
            5550,
            lambda: window.sig_file_completed.emit(
                "baocao_mang.pdf", True, "Lưu tại downloads/baocao_mang.pdf"
            ),
        )

    _simulate_parallel_files()
    QTimer.singleShot(6800, lambda: window.sig_peer_offline.emit("Diana"))

    sys.exit(app.exec())
