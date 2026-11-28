"""
network/file_sender.py — [Member A] Luồng đọc & gửi chunk file + tiến độ.
══════════════════════════════════════════════════════════
Phụ trách: Thành viên A — Sender

Nhiệm vụ:
1. Kế thừa threading.Thread để gửi file ngầm, KHÔNG block giao diện và luồng chat.
2. Mở một kết nối TCP riêng tới (peer_ip, peer_port) cho mỗi lần gửi file,
   tránh dùng chung socket chat trong TCPSender.
3. Đọc file theo chunk 64KB (config.CHUNK_SIZE).
4. Gửi lần lượt các frame qua TCP socket:
    FILE_START|sender_name|filename|filesize\n
    FILE_CHUNK|length\n<binary_bytes>   (lặp lại cho đến hết file)
    FILE_END|filename\n
5. Gọi progress_callback() sau mỗi chunk để cập nhật thanh % trên GUI.
6. Gọi finished_callback() khi hoàn tất hoặc gặp lỗi và tự đóng socket.
══════════════════════════════════════════════════════════
"""
import os
import socket
import threading
import uuid
from typing import Callable, Optional
import config
from network.protocol import pack_file_start, pack_file_chunk, pack_file_end


class FileSenderThread(threading.Thread):

    def __init__(
        self,
        peer_ip: str,
        peer_port: int,
        sender_name: str,
        file_path: str,
        progress_callback: Optional[Callable[[str, int, int], None]] = None,
        finished_callback: Optional[Callable[[str, bool, str], None]] = None,
        transfer_id: Optional[str] = None,
        event_callback: Optional[Callable[[str, str, str, int, int, str], None]] = None,
    ):
        """
        Luồng mở kết nối TCP riêng, đọc file theo chunk (64KB), gửi FILE_START/CHUNK/END.
        Lưu ý (INFO-01): progress_callback, finished_callback và event_callback được gọi từ
        worker thread nên phải thread-safe (ví dụ chỉ emit PyQt signal).
        """
        super().__init__(daemon=True)
        self.peer_ip = peer_ip
        self.peer_port = peer_port
        self.sender_name = sender_name
        self.file_path = file_path
        self.progress_callback = progress_callback
        self.finished_callback = finished_callback
        self.transfer_id = transfer_id or f"ul-{uuid.uuid4().hex[:10]}"
        self.event_callback = event_callback
        self.chunk_size = config.CHUNK_SIZE

    def run(self) -> None:
        """Thực thi gửi file ngầm trên socket TCP riêng, không chặn giao diện và luồng chat."""
        filename = os.path.basename(self.file_path)
        sock: Optional[socket.socket] = None

        try:
            if not os.path.isfile(self.file_path):
                raise FileNotFoundError(f"Không tìm thấy file: {self.file_path}")

            filesize = os.path.getsize(self.file_path)

            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(config.TCP_SOCK_TIMEOUT)
            sock.connect((self.peer_ip, self.peer_port))
            sock.settimeout(max(config.TCP_SEND_TIMEOUT, 15.0))

            # 1. Gửi frame báo bắt đầu file
            sock.sendall(pack_file_start(self.sender_name, filename, filesize))

            # 2. Đọc file theo từng chunk 64KB ở chế độ nhị phân và gửi dần
            sent_bytes = 0
            if filesize == 0:
                if self.progress_callback:
                    self.progress_callback(filename, 0, 0)
                if self.event_callback:
                    self.event_callback(self.transfer_id, "progress", filename, 0, 0, "")
            else:
                with open(self.file_path, "rb") as f:
                    while sent_bytes < filesize:
                        chunk = f.read(self.chunk_size)
                        if not chunk:
                            break
                        sock.sendall(pack_file_chunk(chunk))
                        sent_bytes += len(chunk)
                        if self.progress_callback:
                            self.progress_callback(filename, sent_bytes, filesize)
                        if self.event_callback:
                            self.event_callback(
                                self.transfer_id, "progress", filename, sent_bytes, filesize, ""
                            )

            # 3. Gửi frame báo kết thúc file
            sock.sendall(pack_file_end(filename))

            if self.finished_callback:
                self.finished_callback(filename, True, "Gửi file thành công")
            if self.event_callback:
                self.event_callback(
                    self.transfer_id, "completed", filename, sent_bytes, filesize, "Gửi file thành công"
                )

        except Exception as e:
            if self.finished_callback:
                self.finished_callback(filename, False, str(e))
            if self.event_callback:
                self.event_callback(self.transfer_id, "failed", filename, 0, 0, str(e))
        finally:
            if sock is not None:
                try:
                    sock.close()
                except OSError:
                    pass
