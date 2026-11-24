"""
network/tcp_receiver.py — [Member B] TCP Server Acceptor, recv_exact, stream decoder.
Phụ trách: Thành viên B (Receiver). File này Member B sẽ code.
"""
import os
import socket
import threading
from typing import Callable, Tuple


class TCPServer(threading.Thread):
    def __init__(
        self,
        bind_ip: str,
        tcp_port: int,
        on_message_received: Callable[[str, str], None],
        on_file_chunk_received: Callable[[str, int, int], None],
        on_file_completed: Callable[[str, str], None],
        on_peer_disconnected: Callable[[str], None],
    ):
        """Lắng nghe kết nối TCP đến và spawn worker thread cho từng peer."""
        super().__init__(daemon=True)
        self.bind_ip = bind_ip
        self.tcp_port = tcp_port
        self.on_message_received = on_message_received
        self.on_file_chunk_received = on_file_chunk_received
        self.on_file_completed = on_file_completed
        self.on_peer_disconnected = on_peer_disconnected
        self._running = False

    @staticmethod
    def recv_exact(sock: socket.socket, n_bytes: int) -> bytes:
        """Đọc liên tục cho tới khi nhận đủ chính xác n_bytes."""
        # Member B sẽ cài đặt
        pass

    def handle_client(self, client_sock: socket.socket, client_addr: Tuple[str, int]) -> None:
        """Đọc và bóc tách các frame: MSG, FILE_START, FILE_CHUNK, FILE_END, BYE."""
        # Member B sẽ cài đặt
        pass

    def run(self) -> None:
        """Bắt đầu lắng nghe kết nối TCP."""
        # Member B sẽ cài đặt
        pass

    def stop(self) -> None:
        """Dừng server và đóng tất cả socket kết nối."""
        self._running = False
