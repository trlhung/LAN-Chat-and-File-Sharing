# 📊 Báo cáo Kết quả Kiểm thử Tự động (Automated Test Report)

> **Ngày chạy:** 28/11/2026 (cập nhật sau fix `TC-BRF-049` / `BUG-04` & bổ sung `tests/test_app_gui.py`)  
> **Môi trường:** Windows · Python `3.12.13` (`.venv\Scripts\python.exe`) · Thư viện chuẩn `unittest` + PyQt6 Offscreen Test  
> **Lệnh tái lập:** `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`  
> **Tài liệu liên quan:** [Test_Cases.md](../../docs/Tester/Test_Cases.md) · [test_report_28_11_Hưng.md](./test_report_28_11_Hưng.md) · [PLAN/BUGS.md](../../PLAN/BUGS.md)  
> **Phạm vi:** Toàn bộ **52/52** test cases tự động trong `tests/auto/` (**48** `🤖 Auto` ban đầu + **4** test vòng đời khởi động/GUI offscreen trong `tests/auto/test_app_gui.py`).

---

## 1. Tóm tắt Kết quả Thực thi (So sánh Trước & Sau Fix)

| Chỉ số | Lần 1 (Trước fix) | Lần 2 (Sau fix 48 Auto) | Lần 3 (Bổ sung `test_app_gui.py`) | Ghi chú |
|---|---:|---:|---:|---|
| **Tổng số test cases Auto** | 48 | 48 | **52** | `48` network/CLI + `4` lifecycle/GUI offscreen |
| **✅ Pass** | 37 (77.1%) | 48 (100.0%) | **52 (100.0%)** | **100%** Pass, 0 Fail, 0 Error |
| **❌ Fail** | 11 (22.9%) | 0 (0.0%) | **0 (0.0%)** | Đã xử lý sạch thêm lỗi `TC-BRF-049` từ test tay |
| **⚠️ Error / Blocked** | 0 | 0 | **0** | Không còn cảnh báo `[WinError 10038]` ở `TC-EDG-031` |
| **GUI Smoke Test (`offscreen`)** | — | `GUI_SMOKE_ALL_OK` | **`52/52 OK`** | Đã tích hợp `TC-BRF-022`, `023`, `049`, `TC-EDG-003` vào `unittest` |

### Tổng hợp theo Tệp Kiểm thử

| File kiểm thử | Nhóm nội dung | Tổng | ✅ Pass | ❌ Fail | Tỉ lệ Pass |
|---|---|---:|---:|---:|---:|
| [tests/auto/test_protocol.py](../auto/test_protocol.py) | Protocol, Framing & Fuzzing TCP | 13 | 13 | 0 | 100.0% |
| [tests/auto/test_udp_cli.py](../auto/test_udp_cli.py) | UDP Discovery, Reaper & CLI Args | 12 | 12 | 0 | 100.0% |
| [tests/auto/test_tcp_chat.py](../auto/test_tcp_chat.py) | TCP Chat, Ordering & Multi-peer | 7 | 7 | 0 | 100.0% |
| [tests/auto/test_file_transfer.py](../auto/test_file_transfer.py) | File Transfer, SHA-256 & Security | 16 | 16 | 0 | 100.0% |
| [tests/auto/test_app_gui.py](../auto/test_app_gui.py) | Port-Conflict Lifecycle & Typing GUI Offscreen | 4 | 4 | 0 | 100.0% |
| **Tổng cộng** | | **52** | **52** | **0** | **100.0%** |

---

## 2. Kết quả Chi tiết 48/48 Test Cases Tự động

### 2.1 `tests/test_protocol.py` (13/13 Pass)

| Mã TC | Nhóm | Hàm kiểm thử | Kết quả | Chi tiết & Bằng chứng |
|---|---|---|:---:|---|
| `TC-BRF-039` | 1.5 | `test_tc_brf_039_pack_and_parse_hello` | ✅ Pass | `pack_hello` và `parse_hello_packet` đúng chuẩn `HELLO\|Alice\|5001\|online` / `away`. |
| `TC-BRF-040` | 1.5 | `test_tc_brf_040_msg_utf8_byte_length` | ✅ Pass | Đóng gói `Á` (2 bytes) và `🚀` (4 bytes) đúng độ dài byte UTF-8. |
| `TC-BRF-041` | 1.5 | `test_tc_brf_041_tcp_coalescing` | ✅ Pass | 10 frame `MSG` gửi dính liền trong 1 lần `sendall()` tách đủ 10/10 tin. |
| `TC-BRF-042` | 1.5 | `test_tc_brf_042_tcp_fragmentation` | ✅ Pass | Gửi từng 1 byte một với delay 2ms vẫn ghép chuẩn `"Hello World!"`. |
| `TC-BRF-043` | 1.5 | `test_tc_brf_043_file_frame_sequence` | ✅ Pass | Chuỗi frame `FILE_START(150000)` → 3 `FILE_CHUNK(65536, 65536, 18928)` → `FILE_END` chính xác. |
| `TC-BRF-044` | 1.5 | `test_tc_brf_044_bye_on_close_all` | ✅ Pass | `TCPSender.close_all("Alice")` gửi `BYE\|Alice\n` và kích hoạt `on_peer_disconnected("Alice")`. |
| `TC-EDG-014` | 2.2 | `test_tc_edg_014_blank_lines_between_frames` | ✅ Pass | Bỏ qua `\n\r\n\n` giữa các frame và nhận đủ `"hi"`, `"bye"`. |
| `TC-EDG-015` | 2.2 | `test_tc_edg_015_malformed_tcp_headers` | ✅ Pass | Từ chối header sai/âm/tên rỗng và tiếp tục nhận frame hợp lệ `"ok"` sau đó. |
| `TC-EDG-016` | 2.2 | `test_tc_edg_016_oversized_header_rejected` | ✅ Pass | Ngắt socket khi header vượt `MAX_HEADER_BYTES` (4096B) và vẫn phục vụ client khác. |
| `TC-EDG-017` | 2.2 | `test_tc_edg_017_huge_msg_length_dos` | ✅ Pass | **Đã fix `BUG-08`:** Server từ chối ngay `MSG\|Mallory\|2000000000` (`> MAX_MSG_BYTES = 2MB`) và đóng kết nối. |
| `TC-EDG-018` | 2.2 | `test_tc_edg_018_huge_file_chunk_length_dos` | ✅ Pass | **Đã fix `BUG-08`:** Server từ chối ngay `FILE_CHUNK\|2000000000` (`> MAX_CHUNK_BYTES = 1MB`) và đóng kết nối. |
| `TC-EDG-019` | 2.2 | `test_tc_edg_019_zero_len_and_invalid_utf8_payload` | ✅ Pass | `length=0` trả `""`; byte UTF-8 lỗi `\xff\xfe\xfd\x80` chuyển thành `\ufffd` an toàn. |
| `TC-EDG-051` | 2.5 | `test_tc_edg_051_delimiter_and_mixed_newlines_in_payload` | ✅ Pass | Payload chứa `\|`, `\r\n`, `\n`, `'`, `"` truyền nguyên vẹn qua framing. |

### 2.2 `tests/test_udp_cli.py` (12/12 Pass)

| Mã TC | Nhóm | Hàm kiểm thử | Kết quả | Chi tiết & Bằng chứng |
|---|---|---|:---:|---|
| `TC-BRF-002` | 1.1 | `test_tc_brf_002_udp_broadcast_interval_3s` | ✅ Pass | Nhận ≥3 datagram `HELLO\|Alice\|5001\|online` với chu kỳ đo được ~3.0s. |
| `TC-BRF-004` | 1.1 | `test_tc_brf_004_ignore_self_hello` | ✅ Pass | Tên chuẩn `"Alice"` không tự thêm vào `listener.peers` khi nhận gói của chính mình. |
| `TC-BRF-006` | 1.1 | `test_tc_brf_006_peer_timeout_10s_reaper` | ✅ Pass | Giữ peer ở 9.5s; xóa peer và gọi `on_peer_offline` khi quá 10s (10.5s). |
| `TC-BRF-014` | 1.2 | `test_tc_brf_014_away_status_persists_across_heartbeats` | ✅ Pass | Sau `set_status("away")`, ≥3 chu kỳ kế tiếp đều phát `HELLO\|Alice\|5001\|away`. |
| `TC-EDG-004` | 2.1 | `test_tc_edg_004_cli_port_zero` | ✅ Pass | **Đã fix:** `parse_arguments()` từ chối `--port 0` với thông báo `--port must be between 1 and 65535`. |
| `TC-EDG-005` | 2.1 | `test_tc_edg_005_cli_port_out_of_range` | ✅ Pass | **Đã fix:** `parse_arguments()` từ chối `--port -1`, `--port 65536` và `--port abc`. |
| `TC-EDG-006` | 2.1 | `test_tc_edg_006_cli_empty_or_whitespace_name` | ✅ Pass | **Đã fix:** `parse_arguments()` từ chối `--name ""` và `--name "   "`. |
| `TC-EDG-007` | 2.1 | `test_tc_edg_007_name_with_pipe_or_spaces_self_discovery` | ✅ Pass | **Đã fix `BUG-05`:** `UDPListener` chuẩn hóa `my_name` qua `sanitize_name()`, chặn tự phát hiện chính mình. |
| `TC-EDG-008` | 2.1 | `test_tc_edg_008_duplicate_peer_names` | ✅ Pass | **Đã fix `BUG-05` / `BUG-15`:** Hai peer trùng tên `Bob` ở port `5001` và `5002` đều được giữ riêng theo endpoint. |
| `TC-EDG-012` | 2.2 | `test_tc_edg_012_malformed_udp_fuzzing` | ✅ Pass | Bỏ qua 8 gói UDP rác/UTF-8 lỗi, vẫn sống và nhận `ValidPeer`. |
| `TC-EDG-031` | 2.3 | `test_tc_edg_031_status_toggle_race_with_stop` | ✅ Pass | **Đã fix `BUG-12`:** `_sock_lock` bảo vệ `self._sock` triệt để; sạch 100%, không còn `[WinError 10038]`. |
| `TC-EDG-035` | 2.3 | `test_tc_edg_035_clean_shutdown_and_reaper_resilience` | ✅ Pass | **Đã fix `BUG-16`:** `ReaperThread` dùng `_stop_event.wait()`, bọc `try/except`, dừng tức thì và không chết khi callback lỗi. |

### 2.3 `tests/test_tcp_chat.py` (7/7 Pass)

| Mã TC | Nhóm | Hàm kiểm thử | Kết quả | Chi tiết & Bằng chứng |
|---|---|---|:---:|---|
| `TC-BRF-018` | 1.3 | `test_tc_brf_018_burst_50_messages_ordered` | ✅ Pass | 50/50 tin nhắn gửi liên tiếp đến đúng thứ tự `Msg 1 → Msg 50`. |
| `TC-BRF-019` | 1.3 | `test_tc_brf_019_bidirectional_full_duplex` | ✅ Pass | Chat song song 2 chiều 50×2 tin hoàn tất không deadlock. |
| `TC-BRF-021` | 1.3 | `test_tc_brf_021_utf8_vietnamese_and_emoji` | ✅ Pass | Tiếng Việt có dấu + Emoji `☀️🚀✅` khớp 100%. |
| `TC-BRF-027` | 1.3 | `test_tc_brf_027_three_peers_concurrent_mesh` | ✅ Pass | 3 peer gửi chéo đồng thời 6 chiều × 30 tin = 180/180 tin nguyên vẹn. |
| `TC-EDG-025` | 2.2 | `test_tc_edg_025_disconnect_mid_header_or_payload` | ✅ Pass | Ngắt socket giữa header/payload không tạo tin hỏng và không ảnh hưởng kết nối sau. |
| `TC-EDG-030` | 2.3 | `test_tc_edg_030_peer_changes_tcp_port_mid_session` | ✅ Pass | Phát hiện peer đổi cổng `port1 → port2`, dọn `old_key` và kết nối gửi `"after"` thành công. |
| `TC-EDG-032` | 2.3 | `test_tc_edg_032_stress_5_clients_500_messages` | ✅ Pass | 5 client đồng thời gửi 500/500 tin tới `TCPServer` an toàn. |

### 2.4 `tests/test_file_transfer.py` (16/16 Pass)

| Mã TC | Nhóm | Hàm kiểm thử | Kết quả | Chi tiết & Bằng chứng |
|---|---|---|:---:|---|
| `TC-BRF-033` | 1.4 | `test_tc_brf_033_file_transfer_integrity_sha256` | ✅ Pass | Truyền `.txt`, `.png`, `.zip` vào thư mục tải về và khớp `SHA-256` 100%. |
| `TC-BRF-034` | 1.4 | `test_tc_brf_034_large_file_50mb_concurrent_with_chat` | ✅ Pass | Truyền file `50 MB` song song 30/30 tin `MSG`, file khớp `SHA-256`. |
| `TC-BRF-035` | 1.4 | `test_tc_brf_035_file_socket_close_no_false_disconnect` | ✅ Pass | Đóng kết nối truyền file không kích hoạt nhầm `on_peer_disconnected`. |
| `TC-BRF-036` | 1.4 | `test_tc_brf_036_duplicate_filename_no_overwrite` | ✅ Pass | Trùng tên `tailieu.pdf` tạo `tailieu (1).pdf`, `tailieu (2).pdf` không ghi đè. |
| `TC-BRF-047` | 1.6 | `test_tc_brf_047_interrupted_transfer_deletes_partial_file` | ✅ Pass | Đứt kết nối giữa chừng gọi `on_file_failed` và xóa sạch partial file `cut.bin`. |
| `TC-BRF-048` | 1.6 | `test_tc_brf_048_non_existent_file_error` | ✅ Pass | `FileSenderThread` trả `is_success=False` khi file nguồn không tồn tại. |
| `TC-EDG-020` | 2.2 | `test_tc_edg_020_path_traversal_unix_and_windows` | ✅ Pass | **Đã fix `BUG-08`:** Chuẩn hóa `replace("\\", "/")` trước `os.path.basename()`, chặn traversal cả `/` lẫn `\` trên mọi HĐH. |
| `TC-EDG-021` | 2.2 | `test_tc_edg_021_dangerous_filenames_no_crash` | ✅ Pass | Tên rỗng, `.`, `..`, `bad:file?.txt`, `a*b<c>.txt` không làm crash server; file sau vẫn nhận tốt. |
| `TC-EDG-023` | 2.2 | `test_tc_edg_023_file_end_filename_mismatch` | ✅ Pass | **Đã fix `BUG-08`:** Đối chiếu tên file ở `TYPE_FILE_END`, báo lỗi và xóa file nếu lệch tên. |
| `TC-EDG-024` | 2.2 | `test_tc_edg_024_orphan_chunk_and_exceeding_expected_size` | ✅ Pass | **Đã fix:** Dừng ghi, xóa file tạm và báo lỗi ngay khi `received_size + len(chunk) > expected_size`. |
| `TC-EDG-036` | 2.4 | `test_tc_edg_036_zero_byte_file` | ✅ Pass | File `0 B` báo tiến độ `(0, 0)` không chia cho 0 và lưu thành công `0 B`. |
| `TC-EDG-037` | 2.4 | `test_tc_edg_037_chunk_boundary_sizes` | ✅ Pass | Các file biên `65535 B`, `65536 B`, `65537 B` khớp kích thước và `SHA-256`. |
| `TC-EDG-041` | 2.4 | `test_tc_edg_041_source_file_truncated_mid_transfer` | ✅ Pass | Cắt ngắn file nguồn khi đang gửi kích hoạt `Incomplete file` và xóa partial file. |
| `TC-EDG-042` | 2.4 | `test_tc_edg_042_download_dir_deleted_or_readonly` | ✅ Pass | Tự tạo lại `downloads/` nếu bị xóa; bắt `PermissionError` không crash server. |
| `TC-EDG-043` | 2.4 | `test_tc_edg_043_special_chars_unicode_emoji_filename` | ✅ Pass | Tên file tiếng Việt + Emoji + `\|` được sanitize thành `_` và tránh ghi đè `(1)`. |
| `TC-EDG-044` | 2.4 | `test_tc_edg_044_max_path_long_filename` | ✅ Pass | Tên file 249 ký tự không làm crash server, phiên kế tiếp `normal.txt` hoạt động bình thường. |

### 2.5 `tests/auto/test_app_gui.py` (4/4 Pass)

| Mã TC | Nhóm | Hàm kiểm thử | Kết quả | Chi tiết & Bằng chứng |
|---|---|---|:---:|---|
| `TC-BRF-049` | 1.6 | `test_tc_brf_049_tcp_port_conflict_no_ghost_broadcast_and_clean_exit` | ✅ Pass | **Đã fix:** Khi cổng TCP bị chiếm, app tắt sạch service, hiện `QMessageBox.critical` (`exit code 1`), không mở `MainWindow` và **0 gói `HELLO`** phát ra UDP. |
| `TC-EDG-003` | 2.1 | `test_tc_edg_003_udp_port_conflict_no_ghost_broadcast_and_releases_tcp` | ✅ Pass | Khi cổng UDP bị chiếm độc quyền, `shutdown()` giải phóng `TCPServer` trước khi hiện hộp thoại lỗi và thoát sạch (`exit code 1`). |
| `TC-BRF-022` | 1.3 | `test_tc_brf_022_no_interruption_while_typing_active_partner` | ✅ Pass | Nhận 3 tin liên tiếp từ active partner giữ nguyên 100% nội dung đang gõ dở và vị trí con trỏ `MessageComposer`. |
| `TC-BRF-023` | 1.3 | `test_tc_brf_023_no_interruption_while_typing_other_peer` | ✅ Pass | Nhận 2 tin từ peer khác (tạo Toast + tăng badge unread) không chuyển chat và giữ nguyên nội dung, vị trí con trỏ đang gõ. |

---

## 3. Hướng dẫn Chạy lại Kiểm thử Tự động

```powershell
# Chạy toàn bộ 52 test cases tự động
.\.venv\Scripts\python.exe -m unittest discover -s tests -v

# Chạy riêng từng module
.\.venv\Scripts\python.exe -m unittest tests.auto.test_protocol -v
.\.venv\Scripts\python.exe -m unittest tests.auto.test_udp_cli -v
.\.venv\Scripts\python.exe -m unittest tests.auto.test_tcp_chat -v
.\.venv\Scripts\python.exe -m unittest tests.auto.test_file_transfer -v
.\.venv\Scripts\python.exe -m unittest tests.auto.test_app_gui -v
```
