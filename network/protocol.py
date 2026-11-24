"""
network/protocol.py — [Cả 2 Thành viên] Hằng số Header, hàm pack/unpack tiện ích.
Định nghĩa giao thức tầng ứng dụng cho UDP & TCP.

Định dạng frame:
  UDP Discovery : HELLO|<name>|<tcp_port>|<status>
  TCP Chat      : MSG|<sender_name>|<length>\n<payload_utf8>
  TCP Bye       : BYE|<sender_name>\n
  TCP File Start: FILE_START|<filename>|<filesize>\n
  TCP File Chunk: FILE_CHUNK|<length>\n<binary_data>
  TCP File End  : FILE_END|<filename>\n
"""

# ── Hằng số Header ──
CMD_HELLO      = "HELLO"
CMD_MSG        = "MSG"
CMD_BYE        = "BYE"
CMD_FILE_START = "FILE_START"
CMD_FILE_CHUNK = "FILE_CHUNK"
CMD_FILE_END   = "FILE_END"


# ═══════════════════════════════════════════════════════
#  Hàm PACK (đóng gói) — Dùng bởi Sender (Member A)
# ═══════════════════════════════════════════════════════

def pack_hello(name: str, tcp_port: int, status: str) -> bytes:
    """Đóng gói bản tin UDP heartbeat."""
    return f"{CMD_HELLO}|{name}|{tcp_port}|{status}".encode("utf-8")


def pack_chat_message(sender_name: str, text: str) -> bytes:
    """Đóng gói tin nhắn chat dạng Length-prefixed."""
    payload = text.encode("utf-8")
    header = f"{CMD_MSG}|{sender_name}|{len(payload)}\n"
    return header.encode("utf-8") + payload


def pack_bye(sender_name: str) -> bytes:
    """Đóng gói bản tin ngắt kết nối."""
    return f"{CMD_BYE}|{sender_name}\n".encode("utf-8")


def pack_file_start(filename: str, filesize: int) -> bytes:
    """Đóng gói thông báo bắt đầu gửi file."""
    return f"{CMD_FILE_START}|{filename}|{filesize}\n".encode("utf-8")


def pack_file_chunk(data: bytes) -> bytes:
    """Đóng gói một chunk file nhị phân."""
    header = f"{CMD_FILE_CHUNK}|{len(data)}\n"
    return header.encode("utf-8") + data


def pack_file_end(filename: str) -> bytes:
    """Đóng gói thông báo kết thúc gửi file."""
    return f"{CMD_FILE_END}|{filename}\n".encode("utf-8")
