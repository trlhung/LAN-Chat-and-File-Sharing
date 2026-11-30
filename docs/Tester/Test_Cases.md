# Bộ Test Cases Kiểm Thử Toàn Diện — P2P LAN Chat & File Sharing

> **Ngày lập:** 28/11/2026  
> **Đối tượng kiểm thử:** Ứng dụng P2P LAN Chat & File Sharing (`Python Native Socket API` + `PyQt6`)  
> **Tài liệu đối chiếu:**  
> - Tài liệu tham chiếu: [LAN_Chat_Socket_Project.docx.pdf](../../LAN_Chat_Socket_Project.docx.pdf), [PLAN/BUGS.md](../../PLAN/BUGS.md), [PLAN/implementation_plan.md](../../PLAN/implementation_plan.md), [PLAN/implementation_notes.md](../../PLAN/implementation_notes.md)  
> - **Báo cáo chạy Auto mới nhất:** [Auto_Test_Report.md](../../tests/test_reports/Auto_Test_Report.md) (**56/56** test tự động trong `tests/auto/` đã thực thi sau fix — **56 ✅ Pass**, **0 ❌ Fail**, 0 Error) · **Báo cáo tổng hợp 28/11 (Hưng):** [test_report_28_11_Hưng.md](../../tests/test_reports/test_report_28_11_Hưng.md) · Script hỗ trợ test tay 1 máy: [manual_typing_test.py](../../tests/manual/manual_typing_test.py)  
> - Cấu hình mặc định (`config.py`): UDP Discovery Port `9999`, TCP Default Port `5000`, `BROADCAST_INTERVAL = 3.0s`, `PEER_TIMEOUT = 10.0s`, `REAPER_INTERVAL = 1.0s`, `TCP_SOCK_TIMEOUT = 2.0s`, `CHUNK_SIZE = 65536` (64 KB), `DOWNLOAD_DIR = downloads/`

---

## Mục lục

1. [Tổng quan, Chiến lược Phối hợp & Chuẩn bị Môi trường](#1-tổng-quan-chiến-lược-phối-hợp--chuẩn-bị-môi-trường)
   - [1.1 Quy ước Ký hiệu & Hình thức Thực thi](#11-quy-ước-ký-hiệu--hình-thức-thực-thi)
   - [1.2 Thống kê Số lượng Test Cases theo Hình thức](#12-thống-kê-số-lượng-test-cases-theo-hình-thức)
   - [1.3 Hướng dẫn Thiết lập Môi trường Test](#13-hướng-dẫn-thiết-lập-môi-trường-test)
   - [1.4 Chiến lược Phối hợp Chạy Test (Auto + Hybrid + Manual)](#14-chiến-lược-phối-hợp-chạy-test-auto--hybrid--manual)
2. [PHẦN 1: Test Cases Kiểm tra Trực tiếp Yêu cầu Thuộc Brief (`TC-BRF-001` → `TC-BRF-055`)](#2-phần-1-test-cases-kiểm-tra-trực-tiếp-yêu-cầu-thuộc-brief)
   - [1.1 Peer Discovery qua UDP (`TC-BRF-001` → `TC-BRF-010`)](#11-peer-discovery-qua-udp)
   - [1.2 Trạng thái Online / Away qua UDP (`TC-BRF-011` → `TC-BRF-015`)](#12-trạng-thái-online--away-qua-udp)
   - [1.3 Chat qua TCP, Đa kết nối & Unread Count (`TC-BRF-016` → `TC-BRF-028`)](#13-chat-qua-tcp-đa-kết-nối--unread-count)
   - [1.4 Truyền File qua TCP & Chạy Song song với Chat (`TC-BRF-029` → `TC-BRF-038`)](#14-truyền-file-qua-tcp--chạy-song-song-với-chat)
   - [1.5 Thiết kế Giao thức & Message Framing (`TC-BRF-039` → `TC-BRF-044`)](#15-thiết-kế-giao-thức--message-framing)
   - [1.6 Xử lý Lỗi & Ổn định theo Brief (`TC-BRF-045` → `TC-BRF-050`)](#16-xử-lý-lỗi--ổn-định-theo-brief)
   - [1.7 Wireshark, Deliverables & Tiện ích GUI ánh xạ Lệnh Brief (`TC-BRF-051` → `TC-BRF-055`)](#17-wireshark-deliverables--tiện-ích-gui-ánh-xạ-lệnh-brief)
3. [PHẦN 2: Edge Cases & Thao tác Gây lỗi Hệ thống (`TC-EDG-001` → `TC-EDG-070`)](#3-phần-2-edge-cases--thao-tác-gây-lỗi-hệ-thống)
   - [2.1 Khởi chạy, Tham số CLI, Xung đột Cổng & Môi trường Mạng (`TC-EDG-001` → `TC-EDG-011`)](#21-khởi-chạy-tham-số-cli-xung-đột-cổng--môi-trường-mạng)
   - [2.2 Gói tin Bẩn, Fuzzing Giao thức & An toàn Frame TCP/UDP (`TC-EDG-012` → `TC-EDG-025`)](#22-gói-tin-bẩn-fuzzing-giao-thức--an-toàn-frame-tcpudp)
   - [2.3 Đa luồng, Race Condition & Trạng thái Bất đồng bộ (`TC-EDG-026` → `TC-EDG-035`)](#23-đa-luồng-race-condition--trạng-thái-bất-đồng-bộ)
   - [2.4 Edge Cases Truyền File & Hệ thống Tập tin (`TC-EDG-036` → `TC-EDG-049`)](#24-edge-cases-truyền-file--hệ-thống-tập-tin)
   - [2.5 Edge Cases Nội dung Tin nhắn, Composer & HTML Rendering (`TC-EDG-050` → `TC-EDG-057`)](#25-edge-cases-nội-dung-tin-nhắn-composer--html-rendering)
   - [2.6 Edge Cases GUI, Kéo-thả, Toast, Scroll, Resize & Vòng đời App (`TC-EDG-058` → `TC-EDG-070`)](#26-edge-cases-gui-kéo-thả-toast-scroll-resize--vòng-đời-app)
4. [PHẦN 3: Ma trận Truy vết & Phân nhóm Thực thi](#4-phần-3-ma-trận-truy-vết--phân-nhóm-thực-thi)
   - [4.1 Đối chiếu Yêu cầu & Tiêu chí Chấm điểm (Assignment Brief Rubric)](#41-đối-chiếu-yêu-cầu--tiêu-chí-chấm-điểm-assignment-brief-rubric)
   - [4.2 Đối chiếu Toàn bộ Bugs trong `PLAN/BUGS.md`](#42-đối-chiếu-toàn-bộ-bugs-trong-planbugsmd)
   - [4.3 Phân nhóm Thực thi Nhanh: Auto / Hybrid / Manual](#43-phân-nhóm-thực-thi-nhanh-auto--hybrid--manual)

---

## 1. Tổng quan, Chiến lược Phối hợp & Chuẩn bị Môi trường

### 1.1 Quy ước Ký hiệu & Hình thức Thực thi

- **Độ ưu tiên:**
  - `P0` — Blocker / Yêu cầu cốt lõi bắt buộc của Brief (Rubric trọng số chính).
  - `P1` — High (lỗi nghiêm trọng hoặc luồng chính quan trọng).
  - `P2` — Medium (edge case phổ biến, bảo vệ protocol, hiệu năng).
  - `P3` — Low (UX, hiển thị biên, trường hợp ít gặp).
- **Hình thức thực thi (Execution Mode):**
  - `🤖 Auto` — Chạy tự động hoàn toàn bằng `unittest` (`.\.venv\Scripts\python.exe -m unittest discover -s tests -v`) / script Python (socket thô, loopback, unit/integration test). Phù hợp cho kiểm thử byte-level framing, fuzzing, biên kích thước, đa luồng và regression test.
  - `🖐️ Manual` — Chạy tay trực tiếp trên GUI PyQt6, mạng LAN/Wi-Fi thật hoặc Wireshark. Phù hợp cho kiểm thử trải nghiệm người dùng, kéo-thả, bố cục, cảm nhận lag và thiết bị vật lý.
  - `🔀 Hybrid` — Phối hợp cả hai: dùng script tự động bơm gói tin / giả lập tải / unit test logic nền, kết hợp quan sát và xác minh hiển thị thực tế trên GUI hoặc kiểm chứng chéo hai đầu.
- **Trạng thái thực thi (cột `Kết quả`):** `⬜` Chưa test | `✅ Pass` | `❌ Fail` | `⚠️ Blocked` *(Nhóm Auto & Kết quả ngày 28/11 đã cập nhật theo [Auto_Test_Report.md](../../tests/test_reports/Auto_Test_Report.md) và [test_report_28_11_Hưng.md](../../tests/test_reports/test_report_28_11_Hưng.md)).*
- **Cột Liên kết Brief / Bug:** Tham chiếu mục trong `LAN_Chat_Socket_Project.docx.pdf`, mã lỗi `BUG-01`..`BUG-22` trong `PLAN/BUGS.md`, hoặc ghi chú `[Phát hiện mới]` cho các rủi ro tìm thấy khi rà soát mã nguồn.

### 1.2 Thống kê Số lượng Test Cases theo Hình thức

| Phần | Nhóm kiểm thử | Dải mã TC | Tổng | 🤖 Auto | 🖐️ Manual | 🔀 Hybrid |
|---|---|---|---:|---:|---:|---:|
| **Phần 1 (Brief)** | 1.1 Peer Discovery qua UDP | `TC-BRF-001` → `TC-BRF-010` | 10 | 3 | 5 | 2 |
| **Phần 1 (Brief)** | 1.2 Trạng thái Online / Away qua UDP | `TC-BRF-011` → `TC-BRF-015` | 5 | 1 | 2 | 2 |
| **Phần 1 (Brief)** | 1.3 Chat qua TCP, Đa kết nối & Unread Count | `TC-BRF-016` → `TC-BRF-028` | 13 | 4 | 6 | 3 |
| **Phần 1 (Brief)** | 1.4 Truyền File qua TCP & Chạy Song song với Chat | `TC-BRF-029` → `TC-BRF-038` | 10 | 4 | 6 | 0 |
| **Phần 1 (Brief)** | 1.5 Thiết kế Giao thức & Message Framing | `TC-BRF-039` → `TC-BRF-044` | 6 | 6 | 0 | 0 |
| **Phần 1 (Brief)** | 1.6 Xử lý Lỗi & Ổn định theo Brief | `TC-BRF-045` → `TC-BRF-050` | 6 | 2 | 2 | 2 |
| **Phần 1 (Brief)** | 1.7 Wireshark, Deliverables & Tiện ích GUI | `TC-BRF-051` → `TC-BRF-055` | 5 | 0 | 5 | 0 |
| *Tổng Phần 1* | | | **55** | **20** | **26** | **9** |
| **Phần 2 (Edge)** | 2.1 Khởi chạy, CLI, Cổng & Môi trường Mạng | `TC-EDG-001` → `TC-EDG-011` | 11 | 5 | 3 | 3 |
| **Phần 2 (Edge)** | 2.2 Gói tin Bẩn, Fuzzing & An toàn Frame | `TC-EDG-012` → `TC-EDG-025` | 14 | 12 | 0 | 2 |
| **Phần 2 (Edge)** | 2.3 Đa luồng, Race Condition & Bất đồng bộ | `TC-EDG-026` → `TC-EDG-035` | 10 | 4 | 2 | 4 |
| **Phần 2 (Edge)** | 2.4 Edge Cases Truyền File & Hệ thống Tập tin | `TC-EDG-036` → `TC-EDG-049` | 14 | 6 | 5 | 3 |
| **Phần 2 (Edge)** | 2.5 Nội dung Tin nhắn, Composer & HTML | `TC-EDG-050` → `TC-EDG-057` | 8 | 1 | 4 | 3 |
| **Phần 2 (Edge)** | 2.6 GUI, Kéo-thả, Toast, Scroll & Vòng đời App | `TC-EDG-058` → `TC-EDG-070` | 13 | 0 | 10 | 3 |
| *Tổng Phần 2* | | | **70** | **28** | **24** | **18** |
| **Tổng cộng** | | | **125** | **48** | **50** | **27** |

### 1.3 Hướng dẫn Thiết lập Môi trường Test

1. **Chạy nhiều instance trên 1 máy (Loopback / Localhost):**
   ```powershell
   # Terminal 1
   python app.py --name Alice --port 5001
   # Terminal 2
   python app.py --name Bob --port 5002
   # Terminal 3
   python app.py --name Charlie --port 5003
   ```
2. **Chạy trên 2+ máy thực tế cùng Wi-Fi / LAN:**
   - Kết nối các máy vào cùng một mạng Wi-Fi hoặc Mobile Hotspot (tắt chế độ AP/Client Isolation nếu dùng router công cộng).
   - Cho phép `python.exe` qua **Windows Defender Firewall** trên cả Private và Public network.
   - Máy 1: `python app.py --name Alice --port 5000`
   - Máy 2: `python app.py --name Bob --port 5000`
3. **Kiểm tra toàn vẹn file (SHA-256) và tạo file test dung lượng lớn:**
   ```powershell
   # Kiểm tra SHA-256 trên Windows PowerShell
   Get-FileHash -Algorithm SHA256 .\source_file.bin
   Get-FileHash -Algorithm SHA256 .\downloads\source_file.bin

   # Tạo file test rỗng 0B, 64KB, 50MB, 500MB nhanh trên Windows
   fsutil file createnew test_0b.bin 0
   fsutil file createnew test_64kb.bin 65536
   fsutil file createnew test_50mb.bin 52428800
   fsutil file createnew test_500mb.bin 524288000
   ```
4. **Bộ lọc Wireshark:**
   - UDP Discovery: `udp.port == 9999`
   - TCP Chat & File Transfer: `tcp.port == 5000` (hoặc `tcp.port == 5001 || tcp.port == 5002` khi test local). Lưu ý chọn card `Adapter for loopback traffic capture` nếu test trên 1 máy.
5. **Snippet Python giả lập gói UDP/TCP thô (dùng cho `🤖 Auto` và `🔀 Hybrid`):**
   ```python
   # Ví dụ gửi UDP datagram thô tới port 9999
   import socket
   s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
   s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
   s.sendto(b"HELLO|RoguePeer|5099|online", ("127.0.0.1", 9999))

   # Ví dụ gửi TCP raw frame (test coalescing / fragmentation / fuzzing)
   c = socket.create_connection(("127.0.0.1", 5001), timeout=3)
   c.sendall(b"MSG|Bob|2\nhiMSG|Bob|3\nbye")  # 2 frame dính liền nhau
   c.close()
   ```

### 1.4 Chiến lược Phối hợp Chạy Test (Auto + Hybrid + Manual)

Để tối ưu thời gian kiểm thử mà vẫn bắt sạch lỗi kỹ thuật và UX, thực hiện theo 3 vòng phối hợp:

1. **Vòng 1 — Regression Tự động (52 cases trong `tests/auto/` — Đã thực thi sau fix: 52 ✅ Pass / 0 ❌ Fail):**
   - Đã triển khai trong thư mục `tests/auto/` bằng thư viện chuẩn `unittest` (`.\.venv\Scripts\python.exe -m unittest discover -s tests -v`) ở tầng `network/`, `app.py` (CLI + port-conflict lifecycle) và GUI offscreen (`tests/auto/test_app_gui.py`).
   - Xem chi tiết từng case tại [Auto_Test_Report.md](../../tests/test_reports/Auto_Test_Report.md) và báo cáo tổng hợp [test_report_28_11_Hưng.md](../../tests/test_reports/test_report_28_11_Hưng.md). Dùng thêm `tests/manual/manual_typing_test.py` khi cần test tay `TC-BRF-022`/`023` trên 1 máy.
2. **Vòng 2 — Kiểm chứng Phối hợp & Smoke Test GUI (`🔀 Hybrid` + các case `🖐️ Manual` P0/P1):**
   - Bật app thật + dùng script Python làm peer giả lập để bơm nhanh 100+ tin nhắn, tạo race condition unread, gửi gói HTML/URL `&`, gửi `FILE_START` đè hoặc ngắt socket ở 50% rồi kiểm tra trực tiếp phản hồi trên GUI PyQt6.
   - Chạy tay các thao tác tương tác trọng tâm: đang gõ khi có tin tới, đổi chat lúc đang gửi file, kéo-thả file/thư mục, popup Emoji, Light/Dark mode.
3. **Vòng 3 — Nghiệm thu Mạng Thật & Deliverables (`🖐️ Manual` trên 2–3 máy):**
   - Thực thi trên ít nhất 2 máy tính thật qua Wi-Fi/Hotspot (có test máy cài VPN/VMware nếu có), ngắt Wi-Fi đột ngột, và bắt ảnh chụp **Wireshark** (UDP Broadcast `9999` + TCP 3-way handshake) phục vụ báo cáo và demo 10 phút.

---

## 2. PHẦN 1: Test Cases Kiểm tra Trực tiếp Yêu cầu Thuộc Brief

### 1.1 Peer Discovery qua UDP

> **Phân bổ nhóm:** 3 🤖 Auto · 5 🖐️ Manual · 2 🔀 Hybrid

| Mã TC | Ưu tiên | Hình thức | Tên Test Case | Điều kiện tiên quyết | Các bước thực hiện | Kết quả mong đợi (Expected Result) | Liên kết Brief / Bug | Kết quả |
|---|---|---|---|---|---|---|---|---|
| `TC-BRF-001` | P0 | 🖐️ Manual | Khởi động lắng nghe đúng cổng TCP & UDP mặc định | Cổng TCP `5000` và UDP `9999` đang rảnh | 1. Chạy `python app.py --name Alice --port 5000`.<br>2. Mở ngăn `Log` và kiểm tra thông tin trên `WelcomeView` và `ProfileCard`. | - Giao diện hiển thị tên `Alice`, địa chỉ `<LAN_IP>:5000`, `UDP Discovery: 9999`.<br>- Nhật ký ghi `"Ứng dụng đã khởi động thành công. Lắng nghe TCP tại ...:5000 (UDP Discovery: 9999)"`. | Brief §3.1, §4.2 | ✅ Pass |
| `TC-BRF-002` | P0 | 🤖 Auto | Phát gói tin UDP Broadcast định kỳ 3 giây | Cổng UDP test rảnh (hoặc dùng `udp_port` cấu hình trong test) | 1. Khởi tạo `UDPBroadcaster(name="Alice", tcp_port=5001)` cùng 1 socket UDP listener lắng nghe trong 10 giây.<br>2. Đo khoảng thời gian giữa các datagram nhận được. | - Nhận được tối thiểu 3 datagram `HELLO\|Alice\|5001\|online`.<br>- Khoảng cách giữa các gói xấp xỉ `3.0 giây` (`config.BROADCAST_INTERVAL`). | Brief §3.1 (`3s`) | ✅ Pass |
| `TC-BRF-003` | P0 | 🔀 Hybrid | Tự động phát hiện peer mới & hiển thị đủ thông tin | Alice (`5001`) đang mở GUI | 1. Chạy instance Bob hoặc script phát `HELLO\|Bob\|5002\|online` mỗi 3s.<br>2. Quan sát sidebar của Alice trong vòng ≤3 giây. | - Alice thấy `Bob` xuất hiện trong `ĐANG TRỰC TUYẾN (1)` với tên, IP, TCP port `5002`, chấm `Online`.<br>- Nếu chạy 2 app GUI: Bob cũng thấy Alice ở port `5001`. | Brief §3.1 | ✅ Pass |
| `TC-BRF-004` | P0 | 🤖 Auto | Lọc bỏ gói `HELLO` của chính mình | Môi trường test `UDPListener` + `UDPBroadcaster` | 1. Chạy `UDPListener(my_name="Alice", ...)` và `UDPBroadcaster(name="Alice", tcp_port=5001)` trong 6 giây.<br>2. Kiểm tra `listener.peers` và callback `on_peer_updated`. | - `listener.peers` rỗng (`"Alice" not in listener.peers`), callback `on_peer_updated` không được gọi cho chính mình. | Brief §3.1; `BUG-05` | ✅ Pass |
| `TC-BRF-005` | P0 | 🖐️ Manual | Thông báo khi có user mới online | Alice đang mở, chưa có Bob | 1. Bật Bob (`--name Bob --port 5002`).<br>2. Kiểm tra Toast góc trên phải và ngăn `Log` bên phía Alice. | - Hiện Toast `"Thiết bị mới trực tuyến: Bob (<ip>:5002)"`.<br>- Ngăn `Log` ghi `"Phát hiện peer mới: Bob [<ip>:5002] (online)"`. | Brief §3.1 | ✅ Pass |
| `TC-BRF-006` | P0 | 🤖 Auto | Timeout xóa peer sau 10 giây không nhận heartbeat | Môi trường test `UDPListener` (hoặc inject `PeerInfo` có `last_seen` lùi >10s) | 1. Gửi 1 gói `HELLO\|Bob\|5002\|online` tới `UDPListener`.<br>2. Ngừng gửi và đợi `>10.5s` (hoặc kiểm tra `reaper_check()` tại `t+9.5s` và `t+10.5s`). | - Trước 10s: `Bob` vẫn nằm trong `listener.peers`.<br>- Sau `>10s`: `Bob` bị xóa khỏi `listener.peers` và callback `on_peer_offline("Bob")` được gọi. | Brief §3.1 (`10s`) | ✅ Pass |
| `TC-BRF-007` | P0 | 🖐️ Manual | Thông báo khi có user offline do timeout | Tiếp theo `TC-BRF-006` trên GUI Alice khi Bob tắt đột ngột và quá ngưỡng 10s | 1. Quan sát UI và ngăn `Log` của Alice ngay lúc Bob bị xóa khỏi danh sách. | - Hiện Toast cảnh báo `"Peer ngoại tuyến: Bob không còn phản hồi trong mạng LAN."`<br>- Ngăn `Log` ghi `"Peer 'Bob' đã offline (quá 10s không có heartbeat)."`. | Brief §3.1 | ✅ Pass |
| `TC-BRF-008` | P0 | 🖐️ Manual | Peer quay lại online sau khi đã bị timeout | Bob đã bị xóa khỏi danh sách của Alice sau 10s | 1. Khởi chạy lại Bob (`--name Bob --port 5002`).<br>2. Quan sát phía Alice trong vòng ≤3 giây (cả trường hợp đang mở sẵn khung chat cũ với Bob). | - Bob xuất hiện lại ở sidebar với chấm `Online`, Toast + Log báo online.<br>- Nếu Alice đang mở sẵn khung chat cũ với Bob, `OfflineBanner` ẩn đi và ô nhập tin nhắn mở khóa lại. | Brief §3.1 | ✅ Pass |
| `TC-BRF-009` | P0 | 🔀 Hybrid | Discovery giữa 2+ instance trên cùng 1 máy | Chạy trên 1 máy Windows/Linux | 1. Chạy `python app.py --name Alice --port 5001` và `--name Bob --port 5002` (hoặc chạy harness 2 `UDPListener` cùng bind port 9999 với `SO_REUSEADDR`). | - Cả 2 instance cùng bind được UDP `9999` và phát hiện thấy nhau đầy đủ. | Brief §9 | ✅ Pass |
| `TC-BRF-010` | P0 | 🖐️ Manual | Discovery trên 2+ máy tính thực tế qua Wi-Fi/LAN | 3 máy A, B, C cùng Wi-Fi/Hotspot, đã mở Firewall cho Python | 1. Chạy app trên cả 3 máy với `--name A`, `--name B`, `--name C` (cùng `--port 5000`).<br>2. Chờ 5 giây. | - Mỗi máy hiển thị đủ 2 peer còn lại (`ĐANG TRỰC TUYẾN (2)`) với đúng địa chỉ IP LAN thực của từng máy. | Brief §7.4, §8; `BUG-12` | ⬜ *(Chờ test 2+ máy)* |

---

### 1.2 Trạng thái Online / Away qua UDP

> **Phân bổ nhóm:** 1 🤖 Auto · 2 🖐️ Manual · 2 🔀 Hybrid

| Mã TC | Ưu tiên | Hình thức | Tên Test Case | Điều kiện tiên quyết | Các bước thực hiện | Kết quả mong đợi (Expected Result) | Liên kết Brief / Bug | Kết quả |
|---|---|---|---|---|---|---|---|---|
| `TC-BRF-011` | P0 | 🖐️ Manual | Trạng thái mặc định khi khởi động là `Online` | Mở mới app Alice và Bob | 1. Quan sát `ProfileCard` của Alice.<br>2. Quan sát thẻ của Alice trên sidebar của Bob. | - `combo_status` mặc định là `Online`, chấm xanh lá trên avatar.<br>- Phía Bob thấy chấm xanh lá ở thẻ Alice và chữ `Online` trên Chat Header khi chọn Alice. | Brief §3.2 | ✅ Pass |
| `TC-BRF-012` | P0 | 🔀 Hybrid | Đổi trạng thái `Online → Away` phát broadcast ngay lập tức | Alice và Bob đang thấy nhau (hoặc Alice + script listener UDP) | 1. Ở Alice, đổi dropdown trạng thái từ `Online` sang `Away`.<br>2. Quan sát phía Bob/listener trong ≤1 giây và trong log của Alice. | - Avatar Alice đổi sang chấm vàng/cam; Log ghi `"Trạng thái cá nhân được đổi thành: AWAY"`.<br>- Gói `HELLO\|Alice\|<port>\|away` phát ra ngay không đợi hết 3s; Bob cập nhật chấm vàng `Away` ở sidebar và pill `Away` trên Chat Header. | Brief §3.2 | ✅ Pass |
| `TC-BRF-013` | P0 | 🖐️ Manual | Đổi trạng thái `Away → Online` | Alice đang ở trạng thái `Away` | 1. Ở Alice, đổi dropdown trạng thái từ `Away` về `Online`.<br>2. Quan sát phía Bob. | - Avatar và pill trạng thái của Alice bên máy Bob chuyển ngay về `Online` (chấm xanh). | Brief §3.2 | ✅ Pass |
| `TC-BRF-014` | P1 | 🤖 Auto | Duy trì trạng thái `Away` qua các chu kỳ heartbeat | Unit/Integration test `UDPBroadcaster` | 1. Tạo `UDPBroadcaster`, gọi `set_status("away")`.<br>2. Đợi 7 giây (>2 chu kỳ broadcast) và thu thập toàn bộ datagram phát ra. | - Mọi gói `HELLO` định kỳ kế tiếp đều giữ nguyên `HELLO\|Alice\|<port>\|away`, không tự reset về `online`. | Brief §3.2 | ✅ Pass |
| `TC-BRF-015` | P1 | 🔀 Hybrid | Vẫn chat và gửi file được khi đang ở trạng thái `Away` | Alice ở trạng thái `Away`, Bob ở trạng thái `Online` | 1. Alice gửi tin nhắn cho Bob.<br>2. Bob mở chat với Alice, gửi lại tin nhắn và 1 file nhỏ (có thể dùng script cho Bob nếu chạy 1 máy). | - Cả tin nhắn và file vẫn truyền qua TCP bình thường ở cả hai chiều dù một bên đang `Away`. | Brief §3.2, §3.3 | ✅ Pass |

---

### 1.3 Chat qua TCP, Đa kết nối & Unread Count

> **Phân bổ nhóm:** 4 🤖 Auto · 6 🖐️ Manual · 3 🔀 Hybrid *(Lưu ý: `TC-BRF-022` & `TC-BRF-023` đã pass cả Auto offscreen lẫn Manual 2 chiều với `tests/manual/manual_typing_test.py`)*

| Mã TC | Ưu tiên | Hình thức | Tên Test Case | Điều kiện tiên quyết | Các bước thực hiện | Kết quả mong đợi (Expected Result) | Liên kết Brief / Bug | Kết quả |
|---|---|---|---|---|---|---|---|---|
| `TC-BRF-016` | P0 | 🖐️ Manual | Chọn peer để mở khung chat TCP | Alice và Bob đang online; Alice đang ở `WelcomeView` | 1. Trên Alice, bấm chọn thẻ `Bob` ở sidebar. | - Chuyển từ `WelcomeView` sang màn hình chat với Bob.<br>- Header hiển thị tên `Bob`, địa chỉ `IP:Port`, trạng thái, bật nút `Gửi File` và ô nhập tin nhắn được focus. | Brief §3.3 | ✅ Pass |
| `TC-BRF-017` | P0 | 🔀 Hybrid | Gửi 1 tin nhắn văn bản đơn qua TCP | Alice đang chọn Bob (có thể dùng 2 GUI hoặc Alice + script server) | 1. Gõ `"Xin chào Bob"` và nhấn `Enter` (hoặc bấm nút Gửi).<br>2. Kiểm tra phía Alice và phía Bob. | - Alice hiện bong bóng gửi bên phải kèm timestamp.<br>- Bob nhận ngay `"Xin chào Bob"` trong khung chat (nếu đang mở Alice) hoặc tăng badge unread (nếu đang mở nơi khác). | Brief §3.3 | ✅ Pass |
| `TC-BRF-018` | P0 | 🤖 Auto | Gửi liên tiếp nhiều tin nhắn (mỗi lần 1 tin) đúng thứ tự | Test `TCPSender` ↔ `TCPServer` qua localhost | 1. Dùng `TCPSender` gửi liên tiếp 50 tin nhắn đánh số `"Msg 1"` → `"Msg 50"` tới `TCPServer`. | - `on_message_received` nhận đủ 50 tin theo đúng thứ tự `1 → 50`, không mất tin, không dính chữ. | Brief §3.3 | ✅ Pass |
| `TC-BRF-019` | P0 | 🤖 Auto | Chat 2 chiều thời gian thực (Full-duplex) | 2 cặp `TCPSender` + `TCPServer` A & B | 1. Chạy 2 thread gửi đồng thời qua lại 50 tin A→B và 50 tin B→A. | - Cả 2 server nhận đủ 50 tin từ đối phương, không deadlock, không lỗi socket. | Brief §3.3 | ✅ Pass |
| `TC-BRF-020` | P1 | 🖐️ Manual | Nhập nhiều dòng bằng `Shift+Enter` và gửi bằng `Enter` | Alice đang mở chat với Bob | 1. Gõ `"Dòng 1"`, nhấn `Shift+Enter`, gõ `"Dòng 2"`, nhấn `Shift+Enter`, gõ `"Dòng 3"`.<br>2. Nhấn `Enter`. | - Ô nhập tự giãn chiều cao khi xuống dòng bằng `Shift+Enter` (không gửi sớm).<br>- Khi nhấn `Enter`, gửi nguyên vẹn tin nhắn 3 dòng; phía Bob hiển thị giữ đúng 3 dòng (`<br>`). | Brief §3.3 | ✅ Pass |
| `TC-BRF-021` | P0 | 🤖 Auto | Hỗ trợ UTF-8 (Tiếng Việt có dấu & Emoji) | Test `pack_msg`, `TCPSender` ↔ `TCPServer` | 1. Gửi chuỗi `"Chào buổi sáng ☀️ Tiếng Việt có dấu: ăâđêôơư 🚀✅"` qua TCP.<br>2. Kết hợp kiểm tra chọn nhanh 1 emoji từ `EmojiPickerPopup` trên GUI. | - Chuỗi nhận được ở `on_message_received` khớp chính xác 100% chuỗi gốc qua UTF-8, không mất ký tự cuối. | Brief §5.2 (`utf-8`) | ✅ Pass |
| `TC-BRF-022` | P0 | 🖐️ Manual | Không làm gián đoạn khi người dùng đang gõ (Active Partner) | Alice và Bob đang mở chat của nhau | 1. Trên Alice, gõ dở `"Mình đang viết dở đoạn này"` (chưa nhấn Enter, giữ con trỏ trong ô nhập).<br>2. Trong lúc Alice gõ tiếp, Bob gửi 3 tin nhắn liên tiếp tới Alice (1 máy dùng `tests/manual/manual_typing_test.py`). | - Các tin của Bob hiển thị ngay lập tức trên khung chat phía trên.<br>- Nội dung `"Mình đang viết dở đoạn này"` và vị trí con trỏ của Alice trong `MessageComposer` được giữ nguyên vẹn 100%, không bị xóa hay mất focus. | Brief §4.3, §8 (15%) | ✅ Pass *(Manual qua `manual_typing_test.py` + Auto offscreen)* |
| `TC-BRF-023` | P0 | 🖐️ Manual | Không làm gián đoạn khi đang gõ và có tin từ peer khác | 3 peer Alice, Bob, Charlie online; Alice đang mở chat với Bob | 1. Trên Alice, gõ dở nội dung trong khung chat với Bob.<br>2. Charlie gửi 2 tin nhắn cho Alice (1 máy dùng `tests/manual/manual_typing_test.py`). | - Ô nhập của Alice không bị xóa, không bị nhảy sang cửa sổ chat Charlie.<br>- Sidebar hiển thị badge unread trên thẻ Charlie. | Brief §3.3, §4.3 | ✅ Pass *(Manual qua `manual_typing_test.py` + Auto offscreen)* |
| `TC-BRF-024` | P0 | 🔀 Hybrid | Thông báo & đếm Unread khi nhận tin từ peer không phải current partner | Alice đang ở `WelcomeView` hoặc mở chat Bob; script giả lập Charlie gửi 3 tin TCP | 1. Script Charlie gửi lần lượt 3 tin nhắn tới Alice.<br>2. Quan sát sidebar và Log của Alice (kèm unit test `UnreadStore`). | - Badge đỏ trên thẻ `Charlie` tăng tuần tự `1` → `2` → `3`.<br>- Thẻ `Charlie` tự động đẩy lên đầu danh sách peer; Log ghi số tin unread.<br>- *(Lưu ý kiểm tra `BUG-06`: hiện thiếu preview & toast từ nhánh `app.py`).* | Brief §3.3 | ✅ Pass |
| `TC-BRF-025` | P0 | 🔀 Hybrid | Bấm vào peer có Unread để đọc và xóa bộ đếm | Tiếp theo `TC-BRF-024`, Charlie đang có badge `3` | 1. Alice bấm chọn thẻ `Charlie` ở sidebar (kết hợp assert `UnreadStore.get_and_clear_unread`). | - Khung chat hiển thị đủ 3 tin chưa đọc theo đúng thứ tự; badge đỏ về `0`.<br>- *(Kiểm tra kèm `BUG-06` về timestamp hiển thị của 3 tin).* | Brief §3.3 | ✅ Pass |
| `TC-BRF-026` | P0 | 🖐️ Manual | Chuyển qua lại nhiều cuộc trò chuyện giữ nguyên lịch sử | Alice đã chat qua lại với cả Bob và Charlie | 1. Alice bấm chuyển Bob → Charlie → Bob → Charlie. | - Lịch sử tin nhắn của Bob và Charlie tách biệt hoàn toàn, không bị lẫn lộn hay mất tin khi chuyển qua lại. | Brief §3.3 | ✅ Pass |
| `TC-BRF-027` | P0 | 🤖 Auto | Đa kết nối đồng thời giữa 3+ peers | 3 cặp `TCPSender` + `TCPServer` (A, B, C) | 1. Chạy song song các luồng gửi nhận chéo `A↔B`, `A↔C`, `B↔C` mỗi chiều 30 tin. | - Cả 3 peer gửi nhận chéo nhau ổn định, đủ 180 lượt nhận, không khóa lẫn nhau hay rớt gói. | Brief §5.1, §8 | ✅ Pass |
| `TC-BRF-028` | P3 | 🖐️ Manual | Gom cụm bong bóng tin nhắn liên tiếp cùng người gửi | Alice và Bob đang chat | 1. Bob gửi 3 tin liên tiếp trong vòng 10 giây.<br>2. Sau đó Alice gửi 2 tin liên tiếp. | - Cụm 3 tin của Bob hiển thị avatar ở tin cuối cụm và tên người gửi ở tin đầu cụm; khoảng cách giữa các tin trong cụm thu gọn (`first`/`middle`/`last`). | Brief §3.3 (UX) | ✅ Pass |

---

### 1.4 Truyền File qua TCP & Chạy Song song với Chat

> **Phân bổ nhóm:** 4 🤖 Auto · 6 🖐️ Manual · 0 🔀 Hybrid

| Mã TC | Ưu tiên | Hình thức | Tên Test Case | Điều kiện tiên quyết | Các bước thực hiện | Kết quả mong đợi (Expected Result) | Liên kết Brief / Bug | Kết quả |
|---|---|---|---|---|---|---|---|---|
| `TC-BRF-029` | P0 | 🖐️ Manual | Gửi file bằng nút Đính kèm (biểu tượng kẹp giấy) ở Composer | Alice đang mở chat với Bob | 1. Bấm nút kẹp giấy ở `MessageComposer`.<br>2. Chọn một file `.txt` hoặc `.pdf` (~1–5 MB). | - `FileTransferTray` xuất hiện thanh tiến độ upload `↑ Gửi: <filename>`.<br>- Khung chat Alice chèn `FileBubbleWidget`.<br>- Phía Bob nhận đủ file vào `downloads/`. | Brief §3.4 | ✅ Pass |
| `TC-BRF-030` | P0 | 🖐️ Manual | Gửi file bằng nút `Gửi File` trên Chat Header | Alice đang mở chat với Bob | 1. Bấm nút `Gửi File` ở góc phải trên khung chat.<br>2. Chọn 1 file ảnh `.png`. | - File truyền thành công sang `downloads/` của Bob, thanh tiến độ chạy tới 100% `Hoàn tất`. | Brief §3.4 | ✅ Pass |
| `TC-BRF-031` | P1 | 🖐️ Manual | Gửi file bằng thao tác Kéo & Thả (Drag & Drop) | Alice đang mở chat với Bob | 1. Kéo 1 file từ File Explorer thả vào vùng khung chat của Alice. | - Khi kéo vào, `DropOverlay` hiện `"Thả tập tin vào đây để gửi"`.<br>- Khi thả, file tự động bắt đầu gửi ngay và Bob nhận thành công. | Brief §3.4 | ✅ Pass |
| `TC-BRF-032` | P0 | 🖐️ Manual | Hiển thị tiến độ (%) trong quá trình truyền file | Chuẩn bị file 20–50 MB | 1. Alice gửi file cho Bob.<br>2. Quan sát `FileTransferTray` ở cả máy Alice (Upload) và máy Bob (Download). | - Thanh `QProgressBar` tăng dần từ `0%` đến `100%`, hiển thị `<current> / <total> · <tốc độ>/s · <pct>%`.<br>- Khi xong đổi trạng thái xanh lá `Hoàn tất` kèm nút `Mở file` / `Thư mục`. | Brief §3.4 | ✅ Pass |
| `TC-BRF-033` | P0 | 🤖 Auto | Lưu file nhận được vào `downloads/` & khớp SHA-256 | Tạo file tạm ngẫu nhiên (text, nhị phân `.png`/`.zip` giả lập) | 1. Dùng `FileSenderThread` gửi lần lượt các file tới `TCPServer`.<br>2. Tự động tính `hashlib.sha256` trên file nguồn và file lưu trong thư mục `downloads/`. | - Tất cả file được lưu đúng trong `downloads/`.<br>- Mã băm `SHA-256` của file gốc và file nhận được **khớp nhau 100%**. | Brief §3.4, §8 | ✅ Pass |
| `TC-BRF-034` | P0 | 🤖 Auto | Vừa truyền file dung lượng lớn vừa chat 2 chiều bình thường | Chuẩn bị file 50 MB (trong `tmp_path`) | 1. Khởi chạy `FileSenderThread` gửi file 50 MB tới `TCPServer`.<br>2. Trong lúc đang nhận chunk, chạy đồng thời `TCPSender` gửi 30 tin `MSG` tới cùng `TCPServer` và đo độ trễ từng tin. | - Các tin nhắn `MSG` hoàn tất trước khi file 50 MB truyền xong (không bị chặn), nhận đủ 30/30 tin.<br>- File 50 MB nhận xong khớp `SHA-256`, không lẫn byte tin nhắn. | Brief §3.4 (`own thread`), §8 | ✅ Pass |
| `TC-BRF-035` | P1 | 🤖 Auto | Đóng socket truyền file không báo nhầm ngắt kết nối chat | `FileSenderThread` ↔ `TCPServer` | 1. Chạy `FileSenderThread` gửi xong 1 file tới `TCPServer`.<br>2. Chờ socket file đóng và kiểm tra callback `on_peer_disconnected`. | - `on_peer_disconnected` **không** bị gọi (`is_chat_session == False`). | Brief §3.4; `notes 1.2` | ✅ Pass |
| `TC-BRF-036` | P1 | 🤖 Auto | Nhận nhiều lần cùng một tên file không bị ghi đè | Trong `DOWNLOAD_DIR` đã tạo sẵn `tailieu.pdf` | 1. Gửi 2 lần nữa cùng tên `tailieu.pdf` với nội dung khác nhau tới `TCPServer`. | - `DOWNLOAD_DIR` chứa đủ `tailieu.pdf`, `tailieu (1).pdf`, `tailieu (2).pdf` với đúng nội dung từng lần, không ghi đè file cũ. | Brief §3.4; `notes 3.2` | ✅ Pass |
| `TC-BRF-037` | P1 | 🖐️ Manual | Hiển thị thẻ file nhận được trong khung chat người nhận | Alice gửi 1 file cho Bob | 1. Sau khi gửi xong, quan sát khung chat phía **Bob** (cả trường hợp đang mở Alice và trường hợp đóng tray / đổi sang Charlie rồi quay lại Alice). | - **Kỳ vọng chuẩn:** Phía Bob phải có thẻ `FileBubbleWidget` (căn trái) lưu trong lịch sử chat với Alice.<br>- *(Hiện trạng theo `BUG-01`: Bob chỉ thấy Toast & Tray, chưa hiện thẻ file trong khung chat).* | Brief §3.4; `BUG-01` | ✅ Pass |
| `TC-BRF-038` | P1 | 🖐️ Manual | Nút `Mở file` và `Thư mục` trên Tray và File Bubble | File đã gửi/nhận xong thành công | 1. Bấm nút `Mở file` trên thẻ `TransferRowWidget` hoặc `FileBubbleWidget`.<br>2. Bấm nút `Thư mục`. | - `Mở file` mở đúng tập tin bằng ứng dụng mặc định của hệ điều hành.<br>- `Thư mục` mở đúng thư mục chứa file (`downloads/` phía nhận, thư mục gốc phía gửi). | Brief §3.4 (UX) | ✅ Pass |

---

### 1.5 Thiết kế Giao thức & Message Framing

> **Phân bổ nhóm:** 6 🤖 Auto · 0 🖐️ Manual · 0 🔀 Hybrid

| Mã TC | Ưu tiên | Hình thức | Tên Test Case | Điều kiện tiên quyết | Các bước thực hiện | Kết quả mong đợi (Expected Result) | Liên kết Brief / Bug | Kết quả |
|---|---|---|---|---|---|---|---|---|
| `TC-BRF-039` | P0 | 🤖 Auto | Định dạng gói UDP Discovery chuẩn | Test `pack_hello` & `parse_hello_packet` | 1. Gọi `pack_hello("Alice", 5001, "online")` và `pack_hello("Alice", 5001, "away")`.<br>2. Bóc tách lại bằng `parse_hello_packet`. | - Byte tạo ra đúng chuẩn `b"HELLO\|Alice\|5001\|online"` và `b"HELLO\|Alice\|5001\|away"`.<br>- `parse_hello_packet` trả về đúng `PeerInfo`. | Brief §5.2 | ✅ Pass |
| `TC-BRF-040` | P0 | 🤖 Auto | Framing TCP `MSG` tính `length` theo số byte UTF-8 | Test `pack_msg` & `parse_tcp_header` | 1. Gọi `pack_msg("Alice", "Á")` (1 ký tự, 2 bytes UTF-8) và `pack_msg("Alice", "🚀")` (1 ký tự, 4 bytes UTF-8). | - Header chứa `MSG\|Alice\|2\n` và `MSG\|Alice\|4\n`, theo sau đúng số byte UTF-8 tương ứng. | Brief §5.2 | ✅ Pass |
| `TC-BRF-041` | P0 | 🤖 Auto | Chống dồn gói TCP (TCP Coalescing) | `TCPServer` lắng nghe localhost | 1. Mở 1 raw TCP socket, ghép 10 frame `pack_msg("Bob", f"msg-{i}")` và gửi bằng **1 lần** `sock.sendall(...)`. | - `on_message_received` được gọi đúng 10 lần với đúng nội dung `"msg-0"` → `"msg-9"`. | Brief §5.2 (`recv_exact`) | ✅ Pass |
| `TC-BRF-042` | P0 | 🤖 Auto | Chống cắt gói TCP (TCP Fragmentation) | `TCPServer` lắng nghe localhost | 1. Mở raw TCP socket gửi `pack_msg("Bob", "Hello World!")` từng **1 byte một** kèm `time.sleep(0.005)` giữa các byte. | - `recv_line()` và `recv_exact()` ghép hoàn chỉnh đúng 1 tin `"Hello World!"`. | Brief §5.2 (`loop on recv()`) | ✅ Pass |
| `TC-BRF-043` | P0 | 🤖 Auto | Chuỗi frame truyền file `FILE_START` → `FILE_CHUNK` → `FILE_END` | Socket mock / loopback TCP listener ghi lại toàn bộ stream từ `FileSenderThread` | 1. Chạy `FileSenderThread` gửi file `150_000` bytes tới mock TCP server đọc thô từng frame.<br>2. Kiểm tra danh sách header nhận được. | - Thứ tự chính xác: `FILE_START` → 3 `FILE_CHUNK` (`65536`, `65536`, `18928` bytes) → `FILE_END`. | Brief §5.2 | ✅ Pass |
| `TC-BRF-044` | P1 | 🤖 Auto | Gửi frame `BYE` khi đóng ứng dụng sạch | `TCPSender` kết nối tới `TCPServer` | 1. Gửi 1 `MSG` để bật `is_chat_session`, sau đó gọi `tcp_sender.close_all("Alice")`. | - `TCPServer` nhận frame `BYE\|Alice\n`, thoát worker sạch và gọi `on_peer_disconnected("Alice")`. | Brief §5.2, §5.3 | ✅ Pass |

---

### 1.6 Xử lý Lỗi & Ổn định theo Brief

> **Phân bổ nhóm:** 2 🤖 Auto · 2 🖐️ Manual · 2 🔀 Hybrid

| Mã TC | Ưu tiên | Hình thức | Tên Test Case | Điều kiện tiên quyết | Các bước thực hiện | Kết quả mong đợi (Expected Result) | Liên kết Brief / Bug | Kết quả |
|---|---|---|---|---|---|---|---|---|
| `TC-BRF-045` | P0 | 🖐️ Manual | Peer đóng ứng dụng bất ngờ (crash / kill process) khi đang chat | Alice đang mở khung chat với Bob | 1. Kill tiến trình Bob (`Stop-Process` / Task Manager).<br>2. Chờ qua mốc 10s trên Alice. | - Alice không crash.<br>- Sau 10s, Alice hiện banner vàng ngoại tuyến, khóa ô nhập & nút `Gửi File`, giữ nguyên lịch sử chat trước đó. | Brief §5.3 | ✅ Pass |
| `TC-BRF-046` | P0 | 🔀 Hybrid | Gửi tin tới peer vừa tắt app (trước khi kịp timeout 10s) | Alice đang mở chat với Bob (hoặc script peer giả lập vừa đóng port TCP) | 1. Đóng tiến trình/port TCP của Bob.<br>2. Trong vòng 2s đầu (khi Bob vẫn còn online trên sidebar Alice), Alice bấm gửi tin `"Alo"`. | - App không crash; hiện thông báo lỗi kết nối rõ ràng và xóa socket chết khỏi cache.<br>- *(Kiểm tra `BUG-03`: text đã gõ có bị mất hay không).* | Brief §5.3; `BUG-03` | ✅ Pass |
| `TC-BRF-047` | P0 | 🤖 Auto | Truyền file bị đứt kết nối giữa chừng → xóa partial file | Raw TCP client gửi `FILE_START\|Bob\|cut.bin\|1000000\n` + 200KB `FILE_CHUNK` rồi đóng socket không gửi `FILE_END` | 1. Thực thi kịch bản ngắt giữa chừng tới `TCPServer`.<br>2. Kiểm tra callback `on_file_failed` và thư mục `DOWNLOAD_DIR`. | - `on_file_failed` được gọi với lý do thiếu byte.<br>- File `cut.bin` trong `DOWNLOAD_DIR` bị xóa sạch hoàn toàn. | Brief §5.3 (`delete partial file`) | ✅ Pass |
| `TC-BRF-048` | P1 | 🤖 Auto | Gửi file không tồn tại hoặc đường dẫn không hợp lệ | `FileSenderThread` | 1. Khởi chạy `FileSenderThread` với đường dẫn `"non_existent_file_123.bin"`. | - Không crash thread; `finished_callback` được gọi với `is_success=False` và thông báo lỗi `FileNotFoundError`. | Brief §5.3 | ✅ Pass |
| `TC-BRF-049` | P1 | 🔀 Hybrid | Khởi động app khi cổng TCP/UDP đã bị chiếm | Script giữ sẵn socket TCP `5000` (hoặc UDP `9999`) | 1. Chạy `python app.py --name Alice --port 5000`. | - **Kỳ vọng theo Brief:** Phải cảnh báo lỗi bind port rõ ràng cho người dùng, không phát UDP `HELLO` giả (tránh peer khác thấy user lỗi đang online), đóng sạch tiến trình khi bấm OK.<br>- *(Test tay lần đầu 28/11 phát hiện `udp_broadcaster` chạy trước `wait_ready()`; đã fix, Auto Pass `tests/auto/test_app_gui.py` và re-test tay Pass: hiện cảnh báo rõ, peers khác không thấy peer ma).* | Brief §5.3; `BUG-04` | ✅ Pass *(Re-test tay + Auto Pass sau fix)* |
| `TC-BRF-050` | P1 | 🖐️ Manual | Gửi tin khi chưa chọn peer hoặc peer đang offline | Alice vừa mở app (`WelcomeView`) hoặc đang chọn peer offline | 1. Kiểm tra trạng thái composer khi ở `WelcomeView` và khi peer offline.<br>2. Thử bấm nút gửi hoặc gọi gửi file khi peer offline. | - Nút gửi & ô nhập bị vô hiệu hóa đúng chỗ; nếu kích hoạt trực tiếp sẽ hiện cảnh báo `"Vui lòng chọn một người..."` hoặc Toast cảnh báo, không crash. | Brief §5.3 | ✅ Pass |

---

### 1.7 Wireshark, Deliverables & Tiện ích GUI ánh xạ Lệnh Brief

> **Phân bổ nhóm:** 0 🤖 Auto · 5 🖐️ Manual · 0 🔀 Hybrid

| Mã TC | Ưu tiên | Hình thức | Tên Test Case | Điều kiện tiên quyết | Các bước thực hiện | Kết quả mong đợi (Expected Result) | Liên kết Brief / Bug | Kết quả |
|---|---|---|---|---|---|---|---|---|
| `TC-BRF-051` | P0 | 🖐️ Manual | Chụp Wireshark gói UDP Broadcast | 2 máy chạy trên cùng LAN/Wi-Fi; Wireshark chạy với filter `udp.port == 9999` | 1. Chờ 5–10 giây để bắt ít nhất 2 gói broadcast.<br>2. Mở chi tiết phần Data của 1 gói UDP. | - Thấy Destination IP `255.255.255.255`, Destination Port `9999`, payload rõ dạng `HELLO\|<name>\|<port>\|<status>`. | Brief §7.3, §9 | ⬜ |
| `TC-BRF-052` | P0 | 🖐️ Manual | Chụp Wireshark TCP 3-way Handshake | 2 máy chưa kết nối TCP với nhau; Wireshark chạy với filter `tcp.port == 5000` | 1. Máy A chọn Máy B và gửi tin nhắn đầu tiên.<br>2. Kiểm tra 3 gói đầu tiên của TCP stream. | - Thấy đủ 3 gói bắt tay chuẩn: `[SYN]` (A→B), `[SYN, ACK]` (B→A), `[ACK]` (A→B), tiếp theo là `[PSH, ACK]` chứa frame `MSG\|...`. | Brief §7.3 | ⬜ |
| `TC-BRF-053` | P1 | 🖐️ Manual | Ánh xạ các chức năng CLI Brief sang GUI PyQt6 | App đang chạy bình thường | 1. Kiểm tra tương đương GUI cho từng lệnh trong Brief §4.1:<br>  - `/list` → Sidebar danh sách peer<br>  - `/chat <name>` → Click peer<br>  - `<text>` → `MessageComposer`<br>  - `/send <file>` → Nút đính kèm / Kéo-thả<br>  - `/status <online\|away>` → Dropdown Status<br>  - `/quit` → Đóng cửa sổ (`aboutToQuit` → `shutdown`)<br>2. Thử gõ `/help`, `/list`, `/chat <name>`, `/send <path>`, `/status <online\|away>`, `/leave`, `/quit` hoặc lệnh sai `/xyz` ngay trên thanh lệnh `WelcomeView` hoặc `MessageComposer`. | - Mọi chức năng cốt lõi của Brief §4.1 đều thao tác được cả trực quan trên GUI lẫn qua bộ **Slash Commands** (`/help` mở popup danh sách lệnh ngay trên ô nhập, `/xyz` báo Toast cảnh báo lệnh không hợp lệ). | Brief §1, §4.1, §5.3, §8 | ✅ Pass *(Auto offscreen)* |
| `TC-BRF-054` | P2 | 🖐️ Manual | Tìm kiếm / Lọc danh sách peer trên Sidebar | Có ít nhất 3 peer online (`Alice`, `Bob`, `Charlie`) với IP khác nhau | 1. Gõ `"bo"` vào ô `Tìm theo tên hoặc IP...`.<br>2. Xóa ô tìm kiếm, gõ một phần IP (vd `"192.168"` hoặc `"127.0"`).<br>3. Gõ `"zzzzz"` không khớp ai. | - Lọc chính xác theo tên (không phân biệt hoa thường) và theo IP.<br>- Khi không khớp ai, hiện gợi ý `"Không tìm thấy thiết bị khớp với 'zzzzz'."`. | Brief §4.1 (`/list`) | ⬜ |
| `TC-BRF-055` | P2 | 🖐️ Manual | Chuyển đổi Light Mode ↔ Dark Mode | Đang mở màn hình chat có đủ text bubble, file bubble, tray, log drawer | 1. Bấm nút chuyển Theme (biểu tượng Mặt trăng / Mặt trời) trên `ProfileCard`.<br>2. Bấm lại một lần nữa. | - Toàn bộ màu nền, chữ, viền, bong bóng, avatar ring, icon, thanh cuộn và log drawer chuyển đồng bộ mượt mà, dễ đọc ở cả 2 chế độ. | Brief §8 (GUI) | ⬜ |

---

## 3. PHẦN 2: Edge Cases & Thao tác Gây lỗi Hệ thống

> Phần này tập trung vào các thao tác biên, dữ liệu bất thường, xung đột đa luồng, tấn công định dạng gói tin (fuzzing) và các lỗi đã được Hùng/team ghi nhận trong [PLAN/BUGS.md](../../PLAN/BUGS.md) cũng như các điểm yếu mới phát hiện khi rà soát toàn bộ mã nguồn.

### 2.1 Khởi chạy, Tham số CLI, Xung đột Cổng & Môi trường Mạng

> **Phân bổ nhóm:** 5 🤖 Auto · 3 🖐️ Manual · 3 🔀 Hybrid

| Mã TC | Ưu tiên | Hình thức | Tên Test Case | Điều kiện tiên quyết | Các bước thực hiện | Kết quả mong đợi / Rủi ro cần kiểm chứng | Liên kết Bug / Rủi ro | Kết quả |
|---|---|---|---|---|---|---|---|---|
| `TC-EDG-001` | P1 | 🔀 Hybrid | Cổng TCP `5000` đã bị tiến trình khác chiếm sẵn | Script giữ sẵn socket lắng nghe `0.0.0.0:5000` | 1. Chạy `python app.py --name Alice --port 5000`.<br>2. Kiểm tra GUI, System Log và console. | - **Kỳ vọng:** Báo lỗi bind TCP port rõ ràng lên GUI (`QMessageBox.critical`) và không hiển thị log khởi động thành công giả.<br>- **Hiện trạng cần bắt:** `TCPServer.run()` chỉ `print` ra console rồi thoát luồng, GUI vẫn hiện bình thường (`BUG-04`). | `BUG-04` | ✅ Pass *(Đã fix `BUG-04` + Auto Pass qua `TC-BRF-049`)* |
| `TC-EDG-002` | P1 | 🖐️ Manual | Chạy 2 instance trên cùng máy Windows trùng `--port 5000` | Trên Windows (`SO_REUSEADDR` mặc định cho phép bind đè TCP port) | 1. Mở instance 1: `python app.py --name Alice --port 5000`.<br>2. Mở instance 2: `python app.py --name Bob --port 5000`.<br>3. Thử chat qua lại giữa Alice và Bob. | - **Kỳ vọng:** Instance 2 phải báo lỗi trùng cổng TCP ngay khi mở (`SO_EXCLUSIVEADDRUSE` trên Windows).<br>- **Hiện trạng cần bắt:** Cả 2 cùng mở không báo lỗi, nhưng tin nhắn TCP định tuyến sai/chỉ 1 bên nhận được (`BUG-04`). | `BUG-04` | ✅ Pass *(Đã fix `BUG-04` với `SO_EXCLUSIVEADDRUSE` trên Windows + re-test tay Pass)* |
| `TC-EDG-003` | P1 | 🔀 Hybrid | Cổng UDP `9999` bị tiến trình khác chiếm độc quyền | Script mở socket UDP bind `("", 9999)` **không** bật `SO_REUSEADDR` | 1. Chạy `python app.py --name Alice --port 5001`.<br>2. Kiểm tra GUI và Log. | - **Kỳ vọng:** Báo lỗi nghiêm trọng lên GUI vì không thể bật Peer Discovery.<br>- **Hiện trạng cần bắt:** `UDPListener.run()` thoát âm thầm sau `print`, app vẫn hiện log đã khởi động thành công (`BUG-04`). | `BUG-04` | ✅ Pass (Auto) |
| `TC-EDG-004` | P2 | 🤖 Auto | Truyền `--port 0` khi khởi động | Test `UDPBroadcaster` + `parse_hello_packet` | 1. Chạy `pack_hello("Alice", 0, "online")` qua `parse_hello_packet`.<br>2. Kiểm tra khi `app.py` nhận `--port 0`. | - **Rủi ro:** OS cấp port TCP ngẫu nhiên cho `TCPServer`, nhưng `UDPBroadcaster` vẫn gửi `HELLO\|Alice\|0\|online`, dẫn tới `parse_hello_packet()` loại bỏ vì `tcp_port == 0` (< 1). Alice "tàng hình" hoàn toàn. | `[Phát hiện mới]` (`app.py:50`, `protocol.py:35`) | ✅ Pass |
| `TC-EDG-005` | P2 | 🤖 Auto | Truyền `--port` ngoài biên (`-1`, `65536`, `abc`, `99999`) | Subprocess test CLI `app.py` | 1. Chạy subprocess `python app.py --name Alice --port <val>` với `-1`, `65536`, `abc`. | - `--port abc`: `argparse` từ chối thoát sạch (exit code ≠ 0).<br>- `--port -1` / `65536`: cần validate `1 <= port <= 65535` trước khi mở GUI (hiện `TCPServer.bind` lỗi `OverflowError` âm thầm và crash luồng). | `[Phát hiện mới]` (`app.py:50`) | ✅ Pass |
| `TC-EDG-006` | P2 | 🤖 Auto | Truyền `--name ""` (rỗng) hoặc `--name "   "` (chỉ khoảng trắng) | Test `pack_hello` + `parse_hello_packet` | 1. Gọi `parse_hello_packet(pack_hello("", 5001, "online").decode(), "127.0.0.1")` và với `"   "`. | - **Rủi ro:** `app.py` vẫn mở GUI với tên trống, `parse_hello_packet()` trả về `None` (`if not name: return None`) nên peer tàng hình trên mạng. | `[Phát hiện mới]` (`app.py:48`, `protocol.py:35`) | ✅ Pass |
| `TC-EDG-007` | P1 | 🤖 Auto | Truyền `--name` chứa ký tự `\|` hoặc khoảng trắng đầu/cuối | `UDPBroadcaster` + `UDPListener` cùng chạy 1 instance | 1. Chạy `UDPListener(my_name="A\|B")` và `UDPBroadcaster(name="A\|B", tcp_port=5001)` (và thử với `" Alice "`).<br>2. Đợi 3 giây và kiểm tra `listener.peers`. | - **Hiện trạng cần bắt (`BUG-05`):** `UDPBroadcaster` gửi `A_B` / `Alice`, còn `UDPListener` so sánh với `self.my_name` gốc nên **app tự thấy chính mình trong `listener.peers`**! | `BUG-05` | ✅ Pass |
| `TC-EDG-008` | P1 | 🤖 Auto | Hai máy trùng tên mặc định `"User"` hoặc 3 peer có 2 peer trùng `--name` | 2–3 cặp `UDPListener` + `UDPBroadcaster` | 1. Chạy 2 `UDPListener("User")` nhận gói của nhau.<br>2. Chạy `UDPListener("Alice")` nhận gói từ 2 `UDPBroadcaster("Bob", 5001)` và `("Bob", 5002)`. | - TH1: Cả 2 bỏ qua gói của nhau (`peer.name == self.my_name`).<br>- TH2: `peers["Bob"]` bị ghi đè qua lại giữa `5001` và `5002` liên tục (`BUG-05`, `BUG-15`). | `BUG-05`, `BUG-15` | ✅ Pass |
| `TC-EDG-009` | P2 | 🔀 Hybrid | Truyền `--name` chứa thẻ HTML (`"<b>Test</b>"`, `"<font color=red>X</font>"`) | Mở app hoặc render `MainWindow` / `WelcomeView` qua offscreen GUI test | 1. Chạy `python app.py --name "<font color=red>Admin</font>" --port 5001`.<br>2. Quan sát `WelcomeView`, `ProfileCard`, `PeerItemWidget`, `ChatHeader`, `ChatBubbleWidget`, `ToastWidget`, `DropOverlay`, `FileTransfer`. | - **Phát hiện (`BUG-10`):** Ngoài `WelcomeView` (đã `html.escape`), các `QLabel`/`ToolTip` dùng `AutoText` ở `lbl_username`, `PeerItemWidget`, `lbl_chat_title`, `lbl_sender`, `ToastWidget`, `DropOverlay`, `FileTransfer` vẫn render thẻ HTML.<br>- **Đã fix:** Ép `Qt.TextFormat.PlainText` + escape tooltip/dialog; Auto Pass trong `tests/auto/test_app_gui.py`. | `BUG-10` | ✅ Pass *(Sau fix — Auto Pass)* |
| `TC-EDG-010` | P3 | 🖐️ Manual | Truyền `--name` siêu dài (>120 ký tự) hoặc có Unicode/Emoji | Mở Alice (tên siêu dài) và Bob | 1. Chạy Alice với `--name "NguyenVanAn_LabComputerNetworking_2026_SuperLongDisplayName_1234567890_ABCDEFGH"`.<br>2. Quan sát `ProfileCard`, `PeerItemWidget`, `ChatHeader` bên Bob. | - Tên được cắt gọn (`ElideRight`) không làm vỡ layout, không đẩy mất nút `Online/Away` hay nút `Gửi File` trên Header. | UI Layout Boundary | ✅ Pass |
| `TC-EDG-011` | P1 | 🖐️ Manual | Máy có nhiều card mạng ảo (VMware/VirtualBox/Docker/WSL/VPN) hoặc mất mạng hoàn toàn | Máy Windows bật thêm card Docker/VPN hoặc tắt Wi-Fi | 1. Tắt Wi-Fi/Ethernet, mở app kiểm tra `get_local_ip()`.<br>2. Bật Wi-Fi + VPN/VMware, test discovery với máy thứ 2 cùng Wi-Fi. | - Khi offline: fallback về `127.0.0.1` không crash.<br>- Khi có nhiều card ảo: kiểm tra xem UDP `255.255.255.255` có bị đẩy ra card ảo làm máy 2 không thấy không (`BUG-12`). | `BUG-12`, `app.py:20` | ⚠️ Blocked *(Chưa kiểm chứng được)* |

---

### 2.2 Gói tin Bẩn, Fuzzing Giao thức & An toàn Frame TCP/UDP

> **Phân bổ nhóm:** 12 🤖 Auto · 0 🖐️ Manual · 2 🔀 Hybrid

| Mã TC | Ưu tiên | Hình thức | Tên Test Case | Điều kiện tiên quyết | Các bước thực hiện | Kết quả mong đợi / Rủi ro cần kiểm chứng | Liên kết Bug / Rủi ro | Kết quả |
|---|---|---|---|---|---|---|---|---|
| `TC-EDG-012` | P2 | 🤖 Auto | Bơm gói UDP rác / sai cấu trúc vào cổng `9999` | `UDPListener` đang chạy | Bơm qua socket UDP tới listener:<br>1. `b""`, `b"PING\|Bob\|5002\|online"`<br>2. `b"HELLO\|Bob\|5002"` (thiếu trường)<br>3. `b"HELLO\|Bob\|notaport\|online"`<br>4. `b"HELLO\|Bob\|0\|online"`, `b"HELLO\|Bob\|65536\|online"`<br>5. `b"\xff\xfe\xfd\x80"` | - `UDPListener` bỏ qua toàn bộ gói lỗi, không crash thread lắng nghe, `listener.peers` không bị chèn dữ liệu rác. | Protocol Security (`protocol.py`) | ✅ Pass |
| `TC-EDG-013` | P3 | 🔀 Hybrid | Bơm gói UDP có `status` lạ (không phải `online`/`away`) | Alice đang mở GUI; script bơm gói `HELLO\|Rogue\|5099\|busy` | 1. Quan sát thẻ `Rogue` ở sidebar và trên `ChatHeader` khi click vào `Rogue`. | - **Bất nhất hiện tại:** `PeerItemWidget` hiển thị tooltip `"Away"` (`status == "online"` else `"Away"`), còn `MainWindow` header hiển thị `"Online"` (`status == "away"` else `"Online"`). | `[Phát hiện mới]` (`peer_item.py:140`, `main_window.py:1134`) | ✅ Pass *(Sau fix — Auto + Hybrid Pass: `parse_hello_packet` chỉ nhận `online`/`away` & GUI nhất quán)* |
| `TC-EDG-014` | P2 | 🤖 Auto | Gửi nhiều dòng trống `\n` xen kẽ giữa các frame TCP | `TCPServer` lắng nghe localhost | 1. Gửi raw TCP: `b"\n\r\n\nMSG\|Bob\|2\nhi\n\nMSG\|Bob\|3\nbye\n"`. | - `TCPServer` bỏ qua các dòng trống (`header_line.strip() == ""`), nhận đủ 2 tin `"hi"` và `"bye"`, không đóng kết nối nhầm. | `notes 3.1` | ✅ Pass |
| `TC-EDG-015` | P2 | 🤖 Auto | Gửi header TCP sai định dạng / số âm / tên rỗng | `TCPServer` lắng nghe localhost | Gửi lần lượt trên 1 kết nối TCP:<br>1. `b"UNKNOWN\|1\|2\n"`<br>2. `b"MSG\|Bob\|-5\n"`<br>3. `b"MSG\|Bob\|abc\n"`<br>4. `b"MSG\|   \|2\nhi"`<br>5. Sau đó gửi `b"MSG\|Bob\|2\nok"` | - Các header lỗi bị bỏ qua và `parse_tcp_header` trả `None`, không crash server; tin `"ok"` sau đó vẫn nhận được. | Protocol Validation | ✅ Pass |
| `TC-EDG-016` | P2 | 🤖 Auto | Gửi header TCP dài vượt ngưỡng `MAX_HEADER_BYTES` (4096 bytes) không có `\n` | `TCPServer` lắng nghe localhost | 1. Gửi `b"MSG\|Bob\|" + b"A" * 5000` (không có `\n`). | - `recv_line()` ném `ValueError("Header is oversized")`, đóng socket tấn công an toàn, server vẫn nhận kết nối mới bình thường. | `tcp_receiver.py:120` | ✅ Pass |
| `TC-EDG-017` | P1 | 🤖 Auto | Gửi header `MSG` khai báo `length` khổng lồ (`2000000000`) | `TCPServer` lắng nghe localhost (kèm timeout guard trong test) | 1. Gửi `b"MSG\|Mallory\|2000000000\nhello"` rồi giữ socket mở hoặc đóng ngay. | - **Kỳ vọng:** Từ chối ngay frame vượt `MAX_MSG_BYTES` (tránh DoS).<br>- **Hiện trạng cần bắt (`BUG-08`):** Không có giới hạn `length`, server kẹt chờ đọc 2GB hoặc cố cấp phát tới 2GB RAM. | `BUG-08` | ✅ Pass |
| `TC-EDG-018` | P1 | 🤖 Auto | Gửi header `FILE_CHUNK` khai báo `length` khổng lồ (`2000000000`) | `TCPServer` lắng nghe localhost | 1. Gửi `b"FILE_START\|Mallory\|a.bin\|100\nFILE_CHUNK\|2000000000\n"`. | - **Hiện trạng cần bắt (`BUG-08`):** Không có `MAX_CHUNK_BYTES`, server cố đọc và cấp phát `bytearray` tới 2GB gây nguy cơ OOM. | `BUG-08` | ✅ Pass |
| `TC-EDG-019` | P2 | 🤖 Auto | Gửi frame `MSG` có `length = 0` và payload chứa byte UTF-8 hỏng | `TCPServer` lắng nghe localhost | 1. Gửi `b"MSG\|Bob\|0\n"`.<br>2. Gửi `b"MSG\|Bob\|4\n\xff\xfe\xfd\x80"`. | - Không crash `recv_exact(0)` hay `.decode(..., errors="replace")`.<br>- `on_message_received` nhận `""` và chuỗi ký tự thay thế `` an toàn. | Boundary Payload | ✅ Pass |
| `TC-EDG-020` | P1 | 🤖 Auto | Path Traversal trong `FILE_START` (Unix `/` và Windows `\`) | `TCPServer` với `DOWNLOAD_DIR` tạm | 1. Gửi `FILE_START\|Mallory\|../../evil.txt\|4\nFILE_CHUNK\|4\ntestFILE_END\|evil.txt\n`.<br>2. Gửi `FILE_START\|Mallory\|..\\..\\evil2.exe\|4\nFILE_CHUNK\|4\ntestFILE_END\|evil2.exe\n`. | - File tuyệt đối **không** được ghi ra ngoài `DOWNLOAD_DIR`.<br>- *(Lưu ý `BUG-08`: trên Linux `os.path.basename("..\\..\\evil2.exe")` không cắt dấu `\` nếu thiếu `.replace("\\", "/")`)*. | `BUG-08` | ✅ Pass |
| `TC-EDG-021` | P2 | 🤖 Auto | Tên file nguy hiểm trong `FILE_START`: `.`, `..`, rỗng, ký tự cấm Windows | `TCPServer` trên Windows/Linux | Gửi các frame `FILE_START` với filename:<br>1. `""`, `"   "`, `"."`, `".."`<br>2. `"bad:file?.txt"`, `"a*b<c>.txt"`, `"CON.txt"` | - `.`, `..`, rỗng bị chặn ở `tcp_receiver.py:170`.<br>- Ký tự cấm Windows (`:`, `?`, `*`, `<`, `>`): `OSError` khi `_open_unique_file` được bắt an toàn trong `handle_client`, server không crash. | `tcp_receiver.py:169` | ✅ Pass |
| `TC-EDG-022` | P1 | 🔀 Hybrid | Gửi `FILE_START` mới khi file trước chưa kết thúc (`FILE_END`) | Alice đang chạy GUI (hoặc `TCPServer` + mock tray); script gửi 2 `FILE_START` liên tiếp trên 1 socket | 1. Gửi `FILE_START\|Bob\|f1.bin\|1000\n` + `FILE_CHUNK\|100\n...`.<br>2. Chưa gửi `FILE_END`, gửi tiếp `FILE_START\|Bob\|f2.bin\|10\n` + chunk + `FILE_END`. | - File `f1.bin` bị xóa khỏi `downloads/`.<br>- **Hiện trạng cần bắt (`BUG-08`):** `TCPServer` xóa `f1.bin` nhưng **không gọi `on_file_failed`**, làm dòng `f1.bin` trên `FileTransferTray` của Alice treo mãi ở `"Đang truyền"`! | `BUG-08` | ✅ Pass *(Hybrid offscreen: đã fix `BUG-08`, `f1.bin` xóa sạch & báo `error`)* |
| `TC-EDG-023` | P2 | 🤖 Auto | Gửi `FILE_END` có tên file khác với `FILE_START` | `TCPServer` lắng nghe localhost | 1. Gửi `FILE_START\|Bob\|fileA.txt\|4\nFILE_CHUNK\|4\nabcdFILE_END\|fileB.txt\n`. | - **Hiện trạng cần bắt (`BUG-08`):** `TCPServer` không đối chiếu `header["filename"]` với tên file đang mở, vẫn gọi `on_file_completed` cho `fileA.txt`. | `BUG-08` | ✅ Pass |
| `TC-EDG-024` | P2 | 🤖 Auto | Gửi `FILE_CHUNK` mồ côi hoặc tổng byte vượt quá `expected_size` | `TCPServer` lắng nghe localhost | 1. Gửi `FILE_CHUNK\|5\nhello` khi chưa gửi `FILE_START`.<br>2. Gửi `FILE_START\|Bob\|over.bin\|10\n`, bơm `1 MB` `FILE_CHUNK`, rồi gửi `FILE_END\|over.bin\n`. | - Chunk mồ côi bị bỏ qua an toàn.<br>- Trường hợp vượt `expected_size`: **Rủi ro phát hiện mới** — server không chặn sớm khi `received_size > expected_size`, vẫn ghi toàn bộ dữ liệu thừa xuống đĩa rồi mới xóa ở `FILE_END`. | `[Phát hiện mới]` (`tcp_receiver.py:186-208`) | ✅ Pass |
| `TC-EDG-025` | P2 | 🤖 Auto | Ngắt kết nối đột ngột giữa chừng khi đang gửi dở header hoặc payload | `TCPServer` lắng nghe localhost | 1. Gửi `b"MSG\|Bob\|10"` (chưa có `\n`) rồi đóng socket.<br>2. Gửi `b"MSG\|Bob\|10\nabc"` (thiếu 7 byte) rồi đóng socket. | - `recv_line()` / `recv_exact()` ném `ConnectionError`, `handle_client` dọn socket sạch và `on_message_received` không nhận tin hỏng. | `tcp_receiver.py:97,114` | ✅ Pass |

---

### 2.3 Đa luồng, Race Condition & Trạng thái Bất đồng bộ

> **Phân bổ nhóm:** 4 🤖 Auto · 2 🖐️ Manual · 4 🔀 Hybrid

| Mã TC | Ưu tiên | Hình thức | Tên Test Case | Điều kiện tiên quyết | Các bước thực hiện | Kết quả mong đợi / Rủi ro cần kiểm chứng | Liên kết Bug / Rủi ro | Kết quả |
|---|---|---|---|---|---|---|---|---|
| `TC-EDG-026` | P1 | 🔀 Hybrid | Race condition tạo Badge Unread ảo trên khung chat đang mở | Alice đang mở `WelcomeView`; script Bob spam gửi tin nhắn TCP liên tục mỗi 20–50ms | 1. Đúng lúc script Bob đang đẩy tin vào `UnreadStore`, Alice click chọn thẻ `Bob` trên sidebar.<br>2. Quan sát badge đỏ trên thẻ `Bob` trong vài giây tiếp theo. | - **Kỳ vọng:** Sau khi chọn `Bob`, badge unread phải luôn là `0`.<br>- **Hiện trạng cần bắt (`BUG-06`):** `sig_unread_updated("Bob", N)` xếp hàng trước khi chọn peer chạy sau slot `on_peer_selected` bật lại badge đỏ ảo dù đang mở chat với Bob. | `BUG-06` | ✅ Pass |
| `TC-EDG-027` | P2 | 🖐️ Manual | Thời gian thực & preview của tin nhắn chưa đọc | Alice đang mở chat với Charlie | 1. Lúc `10:00:00`, Bob gửi 3 tin cho Alice.<br>2. Đợi 2 phút tới `10:02:00`, Alice quan sát thẻ Bob trên sidebar rồi mới bấm vào Bob. | - **Hiện trạng cần bắt (`BUG-06`):** Trước khi bấm, thẻ Bob không hiện preview tin mới; sau khi bấm, cả 3 tin lúc `10:00` đều gắn giờ `10:02` (giờ lúc click thay vì giờ nhận thực tế). | `BUG-06` | ✅ Pass |
| `TC-EDG-028` | P2 | 🔀 Hybrid | Nhận tin nhắn TCP từ peer trước khi nhận gói UDP `HELLO` đầu tiên | Alice mới khởi động (chưa nhận UDP từ Bob); script gửi `MSG\|Bob\|5\nhello` vào TCP Alice | 1. Kiểm tra `UnreadStore` và Log của Alice.<br>2. 3 giây sau, script phát UDP `HELLO\|Bob\|5002\|online`. | - Khi nhận TCP trước: `UnreadStore` lưu được tin và Log ghi nhận.<br>- Khi `Bob` xuất hiện trên sidebar: kiểm tra xem thẻ `Bob` có hiển thị đúng badge `1` unread không (rủi ro mất badge vì `UnreadStore` chỉ emit lúc nhận tin). | `[Phát hiện mới]` (`app.py:94`, `main_window.py:1038`) | ✅ Pass *(Hybrid offscreen: giữ badge `1` khi Bob online)* |
| `TC-EDG-029` | P1 | 🖐️ Manual | Gửi tin nhắn tới peer rớt mạng (Half-open TCP) → Treo UI & Mất nội dung | 2 máy thật Alice & Bob đã chat TCP; tắt Wi-Fi / rút dây mạng máy Bob (**không** đóng app Bob) | 1. Trong vòng <10s (khi Alice vẫn thấy Bob online), Alice gõ đoạn văn dài `"Nội dung quan trọng cần gửi"` và nhấn `Enter`.<br>2. Quan sát độ phản hồi giao diện Alice và nội dung ô nhập. | - **Hiện trạng cần bắt (`BUG-03`):**<br>  1) Ô nhập bị xóa trắng **trước** khi gửi → mất toàn bộ nội dung vừa gõ nếu gửi lỗi.<br>  2) `sendall` / `connect` chạy đồng bộ trên Main Thread (với `settimeout(None)` sau connect) làm **đơ cứng UI** nhiều giây đến hàng chục giây khi half-open TCP. | `BUG-03` | ⚠️ Blocked *(Chưa kiểm chứng được)* |
| `TC-EDG-030` | P2 | 🤖 Auto | Peer đổi cổng TCP hoặc đổi IP đột ngột với cùng tên | `TCPSender` + `UDPListener` + `TCPServer` cũ & mới | 1. `TCPSender` kết nối tới `Bob` tại `port1`, đóng `TCPServer` `port1`, mở `TCPServer` `port2`.<br>2. Phát `HELLO\|Bob\|<port2>\|online`, chạy cơ chế đóng `old_key` và retry gửi tin. | - `on_peer_updated` đóng socket cũ `port1`, retry mở kết nối mới tới `port2` gửi tin thành công.<br>- Kiểm tra đồng bộ `state_lock` quanh `close_connection(old_key)` (`BUG-15`). | `BUG-15` | ✅ Pass |
| `TC-EDG-031` | P2 | 🤖 Auto | Đổi trạng thái Online/Away liên tục đúng lúc đóng `UDPBroadcaster` | Stress thread trên `UDPBroadcaster` | 1. Chạy 1 thread lặp `set_status("away")` / `set_status("online")` liên tục 500 lần trong khi thread khác gọi `stop()`. | - Không phát sinh ngoại lệ `AttributeError` / `OSError` không được bắt do tranh chấp `self._sock` (`BUG-12`). | `BUG-12` | ✅ Pass |
| `TC-EDG-032` | P1 | 🤖 Auto | Bão tin nhắn đa luồng tốc độ cao (Stress Chat) | 1 `TCPServer` nhận từ 5 thread client `TCPSender` | 1. 5 luồng client cùng lúc gửi mỗi luồng 100 tin nhắn (tổng 500 tin) tới `TCPServer`. | - Không deadlock, không crash, `on_message_received` nhận đủ 500/500 tin nguyên vẹn. | Thread Safety | ✅ Pass |
| `TC-EDG-033` | P1 | 🔀 Hybrid | Nhận song song 2 file trùng tên `report.pdf` từ 2 peer khác nhau | Alice mở GUI; 2 script (hoặc 2 máy Bob & Charlie) cùng lúc gửi `report.pdf` (10MB & 15MB khác nội dung) | 1. Kích hoạt 2 luồng gửi `report.pdf` tới Alice đồng thời.<br>2. Quan sát `FileTransferTray` và kiểm tra `downloads/` bằng SHA-256. | - Trong `downloads/` lưu đủ `report.pdf` và `report (1).pdf` khớp SHA-256.<br>- **Hiện trạng cần bắt (`BUG-07`):** Trên `FileTransferTray` của Alice, hai dòng trùng tên `report.pdf` bị cập nhật tiến độ lẫn lộn vào cùng 1 dòng! | `BUG-07` | ✅ Pass *(Hybrid offscreen: tách đúng 2 dòng theo `transfer_id` & khớp SHA-256)* |
| `TC-EDG-034` | P1 | 🔀 Hybrid | Vừa gửi `report.pdf` (Upload) vừa nhận `report.pdf` (Download) cùng lúc | Alice mở GUI gửi `report.pdf` (20MB) tới Bob, đồng thời Bob/script gửi `report.pdf` (20MB) tới Alice | 1. Kích hoạt gửi và nhận `report.pdf` song song trên Alice.<br>2. Quan sát `FileTransferTray` và `FileBubbleWidget`. | - **Hiện trạng cần bắt (`BUG-07`):** `_find_active_row("report.pdf")` không phân biệt `upload`/`download` và `_active_file_bubbles["report.pdf"]` dùng chung tên file, làm tiến độ Download đè lên dòng Upload và pop nhầm `FileBubbleWidget`! | `BUG-07` | ✅ Pass *(Hybrid offscreen: tách biệt Upload/Download trên Tray & Bubble)* |
| `TC-EDG-035` | P3 | 🤖 Auto | Thoát ứng dụng sạch sẽ, đo độ trễ dừng `ReaperThread` / `UDPListener` / `TCPServer` | Test lifecycle `start()` → `stop()` | 1. Khởi chạy `UDPBroadcaster`, `UDPListener`, `TCPServer`.<br>2. Gọi `stop()` và đo thời gian `join()` của từng luồng. | - Tất cả luồng dừng sạch (`is_alive() == False`), không treo.<br>- Ghi nhận `BUG-16`: `ReaperThread` ngủ `time.sleep(1.0)` nên có thể trễ tới ~1s trước khi thoát. | `BUG-16` | ✅ Pass |

---

### 2.4 Edge Cases Truyền File & Hệ thống Tập tin

> **Phân bổ nhóm:** 6 🤖 Auto · 5 🖐️ Manual · 3 🔀 Hybrid

| Mã TC | Ưu tiên | Hình thức | Tên Test Case | Điều kiện tiên quyết | Các bước thực hiện | Kết quả mong đợi / Rủi ro cần kiểm chứng | Liên kết Bug / Rủi ro | Kết quả |
|---|---|---|---|---|---|---|---|---|
| `TC-EDG-036` | P2 | 🤖 Auto | Truyền file rỗng `0 byte` (`empty.txt`) | Tạo file tạm kích thước `0 B` | 1. Dùng `FileSenderThread` gửi `empty.txt` tới `TCPServer`. | - Không lỗi `ZeroDivisionError`.<br>- `progress_callback` nhận `(0, 0)`, `on_file_completed` thành công và file nhận có kích thước `0 B`. | Boundary File Size | ✅ Pass |
| `TC-EDG-037` | P2 | 🤖 Auto | Truyền file đúng ranh giới `CHUNK_SIZE` (64KB ± 1 byte) | Tạo 3 file chính xác `65535 B`, `65536 B`, `65537 B` | 1. Chạy `FileSenderThread` gửi lần lượt 3 file tới `TCPServer`.<br>2. So sánh SHA-256 và byte length. | - Cả 3 file nhận đủ số byte (không thiếu/dư 1 byte), SHA-256 khớp 100%. | Chunk Boundary (`65536 B`) | ✅ Pass |
| `TC-EDG-038` | P1 | 🖐️ Manual | Truyền file rất lớn (`500 MB – 1 GB`) → Độ mượt UI & CPU | Tạo `test_500mb.bin` | 1. Alice gửi `test_500mb.bin` cho Bob qua LAN.<br>2. Trong lúc gửi, thử gõ chữ, cuộn khung chat, mở Task Manager theo dõi CPU. | - **Hiện trạng cần bắt (`BUG-11`):** Mỗi chunk 64KB (~8.000–16.000 lần), `TransferRowWidget.update_progress()` gọi lại `_sync_colors()` dựng lại QSS và icon liên tục khiến CPU tăng vọt và UI khựng lag rõ rệt. | `BUG-11` | ⬜ |
| `TC-EDG-039` | P1 | 🖐️ Manual | Chuyển sang chat khác khi đang gửi file lớn làm kẹt thẻ file | Có 3 peer Alice, Bob, Charlie; file `test_50mb.bin` | 1. Trên Alice, chọn `Bob` và gửi `test_50mb.bin`.<br>2. Ngay khi tray đang ở 10–50%, bấm sang `Charlie` rồi bấm quay lại `Bob`.<br>3. Đợi đến khi `FileTransferTray` báo `Hoàn tất`. | - **Kỳ vọng:** Thẻ `FileBubbleWidget` trong khung chat Bob cập nhật thành `"Đã gửi thành công"`.<br>- **Hiện trạng cần bắt (`BUG-02`):** Thẻ `FileBubbleWidget` trong khung chat Bob **bị kẹt vĩnh viễn ở `"Đang gửi..."`** do tham chiếu widget cũ trong `_active_file_bubbles` đã bị `deleteLater()` lúc chuyển sang Charlie. | `BUG-02` | ⬜ |
| `TC-EDG-040` | P2 | 🔀 Hybrid | Gửi đồng thời 2 file trùng tên từ 2 thư mục khác nhau | Tạo `dirA/data.zip` (5MB) và `dirB/data.zip` (8MB) trên máy Alice | 1. Alice gửi `dirA/data.zip` cho Bob, ngay lập tức gửi tiếp `dirB/data.zip` khi file đầu chưa xong.<br>2. Kiểm tra Tray Alice và SHA-256 ở `downloads/` Bob. | - Phía Bob lưu đủ `data.zip` (5MB) và `data (1).zip` (8MB) khớp SHA-256.<br>- **Hiện trạng cần bắt (`BUG-07`):** Tray của Alice gộp nhầm tiến độ 2 file chung tên `data.zip`. | `BUG-07` | ✅ Pass *(Hybrid offscreen: tách 2 dòng Tray & 2 Bubble khớp SHA-256)* |
| `TC-EDG-041` | P2 | 🤖 Auto | File nguồn bị cắt ngắn (truncate) hoặc xóa khi đang đọc gửi | File 20MB đọc bởi `FileSenderThread` (hoặc mock reader cắt file giữa chừng) | 1. Khi `FileSenderThread` vừa gửi vài chunk, cắt ngắn file nguồn xuống nhỏ hơn `filesize`. | - `FileSenderThread` gửi `FILE_END`, phía `TCPServer` phát hiện `received_size != expected_size`, gọi `on_file_failed` (`Incomplete file`) và xóa partial file. Không crash. | `file_sender.py:76`, `tcp_receiver.py:201` | ✅ Pass |
| `TC-EDG-042` | P2 | 🤖 Auto | Thư mục `downloads/` bị xóa giữa chừng hoặc đặt chỉ đọc (Read-only) | `TCPServer` | 1. Xóa `DOWNLOAD_DIR`, gửi 1 file → kiểm tra tự tạo lại thư mục.<br>2. Đặt `DOWNLOAD_DIR` read-only / mock `PermissionError`, gửi 1 file. | - Xóa thư mục: `_open_unique_file` tự gọi `os.makedirs(..., exist_ok=True)` lưu thành công.<br>- Read-only: `handle_client` bắt ngoại lệ an toàn, không crash server. | `tcp_receiver.py:216,274` | ✅ Pass |
| `TC-EDG-043` | P2 | 🤖 Auto | Tên file chứa ký tự `\|`, khoảng trắng, dấu `(1)`, tiếng Việt, Emoji | Tạo file `Báo cáo \| bản (1) 🚀.txt` (hoặc truyền tên qua `pack_file_start`) | 1. Gửi file 2 lần liên tiếp tới `TCPServer`. | - Ký tự `\|` được `_sanitize_field` chuyển thành `_`, không làm vỡ header `FILE_START` / `FILE_END`.<br>- Lần 2 tự sinh hậu tố `(1)` không ghi đè. | `protocol.py:54,75` | ✅ Pass |
| `TC-EDG-044` | P3 | 🤖 Auto | Tên file siêu dài (>240 ký tự) chạm giới hạn `MAX_PATH` Windows | `TCPServer` trên Windows | 1. Gửi `FILE_START` với tên file dài 245 ký tự + `.txt` sao cho đường dẫn trong `DOWNLOAD_DIR` vượt 260 ký tự. | - Kiểm tra xem `_open_unique_file` có gặp `FileNotFoundError` / `OSError` (MAX_PATH) và có làm crash hay được bắt an toàn trong `handle_client` không. | OS Path Boundary | ✅ Pass |
| `TC-EDG-045` | P1 | 🖐️ Manual | Kéo-thả cùng lúc 5+ file vào khung chat | Chuẩn bị 5 file khác nhau (tổng ~30MB) | 1. Chọn tất cả 5 file trong File Explorer, kéo thả vào khung chat Bob. | - `DropOverlay` hiển thị đúng `"Gửi trực tiếp 5 tập tin tới Bob"`.<br>- `FileTransferTray` hiện đủ 5 dòng (có thanh cuộn dọc vì giới hạn chiều cao 3 dòng), cả 5 file đều gửi xong và khớp SHA-256 bên nhận. | Multi-file Concurrency | ⬜ |
| `TC-EDG-046` | P1 | 🔀 Hybrid | Kill tiến trình / ngắt socket người gửi ở mức 50% khi truyền file lớn | Alice và Bob đang chạy; file 100MB | 1. Alice gửi file cho Bob (hoặc script gửi tới 50% rồi `kill`/đóng socket đột ngột).<br>2. Kiểm tra UI và `downloads/` trên Bob. | - Bob cập nhật dòng trên Tray thành trạng thái lỗi đỏ + Toast lỗi.<br>- File dở dang trong `downloads/` bị xóa sạch hoàn toàn, không còn file tạm. | `tcp_receiver.py:220-234` | ✅ Pass *(Hybrid offscreen: xóa partial file, Tray & Toast báo lỗi)* |
| `TC-EDG-047` | P1 | 🔀 Hybrid | Kill tiến trình / ngắt socket người nhận ở mức 50% khi truyền file lớn | Alice mở GUI gửi file 100MB cho Bob (hoặc mock receiver đóng socket sau khi nhận 50%) | 1. Alice gửi file cho Bob.<br>2. Đạt ~50%, kill tiến trình Bob.<br>3. Quan sát Tray & `FileBubbleWidget` trên Alice. | - Alice không crash.<br>- `FileSenderThread` bắt lỗi `ConnectionResetError` / `BrokenPipeError`, Tray và `FileBubbleWidget` đổi sang trạng thái lỗi đỏ kèm thông báo lý do. | `file_sender.py:89` | ✅ Pass *(Hybrid offscreen: bắt `WinError 10054`, Tray & Bubble chuyển `error`)* |
| `TC-EDG-048` | P3 | 🖐️ Manual | Bấm `Mở file` / `Thư mục` sau khi file trên đĩa đã bị xóa thủ công | File vừa gửi/nhận xong, vẫn còn nút `Mở file` và `Thư mục` | 1. Vào ổ đĩa xóa file gốc (phía gửi) hoặc file trong `downloads/` (phía nhận).<br>2. Quay lại app bấm `Mở file` rồi bấm `Thư mục`. | - `_open_local_path` / `_open_target` kiểm tra `os.path.exists()`, không crash app khi file đã bị xóa. | `chat_bubble.py:75`, `file_transfer.py:29` | ⬜ |
| `TC-EDG-049` | P2 | 🖐️ Manual | Bấm nút `X` (ẩn dòng) trên `FileTransferTray` khi file đang `running` | Đang gửi file lớn 100MB tới Bob (`↑ Gửi`) | 1. Khi tiến độ đang ở ~20%, bấm nút `X` nhỏ ở góc phải dòng đang chạy trong `FileTransferTray`.<br>2. Quan sát Tray ở chunk tiếp theo. | - **Rủi ro phát hiện mới:** Sau khi ẩn dòng `upload` đang chạy, chunk 64KB kế tiếp gọi `update_progress()`, `_find_active_row` không thấy dòng nên tạo lại dòng mới với `direction="download"` (`↓ Nhận`) dù thực tế đang upload! | `[Phát hiện mới]` (`file_transfer.py:330-345`) | ⬜ |

---

### 2.5 Edge Cases Nội dung Tin nhắn, Composer & HTML Rendering

> **Phân bổ nhóm:** 1 🤖 Auto · 4 🖐️ Manual · 3 🔀 Hybrid

| Mã TC | Ưu tiên | Hình thức | Tên Test Case | Điều kiện tiên quyết | Các bước thực hiện | Kết quả mong đợi / Rủi ro cần kiểm chứng | Liên kết Bug / Rủi ro | Kết quả |
|---|---|---|---|---|---|---|---|---|
| `TC-EDG-050` | P2 | 🖐️ Manual | Gửi tin nhắn chỉ toàn khoảng trắng, tab hoặc nhiều `Shift+Enter` trống | Alice đang mở chat với Bob | 1. Gõ `"     "` rồi nhấn `Enter`.<br>2. Nhấn `Shift+Enter` 3 lần + dấu cách rồi bấm nút Gửi. | - Không gửi tin nhắn rỗng qua mạng, không tạo bong bóng trống. | `composer.py:207`, `main_window.py:678` | ⬜ |
| `TC-EDG-051` | P2 | 🤖 Auto | Tin nhắn chứa ký tự `\|`, dấu ngoặc kép/đơn và xuống dòng hỗn hợp | `TCPSender` ↔ `TCPServer` | 1. Gửi tin nhắn: `a\|b\|c\|\|MSG\|Fake\|5\nhello 'test' "quote"\r\nline2`. | - Ký tự `\|` và `\n` trong payload nằm sau header length nên không phá `parse_tcp_header`.<br>- Phía nhận thu được nguyên vẹn chuỗi gốc. | Protocol Framing | ✅ Pass |
| `TC-EDG-052` | P1 | 🔀 Hybrid | Gửi URL chứa tham số `&` (`https://example.com/search?a=1&b=2`) | Unit test `_format_message_html()` + kiểm tra click thực tế trên bong bóng GUI | 1. Gửi `"Xem link: https://example.com/search?a=1&b=2&c=3"`.<br>2. Assert giá trị `href` sinh ra và click thử link trên bong bóng chat. | - **Hiện trạng cần bắt (`BUG-09`):** `_format_message_html` gọi `html.escape()` trước `_URL_RE`, khiến `&` biến thành `&amp;` trước khi tạo link hoặc làm hỏng URL có ký tự đặc biệt. | `BUG-09` | ✅ Pass *(Hybrid offscreen: giữ nguyên `href` chứa `&`)* |
| `TC-EDG-053` | P1 | 🔀 Hybrid | Chống HTML/XSS Injection trong bong bóng tin nhắn và System Log | Unit test `_format_message_html()` + hiển thị thực tế trên GUI Alice/Bob | 1. Gửi `<script>alert(1)</script><img src=x onerror=alert(1)><b>InDam</b> <a href="http://evil.com">Click</a>`.<br>2. Kiểm tra hiển thị trong Chat & Log Drawer. | - Toàn bộ thẻ HTML phải hiển thị dạng chữ thuần nguyên bản, **không** bị render in đậm hay biến thành link giả `"Click"`. | Security (`chat_bubble.py`, `log_drawer.py`) | ✅ Pass *(Sau fix — Auto + Hybrid Pass: `_URL_RE` dừng ở `"`, `'`, `>`, giữ nguyên text thuần)* |
| `TC-EDG-054` | P1 | 🔀 Hybrid | Dán và gửi tin nhắn văn bản khổng lồ (`500 KB – 2 MB`) | Alice & Bob mở GUI; hoặc script bơm `MSG` 1MB vào Alice | 1. Tạo chuỗi 500.000 ký tự, dán vào `MessageComposer` nhấn `Enter` (hoặc bơm từ script). | - **Hiện trạng cần bắt (`BUG-13`):** Chưa có giới hạn `MAX_MESSAGE_CHARS`, `QTextDocument` tính wrap cho hàng trăm KB HTML làm đơ giao diện (đặc biệt phía người nhận). | `BUG-13` | ✅ Pass *(Sau fix — Auto + Hybrid Pass: chặn paste/`set_text`, `MAX_MSG_BYTES = 64 KB`, cắt gọn chiều nhận)* |
| `TC-EDG-055` | P2 | 🖐️ Manual | Gửi chuỗi dài 500 ký tự liên tục không có khoảng trắng | Alice và Bob đang chat | 1. Gửi `"A" * 500` và URL dài `"https://example.com/" + "x" * 300`. | - Kiểm tra bong bóng có tự xuống dòng / mở rộng hợp lý trong `_max_bubble_width` (≤ 520px), không bị cắt chữ hay tràn ra ngoài khung chat. | Layout (`chat_bubble.py:317`) | ⬜ |
| `TC-EDG-056` | P2 | 🖐️ Manual | Đang gõ dở tin nhắn cho Peer A rồi click chuyển sang Peer B | Có 3 peer Alice, Bob, Charlie; Alice đang chọn Bob | 1. Trong ô nhập khi đang chọn Bob, Alice gõ `"Mật khẩu là 123456"` (chưa gửi).<br>2. Alice click chuyển sang thẻ `Charlie`.<br>3. Quan sát ô nhập liệu. | - **Rủi ro phát hiện mới:** `MessageComposer` không lưu/xóa nháp theo từng peer, nên dòng `"Mật khẩu là 123456"` vẫn nằm nguyên trong ô nhập khi chuyển sang `Charlie`, dễ gây bấm nhầm `Enter` gửi nhầm người! | `[Phát hiện mới]` (`main_window.py:799`) | ⬜ |
| `TC-EDG-057` | P3 | 🖐️ Manual | Mở `EmojiPickerPopup` khi cửa sổ nằm sát cạnh trên / cạnh phải màn hình | Di chuyển cửa sổ ứng dụng lên sát mép trên màn hình | 1. Mở khung chat với 1 peer, kéo cửa sổ sát cạnh trên cùng (hoặc thu nhỏ chiều cao và kéo sát mép trên/phải).<br>2. Bấm nút biểu tượng mặt cười (Emoji). | - **Hiện trạng cần bắt (`BUG-19`):** Popup luôn mở ở `y = -height - 8` phía trên nút emoji, dẫn tới bị tràn cắt ra ngoài mép trên màn hình không bấm chọn được emoji. | `BUG-19` | ⬜ |

---

### 2.6 Edge Cases GUI, Kéo-thả, Toast, Scroll, Resize & Vòng đời App

> **Phân bổ nhóm:** 0 🤖 Auto · 10 🖐️ Manual · 3 🔀 Hybrid

| Mã TC | Ưu tiên | Hình thức | Tên Test Case | Điều kiện tiên quyết | Các bước thực hiện | Kết quả mong đợi / Rủi ro cần kiểm chứng | Liên kết Bug / Rủi ro | Kết quả |
|---|---|---|---|---|---|---|---|---|
| `TC-EDG-058` | P3 | 🖐️ Manual | Kéo-thả một thư mục (folder) hoặc hỗn hợp thư mục + file vào khung chat | Alice đang mở chat với Bob | 1. Kéo 1 thư mục từ Explorer thả vào khung chat.<br>2. Kéo chọn 1 thư mục + 1 file thả vào khung chat. | - **Hiện trạng cần bắt (`BUG-20`):** Thư mục bị bỏ qua im lặng ở `_extract_drop_files()`, người dùng không nhận được bất kỳ thông báo nào lý do thư mục không được gửi. | `BUG-20` | ⬜ |
| `TC-EDG-059` | P3 | 🖐️ Manual | Kéo-thả file gửi ngay không có bước xác nhận | Alice đang mở chat với Bob | 1. Kéo nhầm 1 file bất kỳ lướt qua và thả vào khung chat. | - **Hiện trạng cần bắt (`BUG-20`):** File bị gửi đi ngay lập tức không có hộp thoại xác nhận `QMessageBox.question`, dễ gửi nhầm file nhạy cảm. | `BUG-20` | ⬜ |
| `TC-EDG-060` | P2 | 🖐️ Manual | Kéo-thả ở trạng thái không hợp lệ & Hủy kéo giữa chừng | Test ở 3 trạng thái: `WelcomeView`, `Peer Offline`, `Peer Online` | 1. Kéo file vào vùng chat khi đang ở `WelcomeView` hoặc khi peer đang offline.<br>2. Kéo file vào vùng chat peer online làm hiện `DropOverlay`, sau đó kéo chuột ra ngoài cửa sổ rồi thả.<br>3. Kéo-thả một đoạn text/URL từ trình duyệt vào khung chat. | - Trạng thái không hợp lệ: từ chối drop (`event.ignore()`), không gửi file.<br>- Kéo ra ngoài không thả: `dragLeaveEvent` ẩn sạch `DropOverlay` (không bị kẹt lớp phủ che màn hình).<br>- Kéo text/URL: không crash. | `main_window.py:572-604` | ⬜ |
| `TC-EDG-061` | P3 | 🖐️ Manual | Click lặp lại vào chính peer đang được chọn | Alice đang mở chat với Bob (có ~50 tin nhắn) | 1. Click liên tiếp 5 lần vào thẻ `Bob` đang active trên sidebar. | - **Hiện trạng cần bắt (`BUG-18`):** Mỗi lần click đều xóa toàn bộ widget và dựng lại khung chat từ đầu gây nhấp nháy không cần thiết. | `BUG-18` | ⬜ |
| `TC-EDG-062` | P3 | 🖐️ Manual | Thay đổi kích thước cửa sổ / kéo `QSplitter` liên tục khi lịch sử chat dài | Khung chat đang có >200 tin nhắn | 1. Nắm cạnh cửa sổ hoặc thanh chia `QSplitter` kéo giãn qua lại liên tục trong 5 giây. | - **Hiện trạng cần bắt (`BUG-21`):** Không debounce nên mỗi sự kiện `Resize` lặp `O(n)` dựng lại `QTextDocument` cho toàn bộ 200+ bong bóng gây giật/lag khung hình. | `BUG-21` | ⬜ |
| `TC-EDG-063` | P2 | 🔀 Hybrid | Bắn liên tiếp 5–10 thông báo Toast trong <1 giây | Alice mở GUI; dùng script giả lập 8 peer online/offline hoặc nhiều file xong liên tiếp trong <1s | 1. Kích hoạt 8 sự kiện tạo Toast dồn dập.<br>2. Đợi 5 giây cho tới khi tất cả Toast tự tắt. | - Trên màn hình chỉ hiện tối đa 3 Toast xếp chồng.<br>- **Hiện trạng cần bắt (`BUG-17`):** Toast cũ nhất bị ép xóa bằng `_remove_toast` nhưng không dừng `_timer`/`_anim`, tiềm ẩn lỗi animation/timer truy cập vào widget đã `deleteLater()`. | `BUG-17` | ✅ Pass *(Hybrid offscreen: tối đa 3 Toast, dừng sạch timer/anim & tự tắt)* |
| `TC-EDG-064` | P3 | 🖐️ Manual | Tạm dừng Toast khi rê chuột (Hover) & đóng thủ công bằng nút `X` | Có 1 Toast đang hiển thị | 1. Đưa con trỏ chuột vào bên trong Toast giữ 5 giây.<br>2. Đưa chuột ra ngoài.<br>3. Ở một Toast khác, bấm nút `X`. | - Khi đang hover: Toast không tự biến mất.<br>- Sau khi đưa chuột ra: Toast tự mờ đi và biến mất sau ~1.6s.<br>- Bấm `X`: Toast đóng ngay mượt mà. | `toast.py:121-140` | ⬜ |
| `TC-EDG-065` | P3 | 🔀 Hybrid | Badge Unread vượt quá 99 (`100+` tin chưa đọc) | Alice mở `WelcomeView`; script Bob bắn 105 tin `MSG` trong 1 giây | 1. Chờ script gửi đủ 105 tin.<br>2. Quan sát thẻ `Bob` trên sidebar. | - Badge đỏ trên thẻ `Bob` hiển thị `99+`, co giãn chiều rộng hợp lý không bị cắt chữ hay đẩy vỡ thẻ peer. | `peer_item.py:166` | ✅ Pass *(Hybrid offscreen: hiển thị `99+`, `width=51 >= text_w=39`)* |
| `TC-EDG-066` | P2 | 🖐️ Manual | Cuộn lên đọc tin cũ khi tin mới liên tiếp đổ về & nút nổi `"Tin mới"` | Khung chat với Bob có >50 tin nhắn | 1. Cuộn thanh cuộn lên đầu (xem tin cũ nhất).<br>2. Bob gửi 3 tin mới.<br>3. Bấm nút nổi `"Tin mới"` ở góc dưới phải. | - Khung chat **không** tự kéo tụt xuống đáy làm mất chỗ đang đọc.<br>- Nút nổi `"Tin mới"` xuất hiện; khi bấm vào sẽ cuộn mượt xuống tin nhắn mới nhất và ẩn nút đi. | `main_window.py:641-670` | ⬜ |
| `TC-EDG-067` | P3 | 🔀 Hybrid | Giới hạn 500 dòng của `SystemLogDrawer`, bộ đếm `Log (N)` & nút `Xóa` | Đang đóng ngăn `Log`; dùng script sinh >510 sự kiện log (hoặc tin unread/peer) | 1. Kiểm tra nhãn nút `Log (N)` khi đóng.<br>2. Mở drawer kiểm tra số dòng tối đa và bấm `Xóa`. | - Khi đóng: nút hiện `Log (N)` tăng dần; khi mở: reset nhãn về `Log`.<br>- Số dòng giữ tối đa `500` (`maxlen=500`), không tăng RAM vô hạn.<br>- Bấm `Xóa`: xóa sạch log, bộ đếm về `0`. | `log_drawer.py:48,128` | ✅ Pass *(Hybrid offscreen: `Log (516)` → reset `Log`, giữ 500 dòng, `Xóa` về `0`)* |
| `TC-EDG-068` | P3 | 🖐️ Manual | Đổi Light ↔ Dark Mode khi mọi thành phần UI phụ đang mở đồng thời | Đang mở chat với peer offline (`OfflineBanner`), có dòng trong `FileTransferTray` (success + error), mở `LogDrawer`, mở `Toast` | 1. Bấm chuyển đổi qua lại Light ↔ Dark Mode 3 lần liên tiếp. | - Mọi thành phần đều cập nhật bảng màu chính xác (`OfflineBanner`, `FileTransferTray`, `LogDrawer`, `Toast`, `ChatBubble`, `FileBubble`, `Composer`), không còn mảng trắng/đen lạc tông. | `main_window.py:484-530` | ⬜ |
| `TC-EDG-069` | P3 | 🖐️ Manual | Tìm kiếm peer theo thời gian thực khi có peer mới vào hoặc đi offline | Đang gõ `"bob"` vào ô `Tìm theo tên hoặc IP...` | 1. Cho `Charlie` online (không khớp `"bob"`).<br>2. Cho `Bob2` online (khớp `"bob"`).<br>3. Cho `Bob` và `Bob2` offline sau 10s. | - `Charlie` bị ẩn đúng theo bộ lọc hiện tại.<br>- `Bob2` tự hiện ra trong kết quả lọc.<br>- Khi cả `Bob` và `Bob2` offline nhưng `Charlie` vẫn online: hiển thị `"Không tìm thấy thiết bị khớp với 'bob'."`. | `main_window.py:1099-1116` | ⬜ |
| `TC-EDG-070` | P3 | 🖐️ Manual | Tắt ứng dụng và mở lại kiểm tra lịch sử trò chuyện | Alice đã chat nhiều tin với Bob | 1. Đóng hẳn ứng dụng Alice.<br>2. Mở lại `python app.py --name Alice --port 5001` và chọn lại Bob. | - **Hiện trạng cần bắt (`BUG-22`):** `self.chat_history` chỉ lưu trên RAM nên toàn bộ lịch sử tin nhắn & thẻ file trước đó bị mất trắng khi mở lại app. | `BUG-22` | ⬜ |

---

## 4. PHẦN 3: Ma trận Truy vết & Phân nhóm Thực thi

### 4.1 Đối chiếu Yêu cầu & Tiêu chí Chấm điểm (Assignment Brief Rubric)

| Hạng mục Brief / Rubric | Trọng số | Test Cases Phần 1 (Brief) | Test Cases Phần 2 (Edge Cases) |
|---|---:|---|---|
| **1. UDP Discovery, Online List, Status** | 15% | `TC-BRF-001` → `TC-BRF-015` | `TC-EDG-003` → `TC-EDG-013`, `TC-EDG-031`, `TC-EDG-035`, `TC-EDG-069` |
| **2. TCP Chat (Đa peer, Unread, Mọi lúc)** | 20% | `TC-BRF-016` → `TC-BRF-028` | `TC-EDG-026` → `TC-EDG-032`, `TC-EDG-050` → `TC-EDG-056`, `TC-EDG-065`, `TC-EDG-070` |
| **3. File Transfer + Progress + Song song Chat** | 15% | `TC-BRF-029` → `TC-BRF-038` | `TC-EDG-033`, `TC-EDG-034`, `TC-EDG-036` → `TC-EDG-049` |
| **4. UI không bị gián đoạn khi đang nhập / UX** | 15% | `TC-BRF-022`, `TC-BRF-023`, `TC-BRF-053` → `TC-BRF-055` | `TC-EDG-056` → `TC-EDG-068` |
| **5. Protocol Design & Message Framing** | 10% | `TC-BRF-039` → `TC-BRF-044` | `TC-EDG-012` → `TC-EDG-025` |
| **6. Error Handling & Stability** | 10% | `TC-BRF-045` → `TC-BRF-050` | `TC-EDG-001`, `TC-EDG-002`, `TC-EDG-029`, `TC-EDG-030`, `TC-EDG-041`, `TC-EDG-042`, `TC-EDG-046` → `TC-EDG-048` |
| **7. Wireshark, Report & Live Demo (≥2 máy)** | 15% | `TC-BRF-010`, `TC-BRF-051`, `TC-BRF-052` | `TC-EDG-011` |

### 4.2 Đối chiếu Toàn bộ Bugs trong `PLAN/BUGS.md`

| Mã Bug / Info | Mức độ | Mô tả tóm tắt | Test Case tái hiện / kiểm chứng | Hình thức chính |
|---|:---:|---|---|---|
| **BUG-01** | 🔴 High | File nhận không hiển thị trong khung chat phía người nhận | `TC-BRF-037` | 🖐️ Manual |
| **BUG-02** | 🔴 High | Chuyển chat khi đang gửi file làm thẻ file kẹt `"Đang gửi..."` | `TC-EDG-039` | 🖐️ Manual |
| **BUG-03** | 🔴 High | Gửi tin chạy đồng bộ trên Main Thread (đơ UI) & xóa ô nhập trước khi gửi thành công | `TC-BRF-046`, `TC-EDG-029` | 🔀 Hybrid / 🖐️ Manual |
| **BUG-04** | 🔴 High | Lỗi bind port `5000`/`9999` bị nuốt im lặng & Windows `SO_REUSEADDR` trùng port TCP | `TC-BRF-049`, `TC-EDG-001`, `TC-EDG-002`, `TC-EDG-003` | 🔀 Hybrid / 🖐️ Manual |
| **BUG-05** | 🟠 Medium | `--name` chứa `\|`/khoảng trắng tự thấy chính mình; trùng tên `"User"` làm mất peer | `TC-BRF-004`, `TC-EDG-007`, `TC-EDG-008` | 🤖 Auto |
| **BUG-06** | 🟠 Medium | Race condition badge Unread ảo, mất timestamp thực & thiếu preview/toast unread | `TC-BRF-024`, `TC-BRF-025`, `TC-EDG-026`, `TC-EDG-027` | 🔀 Hybrid / 🖐️ Manual |
| **BUG-07** | 🟠 Medium | Trùng tên file khi gửi/nhận song song làm lẫn lộn `FileTransferTray` & `FileBubbleWidget` | `TC-EDG-033`, `TC-EDG-034`, `TC-EDG-040` | 🔀 Hybrid |
| **BUG-08** | 🟠 Medium | Thiếu bảo vệ frame `TCPServer` (quên `on_file_failed` ở `FILE_START`, bỏ qua tên `FILE_END`, không giới hạn RAM `recv_exact`, path traversal `\`) | `TC-EDG-017`, `TC-EDG-018`, `TC-EDG-020`, `TC-EDG-022`, `TC-EDG-023` | 🤖 Auto / 🔀 Hybrid |
| **BUG-09** | 🟠 Medium | URL chứa `&` bị `html.escape()` làm hỏng liên kết | `TC-EDG-052` | 🔀 Hybrid |
| **BUG-10** | 🟠 Medium | `WelcomeView` chèn trực tiếp `username` vào HTML không escape | `TC-EDG-009` | 🔀 Hybrid |
| **BUG-11** | 🟠 Medium | Dựng lại QSS ở mỗi chunk 64KB gây tốn CPU/lag khi truyền file lớn | `TC-EDG-038` | 🖐️ Manual |
| **BUG-12** | 🟠 Medium | UDP `255.255.255.255` đi nhầm card ảo Windows & thiếu lock cho `self._sock` | `TC-BRF-010`, `TC-EDG-011`, `TC-EDG-031` | 🖐️ Manual / 🤖 Auto |
| **BUG-13** | 🟠 Medium | Không giới hạn độ dài tin nhắn văn bản | `TC-EDG-054` | 🔀 Hybrid |
| **BUG-14** | 🟡 Low | `UDPBroadcaster` ghi đè thuộc tính `threading.Thread.name` | Kiểm tra code / debug thread name | 🤖 Auto (Unit) |
| **BUG-15** | 🟡 Low | Race condition nhỏ khi đóng socket TCP cũ lúc peer đổi IP/Port | `TC-EDG-008`, `TC-EDG-030` | 🤖 Auto |
| **BUG-16** | 🟡 Low | `ReaperThread` tắt chậm tối đa 1s & thiếu `try/except` quanh callback | `TC-EDG-035` | 🤖 Auto |
| **BUG-17** | 🟡 Low | `ToastManager._remove_toast()` không dừng `_timer` và `_anim` trước khi `deleteLater()` | `TC-EDG-063` | 🔀 Hybrid |
| **BUG-18** | 🟡 Low | Click lại vào peer đang chọn vẫn tải lại toàn bộ khung chat | `TC-EDG-061` | 🖐️ Manual |
| **BUG-19** | 🟡 Low | `EmojiPickerPopup` có thể tràn khỏi mép trên/phải màn hình | `TC-EDG-057` | 🖐️ Manual |
| **BUG-20** | 🟡 Low | Kéo-thả file gửi ngay không xác nhận; kéo-thả thư mục bị bỏ qua im lặng | `TC-EDG-058`, `TC-EDG-059` | 🖐️ Manual |
| **BUG-21** | 🟡 Low | Resize cửa sổ cập nhật toàn bộ bong bóng `O(n)` không debounce | `TC-EDG-062` | 🖐️ Manual |
| **BUG-22** | 🟡 Low | Lịch sử chat chỉ lưu RAM, mất hết khi đóng app | `TC-EDG-070` | 🖐️ Manual |
| **INFO-01..04** | 🟢 Info | Callback thread-safe từ `FileSenderThread`, `recv(1)` ở `recv_line`, cache icon, chưa có dấu tích `✓/✓✓` | `TC-BRF-032`, `TC-BRF-042`, `TC-EDG-068` | 🖐️ Manual / 🤖 Auto |

### 4.3 Phân nhóm Thực thi Nhanh: Auto / Hybrid / Manual

#### A. Nhóm Tự động trong `tests/auto/` (56 Test Cases — Đã triển khai bằng `unittest`: 56 ✅ Pass / 0 ❌ Fail)
> Chi tiết từng lần chạy xem tại [Auto_Test_Report.md](../../tests/test_reports/Auto_Test_Report.md) và [test_report_28_11_Hưng.md](../../tests/test_reports/test_report_28_11_Hưng.md). Lệnh chạy: `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`.

| Cụm / File test thực tế | Danh sách mã Test Case | Tổng | ✅ Pass | ❌ Fail |
|---|---|---:|---:|---:|
| **Protocol & Framing** ([tests/auto/test_protocol.py](../../tests/auto/test_protocol.py)) | `TC-BRF-039`, `TC-BRF-040`, `TC-BRF-041`, `TC-BRF-042`, `TC-BRF-043`, `TC-BRF-044`, `TC-EDG-014`, `TC-EDG-015`, `TC-EDG-016`, `TC-EDG-017`, `TC-EDG-018`, `TC-EDG-019`, `TC-EDG-051` | 13 | 13 | 0 |
| **UDP Discovery & CLI** ([tests/auto/test_udp_cli.py](../../tests/auto/test_udp_cli.py)) | `TC-BRF-002`, `TC-BRF-004`, `TC-BRF-006`, `TC-BRF-014`, `TC-EDG-004`, `TC-EDG-005`, `TC-EDG-006`, `TC-EDG-007`, `TC-EDG-008`, `TC-EDG-012`, `TC-EDG-031`, `TC-EDG-035` | 12 | 12 | 0 |
| **TCP Chat & Concurrency** ([tests/auto/test_tcp_chat.py](../../tests/auto/test_tcp_chat.py)) | `TC-BRF-018`, `TC-BRF-019`, `TC-BRF-021`, `TC-BRF-027`, `TC-EDG-025`, `TC-EDG-030`, `TC-EDG-032` | 7 | 7 | 0 |
| **File Transfer & Security** ([tests/auto/test_file_transfer.py](../../tests/auto/test_file_transfer.py)) | `TC-BRF-033`, `TC-BRF-034`, `TC-BRF-035`, `TC-BRF-036`, `TC-BRF-047`, `TC-BRF-048`, `TC-EDG-020`, `TC-EDG-021`, `TC-EDG-023`, `TC-EDG-024`, `TC-EDG-036`, `TC-EDG-037`, `TC-EDG-041`, `TC-EDG-042`, `TC-EDG-043`, `TC-EDG-044` | 16 | 16 | 0 |
| **Lifecycle & GUI Offscreen** ([tests/auto/test_app_gui.py](../../tests/auto/test_app_gui.py)) | `TC-BRF-022`, `TC-BRF-023`, `TC-BRF-049`, `TC-EDG-003`, `TC-EDG-009`, `TC-EDG-013`, `TC-EDG-053`, `TC-EDG-054` | 8 | 8 | 0 |
| **Tổng Auto** | | **56** | **56** | **0** |

#### B. Nhóm 🔀 Hybrid (27 Test Cases — script/unit test hỗ trợ + xác minh GUI)
| Hướng dẫn phối hợp | Danh sách mã Test Case | Số lượng |
|---|---|---:|
| **Script giả lập peer / bơm gói UDP & TCP vào GUI thật** | `TC-BRF-003`, `TC-BRF-009`, `TC-BRF-012`, `TC-BRF-015`, `TC-BRF-017`, `TC-BRF-024`, `TC-BRF-025`, `TC-EDG-013`, `TC-EDG-022`, `TC-EDG-026`, `TC-EDG-028`, `TC-EDG-063`, `TC-EDG-065`, `TC-EDG-067` | 14 |
| **Script chiếm port / ngắt kết nối giữa chừng khi đang thao tác GUI** | `TC-BRF-046`, `TC-BRF-049`, `TC-EDG-001`, `TC-EDG-003`, `TC-EDG-033`, `TC-EDG-034`, `TC-EDG-040`, `TC-EDG-046`, `TC-EDG-047` | 9 |
| **Unit test HTML/Text helper + kiểm chứng hiển thị GUI** | `TC-EDG-009`, `TC-EDG-052`, `TC-EDG-053`, `TC-EDG-054` | 4 |
| **Tổng Hybrid** | | **27** |

#### C. Nhóm 🖐️ Manual (50 Test Cases — chạy tay trên GUI & mạng thật)
| Phạm vi thực hiện | Danh sách mã Test Case | Số lượng |
|---|---|---:|
| **Chạy tay trên 1 máy (GUI, Composer, Drag & Drop, Theme, Layout)** | `TC-BRF-001`, `TC-BRF-005`, `TC-BRF-007`, `TC-BRF-008`, `TC-BRF-011`, `TC-BRF-013`, `TC-BRF-016`, `TC-BRF-020`, `TC-BRF-022`, `TC-BRF-023`, `TC-BRF-026`, `TC-BRF-028`, `TC-BRF-029`, `TC-BRF-030`, `TC-BRF-031`, `TC-BRF-032`, `TC-BRF-037`, `TC-BRF-038`, `TC-BRF-045`, `TC-BRF-050`, `TC-BRF-053`, `TC-BRF-054`, `TC-BRF-055`, `TC-EDG-002`, `TC-EDG-010`, `TC-EDG-027`, `TC-EDG-038`, `TC-EDG-039`, `TC-EDG-045`, `TC-EDG-048`, `TC-EDG-049`, `TC-EDG-050`, `TC-EDG-055`, `TC-EDG-056`, `TC-EDG-057`, `TC-EDG-058`, `TC-EDG-059`, `TC-EDG-060`, `TC-EDG-061`, `TC-EDG-062`, `TC-EDG-064`, `TC-EDG-066`, `TC-EDG-068`, `TC-EDG-069`, `TC-EDG-070` | 45 |
| **Chạy tay trên 2–3 máy LAN/Wi-Fi thật & Wireshark** | `TC-BRF-010`, `TC-BRF-051`, `TC-BRF-052`, `TC-EDG-011`, `TC-EDG-029` | 5 |
| **Tổng Manual** | | **50** |
