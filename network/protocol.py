"""
network/protocol.py - Định dạng các bản tin và hàm bóc tách dữ liệu giao thức.
"""

from typing import Optional, Any, Dict
from core.models import PeerInfo
import time
import os
import config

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
            name = parts[1].strip()
            tcp_port = int(parts[2])
            status = parts[3].strip().lower()

            if not name or status not in ("online", "away") or not (1 <= tcp_port <= 65535):
                return None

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

# ============
# Đóng gói TCP
# ============

def _sanitize_field(value: str) -> str:
    """Tránh ký tự '|' hoặc xuống dòng lọt vào trường header làm vỡ format."""
    return value.replace(DELIMITER, "_").replace("\r", "").replace("\n", "")


def sanitize_name(value: str, default: str = "User") -> str:
    """Chuẩn hóa tên hiển thị đồng bộ giữa UDPBroadcaster, UDPListener và app.py."""
    cleaned = _sanitize_field(value or "").strip()
    return cleaned if cleaned else default

def pack_msg(sender_name: str, text: str) -> bytes:
    """Đóng gói: MSG|sender_name|byte_length\\n<payload_utf8>"""
    safe_sender = _sanitize_field(sender_name)
    payload = text.encode(config.ENCODING)
    header = f"{TYPE_MSG}{DELIMITER}{safe_sender}{DELIMITER}{len(payload)}{NEWLINE}"
    return header.encode(config.ENCODING) + payload


def pack_bye(sender_name: str) -> bytes:
    """Đóng gói: BYE|sender_name\\n"""
    safe_sender = _sanitize_field(sender_name)
    header = f"{TYPE_BYE}{DELIMITER}{safe_sender}{NEWLINE}"
    return header.encode(config.ENCODING)

def pack_file_start(sender_name: str, file_name: str, file_size: int) -> bytes:
    """Đóng gói: FILE_START|sender_name|filename|file_size\\n"""
    safe_sender = _sanitize_field(sender_name)
    safe_name = _sanitize_field(os.path.basename(file_name))
    header = f"{TYPE_FILE_START}{DELIMITER}{safe_sender}{DELIMITER}{safe_name}{DELIMITER}{file_size}{NEWLINE}"
    return header.encode(config.ENCODING)

def pack_file_chunk(chunk_bytes: bytes) -> bytes:
    """Đóng gói: FILE_CHUNK|chunk_length\\n<raw_bytes>"""
    header = f"{TYPE_FILE_CHUNK}{DELIMITER}{len(chunk_bytes)}{NEWLINE}"
    return header.encode(config.ENCODING) + chunk_bytes

def pack_file_end(filename: str) -> bytes:
    """Đóng gói: FILE_END|filename\\n"""
    safe_name = _sanitize_field(os.path.basename(filename))
    header = f"{TYPE_FILE_END}{DELIMITER}{safe_name}{NEWLINE}"
    return header.encode(config.ENCODING)

# ==========
# Tách TCP
# ==========

def parse_tcp_header(header_line: str) -> Optional[Dict[str, Any]]:
    """
    Bóc tách 1 dòng header TCP (đã đọc đến '\\n').
    Trả về dict chứa thông tin header nếu hợp lệ, hoặc None nếu sai format.
    """
    try:
        cleaned = header_line.rstrip("\r\n")
        if not cleaned:
            return None
        
        parts = cleaned.split(DELIMITER)

        msg_type = parts[0]

        if msg_type == TYPE_MSG and len(parts) == 3:
            sender = parts[1].strip()
            length = int(parts[2])
            if not sender or length < 0:
                return None
            return {"type": TYPE_MSG, "sender": sender, "length": length}

        if msg_type == TYPE_BYE and len(parts) == 2:
            sender = parts[1].strip()
            if not sender:
                return None
            return {"type": TYPE_BYE, "sender": sender}

        if msg_type == TYPE_FILE_START and len(parts) == 4:
            sender = parts[1].strip()
            file_name = parts[2].strip()
            file_size = int(parts[3])
            if not sender or not file_name or file_size < 0:
                return None
            return {
                "type": TYPE_FILE_START,
                "sender": sender,
                "filename": file_name,
                "file_size": file_size,
            }

        if msg_type == TYPE_FILE_CHUNK and len(parts) == 2:
            length = int(parts[1])
            if length < 0:
                return None
            return {"type": TYPE_FILE_CHUNK, "length": length}

        if msg_type == TYPE_FILE_END and len(parts) == 2:
            filename = parts[1].strip()
            if not filename:
                return None
            return {"type": TYPE_FILE_END, "filename": filename}

    except ValueError:
        return None

    return None

def pack_hello(name: str, tcp_port: int, status: str) -> bytes:
    """Đóng gói bản tin UDP heartbeat."""
    safe_name = _sanitize_field(name)
    safe_status = _sanitize_field(status)
    return f"{TYPE_HELLO}{DELIMITER}{safe_name}{DELIMITER}{tcp_port}{DELIMITER}{safe_status}".encode(config.ENCODING)