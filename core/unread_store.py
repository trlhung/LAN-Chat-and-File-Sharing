"""
core/unread_store.py — [Member B] Bộ lưu trữ tin nhắn chưa đọc thread-safe.
Phụ trách: Thành viên B (Receiver).
"""
import threading
from collections import defaultdict
from typing import List, Dict


class UnreadStore:
    """Quản lý tin nhắn chưa đọc thread-safe bằng threading.Lock."""

    def __init__(self):
        self._lock = threading.Lock()
        self._store: Dict[str, List[str]] = defaultdict(list)

    def add_message(self, sender_name: str, message: str) -> int:
        """Thêm tin nhắn vào danh sách của sender, trả về số tin chưa đọc hiện tại."""
        with self._lock:
            self._store[sender_name].append(message)
            return len(self._store[sender_name])

    def get_and_clear_unread(self, sender_name: str) -> List[str]:
        """Lấy toàn bộ tin chưa đọc của sender khi user bấm vào chat, sau đó xóa."""
        with self._lock:
            messages = list(self._store.get(sender_name, []))
            self._store[sender_name].clear()
            return messages

    def get_unread_count(self, sender_name: str) -> int:
        """Trả về số lượng tin chưa đọc của sender."""
        with self._lock:
            return len(self._store.get(sender_name, []))
