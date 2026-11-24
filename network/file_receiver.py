"""
network/file_receiver.py — [Member B] Luồng nhận & ghi file vào downloads/ + dọn file hỏng.
Phụ trách: Thành viên B (Receiver). File này Member B sẽ code.
"""
import os


class FileReceiver:
    """Ghi dữ liệu file nhận được vào downloads/ và dọn dẹp nếu bị lỗi."""

    def __init__(self, download_dir: str = "downloads"):
        self.download_dir = download_dir
        os.makedirs(self.download_dir, exist_ok=True)
        # Member B sẽ cài đặt chi tiết

    def start_file(self, filename: str) -> str:
        """Tạo file mới trong downloads/ để chuẩn bị ghi."""
        # Member B sẽ cài đặt
        pass

    def write_chunk(self, data: bytes) -> None:
        """Ghi khối dữ liệu vào file đang mở."""
        # Member B sẽ cài đặt
        pass

    def finish_file(self) -> None:
        """Đóng file sau khi nhận thành công."""
        # Member B sẽ cài đặt
        pass

    def cleanup_partial(self) -> None:
        """Tự động xóa file dở dang nếu mất kết nối giữa chừng."""
        # Member B sẽ cài đặt
        pass
