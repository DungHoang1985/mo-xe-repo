# Lưới lọc PR do tác tử AI viết, trước khi xếp hàng người soát

**Một lệnh đọc git và CI của PR, bắt sáu nhóm lỗi rõ ràng để người soát khỏi mất lượt vì chúng.** Đây là lưới lọc, không phải cổng an toàn. Đạt không có nghĩa là PR đúng, và người soát vẫn soát đủ. Bản chạy được nằm ở [`scripts/kiem_pr.py`](../scripts/kiem_pr.py).

## 1. Nguồn

Không đọc kho ngoài và không lấy mã ngoài. Đầu vào là lỗi đã gặp trong các PR của chính nhóm dự án này.

| Kho và liên kết | Commit đầy đủ đã đọc | Giấy phép và liên kết | Chỉ học ý tưởng hay được dùng mã? Điều kiện nào? |
|---|---|---|---|
| [mo-xe-repo, PR #7](https://github.com/DungHoang1985/mo-xe-repo/pull/7) | `126b4e8921f69bb0914ea1acee345c1a34a1294f` | Kho của chủ dự án, chưa có LICENSE | Dùng lại `scripts/quet_rieng_tu.py` trong cùng kho |

## 2. Kỹ thuật lấy về

### Chỉ kiểm điều nói được trong một câu

PR #7 mất nhiều vòng soát vì cố đoán cú pháp của nhiều ngôn ngữ và của shell. Lưới này không đoán: Python được đọc bằng `ast`, TypeScript chỉ đếm dòng nên chỉ được nhắc. Phép nào cần hơn một câu để giải thích thì bỏ.

### Ba kết quả tách bạch

`CHẶN` là chắc chắn sai. `NHẮC` là đáng xem. `KHÔNG KIỂM ĐƯỢC` là thiếu dữ liệu, có mã thoát riêng và không được coi là đạt.

## 3. Nơi áp dụng và lợi ích

Chạy trong worktree của tác giả, sau khi CI xong và trước khi gọi người soát. Chưa có số đo về lượt soát tiết kiệm được. Sau 30 ngày, đếm số PR bị chặn đúng, bị chặn oan, và số lượt soát phải trả lại vì sáu nhóm lỗi này.

## 4. Thiết kế chi tiết

```text
python -I scripts/kiem_pr.py [kho] --sha-bao-cao <sha> --pr <số> [--goc origin/main] [--dau HEAD]
0  không có gì bị chặn
1  có mục CHẶN
2  có phần không kiểm được
```

| Phép | Kiểm gì | Mức |
|---|---|---|
| 1 | SHA trong báo cáo là đầu nhánh, và CI ở đúng SHA đó có lượt thành công, không còn lượt nào đỏ hay đang chờ | CHẶN. Lượt đỏ cũ đã có lượt sau thì NHẮC. Kho riêng tư có CI chưa xanh cũng chỉ NHẮC, vì Actions có thể không chạy được |
| 2 | Tổng số hàm `test*` trong các tệp Python bị đổi không giảm | CHẶN. Mất tên mà tổng không giảm, hoặc số dòng mở test TS/JS giảm, thì NHẮC |
| 3 | Không thêm chỗ bỏ qua test | NHẮC, vì máy không chắc chỗ đó có thật sự bỏ test hay không |
| 4 | Không tệp nào trong worktree mang dấu `assume-unchanged` hoặc `skip-worktree` | CHẶN. `skip-worktree` khi đang bật sparse checkout thì NHẮC |
| 5 | Có đổi `.gitignore` hoặc workflow CI | NHẮC |
| 6 | Không đưa vào `.pyc`, `__pycache__`, `node_modules`, `.DS_Store`, `Thumbs.db` | CHẶN. Tệp đó đã gỡ nhưng còn trong lịch sử nhánh, tệp nhị phân, email hay đường dẫn máy ở dòng mới thì NHẮC |

So sánh từ tổ tiên chung của gốc và đầu nhánh, nên cần `git fetch` trước. Chạy từ thư mục con cho kết quả như chạy ở gốc kho. Tệp đổi tên được tính là xóa rồi thêm, nhờ vậy dời test sang tệp khác không bị coi là mất. Script không ghi gì, không in nội dung dòng có email hay đường dẫn máy, và chỉ gọi mạng qua `gh` khi có `--pr`.

### Máy không bắt được gì

- **Test bị làm yếu.** Bỏ `assert`, nới sai số hoặc sửa giá trị mong đợi vẫn đạt.
- **Bỏ test bằng cách khác**: đổi cấu hình bộ chạy, đặt biệt danh cho `skip`, hoặc xóa tham số của test có nhiều bộ dữ liệu.
- **Workflow bị nới.** Script chỉ báo là có đổi, người soát phải đọc.
- **Dấu ẩn trên máy khác.** Phép 4 chỉ thấy worktree đang chạy, không thấy worktree của tác giả nếu chạy ở nơi khác.
- **PR rất lớn.** Chưa đo. Script đọc trọn mọi tệp bị đổi vào bộ nhớ.
- **Khóa truy cập.** Không quét, vì mẫu hiện có báo nhầm nhiều trên mã nguồn.

## 5. Kế hoạch thực hiện

| Bước | Người thực hiện | Kết quả cần đạt | Giờ công |
|---|---|---|---|
| Chạy tay trên các PR mới, ghi lại chặn đúng và chặn oan | Codex medium | Số liệu 30 ngày | 0,1 mỗi PR |
| Đưa vào bước xếp hàng người soát | Codex medium | PR bị CHẶN thì trả về tác giả | 1 |

- **Phép thử.** Mỗi phép có ca đúng và ca cố ý sai trên kho git tạm, chạy trong CI trên Ubuntu và Windows.
- **Đo chặn oan.** Trên 15 PR đã gộp gần nhất của ba kho: 0 PR bị chặn. Đây là các PR đã qua người soát, nên số này đo chặn oan, không đo khả năng bắt lỗi. Phép 4 không đo được cho PR cũ, vì dấu ẩn không nằm trong commit.
- **Ca thật bị chặn.** Commit `944da85` của PR #7 từng đưa nhầm một tệp `.pyc`. Chạy trên commit đó thì phép 6 chặn.
- **Cách lùi.** Bỏ lệnh gọi. Script không ghi gì nên không cần dọn.

## 6. Rủi ro và điều cần chủ dự án quyết

- **Tin quá mức.** Kết quả sạch dễ bị hiểu là đã soát. Dòng cuối của script luôn nhắc người soát vẫn phải soát đủ.
- **Gỡ test có lý do sẽ bị chặn.** Bản đầu không có cách miễn trừ. Người xếp hàng đọc lý do rồi tự quyết. Nếu gặp thường xuyên, hạ phép 2 xuống NHẮC.
