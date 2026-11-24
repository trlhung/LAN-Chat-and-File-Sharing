# Ghi nhận Vấn đề & Xung đột Thiết kế (Implementation Notes & Issue Tracker)

> **Tài liệu đối chiếu:** [implementation_plan.md](./implementation_plan.md)  
> **Cập nhật lần cuối:** 2026-11-24  
> **Mục đích:** Theo dõi các điểm xung đột kiến trúc, sai khác chữ ký hàm (interface mismatch), và các edge-case phát hiện trong quá trình xây dựng thực tế để cả nhóm thống nhất xử lý khi ghép nối (`app.py`) và hoàn thiện Milestone 3–4.

---

## 1. Vấn đề Nghiêm trọng / Cần Thống nhất Ngay (High Priority)

### [ ] 1.1. Conflict về Gửi/Nhận File Song Song với Chat (`FileSenderThread` vs `TCPSender` vs `TCPServer`)
* **Yêu cầu gốc:** *"Vừa gửi file vừa chat bình thường (không block luồng chat)."*
* **Mô tả xung đột với Plan gốc:**
  1. Trong `PLAN/implementation_plan.md` (Mục 4.2), `FileSenderThread.__init__` được thiết kế nhận vào `sock: socket.socket` (dễ dẫn tới việc dùng chung socket TCP đã cache trong `TCPSender.connect_to_peer()`).
  2. Nếu `FileSenderThread` và `TCPSender.send_chat_message()` dùng **chung một TCP socket**:
     * Gửi không khóa: các byte của `MSG|...` và `FILE_CHUNK|...` bị trộn lẫn (interleave) trên byte stream → làm hỏng framing tại `TCPServer.recv_line()` / `recv_exact()`.
     * Gửi có khóa cho cả file: luồng chat bị block hoàn toàn cho tới khi truyền xong toàn bộ file.
  3. Hiện tại `TCPServer.handle_client()` (`network/tcp_receiver.py`) đọc tuần tự từng frame trên một kết nối và chỉ giữ một biến `current_file` cho mỗi socket.
* **Hướng xử lý đề xuất:**
  * **Phía Member A (`FileSenderThread`):** Mở **một kết nối TCP riêng biệt** tới `(peer.ip, peer.tcp_port)` cho mỗi lần gửi file (tự `connect` → gửi `FILE_START`, `FILE_CHUNK`, `FILE_END` → tự `close`), **không** dùng chung socket chat của `TCPSender`.
  * **Phía Member B (`TCPServer`):** Khi `FileSenderThread` mở kết nối riêng, `TCPServer.accept()` sẽ tự spawn một worker `handle_client` riêng cho file, chạy song song hoàn toàn với worker đang giữ kênh chat.

---

### [x] 1.2. `on_peer_disconnected` bị kích hoạt nhầm khi đóng socket truyền file
* **Vị trí:** `network/tcp_receiver.py` (khối `finally` trong `TCPServer.handle_client`).
* **Mô tả vấn đề:**
  * Hiện tại mọi worker `handle_client` khi thoát (kể cả kết nối tạm dùng để gửi xong 1 file rồi đóng) đều gán `peer_name` (từ `FILE_START`) và gọi `self.on_peer_disconnected(peer_name)`.
  * Nếu sau này `app.py` dùng `on_peer_disconnected` để đánh dấu peer offline hoặc hiện thông báo mất kết nối chat, thì cứ gửi xong 1 file là hệ thống hiểu nhầm peer đã ngắt kết nối.
* **Hướng xử lý đề xuất:**
  * Phân biệt loại kết nối trong `handle_client` (ví dụ chỉ gọi `on_peer_disconnected` khi kết nối đó nhận `BYE` hoặc là phiên chat, không gọi cho phiên chỉ truyền file), **hoặc** truyền thêm lý do/loại phiên, **hoặc** ở `app.py` chỉ coi peer offline dựa trên `UDPListener` timeout 10s / bản tin `BYE` chủ động.
* **Trạng thái (2026-11-24):** Đã sửa & kiểm thử qua loopback. `handle_client()` dùng biến `is_chat_session` (chỉ bật `True` khi nhận `TYPE_MSG` hoặc `TYPE_BYE`) và khối `finally` chỉ gọi `on_peer_disconnected(peer_name)` khi `is_chat_session` đúng — các kết nối chỉ truyền file không còn kích hoạt nhầm callback này.

---

### [ ] 1.3. Nguy cơ hiển thị trùng tin nhắn giữa `UnreadStore` và `MainWindow`
* **Vị trí:** `gui/main_window.py` (`display_incoming_message`, `on_peer_selected`) và `core/unread_store.py`.
* **Mô tả xung đột:**
  * `MainWindow.display_incoming_message(sender, text)` **đã tự lưu** tin vào `self.chat_history[sender]` và **tự tăng** `self.unread_counts[sender]` nếu `sender` không phải `current_partner`.
  * Đồng thời `MainWindow.on_peer_selected()` lại gọi `self.select_peer_callback(peer_name)` (theo Plan dùng để gọi `UnreadStore.get_and_clear_unread(peer_name)`) rồi append các tin trả về vào `self.chat_history[peer_name]`.
  * Nếu `app.py` vừa lưu tin chưa đọc vào `UnreadStore`, vừa emit `sig_chat_message_received` cho mọi tin nhắn đến, thì khi người dùng bấm vào peer đó, tin nhắn chưa đọc sẽ bị **lặp 2 lần**.
* **Hướng xử lý đề xuất (chọn 1 trong 2 khi ghép `app.py`):**
  * **Cách A:** Khi tin đến từ peer không phải `current_partner`, chỉ đẩy vào `UnreadStore` và emit `sig_unread_updated(sender, count)` (không emit `sig_chat_message_received`); khi bấm chọn peer thì `select_peer_callback` lấy từ `UnreadStore` ra hiển thị.
  * **Cách B:** Luôn emit `sig_chat_message_received` để `MainWindow` quản lý `chat_history` & `unread_counts`, còn `UnreadStore` đồng bộ trạng thái hoặc không gắn `select_peer_callback` trả về list nữa. *(Cách A bám sát vai trò `UnreadStore` của Member B hơn).*

---

## 2. Sai khác Giao diện & Callback giữa các Module (Medium Priority)

### [ ] 2.1. Sai khác cấu trúc File: Gộp `file_receiver.py` vào `tcp_receiver.py`
* **Mô tả:** Plan Mục 5 & Milestone 4 liệt kê file riêng `network/file_receiver.py`, nhưng Plan Mục 4.3 lại đặt các callback file vào `TCPServer`. Thực tế triển khai đã gộp phần nhận `FILE_START` / `FILE_CHUNK` / `FILE_END` vào `network/tcp_receiver.py`.
* **Ảnh hưởng:** Không lỗi kỹ thuật (gộp vào `TCPServer` là hợp lý vì cả chat và file dùng chung cổng TCP lắng nghe), nhưng cần thống nhất bỏ `file_receiver.py` khỏi sơ đồ cấu trúc trong báo cáo cuối kỳ (hoặc tách helper lưu file nếu muốn gọn code).

---

### [ ] 2.2. Sai khác chữ ký hàm (`Signature Mismatch`) so với Plan gốc
Cần lưu ý khi viết `app.py` và khi Member A viết các module Sender:
1. **`UDPListener.__init__`** (`network/udp_receiver.py`):
   * Plan: `(udp_port=9999, on_peer_updated=..., on_peer_offline=...)`
   * Thực tế: `(my_name: str, udp_port: int = 9999, ...)` — có thêm `my_name` ở đầu để lọc gói `HELLO` của chính mình.
2. **`MainWindow.__init__`** (`gui/main_window.py`):
   * Plan: `(username: str, my_tcp_port: int)`
   * Thực tế: `(username: str, my_ip: str, my_tcp_port: int)` — cần truyền thêm `my_ip`.
3. **Format gói tin `FILE_*`** (`network/protocol.py`):
   * Plan chưa quy định chi tiết các trường; code thực tế đã chốt chuẩn:
     * `FILE_START|sender_name|filename|file_size\n`
     * `FILE_CHUNK|chunk_length\n<raw_bytes>`
     * `FILE_END|filename\n`
   * Member A (`file_sender.py` / `tcp_sender.py`) cần import trực tiếp các hàm `pack_msg`, `pack_bye`, `pack_file_start`, `pack_file_chunk`, `pack_file_end` từ `network/protocol.py` để tránh lệch format.

---

### [ ] 2.3. Thiếu callback báo lỗi khi nhận file thất bại & lệch chữ ký `sig_file_completed`
* **Vị trí:** `network/tcp_receiver.py` vs `gui/main_window.py`.
* **Mô tả:**
  * `TCPServer` có `on_file_completed(filename, save_path)` (2 tham số, chỉ gọi khi thành công) và **chưa có callback khi nhận file bị đứt giữa chừng / sai `expected_size`**.
  * `MainWindow.sig_file_completed` nhận `(filename: str, is_success: bool, msg: str)` (3 tham số).
* **Hướng xử lý đề xuất:**
  * Bổ sung callback (hoặc tham số `is_success, message` trong `on_file_failed` / `on_file_completed`) ở `TCPServer` để khi xóa partial file thì GUI cập nhật trạng thái lỗi `❌` và tự ẩn thanh progress bar, tránh treo thanh progress ở mức dở dang.
* **Tiến độ (2026-11-24):**
  * `[x]` Phía Receiver (`network/tcp_receiver.py`) đã thêm callback `on_file_failed(filename, reason)` và gọi khi thiếu byte lúc `FILE_END` hoặc khi đứt kết nối giữa chừng ở `finally` (đã test loopback).
  * `[ ]` Ghi chú nhỏ: type hint tại `TCPServer.__init__` dòng 27 đang ghi `Callable[[str], None]` thay vì `Callable[[str, str], None]` (không gây lỗi runtime).
  * `[ ]` Cần nối `on_file_completed` và `on_file_failed` vào `MainWindow.sig_file_completed(filename, is_success, msg)` khi viết `app.py`.

---

### [ ] 2.4. Thanh tiến độ GUI dùng chung cho mọi lần truyền file
* **Vị trí:** `gui/main_window.py` (`file_progress_box`, `file_progress_bar`).
* **Mô tả:** UI hiện chỉ có **1 thanh progress bar duy nhất** cho cả gửi và nhận file. Nếu người dùng vừa gửi file vừa nhận file cùng lúc, % tiến độ của 2 file sẽ ghi đè qua lại trên cùng một thanh.
* **Hướng xử lý:** Chấp nhận giới hạn UI ở mức cơ bản (hoặc mở rộng thành danh sách/nhiều progress bar theo `filename` nếu có thời gian ở Milestone 4–5).

---

## 3. Các Điểm Nhỏ & Edge-Case Cần Cải thiện (Low Priority)

### [x] 3.1. `TCPServer.recv_line()` chưa phân biệt EOF sạch và dòng trống `"\n"`
* **Vị trí:** `network/tcp_receiver.py` (`recv_line` và `handle_client`).
* **Mô tả:** Type hint đã ghi `-> Optional[str]`, nhưng bên trong vẫn `return ""` khi EOF sạch (`not byte and not buf`). Nếu vô tình có 1 dòng trống `\n`, `if not header_line: break` sẽ đóng kết nối nhầm.
* **Cách sửa:** Trả về `None` khi EOF sạch (và kiểm tra `if header_line is None: break`; nếu `header_line == ""` thì `continue`).
* **Trạng thái (2026-11-24):** Đã sửa & kiểm thử. `recv_line()` trả về `None` khi gặp EOF sạch, còn `handle_client()` kiểm tra `if header_line is None: break` và bỏ qua dòng trống (`if header_line.strip() == "": continue`).

### [x] 3.2. Tránh ghi đè file trùng tên & kiểm tra tên file rỗng trong `downloads/`
* **Vị trí:** `network/tcp_receiver.py` (xử lý `TYPE_FILE_START`).
* **Mô tả:**
  * `open(current_save_path, "wb")` sẽ ghi đè nếu trong `downloads/` đã có sẵn file trùng tên (hoặc nếu 2 peer gửi cùng tên file song song). Có thể thêm hậu tố `(1)`, `(2)` nếu file đã tồn tại.
  * Nên kiểm tra `current_filename` khác rỗng và không phải `.` / `..` trước khi `open`.
* **Trạng thái (2026-11-24):** Đã sửa & kiểm thử. `TYPE_FILE_START` chặn filename rỗng / `.` / `..` và dùng `_open_unique_file()` mở file atomic bằng mode `"xb"` (`stem (1).ext`, `stem (2).ext`, ...) — đã kiểm chứng qua test trùng tên (`dup.txt`, `dup (1).txt`). *(Ghi chú dọn dẹp: helper `_resolve_unique_path()` ở dòng 269–282 hiện không còn được gọi).*

### [ ] 3.3. Kiểm tra chặt hơn dữ liệu đầu vào trong `network/protocol.py`
* **Vị trí:** `parse_hello_packet()` và `parse_tcp_header()`.
* **Mô tả:**
  * `parse_hello_packet` chưa kiểm tra `name` rỗng hoặc `1 <= tcp_port <= 65535`.
  * `parse_tcp_header` dùng `header_line.strip()` thay vì `rstrip("\r\n")`, và chưa kiểm tra `sender` / `filename` rỗng.
* **Tiến độ (2026-11-24):**
  * `[x]` `parse_hello_packet()` đã kiểm tra `name` rỗng và `1 <= tcp_port <= 65535`; `parse_tcp_header()` đã đổi sang `header_line.rstrip("\r\n")`.
  * `[ ]` Còn thiếu: `parse_tcp_header()` vẫn nhận `sender` rỗng (`MSG||5`, `BYE|`, `FILE_START|||10`) và `filename` rỗng (`FILE_START`, `FILE_END`); `parse_hello_packet()` có thể `strip()` thêm `name` để chặn tên chỉ toàn khoảng trắng.

### [ ] 3.4. Chú ý khi test 2 instance trên cùng 1 máy (Windows)
* Khi chạy 2 instance trên 1 máy để test UDP port `9999`: kiểm tra hành vi `SO_REUSEADDR` với UDP broadcast trên Windows (có thể chỉ 1 hoặc cả 2 socket nhận được broadcast tùy phiên bản/cấu hình Windows); khi demo chính thức cần test trên **2 máy LAN/Wi-Fi riêng** theo đúng yêu cầu đề bài.
