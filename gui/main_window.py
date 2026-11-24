"""
gui/main_window.py — [AI Agent] Toàn bộ layout PyQt6 + Signal/Slot Bridge.
Phần giao diện do AI dựng sẵn.
"""
import sys
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QListWidget, QTextEdit, QLineEdit, QPushButton, QLabel,
    QComboBox, QProgressBar, QFileDialog, QMessageBox, QSplitter
)


class MainWindow(QMainWindow):
    # ── Signals thread-safe để cập nhật UI từ background threads ──
    sig_peer_list_updated    = pyqtSignal(list)         # [PeerInfo, ...]
    sig_chat_message_received = pyqtSignal(str, str)    # sender, text
    sig_unread_updated       = pyqtSignal(str, int)     # sender, unread_count
    sig_file_progress        = pyqtSignal(str, int, int) # filename, current, total
    sig_system_log           = pyqtSignal(str)          # thông báo hệ thống

    def __init__(self, username: str, my_tcp_port: int):
        super().__init__()
        self.username = username
        self.my_tcp_port = my_tcp_port
        self.current_partner = None

        self._init_ui()
        self._connect_signals()

    # ════════════════════════════════════════════════════
    #  Dựng giao diện
    # ════════════════════════════════════════════════════
    def _init_ui(self):
        self.setWindowTitle(
            f"P2P LAN Chat & File Sharing — {self.username} (Port: {self.my_tcp_port})"
        )
        self.resize(850, 600)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QHBoxLayout(central)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        layout.addWidget(splitter)

        # ── Panel trái: Trạng thái + Danh sách Peer ──
        left = QWidget()
        left_lay = QVBoxLayout(left)

        status_row = QHBoxLayout()
        status_row.addWidget(QLabel("Trạng thái:"))
        self.combo_status = QComboBox()
        self.combo_status.addItems(["online", "away"])
        status_row.addWidget(self.combo_status)
        left_lay.addLayout(status_row)

        left_lay.addWidget(QLabel("<b>Peers Online:</b>"))
        self.list_peers = QListWidget()
        left_lay.addWidget(self.list_peers)
        splitter.addWidget(left)

        # ── Panel phải: Chat + File + Input ──
        right = QWidget()
        right_lay = QVBoxLayout(right)

        self.lbl_partner = QLabel("<b>Chọn một peer bên trái để bắt đầu chat</b>")
        right_lay.addWidget(self.lbl_partner)

        self.txt_chat = QTextEdit()
        self.txt_chat.setReadOnly(True)
        right_lay.addWidget(self.txt_chat)

        file_row = QHBoxLayout()
        self.progress_file = QProgressBar()
        self.progress_file.setValue(0)
        self.btn_send_file = QPushButton("Gửi File...")
        file_row.addWidget(self.progress_file)
        file_row.addWidget(self.btn_send_file)
        right_lay.addLayout(file_row)

        input_row = QHBoxLayout()
        self.input_msg = QLineEdit()
        self.input_msg.setPlaceholderText("Nhập tin nhắn...")
        self.btn_send_msg = QPushButton("Gửi")
        input_row.addWidget(self.input_msg)
        input_row.addWidget(self.btn_send_msg)
        right_lay.addLayout(input_row)

        splitter.addWidget(right)
        splitter.setSizes([250, 600])

    # ════════════════════════════════════════════════════
    #  Kết nối tín hiệu
    # ════════════════════════════════════════════════════
    def _connect_signals(self):
        self.list_peers.itemClicked.connect(self._on_select_peer)
        self.btn_send_msg.clicked.connect(self.on_click_send_message)
        self.input_msg.returnPressed.connect(self.on_click_send_message)
        self.btn_send_file.clicked.connect(self.on_click_send_file)
        self.combo_status.currentTextChanged.connect(self.on_change_status)

        self.sig_chat_message_received.connect(self._append_chat)
        self.sig_file_progress.connect(self._update_progress)
        self.sig_system_log.connect(self._append_log)

    # ════════════════════════════════════════════════════
    #  Slots kết nối với Sender (Thành viên A sẽ gắn logic)
    # ════════════════════════════════════════════════════
    def _on_select_peer(self, item):
        self.current_partner = item.text()
        self.lbl_partner.setText(f"<b>Đang chat với: {self.current_partner}</b>")

    def on_click_send_message(self):
        """Lấy text từ QLineEdit, gọi TCPSender.send_chat_message() của Thành viên A."""
        text = self.input_msg.text().strip()
        if not text:
            return
        if not self.current_partner:
            QMessageBox.warning(self, "Chưa chọn peer", "Hãy chọn một peer từ danh sách!")
            return
        # → Thành viên A sẽ gắn logic gọi TCPSender ở đây
        self.txt_chat.append(f"<b>Tôi:</b> {text}")
        self.input_msg.clear()

    def on_click_send_file(self):
        """Mở QFileDialog chọn file, khởi chạy FileSenderThread của Thành viên A."""
        if not self.current_partner:
            QMessageBox.warning(self, "Chưa chọn peer", "Hãy chọn một peer từ danh sách!")
            return
        file_path, _ = QFileDialog.getOpenFileName(self, "Chọn file để gửi")
        if file_path:
            # → Thành viên A sẽ gắn logic khởi chạy FileSenderThread ở đây
            self.txt_chat.append(f"<i>[Gửi file: {file_path}]</i>")

    def on_change_status(self, new_status: str):
        """Gọi UDPBroadcaster.set_status() của Thành viên A."""
        # → Thành viên A sẽ gắn logic gọi UDPBroadcaster.set_status() ở đây
        self.txt_chat.append(f"<i>[Trạng thái → {new_status}]</i>")

    # ════════════════════════════════════════════════════
    #  Slots nhận dữ liệu từ Receiver (Thành viên B)
    # ════════════════════════════════════════════════════
    def handle_incoming_message(self, sender: str, text: str):
        """Nếu đang chọn sender → hiển thị; nếu không → tăng unread."""
        # → Thành viên B sẽ gắn logic Unread Store ở đây
        self.sig_chat_message_received.emit(sender, text)

    def _append_chat(self, sender: str, text: str):
        self.txt_chat.append(f"<b>{sender}:</b> {text}")

    def _update_progress(self, filename: str, current: int, total: int):
        pct = int((current / total) * 100) if total > 0 else 0
        self.progress_file.setValue(pct)

    def _append_log(self, text: str):
        self.txt_chat.append(f"<i>[Hệ thống] {text}</i>")
