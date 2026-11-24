import threading
import os
import socket
from typing import Callable, Optional, Set, Tuple

import config
from network.protocol import (
    TYPE_BYE,
    TYPE_FILE_CHUNK,
    TYPE_FILE_START,
    TYPE_FILE_END,
    TYPE_MSG,
    parse_tcp_header,
)

MAX_HEADER_BYTES = 4096

class TCPServer(threading.Thread):
    def __init__(
        self, 
        bind_ip: str = "0.0.0.0", 
        tcp_port: int = config.DEFAULT_TCP_PORT,
        on_message_received: Callable[[str, str], None] = None,            # (sender_name, text)
        on_file_chunk_received: Callable[[str, int, int], None] = None,    # (filename, received_bytes, total_bytes)
        on_file_completed: Callable[[str, str], None] = None,              # (filename, save_path)
        on_peer_disconnected: Callable[[str], None] = None,                # (sender_name)
        on_file_failed: Callable[[str, str], None] = None,                      # (filename, reason) 
    ):

        """Lắng nghe kết nối TCP đến và spawn worker thread cho từng peer."""
        super().__init__(daemon=True)
        self.bind_ip = bind_ip
        self.tcp_port = tcp_port

        self.on_message_received = on_message_received
        self.on_file_chunk_received = on_file_chunk_received
        self.on_file_completed = on_file_completed
        self.on_peer_disconnected = on_peer_disconnected
        self.on_file_failed = on_file_failed

        self._is_running = False
        self.server_sock: Optional[socket.socket] = None
        self._client_sockets: Set[socket.socket] = set()
        self._lock = threading.Lock()

    def run(self) -> None:
        """Mở cổng TCP, chấp nhận kết nối và tạo luồng riêng cho từng client."""
        self._is_running = True
        self.server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

        try:
            self.server_sock.bind((self.bind_ip, self.tcp_port))
            self.server_sock.listen(16)
        except Exception as e:
            print(f"[TCPServer] Cannot bind port {self.tcp_port}: {e}")
            self._is_running = False
            self.server_sock.close()
            self.server_sock = None
            return

        self.server_sock.settimeout(1.0)

        while self._is_running:
            try:
                client_sock, client_addr = self.server_sock.accept()
                with self._lock:
                    self._client_sockets.add(client_sock)

                worker = threading.Thread(
                    target=self.handle_client,
                    args=(client_sock, client_addr),
                    daemon=True,
                )

                worker.start()

            except socket.timeout:
                continue
            except OSError:
                break
            except Exception as e:
                print(f"[TCPServer] Accept error: {e}")

    @staticmethod
    def recv_exact(sock: socket.socket, n_bytes: int) -> bytes:
        """
        VÒNG LẶP ĐỂ GIẢI QUYẾT BẢN CHẤT BYTE-STREAM CỦA TCP:
        Đọc liên tục cho tới khi nhận đủ chính xác n_bytes hoặc raise ConnectionError.
        """
        if n_bytes == 0:
            return b""

        buf = bytearray()
        while len(buf) < n_bytes:
            chunk = sock.recv(n_bytes - len(buf))
            if not chunk:
                raise ConnectionError("Connection closed before full-data received")
            buf.extend(chunk)
        return bytes(buf)

    @staticmethod
    def recv_line(sock: socket.socket) -> Optional[str]:
        """
        Đọc từng byte cho tới khi gặp '\\n' để không nuốt lẹm sang payload.
        Trả về None nếu peer đóng kết nối sạch giữa 2 frame.
        """
        buf = bytearray()
        while True:
            byte = sock.recv(1)
            if not byte:
                if not buf:
                    return None
                raise ConnectionError("Connection was closed while reading header")

            if byte == b"\n":
                break

            buf.extend(byte)
            if len(buf) > MAX_HEADER_BYTES:
                raise ValueError("Header is oversized")

        return buf.decode(config.ENCODING, errors="replace")

    def handle_client(self, client_sock: socket.socket, client_addr: Tuple[str, int]) -> None:
        """Đọc và bóc tách các frame: MSG, FILE_START, FILE_CHUNK, FILE_END, BYE."""
        peer_name: Optional[str] = None
        is_chat_session = False

        current_file = None
        current_filename = ""
        current_save_path = ""
        expected_size = 0
        received_size = 0

        try:
            while self._is_running:
                header_line = self.recv_line(client_sock)
                if header_line is None:
                    break   # Peer dong ket noi sach
                if header_line.strip() == "":
                    continue    # Bo qua dong trong, khong ngat ket noi

                header = parse_tcp_header(header_line)
                if not header:
                    print(f"[TCPServer] Header format error {client_addr}: {header_line!r}")
                    continue

                msg_type = header["type"]

                # 1. Tin nhắn chat
                if msg_type == TYPE_MSG:
                    peer_name = header["sender"]
                    is_chat_session = True
                    payload = self.recv_exact(client_sock, header["length"])
                    text = payload.decode(config.ENCODING, errors="replace")
                    if self.on_message_received:
                        self.on_message_received(peer_name, text)

                # 2. Peer báo ngắt kết nối chủ động
                elif msg_type == TYPE_BYE:
                    is_chat_session = True
                    peer_name = header["sender"]
                    break

                # 3. Bắt đầu nhận file
                elif msg_type == TYPE_FILE_START:
                    peer_name = header["sender"]
                    safe_filename = os.path.basename(header["filename"]).strip()
                    if not safe_filename or safe_filename in (".", ".."):
                        print(f"[TCPServer] Invalid filename from {client_addr}: {header['filename']!r}")
                        continue
                    # Nếu còn file cũ đang mở dở -> dọn trước
                    if current_file:
                        current_file.close()
                        current_file = None
                        if current_save_path and os.path.exists(current_save_path):
                            os.remove(current_save_path)
                    expected_size = header["file_size"]
                    received_size = 0
                    current_file, current_filename, current_save_path = self._open_unique_file(config.DOWNLOAD_DIR, safe_filename)

                # 4. Nhận từng khối dữ liệu file
                elif msg_type == TYPE_FILE_CHUNK:
                    chunk = self.recv_exact(client_sock, header["length"])
                    if current_file:
                        current_file.write(chunk)
                        received_size += len(chunk)
                        if self.on_file_chunk_received:
                            self.on_file_chunk_received(current_filename, received_size, expected_size)

                # 5. Kết thúc nhận file
                elif msg_type == TYPE_FILE_END:
                    if current_file:
                        current_file.close()
                        current_file = None
                        if received_size == expected_size:
                            if self.on_file_completed:
                                self.on_file_completed(current_filename, current_save_path)
                        else:
                            # File thiếu byte -> xóa file lỗi
                            if self.on_file_failed:
                                self.on_file_failed(
                                current_filename,
                                f"Incomplete file: received {received_size}/{expected_size} bytes",
                            )
                            if current_save_path and os.path.exists(current_save_path):
                                os.remove(current_save_path)
                        current_filename = ""
                        current_save_path = ""
                        expected_size = 0
                        received_size = 0

        except (ConnectionError, ConnectionResetError, BrokenPipeError, OSError):
            pass
        except Exception as e:
            print(f"[TCPServer] Lỗi khi xử lý client {client_addr}: {e}")
        finally:
            # Xóa partial file nếu đứt kết nối giữa chừng trước khi nhận FILE_END
            if current_file:
                try:
                    current_file.close()
                except OSError:
                    pass
                if self.on_file_failed and current_filename:
                    self.on_file_failed(
                        current_filename,
                        f"Connection closed before transfer completed ({received_size}/{expected_size} bytes)",
                    )
                if current_save_path and os.path.exists(current_save_path):
                    try:
                        os.remove(current_save_path)
                    except OSError:
                        pass
            with self._lock:
                self._client_sockets.discard(client_sock)
            try:
                client_sock.close()
            except OSError:
                pass
            if is_chat_session and peer_name and self.on_peer_disconnected and self._is_running:
                self.on_peer_disconnected(peer_name)

    def stop(self) -> None:
        """Dừng server và đóng tất cả socket kết nối."""
        self._is_running = False

        if self.server_sock:
            try:
                self.server_sock.close()
            except OSError:
                pass
            self.server_sock = None

        with self._lock:
            sockets_to_close = list(self._client_sockets)
            self._client_sockets.clear()

        for sock in sockets_to_close:
            try:
                sock.close()
            except OSError:
                pass

        if self.is_alive() and threading.current_thread() is not self:
            self.join(timeout=config.THREAD_TIMEOUT)

    @staticmethod
    def _open_unique_file(directory: str, filename: str):
        """
        Mở file mới không trùng tên theo cơ chế atomic ('xb').
        Trả về (file_handle, actual_filename, actual_save_path).
        """
        os.makedirs(directory, exist_ok=True)
        stem, ext = os.path.splitext(filename)

        counter = 0
        while True:
            candidate_name = filename if counter == 0 else f"{stem} ({counter}){ext}"
            candidate_path = os.path.join(directory, candidate_name)
            try:
                f = open(candidate_path, "xb")
                return f, candidate_name, candidate_path
            except FileExistsError:
                counter += 1