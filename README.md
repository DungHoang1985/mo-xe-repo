# mo-xe-repo

Mỗi đợt đọc mã nguồn mở tạo ra một bản thiết kế để đội phụ trách có thể áp dụng kỹ thuật vào dự án đích. Kho này lưu thiết kế và vài công cụ kiểm dùng chung, còn mã triển khai nằm ở dự án đích.

## Viết một bản thiết kế

Sao chép [mẫu trống](thiet-ke/_mau.md) thành `thiet-ke/<yyyy-mm-dd>-<chu-de>.md` và điền sáu mục.

1. **Nguồn** gồm liên kết kho, commit đã đọc, giấy phép và phạm vi được phép dùng lại.
2. **Kỹ thuật** mô tả từng ý kèm bằng chứng `tệp:dòng`.
3. **Nơi áp dụng** nêu thành phần đích, vấn đề và lợi ích đo được.
4. **Thiết kế chi tiết** chỉ rõ luồng dữ liệu, tệp thay đổi và giao diện.
5. **Kế hoạch thực hiện** phân công, ước lượng, nêu phép thử, ca cố ý sai và cách lùi.
6. **Rủi ro và quyết định** nêu phương án, đánh đổi và việc cần chủ dự án chốt.

## Từ đọc mã đến áp dụng

Codex đọc mã nguồn mà không cài hay chạy mã ngoài, rồi viết thiết kế. Duet kiểm mù nghiêm từng bản. Tác giả sửa hết điểm NẶNG và VỪA trước khi xin duyệt lại. Sau khi duyệt, Thủy Còi giao đội phụ trách dự án đích triển khai.

Kho công khai chỉ dùng tên thành phần chung như “plugin theo dõi phiên” hoặc “MCP AutoCAD”. Giữ đường dẫn máy, email, khóa truy cập và dữ liệu riêng ngoài kho. Trước khi đẩy, chạy `python scripts/quet_rieng_tu.py` từ gốc kho và tự rà nội dung riêng mà máy khó nhận biết.

## Công cụ kiểm

| Công cụ | Việc | Thiết kế |
|---|---|---|
| `scripts/quet_rieng_tu.py` | Tìm email, đường dẫn máy, khóa truy cập trong Markdown | |
| `scripts/kiem_giay_phep.py` | Chặn mã nhúng có giấy phép lạ, thiếu hoặc loại trừ AI | [Cổng giấy phép](thiet-ke/2026-12-22-cong-giay-phep.md) |
| `scripts/kiem_skill.py` | So thư mục skill với bản kê đã duyệt, tìm ký tự ẩn, liên kết hỏng và khai báo bị bỏ qua im lặng; đo độ dài mô tả | [Toàn vẹn skill](thiet-ke/2026-12-22-toan-ven-skill.md) |
| `scripts/kiem_pr.py` | Lọc lỗi rõ ràng của một PR trước khi xếp hàng người soát | [Lưới lọc PR](thiet-ke/2026-12-22-luoi-loc-pr.md) |

Chỉ dùng thư viện chuẩn, cần Python 3.11 trở lên. Các tệp `scripts/thu_*.py` là phép thử, CI chạy trên mỗi PR.
