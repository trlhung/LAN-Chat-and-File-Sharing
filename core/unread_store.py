import threading
import time
from typing import Dict, List, Tuple


class UnreadStore:
    def __init__(self):
        """Quản lý tin nhắn chưa đọc thread-safe bằng threading.Lock."""
        self._store: Dict[str, List[Tuple[str, float]]] = {}
        self._lock = threading.Lock()

    def add_message(self, sender_name: str, message: str) -> int:
        """Thêm tin nhắn vào danh sách của sender, trả về số tin chưa đọc hiện tại."""
        with self._lock:
            msgs = self._store.setdefault(sender_name, [])
            msgs.append((message, time.time()))
            return len(msgs)

    def get_and_clear_unread(self, sender_name: str) -> List[str]:
        """Lấy toàn bộ tin chưa đọc của sender khi user bấm vào chat, sau đó xóa unread."""
        with self._lock:
            items = self._store.pop(sender_name, [])
            return [msg for msg, _ in items]

    def get_and_clear_unread_with_ts(self, sender_name: str) -> List[Tuple[str, float]]:
        """Lấy toàn bộ tin chưa đọc kèm timestamp thực tế và xóa unread."""
        with self._lock:
            return self._store.pop(sender_name, [])

    def get_unread_count(self, sender_name: str) -> int:
        """Trả về số lượng tin chưa đọc của sender."""
        with self._lock:
            return len(self._store.get(sender_name, []))