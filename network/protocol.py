"""
network/protocol.py - Định dạng các bản tin và hàm bóc tách dữ liệu giao thức.
"""

from typing import Optional, Tuple
from core.models import PeerInfo
import time

# Message prefixes
TYPE_HELLO = "HELLO"
TYPE_MSG = "MSG"
TYPE_BYE = "BYE"
TYPE_FILE_START = "FILE_START"
TYPE_FILE_CHUNK = "FILE_CHUNK"
TYPE_FILE_END = "FILE_END"

DELIMITER = "|"
NEWLINE = "\n"

def parse_hello_packet(raw_text: str, sender_ip: str) -> Optional[PeerInfo]:
    """
    Bóc tách gói tin UDP broadcast: 'HELLO|name|tcp_port|status'
    Trả về đối tượng PeerInfo nếu hợp lệ, None nếu dữ liệu sai format.
    """
    try:
        parts = raw_text.strip().split(DELIMITER)
        if len(parts) == 4 and parts[0] == TYPE_HELLO:
            name = parts[1]
            tcp_port = int(parts[2])
            status = parts[3]

            return PeerInfo(
                name=name,
                ip=sender_ip,
                tcp_port=tcp_port,
                status=status,
                last_seen=time.time(),
            )
    except Exception:
        pass

    return None