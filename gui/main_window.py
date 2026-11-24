"""
gui/main_window.py - Giao diện đồ họa chính (PyQt6) cho ứng dụng LAN Chat & File Sharing.
Tuân thủ 100% Kế hoạch kỹ thuật (PLAN/implementation_plan.md) và cơ chế Thread-Safe.
"""

import os
import sys
import time
from collections import defaultdict
from typing import Callable, Dict, List, Optional

from PyQt6.QtCore import Qt, QTimer, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QColor, QFont, QIcon
from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSplitter,
    QStatusBar,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

import config
from core.models import PeerInfo


# ==============================================================================
# BẢNG MÀU VÀ GIAO DIỆN QSS (MODERN CLEAN STYLING)
# ==============================================================================
QSS_STYLE = """
QMainWindow {
    background-color: #F4F6F9;
}

QWidget {
    font-family: "Segoe UI", "SF Pro Display", -apple-system, BlinkMacSystemFont, Roboto, sans-serif;
    font-size: 13px;
    color: #2D3748;
}

/* Header Bar */
#HeaderBar {
    background-color: #FFFFFF;
    border-bottom: 1px solid #E2E8F0;
    padding: 6px 14px;
}

#UserTitle {
    font-size: 15px;
    font-weight: 600;
    color: #1A202C;
}

#NetworkSubTitle {
    font-size: 12px;
    color: #718096;
}

/* Sidebar */
#SidebarWidget {
    background-color: #FFFFFF;
    border-right: 1px solid #E2E8F0;
}

#SidebarHeader {
    font-weight: 600;
    font-size: 13px;
    color: #4A5568;
    padding: 10px 14px 6px 14px;
    border-bottom: 1px solid #EDF2F7;
}

QListWidget {
    background-color: transparent;
    border: none;
    outline: none;
    padding: 6px;
}

QListWidget::item {
    border-radius: 8px;
    padding: 8px 10px;
    margin-bottom: 4px;
    background-color: #F8FAFC;
    border: 1px solid #EDF2F7;
}

QListWidget::item:hover {
    background-color: #EDF2F7;
}

QListWidget::item:selected {
    background-color: #EBF8FF;
    border: 1px solid #BEE3F8;
    color: #2B6CB0;
}

/* Chat Header */
#ChatHeaderBar {
    background-color: #FFFFFF;
    border-bottom: 1px solid #E2E8F0;
    padding: 10px 16px;
}

#ChatTargetName {
    font-size: 15px;
    font-weight: 600;
    color: #2D3748;
}

#ChatTargetStatus {
    font-size: 12px;
    color: #718096;
}

/* Chat History Display */
QTextEdit#ChatDisplay {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    padding: 12px;
    selection-background-color: #BEE3F8;
    line-height: 1.4;
}

/* Input Area */
QLineEdit#MessageInput {
    background-color: #FFFFFF;
    border: 1px solid #CBD5E0;
    border-radius: 8px;
    padding: 9px 12px;
    font-size: 13px;
}

QLineEdit#MessageInput:focus {
    border: 1px solid #3182CE;
}

QPushButton {
    border-radius: 8px;
    padding: 8px 16px;
    font-weight: 500;
}

QPushButton#SendBtn {
    background-color: #3182CE;
    color: #FFFFFF;
    border: none;
}

QPushButton#SendBtn:hover {
    background-color: #2B6CB0;
}

QPushButton#SendBtn:pressed {
    background-color: #2C5282;
}

QPushButton#SendBtn:disabled {
    background-color: #CBD5E0;
    color: #A0AEC0;
}

QPushButton#SendFileBtn {
    background-color: #EDF2F7;
    color: #2D3748;
    border: 1px solid #CBD5E0;
}

QPushButton#SendFileBtn:hover {
    background-color: #E2E8F0;
}

QPushButton#SendFileBtn:disabled {
    background-color: #F7FAFC;
    color: #CBD5E0;
    border: 1px solid #E2E8F0;
}

QPushButton#OpenDownloadsBtn {
    background-color: #F7FAFC;
    border: 1px solid #E2E8F0;
    color: #4A5568;
    padding: 4px 10px;
    border-radius: 6px;
    font-size: 12px;
}

QPushButton#OpenDownloadsBtn:hover {
    background-color: #EDF2F7;
}

QComboBox {
    border: 1px solid #CBD5E0;
    border-radius: 6px;
    padding: 3px 8px;
    background-color: #FFFFFF;
    font-size: 12px;
}

/* File Transfer Box */
#FileProgressFrame {
    background-color: #F7FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 8px;
    padding: 8px 12px;
    margin-bottom: 6px;
}

QProgressBar {
    border: 1px solid #E2E8F0;
    border-radius: 5px;
    text-align: center;
    background-color: #EDF2F7;
    height: 14px;
    font-size: 11px;
}

QProgressBar::chunk {
    background-color: #38A169;
    border-radius: 4px;
}
"""


class MainWindow(QMainWindow):
    """
    Cửa sổ chính của ứng dụng LAN Chat & File Sharing.
    Cung cấp giao diện đồ họa trực quan và cầu nối Signal/Slot thread-safe
    cho các module mạng của Member A (Sender) và Member B (Receiver).
    """

    # ==========================================================================
    # PYQT SIGNALS (CẦU NỐI THREAD-SAFE ĐỂ LUỒNG NGOẠI VI PHÁT VÀO GUI)
    # ==========================================================================
    sig_peer_list_updated = pyqtSignal(list)                    # List[PeerInfo]
    sig_peer_updated = pyqtSignal(object)                       # PeerInfo (cập nhật 1 peer)
    sig_peer_offline = pyqtSignal(str)                          # peer_name (peer bị xóa do timeout)
    sig_chat_message_received = pyqtSignal(str, str)            # sender_name, text
    sig_unread_updated = pyqtSignal(str, int)                   # sender_name, unread_count
    sig_file_progress = pyqtSignal(str, int, int)               # filename, current_bytes, total_bytes
    sig_file_completed = pyqtSignal(str, bool, str)             # filename, is_success, message
    sig_system_log = pyqtSignal(str)                            # thông báo hệ thống

    def __init__(self, username: str, my_ip: str, my_tcp_port: int):
        super().__init__()
        self.username = username
        self.my_ip = my_ip
        self.my_tcp_port = my_tcp_port

        # Quản lý trạng thái nội bộ
        self.current_partner: Optional[PeerInfo] = None
        self.peers: Dict[str, PeerInfo] = {}  # {peer_name: PeerInfo}
        # Lưu trữ lịch sử tin nhắn per-peer: {peer_name: [{"sender": str, "text": str, "time": str, "is_me": bool}]}
        self.chat_history: Dict[str, List[Dict]] = defaultdict(list)
        self.unread_counts: Dict[str, int] = defaultdict(int)

        # Callbacks nối ra ngoài cho tầng Network của Member A & B
        self.send_message_callback: Optional[Callable[[str, str], bool]] = None
        self.send_file_callback: Optional[Callable[[str, str], None]] = None
        self.status_change_callback: Optional[Callable[[str], None]] = None
        self.select_peer_callback: Optional[Callable[[str], List[str]]] = None

        # Khởi tạo giao diện
        self._init_ui()
        self._connect_signals()

        self.append_system_log(f"Ứng dụng đã khởi động thành công. Lắng nghe TCP tại {self.my_ip}:{self.my_tcp_port}")

    # ==========================================================================
    # THIẾT KẾ BỐ CỤC GIAO DIỆN (UI INITIALIZATION)
    # ==========================================================================
    def _init_ui(self):
        self.setWindowTitle(f"LAN Chat & File Sharing - [{self.username}]")
        self.resize(960, 680)
        self.setMinimumSize(800, 540)
        self.setStyleSheet(QSS_STYLE)

        central_widget = QWidget(self)
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 1. Top Header Bar
        top_bar = self._create_top_bar()
        main_layout.addWidget(top_bar)

        # 2. Main Content Splitter (Sidebar bên trái + Chat Area bên phải)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(1)

        sidebar_widget = self._create_sidebar()
        chat_widget = self._create_chat_panel()

        splitter.addWidget(sidebar_widget)
        splitter.addWidget(chat_widget)
        splitter.setSizes([260, 700])
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)

        main_layout.addWidget(splitter)

        # 3. Bottom Status Bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Sẵn sàng hoạt động trên mạng LAN.")

    def _create_top_bar(self) -> QWidget:
        """Tạo thanh Top bar chứa thông tin tài khoản, IP:Port và trạng thái."""
        top_bar = QWidget()
        top_bar.setObjectName("HeaderBar")
        layout = QHBoxLayout(top_bar)
        layout.setContentsMargins(16, 8, 16, 8)

        # Info user
        info_layout = QVBoxLayout()
        info_layout.setSpacing(2)
        lbl_user = QLabel(f"👤 {self.username}")
        lbl_user.setObjectName("UserTitle")
        lbl_sub = QLabel(f"Địa chỉ mạng: {self.my_ip}:{self.my_tcp_port} (TCP) | Broadcast: {config.DEFAULT_UDP_PORT} (UDP)")
        lbl_sub.setObjectName("NetworkSubTitle")
        info_layout.addWidget(lbl_user)
        info_layout.addWidget(lbl_sub)
        layout.addLayout(info_layout)

        layout.addStretch()

        # Nút mở thư mục downloads
        self.btn_open_downloads = QPushButton("📂 Mở Downloads")
        self.btn_open_downloads.setObjectName("OpenDownloadsBtn")
        self.btn_open_downloads.setToolTip(f"Mở thư mục: {config.DOWNLOAD_DIR}")
        self.btn_open_downloads.clicked.connect(self._on_click_open_downloads)
        layout.addWidget(self.btn_open_downloads)

        # ComboBox đổi trạng thái
        lbl_status_tag = QLabel("Trạng thái:")
        layout.addWidget(lbl_status_tag)
        self.combo_status = QComboBox()
        self.combo_status.addItems(["🟢 Online", "🟡 Away"])
        self.combo_status.currentIndexChanged.connect(self.on_change_status)
        layout.addWidget(self.combo_status)

        return top_bar

    def _create_sidebar(self) -> QWidget:
        """Tạo Sidebar hiển thị danh sách các Peer đang online trong mạng LAN."""
        sidebar = QWidget()
        sidebar.setObjectName("SidebarWidget")
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Header sidebar
        self.lbl_peer_count = QLabel("👥 Danh sách Peers (0)")
        self.lbl_peer_count.setObjectName("SidebarHeader")
        layout.addWidget(self.lbl_peer_count)

        # Danh sách peers
        self.peer_list_widget = QListWidget()
        self.peer_list_widget.itemClicked.connect(self.on_peer_selected)
        layout.addWidget(self.peer_list_widget)

        return sidebar

    def _create_chat_panel(self) -> QWidget:
        """Tạo panel bên phải: Header chat, Màn hình tin nhắn, Progress bar, Khung nhập tin."""
        chat_panel = QWidget()
        layout = QVBoxLayout(chat_panel)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(8)

        # 1. Header đối tác đang chat
        header_widget = QWidget()
        header_widget.setObjectName("ChatHeaderBar")
        h_layout = QVBoxLayout(header_widget)
        h_layout.setContentsMargins(12, 6, 12, 6)
        h_layout.setSpacing(2)

        self.lbl_chat_title = QLabel("💬 Vui lòng chọn một người từ danh sách để bắt đầu trò chuyện")
        self.lbl_chat_title.setObjectName("ChatTargetName")
        self.lbl_chat_subtitle = QLabel("Chưa kết nối")
        self.lbl_chat_subtitle.setObjectName("ChatTargetStatus")

        h_layout.addWidget(self.lbl_chat_title)
        h_layout.addWidget(self.lbl_chat_subtitle)
        layout.addWidget(header_widget)

        # 2. Màn hình hiển thị tin nhắn (QTextEdit)
        self.chat_display = QTextEdit()
        self.chat_display.setObjectName("ChatDisplay")
        self.chat_display.setReadOnly(True)
        self.chat_display.setPlaceholderText("Tin nhắn trò chuyện sẽ hiển thị ở đây...")
        layout.addWidget(self.chat_display, stretch=1)

        # 3. Thanh tiến độ truyền file (Ẩn mặc định)
        self.file_progress_box = QFrame()
        self.file_progress_box.setObjectName("FileProgressFrame")
        fp_layout = QVBoxLayout(self.file_progress_box)
        fp_layout.setContentsMargins(8, 6, 8, 6)
        fp_layout.setSpacing(4)

        self.lbl_file_status = QLabel("📁 Đang truyền file...")
        self.lbl_file_status.setStyleSheet("font-size: 12px; font-weight: 500; color: #2D3748;")
        self.file_progress_bar = QProgressBar()
        self.file_progress_bar.setRange(0, 100)
        self.file_progress_bar.setValue(0)

        fp_layout.addWidget(self.lbl_file_status)
        fp_layout.addWidget(self.file_progress_bar)
        self.file_progress_box.setVisible(False)
        layout.addWidget(self.file_progress_box)

        # 4. Hàng điều khiển gửi tin & gửi file
        input_layout = QHBoxLayout()
        input_layout.setSpacing(8)

        self.btn_send_file = QPushButton("📎 Gửi File...")
        self.btn_send_file.setObjectName("SendFileBtn")
        self.btn_send_file.setEnabled(False)
        self.btn_send_file.clicked.connect(self.on_click_send_file)

        self.input_message = QLineEdit()
        self.input_message.setObjectName("MessageInput")
        self.input_message.setPlaceholderText("Nhập tin nhắn... (Nhấn Enter để gửi)")
        self.input_message.setEnabled(False)
        self.input_message.returnPressed.connect(self.on_click_send_message)

        self.btn_send_msg = QPushButton("Gửi")
        self.btn_send_msg.setObjectName("SendBtn")
        self.btn_send_msg.setEnabled(False)
        self.btn_send_msg.clicked.connect(self.on_click_send_message)

        input_layout.addWidget(self.btn_send_file)
        input_layout.addWidget(self.input_message, stretch=1)
        input_layout.addWidget(self.btn_send_msg)

        layout.addLayout(input_layout)
        return chat_panel

    def _connect_signals(self):
        """Kết nối các PyQt Signals nội bộ và ngoại vi với các hàm xử lý Slots."""
        self.sig_peer_list_updated.connect(self.update_peer_list)
        self.sig_peer_updated.connect(self.handle_peer_updated)
        self.sig_peer_offline.connect(self.handle_peer_offline)
        self.sig_chat_message_received.connect(self.display_incoming_message)
        self.sig_unread_updated.connect(self.update_unread_badge)
        self.sig_file_progress.connect(self.update_file_progress)
        self.sig_file_completed.connect(self.on_file_transfer_finished)
        self.sig_system_log.connect(self.append_system_log)

    # ==========================================================================
    # SLOTS XỬ LÝ SỰ KIỆN TƯƠNG TÁC NGƯỜI DÙNG (USER ACTIONS)
    # ==========================================================================
    def on_click_send_message(self):
        """Gửi tin nhắn văn bản tới peer hiện đang được chọn."""
        if not self.current_partner:
            QMessageBox.warning(self, "Thông báo", "Vui lòng chọn một người trong danh sách để nhắn tin.")
            return

        text = self.input_message.text().strip()
        if not text:
            return

        target_name = self.current_partner.name
        self.input_message.clear()

        # Gọi qua Network Callback của Member A
        is_sent = True
        if self.send_message_callback:
            try:
                is_sent = self.send_message_callback(target_name, text)
            except Exception as e:
                is_sent = False
                self.append_system_log(f"Lỗi gửi tin tới {target_name}: {e}")

        if is_sent:
            # Lưu tin nhắn vào lịch sử
            now_str = time.strftime("%H:%M:%S")
            msg_data = {
                "sender": self.username,
                "text": text,
                "time": now_str,
                "is_me": True,
            }
            self.chat_history[target_name].append(msg_data)
            self._append_message_bubble(msg_data)
            self.status_bar.showMessage(f"Đã gửi tin nhắn tới {target_name}", 3000)
        else:
            QMessageBox.critical(self, "Lỗi kết nối", f"Không thể gửi tin nhắn tới {target_name}. Peer có thể đã offline.")

    def on_click_send_file(self):
        """Mở hộp thoại chọn file và gọi luồng FileSenderThread của Member A."""
        if not self.current_partner:
            QMessageBox.warning(self, "Thông báo", "Vui lòng chọn một người trong danh sách để gửi file.")
            return

        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Chọn file gửi trong mạng LAN",
            "",
            "Tất cả các file (*.*)"
        )

        if not file_path:
            return

        if not os.path.isfile(file_path):
            QMessageBox.warning(self, "Lỗi", "File không hợp lệ hoặc không tồn tại.")
            return

        filename = os.path.basename(file_path)
        filesize = os.path.getsize(file_path)

        # Hiển thị progress bar trên GUI
        self.update_file_progress(filename, 0, filesize)

        if self.send_file_callback:
            try:
                self.send_file_callback(self.current_partner.name, file_path)
                self.append_system_log(f"Bắt đầu gửi file '{filename}' tới {self.current_partner.name}...")
            except Exception as e:
                self.on_file_transfer_finished(filename, False, str(e))
        else:
            self.append_system_log(f"[MOCK] Đang mô phỏng gửi file '{filename}'...")

    def on_change_status(self, index: int):
        """Xử lý khi người dùng thay đổi trạng thái cá nhân Online/Away."""
        status_map = {0: "online", 1: "away"}
        new_status = status_map.get(index, "online")

        if self.status_change_callback:
            try:
                self.status_change_callback(new_status)
            except Exception as e:
                self.append_system_log(f"Lỗi cập nhật trạng thái: {e}")

        self.append_system_log(f"Trạng thái cá nhân được đổi thành: {new_status.upper()}")

    def on_peer_selected(self, item: QListWidgetItem):
        """Khi người dùng nhấp vào một peer trên danh sách bên trái."""
        peer_name = item.data(Qt.ItemDataRole.UserRole)
        if not peer_name or peer_name not in self.peers:
            return

        peer = self.peers[peer_name]
        self.current_partner = peer

        # Bật các nút gửi
        self.input_message.setEnabled(True)
        self.btn_send_msg.setEnabled(True)
        self.btn_send_file.setEnabled(True)
        self.input_message.setFocus()

        # Cập nhật Header
        status_dot = "🟢" if peer.status == "online" else "🟡"
        self.lbl_chat_title.setText(f"💬 {peer.name}  {status_dot}")
        self.lbl_chat_subtitle.setText(f"Địa chỉ TCP: {peer.ip}:{peer.tcp_port} | Trạng thái: {peer.status.upper()}")

        # Lấy các tin nhắn chưa đọc từ unread_store nếu có callback
        if self.select_peer_callback:
            unread_msgs = self.select_peer_callback(peer_name)
            if unread_msgs:
                now_str = time.strftime("%H:%M:%S")
                for text in unread_msgs:
                    self.chat_history[peer_name].append({
                        "sender": peer_name,
                        "text": text,
                        "time": now_str,
                        "is_me": False,
                    })

        # Xóa badge unread count
        self.unread_counts[peer_name] = 0
        self._refresh_peer_list_ui()

        # Hiển thị lại toàn bộ lịch sử chat của peer này
        self._reload_chat_display_for_current_partner()

    def _on_click_open_downloads(self):
        """Mở thư mục downloads trên máy tính."""
        folder = config.DOWNLOAD_DIR
        os.makedirs(folder, exist_ok=True)
        try:
            if sys.platform == "win32":
                os.startfile(folder)
            else:
                import subprocess
                subprocess.Popen(["xdg-open", folder])
        except Exception as e:
            self.append_system_log(f"Không thể mở thư mục downloads: {e}")

    # ==========================================================================
    # SLOTS XỬ LÝ DỮ LIỆU TỪ SIGNALS MẠNG (THREAD-SAFE EVENT HANDLERS)
    # ==========================================================================
    @pyqtSlot(list)
    def update_peer_list(self, peers: List[PeerInfo]):
        """Cập nhật toàn bộ danh sách peers từ mảng dữ liệu."""
        self.peers = {p.name: p for p in peers}
        self._refresh_peer_list_ui()

    @pyqtSlot(object)
    def handle_peer_updated(self, peer: PeerInfo):
        """Xử lý cập nhật thông tin 1 peer nhận được từ UDPListener."""
        is_new = peer.name not in self.peers
        self.peers[peer.name] = peer

        if is_new:
            self.append_system_log(f"Phát hiện peer mới: {peer.name} [{peer.ip}:{peer.tcp_port}] ({peer.status})")

        # Cập nhật nếu đang chat với chính peer này
        if self.current_partner and self.current_partner.name == peer.name:
            self.current_partner = peer
            status_dot = "🟢" if peer.status == "online" else "🟡"
            self.lbl_chat_title.setText(f"💬 {peer.name}  {status_dot}")
            self.lbl_chat_subtitle.setText(f"Địa chỉ TCP: {peer.ip}:{peer.tcp_port} | Trạng thái: {peer.status.upper()}")

        self._refresh_peer_list_ui()

    @pyqtSlot(str)
    def handle_peer_offline(self, peer_name: str):
        """Xử lý khi một peer bị Reaper xóa do quá 10s không gửi heartbeat."""
        if peer_name in self.peers:
            del self.peers[peer_name]
            self.append_system_log(f"Peer '{peer_name}' đã offline (quá 10s không có heartbeat).")

            # Nếu đang chọn chat với peer này
            if self.current_partner and self.current_partner.name == peer_name:
                self.lbl_chat_title.setText(f"💬 {peer_name} (Đã offline)")
                self.lbl_chat_subtitle.setText("Người dùng này hiện không còn trực tuyến.")

            self._refresh_peer_list_ui()

    @pyqtSlot(str, str)
    def display_incoming_message(self, sender: str, text: str):
        """Xử lý tin nhắn TCP nhận được từ TCPServer."""
        now_str = time.strftime("%H:%M:%S")
        msg_data = {
            "sender": sender,
            "text": text,
            "time": now_str,
            "is_me": False,
        }
        self.chat_history[sender].append(msg_data)

        # Nếu người gửi đang là người đang mở chat -> hiển thị ngay
        if self.current_partner and self.current_partner.name == sender:
            self._append_message_bubble(msg_data)
        else:
            # Ngược lại, tăng unread count và cập nhật danh sách
            self.unread_counts[sender] += 1
            self.append_system_log(f"Tin nhắn mới từ {sender}: {text[:30]}...")
            self._refresh_peer_list_ui()

    @pyqtSlot(str, int)
    def update_unread_badge(self, sender: str, count: int):
        """Cập nhật số tin nhắn chưa đọc của một peer cụ thể."""
        self.unread_counts[sender] = count
        self._refresh_peer_list_ui()

    @pyqtSlot(str, int, int)
    def update_file_progress(self, filename: str, current: int, total: int):
        """Cập nhật tiến độ truyền file (% và byte format)."""
        self.file_progress_box.setVisible(True)

        pct = int(current * 100 / total) if total > 0 else 0
        curr_mb = current / (1024 * 1024)
        total_mb = total / (1024 * 1024)

        self.file_progress_bar.setValue(pct)
        self.lbl_file_status.setText(
            f"📁 {filename} — {curr_mb:.2f} MB / {total_mb:.2f} MB ({pct}%)"
        )

    @pyqtSlot(str, bool, str)
    def on_file_transfer_finished(self, filename: str, is_success: bool, msg: str):
        """Xử lý khi hoàn thành hoặc có lỗi trong quá trình gửi/nhận file."""
        self.file_progress_box.setVisible(True)

        if is_success:
            self.file_progress_bar.setValue(100)
            self.lbl_file_status.setText(f"✅ Hoàn tất truyền file '{filename}'! {msg}")
            self.append_system_log(f"Hoàn tất file '{filename}': {msg}")
        else:
            self.lbl_file_status.setText(f"❌ Lỗi truyền file '{filename}': {msg}")
            self.append_system_log(f"Lỗi file '{filename}': {msg}")

        # Tự động ẩn thanh tiến độ sau 4 giây
        QTimer.singleShot(4000, lambda: self.file_progress_box.setVisible(False))

    @pyqtSlot(str)
    def append_system_log(self, text: str):
        """Hiển thị thông báo hệ thống lên thanh Status bar và khung chat."""
        self.status_bar.showMessage(text, 5000)
        now_str = time.strftime("%H:%M:%S")
        sys_html = f"""
        <div style="text-align: center; margin: 6px 0;">
            <span style="background-color: #EDF2F7; color: #718096; font-size: 11px; padding: 2px 8px; border-radius: 4px;">
                [{now_str}] ℹ️ {text}
            </span>
        </div>
        """
        self.chat_display.append(sys_html)
        self._scroll_chat_to_bottom()

    # ==========================================================================
    # CÁC HÀM TIỆN ÍCH HIỂN THỊ (UI RENDERING HELPERS)
    # ==========================================================================
    def _refresh_peer_list_ui(self):
        """Render lại toàn bộ danh sách peers trong QListWidget."""
        self.peer_list_widget.clear()
        self.lbl_peer_count.setText(f"👥 Danh sách Peers ({len(self.peers)})")

        for peer_name, peer in self.peers.items():
            status_icon = "🟢" if peer.status == "online" else "🟡"
            unread = self.unread_counts.get(peer_name, 0)

            unread_text = f" <b style='color:#E53E3E;'>({unread} unread)</b>" if unread > 0 else ""
            display_text = f"{status_icon} <b>{peer.name}</b> [{peer.ip}:{peer.tcp_port}]{unread_text}"

            item = QListWidgetItem()
            item.setData(Qt.ItemDataRole.UserRole, peer.name)

            # Tạo widget con cho mỗi dòng peer
            lbl_item = QLabel(display_text)
            lbl_item.setTextFormat(Qt.TextFormat.RichText)
            lbl_item.setStyleSheet("padding: 2px 4px; background: transparent;")

            item.setSizeHint(lbl_item.sizeHint())
            self.peer_list_widget.addItem(item)
            self.peer_list_widget.setItemWidget(item, lbl_item)

            # Giữ highlight nếu là partner hiện tại
            if self.current_partner and self.current_partner.name == peer_name:
                item.setSelected(True)

    def _reload_chat_display_for_current_partner(self):
        """Xóa màn hình chat và nạp lại toàn bộ lịch sử của partner đang chọn."""
        self.chat_display.clear()
        if not self.current_partner:
            return

        target_name = self.current_partner.name
        history = self.chat_history.get(target_name, [])

        for msg in history:
            self._append_message_bubble(msg)

        self._scroll_chat_to_bottom()

    def _append_message_bubble(self, msg: Dict):
        """Định dạng và append một bong bóng tin nhắn (HTML/RichText) vào QTextEdit."""
        is_me = msg.get("is_me", False)
        sender = "Tôi" if is_me else msg.get("sender", "Unknown")
        time_str = msg.get("time", "")
        # Escape HTML cơ bản để chống lỗi hiển thị ký tự đặc biệt
        raw_text = msg.get("text", "")
        clean_text = (
            raw_text.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace("\n", "<br>")
        )

        if is_me:
            bubble_html = f"""
            <div style="display: flex; justify-content: flex-end; margin: 6px 0;">
                <div style="text-align: right;">
                    <span style="font-size: 11px; color: #A0AEC0; margin-right: 4px;">{time_str}</span>
                    <b style="font-size: 12px; color: #3182CE;">{sender}</b><br>
                    <div style="display: inline-block; background-color: #3182CE; color: #FFFFFF;
                                padding: 7px 12px; border-radius: 10px; max-width: 75%;
                                text-align: left; margin-top: 2px;">
                        {clean_text}
                    </div>
                </div>
            </div>
            """
        else:
            bubble_html = f"""
            <div style="display: flex; justify-content: flex-start; margin: 6px 0;">
                <div style="text-align: left;">
                    <b style="font-size: 12px; color: #2D3748;">{sender}</b>
                    <span style="font-size: 11px; color: #A0AEC0; margin-left: 4px;">{time_str}</span><br>
                    <div style="display: inline-block; background-color: #EDF2F7; color: #1A202C;
                                padding: 7px 12px; border-radius: 10px; max-width: 75%;
                                text-align: left; margin-top: 2px;">
                        {clean_text}
                    </div>
                </div>
            </div>
            """

        self.chat_display.append(bubble_html)
        self._scroll_chat_to_bottom()

    def _scroll_chat_to_bottom(self):
        """Tự động cuộn khung chat xuống tin nhắn mới nhất."""
        sb = self.chat_display.verticalScrollBar()
        sb.setValue(sb.maximum())


# ==============================================================================
# CHẠY ĐỘC LẬP VÀ MÔ PHỎNG TEST GIAO DIỆN (STANDALONE MOCK RUNNER)
# ==============================================================================
if __name__ == "__main__":
    app = QApplication(sys.argv)

    # Khởi tạo cửa sổ cho user Alice
    window = MainWindow(username="Alice", my_ip="192.168.1.10", my_tcp_port=5000)
    window.show()

    # Tạo mock peers để test UI ngay lập tức
    peer_bob = PeerInfo(name="Bob", ip="192.168.1.15", tcp_port=5001, status="online")
    peer_charlie = PeerInfo(name="Charlie", ip="192.168.1.20", tcp_port=5002, status="away")

    # Bắn signal thêm peer vào GUI sau 1 giây
    QTimer.singleShot(1000, lambda: window.sig_peer_updated.emit(peer_bob))
    QTimer.singleShot(1500, lambda: window.sig_peer_updated.emit(peer_charlie))

    # Bắn signal tin nhắn đến từ Bob sau 2.5 giây
    QTimer.singleShot(
        2500,
        lambda: window.sig_chat_message_received.emit(
            "Bob", "Chào Alice! Mình vừa kết nối vào mạng LAN nè."
        ),
    )

    # Mô phỏng test progress bar gửi file sau 4 giây
    def simulate_mock_file():
        total = 10 * 1024 * 1024  # 10 MB
        for i in range(1, 11):
            curr = i * 1024 * 1024
            QTimer.singleShot(4000 + i * 200, lambda c=curr: window.sig_file_progress.emit("baocao_mang.pdf", c, total))
        QTimer.singleShot(6200, lambda: window.sig_file_completed.emit("baocao_mang.pdf", True, "Lưu tại downloads/baocao_mang.pdf"))

    simulate_mock_file()

    sys.exit(app.exec())
