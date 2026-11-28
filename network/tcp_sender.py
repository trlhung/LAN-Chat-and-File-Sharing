"""
network/tcp_sender.py — [Member A] TCP Client Connector, send MSG/BYE.
══════════════════════════════════════════════════════════
Phụ trách: BẠN (Thành viên A — Sender)

Nhiệm vụ:
  1. Quản lý cache các kết nối TCP đi (Outbound connections).
  2. connect_to_peer(): mở TCP socket tới peer nếu chưa có.
  3. send_chat_message(): đóng gói frame 'MSG|sender|length\n<payload>'
     rồi gửi qua socket.sendall(). Trả True/False.
  4. send_bye(): gửi frame 'BYE|sender\n' trước khi đóng.
  5. close_connection(): đóng socket an toàn, xóa khỏi cache.

Thư viện được phép dùng:
  import socket
  import threading
══════════════════════════════════════════════════════════
"""
import socket
import threading
from typing import Dict, Optional
from network.protocol import pack_msg, pack_bye
from config import TCP_SEND_TIMEOUT, TCP_SOCK_TIMEOUT

class TCPSender:

    def __init__(self):
        """Quản lý các kết nối gửi đi (Outbound TCP connections)."""
        self._connections: Dict[str, socket.socket] = {}  # cache: "ip:port" -> socket
        self._lock = threading.Lock()                     # bảo vệ cache an toàn đa luồng

    def _remove_socket(self, target_sock: socket.socket) -> None:
        """Xóa một socket đã hỏng khỏi cache và đóng an toàn"""
        with self._lock:
            keys_to_remove = [
                key for key, s in self._connections.items() if s is target_sock
            ]
            for key in keys_to_remove:
                del self._connections[key]

        try:
            target_sock.close()
        except OSError:
            pass

    def connect_to_peer(self, ip: str, port: int) -> Optional[socket.socket]:
        """Mở kết nối TCP tới peer nếu chưa có trong cache. Trả về socket object."""
        peer_key = f"{ip}:{port}"

        with self._lock:
            existing = self._connections.get(peer_key)
            if existing is not None:
                return existing

        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            sock.settimeout(TCP_SOCK_TIMEOUT)       # tránh treo mãi nếu peer không phản hồi
            sock.connect((ip, port))
            sock.settimeout(TCP_SEND_TIMEOUT)       # tránh treo vô hạn khi half-open TCP lúc sendall
        except (ConnectionRefusedError, TimeoutError, OSError) as e:
            print(f"[TCPSender] Không thể kết nối tới {peer_key}: {e}")
            try:
                sock.close()
            except OSError:
                pass
            return None

        with self._lock:
            # Kiểm tra lại phòng trường hợp luồng khác vừa kết nối tới cùng peer
            if peer_key in self._connections:
                try:
                    sock.close()
                except OSError:
                    pass
                return self._connections[peer_key]

            self._connections[peer_key] = sock
            return sock
    def send_chat_message(self, sock: socket.socket, sender_name: str, text: str) -> bool:
        """
        Đóng gói framing: 'MSG|sender_name|length\n<text_utf8>'
        Gửi qua socket. Trả về True nếu thành công, False nếu mất kết nối.
        """
        if sock is None:
            return False

        try:
            data = pack_msg(sender_name, text)
            sock.sendall(data)
            return True
        except (BrokenPipeError, ConnectionResetError, TimeoutError, socket.timeout, OSError) as e:
            print(f"[TCPSender] Lỗi gửi tin nhắn: {e}")
            self._remove_socket(sock)
            return False


    def send_bye(self, sock: socket.socket, sender_name: str) -> None:
        """Gửi frame 'BYE|sender_name\n' trước khi ngắt kết nối."""
        if sock is None:
            return

        try:
            data = pack_bye(sender_name)
            sock.sendall(data)
        except OSError as e:
            print(f"[TCPSender] Lỗi gửi BYE: {e}")

    def close_connection(self, peer_key: str) -> None:
        """Đóng socket an toàn và dọn dẹp khỏi cache."""
        with self._lock:
            sock = self._connections.pop(peer_key, None)

        if sock is not None:
            try:
                sock.close()
            except OSError:
                pass

    def close_all(self, sender_name: Optional[str] = None) -> None:
        """Gửi BYE (nếu có sender_name) và đóng toàn bộ kết nối TCP outbound"""
        with self._lock:
            sockets = list(self._connections.values())
            self._connections.clear()

        for sock in sockets:
            if sender_name:
                self.send_bye(sock, sender_name)
            try:
                sock.close()
            except OSError:
                pass
