"""
core/models.py — Cấu trúc dữ liệu dùng chung: PeerInfo.
Dùng chung cho cả Member A (Sender) và Member B (Receiver).
"""
from dataclasses import dataclass, field
import time


@dataclass
class PeerInfo:
    """Thông tin một peer trên mạng LAN."""
    name: str                                # Tên hiển thị
    ip: str                                  # Địa chỉ IP
    tcp_port: int                            # Cổng TCP lắng nghe
    status: str = "online"                   # "online" hoặc "away"
    last_seen: float = field(default_factory=time.time)   # timestamp lần cuối nhận HELLO
