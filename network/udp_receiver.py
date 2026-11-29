import socket
import threading
import time
import config
from typing import Callable, Dict, Optional, Set, Tuple
from core.models import PeerInfo
from network.protocol import parse_hello_packet, sanitize_name


class UDPListener(threading.Thread):
    def __init__(
        self,
        my_name: str,
        udp_port: int = 9999,
        on_peer_updated: Callable[[PeerInfo], None] = None,
        on_peer_offline: Callable[[str], None] = None,  # Nhận vào peer_name
        my_tcp_port: Optional[int] = None,
        my_ips: Optional[Set[str]] = None,
        on_bind_error: Optional[Callable[[str], None]] = None,
    ):
        """Khởi tạo socket UDP bind port 9999 với cờ SO_REUSEADDR."""
        super().__init__(daemon=True)
        self.my_name = sanitize_name(my_name)
        self.udp_port = udp_port
        self.on_peer_updated = on_peer_updated
        self.on_peer_offline = on_peer_offline
        self.my_tcp_port = my_tcp_port
        self.my_ips = set(my_ips) if my_ips else None
        self.on_bind_error = on_bind_error

        self.peers: Dict[str, PeerInfo] = {}    # {"Name": PeerInfo()}
        self._endpoint_to_key: Dict[Tuple[str, str, int], str] = {}
        self.lock = threading.Lock()            # Khoa an toan khi luong doc / ghi peers

        self._is_running = False
        self.sock: Optional[socket.socket] = None
        self.reaperThread: Optional[ReaperThread] = None
        self.bind_error: Optional[str] = None
        self._ready_event = threading.Event()

    def wait_ready(self, timeout: float = 2.0) -> Optional[str]:
        """Chờ socket bind xong và trả về thông báo lỗi nếu bind thất bại hoặc timeout."""
        if not self._ready_event.wait(timeout):
            return f"Timed out waiting to bind UDP port {self.udp_port}"
        return self.bind_error

    def _is_self_packet(self, peer: PeerInfo) -> bool:
        if peer.name != self.my_name:
            return False
        if self.my_tcp_port is None:
            return True
        if peer.tcp_port != self.my_tcp_port:
            return False
        if self.my_ips and peer.ip not in self.my_ips:
            return False
        return True

    def run(self) -> None:
        """Lắng nghe datagrams, bóc tách HELLO, cập nhật last_seen."""
        self._is_running = True
        self.bind_error = None
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        if hasattr(socket, "SO_REUSEPORT"):
            try:
                self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
            except OSError:
                pass

        try:
            self.sock.bind(("", self.udp_port))
        except OSError as e:
            err_msg = f"Cannot bind UDP port {self.udp_port}: {e}"
            print(f"[UDPListener] {err_msg}")
            self.bind_error = err_msg
            self._is_running = False
            self.sock.close()
            self.sock = None
            self._ready_event.set()
            if self.on_bind_error:
                self.on_bind_error(err_msg)
            return

        self.sock.settimeout(config.REAPER_INTERVAL)

        self.reaperThread = ReaperThread(self.reaper_check)
        self.reaperThread.start()
        self._ready_event.set()

        while self._is_running:
            try:
                raw_bytes, (sender_ip, sender_port) = self.sock.recvfrom(config.BUFFER_SIZE)
                raw_text = raw_bytes.decode(config.ENCODING, errors="ignore")
                peer = parse_hello_packet(raw_text, sender_ip)

                # Bo qua neu khong phai goi tin HELLO
                if not peer:
                    continue

                # Bo qua goi tin HELLO broadcast cua ban than
                if self._is_self_packet(peer):
                    continue

                endpoint = (peer.name, peer.ip, peer.tcp_port)
                with self.lock:     # Thread-safe
                    key = self._endpoint_to_key.get(endpoint)
                    if key is None:
                        if peer.name not in self.peers and peer.name != self.my_name:
                            key = peer.name
                        else:
                            key = f"{peer.name} ({peer.ip}:{peer.tcp_port})"
                        self._endpoint_to_key[endpoint] = key
                    peer.name = key
                    self.peers[key] = peer    # Cap nhat thong tin moi nhat cua peer

                if self.on_peer_updated:    # Bao cho GUI hoac callback ben ngoai
                    self.on_peer_updated(peer)

            except socket.timeout:
                continue
            except OSError:
                # Xay ra khi ham stop() dong socket -> thoat vong lap an toan
                break
            except Exception as e:
                print(f'[UDPListener] Error: {e}')

    def reaper_check(self) -> None:
        """Kiểm tra nếu time.time() - peer.last_seen > PEER_TIMEOUT thì xóa peer và gọi on_peer_offline."""
        now = time.time()
        offline_peers = []

        with self.lock:
            for name, peer in list(self.peers.items()):     # list() de snapshot du lieu, tranh gay loi cho dictionary
                if now - peer.last_seen > config.PEER_TIMEOUT:
                    offline_peers.append(name)
                    del self.peers[name]
                    for ep, k in list(self._endpoint_to_key.items()):
                        if k == name:
                            del self._endpoint_to_key[ep]

        for name in offline_peers:
            if self.on_peer_offline:
                self.on_peer_offline(name)

    def stop(self) -> None:
        """Dừng luồng lắng nghe và dọn socket."""
        self._is_running = False
        self._ready_event.set()

        if self.reaperThread:
            self.reaperThread.stop()
            if self.reaperThread.is_alive() and threading.current_thread() is not self.reaperThread:
                self.reaperThread.join(timeout=config.THREAD_TIMEOUT)

        if self.sock:
            try:
                self.sock.close()
            except OSError:
                pass
            self.sock = None

        # Doi luong ket thuc han (toi da 2s)
        if self.is_alive() and threading.current_thread() is not self:
            self.join(timeout=config.THREAD_TIMEOUT)


"""Luồng quản lý vòng đời Peer (online -> offline ...)"""
class ReaperThread(threading.Thread):
    def __init__(self, reaper_callback: Callable[[], None], interval: float = config.REAPER_INTERVAL):
        super().__init__(daemon=True)
        self.reaper_callback = reaper_callback
        self.interval = interval
        self._is_running = True
        self._stop_event = threading.Event()

    def run(self):
        while self._is_running and not self._stop_event.is_set():
            if self._stop_event.wait(self.interval):
                break
            if self._is_running and not self._stop_event.is_set():
                try:
                    self.reaper_callback()
                except Exception as e:
                    print(f"[ReaperThread] Callback error: {e}")

    def stop(self):
        self._is_running = False
        self._stop_event.set()