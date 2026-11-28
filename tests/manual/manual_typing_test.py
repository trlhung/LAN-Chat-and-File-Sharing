"""Helper chạy tay trên 1 máy để kiểm chứng TC-BRF-022 & TC-BRF-023 trên GUI thật.

Giả lập 2 peer 'Bob' và 'Charlie' hoàn chỉnh (có cả TCPServer lắng nghe 2 chiều):
  - Phát UDP HELLO định kỳ cho Bob & Charlie.
  - Mở TCPServer thật để Alice có thể nhắn tin và gửi file ngược lại cho Bob & Charlie.
  - Bơm tin nhắn theo chu kỳ liên tục cho đến khi bạn nhấn Ctrl+C hoặc đóng/kill terminal.

Cách dùng:
  1. Mở Terminal 1 chạy app Alice:
     .\\.venv\\Scripts\\python.exe app.py --name Alice --port 5001
  2. Mở Terminal 2 chạy script này:
     .\\.venv\\Scripts\\python.exe tests\\manual\\manual_typing_test.py --target-port 5001
  3. Trên GUI Alice, chọn peer 'Bob', gõ liên tục hoặc bấm Gửi trả lời cho Bob/Charlie;
     nhấn Ctrl+C hoặc đóng terminal để dừng.
"""

import argparse
import os
import socket
import sys
import threading
from typing import Dict, Tuple

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import config
from network.protocol import pack_bye, pack_hello, pack_msg
from network.tcp_receiver import TCPServer


def _get_free_tcp_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("0.0.0.0", 0))
        return s.getsockname()[1]


def _start_sim_server(peer_name: str, preferred_port: int) -> Tuple[TCPServer, int]:
    """Start a real TCPServer for a simulated peer, falling back to a free port if occupied."""

    def _on_msg(sender_name: str, text: str) -> None:
        print(f"[TCP <- {sender_name}] ({peer_name} đã nhận): {text}", flush=True)

    def _on_file(filename: str, save_path: str) -> None:
        print(f"[FILE <- {peer_name}] Đã nhận file '{filename}' tại {save_path}", flush=True)

    for candidate_port in (preferred_port, _get_free_tcp_port()):
        server = TCPServer(
            bind_ip="0.0.0.0",
            tcp_port=candidate_port,
            on_message_received=_on_msg,
            on_file_completed=_on_file,
        )
        server.start()
        err = server.wait_ready(2.0)
        if not err:
            return server, candidate_port
        server.stop()

    raise RuntimeError(f"Không thể mở TCPServer cho peer giả lập '{peer_name}'")


def _close_peer_socket(sock_cache: Dict[str, socket.socket], peer_name: str) -> None:
    sock = sock_cache.pop(peer_name, None)
    if sock is not None:
        try:
            sock.close()
        except OSError:
            pass


def _send_one_message(
    sock_cache: Dict[str, socket.socket],
    peer_name: str,
    target_ip: str,
    target_port: int,
    text: str,
) -> bool:
    """Send one MSG frame over a persistent TCP socket, reconnecting automatically on error."""
    payload = pack_msg(peer_name, text)
    for attempt in range(2):
        sock = sock_cache.get(peer_name)
        if sock is None:
            try:
                sock = socket.create_connection((target_ip, target_port), timeout=3.0)
                sock.settimeout(5.0)
                sock_cache[peer_name] = sock
            except OSError as exc:
                if attempt == 1:
                    print(
                        f"[TCP -> {target_ip}:{target_port}] ({peer_name}) "
                        f"Chưa kết nối được ({exc}), sẽ thử lại ở chu kỳ sau...",
                        flush=True,
                    )
                    return False
                continue

        try:
            sock.sendall(payload)
            print(f"[TCP -> {target_ip}:{target_port}] ({peer_name}) Đã gửi: {text}", flush=True)
            return True
        except OSError as exc:
            _close_peer_socket(sock_cache, peer_name)
            if attempt == 1:
                print(
                    f"[TCP -> {target_ip}:{target_port}] ({peer_name}) "
                    f"Mất kết nối ({exc}), sẽ thử lại ở chu kỳ sau...",
                    flush=True,
                )
    return False


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Giả lập Bob & Charlie 2 chiều (gửi & nhận) liên tục để test TC-BRF-022 và TC-BRF-023."
    )
    parser.add_argument("--target-ip", default="127.0.0.1", help="IP của instance Alice (mặc định 127.0.0.1)")
    parser.add_argument("--target-port", type=int, default=5001, help="Cổng TCP của instance Alice (mặc định 5001)")
    parser.add_argument(
        "--udp-port",
        type=int,
        default=config.DEFAULT_UDP_PORT,
        help=f"Cổng UDP Discovery (mặc định {config.DEFAULT_UDP_PORT})",
    )
    parser.add_argument("--bob-port", type=int, default=5092, help="Cổng TCP lắng nghe của Bob giả lập (mặc định 5092)")
    parser.add_argument(
        "--charlie-port",
        type=int,
        default=5093,
        help="Cổng TCP lắng nghe của Charlie giả lập (mặc định 5093)",
    )
    parser.add_argument("--delay", type=int, default=5, help="Số giây đếm ngược trước khi gửi tin đầu (mặc định 5s)")
    parser.add_argument(
        "--interval",
        type=float,
        default=2.5,
        help="Chu kỳ (giây) giữa mỗi tin nhắn gửi đi (mặc định 2.5s)",
    )
    args = parser.parse_args()

    bob_server, bob_port = _start_sim_server("Bob", args.bob_port)
    charlie_server, charlie_port = _start_sim_server("Charlie", args.charlie_port)

    stop_event = threading.Event()
    udp_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock_cache: Dict[str, socket.socket] = {}

    def _heartbeat_loop() -> None:
        hello_bob = pack_hello("Bob", bob_port, "online")
        hello_charlie = pack_hello("Charlie", charlie_port, "online")
        while not stop_event.is_set():
            try:
                udp_sock.sendto(hello_bob, (args.target_ip, args.udp_port))
                udp_sock.sendto(hello_charlie, (args.target_ip, args.udp_port))
            except OSError as exc:
                print(f"[UDP] Lỗi gửi heartbeat: {exc}", flush=True)
            stop_event.wait(2.5)

    hb_thread = threading.Thread(target=_heartbeat_loop, daemon=True)
    hb_thread.start()

    print("=== TEST HỖ TRỢ 1 MÁY (2 CHIỀU LIÊN TỤC): TC-BRF-022 & TC-BRF-023 ===")
    print(f"Peer giả lập đang lắng nghe TCP: Bob=:{bob_port}, Charlie=:{charlie_port}")
    print(f"Đang phát UDP HELLO cho 'Bob' & 'Charlie' tới {args.target_ip}:{args.udp_port} mỗi 2.5s.")
    print(f"Chu kỳ gửi tin TCP tới {args.target_ip}:{args.target_port}: mỗi {args.interval}s.")
    print("HƯỚNG DẪN:")
    print("  1. Trên GUI Alice, click chọn peer 'Bob' (hoặc 'Charlie').")
    print("  2. Gõ dở trong ô nhập hoặc bấm Gửi trả lời qua lại bình thường.")
    print("  3. Nhấn Ctrl+C hoặc đóng terminal để dừng.")
    print()

    try:
        for sec in range(max(0, args.delay), 0, -1):
            print(f"Bắt đầu gửi tin sau {sec}s...", flush=True)
            if stop_event.wait(1.0):
                break

        cycle_steps = (
            ("Bob", "[TC-BRF-022] #{n} — Tin từ Bob (chat đang mở), bạn cứ gõ tiếp!"),
            ("Bob", "[TC-BRF-022] #{n} — Tin từ Bob (chat đang mở), kiểm tra giữ con trỏ & nội dung!"),
            ("Charlie", "[TC-BRF-023] #{n} — Tin từ Charlie (peer khác), kiểm tra badge unread!"),
        )

        seq = 0
        while not stop_event.is_set():
            sender_name, template = cycle_steps[seq % len(cycle_steps)]
            seq += 1
            text = template.format(n=seq)
            _send_one_message(sock_cache, sender_name, args.target_ip, args.target_port, text)
            if stop_event.wait(max(0.05, args.interval)):
                break
    except KeyboardInterrupt:
        print("\nĐã dừng bởi người dùng (Ctrl+C).")
    finally:
        stop_event.set()
        hb_thread.join(timeout=2.0)
        for peer_name, sock in list(sock_cache.items()):
            try:
                sock.sendall(pack_bye(peer_name))
            except OSError:
                pass
            _close_peer_socket(sock_cache, peer_name)
        try:
            udp_sock.close()
        except OSError:
            pass
        bob_server.stop()
        charlie_server.stop()


if __name__ == "__main__":
    main()
