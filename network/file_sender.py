"""
network/file_sender.py — [Member A] Luồng đọc & gửi chunk file + tiến độ.
══════════════════════════════════════════════════════════
Phụ trách: BẠN (Thành viên A — Sender)

Nhiệm vụ:
1. Kế thừa threading.Thread để gửi file ngầm, KHÔNG block giao diện.
2. Đọc file theo chunk 64KB (config.CHUNK_SIZE).
3. Gửi lần lượt các frame qua TCP socket:
    FILE_START|filename|filesize\n
    FILE_CHUNK|length\n<binary_bytes>   (lặp lại cho đến hết file)
    FILE_END|filename\n
4. Gọi progress_callback() sau mỗi chunk để cập nhật thanh % trên GUI.
5. Gọi finished_callback() khi hoàn tất hoặc gặp lỗi.

Thư viện được phép dùng:
import os
import socket
import threading
from typing import Callable
══════════════════════════════════════════════════════════
"""
import os
import socket
import threading
from typing import Callable
from config import CHUNK_SIZE
from network.protocol import pack_file_start, pack_file_chunk, pack_file_end


class FileSenderThread(threading.Thread):

    def __init__(
        self,
        sock: socket.socket,
        file_path: str,
        progress_callback: Callable[[str, int, int], None],   # (filename, sent_bytes, total_bytes)
        finished_callback: Callable[[str, bool, str], None],  # (filename, is_success, message)
    ):
        """Luồng đọc file theo chunk (64KB), đóng gói FILE_START, FILE_CHUNK, FILE_END và gửi."""
        super().__init__(daemon=True)
        self.sock = sock
        self.file_path = file_path
        self.progress_callback = progress_callback
        self.finished_callback = finished_callback
        self.chunk_size = CHUNK_SIZE

    def run(self) -> None:
        """Thực thi gửi file ngầm, không chặn giao diện và luồng chat."""
        filename = os.path.basename(self.file_path)

        try:
            if self.sock is None:
                raise ConnectionError("Chưa có kết nối TCP tới peer.")

            if not os.path.isfile(self.file_path):
                raise FileNotFoundError(f"Không tìm thấy file: {self.file_path}")

            filesize = os.path.getsize(self.file_path)

            # 1. Gửi frame báo bắt đầu file
            self.sock.sendall(pack_file_start(filename, filesize))

            # 2. Đọc file theo từng chunk 64KB ở chế độ nhị phân và gửi dần
            sent_bytes = 0
            with open(self.file_path, "rb") as f:
                while sent_bytes < filesize:
                    chunk = f.read(self.chunk_size)
                    if not chunk:
                        break
                    self.sock.sendall(pack_file_chunk(chunk))
                    sent_bytes += len(chunk)
                    if self.progress_callback:
                        self.progress_callback(filename, sent_bytes, filesize)

            # 3. Gửi frame báo kết thúc file
            self.sock.sendall(pack_file_end(filename))

            if self.finished_callback:
                self.finished_callback(filename, True, "Gửi file thành công")

        except Exception as e:
            if self.finished_callback:
                self.finished_callback(filename, False, str(e))