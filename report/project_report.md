<!-- Trang bìa -->

<div align="center">

**TRƯỜNG ĐẠI HỌC KHOA HỌC TỰ NHIÊN, ĐHQG - TP.HCM**  
**KHOA CÔNG NGHỆ THÔNG TIN**

![Logo Trường Đại học Khoa học Tự nhiên, ĐHQG - TP.HCM](assets/logo.png)

---

### BÁO CÁO ĐỒ ÁN MÔN HỌC MẠNG MÁY TÍNH

# ỨNG DỤNG TRÒ CHUYỆN VÀ CHIA SẺ TẬP TIN NGANG HÀNG QUA MẠNG LAN (P2P LAN CHAT & FILE SHARING)

</div>

- **Học phần:** Mạng máy tính (CSC10008)
- **Lớp:** 25CTT5
- **Giảng viên hướng dẫn:** Lê Hà Minh
- **Nhóm sinh viên thực hiện:**

| STT | Họ và tên | MSSV | Phân công thực hiện |
|---:|---|---|---|
| 1 | Lương Hồ Trọng Hùng | 25120329 | Phát triển tầng mạng gửi (`UDPBroadcaster`, `TCPSender`, `FileSenderThread`); kiểm thử LAN 2 máy thật và bắt, phân tích gói tin Wireshark |
| 2 | Trần Lê Hưng | 25120332 | Lập kế hoạch, tầng mạng nhận & giao thức (`UDPListener`, `TCPServer`, `protocol`, `UnreadStore`); tích hợp `app.py`, giao diện PyQt6, đóng gói `.exe` và kiểm thử/gỡ lỗi |

---

## Tóm tắt

Đồ án xây dựng ứng dụng trò chuyện và chia sẻ tập tin ngang hàng (Peer-to-Peer — P2P) qua mạng LAN/Wi-Fi bằng Python Native Socket API (`socket`, `threading`) và giao diện PyQt6 (`PyQt6>=6.5.0`). Hệ thống loại bỏ hoàn toàn máy chủ trung tâm bằng cách phối hợp hai giao thức tầng giao vận: UDP (`UDP broadcast` cổng `9999`, chu kỳ `3.0s`, timeout `10.0s`) để phát hiện thiết bị và trạng thái `online`/`away`; TCP (cổng mặc định `5000`) kết hợp `message framing` (`MSG`, `FILE_START`, `FILE_CHUNK`, `FILE_END`, `BYE`) để nhắn tin `full-duplex` và truyền tệp song song. Kiến trúc đa luồng dùng `threading.Lock` và `pyqtSignal` bảo đảm tin nhắn đến không làm gián đoạn thao tác gõ phím, được kiểm chứng qua `64/64` test cases tự động (`tests/auto/`, `100%` Pass) cùng kiểm thử thủ công.

---

## 1. Giới thiệu và Cơ sở Giao thức

### 1.1. Bối cảnh, Phạm vi và Cấu hình Hệ thống

Trong môi trường mạng nội bộ không phụ thuộc Internet hoặc máy chủ trung tâm, mô hình P2P cho phép mọi nút mạng chạy cùng một chương trình thống nhất để tự động khám phá lẫn nhau, trao đổi tin nhắn nhiều chiều và chia sẻ tập tin trực tiếp. Phạm vi đồ án bao phủ đầy đủ các tính năng cốt lõi: phát hiện peer tự động kèm thông báo trực tuyến/ngoại tuyến khi thiết bị tham gia hoặc rời mạng, đồng bộ trạng thái `online` / `away`, loại bỏ peer mất kết nối sau `10.0s`, nhắn tin đồng thời với nhiều peer mà không làm mất nội dung đang soạn thảo, thông báo tin chưa đọc, truyền tệp kèm tiến độ phần trăm song song với luồng chat, và xử lý các lỗi mạng thường gặp.

Toàn bộ tham số cấu hình mặc định và ngưỡng bảo vệ giao thức được tập trung tại `config.py` và `network/tcp_receiver.py`, tổng hợp trong Bảng 1.

**Bảng 1.** Bảng tham chiếu nhanh các tham số cấu hình và giới hạn an toàn của hệ thống.

| Tham số | Giá trị | Tham số | Giá trị |
|---|---|---|---|
| `DEFAULT_UDP_PORT` | `9999` | `DEFAULT_TCP_PORT` | `5000` |
| Dải quét cổng TCP | `5000–5020` | `BROADCAST_IP` | `"255.255.255.255"` |
| `BROADCAST_INTERVAL` | `3.0 s` | `PEER_TIMEOUT` | `10.0 s` |
| `REAPER_INTERVAL` | `1.0 s` | `TCP_SOCK_TIMEOUT` | `2.0 s` |
| `TCP_SEND_TIMEOUT` | `5.0 s` | `CHUNK_SIZE` | `64 KB` |
| `MAX_HEADER_BYTES` | `4,096 B` | `MAX_MSG_BYTES` | `64 KB` |
| `MAX_CHUNK_BYTES` | `1 MB` | `MAX_MESSAGE_CHARS` | `10,000 ký tự` |

### 1.2. Cơ sở Lựa chọn Giao thức UDP và TCP

Tác vụ phát hiện thiết bị đòi hỏi nút mạng quảng bá danh tính tới toàn bộ mạng con khi chưa biết địa chỉ IP của đối tác. Giao thức UDP hỗ trợ `UDP broadcast` phi kết nối (`connectionless`) giúp tiết kiệm tài nguyên bắt tay, đồng thời việc mất ngẫu nhiên một `datagram` được chấp nhận vì gói `HELLO` lặp lại mỗi `3.0s`. Ngược lại, tin nhắn văn bản và tập tin nhị phân yêu cầu độ tin cậy tuyệt đối và đúng thứ tự nên bắt buộc sử dụng TCP (`connection-oriented`). Vì TCP truyền dữ liệu theo dòng byte liên tục (`byte stream`) không có ranh giới tự nhiên, hệ thống tự thiết kế cơ chế `message framing` ở tầng ứng dụng. Bảng 2 đối chiếu vai trò của hai giao thức.

**Bảng 2.** So sánh vai trò và đặc tính của UDP và TCP trong hệ thống.

| Tiêu chí | Giao thức UDP | Giao thức TCP |
|---|---|---|
| Vai trò | Phát hiện peer (`peer discovery`) và trạng thái (`online`/`away`) | Truyền tin nhắn (`MSG`), ngắt phiên (`BYE`) và tệp (`FILE_*`) |
| Mô hình | Phi kết nối (`connectionless`), từng `datagram` độc lập | Hướng kết nối (`connection-oriented`), dòng byte liên tục |
| Độ tin cậy | Chấp nhận mất gói cục bộ (lặp lại mỗi `3.0s`) | Không mất dữ liệu, đúng thứ tự, không trùng lặp |
| Phân tách tin | Mỗi `datagram` là trọn vẹn một bản tin `HELLO` | Áp dụng `message framing` (`header\n` + độ dài byte chính xác) |

---

## 2. Kiến trúc Hệ thống

### 2.1. Kiến trúc Phân lớp và Tổ chức Mã nguồn

Ứng dụng được tổ chức theo bốn lớp tách biệt lỏng: Giao diện (`gui/`), Điều phối (`app.py`), Dữ liệu lõi (`core/`) và Mạng (`network/`). Các module trong `network/` chỉ dùng `socket` thuần Python và giao tiếp ra ngoài qua `callback`, hoàn toàn độc lập với PyQt6; chiều ngược lại, `gui/` nhận sự kiện cập nhật từ luồng nền thông qua `pyqtSignal`. Đáng chú ý, thay vì tách tệp `file_receiver.py` riêng, nhóm tích hợp luồng tiếp nhận `FILE_START` / `FILE_CHUNK` / `FILE_END` trực tiếp vào `TCPServer` (`network/tcp_receiver.py`) vì cả chat và truyền tệp đều dùng chung cổng TCP lắng nghe duy nhất được quảng bá qua UDP, sau đó phân nhánh xử lý trên từng luồng `handle_client()` dựa vào loại header. Kiến trúc tổng thể và vai trò các nhóm module được trình bày ở Hình 1 và Bảng 3.

```mermaid
flowchart TB
    subgraph PeerA["Peer A (Ứng dụng LAN Chat)"]
        GUI["gui/: StartupDialog, MainWindow, Widgets"]
        APP["app.py: _build_session, Callbacks, pyqtSignal, state_lock"]
        CORE["core/: PeerInfo, UnreadStore"]
        UDP_MOD["Tầng UDP: UDPBroadcaster, UDPListener + ReaperThread"]
        TCP_MOD["Tầng TCP: TCPSender, FileSenderThread, TCPServer"]
        GUI <--> APP
        APP <--> CORE
        APP <--> UDP_MOD
        APP <--> TCP_MOD
    end
    UDP_MOD <--> UDP_CH["UDP Broadcast (9999): HELLO"]
    TCP_MOD <--> TCP_CH["TCP Stream (5000+): MSG / FILE_* / BYE"]
    UDP_CH <--> PeerB["Peer B (LAN / Loopback)"]
    TCP_CH <--> PeerB
```

*Hình 1. Kiến trúc phân lớp tổng thể và cơ chế giao tiếp P2P qua UDP và TCP.*

**Bảng 3.** Phân bổ vai trò các thành phần chính trong mã nguồn.

| Thành phần | Tệp / Thư mục | Trách nhiệm chính |
|---|---|---|
| Cấu hình & Lõi | `config.py`, `core/models.py`, `core/unread_store.py` | Hằng số mạng/giới hạn, `PeerInfo`, bộ đếm `UnreadStore` an toàn đa luồng |
| Giao thức & UDP | `network/protocol.py`, `udp_sender.py`, `udp_receiver.py` | Đóng/mở gói tin, phát `HELLO` `3.0s`, lắng nghe `9999` và `ReaperThread` `10.0s` |
| Truyền tải TCP | `network/tcp_sender.py`, `tcp_receiver.py`, `file_sender.py` | Cache socket outbound, `TCPServer` đa luồng xử lý framing/lưu tệp, gửi tệp `64 KB`/khối |
| Điều phối | `app.py` | Parse CLI, vòng đời khởi chạy/tắt sạch, kết nối `network/` – `core/` – `gui/` |
| Giao diện | `gui/startup_dialog.py`, `main_window.py`, `widgets/*` | Hộp thoại chọn cổng, chat 2 cột, `Slash Commands`, media nội tuyến, Light/Dark Mode |

### 2.2. Giao diện PyQt6, Slash Commands và Đóng gói Windows

Nhóm lựa chọn giao diện đồ họa PyQt6 kết hợp đầy đủ bộ `Slash Commands` nhằm tối ưu trải nghiệm sử dụng mà vẫn giữ tính tương thích lệnh. Khi chạy `python app.py` không kèm đủ `--name` và `--port`, `StartupDialog` hiển thị danh sách tài khoản gần nhất từ `~/.lan_chat_history/`, quét cổng bận trong dải `5000–5020` bằng `is_tcp_port_available()` (dùng `SO_EXCLUSIVEADDRUSE` trên Windows để phát hiện chính xác trùng cổng), gợi ý cổng trống đầu tiên và hỗ trợ bật chế độ phiên sạch (`--no-history`, không đọc/ghi lịch sử JSON).

Trên cửa sổ chính `MainWindow`, cột trái hiển thị thông tin cục bộ, bộ chọn trạng thái `online` / `away`, ô lọc và danh sách `PeerItemWidget` kèm badge chưa đọc; cột phải chứa `WelcomeView`, `FileTransferTray`, vùng chat hỗ trợ xem trước ảnh và phát video `.mp4` (`gui/widgets/video_player.py`), kéo-thả tệp có hộp thoại xác nhận (`DropOverlay`), `ToastManager`, `SystemLogDrawer` và khung nhập `MessageComposer` (`Enter` gửi, `Shift+Enter` xuống dòng, `EmojiPickerPopup`). Cả màn hình chào mừng và khung nhập đều tích hợp `CommandListPopup` thực thi `7` lệnh chuẩn qua `_execute_slash_command()`: `/list`, `/chat <tên>`, `/send [đường_dẫn]`, `/leave`, `/status <online|away>`, `/help` và `/quit`; đồng thời kiểm tra hợp lệ mọi thao tác như cảnh báo đối tác ngoại tuyến, kiểm tra tệp không tồn tại (`os.path.isfile()`) và nhắc cú pháp `/help` khi nhập sai lệnh để ứng dụng không bị crash. Để triển khai thuận tiện trên Windows, `build_exe.ps1` và `LANChat.spec` đóng gói ứng dụng bằng PyInstaller (`--onedir --windowed`) kèm `app_icon.ico`, thiết lập `AppUserModelID` riêng và tự động chọn thư mục lưu tệp `downloads/` (fallback sang `~\Downloads\LANChat` nếu thiếu quyền ghi), với hướng dẫn cài đặt và chạy chi tiết tại `README.md` [[1]](#ref-1).

![Giao diện PyQt6](assets/gui_screenshot.png)

*Hình 2. Giao diện PyQt6 gồm hộp thoại khởi chạy `StartupDialog` và cửa sổ chính `MainWindow`.*

---

## 3. Mô hình Đa luồng và Đồng bộ hóa

### 3.1. Phân bổ Các Luồng Thực thi

Vì giao diện PyQt6 chạy trên một `event loop` duy nhất tại Qt Main Thread, mọi tác vụ I/O mạng chặn (`recvfrom()`, `accept()`, `connect()`, `recv()`, `sendall()`) được tách sang các `daemon thread` độc lập theo Bảng 4 và Hình 3. Việc chạy `_send_worker()` cho mỗi lần gửi tin nhắn và `FileSenderThread` trên kết nối TCP riêng cho mỗi tệp bảo đảm quá trình truyền tệp lớn không bao giờ chặn luồng chat hay làm đơ giao diện.

**Bảng 4.** Mô hình phân bổ các luồng thực thi trong hệ thống.

| Tên luồng | Lớp / Hàm | Tác nhân chờ | Trách nhiệm chính |
|---|---|---|---|
| **Qt Main Thread** | `app.py`, `MainWindow` | `Qt Event Loop`, `pyqtSignal` | Xử lý phím/chuột, hiển thị chat, thực thi lệnh và điều phối callback |
| **UDP Broadcaster** | `UDPBroadcaster` | `Event.wait(3.0)` | Gửi `HELLO` định kỳ `3.0s` hoặc tức thời khi đổi trạng thái |
| **UDP Listener** | `UDPListener` | `recvfrom(4096)` (1s) | Lắng nghe cổng `9999`, bóc tách `HELLO`, lọc gói bản thân, cập nhật `peers` |
| **Peer Reaper** | `ReaperThread` | `Event.wait(1.0)` | Quét mỗi `1.0s`, xóa peer quá hạn `10.0s` và báo `on_peer_offline` |
| **TCP Acceptor** | `TCPServer.run()` | `accept()` (1s) | Chấp nhận kết nối TCP đến và sinh một luồng worker cho mỗi socket |
| **TCP Peer Worker** | `TCPServer.handle_client()` | `client_sock.recv()` | Giải mã `MSG`/`BYE`/`FILE_*`, ghi tệp và dọn partial file khi lỗi |
| **File Sender** | `FileSenderThread` | Đọc tệp & `sendall()` | Mở kết nối TCP riêng, gửi từng khối `64 KB` và báo tiến độ % |
| **Chat Send Worker** | `_send_worker()` | `connect()` & `sendall()` | Gửi `MSG` bất đồng bộ, tránh treo UI khi gặp `half-open TCP` |

```mermaid
flowchart LR
    BG["Daemon Threads: UDPBroadcaster, UDPListener, ReaperThread, TCPServer, FileSenderThread, _send_worker"]
    SYNC["Lock: UDPListener.lock, _sock_lock, TCPSender._lock, TCPServer._lock, state_lock"]
    QT["Qt Main Thread: Queued pyqtSignal -> MainWindow Slots -> UI"]
    BG <--> SYNC --> QT
```

*Hình 3. Mô hình đa luồng, các khóa đồng bộ `threading.Lock` và cầu nối `pyqtSignal` về Qt Main Thread.*

### 3.2. Đồng bộ hóa, Bảo toàn Gõ phím và Vòng đời Dịch vụ

Mọi vùng dữ liệu dùng chung đều được khóa bằng `threading.Lock`: `UDPListener.lock` bảo vệ `peers` và `_endpoint_to_key` (bên trong `reaper_check()` dùng `list(self.peers.items())` để snapshot trước khi gọi callback ngoài khóa nhằm tránh `deadlock`); `_sock_lock` bảo vệ `UDPBroadcaster._sock`; `TCPSender._lock` bảo vệ cache socket `ip:port`; `TCPServer._lock` bảo vệ `_client_sockets`; `UnreadStore._lock` bảo vệ bộ đếm tin chưa đọc; và `state_lock` trong `app.py` đồng bộ hóa `peer_endpoints`. Các luồng nền cập nhật UI thông qua `pyqtSignal` (`QueuedConnection` của Qt), giúp `MessageComposer` tách biệt hoàn toàn khỏi luồng đến: khi có tin nhắn từ đối tác hiện tại hoặc từ peer khác (bật `ToastWidget` với `Qt.FocusPolicy.NoFocus`), nội dung đang gõ dở và vị trí con trỏ được giữ nguyên 100%.

Về vòng đời khởi tạo, `app.py` chạy `tcp_server.start()` và `udp_listener.start()` rồi chờ `wait_ready(2.0)` xác nhận bind thành công trước khi cho phép `udp_broadcaster.start()` và `window.show()`; nếu trùng cổng, `shutdown()` được gọi ngay để giải phóng cổng trước khi báo lỗi (`exit(1)` ở CLI hoặc vòng lặp chọn lại cổng trên `StartupDialog`). Khi thoát (`/quit` hoặc `aboutToQuit`), `shutdown()` chạy đúng một lần theo thứ tự: gửi `BYE` qua `tcp_sender.close_all()`, dừng `udp_broadcaster`, dừng `udp_listener` (đánh thức `ReaperThread` qua `Event.set()`), và đóng `tcp_server` cùng toàn bộ socket khách trong giới hạn `THREAD_TIMEOUT = 2.0s`.

---

## 4. Thiết kế Giao thức Tầng Ứng dụng và Message Framing

### 4.1. Giao thức UDP Discovery và Trạng thái

Mỗi nút mạng phát bản tin UTF-8 `HELLO|<name>|<tcp_port>|<status>` mỗi `3.0s` trên cổng UDP `9999`. Trước khi đóng gói, `sanitize_name()` (`network/protocol.py`) đổi ký tự `|` thành `_` và xóa `\r`, `\n`; phía nhận `parse_hello_packet()` kiểm tra đúng 4 trường, tên khác rỗng, trạng thái thuộc `{"online", "away"}` và `1 <= tcp_port <= 65535`. Để tránh gói tin tới `255.255.255.255` đi nhầm card mạng ảo (VMware/Docker/VPN) trên Windows, `UDPBroadcaster` gửi song song tới địa chỉ broadcast subnet `/24` thực tế qua `_detect_subnet_broadcast()`. Phía `UDPListener._is_self_packet()` lọc bỏ gói của bản thân dựa trên tên, cổng TCP và IP cục bộ, đồng thời dùng `_endpoint_to_key` phân biệt các peer trùng tên dưới dạng `"Name (ip:port)"`.

### 4.2. Cơ chế TCP Message Framing và Truyền Tập tin Song song

Do TCP là dòng byte liên tục dễ xảy ra `coalescing` (`sticky packet` — gộp nhiều khung trong một lần `recv()`) và `fragmentation` (`partial read` — cắt rời một khung qua nhiều lần `recv()`), hệ thống thiết kế giao thức framing gồm một dòng header kết thúc bằng `\n` kèm độ dài byte payload chính xác, theo sau là đúng số byte thô đó (Bảng 5). Trong `network/tcp_receiver.py`, `TCPServer.recv_line()` đọc từng byte một (`sock.recv(1)`, giới hạn `MAX_HEADER_BYTES = 4096`) để tuyệt đối không đọc lẹm sang payload phía sau và phân biệt EOF sạch (`None`) với dòng trống (`""`); sau đó `recv_exact()` lặp `sock.recv(n_bytes - len(buf))` đến khi đủ byte (Đoạn mã 1 và Đoạn mã 2).

**Bảng 5.** Đặc tả định dạng các bản tin giao thức tầng ứng dụng.

| Bản tin | Tầng | Định dạng chi tiết | Hành vi xử lý |
|---|---|---|---|
| `HELLO` | UDP (`9999`) | `HELLO\|<name>\|<tcp_port>\|<status>` | Quảng bá hiện diện mỗi `3.0s` hoặc khi đổi trạng thái |
| `MSG` | TCP | `MSG\|<sender>\|<byte_len>\n<utf8>` | Khung tin nhắn văn bản (giới hạn `MAX_MSG_BYTES = 64 KB`) |
| `BYE` | TCP | `BYE\|<sender_name>\n` | Thông báo peer chủ động đóng phiên chat khi thoát |
| `FILE_START` | TCP | `FILE_START\|<sender>\|<file>\|<size>\n` | Khởi tạo nhận tệp mới, cấp phát tên duy nhất trong `downloads/` |
| `FILE_CHUNK` | TCP | `FILE_CHUNK\|<chunk_len>\n<raw_bytes>` | Khối nhị phân `64 KB` (giới hạn `MAX_CHUNK_BYTES = 1 MB`) |
| `FILE_END` | TCP | `FILE_END\|<filename>\n` | Kiểm tra khớp tổng byte và tên tệp trước khi hoàn tất |

```python
@staticmethod
def recv_line(sock: socket.socket) -> Optional[str]:
    buf = bytearray()
    while True:
        byte = sock.recv(1)
        if not byte:
            if not buf:
                return None
            raise ConnectionError("Connection was closed while reading header")
        if byte == b"\n":
            break
        buf.extend(byte)
        if len(buf) > MAX_HEADER_BYTES:
            raise ValueError("Header is oversized")
    return buf.decode(config.ENCODING, errors="replace")
```

*Đoạn mã 1: `TCPServer.recv_line()` (`network/tcp_receiver.py`) đọc header từng byte tránh đọc lẹm payload.*

```python
@staticmethod
def recv_exact(sock: socket.socket, n_bytes: int) -> bytes:
    if n_bytes == 0:
        return b""
    buf = bytearray()
    while len(buf) < n_bytes:
        chunk = sock.recv(n_bytes - len(buf))
        if not chunk:
            raise ConnectionError("Connection closed before full-data received")
        buf.extend(chunk)
    return bytes(buf)
```

*Đoạn mã 2: `TCPServer.recv_exact()` (`network/tcp_receiver.py`) giải quyết hiện tượng `partial read`.*

Đối với truyền tập tin, `FileSenderThread` mở một kết nối TCP riêng tới `(peer.ip, peer.tcp_port)` để không trộn byte với kênh chat, gửi `FILE_START`, đọc từng khối `64 KB` gửi `FILE_CHUNK` và kết thúc bằng `FILE_END`. Phía `TCPServer.handle_client()` dùng biến `is_chat_session` để kết nối truyền tệp không kích hoạt nhầm `on_peer_disconnected`, giúp thông báo chính xác khi đối tác đóng phiên chat hoặc gặp sự cố ngắt kết nối; đồng thời chuẩn hóa dấu `\` sang `/` trước `os.path.basename()` nhằm chống `path traversal`, mở tệp nguyên tử bằng mode `"xb"` qua `_open_unique_file()` (`stem (1).ext`), hủy ngay nếu vượt `expected_size`, và tự động xóa tệp dở trong khối `finally` khi đứt kết nối giữa chừng (Hình 4).

```mermaid
sequenceDiagram
    autonumber
    participant A as Peer A (Alice:5001)
    participant B as Peer B (Bob:5002)
    A->>B: UDP Broadcast: HELLO|Alice|5001|online
    B->>A: UDP Broadcast: HELLO|Bob|5002|online
    A->>B: TCP SYN -> SYN-ACK -> ACK & MSG|Alice|12\nHello Bob!
    B-->>A: (Socket chat riêng) MSG|Bob|5\nHi!
    A->>B: TCP Connect mới -> FILE_START|Alice|slides.pdf|150000\n
    loop Mỗi khối 64 KB
        A->>B: FILE_CHUNK|65536\n<raw bytes>
    end
    A->>B: FILE_END|slides.pdf\n (Lưu downloads/slides.pdf)
    A->>B: BYE|Alice\n + TCP FIN
```

*Hình 4. Biểu đồ tuần tự minh họa UDP discovery, chat TCP, truyền tập tin song song và đóng phiên.*

---

## 5. Kiểm thử và Gỡ lỗi Hệ thống

Trong giai đoạn hoàn thiện sau khi tích hợp `app.py`, ban đầu nhóm tiến hành rà soát sơ bộ mã nguồn nhưng phát hiện tới **22 lỗi thực tế** (`PLAN/BUGS.md` [[2]](#ref-2): 4 *High*, 9 *Medium*, 9 *Low*). Nhận thấy mức độ phức tạp cao của hệ thống đa luồng và giao thức tự thiết kế, nhóm quyết định xây dựng bộ đặc tả toàn diện gồm **125 test cases** (`docs/Tester/Test_Cases.md` [[3]](#ref-3): `55` kịch bản bám sát yêu cầu đồ án và `70` kịch bản lỗi biên/fuzzing) kết hợp bộ kiểm thử tự động `tests/auto/` cùng công cụ manual test nhằm truy vết triệt để các lỗi tiềm ẩn. Quá trình chạy kiểm thử bổ sung đã phát hiện thêm **4 lỗi biên mới** (trong đó có `TC-EDG-004..006`, `TC-EDG-024` và lỗi ghost broadcast `TC-BRF-049` lúc kiểm thử thủ công), nâng tổng số lỗi được khoanh vùng và xử lý dứt điểm lên **26 lỗi**.

### 5.1. Các Nhóm Lỗi Trọng yếu và Giải pháp Gỡ lỗi

Các vấn đề cốt lõi được giải quyết theo logic **Triệu chứng → Nguyên nhân gốc → Giải pháp → Kiểm chứng**:

**Xung đột kênh truyền tệp, ngắt kết nối ảo và quản lý thẻ tệp.** Dùng chung socket chat cho `FileSenderThread` dễ làm trộn lẫn byte hoặc nghẽn chat, trong khi đóng socket truyền tệp từng kích hoạt nhầm `on_peer_disconnected` (`TC-BRF-035`), người nhận không thấy thẻ tệp trong khung chat (`BUG-01`), chuyển chat giữa chừng làm thẻ tệp kẹt `"Đang gửi..."` (`BUG-02`), và gửi/nhận hai tệp trùng tên làm cập nhật nhầm tiến độ (`BUG-07`). Nhóm khắc phục bằng cách tách socket TCP riêng trong `FileSenderThread`, thêm cờ `is_chat_session` trong `TCPServer`, truyền `sender_name` kèm UUID `transfer_id` qua `on_file_event`, chèn thẻ tệp vào `chat_history` của người nhận và tra cứu theo `_file_entries_by_id`; kết quả truyền song song tệp `50 MB` cùng `30/30` tin nhắn đạt `SHA-256` 100%.

**Xung đột cổng TCP trên Windows và hiện tượng "peer ma".** Khi mở hai tiến trình trùng cổng `5000` trên Windows (`BUG-04`, `TC-BRF-049`), cờ `SO_REUSEADDR` từng cho phép hai tiến trình cùng bind một cổng TCP; đồng thời `app.py` khởi chạy `UDPBroadcaster` trước `wait_ready()` và mở hộp thoại chặn `QMessageBox.critical` trước khi `shutdown()`, khiến các peer khác thấy "peer ma" online dù app đã lỗi cổng. Nhóm đổi sang cờ `SO_EXCLUSIVEADDRUSE` trên Windows, bổ sung thông báo timeout trong `wait_ready()`, chỉ gọi `udp_broadcaster.start()` sau khi cả TCP lẫn UDP bind thành công, và gọi `shutdown()` trước khi hiện cảnh báo; hai test `test_tc_brf_049_*` và `test_tc_edg_003_*` xác nhận **0 gói `HELLO`** bị phát ra khi đụng cổng.

**Định tuyến card mạng ảo, tranh chấp socket và va chạm định danh.** Trên máy Windows có VMware/Docker/VPN (`BUG-12`), gửi `255.255.255.255` dễ đi nhầm card ảo; đồng thời thiếu khóa cho `UDPBroadcaster._sock` gây lỗi `[WinError 10038]` lúc tắt (`TC-EDG-031`), còn lệch chuẩn hóa `--name` (`|` hoặc khoảng trắng, `BUG-05`) làm app tự thấy chính mình và `ReaperThread` dùng `time.sleep()` tắt chậm (`BUG-16`). Nhóm bổ sung `_detect_subnet_broadcast()` phát kèm broadcast `/24`, thêm `_sock_lock` (và đổi `self.name` thành `display_name`, `BUG-14`), đồng bộ `sanitize_name()` + `_endpoint_to_key`, và dùng `Event.wait()` bọc `try/except` trong `ReaperThread`; bộ `tests/auto/test_udp_cli.py` đạt `12/12` Pass sạch lỗi.

**Phòng vệ bảo mật giao thức và chống treo giao diện.** Kiểm thử mờ phát hiện nguy cơ cấp phát `2 GB` RAM qua `MSG`/`FILE_CHUNK` giả mạo (`BUG-08`), `path traversal` dạng `..\..\evil.exe`, `FILE_END` sai tên, nhận vượt `expected_size` (`TC-EDG-024`), `XSS` qua tên peer trong nhãn `AutoText` (`BUG-10`), hỏng URL chứa `&` (`BUG-09`) và treo UI khi dán hàng trăm KB văn bản (`BUG-13`). Nhóm áp dụng ngưỡng `MAX_MSG_BYTES = 64 KB`, `MAX_CHUNK_BYTES = 1 MB`, chuẩn hóa `replace("\\", "/")` trước `os.path.basename()`, kiểm tra tên ở `FILE_END` và cắt sớm khi dư byte; ở UI ép `Qt.TextFormat.PlainText` (hoặc `html.escape()`), tách URL bằng `_URL_RE.split()` trước khi escape và chặn văn bản `> 10,000` ký tự ngay tại `insertFromMimeData()` lẫn chiều nhận.

**Treo Main Thread khi gửi tin, badge unread ảo và hiệu năng UI.** Trước đây `on_click_send_message()` xóa ô nhập trước khi gửi TCP đồng bộ trên Main Thread (`BUG-03`), gây mất nội dung khi lỗi và đơ UI nếu gặp `half-open TCP`; tách kênh `sig_unread_updated` gây `race condition` hiện badge đỏ trên chat đang mở (`BUG-06`); dựng lại `StyleSheet` ở mỗi khối `64 KB` (`BUG-11`) và resize không debounce (`BUG-21`) làm giật UI. Nhóm đặt `TCP_SEND_TIMEOUT = 5.0s`, đưa thao tác gửi sang `_send_worker` và chỉ xóa ô nhập khi gửi thành công, hợp nhất luồng tin đến qua `sig_chat_message_received`, tách `_sync_colors()` khỏi `update_progress()` và thêm `QTimer` debounce `90 ms` cho sự kiện resize.

### 5.2. Kết quả Kiểm thử Tự động và Thủ công

Bộ kiểm thử tự động trong `tests/auto/` (sử dụng `unittest`, `tests/helpers.py` và `QT_QPA_PLATFORM=offscreen`, lưu vết tiến trình tại `tests/test_reports/Auto_Test_Report.md` [[4]](#ref-4)) được mở rộng qua 4 vòng lặp: từ `37/48` Pass ban đầu lên `48/48`, `52/52` và hiện tại đạt **64/64 Pass** (`100.0%`, `0` Fail/Error trong `27.503s` trên Python `3.12.13`) với lệnh tái lập trong `README.md` [[1]](#ref-1): `.\.venv\Scripts\python.exe -m unittest discover -s tests/auto -v` (Bảng 6).

**Bảng 6.** Tổng hợp kết quả bộ kiểm thử tự động trong `tests/auto/`.

| Tệp kiểm thử | Phạm vi kiểm tra | Tổng | Pass | Fail | Tỷ lệ |
|---|---|---:|---:|---:|---:|
| `test_protocol.py` | Đóng/mở gói UDP & TCP, `coalescing`, `fragmentation`, fuzzing & chống DoS | 13 | 13 | 0 | 100.0% |
| `test_udp_cli.py` | Chu kỳ UDP `3.0s`, self-filter, `ReaperThread` `10.0s`, `away`, CLI & race condition | 12 | 12 | 0 | 100.0% |
| `test_tcp_chat.py` | Thứ tự 50 tin, chat `full-duplex`, mesh 3 peer, đổi cổng & stress `500` tin | 7 | 7 | 0 | 100.0% |
| `test_file_transfer.py` | Truyền `.txt/.png/.zip` & `50 MB` song song chat, `SHA-256`, traversal, xóa tệp dở | 16 | 16 | 0 | 100.0% |
| `test_app_gui.py` | Chống ghost broadcast, giữ nguyên gõ phím, `Slash Commands`, XSS/HTML & video `.mp4` | 10 | 10 | 0 | 100.0% |
| `test_startup_dialog.py` | `StartupDialog`, quét cổng `5000–5020`, retry & chế độ phiên sạch | 6 | 6 | 0 | 100.0% |
| **Tổng cộng** | **Toàn bộ bộ kiểm thử tự động (`tests/auto/`)** | **64** | **64** | **0** | **100.0%** |

Về kiểm thử thủ công, theo `tests/test_reports/test_report_28_11_Hưng.md` [[5]](#ref-5), đối chiếu bộ đặc tả gốc `docs/Tester/Test_Cases.md` [[3]](#ref-3) ghi nhận `49/55` test cases Brief đạt trên môi trường đa tiến trình cục bộ. Ở giai đoạn nghiệm thu cuối, nhóm đã hoàn tất kiểm thử trên `2` máy tính thật qua mạng Wi-Fi (`192.168.1.5` và `192.168.1.17`) cho phép phát hiện thiết bị lẫn nhau (`TC-BRF-010`) cùng bộ bắt gói Wireshark lưu tại `docs/wireshark/lan_chat_capture.pcapng` [[6]](#ref-6). Ngoài ra, công cụ `tests/manual/manual_typing_test.py` giả lập hai peer `Bob` và `Charlie` có `TCPServer` thật (cổng `5092`, `5093`) bơm tin nhắn liên tục đã xác nhận trực tiếp trên GUI thật rằng việc nhận tin từ đối tác hiện tại hoặc peer khác không hề làm gián đoạn hay mất chữ người dùng đang nhập (`TC-BRF-022`, `TC-BRF-023`).

---

## 6. Phân tích Gói tin với Wireshark

### 6.1. Cấu hình Bắt gói và Lưu lượng UDP Broadcast

Wireshark được bắt trực tiếp trên giao diện **Wi-Fi** giữa hai máy trong mạng LAN (`192.168.1.5` và `192.168.1.17`), lưu thành tệp `docs/wireshark/lan_chat_capture.pcapng` [[6]](#ref-6). Với bộ lọc `udp.port == 9999` (Hình 5), mỗi nút mạng phát cặp hai gói tin `HELLO` mỗi `~3.0s` (`41.055s` → `44.073s` → `47.075s` ... `62.108s`) tới `255.255.255.255` và `192.168.1.255` đúng theo cơ chế chống nhầm card ảo ở Mục 5.1. Chi tiết Frame 470 (`64 bytes` trên đường truyền) cho thấy địa chỉ MAC đích `ff:ff:ff:ff:ff:ff`, IPv4 `192.168.1.5` $\rightarrow$ `255.255.255.255`, UDP `54945` $\rightarrow$ `9999` và `22 bytes` payload UTF-8 `HELLO|Hung|5000|online`.

![UDP Broadcast](../docs/wireshark/udp_broadcast.png)

*Hình 5. Ảnh chụp Wireshark lưu lượng UDP Broadcast `HELLO` trên mạng Wi-Fi thật với bộ lọc `udp.port == 9999`.*

### 6.2. Bắt tay Ba bước TCP và Luồng Khung dữ liệu

Với bộ lọc `tcp.port == 5000`, Wireshark ghi nhận đầy đủ quá trình `TCP three-way handshake` giữa máy gửi `192.168.1.5:53854` và máy nhận `192.168.1.17:5000` (Hình 6): Frame 2475 `[SYN]` (`Seq=0`, `Win=65535`, `MSS=1460`, `WS=256`, `SACK_PERM`), Frame 2488 `[SYN, ACK]` (`Seq=0`, `Ack=1`, `MSS=1460`), và Frame 2489 `[ACK]` (`Seq=1`, `Ack=1`, `Win=65280`). Ngay sau khi kết nối được thiết lập, Frame 2490 `[PSH, ACK]` (`Len=27`, Hình 7) truyền tải khung `MSG|Hung|15\nHello bạn nhi` (`12` bytes header + `15` bytes payload UTF-8 tiếng Việt có dấu) và phía nhận xác nhận bằng Frame 2493 `[ACK]` (`Seq=1`, `Ack=28`).

![TCP Three-way Handshake](../docs/wireshark/tcp_handshake.png)

*Hình 6. Ảnh chụp Wireshark quá trình `TCP three-way handshake` (`SYN`, `SYN-ACK`, `ACK`) với bộ lọc `tcp.port == 5000`.*

![TCP Message Framing](../docs/wireshark/tcp_msg.png)

*Hình 7. Ảnh chụp Wireshark khung tin nhắn `MSG|Hung|15\nHello bạn nhi` (`27 bytes` payload) và gói `ACK` xác nhận.*

---

## 7. Kết luận và Hướng Phát triển

### 7.1. Tổng kết Kết quả Đạt được

Đồ án đã hoàn thiện đầy đủ mục tiêu kỹ thuật khi xây dựng thành công ứng dụng P2P LAN Chat & File Sharing bằng Python Native Socket API và PyQt6. Hệ thống kết hợp hiệu quả ưu thế gọn nhẹ của UDP broadcast cho khám phá thiết bị (`3.0s` heartbeat / `10.0s` timeout) với độ tin cậy của TCP và `message framing` cho nhắn tin đa peer và truyền tệp song song, đồng thời giải quyết triệt để các bài toán xung đột cổng, card mạng ảo, `path traversal`, `XSS`, `race condition` và bảo toàn gõ phím với `64/64` test cases tự động đạt chuẩn.

### 7.2. Hạn chế Hiện tại và Hướng Mở rộng

Hệ thống vẫn còn một số giới hạn có thể mở rộng trong tương lai: (1) khi hai peer đặt trùng `--name`, dù `UDPListener` tách khóa `"Name (ip:port)"`, header TCP vẫn chỉ mang `sender_name` gốc nên có thể ghép nhầm khung chat — có thể khắc phục bằng định danh UUID `peer_id`; (2) dữ liệu hiện truyền bản rõ trong mạng LAN tin cậy và chưa có xác nhận đã nhận (`✓`/`✓✓`) hay kiểm `SHA-256` trực tiếp trong `FILE_END`, có thể nâng cấp bằng lớp mã hóa TLS (`ssl.SSLContext`) và trường checksum; (3) giao diện hiện hỗ trợ chat một–một và gửi từng tệp đơn lẻ, sẵn sàng mở rộng sang chat nhóm và tự nén thư mục khi kéo-thả.

---

## Nguồn Tham chiếu Tài liệu Dự án

Kho mã nguồn và toàn bộ tài liệu kỹ thuật được lưu trữ tại: `https://github.com/trlhung/LAN-Chat-and-File-Sharing.git`

- <a id="ref-1"></a>**[1]** `README.md` — Kho mã nguồn (`https://github.com/trlhung/LAN-Chat-and-File-Sharing.git`) và hướng dẫn cài đặt, khởi chạy CLI/GUI, kiểm thử tự động và đóng gói Windows.
- <a id="ref-2"></a>**[2]** `PLAN/BUGS.md` — Sổ theo dõi 22 lỗi thực tế (`4 High`, `9 Medium`, `9 Low`), phân tích nguyên nhân gốc và phương án xử lý.
- <a id="ref-3"></a>**[3]** `docs/Tester/Test_Cases.md` — Bộ đặc tả 125 kịch bản kiểm thử (`55` test cases Brief và `70` kịch bản Edge/Fuzzing).
- <a id="ref-4"></a>**[4]** `tests/test_reports/Auto_Test_Report.md` — Báo cáo chi tiết tiến trình kiểm thử tự động trên `tests/auto/`.
- <a id="ref-5"></a>**[5]** `tests/test_reports/test_report_28_11_Hưng.md` — Báo cáo kiểm thử thủ công tổng hợp đối chiếu bộ yêu cầu Brief và công cụ `tests/manual/manual_typing_test.py`.
- <a id="ref-6"></a>**[6]** `docs/wireshark/lan_chat_capture.pcapng` — Tệp bắt gói tin Wireshark trên mạng Wi-Fi giữa hai máy thật (`192.168.1.5` ↔ `192.168.1.17`) cùng các ảnh chụp phân tích `docs/wireshark/udp_broadcast.png`, `docs/wireshark/tcp_handshake.png`, `docs/wireshark/tcp_msg.png`.
