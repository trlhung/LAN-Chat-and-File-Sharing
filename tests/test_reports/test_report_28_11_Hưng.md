# 📋 Báo cáo Kiểm thử Tổng hợp — Ngày 28/11/2026 (Hưng)

> **Ngày lập báo cáo:** 28/11/2026  
> **Người thực hiện kiểm thử (Tester):** Hưng  
> **Dự án:** P2P LAN Chat & File Sharing (`Python Native Socket API` + `PyQt6`)  
> **Môi trường kiểm thử:** Windows · Python `3.12.13` (`.venv\Scripts\python.exe`) · `unittest` + PyQt6 GUI (1 máy localhost & script giả lập 2 chiều)  
> **Tài liệu nguồn & liên quan:**  
> - Bộ Test Cases gốc: [Test_Cases.md](../../docs/Tester/Test_Cases.md)  
> - Báo cáo chạy Auto chi tiết: [Auto_Test_Report.md](./Auto_Test_Report.md)  
> - Sổ theo dõi lỗi: [PLAN/BUGS.md](../../PLAN/BUGS.md)  
> - Công cụ hỗ trợ test tay 1 máy: [manual_typing_test.py](../manual/manual_typing_test.py)

---

## 1. Tổ chức Thư mục `tests/` Sau Khi Sắp xếp

Thư mục `tests/` được phân tách rõ theo vai trò:

- [`tests/helpers.py`](../helpers.py): Các hàm tiện ích dùng chung (`get_free_tcp_port`, `get_free_udp_port`, `sha256_file`, `wait_until`, `temp_download_dir`, `start_tcp_server`).
- [`tests/auto/`](../auto): Toàn bộ **52 test cases tự động** (`unittest`):
  - [`test_protocol.py`](../auto/test_protocol.py) — Protocol, Framing & Fuzzing TCP (`13` TCs)
  - [`test_udp_cli.py`](../auto/test_udp_cli.py) — UDP Discovery, Reaper & CLI Args (`12` TCs)
  - [`test_tcp_chat.py`](../auto/test_tcp_chat.py) — TCP Chat, Ordering & Multi-peer (`7` TCs)
  - [`test_file_transfer.py`](../auto/test_file_transfer.py) — File Transfer, SHA-256 & Security (`16` TCs)
  - [`test_app_gui.py`](../auto/test_app_gui.py) — Vòng đời xung đột cổng & GUI không gián đoạn khi đang nhập (`4` TCs)
- [`tests/manual/`](../manual): Công cụ hỗ trợ kiểm thử thủ công trên 1 máy:
  - [`manual_typing_test.py`](../manual/manual_typing_test.py) — Giả lập 2 peer `Bob` và `Charlie` hoạt động 2 chiều liên tục theo chu kỳ cho `TC-BRF-022` & `TC-BRF-023`.
- [`tests/test_reports/`](./): Nơi lưu trữ các báo cáo kết quả kiểm thử:
  - [`Auto_Test_Report.md`](./Auto_Test_Report.md)
  - [`test_report_28_11_Hưng.md`](./test_report_28_11_Hưng.md) *(báo cáo này)*

---

## 2. Tổng quan Kết quả Kiểm thử (28/11/2026)

### 2.1 Tiến độ Phần 1 — Các yêu cầu thuộc Brief (`TC-BRF-001` → `TC-BRF-055`)

| Nhóm kiểm thử (Link tới Test Cases nguồn) | Dải mã TC | Tổng | ✅ Pass | ❌ Fail | ⬜ Chưa test | Ghi chú |
|---|---|---:|---:|---:|---:|---|
| [1.1 Peer Discovery qua UDP](../../docs/Tester/Test_Cases.md#11-peer-discovery-qua-udp) | `TC-BRF-001` → `010` | 10 | 9 | 0 | 1 | Còn thiếu `TC-BRF-010` (test 2+ máy Wi-Fi/LAN thật) |
| [1.2 Trạng thái Online / Away qua UDP](../../docs/Tester/Test_Cases.md#12-trạng-thái-online--away-qua-udp) | `TC-BRF-011` → `015` | 5 | 5 | 0 | 0 | Pass toàn bộ |
| [1.3 Chat qua TCP, Đa kết nối & Unread Count](../../docs/Tester/Test_Cases.md#13-chat-qua-tcp-đa-kết-nối--unread-count) | `TC-BRF-016` → `028` | 13 | 13 | 0 | 0 | `TC-BRF-022`, `023` pass cả Auto offscreen & Manual qua `manual_typing_test.py` |
| [1.4 Truyền File qua TCP & Chạy Song song với Chat](../../docs/Tester/Test_Cases.md#14-truyền-file-qua-tcp--chạy-song-song-với-chat) | `TC-BRF-029` → `038` | 10 | 10 | 0 | 0 | Pass toàn bộ |
| [1.5 Thiết kế Giao thức & Message Framing](../../docs/Tester/Test_Cases.md#15-thiết-kế-giao-thức--message-framing) | `TC-BRF-039` → `044` | 6 | 6 | 0 | 0 | Pass 100% qua `tests/auto/test_protocol.py` |
| [1.6 Xử lý Lỗi & Ổn định theo Brief](../../docs/Tester/Test_Cases.md#16-xử-lý-lỗi--ổn-định-theo-brief) | `TC-BRF-045` → `050` | 6 | 6 | 0 | 0 | Pass toàn bộ (`TC-BRF-049` đã sửa & re-test tay Pass) |
| [1.7 Wireshark, Deliverables & Tiện ích GUI](../../docs/Tester/Test_Cases.md#17-wireshark-deliverables--tiện-ích-gui-ánh-xạ-lệnh-brief) | `TC-BRF-051` → `055` | 5 | 0 | 0 | 5 | Tạm thời chưa thực hiện test Wireshark & nhóm 1.7 |
| **Tổng Phần 1 (Brief)** | **`TC-BRF-001` → `055`** | **55** | **49** | **0** | **6** | **49/55 Pass hoàn toàn (89.1%)** |

### 2.2 Kết quả Bộ Kiểm thử Tự động (`tests/auto/`)

| File test | Nhóm nội dung | Tổng | ✅ Pass | ❌ Fail | Liên kết |
|---|---|---:|---:|---:|---|
| `test_protocol.py` | Protocol, Framing & Fuzzing TCP | 13 | 13 | 0 | [test_protocol.py](../auto/test_protocol.py) |
| `test_udp_cli.py` | UDP Discovery, Reaper & CLI Args | 12 | 12 | 0 | [test_udp_cli.py](../auto/test_udp_cli.py) |
| `test_tcp_chat.py` | TCP Chat, Ordering & Multi-peer | 7 | 7 | 0 | [test_tcp_chat.py](../auto/test_tcp_chat.py) |
| `test_file_transfer.py` | File Transfer, SHA-256 & Security | 16 | 16 | 0 | [test_file_transfer.py](../auto/test_file_transfer.py) |
| `test_app_gui.py` | Port-Conflict Lifecycle & Typing GUI Offscreen | 4 | 4 | 0 | [test_app_gui.py](../auto/test_app_gui.py) |
| **Tổng bộ Auto** | | **52** | **52** | **0** | [Auto_Test_Report.md](./Auto_Test_Report.md) |

---

## 3. Nhật ký Kiểm thử Tự động (Automated Testing Log)

1. **Vòng 1 (Trước fix):** Chạy 48 test cases nền tảng (`network/` + `app.parse_arguments`), đạt **37/48 Pass**, phát hiện **11 Fail** (gồm 7 test liên quan tới các bug đã liệt kê trong [`PLAN/BUGS.md`](../../PLAN/BUGS.md) và 4 lỗi biên mới).
2. **Vòng 2 (Sau fix 22/22 bugs + 4 lỗi biên mới):** Chạy lại `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`, đạt **48/48 ✅ Pass** (`20.388s`) kèm GUI offscreen smoke test `GUI_SMOKE_ALL_OK`.
3. **Vòng 3 (Sau test tay ngày 28/11 tối):** Bổ sung [`tests/auto/test_app_gui.py`](../auto/test_app_gui.py) (4 test cases: `TC-BRF-049`, `TC-EDG-003`, `TC-BRF-022`, `TC-BRF-023`). Chạy lại toàn bộ suite sau khi sắp xếp lại thư mục `tests/`:
   - Lệnh: `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`
   - Kết quả: **52/52 ✅ Pass** (0 Fail, 0 Error).

---

## 4. Nhật ký Kiểm thử Thủ công (Manual Testing Log — Hưng)

- **Nhóm 1.1 (`TC-BRF-001` → `TC-BRF-010`):**
  - Đã kiểm tra và **Pass** toàn bộ `TC-BRF-001` → `TC-BRF-009` trên môi trường 1 máy nhiều terminal (`--name` và `--port` khác nhau).
  - Còn thiếu [`TC-BRF-010`](../../docs/Tester/Test_Cases.md#11-peer-discovery-qua-udp) (discovery trên 2+ máy tính thực tế qua Wi-Fi/LAN).
- **Nhóm 1.2 (`TC-BRF-011` → `TC-BRF-015`):**
  - Đã kiểm tra và **Pass** toàn bộ (mặc định `Online`, chuyển `Online ↔ Away` tức thì, duy trì heartbeat, vẫn chat & gửi file được khi ở `Away`).
- **Nhóm 1.3 (`TC-BRF-016` → `TC-BRF-028`):**
  - Các case `TC-BRF-016` → `021`, `TC-BRF-024` → `028` đều **Pass**.
  - `TC-BRF-022` & `TC-BRF-023` ban đầu khó thao tác tay trên 1 máy (vừa gõ vừa gửi từ 2 terminal khác). Sau khi tạo và nâng cấp công cụ hỗ trợ 2 chiều [`manual_typing_test.py`](../manual/manual_typing_test.py) chạy liên tục theo chu kỳ, đã thực hiện test tay trực tiếp trên GUI thật: **Pass hoàn toàn** — gõ dở và gửi/nhận 2 chiều bình thường, không mất nội dung đang gõ, không mất con trỏ/focus, không bị nhảy sang cửa sổ peer khác.
- **Nhóm 1.4 (`TC-BRF-029` → `TC-BRF-038`):**
  - Đã kiểm tra và **Pass** toàn bộ các hình thức gửi file (kẹp giấy, nút header, kéo-thả), hiển thị tiến độ %, hiển thị thẻ file phía người nhận, nút mở file/thư mục và tính năng chạy song song với chat.
- **Nhóm 1.6 (`TC-BRF-045` → `TC-BRF-050`):**
  - `TC-BRF-045`, `TC-BRF-046`, `TC-BRF-047`, `TC-BRF-048`, `TC-BRF-050` đều **Pass**.
  - [`TC-BRF-049`](../../docs/Tester/Test_Cases.md#16-xử-lý-lỗi--ổn-định-theo-brief) phát hiện lỗi nghiêm trọng ở lần chạy đầu khi mở 2 instance trùng cổng TCP (chi tiết ở Mục 5.1 bên dưới). Sau khi sửa `app.py`, đã xác minh **Pass Auto** qua [`test_app_gui.py`](../auto/test_app_gui.py) và **re-test tay Pass hoàn toàn**: terminal mở trùng cổng hiển thị hộp thoại cảnh báo lỗi rõ ràng cho người dùng, đồng thời bên GUI của các peers khác không còn thấy peer ma xuất hiện.
- **Nhóm 1.7 (`TC-BRF-051` → `TC-BRF-055`):**
  - Tạm thời chưa thực hiện (cần chạy Wireshark bắt gói UDP `9999` và TCP handshake).

---

## 5. Danh sách Lỗi phát hiện, Nguyên nhân, Cách sửa & Liên kết Test Case Nguồn

### 5.1 Lỗi phát hiện trong phiên Test Thủ công (28/11/2026 tối)

#### 1) Lỗi xung đột cổng vẫn phát UDP `HELLO` giả khiến peers khác thấy "user ma" online
- **Test Case nguồn:** [`TC-BRF-049`](../../docs/Tester/Test_Cases.md#16-xử-lý-lỗi--ổn-định-theo-brief) · Liên quan: [`TC-EDG-001`](../../docs/Tester/Test_Cases.md#21-khởi-chạy-tham-số-cli-xung-đột-cổng--môi-trường-mạng), [`TC-EDG-002`](../../docs/Tester/Test_Cases.md#21-khởi-chạy-tham-số-cli-xung-đột-cổng--môi-trường-mạng), [`TC-EDG-003`](../../docs/Tester/Test_Cases.md#21-khởi-chạy-tham-số-cli-xung-đột-cổng--môi-trường-mạng) · Mã lỗi: `BUG-04` ([`PLAN/BUGS.md`](../../PLAN/BUGS.md#L61-L70))
- **Triệu chứng quan sát:** Khi mở user thứ 2 trùng cổng TCP với user đã chạy, app có hiện hộp thoại cảnh báo lỗi cổng bị chiếm, nhưng GUI các peers khác vẫn thấy user thứ 2 online tại cổng đó; kể cả khi bấm đóng hộp thoại cảnh báo thì các peers khác vẫn thấy user lỗi online cho tới khi kill terminal (rồi mới offline theo timeout `10s`).
- **Nguyên nhân gốc:**
  1. Trong [`app.py`](../../app.py), `udp_broadcaster.start()` được gọi **trước** khi chờ `tcp_server.wait_ready(2.0)` và `udp_listener.wait_ready(2.0)`. Do đó `UDPBroadcaster` kịp gửi gói `HELLO|<name>|<port>|online` ra mạng LAN dù `TCPServer` bind thất bại.
  2. Khi phát hiện `tcp_err or udp_err`, [`app.py`](../../app.py) hiển thị hộp thoại chặn `QMessageBox.critical(window, ...)` **trước** khi gọi `shutdown()`, làm `UDPBroadcaster` tiếp tục phát heartbeat mỗi `3s` trong suốt thời gian hộp thoại mở (và giữ `window` ẩn làm parent).
  3. `TCPServer.wait_ready()` và `UDPListener.wait_ready()` trả về `None` nếu `Event.wait(timeout)` hết giờ mà luồng chưa kịp set event.
- **Cách đã sửa:**
  1. Trong [`app.py`](../../app.py#L221-L259): Hoãn `udp_broadcaster.start()` đến **sau** khi kiểm tra `tcp_err` và `udp_err` đều là `None`. Nếu xảy ra lỗi bind, gọi `shutdown()` **trước** rồi mới mở `QMessageBox.critical(None, ...)`, sau đó gọi `window.deleteLater()`, `app.quit()`, `sys.exit(1)`.
  2. Trong [`network/tcp_receiver.py`](../../network/tcp_receiver.py#L58-L62) và [`network/udp_receiver.py`](../../network/udp_receiver.py#L41-L45): Trả về thông báo timeout rõ ràng nếu `wait_ready()` hết thời gian chờ.
- **Xác minh:**
  - **Auto:** Thêm `test_tc_brf_049_tcp_port_conflict_no_ghost_broadcast_and_clean_exit` và `test_tc_edg_003_udp_port_conflict_no_ghost_broadcast_and_releases_tcp` vào [`tests/auto/test_app_gui.py`](../auto/test_app_gui.py). Cả 2 test xác nhận **0 gói UDP `HELLO`** bị phát ra, `TCPServer` được đóng trước khi mở hộp thoại, `MainWindow` không mở và tiến trình thoát với mã `1`.
  - **Manual (re-test):** Đã kiểm tra lại thực tế — hộp thoại cảnh báo lỗi cổng hiển thị bên phía người dùng chạy terminal, và bên GUI của các peers khác **không thấy peer ma xuất hiện** (**Pass**).

#### 2) Gia cố bảo vệ focus cho Toast & Sửa lỗi ở công cụ giả lập `manual_typing_test.py`
- **Test Case nguồn:** [`TC-BRF-022`](../../docs/Tester/Test_Cases.md#13-chat-qua-tcp-đa-kết-nối--unread-count), [`TC-BRF-023`](../../docs/Tester/Test_Cases.md#13-chat-qua-tcp-đa-kết-nối--unread-count)
- **Vấn đề & Nguyên nhân:**
  1. **Focus safety trên GUI chính:** `ToastWidget` và `btn_close` chưa tắt chính sách focus (`NoFocus`), tiềm ẩn rủi ro cướp focus nếu có tương tác với Toast khi đang soạn thảo.
  2. **Lỗi trong bản nháp đầu của [`manual_typing_test.py`](../manual/manual_typing_test.py):** Script ban đầu chỉ mở socket outbound gửi tin tới Alice mà **không mở `TCPServer`** tại cổng TCP quảng bá (`5092`/`5093`), đồng thời tự thoát sau 5 tin nhắn. Khi Alice thử gửi tin trả lời cho `Bob` hoặc `Charlie` trong lúc test, `TCPSender.connect_to_peer()` bị `ConnectionRefusedError`, khiến GUI báo cảnh báo `"Không thể gửi tin nhắn tới Bob. Peer có thể đã offline."` (đây là lỗi thiếu `TCPServer` ở script giả lập, không phải lỗi của app chính).
- **Cách đã sửa:**
  1. Trong [`gui/widgets/toast.py`](../../gui/widgets/toast.py#L53-L106): Đặt `setFocusPolicy(Qt.FocusPolicy.NoFocus)` cho `ToastWidget` và `btn_close`.
  2. Trong [`tests/manual/manual_typing_test.py`](../manual/manual_typing_test.py): Mở `TCPServer` thật cho cả `Bob` (`5092`) và `Charlie` (`5093`, fallback cổng rảnh nếu bị chiếm) để hỗ trợ chat & gửi file 2 chiều đầy đủ; chuyển sang vòng lặp gửi liên tục theo chu kỳ `--interval` (tự kết nối lại nếu mất kết nối) cho tới khi người dùng nhấn `Ctrl+C` hoặc đóng terminal.
- **Xác minh:**
  - Auto offscreen (`test_tc_brf_022_*` và `test_tc_brf_023_*` trong [`tests/auto/test_app_gui.py`](../auto/test_app_gui.py)): **Pass** (giữ nguyên 100% nội dung đang gõ & vị trí con trỏ).
  - Manual thực tế trên GUI với [`manual_typing_test.py`](../manual/manual_typing_test.py): **Pass** toàn bộ thao tác gửi/nhận 2 chiều và gõ không gián đoạn.

---

### 5.2 Tóm tắt Lỗi phát hiện & đã xử lý trong đợt Auto Test & Rà soát mã nguồn (28/11/2026)

Toàn bộ chi tiết kỹ thuật và đối chiếu nằm trong [`PLAN/BUGS.md`](../../PLAN/BUGS.md) và [`Auto_Test_Report.md`](./Auto_Test_Report.md):

| Nguồn phát hiện | Mã lỗi / Mã TC nguồn | Tóm tắt nguyên nhân & cách sửa | Link Test Case nguồn |
|---|---|---|---|
| **Auto Test (mới)** | `TC-EDG-004`, `005`, `006` | `app.parse_arguments()` trước đây không chặn `--port 0`, `-1`, `65536` và `--name` rỗng/chỉ khoảng trắng → đã thêm kiểm tra biên `1 <= port <= 65535` và từ chối tên rỗng trong [`app.py`](../../app.py#L57-L61). | [`TC-EDG-004..006`](../../docs/Tester/Test_Cases.md#21-khởi-chạy-tham-số-cli-xung-đột-cổng--môi-trường-mạng) |
| **Auto Test (mới)** | `TC-EDG-024` | `TCPServer` chưa dừng ghi sớm khi tổng byte `FILE_CHUNK` vượt `expected_size` → đã bổ sung kiểm tra ngay trước `write()`, xóa file tạm và gọi `on_file_failed` trong [`network/tcp_receiver.py`](../../network/tcp_receiver.py#L262-L285). | [`TC-EDG-024`](../../docs/Tester/Test_Cases.md#22-gói-tin-bẩn-fuzzing-giao-thức--an-toàn-frame-tcpudp) |
| **Rà soát + Auto** | `BUG-04`, `05`, `08`, `12`, `14`, `15`, `16` | Các lỗi mạng & đa luồng (`SO_EXCLUSIVEADDRUSE`, chuẩn hóa `sanitize_name` & phân biệt trùng tên theo endpoint, chặn frame `MSG`/`FILE_CHUNK` quá lớn + traversal `\`, khóa `_sock_lock`, `ReaperThread` dùng `Event.wait` + `try/except`) → **đã sửa & pass 48/48 Auto**. | [`Test_Cases.md §4.2`](../../docs/Tester/Test_Cases.md#42-đối-chiếu-toàn-bộ-bugs-trong-planbugsmd) |
| **Rà soát + Smoke GUI** | `BUG-01..03`, `06`, `07`, `09..11`, `13`, `17..22` | Các lỗi UI/UX & truyền file (thẻ file phía người nhận, đổi chat không kẹt thẻ file, gửi tin trên worker thread giữ text nếu lỗi, `transfer_id` chống trùng tên, escape HTML/URL `&`, tách QSS khỏi progress chunk, lưu lịch sử JSON, debounce resize, confirm drag-drop) → **đã sửa & xác minh GUI**. | [`Test_Cases.md §4.2`](../../docs/Tester/Test_Cases.md#42-đối-chiếu-toàn-bộ-bugs-trong-planbugsmd) |

---

## 6. Kiểm tra Xung đột Code & Điểm tương tác phụ sau Fix

> **Tóm tắt nhanh:** Các sửa lỗi mới nhất **không làm hỏng các test case đã pass** (toàn bộ **52/52** test tự động trong `tests/auto/` đều pass lại sau sửa). Tuy nhiên, khi rà soát diff của cả đợt fix, có **4 điểm tương tác phụ ở tình huống biên** cần nắm để tránh bất ngờ khi test sâu hơn hoặc demo.

### 6.1 Đánh giá các sửa đổi mới nhất (`TC-BRF-049` & `TC-BRF-022`/`023`) → Rủi ro xung đột: Rất thấp

- **[`app.py`](../../app.py#L221-L259) (`TC-BRF-049`):** Chỉ dời `udp_broadcaster.start()` xuống sau `wait_ready()` và gọi `shutdown()` trước `QMessageBox.critical(None, ...)`. Ở luồng khởi động bình thường (không trùng cổng), `wait_ready()` hoàn tất trong vài mili-giây nên mọi tính năng nhóm `1.1`–`1.6` hoạt động y hệt trước.
- **[`network/tcp_receiver.py`](../../network/tcp_receiver.py#L58-L62) & [`network/udp_receiver.py`](../../network/udp_receiver.py#L41-L45):** `wait_ready()` chỉ trả lỗi thêm trong tình huống cực hiếm là luồng không kịp bind sau `2.0s`.
- **[`gui/widgets/toast.py`](../../gui/widgets/toast.py#L53-L106):** Thêm `Qt.FocusPolicy.NoFocus` chỉ ngăn Toast cướp focus bàn phím khi đang gõ; nút `X` đóng Toast bằng chuột vẫn hoạt động bình thường.

### 6.2 4 điểm tương tác phụ từ đợt fix lớn trước đó (`BUG-01` → `BUG-22`)

Các điểm này **không ảnh hưởng** tới các case cơ bản đã pass, nhưng có thể lộ ra ở các tình huống biên:

1. **Lệch tên khi 2 peer trùng `--name` hoặc 1 peer đổi cổng TCP trong vòng `<10s` (`BUG-05` · [`TC-EDG-008`](../../docs/Tester/Test_Cases.md#21-khởi-chạy-tham-số-cli-xung-đột-cổng--môi-trường-mạng), [`TC-EDG-030`](../../docs/Tester/Test_Cases.md#23-đa-luồng-race-condition--trạng-thái-bất-đồng-bộ)):**
   - Trong [`network/udp_receiver.py`](../../network/udp_receiver.py#L98-L108), nếu có 2 peer cùng tên `Bob` (hoặc `Bob` tắt đi mở lại ở cổng khác trước khi hết timeout `10s`), peer thứ 2 sẽ được đặt key là `"Bob (ip:port)"` trên sidebar.
   - Tuy nhiên gói TCP `MSG|Bob|...` / `FILE_START|Bob|...` vẫn mang `sender_name` gốc là `"Bob"`, nên tin nhắn/file từ `"Bob (ip:port)"` sẽ bị ghép nhầm vào khung chat của `"Bob"` đầu tiên.
   - *Ảnh hưởng tới case đã pass:* Không, miễn là các peer dùng tên khác nhau (`Alice`, `Bob`, `Charlie`) và giữ nguyên cổng khi mở lại.

2. **Bấm `Enter` liên tiếp khi mạng lag / peer đang treo (`BUG-03` · [`TC-BRF-046`](../../docs/Tester/Test_Cases.md#16-xử-lý-lỗi--ổn-định-theo-brief), [`TC-EDG-029`](../../docs/Tester/Test_Cases.md#23-đa-luồng-race-condition--trạng-thái-bất-đồng-bộ)):**
   - Trong [`gui/main_window.py`](../../gui/main_window.py#L737-L788), để không làm mất chữ khi gửi lỗi, ô nhập chỉ được `clear()` sau khi luồng gửi báo thành công (và chỉ clear nếu nội dung ô nhập chưa thay đổi).
   - Trên LAN/localhost gửi xong trong `<1ms` nên không có vấn đề; nhưng nếu peer rớt mạng nửa chừng (đợi timeout `2s`) mà người dùng bấm `Enter` 2 lần liên tiếp trên cùng đoạn chữ thì có thể phát sinh 2 luồng gửi song song cho cùng 1 tin.

3. **Phát cặp 2 gói UDP `HELLO` mỗi 3 giây (`BUG-12`) — lưu ý khi test Wireshark ([`TC-BRF-051`](../../docs/Tester/Test_Cases.md#17-wireshark-deliverables--tiện-ích-gui-ánh-xạ-lệnh-brief)):**
   - [`network/udp_sender.py`](../../network/udp_sender.py#L69-L76) gửi đồng thời tới `255.255.255.255` và `<subnet>.255` để tránh bị đẩy nhầm ra card ảo (VMware/Docker/VPN) trên Windows.
   - Không gây lỗi Discovery hay giật UI, nhưng khi bắt Wireshark với filter `udp.port == 9999`, sẽ thấy mỗi `3s` có **2 gói `HELLO`** (1 gói đích `255.255.255.255`, 1 gói đích `192.168.x.255`) — đây là hành vi chủ đích, không phải bug.

4. **Thay đổi hành vi có chủ đích (`BUG-20` & `BUG-22` · [`TC-EDG-059`](../../docs/Tester/Test_Cases.md#26-edge-cases-gui-kéo-thả-toast-scroll-resize--vòng-đời-app), [`TC-EDG-070`](../../docs/Tester/Test_Cases.md#26-edge-cases-gui-kéo-thả-toast-scroll-resize--vòng-đời-app)):**
   - Kéo-thả file hiện hộp thoại xác nhận `QMessageBox.question` trước khi gửi (tránh thả nhầm file).
   - Lịch sử chat được lưu tự động tại `~/.lan_chat_history/<username>.json`; nếu cần giao diện sạch khi demo hoặc test lại từ đầu thì cần xóa thư mục này.

### 6.3 Kết luận & Khuyến nghị
- Các case đã pass ở nhóm `1.1`–`1.4` và `1.6` **không bị xung đột mới** bởi các lần sửa gần đây.
- **`TC-BRF-049`** đã được re-check tay trên GUI thật và xác nhận **Pass** (hiện hộp thoại cảnh báo bên phía terminal bị trùng cổng, không còn peer ma trên GUI các peers khác), sẵn sàng để chốt commit lên `Dev` và merge sang `main`.

---

## 7. Hạng mục Tồn đọng & Kế hoạch Tiếp theo

1. **Test mạng thật 2–3 máy (`TC-BRF-010`, `TC-EDG-011`):** Kiểm tra UDP Broadcast Discovery qua Wi-Fi/Hotspot thực tế trên nhiều máy.
2. **Nhóm 1.7 & Wireshark (`TC-BRF-051` → `TC-BRF-055`):** Chụp gói UDP Broadcast port `9999` và TCP 3-way handshake port `5000`, đồng thời kiểm tra nhanh lọc peer và Light/Dark Mode.
