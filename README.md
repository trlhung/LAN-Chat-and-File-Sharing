# P2P LAN Chat & File Sharing

Ứng dụng trò chuyện và chia sẻ tập tin ngang hàng (P2P) qua mạng LAN.
Phát triển bằng **Python Native Socket API** và giao diện **PyQt6**.

## Cài đặt
```bash
pip install -r requirements.txt
```

## Chạy demo trên 1 máy
```bash
python app.py --name Alice --port 5001
python app.py --name Bob --port 5002
```

## Chạy trên 2 máy qua LAN / Wi-Fi
- Cùng kết nối 1 mạng Wi-Fi hoặc Mobile Hotspot.
- Mở Windows Firewall cho Python.
- Máy 1: `python app.py --name Alice --port 5000`
- Máy 2: `python app.py --name Bob --port 5000`

## Wireshark
- UDP: `udp.port == 9999`
- TCP: `tcp.port == 5000`
