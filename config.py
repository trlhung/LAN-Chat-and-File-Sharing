"""
config.py - Cấu hình hằng số toàn cục cho hệ thống LAN Chat & File Sharing.
Tuân thủ đặc tả kỹ thuật từ Assignment Brief và Kế hoạch triển khai.
"""

import os
import sys
import tempfile

# ==========================================
# 1. CẤU HÌNH MẠNG (PORTS & IPS)
# ==========================================
# Cổng cố định để gửi và lắng nghe UDP Heartbeat (Peer Discovery)
DEFAULT_UDP_PORT: int = 9999

# Cổng TCP mặc định để lắng nghe kết nối chat và nhận file
DEFAULT_TCP_PORT: int = 5000

# Dải cổng TCP quét nhanh trên hộp thoại khởi chạy (Startup Dialog)
PORT_SCAN_START: int = 5000
PORT_SCAN_END: int = 5020

# Địa chỉ IP Broadcast (gửi tới toàn bộ máy trong mạng LAN)
BROADCAST_IP: str = "255.255.255.255"

# Bộ đệm đọc socket cơ bản (bytes)
BUFFER_SIZE: int = 4096

# Bảng mã chuẩn cho text
ENCODING: str = "utf-8"


# ==========================================
# 2. CẤU HÌNH THỜI GIAN (TIMERS & TIMEOUTS)
# ==========================================
# Chu kỳ Member A phát gói tin HELLO (giây)
BROADCAST_INTERVAL: float = 3.0

# Ngưỡng thời gian Member B quét dọn peer offline (giây)
# Quá 10s không nhận được heartbeat -> coi như peer đã offline
PEER_TIMEOUT: float = 10.0

# Chu kỳ dọn peer offline
REAPER_INTERVAL: float = 1.0

# Thread Timeout
THREAD_TIMEOUT: float = 2.0

# TCP socket timeout khi connect
TCP_SOCK_TIMEOUT: float = 2.0

# TCP socket timeout khi gửi dữ liệu (tránh treo vô hạn khi half-open TCP)
TCP_SEND_TIMEOUT: float = 5.0


# ==========================================
# 3. GIỚI HẠN AN TOÀN GIAO THỨC & TIN NHẮN
# ==========================================
MAX_MSG_BYTES: int = 64 * 1024           # 64 KB cho 1 tin nhắn văn bản (khớp MAX_MESSAGE_CHARS = 10000)
MAX_CHUNK_BYTES: int = 1 * 1024 * 1024    # 1 MB cho 1 frame FILE_CHUNK
MAX_MESSAGE_CHARS: int = 10000            # Giới hạn ký tự ô nhập tin nhắn


# ==========================================
# 4. CẤU HÌNH TRUYỀN FILE, TÀI NGUYÊN & LỊCH SỬ
# ==========================================
# Kích thước mỗi khối chia nhỏ file khi gửi (64 KB)
CHUNK_SIZE: int = 64 * 1024


def get_app_base_dir() -> str:
    """Thư mục chứa file thực thi (.exe khi đóng gói PyInstaller) hoặc thư mục gốc project."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def get_resource_path(relative_path: str) -> str:
    """Đường dẫn tới tài nguyên đóng gói kèm ứng dụng (hỗ trợ cả chạy .py, --onedir và --onefile)."""
    if getattr(sys, "frozen", False):
        bundle_dir = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(sys.executable)))
        candidate = os.path.join(bundle_dir, relative_path)
        if os.path.exists(candidate):
            return candidate
        return os.path.join(os.path.dirname(os.path.abspath(sys.executable)), relative_path)
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), relative_path)


def resolve_download_dir(preferred_base_dir: str | None = None) -> str:
    """
    Ưu tiên thư mục `downloads/` cạnh file .exe (hoặc gốc project).
    Tự động fallback sang `~/Downloads/LANChat` nếu thư mục ưu tiên không có quyền ghi.
    """
    base_dir = preferred_base_dir or get_app_base_dir()
    primary_dir = os.path.join(base_dir, "downloads")
    try:
        os.makedirs(primary_dir, exist_ok=True)
        fd, probe_path = tempfile.mkstemp(prefix=".write_test_", dir=primary_dir)
        os.close(fd)
        os.remove(probe_path)
        return primary_dir
    except OSError:
        fallback_dir = os.path.join(os.path.expanduser("~"), "Downloads", "LANChat")
        os.makedirs(fallback_dir, exist_ok=True)
        return fallback_dir


# Đường dẫn icon ứng dụng
APP_ICON_PATH: str = get_resource_path(os.path.join("assets", "app_icon.ico"))

# Thư mục mặc định lưu các file nhận được
DOWNLOAD_DIR: str = resolve_download_dir()

# Thư mục lưu lịch sử trò chuyện cục bộ theo tài khoản (ngoài workspace repo)
HISTORY_DIR: str = os.path.join(os.path.expanduser("~"), ".lan_chat_history")