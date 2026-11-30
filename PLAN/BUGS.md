# 🐛 Tổng hợp Bugs & Issues — P2P LAN Chat & File Sharing

> **Ngày rà soát:** 28/11/2026  
> **Tổng số:** 26 mục — **22 lỗi thực tế** (`4 High`, `9 Medium`, `9 Low`) + **4 ghi nhận kiến trúc (`Info`)**  
> **Trạng thái:** ✅ Đã sửa toàn bộ **22/22 lỗi** (+ **4 lỗi mới** từ bộ Auto test) · Đã xác minh **48/48 Auto Pass** & GUI Smoke Test OK (28/11/2026 15:03)

> [!NOTE]
> Đã đối chiếu lại trực tiếp với mã nguồn hiện tại: lỗi `close_all(None)` ở bản nháp trước **không tồn tại** vì [network/tcp_sender.py](network/tcp_sender.py#L126) đã có sẵn kiểm tra `if sender_name:`. Các lỗi mới phát hiện ở lớp Socket/App/GUI đã được bổ sung đầy đủ bên dưới.

---

## Mục lục

- [1. Lỗi nghiêm trọng cao (High — 4)](#1-lỗi-nghiêm-trọng-cao-high)
- [2. Lỗi trung bình (Medium — 9)](#2-lỗi-trung-bình-medium)
- [3. Lỗi nhẹ & UX (Low — 9)](#3-lỗi-nhẹ--ux-low)
- [4. Ghi nhận kiến trúc & Thiết kế (Info — 4)](#4-ghi-nhận-kiến-trúc--thiết-kế-info)
- [5. Lộ trình ưu tiên xử lý](#5-lộ-trình-ưu-tiên-xử-lý)

---

## 1. Lỗi nghiêm trọng cao (High)

### ✅ BUG-01 · 🔴 High — File nhận được không hiển thị trong khung chat phía người nhận

- **File:** `gui/main_window.py` (dòng 991–1020), `network/tcp_receiver.py` (dòng 189–206), `app.py` (dòng 98–105)
- **Mô tả:** Khi Alice gửi file cho Bob:
  - Phía **Alice** có thẻ `FileBubbleWidget` nằm trong khung chat.
  - Phía **Bob** chỉ thấy toast nổi và thanh `FileTransferTray`, **không có thẻ file trong lịch sử trò chuyện với Alice** (khi tắt tray hoặc đổi cuộc trò chuyện sẽ không thấy file đã nhận trong chat).
- **Nguyên nhân gốc:** Các callback `on_file_chunk_received`, `on_file_completed`, `on_file_failed` của `TCPServer` không truyền `sender_name` (dù biến `peer_name` đã có sẵn ở dòng 168), nên `app.py` và `MainWindow` không biết file nhận thuộc về cuộc trò chuyện với peer nào để chèn vào `chat_history[sender_name]`.
- **Cách sửa:**
  1. Bổ sung `sender_name` vào chữ ký `on_file_completed(sender_name, filename, save_path)` và `on_file_failed(sender_name, filename, reason)` trong `TCPServer`, cập nhật signal `sig_file_completed` (hoặc thêm `sig_incoming_file_received`).
  2. Trong `MainWindow`, khi nhận file hoàn tất/lỗi từ peer khác, tạo `FileBubbleWidget(is_me=False, ...)` và lưu vào `self.chat_history[sender_name]` (tăng `unread_counts` nếu chưa chọn peer đó).

---

### ✅ BUG-02 · 🔴 High — Chuyển sang chat khác khi đang gửi file làm thẻ file bị kẹt `"Đang gửi..."`

- **File:** `gui/main_window.py` (dòng 770–772, 996–1005, 1166–1223)
- **Mô tả:** Khi gửi một file lớn tới Peer A, nếu người dùng bấm sang Peer B rồi bấm quay lại Peer A trước khi file gửi xong, thẻ file trong khung chat Peer A sẽ **hiển thị mãi trạng thái `"Đang gửi..."`** dù thực tế đã gửi xong.
- **Nguyên nhân:**
  - Khi bấm sang Peer B, `_clear_chat_canvas()` gọi `deleteLater()` phá hủy widget `bubble1`.
  - Khi bấm quay lại Peer A, `_reload_chat_display_for_current_partner()` tạo widget mới `bubble2` từ `file_entry` (lúc này `status` vẫn là `"sending"`).
  - Trong khi đó `self._active_file_bubbles[filename]` vẫn trỏ tới `bubble1` cũ. Khi file gửi xong, điều kiện `any(b is bubble for _, b in self._displayed_items)` trả về `False`, khiến `bubble2` đang hiển thị không bao giờ được gọi `update_status()`.
- **Cách sửa:** Không lưu tham chiếu widget trực tiếp dễ bị stale; lưu `transfer_id` trong `entry`, và khi `on_file_transfer_finished` chạy, tìm widget đang hiển thị trong `self._displayed_items` khớp với `entry` (so sánh `entry is item`) để gọi `widget.update_status(...)`.

---

### ✅ BUG-03 · 🔴 High — Gửi tin nhắn chạy đồng bộ trên Main Thread (đơ UI) và làm mất nội dung nếu gửi lỗi

- **File:** `gui/main_window.py` (dòng 678–712), `app.py` (dòng 143–161), `network/tcp_sender.py` (dòng 57–59, 89)
- **Mô tả:**
  1. **Mất tin nhắn đã gõ:** Ở dòng 683, `self.composer.clear()` xóa sạch ô nhập **trước** khi gọi `self.send_message_callback(target_name, text)`. Nếu gửi thất bại (lỗi kết nối), người dùng bị mất toàn bộ nội dung vừa gõ.
  2. **Đơ giao diện (UI Freeze):** `on_click_send_message()` chạy trực tiếp trên Qt Main Thread. Bên trong `connect_to_peer()` đặt timeout kết nối 2 giây (`TCP_SOCK_TIMEOUT = 2.0`), sau đó gọi `sock.settimeout(None)` (dòng 59). Nếu peer rớt mạng đột ngột (half-open TCP) hoặc treo khi kết nối lại, `connect()` / `sendall()` sẽ **treo cứng toàn bộ giao diện**.
- **Cách sửa:**
  - Chỉ gọi `self.composer.clear()` sau khi xác nhận gửi thành công (hoặc khôi phục lại text nếu thất bại).
  - Đặt timeout gửi hợp lý cho `sock` (hoặc đưa việc `connect` + `sendall` xuống worker thread / hàng đợi gửi bất đồng bộ rồi emit signal báo kết quả về UI).

---

### ✅ BUG-04 · 🔴 High — Lỗi bind port (`5000` / `9999`) bị nuốt im lặng & Windows `SO_REUSEADDR` cho phép 2 app nghe trùng port TCP

- **File:** `app.py` (dòng 195–197), `network/tcp_receiver.py` (dòng 50–60), `network/udp_receiver.py` (dòng 38–45), `gui/main_window.py` (dòng 135–138)
- **Mô tả:**
  1. Nếu cổng TCP `5000` hoặc UDP `9999` đã bị chương trình khác chiếm, `TCPServer.run()` / `UDPListener.run()` chỉ `print(...)` ra console rồi thoát luồng ngầm. Cửa sổ GUI vẫn mở lên và ghi log `"Ứng dụng đã khởi động thành công"` dù app không thể nhận kết nối hay tìm bạn.
  2. Trên Windows, `self.server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)` (dòng 50 của `tcp_receiver.py`) cho phép 2 tiến trình cùng `bind(("0.0.0.0", 5000))` mà **không báo lỗi**. Nếu người dùng chạy 2 instance trên cùng 1 máy mà quên truyền `--port` khác nhau, cả 2 đều chạy nhưng chỉ 1 instance nhận được tin nhắn TCP.
- **Cách sửa:**
  - Bắt/kiểm tra lỗi `bind()` trước khi `window.show()` (hoặc truyền callback báo lỗi nghiêm trọng lên GUI bằng `QMessageBox.critical`).
  - Trên Windows (`sys.platform == "win32"`), dùng `SO_EXCLUSIVEADDRUSE` (hoặc bỏ `SO_REUSEADDR`) cho `TCPServer` để phát hiện ngay khi trùng cổng TCP.

---

## 2. Lỗi trung bình (Medium)

### ✅ BUG-05 · 🟠 Medium — Tên `--name` có `|`/khoảng trắng khiến app tự phát hiện chính mình; trùng tên mặc định `"User"` làm mất peer

- **File:** `app.py` (dòng 48), `network/udp_receiver.py` (dòng 62–70), `network/protocol.py` (dòng 31–56)
- **Mô tả:**
  1. `UDPBroadcaster` chuẩn hóa tên qua `_sanitize_field` (`|` → `_`), `parse_hello_packet` gọi `.strip()`, trong khi `UDPListener` giữ nguyên `self.my_name = args.name` không chuẩn hóa. Nếu chạy `--name "A|B"` hoặc `--name " Alice "`, gói của chính mình có `peer.name` là `"A_B"` / `"Alice"` ≠ `self.my_name`, dẫn tới **app tự thấy chính mình trong danh sách online**.
  2. `app.py` đặt mặc định `--name "User"`. Nếu 2 máy cùng LAN mở app không truyền `--name` (hoặc đặt trùng tên), `UDPListener` bỏ qua tất cả gói tin của nhau (`if peer.name == self.my_name: continue`) mà không có cảnh báo; nếu có máy thứ 3, 2 peer trùng tên sẽ ghi đè lẫn nhau liên tục trong `peers[peer.name]`.
- **Cách sửa:**
  - Chuẩn hóa `username` ngay đầu `app.py` bằng cùng quy tắc `_sanitize_field(args.name).strip()` (fallback `"User"` nếu rỗng).
  - Cân nhắc định danh peer bằng `(name, ip, tcp_port)` hoặc `peer_id` duy nhất (hoặc cảnh báo trên UI nếu phát hiện gói `HELLO` cùng `name` nhưng khác `(ip, tcp_port)`).

---

### ✅ BUG-06 · 🟠 Medium — Race condition tạo badge Unread ảo, mất thời gian thực tin chưa đọc & toast bị vô hiệu

- **File:** `app.py` (dòng 87–96), `gui/main_window.py` (dòng 826–845, 967–975)
- **Mô tả:**
  1. **Badge Unread ảo trên chat đang mở:** Khi Alice vừa bấm chọn Bob (`on_peer_selected` đặt `active_peer_name = "Bob"`, xóa `unread_counts["Bob"] = 0`) đúng lúc luồng `TCPServer` vừa đẩy tín hiệu `sig_unread_updated("Bob", 1)` vào hàng đợi Qt trước đó, slot `update_unread_badge("Bob", 1)` chạy sau sẽ bật lại số `1` đỏ dù Alice đang mở sẵn khung chat với Bob.
  2. **Mất giờ nhận thực tế & thiếu preview:** Tin chưa đọc nằm trong `UnreadStore` chỉ lưu chuỗi text (không lưu timestamp), nên khi bấm vào peer tất cả tin cũ đều mang giờ lúc bấm chọn; đồng thời cột bên trái không hiện dòng preview tin mới cho đến khi bấm vào.
  3. **Code chết:** Trong `MainWindow.display_incoming_message` (dòng 967–975), nhánh `else` (tăng unread và hiện toast thông báo tin nhắn mới) không bao giờ được chạy vì `app.py` không emit `sig_chat_message_received` khi `is_active == False`.
- **Cách sửa:** Đưa thẳng mọi tin đến qua `sig_chat_message_received` (kèm timestamp), để `MainWindow` tự quản lý hiển thị, preview, toast và badge unread trên 1 luồng sự kiện duy nhất (hoặc lưu `(text, ts)` trong `UnreadStore` và bỏ qua `update_unread_badge` nếu `current_partner.name == sender`).

---

### ✅ BUG-07 · 🟠 Medium — Trùng tên file khi gửi/nhận song song làm lẫn lộn `FileTransferTray` và `FileBubbleWidget`

- **File:** `gui/main_window.py` (dòng 119, 986–1005), `gui/widgets/file_transfer.py` (dòng 305–377)
- **Mô tả:**
  - `_active_file_bubbles` dùng `filename` (chỉ tên file, không kèm đường dẫn hay ID phiên) làm key.
  - `FileTransferTray.update_progress(filename, ...)` và `mark_finished(filename, ...)` tìm dòng đang chạy theo mỗi `filename` mà không phân biệt chiều `"upload"` hay `"download"` hay peer nào.
  - Nếu đang gửi `report.pdf` tới Bob đồng thời nhận `report.pdf` từ Charlie (hoặc gửi 2 file trùng tên từ 2 thư mục khác nhau), tiến độ và kết quả sẽ cập nhật nhầm dòng và pop nhầm bong bóng chat.
- **Cách sửa:** Sinh `transfer_id` duy nhất (ví dụ UUID hoặc tăng dần) cho mỗi phiên gửi/nhận file và dùng làm key xuyên suốt `FileSenderThread` / `TCPServer` → `MainWindow` → `FileTransferTray`.

---

### ✅ BUG-08 · 🟠 Medium — Các thiếu sót bảo vệ frame trong `TCPServer` (file đứt giữa chừng, sai tên `FILE_END`, cấp phát RAM không giới hạn)

- **File:** `network/tcp_receiver.py` (dòng 155, 167–213)
- **Mô tả:**
  1. **Gửi `FILE_START` mới khi file cũ chưa kết thúc (dòng 174–178):** Code đóng và xóa file cũ nhưng **không gọi `on_file_failed`**, làm thanh tiến độ ở `FileTransferTray` treo mãi ở trạng thái đang chạy.
  2. **`FILE_END` bỏ qua tên file (dòng 193–212):** `parse_tcp_header` đọc `filename` nhưng `handle_client` không đối chiếu với `current_filename` đang mở.
  3. **Không giới hạn kích thước `length` trong `recv_exact` (dòng 155, 185):** Nếu nhận header lỗi/giả mạo `MSG|x|2000000000` hoặc `FILE_CHUNK|2000000000`, server sẽ cố đọc và cấp phát RAM tới 2GB.
  4. **Path traversal chéo hệ điều hành (dòng 169):** `os.path.basename()` trên Linux không cắt `\` nếu client Windows gửi đường dẫn kiểu `..\..\evil.exe`.
- **Cách sửa:**
  - Gọi `on_file_failed` khi hủy file cũ ở `FILE_START` mới.
  - Đặt hằng số giới hạn `MAX_MSG_BYTES` (ví dụ 1–10 MB) và `MAX_CHUNK_BYTES` (ví dụ 1 MB).
  - Kiểm tra khớp `filename` ở `FILE_END` (lưu ý so sánh với tên gốc trước khi `_open_unique_file` thêm hậu tố `(1)`).
  - Cắt tên file an toàn theo cả `/` và `\`: `os.path.basename(raw.replace("\\", "/"))`.

---

### ✅ BUG-09 · 🟠 Medium — URL chứa ký tự `&` bị hỏng liên kết khi hiển thị

- **File:** `gui/widgets/chat_bubble.py` (dòng 41–50)
- **Mô tả:** `_format_message_html()` gọi `html.escape()` **trước** khi dùng `_URL_RE` tìm link. Với URL như `https://example.com?a=1&b=2`, ký tự `&` bị biến thành `&amp;` trước khi gán vào thuộc tính `href` và làm sai link hoặc ngắt link tại ký tự đặc biệt.
- **Cách sửa:** Tách chuỗi bằng `_URL_RE.split(raw_text or "")`, escape riêng phần văn bản thường và phần URL riêng:
  ```python
  def _format_message_html(raw_text: str, link_color: str) -> str:
      parts = _URL_RE.split(raw_text or "")
      out = []
      for idx, part in enumerate(parts):
          if idx % 2 == 1:
              href = html.escape(part, quote=True)
              label = html.escape(part)
              out.append(f'<a href="{href}" style="color: {link_color}; text-decoration: underline;">{label}</a>')
          else:
              out.append(html.escape(part))
      return "".join(out).replace("\r\n", "\n").replace("\r", "\n").replace("\n", "<br>")
  ```

---

### ✅ BUG-10 · 🟠 Medium — `WelcomeView` và các nhãn `AutoText` chèn trực tiếp `username`/tên peer vào HTML không escape

- **File:** `gui/widgets/welcome_view.py` (dòng 137–144), `gui/main_window.py`, `gui/widgets/peer_item.py`, `gui/widgets/chat_bubble.py`, `gui/widgets/toast.py`, `gui/widgets/drop_overlay.py`, `gui/widgets/file_transfer.py`
- **Mô tả:** Dòng `f"Tài khoản: <b>{self._username}</b> ..."` hiển thị bằng `Qt.TextFormat.RichText` nhưng ban đầu không gọi `html.escape(self._username)`. Ngoài ra, khi test `TC-EDG-009` với `--name "<font color=red>Admin</font>"`, các `QLabel` / `ToolTip` / `QMessageBox` dùng `Qt.TextFormat.AutoText` mặc định trên toàn GUI (`MainWindow`, `PeerItemWidget`, `ChatBubbleWidget`, `FileBubbleWidget`, `ToastWidget`, `DropOverlay`, `TransferRowWidget`) cũng tự động render thẻ HTML thay vì hiện chữ thuần.
- **Cách sửa:**
  - Dùng `html.escape(self._username)` và `html.escape(self._my_ip)` trong `WelcomeView`.
  - Ép `Qt.TextFormat.PlainText` cho toàn bộ `QLabel` và `QMessageBox` hiển thị tên user, tên peer, preview, tên file, toast, drop overlay; escape HTML bọc `<span>...</span>` cho các `ToolTip` chứa tên peer/tên file/thông báo lỗi. Đã kiểm chứng tự động qua `test_tc_edg_009_html_in_username_rendered_as_plain_text` trong `tests/auto/test_app_gui.py`.

---

### ✅ BUG-11 · 🟠 Medium — Truyền file lớn gây tốn CPU/lag UI vì dựng lại QSS ở mỗi chunk 64KB

- **File:** `gui/widgets/file_transfer.py` (dòng 148–171, 194–245)
- **Mô tả:** Mỗi lần nhận/gửi 1 chunk 64KB, `TransferRowWidget.update_progress()` gọi `self._sync_colors()`, thực hiện `setStyleSheet(...)` lại cho card, thanh progress, 3 nút bấm và `setIcon(...)`. Với file 1GB (hơn 16.000 chunk), Qt phải parse và vẽ lại stylesheet hàng chục nghìn lần.
- **Cách sửa:** Chỉ gọi `_sync_colors()` khi khởi tạo, khi đổi `state` (`running` → `success` / `error`), hoặc khi gọi `apply_theme()`, **không** gọi trong `update_progress()`.

---

### ✅ BUG-12 · 🟠 Medium — UDP Broadcast `255.255.255.255` dễ đi nhầm card ảo trên Windows & thiếu lock cho `self._sock`

- **File:** `network/udp_sender.py` (dòng 47–89)
- **Mô tả:**
  1. Trên máy Windows có cài VMware, VirtualBox, Docker, WSL hoặc VPN, gửi tới `255.255.255.255` không chỉ định card mạng có thể bị hệ điều hành đẩy ra card ảo thay vì Wi-Fi/Ethernet, làm 2 máy không thấy nhau.
  2. `set_status()` gọi `send_broadcast_once()` từ Main Thread trong khi `run()` / `stop()` đóng và gán `self._sock = None` từ thread khác mà không có `threading.Lock()`.
- **Cách sửa:**
  - Thêm `self._sock_lock = threading.Lock()` bảo vệ `self._sock` trong `send_broadcast_once()` và `stop()`.
  - Hỗ trợ phát thêm tới địa chỉ broadcast subnet thực tế của card mạng LAN (hoặc cho phép truyền `--broadcast` qua CLI).

---

### ✅ BUG-13 · 🟠 Medium — Không giới hạn độ dài tin nhắn văn bản (có thể làm đơ máy gửi/nhận)

- **File:** `config.py` (dòng 53–55), `gui/widgets/composer.py`, `gui/main_window.py` (dòng 1051–1060)
- **Mô tả:** Người dùng có thể dán hàng trăm KB – vài MB văn bản vào ô nhập (gây đơ `QPlainTextEdit` ngay khi dán/`set_text`) hoặc peer khác gửi gói `MSG` lớn qua socket làm `QTextDocument` tính wrap cho một bong bóng HTML khổng lồ, gây treo giao diện (`TC-EDG-054`).
- **Cách sửa:**
  - Hạ `MAX_MSG_BYTES = 64 * 1024` (64 KB) trong `config.py` để `TCPServer` từ chối sớm gói `MSG` quá lớn ngay tầng socket.
  - Chặn ngay trong `AutoResizeTextEdit.insertFromMimeData()` và `MessageComposer.set_text()` trước khi đổ chuỗi `> MAX_MESSAGE_CHARS` (`10.000`) vào `QPlainTextEdit` và phát Toast `"Tin nhắn quá dài"`.
  - Phòng thủ chiều nhận trong `MainWindow.display_incoming_message()`: cắt gọn tối đa `MAX_MESSAGE_CHARS` kèm ghi chú rút gọn trước khi dựng `ChatMessageWidget`. Đã kiểm chứng qua `test_tc_edg_054_huge_message_blocked_without_ui_freeze` trong `tests/auto/test_app_gui.py`.

---

## 3. Lỗi nhẹ & UX (Low)

### ✅ BUG-14 · 🟡 Low — `UDPBroadcaster` ghi đè thuộc tính `threading.Thread.name`

- **File:** `network/udp_sender.py` (dòng 38)
- **Mô tả:** `self.name = name` ghi đè thuộc tính chuẩn `name` của `threading.Thread`, gây nhầm tên luồng khi debug/profiling.
- **Cách sửa:** Đổi thành `self.display_name = name` (cập nhật ở dòng 49 và 58).

---

### ✅ BUG-15 · 🟡 Low — Race condition nhỏ khi đóng kết nối TCP cũ lúc peer đổi IP/Port

- **File:** `app.py` (dòng 68–78)
- **Mô tả:** `peer_endpoints` được cập nhật trong `state_lock`, nhưng `tcp_sender.close_connection(old_key)` lại gọi bên ngoài lock, tạo khe hở nhỏ khiến luồng gửi có thể dùng nhầm kết nối sắp đóng.
- **Cách sửa:** Đóng kết nối cũ hoặc đồng bộ thao tác đọc peer + đóng socket dưới cùng một khóa bảo vệ nhất quán.

---

### ✅ BUG-16 · 🟡 Low — `ReaperThread` tắt chậm tối đa 1s và thiếu `try/except`

- **File:** `network/udp_receiver.py` (dòng 117–133)
- **Mô tả:** `ReaperThread.run()` dùng `time.sleep(self.interval)` nên khi `stop()` được gọi không thể đánh thức ngay; đồng thời `self.reaper_callback()` không được bọc `try/except` nên nếu callback ném ngoại lệ thì luồng quét peer offline sẽ chết hẳn.
- **Cách sửa:** Dùng `self._stop_event = threading.Event()` (`self._stop_event.wait(self.interval)`) và bọc `reaper_callback()` trong `try/except`.

---

### ✅ BUG-17 · 🟡 Low — `ToastManager._remove_toast()` không dừng `_timer` và `_anim` trước khi `deleteLater()`

- **File:** `gui/widgets/toast.py` (dòng 211–236)
- **Mô tả:** Khi có quá 3 toast liên tiếp, `show_toast()` ép xóa toast cũ nhất bằng `_remove_toast(oldest)` mà không dừng `_timer` / `_anim` của `ToastWidget`. Nếu timer/animation kịp kích hoạt sát lúc xóa có thể gọi vào widget đã `deleteLater()`.
- **Cách sửa:** Gọi `toast._timer.stop()` và `toast._anim.stop()` (hoặc viết phương thức `toast.force_close()`) bên trong `_remove_toast()`.

---

### ✅ BUG-18 · 🟡 Low — Click lại vào peer đang chọn vẫn tải lại toàn bộ khung chat

- **File:** `gui/main_window.py` (dòng 799–849)
- **Mô tả:** `on_peer_selected()` không kiểm tra xem `peer_name` có đang là `self.current_partner.name` hay không, dẫn tới xóa hết toàn bộ widget bong bóng rồi dựng lại từ đầu gây nhấp nháy không cần thiết.
- **Cách sửa:** Kiểm tra sớm nếu đã chọn đúng peer hiện tại và đang đồng bộ unread thì chỉ focus ô nhập liệu rồi `return`.

---

### ✅ BUG-19 · 🟡 Low — Bảng chọn Emoji có thể tràn khỏi mép trên/phải màn hình

- **File:** `gui/widgets/composer.py` (dòng 189–198)
- **Mô tả:** `EmojiPickerPopup` luôn neo cố định ở phía trên nút emoji (`-self.emoji_popup.height() - 8`). Nếu cửa sổ ứng dụng nằm sát cạnh trên màn hình, popup sẽ bị cắt ra ngoài vùng hiển thị.
- **Cách sửa:** Kiểm tra tọa độ màn hình khả dụng (`QApplication.screenAt(...)`), nếu phía trên không đủ chỗ thì mở xuống phía dưới nút emoji và kẹp tọa độ X nằm trong `availableGeometry()`.

---

### ✅ BUG-20 · 🟡 Low — Kéo-thả file gửi ngay không xác nhận; kéo-thả thư mục bị bỏ qua im lặng

- **File:** `gui/main_window.py` (dòng 561–604)
- **Mô tả:**
  - Thả file vào cửa sổ chat sẽ gửi đi ngay lập tức, không có hộp thoại xác nhận (dễ gửi nhầm file).
  - Nếu người dùng kéo-thả thư mục, `_extract_drop_files()` lọc chỉ lấy `os.path.isfile()` và bỏ qua im lặng không thông báo lý do.
- **Cách sửa:** Hiện `QMessageBox.question` xác nhận trước khi gửi khi thả file, và hiển thị toast cảnh báo khi người dùng thả thư mục.

---

### ✅ BUG-21 · 🟡 Low — Resize cửa sổ cập nhật lại toàn bộ bong bóng `O(n)` không debounce

- **File:** `gui/main_window.py` (dòng 606–628)
- **Mô tả:** Mỗi sự kiện `Resize` của viewport chat lập tức lặp qua toàn bộ `_displayed_items` và dựng lại `QTextDocument` để đo chiều cao cho từng bong bóng, gây giật khi kéo thay đổi kích thước cửa sổ nếu lịch sử chat dài.
- **Cách sửa:** Dùng `QTimer` single-shot ~80–100ms để debounce `_update_all_bubble_widths()`.

---

### ✅ BUG-22 · 🟡 Low — Lịch sử trò chuyện chỉ lưu trong RAM, mất hết khi đóng app

- **File:** `gui/main_window.py` (dòng 111)
- **Mô tả:** `self.chat_history` là dict trong bộ nhớ, chưa lưu xuống file (JSON/SQLite). Tắt ứng dụng mở lại sẽ mất toàn bộ tin nhắn cũ.
- **Cách sửa (tùy chọn):** Lưu/tải lịch sử theo từng tài khoản ra thư mục cấu hình cục bộ khi gửi/nhận tin hoặc lúc `shutdown()`.

---

## 4. Ghi nhận kiến trúc & Thiết kế (Info)

### 🟢 INFO-01 · `FileSenderThread` gọi callback từ worker thread

- **File:** `network/file_sender.py` (dòng 80–91)
- **Ghi nhận:** `progress_callback` và `finished_callback` chạy trên luồng gửi file. Hiện tại an toàn vì `app.py` chỉ dùng để gọi `.emit()` của `pyqtSignal` (queued connection). Nên ghi chú rõ trong docstring rằng callback phải thread-safe.

### 🟢 INFO-02 · `TCPServer.recv_line()` đọc từng byte `recv(1)`

- **File:** `network/tcp_receiver.py` (dòng 102–123)
- **Ghi nhận:** Đọc từng byte tuy tốn syscall hơn đọc buffer khối, nhưng header chỉ dài vài chục byte nên không đáng kể và đảm bảo **tuyệt đối không đọc lẹm** sang payload nhị phân phía sau. Đây là lựa chọn đúng cho correctness.

### 🟢 INFO-03 · Cache icon module-level không giới hạn kích thước

- **File:** `gui/icons.py` (dòng 108–109)
- **Ghi nhận:** `_PIXMAP_CACHE` và `_DOT_CACHE` không giới hạn entry, nhưng thực tế chỉ có ~20 icon × 2 theme × vài kích thước nên dung lượng rất nhỏ, không gây rò rỉ bộ nhớ.

### 🟢 INFO-04 · Chưa có dấu tích trạng thái gửi/nhận (`✓` / `✓✓`) & bo góc bong bóng `"solo"`

- **File:** `gui/widgets/chat_bubble.py` (dòng 53–73)
- **Ghi nhận:** Giao diện hiện chưa phân biệt trạng thái `đã gửi` / `đã nhận` trên từng tin nhắn text (cần bổ sung gói `ACK` ở protocol nếu muốn làm). Ngoài ra `_corner_radii()` cho `solo` trả về `(16, 16, 5, 16)` giống `first` để tạo "đuôi" bong bóng kiểu Messenger; nếu muốn tin đơn lẻ bo tròn đều 4 góc thì chỉnh lại thành `(16, 16, 16, 16)`.

---

## 5. Lộ trình ưu tiên xử lý

| Ưu tiên | Mã lỗi | Mức | Effort | Việc cần làm |
|:-------:|--------|:---:|:------:|--------------|
| 1 | **BUG-04** | 🔴 High | ⚡ Nhanh | Hiển thị lỗi lên GUI nếu bind port thất bại; tránh trùng port TCP trên Windows |
| 2 | **BUG-03** | 🔴 High | 🔧 Vừa | Không xóa ô nhập khi gửi lỗi; gửi TCP không làm treo Main Thread |
| 3 | **BUG-01** | 🔴 High | 🔨 Lớn | Truyền `sender_name` từ `TCPServer` để hiện thẻ file trong khung chat người nhận |
| 4 | **BUG-02** | 🔴 High | 🔧 Vừa | Cập nhật thẻ file đang hiển thị theo `entry` thay vì giữ tham chiếu widget bị xóa |
| 5 | **BUG-07** | 🟠 Medium | 🔧 Vừa | Định danh phiên truyền file bằng `transfer_id` + phân biệt `upload`/`download` |
| 6 | **BUG-05** | 🟠 Medium | ⚡ Nhanh | Chuẩn hóa `--name` đồng bộ giữa `app.py` và `UDPListener`, xử lý trùng tên |
| 7 | **BUG-06** | 🟠 Medium | 🔧 Vừa | Thống nhất luồng tin chưa đọc (giữ timestamp, tránh badge ảo) |
| 8 | **BUG-08** | 🟠 Medium | 🔧 Vừa | Giới hạn size frame `recv_exact`, báo lỗi file cũ khi gặp `FILE_START` mới, check `FILE_END` |
| 9 | **BUG-09** | 🟠 Medium | ⚡ Nhanh | Sửa `_format_message_html()` để không hỏng URL chứa `&` |
| 10 | **BUG-10** | 🟠 Medium | ⚡ Nhanh | Thêm `html.escape()` cho `username` trong `WelcomeView` |
| 11 | **BUG-11** | 🟠 Medium | ⚡ Nhanh | Tách `setStyleSheet` khỏi vòng lặp `update_progress` mỗi 64KB chunk |
| 12 | **BUG-12** | 🟠 Medium | 🔧 Vừa | Thêm lock cho `UDPBroadcaster._sock` và hỗ trợ subnet broadcast khi có card ảo |
| 13 | **BUG-13** | 🟠 Medium | ⚡ Nhanh | Giới hạn độ dài tin nhắn tối đa ở `MessageComposer` |
| 14 | **BUG-14 → BUG-22** | 🟡 Low | ⚡–🔧 | Hoàn thiện các lỗi UX, debounce resize, emoji popup, confirm drop, lưu lịch sử |

> **Chú thích:** ⚡ Nhanh (< 5–10 phút) · 🔧 Vừa (10–20 phút) · 🔨 Lớn (cần chỉnh sửa luồng/callback nhiều file)

---

## 6. Nhật ký Sửa lỗi & Xác minh (28/11/2026)

- **Đã xử lý 22/22 lỗi** (`BUG-01` → `BUG-22`) trên các file: [config.py](../config.py), [core/unread_store.py](../core/unread_store.py), [network/protocol.py](../network/protocol.py), [network/udp_sender.py](../network/udp_sender.py), [network/udp_receiver.py](../network/udp_receiver.py), [network/tcp_sender.py](../network/tcp_sender.py), [network/tcp_receiver.py](../network/tcp_receiver.py), [network/file_sender.py](../network/file_sender.py), [gui/widgets/chat_bubble.py](../gui/widgets/chat_bubble.py), [gui/widgets/welcome_view.py](../gui/widgets/welcome_view.py), [gui/widgets/file_transfer.py](../gui/widgets/file_transfer.py), [gui/widgets/composer.py](../gui/widgets/composer.py), [gui/widgets/toast.py](../gui/widgets/toast.py), [gui/main_window.py](../gui/main_window.py), [app.py](../app.py).
- **Đã xử lý thêm 4 lỗi phát hiện bởi bộ Auto test:**
  1. `TC-EDG-004` / `TC-EDG-005` / `TC-EDG-006`: Chặn `--port` ngoài khoảng `1..65535` (kể cả `0`, `-1`, `65536`) và `--name` rỗng/toàn khoảng trắng ngay trong `app.parse_arguments()`.
  2. `TC-EDG-024`: Dừng ghi ngay lập tức, xóa file tạm và gọi `on_file_failed` khi tổng byte `FILE_CHUNK` vượt quá `expected_size`.
- **Kết quả xác minh sau khi sửa:**
  - Bộ `48` test cases Auto (`.\.venv\Scripts\python.exe -m unittest discover -s tests -v`): **48/48 ✅ Pass** (0 Fail, 0 Error, `20.388s`), chi tiết tại [tests/test_reports/Auto_Test_Report.md](../tests/test_reports/Auto_Test_Report.md).
  - GUI Smoke Test offscreen (`QT_QPA_PLATFORM=offscreen`): **`GUI_SMOKE_ALL_OK`** (kiểm chứng `BUG-01`, `BUG-02`, `BUG-03`, `BUG-06`, `BUG-07`, `BUG-09`, `BUG-10`, `BUG-13`, `BUG-17`, `BUG-18`, `BUG-22`).
- **Cập nhật sau test tay (`TC-BRF-049` / `BUG-04` & `TC-BRF-022`/`023` — 28/11/2026 tối):**
  - Khi test tay trùng cổng TCP, `udp_broadcaster.start()` được gọi trước `wait_ready()` và `QMessageBox.critical(window, ...)` chạy trước `shutdown()`, làm `UDPBroadcaster` phát `HELLO` khiến các peer khác thấy user lỗi đang online tại cổng bị chiếm.
  - **Đã sửa:** Hoãn `udp_broadcaster.start()` đến sau khi cả `tcp_server.wait_ready()` và `udp_listener.wait_ready()` thành công (đồng thời trả lỗi rõ nếu `wait_ready()` timeout); gọi `shutdown()` **trước** `QMessageBox.critical(None, ...)` rồi `window.deleteLater()`, `app.quit()`, `sys.exit(1)`. Bổ sung `ToastWidget` / `btn_close` dùng `Qt.FocusPolicy.NoFocus` (`TC-BRF-022`/`023`), tạo helper 2 chiều [tests/manual/manual_typing_test.py](../tests/manual/manual_typing_test.py) và thêm 4 test tự động trong [tests/auto/test_app_gui.py](../tests/auto/test_app_gui.py) → **52/52 ✅ Pass**. Xem báo cáo tổng hợp ngày 28/11 tại [tests/test_reports/test_report_28_11_Hưng.md](../tests/test_reports/test_report_28_11_Hưng.md).
