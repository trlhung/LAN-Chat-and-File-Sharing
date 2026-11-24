"""
app.py — Entrypoint chính của ứng dụng (nhận --name và --port).
"""
import sys
import argparse
from PyQt6.QtWidgets import QApplication
from gui.main_window import MainWindow


def parse_arguments():
    parser = argparse.ArgumentParser(description="P2P LAN Chat and File Sharing")
    parser.add_argument("--name", type=str, default="User",
                        help="Tên hiển thị (username)")
    parser.add_argument("--port", type=int, default=5000,
                        help="Cổng TCP lắng nghe (mặc định 5000)")
    return parser.parse_args()


def main():
    args = parse_arguments()
    app = QApplication(sys.argv)
    window = MainWindow(username=args.name, my_tcp_port=args.port)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
