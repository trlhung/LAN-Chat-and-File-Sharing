"""
config.py — Cấu hình chung cho toàn bộ dự án.
Cổng mặc định (UDP 9999, TCP 5000), CHUNK_SIZE=64KB, TIMEOUT=10s.
"""

# ── Peer Discovery (UDP) ──
UDP_PORT = 9999                  # Cổng UDP broadcast
BROADCAST_INTERVAL = 3.0        # Chu kỳ phát heartbeat (giây)
PEER_TIMEOUT = 10.0             # Timeout xóa peer offline (giây)

# ── TCP Chat & File Transfer ──
DEFAULT_TCP_PORT = 5000          # Cổng TCP mặc định
CHUNK_SIZE = 64 * 1024           # 64 KB mỗi chunk file

# ── Thư mục lưu file nhận ──
DOWNLOADS_DIR = "downloads"
