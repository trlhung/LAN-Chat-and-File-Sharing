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
from typing import List
import config
from network.protocol import pack_hello, sanitize_name


def _detect_subnet_broadcast() -> str:
    """Tìm địa chỉ broadcast /24 của card LAN thực để tránh đi nhầm card ảo trên Windows."""
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        probe.connect(("8.8.8.8", 80))
        ip = probe.getsockname()[0]
        if ip and not ip.startswith("127."):
            parts = ip.split(".")
            if len(parts) == 4:
                return f"{parts[0]}.{parts[1]}.{parts[2]}.255"
    except OSError:
        pass
    finally:
        try:
            probe.close()
        except OSError:
            pass
    return ""


class UDPBroadcaster(threading.Thread):

    def __init__(
        self,
        name: str,
        tcp_port: int,
        status: str = "online",
        udp_port: int = config.DEFAULT_UDP_PORT,
        broadcast_ip: str = config.BROADCAST_IP,
    ):
        """Khởi tạo luồng phát broadcast định kỳ 3 giây."""
        super().__init__(daemon=True)
        self.display_name = sanitize_name(name)
        self.tcp_port = tcp_port
        self.status = status
        self.udp_port = udp_port
        self.broadcast_ip = broadcast_ip
        self._running = False
        self._stop_event = threading.Event()
        self._sock = None
        self._sock_lock = threading.Lock()

    def _compute_broadcast_targets(self) -> List[str]:
        if self.broadcast_ip != "255.255.255.255":
            return [self.broadcast_ip]
        targets = ["255.255.255.255"]
        subnet_bcast = _detect_subnet_broadcast()
        if subnet_bcast and subnet_bcast not in targets:
            targets.append(subnet_bcast)
        return targets

    def set_status(self, new_status: str) -> None:
        """Cập nhật trạng thái (online/away) và phát broadcast ngay lập tức."""
        self.status = new_status
        self.send_broadcast_once()

    def send_broadcast_once(self) -> None:
        """Đóng gói 'HELLO|name|tcp_port|status' và gửi tới địa chỉ broadcast."""
        data = pack_hello(self.display_name, self.tcp_port, self.status)
        targets = self._compute_broadcast_targets()
        with self._sock_lock:
            sock = self._sock
            if sock is None or not self._running:
                return
            for target_ip in targets:
                try:
                    sock.sendto(data, (target_ip, self.udp_port))
                except OSError as e:
                    print(f"[UDPBroadcaster] Lỗi gửi broadcast tới {target_ip}: {e}")

    def run(self) -> None:
        """Vòng lặp chính: gửi heartbeat mỗi 3 giây."""
        if self._stop_event.is_set():
            return
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            with self._sock_lock:
                if self._stop_event.is_set():
                    sock.close()
                    return
                self._sock = sock
                self._running = True

            while self._running and not self._stop_event.is_set():
                self.send_broadcast_once()
                self._stop_event.wait(config.BROADCAST_INTERVAL)
        except OSError as e:
            print(f"[UDPBroadcaster] Lỗi khởi tạo socket: {e}")
        finally:
            self.stop()

    def stop(self) -> None:
        """Dừng luồng phát broadcast an toàn."""
        self._running = False
        self._stop_event.set()
        with self._sock_lock:
            sock = self._sock
            self._sock = None
        if sock is not None:
            try:
                sock.close()
            except OSError:
                pass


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
