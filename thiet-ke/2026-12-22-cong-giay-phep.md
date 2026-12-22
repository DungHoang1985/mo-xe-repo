# Cổng giấy phép trong CI cho các dự án có nhúng mã bên thứ ba

**Đề xuất thêm một bước CI đọc mọi tệp giấy phép, manifest và khóa npm trong kho, chỉ cho qua khi văn bản khớp nguyên văn một giấy phép đã biết.** Giấy phép loại trừ nhà cung cấp AI bị chặn hẳn. Mọi trường hợp còn lại dừng chờ người duyệt, và lần duyệt gắn với đúng nội dung đã xem. Bản chạy được nằm ở [`scripts/kiem_giay_phep.py`](../scripts/kiem_giay_phep.py), chạy trong CI của chính kho này. Đây là thiết kế kỹ thuật, không phải ý kiến pháp lý.

## 1. Nguồn

Đọc tĩnh ngày 22/12/2026, không cài hay chạy mã ngoài.

| Kho và liên kết | Commit đầy đủ đã đọc | Giấy phép và liên kết | Chỉ học ý tưởng hay được dùng mã? Điều kiện nào? |
|---|---|---|---|
| [the-shop/mitnc](https://github.com/the-shop/mitnc/tree/c60939f0d38bcd3368c16680de33d2cf96adb87a) | `c60939f0d38bcd3368c16680de33d2cf96adb87a` | [MITNC-1.0](https://github.com/the-shop/mitnc/blob/c60939f0d38bcd3368c16680de33d2cf96adb87a/LICENSE), API GitHub trả `NOASSERTION` | **Chỉ dùng làm ca nhận diện.** Kho chỉ có LICENSE và README, thiết kế này chỉ đọc LICENSE. Không chép văn bản vào kho này. |
| [licensee/licensee](https://github.com/licensee/licensee/tree/306b28e198100efa65c0fc7bbe4f517b5309b406) | `306b28e198100efa65c0fc7bbe4f517b5309b406` | [MIT](https://github.com/licensee/licensee/blob/306b28e198100efa65c0fc7bbe4f517b5309b406/LICENSE.md) | **Chỉ học ý tưởng.** Đọc phần so khớp để so cách làm. |

Mã băm tám giấy phép mẫu tính từ văn bản do API giấy phép của GitHub trả về ngày 22/12/2026 (`gh api licenses/<mã>`). Kho này chỉ lưu mã băm, cộng văn bản MIT làm dữ liệu thử.

## 2. Kỹ thuật lấy về

### Giấy phép trông giống MIT nhưng không phải MIT

MITNC dùng lại câu mở đầu của MIT rồi chèn ngoại lệ cho “Excluded Party” ngay trong câu cấp quyền ([LICENSE:6–13](https://github.com/the-shop/mitnc/blob/c60939f0d38bcd3368c16680de33d2cf96adb87a/LICENSE#L6-L13)). Bên bị loại trừ gồm Anthropic cùng các sản phẩm như Claude Code, trong chừng mực hoạt động vì lợi ích của Anthropic ([LICENSE:32–47](https://github.com/the-shop/mitnc/blob/c60939f0d38bcd3368c16680de33d2cf96adb87a/LICENSE#L32-L47)). Điều khoản này phải đi theo mọi bản phân phối và sản phẩm dẫn xuất ([LICENSE:15–21](https://github.com/the-shop/mitnc/blob/c60939f0d38bcd3368c16680de33d2cf96adb87a/LICENSE#L15-L21)). Người dùng độc lập vẫn được dùng công cụ tự chọn, nhưng không được cố ý cung cấp tác phẩm cho bên bị loại trừ ([LICENSE:61–70](https://github.com/the-shop/mitnc/blob/c60939f0d38bcd3368c16680de33d2cf96adb87a/LICENSE#L61-L70)). Với dự án viết bằng Claude Code, đây là vùng chưa rõ, nên thiết kế xếp nhóm này vào đỏ.

Bài học cho cổng kiểm là không được nhận giấy phép bằng một đoạn văn đặc trưng. Một bản nháp trước của việc này tìm câu “Permission is hereby granted, free of charge”. Khi thử với toàn văn MIT cộng một câu cấm công ty huấn luyện mô hình, bản nháp đó vẫn báo MIT và cho qua.

### So gần đúng không đủ để cho qua

licensee so tập từ bằng hệ số Dice ([dice.rb:5–15](https://github.com/licensee/licensee/blob/306b28e198100efa65c0fc7bbe4f517b5309b406/lib/licensee/matchers/dice.rb#L5-L15)) với ngưỡng tin cậy mặc định 98 ([licensee.rb:22](https://github.com/licensee/licensee/blob/306b28e198100efa65c0fc7bbe4f517b5309b406/lib/licensee.rb#L22)). Cách này hợp để gắn nhãn kho. Cổng chặn cần điều ngược lại: một câu thêm vào cuối giấy phép dài cũng phải làm lệch kết quả. Vì vậy thiết kế chuẩn hóa toàn văn rồi so SHA-256.

## 3. Nơi áp dụng và lợi ích

Áp cho các kho công khai có mã hoặc tài liệu bên thứ ba: plugin theo dõi phiên, MCP AutoCAD, và các kho mổ xẻ như kho này.

| Hiện trạng | Sau khi áp |
|---|---|
| Nguồn và giấy phép được ghi tay trong tệp nguồn đi kèm từng gói. Theo bản đọc ngày 21/12/2026, không workflow nào ở bốn dự án đã xem kiểm LICENSE. Chưa đo lại trong đợt này. | Mỗi PR được kiểm. Thiếu giấy phép, giấy phép lạ hoặc giấy phép đã đổi đều làm CI đỏ. |
| CI của kho này chỉ quét riêng tư trong Markdown. | Có thêm cổng giấy phép. Kho đang có 0 mục giấy phép và chưa có LICENSE của chính mình (mục 6). |

Đã đo trên 198 tệp giấy phép khác nhau của các gói Python và npm cài sẵn trên một máy: 124 tệp qua, 21 tệp có thân nguyên văn nhưng dòng bản quyền cần người xem (20 dòng khác nhau, mỗi dòng duyệt một lần), 53 tệp vàng vì lý do khác, không tệp nào bị xếp đỏ. Nhóm vàng khác chủ yếu là BSD đổi câu chữ, MIT kèm giấy phép thứ hai và Apache thiếu phần đầu. Đây là mức phiền phải chấp nhận khi áp vào kho có nhiều mã nhúng. Sau 30 ngày áp dụng, đếm số ngoại lệ đã duyệt và số lần chặn nhầm để xem có cần thêm mẫu.

## 4. Thiết kế chi tiết

### Cổng đọc gì

Script lấy danh sách từ chỉ mục git, nên `node_modules` bị bỏ qua mà không cần cấu hình. Không gọi mạng, không cài gói.

| Nguồn thông tin | Cách kiểm |
|---|---|
| Tệp LICENSE, COPYING, UNLICENSE, thư mục `LICENSES` | Bỏ tiêu đề và dòng bản quyền ở đầu tệp, bỏ dấu câu thông thường và số thứ tự, rồi so SHA-256 toàn văn. Nhận UTF-8. Nhận Windows-1252 khi các byte ngoài ASCII chỉ nằm ở dòng bản quyền |
| Dòng khai SPDX | Đọc cả tệp. Dòng chỉ gồm khai báo SPDX, có thể kèm dấu chú thích, được tính ở bất kỳ đâu, kể cả trong chuỗi. Tài liệu chỉ xét 30 dòng đầu, ngoài khối mã. Tệp nhúng đơn lẻ chỉ được dùng khai báo trong 30 dòng đầu làm giấy phép. `OR` lấy vế tốt nhất, `AND` lấy vế xấu nhất, `WITH` chỉ nhận ngoại lệ LLVM và Swift, còn lại thì vàng |
| `package.json`, `pyproject.toml`, `Cargo.toml` | Đọc trường giấy phép. Tệp ở gốc hoặc gói `private` được phép bỏ trống. Tệp được khai làm giấy phép chính bị so toàn văn dù tên là gì, kể cả AUTHORS hay NOTICE. Mẫu `license-files` được bỏ qua tệp tác giả và thông báo |
| `package-lock.json` | Đọc giấy phép npm ghi sẵn cho từng phụ thuộc |
| Thư mục `vendor`, `third_party`, `external`… | Mỗi thành phần ngay bên dưới phải có tệp giấy phép riêng, kể cả khi lồng nhau |
| `NOTICE` và tệp thông báo bên thứ ba | Loại trừ AI thì đỏ. Nhắc Commons Clause, AGPL, GPL và các loại không thuộc nhóm xanh thì vàng |

### Ba nhóm

| Nhóm | Gồm | Kết quả |
|---|---|---|
| Xanh | MIT, ISC, BSD-2-Clause, BSD-3-Clause, 0BSD, Apache-2.0, Unlicense, CC0-1.0 | Qua |
| Vàng | Mọi thứ khác, gồm AGPL, GPL, MPL, cấm thương mại, bản sửa đổi, không nhận ra, thiếu | Chặn cho tới khi có ngoại lệ |
| Đỏ | Điều khoản loại trừ nhà cung cấp AI, và các mã mà dự án khai trong `do_them` | Chặn, ngoại lệ không có tác dụng |

AGPL và giấy phép cấm thương mại nằm ở vàng vì đúng hay sai tùy dự án: để đọc tham khảo thì được, nhúng vào sản phẩm phân phối thì không. Dự án thương mại khai `do_them` để chuyển chúng sang đỏ.

Chỉ thấy tên “Anthropic” hay “OpenAI” thì chưa đủ để xếp đỏ, vì các hãng này cũng phát hành mã MIT và ghi tên ở dòng bản quyền. Cổng đòi thêm từ mang nghĩa loại trừ. Mỗi dòng bản quyền được xét riêng với thân, vì Apache-2.0 của chính các hãng này cũng có chữ “except”.

### Dòng bản quyền

Dòng bản quyền là phần duy nhất được phép khác mẫu, nên cũng là chỗ dễ giấu điều khoản nhất. Máy không phân biệt chắc được tên riêng với mệnh đề viết hoa từng chữ. Vì vậy script tách các dòng này ra khỏi thân, rồi xử theo hai mức:

- **Tự cho qua.** Năm, một tên ngắn tối đa bốn từ, hậu tố công ty, email hoặc địa chỉ web, có thể kèm “and contributors”. Thêm vài dòng nguyên văn rất phổ biến đã duyệt sẵn, như “Meta Platforms, Inc. and affiliates.” Tên hãng AI chỉ qua khi đúng tên pháp nhân. Mọi dòng tự cho qua đều được in ở mức `[lưu ý]`.
- **Không bao giờ tự cho qua.** Dòng có tên giấy phép hạn chế trong bảng nhận dạng của script (AGPL, Commons Clause, CC-BY-NC, PolyForm…), có ký tự ẩn, hoặc có chữ không phân biệt hoa thường như chữ Hán, chữ Ả Rập. Ký tự ẩn được xét trên dòng gốc, trước khi tách năm và tên.
- **Chờ người xem.** Mọi dạng khác, gồm danh sách nhiều người, ra vàng với nhãn `dòng-bản-quyền-lạ` và in nguyên dòng. Nhãn này tách khỏi `MIT-sửa-đổi`: nó cho biết thân giấy phép vẫn nguyên văn, chỉ cần đọc một dòng.

Vân tay của dòng lạ tính trên phần sau năm; chỉ năm ở đầu dòng được bỏ. Duyệt một lần với `"duong_dan": "*"` thì dùng được cho mọi tệp và mọi năm của cùng chủ sở hữu. Đường dẫn `*` chỉ có tác dụng với nhãn này. Dòng bản quyền nằm sau phần đầu thuộc về thân nên làm lệch mã, trừ đúng một dòng trong phụ lục Apache.

Khi so toàn văn, chỉ dấu câu trong một danh sách ngắn được bỏ qua. Mọi ký tự khác, kể cả ký tự ẩn, đều làm lệch mã. Dòng báo nêu lý do: có ký tự ẩn, không đọc được bảng mã, hay lệch câu chữ.

### Ngoại lệ

Tệp `giay-phep.json` ở gốc kho, không bắt buộc:

```json
{
  "do_them": ["AGPL*", "CC-BY-NC*"],
  "ngoai_le": [{
    "duong_dan": "vendor/thu-vien/LICENSE",
    "giay_phep": "BSD-sửa-đổi",
    "van_tay": "<chép từ dòng CHẶN trong log>",
    "ly_do": "BSD 3 điều khoản, chỉ đổi tên tổ chức",
    "nguoi_duyet": "chủ dự án",
    "het_han": "2027-06-30"
  }]
}
```

Vân tay là SHA-256 của nội dung đã duyệt. Tệp giấy phép đổi, phụ thuộc lên phiên bản hoặc hết hạn thì phải duyệt lại. Thiếu lý do, thiếu người duyệt hoặc có trường lạ thì script dừng với mã 2.

### Lệnh và mã thoát

```text
python -I scripts/kiem_giay_phep.py [gốc-kho] [--chinh-sach tệp.json]
0  qua
1  có mục bị chặn, mỗi mục một dòng gồm nhóm, đường dẫn, giấy phép, vân tay, lý do
2  không kiểm được, ví dụ sai gốc kho hoặc chính sách hỏng
```

Cần Python 3.11 trở lên và git. Workflow [`kiem-cong.yml`](../.github/workflows/kiem-cong.yml) chạy phép thử trước, rồi kiểm kho. Quyền chỉ đọc, action checkout ghim theo commit.

### Máy không bắt được gì

- **Mã chép vào mà không kèm giấy phép, đặt ngoài thư mục nhúng.** Không có dấu hiệu nào để đọc. Người soát PR vẫn phải hỏi nguồn.
- **Phụ thuộc Python và khóa yarn, pnpm, Cargo, Go.** Các tệp này không ghi giấy phép. Cổng in `CHƯA KIỂM` chứ không báo đạt.
- **Khai báo sai.** Gói ghi MIT trong manifest nhưng tệp giấy phép nói khác thì chỉ lộ ra nếu tệp đó nằm trong kho.
- **Điều khoản nằm trong README hoặc trang web.** Cổng không đọc.
- **Mệnh đề từ bốn từ trở xuống viết như một cái tên trong dòng bản quyền**, ví dụ “Cấm Bán Lại”. Tên giấy phép không có trong bảng nhận dạng, hoặc viết bằng chữ nhìn giống chữ Latin, cũng thuộc nhóm này. Một danh sách từ ngắn bắt được vài trường hợp nhưng không thể đủ. Người soát cần đọc các dòng `[lưu ý]` về bản quyền.
- **Khai báo SPDX lẫn với mã trên cùng dòng**, hoặc có dấu chú thích ngoài nhóm `/ # * ; < ! % -`. Dòng đó không được nhận là khai báo.
- **Khai báo giấy phép xanh trong chuỗi hay docstring ở 30 dòng đầu của tệp nhúng đơn lẻ.** Cổng không phân biệt chuỗi với chú thích, nên tệp đó được coi là có giấy phép. Người soát cần mở tệp nhúng đơn lẻ để xem.
- **Khai báo SPDX nằm giữa tài liệu.** Tài liệu hay trích ví dụ, nên chỉ 30 dòng đầu được tính.
- **Cách diễn đạt loại trừ AI chưa biết.** Vẫn bị chặn ở vàng vì lệch nguyên văn, nhưng người duyệt có thể không nhận ra.
- **PR tự sửa cổng.** Workflow `pull_request` chạy bản nằm trong PR. Sửa script, chính sách hoặc workflow phải được người khác soát.

### Không nên làm

| Phần bỏ | Lý do |
|---|---|
| Tìm chuỗi rồi cho qua | Đã thử và lọt MIT bị chèn điều khoản |
| Đoán dòng SPDX nằm trong chú thích hay trong chuỗi | Đã thử ba vòng, vòng nào cũng lọt. Đoán đúng cần bộ phân tích riêng cho từng ngôn ngữ. Chuỗi có riêng một dòng SPDX sẽ bị báo, và được duyệt bằng ngoại lệ |
| Chặn mọi tệp có chữ “Anthropic” | Chặn nhầm mã MIT của chính hãng đó |
| Danh sách đường dẫn bỏ qua | Dễ thành lối đi vòng. Ngoại lệ gắn vân tay đủ dùng |
| Cài phụ thuộc trong CI để lấy metadata | Chạy thêm mã ngoài trong bước kiểm. Khóa npm đã có sẵn giấy phép |
| Thêm ScanCode, REUSE hoặc dịch vụ ngoài ngay từ đầu | Chưa có số liệu cho thấy cần. Xét lại nếu phần `CHƯA KIỂM` lớn |
| Chạy script của nhánh chính bằng `pull_request_target` | Tăng quyền cho workflow, trong khi PR vẫn cần người soát tệp workflow |

## 5. Kế hoạch thực hiện

| Bước | Người thực hiện | Kết quả cần đạt | Giờ công |
|---|---|---|---|
| Chạy thử ở từng dự án đích, chưa chặn | Codex medium | Danh sách mục vàng và đỏ hiện có | 0,5 mỗi dự án |
| Phân loại mục vàng | Muse tóm tắt, chủ dự án quyết | Ngoại lệ có lý do và hạn, hoặc gỡ mã | 0,5–1 mỗi dự án |
| Chép script, phép thử, workflow kèm commit nguồn | Codex medium | CI xanh, bật thành bước bắt buộc | 0,5 mỗi dự án |

- **Ca đúng.** MIT nguyên văn, kể cả tiêu đề Markdown, xuống dòng kiểu Windows, chữ © mã Windows-1252, các dạng bản quyền phổ biến, tên có dấu và bản quyền của một hãng AI. Tài liệu và chuỗi trong mã chỉ nhắc tới SPDX. Trên Ubuntu thử thêm văn bản Apache-2.0 có sẵn của hệ điều hành.
- **Ca cố ý sai.** MIT thêm một câu, điều khoản giấu trong dòng bản quyền bằng tiếng Anh và tiếng Việt, ngoại lệ `*` dùng sai nhãn, ký tự ẩn, bảng mã hỏng, tệp điều khoản tên lạ, thư mục nhúng lồng nhau, symlink, submodule, giấy phép loại trừ AI, SPDX hỏng, thư mục nhúng thiếu giấy phép, khóa npm có GPL hoặc bỏ trống, ngoại lệ hết hạn, ngoại lệ sai vân tay, ngoại lệ cho mục đỏ, kho rỗng. Mỗi ca kiểm cả mã thoát lẫn dòng báo.
- **Kiểm chính phép thử.** Vô hiệu lần lượt từng nhánh trong bản sao tạm của script, mỗi lần bộ thử đều phải trượt. Lần thử gần nhất vô hiệu 47 nhánh của script này, bắt đủ.
- **Cách lùi.** Gỡ bước CI. Script không ghi gì vào kho nên không cần dọn. Sau khi lùi, quay về ghi nguồn bằng tay.
- Phụ thuộc: áp vào từng dự án qua phiếu riêng, sau khi thiết kế này được duyệt.

## 6. Rủi ro và điều cần chủ dự án quyết

- **Duyệt cho xong.** Nhiều mục vàng dễ dẫn tới ngoại lệ chép hàng loạt. Giảm bằng hạn dùng và soát riêng phần thay đổi của `giay-phep.json`.
- **Kho này chưa có LICENSE.** Kho công khai không có giấy phép thì người khác không được cấp quyền dùng lại, và dự án đích cũng thiếu tệp để dẫn. Đề nghị chọn MIT cho script. Việc này do chủ dự án quyết nên PR không tự thêm.
- **AGPL và giấy phép cấm thương mại.** Để vàng ở mọi nơi, hay đỏ ở dự án phân phối? Đề nghị đỏ cho các add-in và plugin phát hành ra ngoài, vàng cho kho tham khảo.
- **MITNC.** Đề nghị giữ đỏ, không nhận ngoại lệ. Đổi lại, muốn dùng một dự án MITNC thì phải sửa script qua PR.
