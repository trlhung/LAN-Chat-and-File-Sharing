"""
core/models.py - Định nghĩa các cấu trúc dữ liệu dùng chung trong hệ thống.
"""

from dataclasses import dataclass
import time

@dataclass
class PeerInfo:
    name: str
    ip: str
    tcp_port: int
    status: str
    last_seen: float = 0.0

    def __post_init__(self):
        if self.last_seen == 0.0:
            self.last_seen = time.time()