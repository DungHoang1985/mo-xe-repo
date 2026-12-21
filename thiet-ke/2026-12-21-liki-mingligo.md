# Tách lập bàn, chọn ngày và diễn giải cho web Kỳ Môn và Nhật trạch

**Đề nghị giữ hai bộ tính hiện có và thử lớp trả lời dùng chung trên dữ kiện đã tính.** Một người hỏi ngày khai trương có thể xem danh sách ngày, chọn một giờ rồi mở bàn Kỳ Môn của giờ ấy. Nếu lời luận bất lợi, màn hình vẫn giữ thứ hạng gốc và chỉ ra nguyên nhân hai kết quả khác nhau. Không cộng điểm giữa hai phép.

## 1. Nguồn

Đọc tĩnh ngày 21/12/2026. Không cài, chạy mã ngoài hay gọi dịch vụ lập bàn. Các liên kết dưới đây cố định phiên bản. Chỉ học cách tổ chức và thiết kế phép thử. Nếu dùng lại mã MIT phải giữ thông báo bản quyền và giấy phép trong bản sao hoặc phần đáng kể.

| Kho và liên kết | Commit đầy đủ đã đọc | Giấy phép | Phạm vi |
|---|---|---|---|
| [ml8s/mingligo](https://github.com/ml8s/mingligo/tree/db5bb47e0daf93991084e94b33ba3919187ebd89) | `db5bb47e0daf93991084e94b33ba3919187ebd89` | [MIT](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/LICENSE) | Học thuật toán. Tách riêng dữ liệu và mẫu kiểm. |
| [ml8s/liki-mcp](https://github.com/ml8s/liki-mcp/tree/d235dc49c5c3d728caa21dc1774882310e336697) | `d235dc49c5c3d728caa21dc1774882310e336697` | [MIT](https://github.com/ml8s/liki-mcp/blob/d235dc49c5c3d728caa21dc1774882310e336697/LICENSE) | Học giao diện công cụ. Không nhập bảng lời đoán. |
| [ml8s/liki](https://github.com/ml8s/liki/tree/f8e233b22a53a29d98a07abd27f203456ce99358) | `f8e233b22a53a29d98a07abd27f203456ce99358` | [MIT](https://github.com/ml8s/liki/blob/f8e233b22a53a29d98a07abd27f203456ce99358/LICENSE) | Học cách phân luồng và viết thẻ tiếng Việt độc lập. |

MingliGo nêu rõ ngoại lệ cho dữ liệu nhúng và mẫu dẫn xuất ở [README.md:242–247](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/README.md#L242-L247). Ví dụ [pkg/city/ATTRIBUTION.txt:4–19](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/pkg/city/ATTRIBUTION.txt#L4-L19) và [các dòng 1833–1851](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/pkg/city/ATTRIBUTION.txt#L1833-L1851) có điều khoản DataV, GeoNames CC BY 4.0 và các giấy phép ghi công khác. Không lấy cơ sở địa danh. Chưa đánh giá quyền tái bản từng văn bản cổ, chú giải hay dữ liệu mà các kho này dẫn lại.

### Mẫu kiểm chéo

Đếm trực tiếp các mảng JSON trong `pkg/qimen/testdata/`, đối chiếu [docs/VALIDATION.md:162–190](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/docs/VALIDATION.md#L162-L190). Bốn dòng đầu dẫn tới giấy phép hoặc README của nguồn. Ba dòng cuối dẫn tới hồ sơ xuất xứ trong MingliGo. Việc loại trừ là lựa chọn của dự án đối với cả kết quả chạy cố định. Đây là số bản ghi, có thể trùng thời điểm giữa các tệp.

| Nguồn | Tệp và số bản ghi | Dùng được đến đâu |
|---|---|---|
| [atopx/qimen](https://github.com/atopx/qimen/blob/8eb06d007d4a5fcc5352d9054f81469e5f023f45/LICENSE) | [pkg/qimen/testdata/external_rotating_golden.json:1–12](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/pkg/qimen/testdata/external_rotating_golden.json#L1-L12) 11 bàn, thêm 12 trong `method_matrix_golden.json` và 16 cục, 6 trạng thái, 2 biên ngày trong `zhirun_golden.json` | MIT. Thử 11 bàn Chuyển Bàn có điều kiện. Nhật gia Phi Bàn Trí Nhuận còn thiếu đối chứng độc lập cho [phần lõi âm độn `day-feipan-zhirun-yin-core`](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/pkg/qimen/testdata/method_matrix_golden.json#L883-L893). Mẫu dương độn ở trạng thái lặp đã được kiểm độc lập trên các dữ kiện lõi chung. |
| [potuo/feipan-qimen](https://github.com/potuo/feipan-qimen/blob/e4fe69d45b91ff18b7de04ea3555a9ff9f69eafa/LICENSE) | [pkg/qimen/testdata/mingfa_golden.json:1–12](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/pkg/qimen/testdata/mingfa_golden.json#L1-L12) 1 bàn và 4 mốc phụ | MIT, mã băm giấy phép khớp. So từng trường Minh Pháp, chưa đủ làm chuẩn cả hệ. |
| [deminzhang/qimen-go](https://github.com/deminzhang/qimen-go/blob/4d3f58fa0f401b5b3a337f119138e99e90685dda/LICENSE) | [pkg/qimen/testdata/maoshan_golden.json:1–12](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/pkg/qimen/testdata/maoshan_golden.json#L1-L12) 7 cục | MIT, mã băm giấy phép khớp. Để riêng đến khi hỗ trợ Mao Sơn. |
| [kentang2017/kinqimen](https://github.com/kentang2017/kinqimen/blob/e6680ac4ca0b0da5ce3fe637e05f9fc32066ec5a/README.md) | [pkg/qimen/testdata/jinhan_golden.json:1–12](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/pkg/qimen/testdata/jinhan_golden.json#L1-L12) 9 bàn ngày | README ghi MIT, hồ sơ nguồn ghi thiếu LICENSE riêng. Hoãn nhập và phát hành lại. |
| [Dịch vụ web độc quyền](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/docs/VALIDATION.md#L176) | `quarter_golden.json`, 5 mẫu | **Loại trừ, không nhập** toàn tệp. Dữ kiện từ phần mềm web độc quyền. |
| [Horosa](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/docs/VALIDATION.md#L177) | `twelve_minute_quarter_golden.json`, 8 mẫu | **Loại trừ, không nhập** toàn tệp. Nguồn Horosa theo AGPL-3.0. |
| [Brhiza/mingyu](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/pkg/qimen/testdata/method_matrix_golden.json#L858-L862) | `method_matrix_golden.json`, nguồn `mingyu` trong `cross_sources` | **Loại trừ, không nhập** mọi trường có nguồn này, kể cả trường có nhiều nguồn. Giấy phép AGPL-3.0-only. |

Cần lưu cả thông báo của nguồn gốc và bên chuyển đổi nếu sao chép. Chưa đối chiếu hết mã băm tệp sinh mẫu. Riêng 11 bàn có nhãn gốc Trí Nhuận được bên chuyển đổi kiểm lại như Tháo Bổ ([pkg/qimen/external_anchor_test.go:52–78](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/pkg/qimen/external_anchor_test.go#L52-L78)). Chúng hữu ích để tìm khác biệt, không chứng minh hai phép tương đương. Tệp ma trận còn liệt kê deminzhang và Brhiza/mingyu trong `cross_sources`. Không gán mọi trường cho atopx.

## 2. Kỹ thuật lấy về

### Ba lớp và giới hạn kiểm chứng

1. **Bộ tính** MingliGo nhận thời điểm và phương pháp, lập bàn rồi tính ứng kỳ theo đối tượng cần xét ([pkg/qimen/shipan.go:82–108](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/pkg/qimen/shipan.go#L82-L108)).
2. **Công cụ** Counsel trong liki-mcp gọi bộ tính qua HTTP theo địa chỉ cấu hình ([counsel/mingligo_client.py:57–80](https://github.com/ml8s/liki-mcp/blob/d235dc49c5c3d728caa21dc1774882310e336697/counsel/mingligo_client.py#L57-L80)). Có cả cách chạy với API cục bộ ([README.md:58–84](https://github.com/ml8s/liki-mcp/blob/d235dc49c5c3d728caa21dc1774882310e336697/README.md#L58-L84)). Chính lớp này cũng có quy tắc phán đoán đọc từ JSON ([counsel/divination/tools/qimen_judgment.py:1–26](https://github.com/ml8s/liki-mcp/blob/d235dc49c5c3d728caa21dc1774882310e336697/counsel/divination/tools/qimen_judgment.py#L1-L26)). Có thể kiểm mã công khai, chưa biết máy chủ thực tế dùng bản nào.
3. **Hướng dẫn trợ lý** liki mặc định nối máy chủ có sẵn ([README.md:51](https://github.com/ml8s/liki/blob/f8e233b22a53a29d98a07abd27f203456ce99358/README.md#L51)). Bảy miền nghiệp vụ đi qua bốn cửa chính trong [skills/liki/SKILL.md:35–49](https://github.com/ml8s/liki/blob/f8e233b22a53a29d98a07abd27f203456ce99358/skills/liki/SKILL.md#L35-L49). Trong 11 tệp `divination-qimen-*.md` có thẻ chia khắc. 刻家 ở đây là khắc 10 hoặc 12 phút, không phải quý ba tháng ([pkg/qimen/data/catalog.json:40–50](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/pkg/qimen/data/catalog.json#L40-L50)).

Đọc CSV theo tiêu đề, đếm nhóm bằng cặp mã lời và mã nhóm. Trong [bảng bản mệnh](https://github.com/ml8s/liki-mcp/tree/d235dc49c5c3d728caa21dc1774882310e336697/counsel/natal/tools/assertions) có **835** mã, **899** nhóm, **1.364** dòng điều kiện, 619 tên trường factor phân biệt. [Bảng Kỳ Môn](https://github.com/ml8s/liki-mcp/tree/d235dc49c5c3d728caa21dc1774882310e336697/counsel/divination/tools/assertions) riêng có 57 mã, 58 nhóm, 120 dòng điều kiện, 5 dòng quy tắc. Các con số này không đo độ đúng lời luận.

### Từ câu hỏi đến lời đáp

[skills/liki/references/divination-ENTRY.md:7–24](https://github.com/ml8s/liki/blob/f8e233b22a53a29d98a07abd27f203456ce99358/skills/liki/references/divination-ENTRY.md#L7-L24) chốt việc và phép trước. Chọn ngày vào Hoàng lịch, chiến lược vào Kỳ Môn, thành bại vào Lục Hào. Câu hỏi tiếp cùng sự việc dùng lại kết quả và sự kiện. Chuyên chiếm chỉ hiện ứng viên công cụ tìm thấy, giữ các khả năng ngang nhau và không suy phương cho trung cung. Đây là chỉ dẫn cho trợ lý, cần bổ sung kiểm soát ở máy chủ nếu muốn đảm bảo không lập lại.

[skills/liki/SKILL.md:53–66](https://github.com/ml8s/liki/blob/f8e233b22a53a29d98a07abd27f203456ce99358/skills/liki/SKILL.md#L53-L66) yêu cầu hỏi tham số thiếu, nêu kết luận hoặc thiếu chứng cứ ngay câu đầu, dẫn dữ kiện và mã, đặt xung đột cạnh nhau, ưu tiên yếu tố quyết định và cần ít nhất ba yếu tố cùng chiều để tổng hợp. Ngưỡng này là quy ước diễn đạt của liki. Không tự thêm vào cách luận của sách.

[skills/liki/references/natal-app-calibration.md:9–16](https://github.com/ml8s/liki/blob/f8e233b22a53a29d98a07abd27f203456ce99358/skills/liki/references/natal-app-calibration.md#L9-L16) chuẩn hóa giờ sinh nghi vấn theo nơi, lịch sử múi giờ và sự kiện, phân xem Bát Tự hay Tử Vi bị ảnh hưởng, giữ các ứng viên bất đồng và chờ xác nhận. Với web chọn ngày chỉ mượn cách so giờ khả dĩ. Không suy giờ sinh từ kết quả mong muốn.

### Lịch và định cục

- [pkg/tianwen/tianwen.go:189–212](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/pkg/tianwen/tianwen.go#L189-L212) tìm thời điểm Mặt Trời đạt kinh độ đích. [pkg/qimen/jushu.go:105–119](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/pkg/qimen/jushu.go#L105-L119) lấy mốc mới nhất không muộn hơn thời điểm thật, kể cả Đông chí năm trước. Đúng lúc giao tiết thuộc tiết mới.
- Đường vào nhận giờ chuẩn và kinh độ tạo thêm giờ biểu kiến ([pkg/qimen/explicit.go:9–17](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/pkg/qimen/explicit.go#L9-L17)). Hiệu chỉnh phút bằng 4 × (kinh độ − 15 × độ lệch múi giờ tính bằng giờ) cộng phương trình thời gian, có chuyển ngày ([pkg/tianwen/apparent_solar_time.go:62–80](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/pkg/tianwen/apparent_solar_time.go#L62-L80)). [pkg/qimen/api.go:327–337](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/pkg/qimen/api.go#L327-L337) dùng giờ biểu kiến xét mốc 23 giờ đổi trụ ngày, giữ thời điểm gốc để xét tiết. Riêng bộ đếm ngày Trí Nhuận dùng 23 giờ trên đồng hồ truyền cho nó ([pkg/qimen/jushu.go:227–234](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/pkg/qimen/jushu.go#L227-L234)). Cần ghi cả hai đồng hồ.
- Đếm được 192 ca trong `pkg/bazi/testdata/multi_oracle_golden.json`, 24 tiết × hai phía × bốn năm 2024–2027. Ba nguồn so tứ trụ là lunar-python, sxtwl và bazi-calculator ([docs/VALIDATION.md:101–116](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/docs/VALIDATION.md#L101-L116)). Chính sách `late_zi=same_day` ở [pkg/bazi/testdata/multi_oracle_golden.json:1–18](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/pkg/bazi/testdata/multi_oracle_golden.json#L1-L18) khác Kỳ Môn. Không dùng nguyên bộ làm đáp án cục.
- Mặc định là Thời gia Chuyển Bàn Tháo Bổ. Lùi chỉ số ngày trong vòng 60 về bội 5 để lấy phù đầu ([pkg/qimen/jushu.go:245–253](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/pkg/qimen/jushu.go#L245-L253)). Chi Tý Ngọ Mão Dậu cho thượng, Dần Thân Tỵ Hợi cho trung, còn lại hạ ([pkg/qimen/data/plate.json:365–393](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/pkg/qimen/data/plate.json#L365-L393)). Tra bộ ba của tiết, dương từ Đông chí đến trước Hạ chí và âm nửa còn lại. [pkg/qimen/jushu.go:68–103](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/pkg/qimen/jushu.go#L68-L103) giữ riêng tiết thực và tiết dùng lập cục. Mao Sơn lấy đầu giờ hai tiếng chứa giao tiết, mỗi 60 thời thần đổi nguyên, hết ba nguyên giữ hạ ([pkg/qimen/data/maoshan.json:1–5](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/pkg/qimen/data/maoshan.json#L1-L5)).
- Trí Nhuận lấy mốc Đông/Hạ chí và đầu chu kỳ 15 ngày, cách quá 7 ngày thì chọn đầu sau. Từ mốc áp dụng gần nhất, đếm khoảng 15 ngày, chặn chỉ số ở 11. Chính thụ khi ngày mốc tiết trùng đầu chu kỳ và tiết đã đến, siêu thần khi chuỗi dùng đi trước, tiếp khí khi sau hoặc nhánh đặc biệt ngày chí, nhuận khi vượt khoảng và đủ điều kiện lặp Mang chủng hoặc Đại tuyết. Thứ tự nhánh có ý nghĩa ([pkg/qimen/jushu.go:135–162](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/pkg/qimen/jushu.go#L135-L162), [pkg/qimen/jushu.go:187–215](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/pkg/qimen/jushu.go#L187-L215), [pkg/qimen/data/zhirun.json:1–29](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/pkg/qimen/data/zhirun.json#L1-L29)).

### Cấu tạo bàn và ứng kỳ

Danh mục [pkg/qimen/data/catalog.json:72–144](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/pkg/qimen/data/catalog.json#L72-L144) phải giao với giới hạn từng tầng. Thời gia Chuyển Bàn có ba phép, Phi Bàn Lạc Thư chỉ Tháo Bổ và Trí Nhuận, Minh Pháp chỉ Thời gia Tháo Bổ. Nhật gia, khắc, tháng, năm có nhánh riêng. Không suy mọi tổ hợp đều hợp lệ.

| Nhánh | Cách làm | Hệ quả khi so |
|---|---|---|
| Chuyển | Đích 5 ký Khôn 2, Thiên Cầm theo Thiên Nhuế mang can giữa, xoay vòng tám cung ([pkg/qimen/tianpan.go:22–44](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/pkg/qimen/tianpan.go#L22-L44), [pkg/qimen/data/plate.json:3–8](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/pkg/qimen/data/plate.json#L3-L8)). | Lưu cả cung đích thật và cung ký. Không lấy phương Khôn làm phương mất vật khi dụng thần ở giữa. |
| Phi Lạc Thư | Đếm điểm đến qua 5, quy nguồn 5 về cung ký trước khi tính độ dời tám môn ([pkg/qimen/feipan.go:27–45](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/pkg/qimen/feipan.go#L27-L45), [pkg/qimen/feipan.go:74–79](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/pkg/qimen/feipan.go#L74-L79)). | Không so nguyên lưới với hệ chín môn. |
| Minh Pháp | Tính chỗ Trực Sử theo độn rồi trải chuỗi chín môn thuận ([pkg/qimen/mingfa.go:19–52](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/pkg/qimen/mingfa.go#L19-L52)). | So phần bay thuận, tách riêng lớp ẩn và phép Quát nang. |
| Kim Hàm Ngọc Kính | Bàn ngày theo hai chí, sao, cửa và thần ngày riêng ([pkg/qimen/jinhan.go:62–77](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/pkg/qimen/jinhan.go#L62-L77)). | Không ép thành bàn giờ hoặc điểm chọn ngày. |
| Ứng kỳ | Lọc theo Mã tinh, Không vong, Trực Phù và Trực Sử, tìm ngày cùng chi hoặc xung trong cửa sổ 60 ngày ([pkg/qimen/data/yingqi.json:1–24](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/pkg/qimen/data/yingqi.json#L1-L24), [pkg/qimen/yingqi.go:83–125](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/pkg/qimen/yingqi.go#L83-L125)). | Hiện các mốc có lý do. Không mặc định ngày sớm nhất là kết quả. |

## 3. Nơi áp dụng và lợi ích

Đối chiếu với bản Kỳ Môn `42ce18a` và Nhật trạch `5df4dc6`. Các đường dẫn đích tương đối giúp đội triển khai tra lại trong từng kho. Không công bố kho nội bộ.

| Thành phần đang có | Khoảng cách và quyết định |
|---|---|
| Kỳ Môn, `KHUNG_CHUAN_HOA_v1.md:24–64,83–88` tách cơ chế, tầng thời gian, phép định cục, hệ luận. L0 lịch, L1 cục, L2 bàn, L3 trạng thái, L4 cách cục, L5 luận. | Giữ cả bốn trục khi công bố khả năng. Kiểm cả tổ hợp cấm C1–C7 và giới hạn của từng hệ. Không mở thêm năm, tháng hoặc Kim Hàm chỉ vì kho ngoài có. |
| `ma-nguon/kmdg/l0_lich.py:150–179`, `l1_cuc.py:112–133`, `quy-tac/bien_the.csv:6–7,30` có mốc 23 giờ, giờ đồng hồ mặc định, giờ trung bình và biểu kiến, đổi tiết đúng lúc hoặc từ đầu thời thần chứa giao tiết. | So mặc định V32=a với mốc tức thời. V32=b có thể đi trước trong cùng thời thần. V6=c dùng Skyfield, có thể lệch phút với công thức xấp xỉ. Giữ riêng hai mốc giao tiết nếu khác. |
| Cùng thư mục, `l2_chuyen_ban.py:6–11,55–57` ký 5 về 2, `l2_phi_ban.py:5–11` theo Chỉ Quy giữ 5 và chín môn, `l2_minh_phap.py:2–14` có cả Quát nang. | Chỉ Chuyển Bàn thích hợp thử cả cung sau khi thống nhất quy ước. Minh Pháp so từng trường. Phi Bàn thử ca nguồn 5 để chứng minh khác quy tắc. |
| `xuat_json.py:47–49,138–141` có mã, sách, trang in/PDF, trạng thái. `l5_ung_ky.py:2–9` và `l5_duong_ban_ung_ky.py:2–9` liệt kê mốc theo phép và nguồn. | Giữ truy vết đến trang, sâu hơn mã lời và tên tác phẩm. Nguồn rỗng phải hiện “Cần soát”. Không rút gọn nhiều mốc thành một. |
| Nhật trạch, `nhattrach/duong_api.py:108–110,121–123` đã có tra ngày, chi tiết, thời điểm, danh mục, lập và luận. `nhattrach/ky_mon_api.py:117–139` chuyển theo ba hệ. | Bổ sung luồng chọn một giờ từ kết quả và hỏi tiếp có định danh. Không viết lại cách quét ở `nhattrach/quet.py:69–102`. |

### Ba bàn tính tay

Giữ ngày can chi và tiết đã xác định trong `du-lieu-kiem-thu/TKCM_ban_vi_du.csv:3–5` hoặc ghi chú lệch của bàn. Chỉ kiểm L1, chưa tính thiên văn hoặc chạy đối chiếu trọn bàn. Chỉ số tính từ Giáp Tý bằng 0. Tra [pkg/qimen/data/jushu.json:43–56](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/pkg/qimen/data/jushu.json#L43-L56), [pkg/qimen/data/jushu.json:91–104](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/pkg/qimen/data/jushu.json#L91-L104) và [pkg/qimen/data/jushu.json:123–128](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/pkg/qimen/data/jushu.json#L123-L128).

| Bàn và trang in | Ngày → đầu nhóm năm ngày | Tra Tháo Bổ theo mã ngoài | So đáp án |
|---|---|---|---|
| TKCM-002, tr. 94, 11/06/1995 | Quý Dậu 9 → Kỷ Tỵ 5, trung | Mang chủng 6/3/9 → dương 3 | Khớp dương 3. |
| TKCM-003, tr. 97, 13/08/1995 | Bính Tý 12 → Giáp Tuất 10, hạ | Lập thu 2/5/8 → âm 8 | Khớp âm 8. |
| TKCM-004, tr. 167, 16/03/1996 | Nhâm Tý 48 → Kỷ Dậu 45, thượng | Kinh trập 1/7/4 → dương 1 | Cùng kết quả với Tháo Bổ nội bộ. Sách dùng Trí Nhuận, lấy Xuân phân thượng ra dương 3. Không đổi đáp án sách. |

Không suy tùy chọn Trí Nhuận ngoài chắc chắn ra 3. Thử tính có điều kiện với mốc Đông chí 22/12/1995 theo giờ UTC+8, trước 23 giờ. Theo phép đếm ngày trong mã, mốc có số −1477, dư 8 khi chia 15 nên dời đầu lên −1470. Ngày xét −1392 có đầu −1395. Chênh 75 ngày tức 5 khoảng sau Đông chí, vẫn là Kinh trập, dự kiến dương 1. Cần kiểm lại thời điểm chí bằng dữ liệu thiên văn trước khi coi đây là ca đối chứng Trí Nhuận. Sự khác nhau ở ngưỡng nhận mốc đáng kiểm hơn việc đổi tên phép.

### Đo lợi ích

Mốc ban đầu là 3 bàn đọc tay, 2 khớp và 1 khác phép so với sách. Chưa có số đo hỏi lặp trên web. Trước khi bật tính năng ghi số lần gọi bộ tính bằng bộ đếm thử nghiệm. Trong mỗi lần tích hợp, mục tiêu phân loại 11/11 mẫu Chuyển Bàn theo trường, không có sai khác chưa giải thích khi cho qua, 20 câu hỏi tiếp cùng sự việc không lập thêm lần nào, 100% kết luận thử có đường dẫn dữ kiện hoặc trả thiếu chứng cứ. Đo lại sau một tuần thử nội bộ bằng số đếm tổng hợp. Không diễn giải tỷ lệ khớp kỹ thuật thành khả năng dự báo.

## 4. Thiết kế chi tiết

### Đường đi của một yêu cầu

1. Giao diện chọn miền bằng mục đích. “Ngày nào” mở Nhật trạch, “tiến hay lui lúc này” mở Kỳ Môn. “Khi nào” chưa rõ thì hỏi chọn ngày thực hiện hay xem ứng kỳ. Nếu người dùng gọi tên hệ thì kiểm khả năng trước. Ngoài phạm vi trả `khong_ho_tro`, không chuyển âm thầm sang hệ khác.
2. Đọc danh mục hiện có, kiểm bốn trục và biến thể tại máy chủ. Với chọn ngày, gọi lại hàm phục vụ `POST /api/tra` bằng biểu mẫu cũ. Giữ nguyên thứ tự và lý do loại. Chỉ khi người dùng chọn ngày, giờ và múi giờ mới tạo yêu cầu lập bàn. Không tự gán 12 giờ trưa, không gọi hàng loạt cho toàn bộ danh sách.
3. Chuẩn hóa ngày giờ có độ lệch UTC và múi giờ địa phương. Thiếu kinh độ với V6=b/c thì hỏi. Giờ địa phương bị lặp hoặc không tồn tại phải xác nhận. Nếu có khoảng giờ, tách tại ranh tiết, 23 giờ và đầu từng thời thần theo đồng hồ được chọn. Hiện các trường thay đổi, cho phép giữ nhiều ứng viên hoặc xác nhận một. Không đoán nơi sinh. Không gửi dữ liệu sang máy chủ ngoài.
4. Lập một lần theo thao tác cần thiết. Yêu cầu luận gọi thẳng hàm luận, không gọi lập rồi mới gọi luận nếu hàm luận đã tính bàn. Lưu kết quả bất biến trong phiên. Hỏi thêm về cùng dữ kiện chỉ đọc bản đã lưu. Nếu cần đổi mục luận phải thông báo và xác nhận phép tính bổ sung, liên kết kết quả cũ.
5. Trình bày kết luận có điều kiện, căn cứ, điểm ngược, dữ kiện thiếu và mốc ứng kỳ. Hai miền nằm ở hai khối riêng theo cùng giờ. Nếu một bên lỗi, bên còn lại giữ nguyên và hiển thị trạng thái bên lỗi.

### Tệp và giao diện dự kiến

| Kho và tệp | Công việc |
|---|---|
| Kỳ Môn, `ma-nguon/tests/test_doi_chieu_liki.py` và `du-lieu-kiem-thu/doi_chieu/manifest.csv` | Chỉ thêm phép so và danh sách nguồn được phép. Không thay quy tắc. Mỗi dòng gồm mã mẫu, commit, mã băm, giấy phép, đồng hồ, phương pháp, trường được so và lý do loại. |
| Nhật trạch, `nhattrach/phien_luan.py` mới | Kiểm đầu vào, gắn chủ phiên, khóa khi tạo, trả lại kết quả cũ khi gửi trùng. Gọi trực tiếp các hàm hiện hữu của hai miền. |
| `nhattrach/duong_api.py` hiện có và `nhattrach/hop_dong_luan.py` mới | Đăng ký đường dẫn mới sau cờ cấu hình, kiểm phiên và đóng gói phản hồi phiên bản 1. Giữ nguyên dữ liệu và lỗi của các đường dẫn cũ. |
| `web/phien_luan.js` mới và `web/moi/index.html` | Nút “Xem bàn giờ này”, thẻ căn cứ mở rộng, hai cột khi đủ rộng, xếp dọc trên điện thoại. Đổi giờ phải báo rõ sắp tạo bản mới. |
| `nhattrach/mcp_luan.py` và `huong-dan/ENTRY.md`, `chon-ngay.md`, `ky-mon.md` mới | MCP là giao diện để trợ lý gọi công cụ. Chỉ mở trong mạng nội bộ sau thử API. Dùng chung kiểm tra quyền, danh mục và hàm xử lý. Thẻ tiếng Việt chỉ hướng dẫn cách hỏi và đọc kết quả. |

**Ví dụ yêu cầu mới** gửi `POST /api/v1/phien-luan`. Trường `dau_vao` tuân theo đường dẫn cũ của thao tác tương ứng. Mã cơ chế lấy từ danh mục. Ví dụ cố tình thiếu cơ chế để minh họa hỏi lại.

```json
{"mien":"ky_mon","thao_tac":"lap","su_kien":"demo-01","dau_vao":{"thoi_diem":"2026-12-21T09:00:00+07:00"}}
```

Trả HTTP 422 với `{"trang_thai":"can_hoi","thieu":["co_che"],"cau_dau":"Bạn muốn lập bàn theo hệ nào?"}`. Sau khi bổ sung hợp lệ, trả 201 và mã phiên ngẫu nhiên. Đọc lại qua `GET /api/v1/phien-luan/{id}` trả 200. Công cụ tương ứng là `danh_muc`, `tao_phien`, `doc_phien`. Không cho trợ lý chuyển địa chỉ dịch vụ hay chỉ định hàm tùy ý.

- Bản thành công có `phien_ban`, `id`, `mien`, `su_kien`, `ban_tinh` (phiên bản bộ tính), `quy_uoc`, `du_kien[]`, `nhan_dinh[]`, `mau_thuan[]`, `ung_ky[]`, `thieu[]`, `cau_dau`. Quy ước gồm thời điểm tuyệt đối, giờ lập bàn, tiết thực, tiết dùng, bốn trục và biến thể hiệu lực.
- Mỗi dữ kiện có mã, đường dẫn đến trường gốc, giá trị, cung thật và cung ký nếu có. Nhận định tham chiếu mã dữ kiện, chiều tác động và nguồn gồm mã quy tắc, sách, trang, trạng thái. Với Nhật trạch thiếu trang thì giữ nguyên lý do và mã hiện có. Không tự điền nguồn. Mã tham chiếu sai thì chặn nhận định và trả `thieu_can_cu`.
- Ví dụ câu đầu khi mâu thuẫn là “Ngày này qua bộ lọc chọn ngày, nhưng bàn giờ đã chọn có dấu hiệu bất lợi.” Mở từng vế thấy căn cứ riêng. Nếu thử ngưỡng ba, chỉ đếm các căn cứ độc lập cùng miền, cùng việc, cùng khoảng thời gian. Ba cách viết của một căn cứ tính một. Luật loại bắt buộc vẫn giữ hiệu lực. Mặc định tắt ngưỡng.
- Khóa chống lặp theo chủ phiên, sự kiện, quyết định, miền, thao tác, đầu vào chuẩn hóa và phiên bản. Hai yêu cầu đồng thời dùng một khóa tạo duy nhất. Tách câu chữ hỏi tiếp khỏi khóa. Đổi sự kiện, quyết định hoặc thời điểm phải xác nhận bản mới. Cùng mã yêu cầu nhưng đổi dữ liệu trả 409. Phiên của người khác trả 404, đã hết hạn của chính chủ trả 410 nếu còn dấu hết hạn, bộ tính chưa sẵn sàng trả 503. Không tự lập lại khi lỗi.
- Thử nghiệm một tiến trình, lưu trong RAM 30 phút kể từ lúc tạo, xóa khi đăng xuất, cho xóa ngay. Không lưu hồ sơ sinh, câu hỏi tự do hoặc tọa độ trong nhật ký. Chỉ đếm mã trạng thái và độ trễ theo miền, xóa tổng hợp sau 7 ngày. Nếu chạy nhiều tiến trình phải có kho phiên dùng chung với thao tác tạo duy nhất và cùng thời hạn trước khi bật.

### Cách thử mẫu ngoài

Đọc JSON như dữ liệu, không chạy trình sinh. Kiểm danh sách nguồn, bản quyền, mã băm, định dạng ngày và tổ hợp trước. Với 11 mẫu, `when` không ghi múi giờ. [pkg/qimen/external_anchor_test.go:93–112](https://github.com/ml8s/mingligo/blob/db5bb47e0daf93991084e94b33ba3919187ebd89/pkg/qimen/external_anchor_test.go#L93-L112) dùng UTC+8 và truyền cùng giờ cho cả hai tham số. Đặt V6=a, V5=23 giờ, V32=a. Đối chiếu `day_pillar/hour_pillar` trước, rồi `jie_qi/yuan/yin_dun/ju`, sau đó tuần thủ và từng cung theo số. Không so theo vị trí in. Giữ nguyên ký hiệu gốc vì phép ánh xạ thần trong bài thử ngoài có quy ước riêng. Dừng so tầng sau nếu tầng trước lệch. Báo từng trường là khớp, khác quy ước, thiếu dữ liệu hoặc lệch chưa giải thích. Tệp thiếu quyền không đưa vào CI công khai. Thay bằng ca tự tạo theo quy tắc nội bộ.

## 5. Kế hoạch thực hiện

| Bước | Người thực hiện | Kết quả cần đạt | Giờ công |
|---|---|---|---|
| 1. Lập bảng nguồn và các trường so được | Antigravity | Trong `manifest.csv`, ghi quyết định theo tệp, đường dẫn trường và mã nguồn. Chặn cả `quarter_golden.json`, `twelve_minute_quarter_golden.json` và mọi trường có nguồn `mingyu`. Chỉ duyệt trường đã rõ nguồn và quyền. | 4 |
| 2. Viết phép so độc lập | Codex medium | Trước khi nhập, đối chiếu `manifest.csv` với tệp và nguồn từng trường qua `cross_sources`. Từ chối hai tệp bị loại ở bước 1, mọi trường có nguồn `mingyu` và trường chưa rõ nguồn, kể cả khi đánh dấu cho phép nhầm. Kiểm ba bàn, ma trận biên và ca cố ý sai trên CI. | 7 |
| 3. Tạo API phiên có cờ bật | Codex medium | Chống gửi trùng, quyền đọc, dữ kiện và lỗi có kiểm tự động | 10 |
| 4. Viết thẻ và câu thử tiếng Việt | Muse | Bộ câu giả lập hai miền, không dùng dữ liệu người thật | 3 |
| 5. Ghép và thử giao diện | Antigravity | Mở bàn từ kết quả chọn ngày, ảnh kiểm máy tính và điện thoại | 6 |
| 6. Ghép công cụ MCP nội bộ | Codex medium | Cùng kết quả và giới hạn quyền với API, thử ngắt kết nối | 6 |

Tổng dự kiến 36 giờ công, chưa tính thời gian chờ phê duyệt và kiểm mù. Bước 2 dùng dữ liệu tự tạo nếu bước 1 chưa thông qua quyền. Bước 4 làm song song bước 3 sau khi chốt trường. Bước 5 cần 3 và 4. Bước 6 đợi bước 5 đạt và chủ dự án đồng ý mở công cụ. Mỗi đợt triển khai có nhánh riêng và soát độc lập.

### Bộ nghiệm thu phải chạy tự động khi triển khai

| Đầu vào đúng và kết quả mong đợi | Ca cố ý sai và tín hiệu bắt lỗi |
|---|---|
| Ba bàn mục 3 trả dương 3, âm 8, dương 1 theo Tháo Bổ. Bàn thứ ba có nhãn khác phép sách. | Đổi âm 8 thành dương 8 phải báo sai độn tại L1. Gỡ nhãn khác phép phải báo không cùng chuẩn. |
| Trước khi dùng TKCM-004 làm ca Trí Nhuận, lấy thời điểm Đông chí từ lịch nội bộ, đổi sang UTC+8 và kiểm giả định ngày 22/12/1995 trước 23 giờ. Ghi thêm giờ biểu kiến V6=c tại kinh độ thử 120° Đông để so hai đồng hồ. Mốc đếm ngày dùng giờ UTC+8. | Thay mốc bằng 23 giờ UTC+8 hoặc sai ngày phải chặn dùng kết quả tính tay. Nếu lịch thực bác bỏ giả định, tính lại đầu chu kỳ trước khi đưa vào đối chứng. |
| Lấy mốc giao tiết T của bộ lịch nội bộ. V32=a tại T−1 giây còn tiết cũ, T và T+1 giây là tiết mới. Với V32=b thử T giữa thời thần và đầu thời thần đó. | Trừ thêm một giây tại T để ép tiết cũ phải trượt. Nếu hai bộ lịch có T khác nhau, ghi chênh giây và kiểm từng bên theo T của chính nó. |
| Giờ đồng hồ 22:59:59 và 23:00:00 đổi trụ ngày. V6=c có kinh độ đưa giờ biểu kiến qua biên thì xét theo giờ biểu kiến. | Gửi V6=c thiếu kinh độ phải hỏi, V5=00 giờ và từng tổ hợp C1–C7 phải bị từ chối, không rơi về mặc định. |
| Trực Sử vào 5 ở Chuyển Bàn ghi 5 và 2, Phi Bàn Chỉ Quy vẫn có môn giữa. | Đổi đồng loạt 5 thành 2 hoặc bỏ môn thứ chín làm phép so L2 trượt. Gán hướng từ cung ký khi không có phương thì chặn hiển thị. |
| Mẫu có nguồn hợp lệ đi qua kiểm cấu trúc. Mẫu đầu 18/02/2026 22:59 UTC+8 kỳ vọng Quý Hợi, dương 2 theo tệp ngoài. | Sửa một byte mà giữ mã băm cũ phải bị chặn trước khi tính. Đổi múi giờ phải báo lệch quy ước. |
| Dùng dữ liệu giả lập, cho một trường đã duyệt và rõ nguồn đi qua bộ lọc `manifest.csv`. | Lần lượt thử nhập `quarter_golden.json`, `twelve_minute_quarter_golden.json` và một trường của ma trận có cả nguồn MIT lẫn `mingyu`. Dù đánh dấu cho phép nhầm, cả ba lần phải báo lỗi nguồn trước khi ghi, số bản ghi mới bằng 0. |
| Hỏi lại 20 lần kể cả hai lần đồng thời chỉ tạo một kết quả. Chọn giờ khác sau xác nhận tạo kết quả mới. | Dùng tài khoản khác đọc mã cũ phải trả 404. Tắt bộ tính không được sinh lời mới. Kiểm số cuộc gọi ra ngoài bằng 0. |
| Một ngày hạng cao và một lời luận giờ bất lợi phải hiện cả hai, danh sách trước và sau như nhau. | Lặp một mã ba lần không được vượt ngưỡng thử. Xóa căn cứ phải hạ kết luận. Đổi thứ tự ngày do lời luận phải làm hỏng phép so danh sách. |

**Lùi triển khai.** Nếu sai cục chưa giải thích, giữ mẫu ở báo cáo và dừng dùng nó làm chuẩn. Nếu đổi thứ hạng, đọc chéo phiên, gửi ra ngoài hoặc lập lặp thì tắt MCP và cờ phiên, xóa bộ nhớ phiên mới, đưa giao diện về bản đã duyệt. Kiểm lại các đường dẫn cũ bằng cùng đầu vào, so thứ tự ngày, cục, nguồn và mã lỗi, xác nhận đường dẫn mới đã đóng. Không cần chuyển đổi dữ liệu lâu dài.

## 6. Rủi ro và điều cần chủ dự án quyết

| Quyết định | Phương án đề nghị và đánh đổi |
|---|---|
| Dùng máy chủ bên ngoài hay tự vận hành | Ưu tiên bộ tính tại chỗ và API trước. Dịch vụ ngoài giảm việc triển khai ban đầu nhưng gửi giờ sinh, địa điểm và nội dung hỏi sang bên khác. Không bật phản hồi tự động. Trợ lý chạy ngoài cũng có thể nhận kết quả MCP, nên chỉ cho dùng máy khách được duyệt. |
| Nhập dữ liệu hay dựng ca riêng | Dựng ca riêng trước. Chỉ nhập từng mẫu đã rõ quyền, ghi công và kiểm được nguồn. Không tải động trong lúc dùng web. |
| Mở phép mới hay giữ ba hệ | Giữ phạm vi hiện có. Chỉ khảo sát Trí Nhuận sau khi chốt ngưỡng và sách đối chiếu. Để Mao Sơn, Kim Hàm, năm và tháng ngoài bản đầu. |
| Diễn giải chung hay luật riêng | Giữ luật từng sách, thử ngưỡng ba ở chế độ so sánh ẩn nếu được duyệt. Duyệt bảng thuật ngữ Hán–Việt và ý nghĩa từng mã trước khi hiển thị. Không dịch tự động tên phương pháp thành phương pháp gần giống. |
| Lưu lịch sử hay phiên ngắn | Thử 30 phút trong RAM và không lưu lâu dài. Đổi lại người dùng phải xác nhận lại sau khi phiên hết hạn. Muốn lưu hồ sơ cần quyết riêng về quyền, thời hạn và xóa. |

Kết quả thử chỉ cho biết có thực hiện đúng quy ước đã chọn và giải thích được khác biệt hay không. Không dùng độ khớp giữa các phần mềm để cam kết sự việc sẽ xảy ra.
