import socket
import threading
import time
import config
from typing import Callable, Dict, Optional
from core.models import PeerInfo
from network.protocol import parse_hello_packet

class UDPListener(threading.Thread):
    def __init__(
        self,
        my_name: str,
        udp_port: int = 9999,
        on_peer_updated: Callable[[PeerInfo], None] = None,
        on_peer_offline: Callable[[str], None] = None  # Nhận vào peer_name
    ):
        """Khởi tạo socket UDP bind port 9999 với cờ SO_REUSEADDR."""
        super().__init__(daemon=True)
        self.my_name = my_name
        self.udp_port = udp_port
        self.on_peer_updated = on_peer_updated
        self.on_peer_offline = on_peer_offline
        
        self.peers: Dict[str, PeerInfo] = {}    # {"Name": PeerInfo()}
        self.lock = threading.Lock()            # Khoa an toan khi luong doc / ghi peers

        self._is_running = False
        self.sock: Optional[socket.socket] = None
        self.reaperThread: Optional[ReaperThread] = None
        pass

    def run(self) -> None:
        """Lắng nghe datagrams, bóc tách HELLO, cập nhật last_seen."""
        self._is_running = True
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

        try:
            self.sock.bind(("", self.udp_port))
        except OSError as e:
            print(f"[UDPListener] Cannot bind port {self.udp_port}: {e}")
            self._is_running = False
            self.sock.close()
            self.sock = None
            return

        self.sock.settimeout(config.REAPER_INTERVAL)

        self.reaperThread = ReaperThread(self.reaper_check)
        self.reaperThread.start()

        while self._is_running:
            try:
                raw_bytes, (sender_ip, sender_port) = self.sock.recvfrom(config.BUFFER_SIZE)
                raw_text = raw_bytes.decode(config.ENCODING, errors="ignore")
                peer = parse_hello_packet(raw_text, sender_ip)

                # Bo qua neu khong phai goi tin HELLO
                if not peer:
                    continue

                # Bo qua goi tin HELLO broadcast cua ban than
                if peer.name == self.my_name:
                    continue

                is_new_peer = False
                with self.lock:     # Thread-safe
                    if peer.name not in self.peers:
                        is_new_peer = True
                    self.peers[peer.name] = peer    # Cap nhat thong tin moi nhat cua peer

                if self.on_peer_updated:    # Bao cho GUI hoac callback ben ngoai
                    self.on_peer_updated(peer)

            except socket.timeout:
                continue
            except OSError:
                # Xay ra khi ham stop() dong socket -> thoat vong lap an toan
                break
            except Exception as e:
                print(f'[UDPListener] Error: {e}')
        pass

    def reaper_check(self) -> None:
        """Kiểm tra nếu time.time() - peer.last_seen > PEER_TIMEOUT thì xóa peer và gọi on_peer_offline."""
        now = time.time()
        offline_peers = []

        with self.lock:
            for name, peer in list(self.peers.items()):     # list() de snapshot du lieu, tranh gay loi cho dictionary
                if now - peer.last_seen > config.PEER_TIMEOUT:
                    offline_peers.append(name)
                    del self.peers[name]

        for name in offline_peers:
            if self.on_peer_offline:
                self.on_peer_offline(name)


    def stop(self) -> None:
        """Dừng luồng lắng nghe và dọn socket."""
        self._is_running = False

        if self.reaperThread:
            self.reaperThread.stop()

        if self.sock:
            self.sock.close()

        # Doi luong ket thuc han (toi da 2s)
        if self.is_alive():
            self.join(timeout=config.THREAD_TIMEOUT)

        pass

"""Luồng quản lý vòng đời Peer (online -> offline ...)"""
class ReaperThread(threading.Thread):
    def __init__(self, reaper_callback: Callable[[], None], interval: float = config.REAPER_INTERVAL):
        super().__init__(daemon=True)
        self.reaper_callback = reaper_callback
        self.interval = interval
        self._is_running = False

    def run(self):
        self._is_running = True
     
        while self._is_running:
            time.sleep(self.interval)
            if self._is_running:
                self.reaper_callback()

    def stop(self):
        self._is_running = False
