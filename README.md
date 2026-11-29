# P2P LAN Chat & File Sharing

Ứng dụng trò chuyện và chia sẻ tập tin ngang hàng (P2P) qua mạng LAN.
Phát triển bằng **Python Native Socket API** và giao diện **PyQt6**.

## Cài đặt
```bash
pip install -r requirements.txt
```

## Khởi chạy giao diện hộp thoại (khuyên dùng)
```bash
python app.py
```
- Mở hộp thoại khởi chạy để nhập/chọn nhanh **Username**, tự động gợi ý **TCP Port** trống từ `5000`, xem danh sách các port đang bận trong dải `5000–5020` và tùy chọn **Không lưu lịch sử phiên này** (chế độ demo sạch).
- Có thể mở đồng thời nhiều cửa sổ trên cùng 1 máy tính (mỗi cửa sổ tự nhảy sang cổng trống tiếp theo).

## Đóng gói file `.exe` & Tạo Shortcut chạy nhiều instance (Windows)
```powershell
# Chỉ đóng gói ra dist/LANChat/LANChat.exe
.\build_exe.ps1

# Đóng gói kèm tạo Shortcut "LAN Chat" ngoài Desktop
.\build_exe.ps1 -CreateShortcut
```
- File thực thi nằm tại `dist\LANChat\LANChat.exe` (chế độ `--onedir --windowed` không hiện cửa sổ terminal, nhấp đúp nhiều lần vào Shortcut để mở nhiều instance song song).
- Tệp nhận về được lưu tại `dist\LANChat\downloads\` (tự động chuyển sang `~\Downloads\LANChat` nếu thư mục cài đặt không có quyền ghi).

## Khởi chạy thẳng qua dòng lệnh (CLI)
Truyền đủ `--name` và `--port` để bỏ qua hộp thoại khởi chạy:
```bash
python app.py --name Alice --port 5001
python app.py --name Bob --port 5002
```
*(Thêm `--no-history` nếu muốn chạy phiên sạch không đọc/ghi lịch sử chat).*

## Chạy trên 2 máy qua LAN / Wi-Fi
- Cùng kết nối 1 mạng Wi-Fi hoặc Mobile Hotspot.
- Mở Windows Firewall cho Python / `LANChat.exe`.
- Khởi chạy ứng dụng trên từng máy (cả 2 máy đều có thể dùng cổng mặc định `5000`).

## Wireshark
- UDP: `udp.port == 9999`
- TCP: `tcp.port == 5000`
