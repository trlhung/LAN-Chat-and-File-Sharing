# Kế hoạch Chi tiết Dự án: LAN Chat & File Sharing (PyQt6 & Native Socket)
> **Môn học:** Mạng Máy Tính (Computer Networks)  
> **Tuân thủ 100% Assignment Brief:** Socket Programming Project (TCP/UDP, P2P Architecture)  
> **Quy mô:** Nhóm 2 sinh viên (Member A: Phía Gửi / Sender — Member B: Phía Nhận / Receiver)  
> **Hỗ trợ từ AI:** Khung giao diện GUI (PyQt6), Tín hiệu kết nối luồng (Signal/Slot bridge)

---

## 1. Bảng Đối chiếu Tiêu chuẩn Kỹ thuật (Compliance Matrix)

| Tiêu chuẩn từ Assignment Brief | Yêu cầu kỹ thuật bắt buộc | Giải pháp thiết kế & Module phụ trách | Phân bổ thực hiện |
|---|---|---|---|
| **1. Peer Discovery (UDP)** *(Trọng số: 15%)* | - Broadcast chu kỳ **3 giây** trên cổng cố định (mặc định `9999`).<br>- Duy trì danh sách peer online (name, IP, TCP port, status).<br>- Quá **10 giây** không nhận được heartbeat $\rightarrow$ xóa user (timeout).<br>- Thông báo khi có user online / offline.<br>- Cho phép cập nhật trạng thái `online` / `away`. | - `UDPBroadcaster`: socket `SO_BROADCAST`, timer 3s, gửi bản tin `HELLO`.<br>- `UDPListener`: socket `SO_REUSEADDR`, bind port 9999, cập nhật bảng user online.<br>- `Timeout Reaper`: luồng quét đếm lùi `time.time() - last_seen > 10.0` để xóa peer offline và phát thông báo. | **Member A:** Phía gửi (Broadcaster)<br>**Member B:** Phía nhận (Listener & Reaper) |
| **2. TCP Chat & Framing** *(Trọng số: 20%)* | - Truyền tin cậy, không mất tin, gửi nhận mọi lúc.<br>- Đóng gói thông điệp (Message Framing) giải quyết bài toán TCP byte stream (chống dồn/cắt gói).<br>- Lưu tin nhắn chưa đọc kèm thông báo unread count khi có tin nhắn từ người không phải current partner. | - Định dạng frame: `MSG\|sender\|length\n<payload_utf8>`.<br>- Phía gửi: mã hóa gói tin chuẩn.<br>- Phía nhận: hàm `recv_exact(sock, n_bytes)` vòng lặp đọc đủ byte.<br>- Bộ đệm `UnreadStore` lưu trữ tin nhắn chưa đọc theo từng peer. | **Member A:** Client Connect, Pack & Send<br>**Member B:** Server Accept, Recv Exact & Unread Dispatch |
| **3. File Transfer** *(Trọng số: 15%)* | - Gửi file tới current chat partner.<br>- Hiển thị thanh tiến độ (% percentage).<br>- Lưu file vào thư mục `downloads/`.<br>- **Vừa gửi file vừa chat bình thường (không block luồng chat).** | - Luồng `FileSenderThread` riêng biệt, đọc file theo chunk (64KB), đóng gói `FILE_START`, `FILE_CHUNK`, `FILE_END`.<br>- Phía nhận ghi file nhị phân vào `downloads/` và cập nhật % lên GUI.<br>- Nếu đứt kết nối giữa chừng $\rightarrow$ **tự động xóa file dở dang (partial file)**. | **Member A:** File Sender Thread & Chunking<br>**Member B:** File Receiver Thread & Cleanup |
| **4. Giao diện Người dùng (GUI)** *(Trọng số: 15%)* | - Đề bài cho phép: *Command-line (console) or GUI*.<br>- Nhập liệu không bị gián đoạn khi có tin nhắn tới. | - Sử dụng **PyQt6** do AI dựng sẵn: tách biệt hoàn toàn giữa `QLineEdit` (ô gõ) và `QTextEdit` (khung chat).<br>- Giải quyết triệt để 100% vấn đề vỡ giao diện khi có tin nhắn tới. | **AI Agent:** Layout & Signals<br>**Team:** Gắn kết logic sự kiện |
| **5. Protocol Design & Framing** *(Trọng số: 10%)* | - Tự thiết kế giao thức tầng ứng dụng cho UDP & TCP.<br>- Xử lý chuẩn ranh giới thông điệp. | - Thống nhất cấu trúc Header dạng bản rõ (ASCII/UTF-8) kết thúc bằng `\n` và Payload nhị phân/text có độ dài `Length-prefixed`. | **Cả 2 Thành viên** |
| **6. Error Handling & Stability** *(Trọng số: 10%)* | - Peer crash/thoát: phát hiện và xử lý an toàn.<br>- Kết nối tới peer offline: báo lỗi rõ ràng, không crash.<br>- File lỗi/ngắt quãng: xóa partial file.<br>- Đóng kết nối: gửi thông điệp `BYE`. | - Bọc toàn diện try-except (`ConnectionResetError`, `BrokenPipeError`, `FileNotFoundError`).<br>- Luồng quản lý Exception và dọn dẹp tài nguyên socket an toàn. | **Cả 2 Thành viên** |
| **7. Báo cáo & Wireshark** *(Trọng số: 15%)* | - Báo cáo 5-10 trang (kiến trúc, luồng, giao thức, giải pháp).<br>- Ảnh chụp Wireshark (UDP Broadcast + TCP Handshake).<br>- Demo 10 phút trên ít nhất 2 máy tính. | - File capture `.pcapng` kèm phân tích gói tin.<br>- Tài liệu báo cáo phân chia mục rõ ràng theo đúng Rubric. | **Member A:** UDP Broadcast + SYN<br>**Member B:** TCP Handshake ACK + Report |

---

## 2. Kiến trúc Đa luồng (Strict Thread Model) & Sơ đồ Tương tác

Mỗi peer chạy ứng dụng gồm **6 luồng** hoạt động song song tuân thủ đúng Mục 5.1 Assignment Brief:

```mermaid
flowchart TB
    subgraph UI_Layer ["Tầng Giao Diện (AI Dựng bằng PyQt6 - Main Thread)"]
        GUI["PyQt6 GUI Main Thread (Event Loop)"]
        Inputs["Ô nhập tin nhắn, Danh sách Peer, Nút Send File, Progress Bar"]
    end

    subgraph Member_A ["Thành viên A: Phía Gửi (Sender / Outbound)"]
        UDP_Broadcaster["1. UDP Broadcaster Thread (Timer 3s, gửi HELLO)"]
        TCP_Client["2. TCP Client Outbound (Connect peer, pack MSG & send)"]
        File_Sender["3. File Sender Thread (Đọc file, gửi chunks, báo % gửi)"]
    end

    subgraph Member_B ["Thành viên B: Phía Nhận (Receiver / Inbound)"]
        UDP_Listener["4. UDP Listener Thread (Nhận gói HELLO, cập nhật list)"]
        Reaper["5. Timeout Reaper Thread (Kiểm tra 10s timeout peer offline)"]
        TCP_Server["6. TCP Acceptor & Receiver Threads (Accept socket, recv_exact, lưu file)"]
        Unread_Store["Bộ đệm lưu tin chưa đọc (Unread Store)"]
    end

    GUI -->|"Gõ tin / Bấm gửi"| TCP_Client
    GUI -->|"Chọn gửi file"| File_Sender
    GUI -->|"Đổi trạng thái"| UDP_Broadcaster

    UDP_Listener -->|"Cập nhật danh sách peer"| GUI
    Reaper -->|"Báo peer offline"| GUI
    TCP_Server -->|"Nhận tin nhắn (nếu đang chat)"| GUI
    TCP_Server -->|"Nhận tin nhắn (nếu người khác)"| Unread_Store
    Unread_Store -->|"Báo số tin unread"| GUI
    TCP_Server -->|"Cập nhật % nhận file"| GUI
```

---

## 3. Đặc tả Thư viện & Requirements (Phân bổ theo Module)

### 3.1 File `requirements.txt` chung của dự án
Dự án sử dụng Python 3.10+ với các thư viện:
```text
PyQt6>=6.5.0
```
*(Ghi chú: Toàn bộ giao tiếp mạng sử dụng thư viện chuẩn của Python: `socket`, `threading`, `time`, `os`, `sys`, `struct` — không dùng thư viện mạng cấp cao của bên thứ ba để đảm bảo đúng yêu cầu Native Socket API của đề bài).*

### 3.2 Thư viện import chi tiết cho từng Dev

#### 🔹 Thành viên A (Phía Gửi - Sender Modules):
```python
# network/udp_sender.py
import socket
import threading
import time

# network/tcp_sender.py
import socket
import threading

# network/file_sender.py
import os
import socket
import threading
import time
from typing import Callable
```

#### 🔹 Thành viên B (Phía Nhận - Receiver Modules):
```python
# network/udp_receiver.py
import socket
import threading
import time
from typing import Callable, Dict

# network/tcp_receiver.py
import os
import socket
import threading
from typing import Callable, Dict, Tuple

# core/unread_store.py
import threading
from collections import defaultdict
from typing import List, Dict
```

#### 🔹 AI Support (Phần Giao diện PyQt6):
```python
# gui/main_window.py
import sys
from PyQt6.QtCore import Qt, pyqtSignal, QObject
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QListWidget, QTextEdit, QLineEdit, QPushButton, QLabel,
    QComboBox, QProgressBar, QFileDialog, QMessageBox, QSplitter
)
```

---

## 4. Chữ ký Hàm Thống nhất Chung (Unified Interface Specification)

Để hai thành viên có thể code độc lập mà khi ghép lại ăn khớp 100%, tất cả các module phải tuân thủ nghiêm ngặt các chữ ký hàm (Interface / Class Signature) dưới đây:

### 4.1 Cấu trúc Dữ liệu Chung (`core/models.py`)

```python
from dataclasses import dataclass
import time

@dataclass
class PeerInfo:
    name: str
    ip: str
    tcp_port: int
    status: str            # "online" hoặc "away"
    last_seen: float       # timestamp: time.time()
```

---

### 4.2 Module Phía Gửi — Phụ trách: Thành viên A

#### File `network/udp_sender.py`:
```python
class UDPBroadcaster(threading.Thread):
    def __init__(self, name: str, tcp_port: int, status: str = "online", udp_port: int = 9999):
        """Khởi tạo luồng phát broadcast định kỳ 3 giây."""
        pass

    def set_status(self, new_status: str) -> None:
        """Cập nhật trạng thái (online/away) và phát broadcast ngay lập tức."""
        pass

    def send_broadcast_once(self) -> None:
        """Đóng gói 'HELLO|name|tcp_port|status' và gửi tới 255.255.255.255 (hoặc subnet broadcast)."""
        pass

    def stop(self) -> None:
        """Dừng luồng phát broadcast an toàn."""
        pass
```

#### File `network/tcp_sender.py`:
```python
class TCPSender:
    def __init__(self):
        """Quản lý các kết nối gửi đi (Outbound TCP connections)."""
        pass

    def connect_to_peer(self, ip: str, port: int) -> socket.socket:
        """Mở kết nối TCP tới peer nếu chưa có trong cache. Trả về socket object."""
        pass

    def send_chat_message(self, sock: socket.socket, sender_name: str, text: str) -> bool:
        """
        Đóng gói framing: 'MSG|sender_name|length\n<text_utf8>'
        Gửi qua socket. Trả về True nếu thành công, False nếu mất kết nối.
        """
        pass

    def send_bye(self, sock: socket.socket, sender_name: str) -> None:
        """Gửi frame 'BYE|sender_name\n' trước khi ngắt kết nối."""
        pass

    def close_connection(self, peer_key: str) -> None:
        """Đóng socket an toàn và dọn dẹp khỏi cache."""
        pass
```

#### File `network/file_sender.py`:
```python
class FileSenderThread(threading.Thread):
    def __init__(
        self, 
        sock: socket.socket, 
        file_path: str, 
        progress_callback: Callable[[str, int, int], None],  # (filename, sent_bytes, total_bytes)
        finished_callback: Callable[[str, bool, str], None]   # (filename, is_success, message)
    ):
        """Luồng đọc file theo chunk (64KB), đóng gói FILE_START, FILE_CHUNK, FILE_END và gửi."""
        pass

    def run(self) -> None:
        """Thực thi gửi file ngầm, không chặn giao diện và luồng chat."""
        pass
```

---

### 4.3 Module Phía Nhận — Phụ trách: Thành viên B

#### File `network/udp_receiver.py`:
```python
class UDPListener(threading.Thread):
    def __init__(
        self, 
        udp_port: int = 9999,
        on_peer_updated: Callable[[PeerInfo], None] = None,
        on_peer_offline: Callable[[str], None] = None  # Nhận vào peer_name
    ):
        """Khởi tạo socket UDP bind port 9999 với cờ SO_REUSEADDR."""
        pass

    def run(self) -> None:
        """Lắng nghe datagrams, bóc tách HELLO, cập nhật last_seen."""
        pass

    def reaper_check(self) -> None:
        """Kiểm tra nếu time.time() - peer.last_seen > 10.0 thì xóa peer và gọi on_peer_offline."""
        pass

    def stop(self) -> None:
        """Dừng luồng lắng nghe và dọn socket."""
        pass
```

#### File `network/tcp_receiver.py`:
```python
class TCPServer(threading.Thread):
    def __init__(
        self, 
        bind_ip: str, 
        tcp_port: int,
        on_message_received: Callable[[str, str], None],            # (sender_name, text)
        on_file_chunk_received: Callable[[str, int, int], None],    # (filename, received_bytes, total_bytes)
        on_file_completed: Callable[[str, str], None],              # (filename, save_path)
        on_peer_disconnected: Callable[[str], None]                 # (sender_name)
    ):
        """Lắng nghe kết nối TCP đến và spawn worker thread cho từng peer."""
        pass

    @staticmethod
    def recv_exact(sock: socket.socket, n_bytes: int) -> bytes:
        """
        VÒNG LẶP BẮT BUỘC ĐỂ GIẢI QUYẾT BẢN CHẤT BYTE-STREAM CỦA TCP:
        Đọc liên tục cho tới khi nhận đủ chính xác n_bytes hoặc raise ConnectionError.
        """
        pass

    def handle_client(self, client_sock: socket.socket, client_addr: Tuple[str, int]) -> None:
        """Đọc và bóc tách các frame: MSG, FILE_START, FILE_CHUNK, FILE_END, BYE."""
        pass

    def stop(self) -> None:
        """Dừng server và đóng tất cả socket kết nối."""
        pass
```

#### File `core/unread_store.py`:
```python
class UnreadStore:
    def __init__(self):
        """Quản lý tin nhắn chưa đọc thread-safe bằng threading.Lock."""
        pass

    def add_message(self, sender_name: str, message: str) -> int:
        """Thêm tin nhắn vào danh sách của sender, trả về số tin chưa đọc hiện tại."""
        pass

    def get_and_clear_unread(self, sender_name: str) -> List[str]:
        """Lấy toàn bộ tin chưa đọc của sender khi user bấm vào chat, sau đó xóa unread."""
        pass

    def get_unread_count(self, sender_name: str) -> int:
        """Trả về số lượng tin chưa đọc của sender."""
        pass
```

---

### 4.4 Module Giao diện & Ráp nối — Phụ trách: AI Agent

#### File `gui/main_window.py`:
```python
class MainWindow(QMainWindow):
    # Signals định nghĩa sẵn để cập nhật UI an toàn từ các background threads:
    sig_peer_list_updated = pyqtSignal(list)                    # [PeerInfo, ...]
    sig_chat_message_received = pyqtSignal(str, str)            # sender, text
    sig_unread_updated = pyqtSignal(str, int)                   # sender, unread_count
    sig_file_progress = pyqtSignal(str, int, int)               # filename, current, total
    sig_system_log = pyqtSignal(str)                            # thông báo hệ thống

    def __init__(self, username: str, my_tcp_port: int):
        """Khởi tạo giao diện đồ họa hoàn chỉnh với các panel trực quan."""
        pass

    # Slots kết nối với Sender của Thành viên A:
    def on_click_send_message(self):
        """Lấy text từ QLineEdit, gọi TCPSender.send_chat_message() của Thành viên A."""
        pass

    def on_click_send_file(self):
        """Mở QFileDialog chọn file, khởi chạy FileSenderThread của Thành viên A."""
        pass

    def on_change_status(self, new_status: str):
        """Gọi UDPBroadcaster.set_status() của Thành viên A."""
        pass

    # Slots kết nối với Receiver của Thành viên B:
    def handle_incoming_message(self, sender: str, text: str):
        """Kiểm tra: nếu đang chọn sender thì append lên màn hình chat; nếu không thì tăng unread."""
        pass
```

---

## 5. Cấu trúc Thư mục Dự án Hoàn chỉnh

```text
LAN-Chat-and-File-Sharing/
├── README.md               # Hướng dẫn chi tiết cài đặt, chạy demo trên 1 máy và 2 máy
├── requirements.txt        # PyQt6
├── config.py               # Cổng mặc định (UDP 9999, TCP 5000), CHUNK_SIZE=64KB, TIMEOUT=10s
├── app.py                  # Entrypoint chính (nhận --name và --port)
├── core/
│   ├── __init__.py
│   ├── models.py           # Struct PeerInfo, MessageType
│   └── unread_store.py     # [Member B] Bộ lưu trữ tin nhắn chưa đọc thread-safe
├── network/
│   ├── __init__.py
│   ├── protocol.py         # [Cả 2] Hằng số Header, hàm pack/unpack tiện ích
│   ├── udp_sender.py       # [Member A] UDP Broadcaster chu kỳ 3s
│   ├── udp_receiver.py     # [Member B] UDP Listener & Timeout Reaper 10s
│   ├── tcp_sender.py       # [Member A] TCP Client Connector, send MSG/BYE
│   ├── tcp_receiver.py     # [Member B] TCP Server Acceptor, recv_exact, stream decoder
│   ├── file_sender.py      # [Member A] Luồng đọc & gửi chunk file + tiến độ
│   └── file_receiver.py    # [Member B] Luồng nhận & ghi file vào downloads/ + dọn file hỏng
├── gui/
│   ├── __init__.py
│   └── main_window.py      # [AI Agent] Toàn bộ layout PyQt6 + Signal/Slot Bridge
├── downloads/              # Thư mục tự động lưu file nhận được
└── docs/
    ├── report.pdf          # Báo cáo kỹ thuật 5-10 trang
    └── wireshark/          # Ảnh chụp gói tin UDP Broadcast + TCP 3-way handshake
```

---

## 6. Lộ trình Triển khai theo 5 Checkpoint

| Checkpoint | Nội dung triển khai | Phân công | Tiêu chí nghiệm thu |
|---|---|---|---|
| **Milestone 1** | - Khởi tạo repo, file `config.py`, `models.py`<br>- AI dựng khung GUI PyQt6 cơ bản<br>- Viết test socket gửi nhận đơn giản | **Cả 2** + AI dựng GUI | Chạy được app lên màn hình GUI rỗng |
| **Milestone 2** | - Hoàn thiện UDP Discovery & Heartbeat 3s<br>- Quản lý danh sách online và Timeout 10s | - A: `udp_sender.py`<br>- B: `udp_receiver.py` | Bật 2 instance, danh sách peer tự hiện lên GUI; tắt 1 máy thì sau 10s biến mất |
| **Milestone 3** | - TCP Connection & Framing (`MSG`, `BYE`)<br>- Chat 2 chiều, unread notification | - A: `tcp_sender.py`<br>- B: `tcp_receiver.py`, `unread_store.py` | Chat qua lại mượt mà; nhắn tin khi đối phương đang chọn người khác thì hiện số unread |
| **Milestone 4** | - File Transfer đa luồng kèm Progress Bar<br>- Tự động xóa file hỏng nếu mất mạng | - A: `file_sender.py`<br>- B: `file_receiver.py` | Gửi file 50MB, thanh % chạy đều, trong lúc gửi vẫn chat bình thường |
| **Milestone 5** | - Bắt gói tin Wireshark (UDP Broadcast + TCP Handshake)<br>- Viết Báo cáo 5-10 trang và chuẩn bị Demo | - A: Wireshark UDP + SYN<br>- B: Wireshark TCP ACK + Báo cáo | Đầy đủ 4 Deliverables sẵn sàng nộp bài |

---

## 7. Kế hoạch Nghiệm thu & Chụp Wireshark (Deliverables)

1. **Test trên 1 máy (Loopback / Multi-port):**
   - Terminal 1: `python app.py --name Alice --port 5001`
   - Terminal 2: `python app.py --name Bob --port 5002`
2. **Test trên 2 máy thực tế qua Wi-Fi:**
   - Cùng kết nối vào 1 Wi-Fi (hoặc Mobile Hotspot).
   - Kiểm tra mở Windows Firewall cho Python.
3. **Chụp Wireshark:**
   - Filter UDP: `udp.port == 9999` $\rightarrow$ Chụp gói tin chứa text `HELLO|...` gửi đến `255.255.255.255`.
   - Filter TCP: `tcp.port == 5000` $\rightarrow$ Chụp 3 gói tin bắt tay: `[SYN]`, `[SYN, ACK]`, `[ACK]`.
