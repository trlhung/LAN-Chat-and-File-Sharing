# Quy tắc Biên soạn & Định dạng Project Report

Tài liệu này quy định bộ quy tắc thống nhất cho toàn bộ quá trình soạn thảo, chỉnh sửa và hoàn thiện **Project Report** của đồ án **P2P LAN Chat & File Sharing**, bám sát yêu cầu của [LAN_Chat_Socket_Project.docx.pdf](../LAN_Chat_Socket_Project.docx.pdf).

---

## 1. Thư mục làm việc, Nguồn chỉnh sửa & Lộ trình định dạng

- **Thư mục riêng:** Toàn bộ tài nguyên phục vụ báo cáo được lưu tập trung trong `report/`:
  - `report/RULES.md`: Bộ quy tắc chuẩn (tài liệu này).
  - `report/project_report.md`: Bản thảo gốc duy nhất (Single Source of Truth).
  - `report/assets/`: Hình ảnh, sơ đồ (Mermaid render hoặc ảnh chụp giao diện) dùng trong báo cáo.
  - `report/latex/`: Mã nguồn LaTeX (`.tex`) và tệp PDF xuất bản cho bản nộp cuối.
- **Quy trình 2 giai đoạn:**
  - **Giai đoạn 1 (Soạn thảo & Biên tập):** Mọi nội dung được viết và chỉnh sửa trực tiếp trên `report/project_report.md` để dễ theo dõi thay đổi (diff) và rà soát.
  - **Giai đoạn 2 (Xuất bản Final):** Khi nội dung và độ dài đã chốt, chuyển đổi `report/project_report.md` sang **LaTeX** trong `report/latex/` để biên dịch PDF nộp bài.
- **Tính tương thích LaTeX ngay từ Markdown:** Sử dụng đánh số mục rõ ràng, nhãn hình/bảng nhất quán và cú pháp chú thích chuẩn Markdown (`[^1]`) để ánh xạ trực tiếp sang `\footnote{...}` khi chuyển sang LaTeX.

---

## 2. Ngôn ngữ, Thuật ngữ & Chú thích (Footnotes)

- **Ngôn ngữ chính:** Tiếng Việt.
- **Bảo toàn thuật ngữ & định danh kỹ thuật:** Giữ nguyên **100%** thuật ngữ tiếng Anh chuyên ngành (`socket`, `UDP broadcast`, `three-way handshake`, `message framing`, `partial read`, `sticky packet`, `thread-safe`, `Lock`, `offscreen`, `full-duplex`, `half-open TCP`, v.v.) và mọi định danh mã nguồn (tên file, class, hàm, hằng số, định dạng bản tin). Tuyệt đối không dịch cưỡng ép các thuật ngữ này sang tiếng Việt.
- **Định dạng định danh mã nguồn:** Đặt trong backtick, ví dụ: `` `TCPServer` ``, `` `network/protocol.py` ``, `` `pack_msg()` ``, `` `MSG|<sender>|<length>` ``.
- **Chú thích (Footnotes):** Không tự ý chèn các chú thích giải thích dài dòng vào bản thảo. Sau khi rà soát bản thảo, nhóm/người dùng sẽ chỉ định cụ thể những thuật ngữ hoặc vị trí cần đặt footnote.

---

## 3. Văn phong & Cấu trúc Chuẩn Báo cáo Khoa học

- **Văn phong học thuật:** Trình bày khách quan, chính xác, súc tích, tập trung vào lập luận thiết kế, cơ chế hoạt động và bằng chứng thực nghiệm. Tránh văn phong kể lể hoặc liệt kê rời rạc.
- **Ưu tiên văn bản đồng cấp:** Các nội dung mô tả kiến trúc, cơ chế hoạt động, luồng xử lý và phân tích vấn đề phải được viết thành các **đoạn văn xuôi hoàn chỉnh, mạch lạc**.
- **Hạn chế tối đa bullet points:** Không lạm dụng gạch đầu dòng trong thân bài; chỉ sử dụng bảng biểu hoặc liệt kê tối giản khi trình bày dữ liệu có cấu trúc đối chiếu (như bảng phân công luồng, bảng định dạng frame giao thức, bảng tổng hợp kết quả kiểm thử).
- **Hạn chế phân cấp quá nhỏ:** Giữ cấu trúc đề mục gọn gàng, tối đa **2–3 cấp** (`1.` → `1.1.`, chỉ sử dụng `1.1.1.` khi thực sự cần tách biệt về mặt kỹ thuật). Tránh chia một ý nhỏ thành nhiều tiểu mục vụn.

---

## 4. Phạm vi Nội dung, Trang bìa & Quy tắc Khớp Mã nguồn

- **Bản thảo đầu tiên (v1 — Full Coverage):** Ghi nhận **đầy đủ toàn bộ** các hạng mục kỹ thuật, tính năng, lỗi đã xử lý và kết quả kiểm thử mà dự án đã thực hiện. Ở bản v1, nội dung được phép vượt quá khung 5–10 trang của đề bài; ở các vòng tinh giản sau sẽ cô đọng lại để bản final LaTeX nằm gọn trong **5–10 trang** (không tính trang bìa/mục lục).
- **Trang bìa:** Chừa sẵn khung đặt **logo trường/khoa** và bảng/khung thông tin sinh viên cho **2 thành viên nhóm** (cùng tên học phần, tên đề tài, giảng viên hướng dẫn và thời gian thực hiện).
- **Nguyên tắc Ground-Truth (Khớp 100% mã nguồn):**
  - Mọi thông số kỹ thuật (`UDP port 9999`, `TCP port 5000`, `3s` heartbeat, `10s` timeout, `CHUNK_SIZE = 64 KB`, `MAX_MSG_BYTES = 64 KB`, `MAX_CHUNK_BYTES = 1 MB`), kiến trúc **PyQt6 GUI + Slash Commands**, mô hình đa luồng, giao thức framing và kết quả kiểm thử (`64/64` test cases trong `tests/auto/`) phải đối chiếu trực tiếp từ mã nguồn thực tế trong workspace.
  - Không suy diễn hoặc chép nhầm chi tiết từ đề mẫu nếu mã nguồn triển khai khác (ví dụ: không mô tả UI console `msvcrt` / `prompt_toolkit`).
- **Quy tắc trích dẫn mã nguồn:** Không dán nguyên tệp hoặc hàm dài vào báo cáo; chỉ trích những đoạn mã then chốt ngắn gọn (**≤ 10–15 dòng**) khi cần minh họa trực tiếp cho một cơ chế quan trọng.

---

## 5. Sơ đồ, Bảng biểu, Placeholder & Phối hợp Phần Wireshark

- **Quy ước đánh số:**
  - Hình ảnh và sơ đồ đánh số liên tục `Hình 1`, `Hình 2`, ... với chú thích đặt **bên dưới** hình.
  - Bảng biểu đánh số liên tục `Bảng 1`, `Bảng 2`, ... với chú thích đặt **bên trên** bảng.
- **Sơ đồ minh họa:** Ở bản Markdown, sử dụng **Mermaid** cho sơ đồ kiến trúc, luồng dữ liệu hoặc sequence diagram; trước khi chuyển sang LaTeX sẽ xuất thành ảnh chất lượng cao lưu tại `report/assets/`.
- **Cấu trúc phân tích mục Vấn đề thực tế & Giải pháp (Problems Faced & Solutions):** Trình bày mạch lạc theo logic **Triệu chứng → Nguyên nhân gốc → Giải pháp (gắn với module/hàm cụ thể) → Kiểm chứng thực tế** dưới dạng đoạn văn học thuật (có thể kèm bảng tổng hợp).
- **Phần Wireshark (do Hùng phụ trách):** Chừa sẵn một mục hoàn chỉnh trong báo cáo gồm phần dẫn nhập/giải thích kỹ thuật (bộ lọc `udp.port == 9999`, `tcp.port == 5000`, các trường cần quan sát ở UDP broadcast và TCP three-way handshake) cùng khung placeholder ảnh trỏ tới `docs/wireshark/`.
- **Đánh dấu vị trí chờ bổ sung:** Mọi nội dung chưa điền hoặc chờ tài nguyên ngoài (logo, thông tin 2 thành viên, ảnh chụp giao diện, ảnh Wireshark) bắt buộc gắn thẻ thống nhất `<!-- TODO: mô tả ngắn -->` để dễ dàng tìm kiếm và rà soát sạch trước khi xuất bản LaTeX.
- **Quy trình chỉnh sửa:** Các vòng hiệu đính chỉ chỉnh sửa đúng phần/mục được yêu cầu, giữ nguyên cấu trúc và thứ tự đánh số của các phần còn lại để dễ kiểm soát trên Git.
