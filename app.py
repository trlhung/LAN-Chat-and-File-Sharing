import argparse
import ctypes
import os
import socket
import sys
import threading
from typing import Dict, List, Optional

from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication, QDialog, QMessageBox

import config
from core.models import PeerInfo
from core.unread_store import UnreadStore
from gui.main_window import MainWindow
from gui.startup_dialog import StartupDialog
from network.file_sender import FileSenderThread
from network.protocol import DELIMITER, sanitize_name
from network.tcp_receiver import TCPServer
from network.tcp_sender import TCPSender
from network.udp_receiver import UDPListener
from network.udp_sender import UDPBroadcaster


def get_local_ip() -> str:
    """Lấy địa chỉ IP LAN của máy hiện tại (fallback về 127.0.0.1 nếu offline)."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        ip = sock.getsockname()[0]
        if ip:
            return ip
    except OSError:
        pass
    finally:
        try:
            sock.close()
        except OSError:
            pass

    try:
        ip = socket.gethostbyname(socket.gethostname())
        if ip:
            return ip
    except OSError:
        pass

    return "127.0.0.1"


def _set_windows_app_id() -> None:
    """Đặt AppUserModelID trên Windows để hiển thị đúng icon riêng trên Taskbar."""
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("LANChat.P2P.Client")
        except Exception:
            pass


def parse_arguments(argv: Optional[List[str]] = None):
    parser = argparse.ArgumentParser(description="P2P LAN Chat and File Sharing")
    parser.add_argument(
        "--name",
        type=str,
        default=None,
        help="Tên hiển thị (username). Nếu bỏ trống sẽ mở hộp thoại khởi chạy.",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=None,
        help=f"Cổng TCP lắng nghe (mặc định tự chọn từ {config.DEFAULT_TCP_PORT}).",
    )
    parser.add_argument(
        "--broadcast",
        type=str,
        default=config.BROADCAST_IP,
        help=f"Địa chỉ UDP broadcast (mặc định {config.BROADCAST_IP})",
    )
    parser.add_argument(
        "--no-history",
        action="store_true",
        help="Chạy phiên sạch: không tải lịch sử cũ và không lưu tin nhắn mới xuống ổ cứng.",
    )
    args = parser.parse_args(argv)

    if args.port is not None and not (1 <= args.port <= 65535):
        parser.error("--port must be between 1 and 65535")

    if args.name is not None:
        cleaned = args.name.replace(DELIMITER, "_").replace("\r", "").replace("\n", "").strip()
        if not cleaned:
            parser.error("--name cannot be empty or whitespace")
        args.name = sanitize_name(args.name)

    return args


def _build_session(
    app: QApplication,
    username: str,
    tcp_port: int,
    local_ip: str,
    broadcast_ip: str,
    persist_history: bool,
):
    """Khởi tạo MainWindow và các dịch vụ mạng cho một phiên làm việc."""
    window = MainWindow(
        username=username,
        my_ip=local_ip,
        my_tcp_port=tcp_port,
        persist_history=persist_history,
    )

    unread_store = UnreadStore()
    tcp_sender = TCPSender()

    state_lock = threading.Lock()
    active_peer_name: Optional[str] = None
    peer_endpoints: Dict[str, str] = {}

    def on_peer_updated(peer: PeerInfo) -> None:
        new_key = f"{peer.ip}:{peer.tcp_port}"
        with state_lock:
            old_key = peer_endpoints.get(peer.name)
            peer_endpoints[peer.name] = new_key
            if old_key and old_key != new_key:
                tcp_sender.close_connection(old_key)

        window.sig_peer_updated.emit(peer)

    def on_peer_offline(peer_name: str) -> None:
        with state_lock:
            old_key = peer_endpoints.pop(peer_name, None)
            if old_key:
                tcp_sender.close_connection(old_key)
        window.sig_peer_offline.emit(peer_name)

    def on_message_received(sender_name: str, text: str) -> None:
        window.sig_chat_message_received.emit(sender_name, text)

    def on_file_event(
        transfer_id: str,
        event_type: str,
        sender_name: str,
        filename: str,
        received: int,
        total: int,
        detail_or_path: str,
    ) -> None:
        if event_type == "progress":
            window.sig_file_transfer_progress.emit(
                transfer_id, "download", sender_name, filename, received, total
            )
        elif event_type == "completed":
            window.sig_file_transfer_finished.emit(
                transfer_id,
                "download",
                sender_name,
                filename,
                True,
                f"Saved at {detail_or_path}",
                detail_or_path,
            )
        elif event_type == "failed":
            window.sig_file_transfer_finished.emit(
                transfer_id, "download", sender_name, filename, False, detail_or_path, ""
            )

    def on_peer_disconnected(sender_name: str) -> None:
        with state_lock:
            peer_key = peer_endpoints.get(sender_name)
            if peer_key:
                tcp_sender.close_connection(peer_key)
        window.sig_system_log.emit(f"Peer '{sender_name}' closed TCP chat connection")

    tcp_server = TCPServer(
        bind_ip="0.0.0.0",
        tcp_port=tcp_port,
        on_message_received=on_message_received,
        on_peer_disconnected=on_peer_disconnected,
        on_file_event=on_file_event,
    )

    udp_listener = UDPListener(
        my_name=username,
        udp_port=config.DEFAULT_UDP_PORT,
        on_peer_updated=on_peer_updated,
        on_peer_offline=on_peer_offline,
        my_tcp_port=tcp_port,
        my_ips={local_ip, "127.0.0.1"},
    )

    udp_broadcaster = UDPBroadcaster(
        name=username,
        tcp_port=tcp_port,
        status="online",
        udp_port=config.DEFAULT_UDP_PORT,
        broadcast_ip=broadcast_ip,
    )

    def _get_peer(peer_name: str) -> Optional[PeerInfo]:
        with udp_listener.lock:
            return udp_listener.peers.get(peer_name)

    def handle_send_message(target_name: str, text: str) -> bool:
        peer = _get_peer(target_name)
        if not peer:
            return False

        peer_key = f"{peer.ip}:{peer.tcp_port}"
        sock = tcp_sender.connect_to_peer(peer.ip, peer.tcp_port)
        if sock is None:
            return False

        if tcp_sender.send_chat_message(sock, username, text):
            return True

        # Neu socket trong cache da chet: dong va thu ket noi lai 1 lan
        tcp_sender.close_connection(peer_key)
        sock = tcp_sender.connect_to_peer(peer.ip, peer.tcp_port)
        if sock is None:
            return False
        return tcp_sender.send_chat_message(sock, username, text)

    def handle_send_file(target_name: str, file_path: str, transfer_id: Optional[str] = None) -> None:
        peer = _get_peer(target_name)
        if not peer:
            raise RuntimeError(f"Unable to find peer '{target_name}' online")

        def _on_sender_event(tid: str, ev: str, fn: str, sent: int, total: int, msg: str) -> None:
            if ev == "progress":
                window.sig_file_transfer_progress.emit(tid, "upload", target_name, fn, sent, total)
            else:
                window.sig_file_transfer_finished.emit(
                    tid, "upload", target_name, fn, ev == "completed", msg, file_path
                )

        worker = FileSenderThread(
            peer_ip=peer.ip,
            peer_port=peer.tcp_port,
            sender_name=username,
            file_path=file_path,
            transfer_id=transfer_id,
            event_callback=_on_sender_event,
        )
        worker.start()

    def handle_status_change(new_status: str) -> None:
        udp_broadcaster.set_status(new_status)

    def handle_select_peer(peer_name: str) -> List[str]:
        nonlocal active_peer_name
        with state_lock:
            active_peer_name = peer_name

        unread_store.get_and_clear_unread(peer_name)
        return []

    window.send_message_callback = handle_send_message
    window.send_file_callback = handle_send_file
    window.status_change_callback = handle_status_change
    window.select_peer_callback = handle_select_peer

    shutting_down = False

    def shutdown() -> None:
        nonlocal shutting_down
        if shutting_down:
            return
        shutting_down = True

        tcp_sender.close_all(username)
        udp_broadcaster.stop()
        udp_listener.stop()
        tcp_server.stop()

    return window, tcp_server, udp_listener, udp_broadcaster, shutdown


def main() -> None:
    args = parse_arguments()
    _set_windows_app_id()
    local_ip = get_local_ip()

    app = QApplication(sys.argv)
    if os.path.isfile(config.APP_ICON_PATH):
        app.setWindowIcon(QIcon(config.APP_ICON_PATH))

    interactive_mode = args.name is None or args.port is None
    pending_name: Optional[str] = args.name
    pending_port: Optional[int] = args.port
    pending_persist_history: bool = not args.no_history
    last_bind_error: Optional[str] = None

    while True:
        if interactive_mode:
            dialog = StartupDialog(
                local_ip=local_ip,
                initial_username=pending_name,
                initial_port=pending_port,
                initial_persist_history=pending_persist_history,
                error_message=last_bind_error,
            )
            if dialog.exec() != QDialog.DialogCode.Accepted or dialog.result_config is None:
                sys.exit(0)

            chosen = dialog.result_config
            username = chosen.username
            tcp_port = chosen.tcp_port
            persist_history = chosen.persist_history
        else:
            username = args.name
            tcp_port = args.port
            persist_history = not args.no_history

        window, tcp_server, udp_listener, udp_broadcaster, shutdown = _build_session(
            app=app,
            username=username,
            tcp_port=tcp_port,
            local_ip=local_ip,
            broadcast_ip=args.broadcast,
            persist_history=persist_history,
        )
        app.aboutToQuit.connect(shutdown)

        tcp_server.start()
        udp_listener.start()

        tcp_err = tcp_server.wait_ready(2.0)
        udp_err = udp_listener.wait_ready(2.0)
        if tcp_err or udp_err:
            details = "\n".join(err for err in (tcp_err, udp_err) if err)
            try:
                app.aboutToQuit.disconnect(shutdown)
            except TypeError:
                pass
            shutdown()
            window.deleteLater()

            if interactive_mode:
                app.processEvents()
                pending_name = username
                pending_port = None
                pending_persist_history = persist_history
                last_bind_error = (
                    f"Không thể khởi tạo cổng mạng vừa chọn:\n{details}\n"
                    "Hệ thống đã tự gợi ý cổng trống mới, vui lòng kiểm tra và thử lại."
                )
                continue

            QMessageBox.critical(
                None,
                "Lỗi khởi tạo cổng mạng",
                f"Không thể khởi động dịch vụ mạng:\n{details}\n\n"
                "Vui lòng đóng ứng dụng đang chiếm cổng hoặc truyền --port khác.",
            )
            app.quit()
            sys.exit(1)

        udp_broadcaster.start()
        window.show()
        sys.exit(app.exec())


if __name__ == "__main__":
    main()
