"""
app.py — Entrypoint chính của ứng dụng (nhận --name và --port).
"""
import argparse
import socket
import sys
from PyQt6.QtWidgets import QApplication
import config
from gui.main_window import MainWindow


def get_local_ip() -> str:
    """Lấy địa chỉ IP LAN của máy hiện tại (fallback về 127.0.0.1 nếu offline)."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        ip = sock.getsockname()[0]
        if ip:
            return ip
    except OSError:
        pass
    finally:
        try:
            sock.close()
        except OSError:
            pass

    try:
        ip = socket.gethostbyname(socket.gethostname())
        if ip:
            return ip
    except OSError:
        pass

    return "127.0.0.1"


def parse_arguments():
    parser = argparse.ArgumentParser(description="P2P LAN Chat and File Sharing")
    parser.add_argument("--name", type=str, default="User",
                        help="Tên hiển thị (username)")
    parser.add_argument("--port", type=int, default=config.DEFAULT_TCP_PORT,
                        help=f"Cổng TCP lắng nghe (mặc định {config.DEFAULT_TCP_PORT})")
    return parser.parse_args()


def main():
    args = parse_arguments()
    app = QApplication(sys.argv)
    window = MainWindow(username=args.name, my_ip=get_local_ip(), my_tcp_port=args.port)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
