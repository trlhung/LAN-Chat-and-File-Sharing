"""
network/udp_receiver.py — [Member B] UDP Listener & Timeout Reaper 10s.
Phụ trách: Thành viên B (Receiver). File này Member B sẽ code.
"""
import socket
import threading
import time
from typing import Callable, Dict
from core.models import PeerInfo


class UDPListener(threading.Thread):
    def __init__(
        self,
        udp_port: int = 9999,
        on_peer_updated: Callable[[PeerInfo], None] = None,
        on_peer_offline: Callable[[str], None] = None,
    ):
        """Khởi tạo socket UDP bind port 9999 với cờ SO_REUSEADDR."""
        super().__init__(daemon=True)
        self.udp_port = udp_port
        self.on_peer_updated = on_peer_updated
        self.on_peer_offline = on_peer_offline
        self._running = False
        self._peers: Dict[str, PeerInfo] = {}
        self._lock = threading.Lock()

    def run(self) -> None:
        """Lắng nghe datagrams, bóc tách HELLO, cập nhật last_seen."""
        # Member B sẽ cài đặt
        pass

    def reaper_check(self) -> None:
        """Kiểm tra nếu time.time() - peer.last_seen > 10.0 thì xóa peer."""
        # Member B sẽ cài đặt
        pass

    def stop(self) -> None:
        """Dừng luồng lắng nghe và dọn socket."""
        self._running = False
