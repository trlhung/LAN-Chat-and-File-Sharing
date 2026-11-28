import threading
import socket
import argparse
import sys
from PyQt6.QtWidgets import QApplication, QMessageBox
from typing import Dict, List, Optional

import config
from gui.main_window import MainWindow

from core.models import PeerInfo
from core.unread_store import UnreadStore
from network.protocol import sanitize_name
from network.udp_sender import UDPBroadcaster
from network.udp_receiver import UDPListener
from network.tcp_sender import TCPSender
from network.tcp_receiver import TCPServer
from network.file_sender import FileSenderThread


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


def parse_arguments():
    parser = argparse.ArgumentParser(description="P2P LAN Chat and File Sharing")
    parser.add_argument("--name", type=str, default="User",
                        help="Tên hiển thị (username)")
    parser.add_argument("--port", type=int, default=config.DEFAULT_TCP_PORT,
                        help=f"Cổng TCP lắng nghe (mặc định {config.DEFAULT_TCP_PORT})")
    parser.add_argument("--broadcast", type=str, default=config.BROADCAST_IP,
                        help=f"Địa chỉ UDP broadcast (mặc định {config.BROADCAST_IP})")
    args = parser.parse_args()

    if not (1 <= args.port <= 65535):
        parser.error("--port must be between 1 and 65535")
    if not (args.name or "").strip():
        parser.error("--name cannot be empty or whitespace")
    args.name = sanitize_name(args.name)
    return args


def main():
    args = parse_arguments()
    local_ip = get_local_ip()
    app = QApplication(sys.argv)
    window = MainWindow(username=args.name, my_ip=local_ip, my_tcp_port=args.port)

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
        tcp_port=args.port,
        on_message_received=on_message_received,
        on_peer_disconnected=on_peer_disconnected,
        on_file_event=on_file_event,
    )

    udp_listener = UDPListener(
        my_name=args.name,
        udp_port=config.DEFAULT_UDP_PORT,
        on_peer_updated=on_peer_updated,
        on_peer_offline=on_peer_offline,
        my_tcp_port=args.port,
        my_ips={local_ip, "127.0.0.1"},
    )

    udp_broadcaster = UDPBroadcaster(
        name=args.name,
        tcp_port=args.port,
        status="online",
        udp_port=config.DEFAULT_UDP_PORT,
        broadcast_ip=args.broadcast,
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

        if tcp_sender.send_chat_message(sock, args.name, text):
            return True

        # Neu socket trong cache da chet: dong va thu ket noi lai 1 lan
        tcp_sender.close_connection(peer_key)
        sock = tcp_sender.connect_to_peer(peer.ip, peer.tcp_port)
        if sock is None:
            return False
        return tcp_sender.send_chat_message(sock, args.name, text)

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
            sender_name=args.name,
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

    tcp_server.start()
    udp_listener.start()

    shutting_down = False

    def shutdown() -> None:
        nonlocal shutting_down
        if shutting_down:
            return
        shutting_down = True

        tcp_sender.close_all(args.name)

        udp_broadcaster.stop()
        udp_listener.stop()
        tcp_server.stop()

    app.aboutToQuit.connect(shutdown)

    tcp_err = tcp_server.wait_ready(2.0)
    udp_err = udp_listener.wait_ready(2.0)
    if tcp_err or udp_err:
        details = "\n".join(err for err in (tcp_err, udp_err) if err)
        shutdown()
        QMessageBox.critical(
            None,
            "Lỗi khởi tạo cổng mạng",
            f"Không thể khởi động dịch vụ mạng:\n{details}\n\n"
            "Vui lòng đóng ứng dụng đang chiếm cổng hoặc truyền --port khác.",
        )
        window.deleteLater()
        app.quit()
        sys.exit(1)

    udp_broadcaster.start()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()