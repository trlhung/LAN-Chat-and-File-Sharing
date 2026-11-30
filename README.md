# P2P LAN Chat & File Sharing

Ứng dụng trò chuyện và chia sẻ tập tin ngang hàng (Peer-to-Peer) qua mạng nội bộ (LAN/Wi-Fi), phát triển bằng **Python Native Socket API** (`socket`, `threading`) kết hợp giao diện **PyQt6**.

- **Phát hiện thiết bị & trạng thái (UDP Broadcast):** Định kỳ gửi bản tin `HELLO` mỗi `3s` trên cổng UDP `9999`, tự động xóa peer sau `10s` không phản hồi, hỗ trợ chuyển trạng thái `online` / `away`.
- **Nhắn tin hai chiều đa peer (TCP Chat):** Dùng TCP length-prefixed framing (`MSG`, `BYE`), giữ nguyên nội dung và vị trí con trỏ khi có tin nhắn đến lúc đang gõ, đếm tin chưa đọc và hiển thị thông báo nổi (toast).
- **Truyền tập tin không chặn chat (TCP File Transfer):** Chia khối `64 KB` (`FILE_START`, `FILE_CHUNK`, `FILE_END`) trên luồng riêng kèm thanh tiến độ phần trăm, tự động lưu vào `downloads/` (đánh số khi trùng tên, xóa file dở nếu đứt kết nối), hỗ trợ xem trước ảnh và phát video `.mp4` trực tiếp.
- **Tiện ích đi kèm:** Hỗ trợ cả thao tác GUI lẫn **Slash Commands**, hộp thoại `StartupDialog` gợi ý cổng TCP trống (`5000–5020`), chế độ phiên sạch (`--no-history`), và đóng gói `.exe` trên Windows.

---

## Cấu trúc dự án

```text
LAN-Chat-and-File-Sharing/
├── app.py                  # Điểm khởi chạy ứng dụng, CLI args, kết nối mạng & GUI
├── config.py               # Hằng số cổng, timeout, buffer, đường dẫn downloads & history
├── core/
│   ├── models.py           # Định nghĩa PeerInfo và dữ liệu cốt lõi
│   └── unread_store.py     # Quản lý bộ đếm tin chưa đọc theo từng peer
├── network/
│   ├── protocol.py         # Đóng gói & phân tách bản tin UDP/TCP (framing & sanitize)
│   ├── udp_sender.py       # Luồng phát UDP broadcast HELLO theo chu kỳ 3s
│   ├── udp_receiver.py     # Luồng lắng nghe UDP & ReaperThread dọn peer quá hạn 10s
│   ├── tcp_sender.py       # Kết nối TCP chủ động, gửi tin nhắn & BYE
│   ├── tcp_receiver.py     # TCPServer & luồng nhận theo từng peer (framing + nhận file)
│   └── file_sender.py      # FileSenderThread gửi file bất đồng bộ theo khối 64 KB
├── gui/
│   ├── startup_dialog.py   # Hộp thoại chọn tên, quét cổng trống 5000–5020, clean session
│   ├── main_window.py      # Cửa sổ chính, xử lý chat, file, slash commands & theme
│   ├── theme.py            # Bảng màu Light/Dark & stylesheet PyQt6
│   ├── icons.py            # Tài nguyên icon giao diện
│   └── widgets/            # Các widget: chat bubble, composer, command popup, video player...
├── tests/
│   ├── auto/               # 64 test cases tự động (unittest + PyQt6 offscreen)
│   ├── manual/             # Script test tay không ngắt gõ phím (manual_typing_test.py)
│   └── test_reports/       # Báo cáo kết quả kiểm thử
├── docs/
│   ├── Tester/             # Danh sách Test Cases chi tiết (Test_Cases.md)
│   └── wireshark/          # Thư mục lưu ảnh chụp Wireshark
├── assets/                 # Icon ứng dụng (app_icon.ico)
├── scripts/                # Script hỗ trợ (generate_icon.py)
├── build_exe.ps1           # Script PowerShell đóng gói LANChat.exe trên Windows
├── LANChat.spec            # Cấu hình PyInstaller (--onedir --windowed)
└── requirements.txt        # Thư viện phụ thuộc (PyQt6>=6.5.0)
```

---

## Yêu cầu hệ thống & Cài đặt

- **Python:** `3.10` trở lên (đã kiểm thử ổn định trên Python `3.12`).
- **Thư viện:** `PyQt6>=6.5.0` (khai báo trong [requirements.txt](requirements.txt)).

### Windows (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Linux / macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

---

## Hướng dẫn chạy ứng dụng

### Cách 1 — Chạy qua hộp thoại khởi chạy (khuyên dùng)

```bash
python app.py
```

- Mở hộp thoại `StartupDialog` để nhập/chọn nhanh **Username**, tự động gợi ý **TCP Port** trống bắt đầu từ `5000`, hiển thị các cổng đang bận trong dải `5000–5020` và tùy chọn **Không lưu lịch sử phiên này** (clean session).
- Có thể mở nhiều cửa sổ đồng thời trên cùng 1 máy tính (mỗi cửa sổ tự gợi ý cổng trống tiếp theo).

### Cách 2 — Chạy thẳng qua dòng lệnh (CLI)

Truyền đủ `--name` và `--port` để bỏ qua hộp thoại khởi chạy:

```bash
python app.py --name Alice --port 5001
python app.py --name Bob --port 5002
```

**Danh sách tham số dòng lệnh:**

| Tham số | Mặc định | Mô tả |
|---|---|---|
| `--name` | `None` (mở hộp thoại) | Tên hiển thị của peer (không được rỗng hoặc chỉ chứa khoảng trắng) |
| `--port` | Tự chọn từ `5000` | Cổng TCP lắng nghe (`1–65535`) |
| `--broadcast` | `255.255.255.255` | Địa chỉ đích gửi gói UDP broadcast |
| `--no-history` | `False` | Chạy phiên sạch: không tải lịch sử cũ và không lưu tin nhắn mới |

> **Mẹo chạy nhiều instance khi máy không kết nối Wi-Fi/LAN:** thêm `--broadcast 127.255.255.255` ở các terminal để UDP broadcast đi qua loopback cục bộ.

### Cách 3 — Chạy trên 2+ máy qua LAN / Wi-Fi

- Kết nối các máy vào cùng một mạng Wi-Fi hoặc Mobile Hotspot.
- Cho phép Python (hoặc `LANChat.exe`) đi qua **Windows Firewall** (mở lưu lượng UDP cổng `9999` và TCP cổng `5000+`), nếu không các gói UDP broadcast sẽ bị chặn.
- Chạy ứng dụng trên từng máy (trên hai máy khác nhau đều có thể dùng cùng cổng TCP mặc định `5000`).

### Cách 4 — Đóng gói file `.exe` & Tạo Shortcut (Windows)

```powershell
# Chỉ đóng gói ra dist/LANChat/LANChat.exe
.\build_exe.ps1

# Đóng gói kèm tạo Shortcut "LAN Chat" ngoài Desktop
.\build_exe.ps1 -CreateShortcut
```

- File thực thi nằm tại `dist\LANChat\LANChat.exe` (chế độ `--onedir --windowed` không hiện cửa sổ terminal; nhấp đúp nhiều lần vào Shortcut để mở nhiều cửa sổ song song).
- Tệp nhận về mặc định lưu tại `dist\LANChat\downloads\` (hoặc `downloads/` ở thư mục gốc khi chạy từ mã nguồn; tự động chuyển sang `~\Downloads\LANChat` nếu thư mục ứng dụng không có quyền ghi).

---

## Các lệnh nhanh (Slash Commands)

Trong khung nhập tin nhắn (hoặc thanh lệnh ở màn hình chào mừng), văn bản thường sẽ được gửi làm tin nhắn cho peer hiện tại; văn bản bắt đầu bằng `/` là lệnh:

| Lệnh | Mô tả |
|---|---|
| `/list` | Hiển thị danh sách người dùng đang trực tuyến |
| `/chat <tên>` | Mở khung trò chuyện với peer theo tên |
| `/send [đường_dẫn]` | Gửi tệp cho đối tác hiện tại (bỏ trống đường dẫn để mở hộp thoại chọn file) |
| `/leave` | Đóng cuộc trò chuyện hiện tại và quay lại màn hình chờ |
| `/status <online\|away>` | Đổi trạng thái trực tuyến (phát qua UDP broadcast) |
| `/help` | Hiển thị danh sách lệnh nhanh |
| `/quit` | Đóng ứng dụng an toàn |

---

## Hướng dẫn kiểm thử (Testing)

### 1. Kiểm thử tự động (64 test cases — `unittest`)

Chạy toàn bộ bộ test tự động trong [tests/auto/](tests/auto/) (các bài test GUI tự động dùng `QT_QPA_PLATFORM=offscreen`):

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests/auto -v
```

*(Hoặc `python -m unittest discover -s tests/auto -v` nếu đã kích hoạt môi trường ảo).*

Chạy riêng một tệp test cụ thể:

```powershell
.\.venv\Scripts\python.exe -m unittest tests/auto/test_protocol.py -v
```

| Tệp kiểm thử | Số lượng | Phạm vi kiểm tra |
|---|---:|---|
| [tests/auto/test_protocol.py](tests/auto/test_protocol.py) | 13 | UDP/TCP packing & parsing, coalescing/fragmentation, header fuzzing, chống DoS |
| [tests/auto/test_udp_cli.py](tests/auto/test_udp_cli.py) | 12 | Chu kỳ UDP `3s`, lọc self-hello, reaper `10s`, status `away`, CLI args, race condition |
| [tests/auto/test_tcp_chat.py](tests/auto/test_tcp_chat.py) | 7 | Burst 50 tin đúng thứ tự, chat 2 chiều full-duplex, mesh 3 peer, đổi cổng giữa phiên, stress 500 tin |
| [tests/auto/test_file_transfer.py](tests/auto/test_file_transfer.py) | 16 | Truyền `.txt/.png/.zip` & file `50 MB` song song chat, kiểm SHA-256, chống path traversal, xóa file dở |
| [tests/auto/test_app_gui.py](tests/auto/test_app_gui.py) | 10 | Đụng cổng không phát ghost broadcast, không ngắt khi đang gõ, slash commands, XSS/HTML safety, inline video player |
| [tests/auto/test_startup_dialog.py](tests/auto/test_startup_dialog.py) | 6 | Hộp thoại khởi chạy, quét cổng `5000–5020`, chế độ phiên sạch không lưu lịch sử |
| **Tổng cộng** | **64** | **Toàn bộ chạy độc lập không cần mạng LAN thật** |

### 2. Kiểm thử thủ công không ngắt khi đang gõ phím (1 máy)

Script [tests/manual/manual_typing_test.py](tests/manual/manual_typing_test.py) giả lập 2 peer `Bob` và `Charlie` có `TCPServer` thật để kiểm chứng việc nhận tin từ đối tác hiện tại và peer khác trong khi người dùng đang gõ liên tục:

```powershell
# Terminal 1: Mở ứng dụng với tên Alice ở cổng 5001
.\.venv\Scripts\python.exe app.py --name Alice --port 5001

# Terminal 2: Chạy script giả lập bơm tin nhắn
.\.venv\Scripts\python.exe tests\manual\manual_typing_test.py --target-port 5001
```

### 3. Danh mục kiểm thử nhanh trên 2 máy / nhiều cửa sổ

- **UDP Discovery & Status:** Mở 2 instance, xác nhận phát hiện nhau trong `≤ 3s`; đổi `/status away` và kiểm tra cập nhật trên peer kia; tắt 1 instance và xác nhận bị gỡ khỏi danh sách sau `~10s`.
- **TCP Chat & Unread:** Gửi tin nhắn hai chiều liên tục; khi peer B đang chat với C mà A nhắn tới thì B hiện badge chưa đọc + toast; bấm sang A sẽ hiển thị đủ tin chưa đọc.
- **File Transfer & Error Handling:** Gửi file lớn và vẫn nhắn tin bình thường trong lúc đang truyền; kiểm tra file nhận trong `downloads/` toàn vẹn; ngắt kết nối giữa chừng hoặc truyền đường dẫn không tồn tại phải báo lỗi gọn và xóa file dở.

Tham khảo chi tiết đặc tả và kết quả kiểm thử tại:
- [docs/Tester/Test_Cases.md](docs/Tester/Test_Cases.md)
- [tests/test_reports/Auto_Test_Report.md](tests/test_reports/Auto_Test_Report.md)
- [tests/test_reports/test_report_28_11_Hưng.md](tests/test_reports/test_report_28_11_Hưng.md)

---

## Kiểm chứng gói tin với Wireshark

- **Giao diện bắt gói:** Chọn card **Wi-Fi / Ethernet** khi chạy trên 2+ máy trong LAN; chọn **Adapter for loopback traffic capture** khi chạy nhiều instance trên cùng 1 máy (kèm `--broadcast 127.255.255.255` nếu offline).
- **Bộ lọc (Display Filters):**
  - Gói tin UDP Discovery (`HELLO|<name>|<tcp_port>|<status>`): `udp.port == 9999`
  - Bắt tay 3 bước TCP (`SYN`, `SYN-ACK`, `ACK`) & khung tin nhắn/file: `tcp.port == 5000` (hoặc cổng TCP của peer đang kết nối)
- Ảnh chụp minh họa và chú thích được lưu trong thư mục [docs/wireshark/](docs/wireshark/).
