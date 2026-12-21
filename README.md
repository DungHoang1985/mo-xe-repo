# mo-xe-repo

Mỗi đợt đọc mã nguồn mở tạo ra một bản thiết kế để đội phụ trách có thể áp dụng kỹ thuật vào dự án đích. Kho này chỉ lưu thiết kế, còn mã triển khai nằm ở dự án đích.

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
