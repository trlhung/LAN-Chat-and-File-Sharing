"""
network/udp_sender.py — [Member A] UDP Broadcaster chu kỳ 3s.
══════════════════════════════════════════════════════════
Phụ trách: BẠN (Thành viên A — Sender)

Nhiệm vụ:
  1. Tạo socket UDP với cờ SO_BROADCAST.
  2. Mỗi 3 giây, gửi bản tin 'HELLO|name|tcp_port|status'
     tới địa chỉ broadcast 255.255.255.255 trên cổng UDP 9999.
  3. Hàm set_status(): đổi trạng thái online/away và phát ngay.
  4. Hàm stop(): dừng luồng an toàn khi tắt app.

Thư viện được phép dùng:
  import socket
  import threading
  import time
══════════════════════════════════════════════════════════
"""
import socket
import threading
import time


class UDPBroadcaster(threading.Thread):

    def __init__(self, name: str, tcp_port: int, status: str = "online", udp_port: int = 9999):
        """Khởi tạo luồng phát broadcast định kỳ 3 giây."""
        super().__init__(daemon=True)
        self.name = name
        self.tcp_port = tcp_port
        self.status = status
        self.udp_port = udp_port
        self._running = False
        self._sock = None
        pass

    def set_status(self, new_status: str) -> None:
        """Cập nhật trạng thái (online/away) và phát broadcast ngay lập tức."""
        self.status = new_status
        self.send_broadcast_once()
        pass

    def send_broadcast_once(self) -> None:
        """Đóng gói 'HELLO|name|tcp_port|status' và gửi tới 255.255.255.255."""
        sock = self._sock
        if sock is None:
            return

        message = f"HELLO|{self.name}|{self.tcp_port}|{self.status}"
        try:
            sock.sendto(message.encode("utf-8"), ("<broadcast>", self.udp_port))
        except OSError as e:
            print(f"[UDPBroadcaster] Lỗi gửi broadcast: {e}")

    def run(self) -> None:
        """Vòng lặp chính: gửi heartbeat mỗi 3 giây."""
        self._running = True
        try:
            self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)

            while self._running:
                self.send_broadcast_once()
                time.sleep(3.0)
        except OSError as e:
            print(f"[UDPBroadcaster] Lỗi khởi tạo socket: {e}")
        finally:
            self.stop()

    def stop(self) -> None:
        """Dừng luồng phát broadcast an toàn."""
        self._running = False
        if self._sock is not None:
            try:
                self._sock.close()
            except OSError:
                pass
            self._sock = None


# ── Test chạy độc lập ──
if __name__ == "__main__":
    broadcaster = UDPBroadcaster(name="Alice", tcp_port=5001)
    broadcaster.start()
    try:
        print("Đang phát UDP broadcast... Nhấn Ctrl+C để dừng.")
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        broadcaster.stop()
        print("Đã dừng.")
