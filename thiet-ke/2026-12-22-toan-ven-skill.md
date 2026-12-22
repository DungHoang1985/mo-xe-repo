# Kiểm toàn vẹn thư mục skill, chạy được cả trong CI lẫn trên máy

**Đề xuất gắn cho mỗi thư mục skill một mã băm của toàn bộ tệp bên trong, lưu trong bản kê kèm mã phiếu duyệt, và từ chối đồng bộ khi mã lệch.** Kho tri thức là kho riêng tư và không chạy được GitHub Actions, nên phép kiểm phải chạy trên máy ngay trước lúc đồng bộ. Bản chạy được nằm ở [`scripts/kiem_skill.py`](../scripts/kiem_skill.py). CI của kho này chỉ thử công cụ trên Ubuntu và Windows.

## 1. Nguồn

Đọc tĩnh ngày 22/12/2026, không cài hay chạy mã ngoài.

| Kho và liên kết | Commit đầy đủ đã đọc | Giấy phép và liên kết | Chỉ học ý tưởng hay được dùng mã? Điều kiện nào? |
|---|---|---|---|
| [noteflowai/dsh-skills-anywhere](https://github.com/noteflowai/dsh-skills-anywhere/tree/59f82fc6d724d30007ecffe55d3b0f25d29dc34c) | `59f82fc6d724d30007ecffe55d3b0f25d29dc34c` | [MIT](https://github.com/noteflowai/dsh-skills-anywhere/blob/59f82fc6d724d30007ecffe55d3b0f25d29dc34c/LICENSE), © 2026 Note Flow AI | **Chỉ học ý tưởng**, viết lại bằng Python. Nếu sau này chép mã thì giữ thông báo bản quyền và toàn văn MIT. |
| [agentskills/agentskills](https://github.com/agentskills/agentskills/tree/83021e2be457a9b6679148719c1f6074f0ad975e) | `83021e2be457a9b6679148719c1f6074f0ad975e` | Chưa rà, chỉ tra quy định | **Chỉ tra cứu** giới hạn của `name` và `description`. |

## 2. Kỹ thuật lấy về

### Một mã cho cả thư mục

`makeManifest` nhận các hàng gồm đường dẫn, số byte và SHA-256, từ chối nếu đường dẫn chưa xếp tăng dần hoặc bị trùng, rồi băm nhãn lược đồ cùng các hàng theo đúng thứ tự đó ([bundle-manifest.ts:36–70](https://github.com/noteflowai/dsh-skills-anywhere/blob/59f82fc6d724d30007ecffe55d3b0f25d29dc34c/src/bundle-manifest.ts#L36-L70)). Khi lệch, `compareManifests` nêu tệp thêm, mất và sửa ([bundle-manifest.ts:81–96](https://github.com/noteflowai/dsh-skills-anywhere/blob/59f82fc6d724d30007ecffe55d3b0f25d29dc34c/src/bundle-manifest.ts#L81-L96)). Người duyệt chỉ cần đối chiếu một mã, còn máy vẫn chỉ ra đúng tệp.

### Lệch mã thì không nạp

Máy chủ MCP của dự án này nhận mã mong đợi và ném lỗi trước khi trả nội dung nếu cả gói đã đổi ([mcp.ts:360](https://github.com/noteflowai/dsh-skills-anywhere/blob/59f82fc6d724d30007ecffe55d3b0f25d29dc34c/src/mcp.ts#L360)). Bài học là đặt phép so ở ngay trước bước sử dụng.

### Đọc thư mục mà không bị đánh lừa

`readBundle` từ chối liên kết nằm bên trong skill, nhưng cho phép thư mục gốc là liên kết ([skill-bundle.ts:16–29](https://github.com/noteflowai/dsh-skills-anywhere/blob/59f82fc6d724d30007ecffe55d3b0f25d29dc34c/src/skill-bundle.ts#L16-L29)). Nó cũng so thông tin tệp trước và sau khi đọc để phát hiện tệp đổi giữa chừng ([skill-bundle.ts:45–63](https://github.com/noteflowai/dsh-skills-anywhere/blob/59f82fc6d724d30007ecffe55d3b0f25d29dc34c/src/skill-bundle.ts#L45-L63)).

### Ký tự người đọc không thấy

Danh sách gồm ký tự đảo chiều, độ rộng bằng 0, ký tự lấp chỗ Hangul và khối ký tự thẻ ([skill-surface.ts:113–147](https://github.com/noteflowai/dsh-skills-anywhere/blob/59f82fc6d724d30007ecffe55d3b0f25d29dc34c/src/skill-surface.ts#L113-L147)). Ký tự nối trong emoji và BOM đầu tệp được coi là bình thường ([skill-surface.ts:159–170](https://github.com/noteflowai/dsh-skills-anywhere/blob/59f82fc6d724d30007ecffe55d3b0f25d29dc34c/src/skill-surface.ts#L159-L170)).

### Giới hạn của GitHub Action có sẵn

Action của dự án chỉ băm chính tệp được nêu tên, mặc định là các tệp `SKILL.md` ([check-files.ts:36–58](https://github.com/noteflowai/dsh-skills-anywhere/blob/59f82fc6d724d30007ecffe55d3b0f25d29dc34c/src/check-files.ts#L36-L58), [action.yml:13–18](https://github.com/noteflowai/dsh-skills-anywhere/blob/59f82fc6d724d30007ecffe55d3b0f25d29dc34c/action.yml#L13-L18)). Tài liệu của họ cũng nói phép kiểm không xác nhận script ([CHECKING.md:179–184](https://github.com/noteflowai/dsh-skills-anywhere/blob/59f82fc6d724d30007ecffe55d3b0f25d29dc34c/docs/CHECKING.md#L179-L184)). Đổi một script mà giữ nguyên `SKILL.md` thì Action vẫn đạt.

## 3. Nơi áp dụng và lợi ích

Đích là các thư mục skill dùng chung trong kho tri thức riêng tư, được script đồng bộ nối vào từng nơi dùng bằng junction.

- **Hiện trạng.** Sửa skill phải qua phiếu, nhưng quy định này dựa vào kỷ luật. Theo bản đọc ngày 21/12/2026, chưa có máy nào chặn việc sửa `SKILL.md` hay script ngoài phiếu. Đợt này không mở kho tri thức nên chưa đo lại.
- **Vì sao gấp hơn so với bản chép.** Junction trỏ thẳng về bản gốc, nên một sửa đổi ngoài phiếu có hiệu lực ngay ở mọi nơi dùng. Không có bước chép nào để chặn lại.
- **Lợi ích đo được.** Số lần lệch phát hiện trước đồng bộ, số skill có mã khớp phiếu, thời gian một lần kiểm. Mục tiêu là mọi skill trong danh sách đồng bộ đều có mã và phiếu. Xem lại sau 30 ngày.
- **Thời gian chạy.** Đo trên dữ liệu giả gồm 40 skill, 400 tệp, máy Windows: khoảng 0,3 giây cho một lần `kiem`.

## 4. Thiết kế chi tiết

### Bản kê

Một tệp JSON đặt ngoài các thư mục skill, được git theo dõi. Mỗi skill có mã chung, danh sách tệp và mã phiếu đã duyệt.

```json
{
 "luoc_do": "mo-xe-repo/skill/v1",
 "skill": {
  "ten-skill": {
   "ma": "<SHA-256 của lược đồ và danh sách tệp>",
   "phieu": "<mã phiếu>",
   "tep": [["SKILL.md", 1234, "<SHA-256>"]]
  }
 }
}
```

Script chỉ nhận đúng dạng do nó ghi ra. Sửa tay, khóa trùng, hàng trùng, sai thứ tự, sai kiểu dữ liệu hoặc đổi kiểu xuống dòng đều làm nó dừng với mã 2.

### Hai lệnh

```text
python -I scripts/kiem_skill.py kiem <gốc-skill> --ban-ke <tệp.json>
python -I scripts/kiem_skill.py lap  <gốc-skill> --ban-ke <tệp.json> --phieu <mã> --skill <tên>
0  đạt
1  có lỗi, mỗi lỗi một dòng gồm mã lỗi, skill, tệp
2  không kiểm được: sai gốc, không có skill, bản kê hỏng, tệp đổi khi đang đọc
```

`kiem` không ghi gì. `lap` chỉ ghi khi nội dung không còn lỗi và **chỉ các skill được nêu là có đổi**. Nếu một skill khác cũng đổi, lệnh từ chối và nêu tên. Nhờ vậy không thể lập lại bản kê để hợp thức hóa một sửa đổi chưa ai xem. Lần đầu, khi chưa có bản kê, `lap` ghi tất cả.

### Các phép kiểm

| Mã lỗi | Bắt gì |
|---|---|
| `ban-ke` | Tệp thêm, mất, sửa; skill mới hoặc biến mất |
| `ngoai-phieu` | Khi `lap`: skill đổi mà không được nêu, hoặc được nêu mà không đổi |
| `ky-tu-an` | Ký tự ẩn trong mọi tệp chữ và trong tên tệp. Xét theo phân loại Unicode chứ không theo danh sách mã; emoji ghép đúng cách, ba cờ vùng chuẩn và chữ Việt tổ hợp vẫn qua |
| `utf-8` | Tệp chữ không phải UTF-8 |
| `frontmatter` | Thiếu dấu mở hoặc đóng, thiếu hay trùng khóa, `name` khác tên thư mục, quá 64 và 1.024 ký tự ([specification.mdx:59–94](https://github.com/agentskills/agentskills/blob/83021e2be457a9b6679148719c1f6074f0ad975e/docs/specification.mdx#L59-L94)), dấu hai chấm không đặt trong nháy |
| `lien-ket` | Liên kết Markdown tới tệp không có, sai hoa thường, hoặc ra ngoài skill. Giao thức chỉ nhận http, https, mailto |
| `lien-ket-tuong-trung` | Symlink hoặc junction bên trong gốc skill |
| `git-trong-skill`, `bo-dem` | Thư mục `.git` bên trong skill; tệp không phải `.pyc` nằm trong `__pycache__` |
| `long-nhau`, `ten-tep` | Skill nằm trong skill khác, tên `skill.md` viết thường |

### Khai báo bị bỏ qua im lặng

Claude Code bỏ qua trường lạ mà không báo lỗi, nên gõ sai một tên trường là mất tác dụng mà không ai biết. `kiem` và `lap` đọc phần khai báo đầu tệp của skill, và của tệp `.md` trong `commands`, `agents`, `rules` nằm ngay dưới gốc. Không đọc nội dung hay câu lệnh.

| Mã | Mức | Bắt gì |
|---|---|---|
| `truong-la` | NHẮC | Trường không có trong tài liệu cho đúng loại tệp, kèm tên gần giống nếu có |
| `kich-hoat-chet` | LỖI | `disable-model-invocation` bật và `user-invocable` tắt, nên không ai gọi được |
| `mo-toang` | NHẮC | `allowed-tools` có đúng một trong bốn dạng `Bash`, `Bash(*)`, `Write(*)`, `Edit(*)` |
| `khong-doc-duoc` | NHẮC | Khai báo viết theo dạng script không đọc chắc được. Không đoán |

Danh sách trường lấy từ tài liệu chính thức, đọc ngày 22/12/2026, khi máy chạy Claude Code 2.1.354: [skill và command](https://code.claude.com/docs/en/skills#frontmatter-reference), [agent](https://code.claude.com/docs/en/sub-agents#frontmatter-reference), [rule](https://code.claude.com/docs/en/memory#rule-frontmatter-reference). Tài liệu đổi thì phải sửa bảng `TRUONG` trong script. NHẮC không đổi mã thoát.

`do-mo-ta <gốc-skill>` cộng số ký tự `description` và `when_to_use` của các skill mà Claude tự gọi được, rồi nêu năm skill dài nhất. Lệnh chỉ đo, không có ngưỡng. Skill gọi tay không được cộng vì mô tả của nó không vào ngữ cảnh. Thư mục ẩn được ghi riêng. Skill không đọc được hoặc nằm sau liên kết thì được nêu tên, và mã thoát là 2 vì tổng chưa đủ. Mô tả viết bằng khối `|` hoặc `>` chỉ được đo khi là một đoạn liền, thụt lề đều, không có dòng trống hay chú thích; số đo không tính dấu xuống dòng cuối khối.

### Chạy trên máy, vì kho riêng tư không có Actions

| Lúc chạy | Lệnh | Khi trượt |
|---|---|---|
| Đầu script đồng bộ, trước khi tạo hay sửa junction | `kiem` | Dừng đồng bộ, in lỗi, không đụng nơi dùng |
| Khi thực hiện một phiếu đã duyệt, sau khi sửa bản gốc | `lap` với mã phiếu và tên skill, rồi ghi mã in ra vào phiếu | Không cập nhật bản kê |
| Hook `pre-push` của kho | `kiem` | Không đẩy |
| Khi mở phiên làm việc với kho hoặc rà sức khỏe kho | `kiem` | Báo chủ dự án, chưa tự sửa |

Dòng cuối cần thiết vì junction làm sửa đổi có hiệu lực trước cả lần đồng bộ kế tiếp. Nội dung hook gợi ý:

```sh
#!/bin/sh
exec python -I <đường-dẫn-tương-đối>/kiem_skill.py kiem <gốc-skill> --ban-ke <tệp.json>
```

Script được chép vào kho tri thức kèm commit nguồn. Mã băm tính trên byte thật, nên kho đích cần `.gitattributes` với `* text=auto eol=lf`, hoặc `-text` cho vùng skill, để bản tải về ở máy khác không lệch vì kiểu xuống dòng. Kho công khai nào có skill thì gọi cùng lệnh `kiem` trong GitHub Actions.

### Máy không bắt được gì

- **Ý đồ của nội dung.** Một câu lệnh xấu viết rõ ràng, có phiếu, vẫn đạt. Mã băm chỉ chứng minh nội dung không đổi kể từ lúc lập.
- **Người có quyền ghi cả skill lẫn bản kê.** Họ chạy `lap` với một mã phiếu bịa thì máy không biết. Người duyệt phải đối chiếu mã trong phiếu với bản kê, và soát phần thay đổi của bản kê trong git.
- **Hook bị bỏ qua.** Hook trên máy tắt được. Bước chặn chính là script đồng bộ.
- **Khoảng giữa hai lần chạy.** Sửa đổi qua junction có tác dụng cho tới lần kiểm kế tiếp.
- **Nội dung tệp `.pyc` trong `__pycache__`.** Không băm vì Python tự sinh ra khi chạy skill. Script in lưu ý để người dùng xóa, và chặn mọi thứ khác nằm ở đó.
- **Tệp ngoài thư mục skill** mà skill gọi tới, và nội dung tải từ mạng lúc chạy.
- **Biến trong liên kết.** `${CLAUDE_SKILL_DIR}/tệp.md` bị báo là liên kết hỏng vì script không thay biến.
- **Đường dẫn trong câu lệnh**, kể cả đường bắt đầu bằng `${CLAUDE_SKILL_DIR}`. Muốn xét đúng thì phải hiểu shell. Đã thử hai hướng ở [PR #7](https://github.com/DungHoang1985/mo-xe-repo/pull/7) rồi bỏ, vì cả hai đều để lọt đường ra ngoài skill. Người duyệt skill phải đọc câu lệnh.
- **Skill có chữ Ả Rập hoặc Ba Tư.** Ký tự định hướng và ký tự nối dùng hợp lệ ở đó vẫn bị báo là ẩn.
- **Trường viết đúng tên nhưng sai giá trị**, trừ cặp kích hoạt chết. Trường con, như trong `hooks` hay `metadata`, cũng không được xét.
- **YAML đầy đủ.** Script chỉ hiểu phần `name`, `description` và khóa cấp một. Chưa đối chiếu với bộ đọc thật của Claude Code.
- **Ký tự trông giống nhau**, như chữ a Latin và Kirin.

### Không nên làm

| Phần bỏ | Lý do |
|---|---|
| Dùng Action của dsh-skills-anywhere làm lớp chính | Không băm script, không chạy được ở kho riêng tư này, và cài gói npm lúc chạy ([action.yml:86–99](https://github.com/noteflowai/dsh-skills-anywhere/blob/59f82fc6d724d30007ecffe55d3b0f25d29dc34c/action.yml#L86-L99)) nên ghim commit của Action không ghim hết phụ thuộc |
| Tự động lập lại bản kê khi lệch | Xóa mất tín hiệu duy nhất cho biết có sửa ngoài phiếu |
| Danh sách cho phép ký tự ẩn | Chưa thấy nhu cầu trong skill tiếng Việt. Khi có thì xét từng trường hợp |
| Ký số bản kê | Khóa nằm cùng máy với người ghi nên thêm ít bảo vệ |
| Chép biên nhận nạp skill | Chính bản ghi nguồn đặt `permissions_enforced: false` ([load-receipt.ts:15](https://github.com/noteflowai/dsh-skills-anywhere/blob/59f82fc6d724d30007ecffe55d3b0f25d29dc34c/src/load-receipt.ts#L15)). Xét riêng sau |

## 5. Kế hoạch thực hiện

| Bước | Người thực hiện | Kết quả cần đạt | Giờ công |
|---|---|---|---|
| Chạy `lap` vào tệp tạm để xem lỗi hiện có | Codex medium | Danh sách lỗi nội dung, chưa sửa gì | 0,5 |
| Sửa lỗi nội dung qua phiếu | Codex medium, chủ dự án duyệt | `lap` lần đầu đạt | 1–3, tùy số lỗi |
| Gắn `kiem` vào script đồng bộ và hook | Codex medium | Đồng bộ dừng khi mã lệch | 1 |
| Thử trên máy thật | Antigravity | Sửa thử một script trong bản sao, đồng bộ phải dừng | 0,5 |

- **Ca đúng.** Skill có phụ lục, script, ảnh, emoji ghép, tệp PowerShell có BOM. Lập rồi kiểm phải đạt.
- **Ca cố ý sai.** Sửa script mà giữ `SKILL.md`, thêm hoặc xóa tệp, thêm hoặc mất skill, sửa ngoài phiếu, sửa tay bản kê, bản kê sai hàng, bản kê đặt trong skill, tệp đổi khi đang đọc, ký tự ẩn đủ nhóm trong nội dung và tên tệp, tệp UTF-16, mười lỗi frontmatter, liên kết hỏng và giao thức lạ, `.git` và tệp lạ trong bộ đệm, junction trên Windows và symlink trên Linux, sai gốc. Mỗi ca kiểm cả mã thoát lẫn dòng báo.
- **Kiểm chính phép thử.** Vô hiệu lần lượt từng nhánh trong bản sao tạm của script, mỗi lần bộ thử đều phải trượt. Lần thử gần nhất vô hiệu 17 nhánh của script này, bắt đủ.
- **Đo chặn nhầm.** Quét 405 skill thật đã cài trên một máy: ký tự ẩn chỉ bị báo ở một skill chuyên soát chữ Ả Rập, không emoji nào bị báo nhầm.
- **Cách lùi.** Bỏ lệnh gọi khỏi script đồng bộ và hook, giữ bản kê để đối chiếu. Đồng bộ trở lại như cũ vì công cụ không sửa skill.
- Tổng 3–5 giờ công. Phụ thuộc vào phiếu riêng của kho tri thức.

## 6. Rủi ro và điều cần chủ dự án quyết

- **Chặn nhầm lần đầu.** Skill cũ có thể có liên kết ra ngoài thư mục hoặc mô tả thiếu dấu nháy. Vì vậy bước đầu chỉ liệt kê, chưa chặn.
- **Trượt thì dừng cả lượt đồng bộ hay chỉ bỏ skill lỗi?** Đề nghị dừng cả lượt. Bỏ từng skill giữ được phần còn lại, nhưng dễ bị lờ đi.
- **Ai ghi mã vào phiếu?** Đề nghị người thực hiện chạy `lap`, còn người duyệt đối chiếu mã. Một người làm cả hai thì mất lớp kiểm chéo.
- **Lệch khi mở phiên.** Đề nghị chỉ báo, không tự gỡ junction, vì gỡ có thể làm hỏng phiên khác đang dùng.
