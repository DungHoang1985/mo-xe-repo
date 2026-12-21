# Đo xem Claude Code có gọi đúng skill khi mô tả bị cắt

**Đề xuất giữ bộ thử hiện có và học ba kỹ thuật của SkillEvaluator** gồm khai báo kỳ vọng theo từng câu, tách trường hợp thiếu bằng chứng và so sánh các lượt chạy có cùng điều kiện. Câu hỏi trước mắt là mô tả còn đủ để chọn đúng skill hay không. Câu hỏi skill có giúp làm việc tốt hơn cần một phép thử khác.

## 1. Nguồn

Đọc tĩnh [NVIDIA/SkillEvaluator](https://github.com/NVIDIA/SkillEvaluator/tree/8362686dd6f268744a2ba0f969ecc4833aa70614) tại commit `8362686dd6f268744a2ba0f969ecc4833aa70614` ngày 21/12/2026. Không cài đặt hoặc chạy mã nguồn. Các đường dẫn ở mục 2 tính từ gốc commit này.

| Thông tin bản tin | Đối chiếu với nguồn gốc |
|---|---|
| 5.069 sao | [Kho GitHub](https://github.com/NVIDIA/SkillEvaluator) ghi 5.082 khi truy vấn ngày 21/12, tăng 13 so với con số được nêu. Thiếu ảnh chụp cùng thời điểm để kết luận bản tin sai. |
| v1.5.0 ngày 16/12 | [Bản phát hành](https://github.com/NVIDIA/SkillEvaluator/releases/tag/v1.5.0) công bố ngày 16/12/2026 lúc 03:46:58 UTC. Mã đọc là đầu nhánh tại lúc tải, không giả định trùng tag. |
| Apache-2.0 | Khớp [LICENSE](https://github.com/NVIDIA/SkillEvaluator/blob/8362686dd6f268744a2ba0f969ecc4833aa70614/LICENSE#L4-L6) và `pyproject.toml:45-47`. Thiết kế chỉ học ý tưởng. Nếu sau này dùng lại mã, rà phạm vi từng tệp và thành phần bên thứ ba, kèm giấy phép, giữ thông báo liên quan và ghi rõ phần sửa theo điều 4. |

## 2. Kỹ thuật lấy về

**Kiểm tra khả năng được nhìn thấy trước khi đo kích hoạt.** `README.md:235-238` phân biệt kiểm cấu trúc và khả năng nạp (Tier 1), tìm trùng lặp (Tier 2) và chạy tác tử thật (Tier 3). Kiểm khả năng nạp không tốn lượt mô hình. Ở Tier 3, `src/skillevaluator/tier3/harbor/adapter.py:478` liệt kê cả `SKILL.md` và `skill.md`. Riêng Claude Code trên Linux với hệ tệp phân biệt hoa thường bỏ qua tên viết thường theo `src/skillevaluator/harness/profiles/claude-code.yaml:23`. Hồ sơ Claude Code ở `src/skillevaluator/harness/profiles/claude-code.yaml:5-18` kiểm thư mục cài, ngưỡng 1.536 ký tự và ngân sách chung của danh sách. Đây là dự báo tĩnh. Không dùng ngưỡng đó thay cho độ dài mô tả thực tế phiên nhận được.

**Khai báo ca thử và cố định điều kiện.** `src/skillevaluator/tier3/evals_spec.py:83-102` và `src/skillevaluator/tier3/evals_spec.py:333-334` mô tả dạng Agent Skills với id, prompt, expected_output và các khẳng định có thể kiểm. Câu hỏi tự nhiên giúp so cùng nhiệm vụ khi có và không có skill. Với bài toán định tuyến, chỉ cần gắn nhãn có nên gọi skill đích và tách câu thăm dò chưa có đáp án.

**Chọn đúng bằng chứng.** `src/skillevaluator/tier3/eval_core/checks.py:14378-14495` xét bốn nguồn bằng chứng gồm công cụ Skill của Claude Code, đọc trực tiếp SKILL.md, đọc qua shell như `cat SKILL.md` và kết quả công cụ. Nhánh cuối yêu cầu dấu hiệu đọc tệp và kết quả chứa cả tên tệp lẫn tên skill khớp, có thể khớp gần đúng. Chỉ nhắc tên trong kết quả bất kỳ chưa đủ. Vì vậy điểm kích hoạt có thể khác số lượt gọi đúng tên. Ở `src/skillevaluator/tier3/eval_core/checks.py:15966-16028`, ca âm kiểm việc dùng nhầm, ca dương xét kích hoạt, chạy script, thứ tự và phục hồi lỗi. `src/skillevaluator/tier3/harbor/activation.py:21-82` lại loại ca âm khỏi tổng hợp kích hoạt và giữ trạng thái chưa biết. Muốn đo gọi nhầm phải báo riêng ca âm.

**Đối chứng theo câu.** `src/skillevaluator/evaluation/service.py:30-40` chuyển tùy chọn tới lệnh đánh giá. Nhánh Harbor ở `src/skillevaluator/tier3/commands.py:859-871` nhận tác tử, đối chứng, số lần thử và trần chi phí. Điểm tổng mặc định lấy trung bình đều năm chiều và bỏ chiều không áp dụng theo `src/skillevaluator/tier3/harbor/metrics.py:599-605`. So có và không có skill đo lợi ích cho nhiệm vụ. Để cô lập ảnh hưởng của cắt mô tả, cả hai bên của phép thử đề xuất đều cài skill.

**Tính chi phí trước khi chạy.** `docs/configuration.mdx:91-122` và `docs/configuration.mdx:137-178` liệt kê OpenAI, Anthropic, NVIDIA Build, AI/ML API, Bedrock và dịch vụ tương thích OpenAI. Ví dụ mặc định cho phần đánh giá có GPT-6.1 Sol, Claude Opus 5.5 và Nemotron 3.5 Lightning tùy nhà cung cấp. Mô hình tác tử có thể khác mô hình chấm. Claude Code cần giao thức Anthropic Messages khi dùng điểm cuối tùy chỉnh. Không suy ra quyền API từ gói Claude Pro.

Theo `docs/tier3-run-reference.mdx:196-232`, số lượt Tier 3 bằng số câu × tác tử × số lần lặp × số nhánh. Ví dụ 20 câu × 1 × 3 × 2 = 120 lượt có và không có skill. Mỗi lượt có thể gọi mô hình nhiều lần, thêm khâu tạo đề, chấm và chi phí môi trường nếu có. Bỏ đối chứng còn 60 lượt nhưng mất phép đo lợi ích. Không dừng ngay khi đạt lần đầu nếu mục tiêu là đo độ ổn định.

## 3. Nơi áp dụng và lợi ích

Áp dụng ở bộ thử định tuyến của kho skill dùng chung và báo cáo thí điểm 14 ngày.

| Thành phần | Quyết định | Cách xác nhận lợi ích |
|---|---|---|
| Bộ chạy tuần tự `claude -p` với Sonnet, mỗi câu ba lần | Giữ giới hạn hai lượt tương tác cho ca định tuyến và môi trường tạm. Giữ bộ đầy đủ và bộ bị cắt hiện có. | Chấm lại dữ liệu cũ không cần Claude. Đối chiếu từng dòng và giải thích mọi chênh lệch. |
| Các câu nằm trong mã chạy, kết quả được nối tiếp theo mã câu và lần lặp | Tách dữ liệu khỏi bộ chạy, bổ sung phiên bản mô tả và điều kiện chạy vào khóa. | Không dùng nhầm kết quả cũ sau khi sửa mô tả. Mỗi cặp chênh lệch truy được về một câu. |
| Bộ đếm phiên JSONL | Giữ lọc phiên tạm, ngày, tiền tố plugin và trạng thái mô tả đầu phiên. Thêm báo cáo tỷ lệ thiếu bằng chứng. | Không biến phiên thiếu mô tả thành lượt bỏ sót. Không tốn Claude trong 14 ngày quan sát. |

Mốc so sánh là `claude-sonnet-5-5`. Bộ cắt cũ chỉ bao phủ một phần danh mục. Khi bổ sung skill vào thí điểm, phải dựng cặp riêng cho chính skill đó. Mục tiêu nghiệm thu là không có lượt thiếu bằng chứng bị chấm âm thầm và không có lượt trùng trong mẫu số. Chưa đặt mục tiêu tăng tỷ lệ gọi đúng trước khi đo nền theo từng nhóm câu.

## 4. Thiết kế chi tiết

Các tên tệp dưới đây thuộc dự án đích. Chỉ lưu dữ liệu thử và nhật ký trong vùng riêng của dự án.

1. **Chuẩn bị.** Thêm `kiem/ca_goi.jsonl` gồm mã câu, nhóm, câu hỏi, tên đích, nhãn nên gọi (đúng, sai hoặc chưa chấm) và các biến thể cần chạy. Tách câu tự nhiên khỏi câu chứa từ khóa. Loại mã trùng, khóa trước danh sách câu dùng để xét. Không đưa tên skill vào câu để gợi ý đáp án.
2. **Tạo hai điều kiện.** Sửa `kiem/tao_mau.py` để dựng hai thư mục tạm từ cùng danh mục. Giữ tên, nội dung, quyền và các skill cạnh tranh như nhau, chỉ thay mô tả đích. Bộ cắt cũ mô phỏng mức thấp trong khoảng 207–248 ký tự quan sát ở các phiên thật ngày 19–21/12/2026. Giữ cách dựng đó để so sánh, lấy 207 ký tự đầu cộng dấu … thành 208 ký tự và ghi riêng độ dài thực đo. Nếu mô tả không dài hơn 208 ký tự thì loại khỏi bộ thử cắt ngay khi lập danh sách. Chỉ để một bản đích hoạt động. Nếu phải đổi tên bản sao, dùng cùng tên cho cả hai nhánh và tắt bản gốc. Không gộp với phép so cũ khác tên.
3. **Chạy.** Mở rộng `kiem/thu_goi2.py` với lệnh đề xuất `python kiem/thu_goi2.py --bo nho --bien-the du,cat --lap 3 --tran 12`. In số lượt dự kiến trước khi gọi. Chạy phiên mới, xen kẽ thứ tự đủ và cắt giữa các lần. Giữ giới hạn công cụ và bỏ thư mục tạm sau khi đọc bằng chứng. Tính cả lần thử lại vào trần, hết trần thì lưu phần thiếu và dừng.
4. **Ghi nhận.** Thêm `kiem/luot.jsonl` lưu mã đợt, mã câu, lần lặp, biến thể, mô hình thực, phiên bản CLI, mã băm bộ câu, cấu hình và danh mục, trạng thái mô tả, danh sách công cụ đã gọi, lý do kết thúc và số lần thử. Khóa tiếp tục gồm toàn bộ điều kiện trên trước trường trạng thái. Mỗi lần thử có số thứ tự riêng. Chỉ lấy lần hợp lệ đầu tiên cho một khóa, không thử lại vì đáp án sai.
5. **Xác minh điều kiện.** Bộ chạy hiện dùng luồng JSON và tắt lưu phiên. Trước khi mở rộng, thử xem luồng có cung cấp danh sách skill ban đầu hay không. Nếu thiếu, thử chế độ lưu phiên tạm riêng được duyệt, ghép theo mã phiên, đọc `skill_listing` ban đầu rồi xóa bản thô. So văn bản mô tả đích với bản dự kiến, chỉ giữ trạng thái và độ dài. Nếu không xác minh được, ghi chưa biết và dừng so sánh. Không coi nội dung tệp trên đĩa là bằng chứng mô hình đã thấy.
6. **Chấm.** Thêm `kiem/cham_goi.py` đọc kết quả qua `python kiem/cham_goi.py --cap du,cat`. Chỉ nhận khối `tool_use` của trợ lý có tên Skill và `input.skill` trùng đích sau khi bỏ tiền tố plugin đã xác minh. Nếu trùng tên giữa các plugin thì yêu cầu đối chiếu tên đầy đủ. Mỗi lượt tính tối đa một lần cho đích. Gọi skill khác ghi cột riêng, kể cả khi đồng thời gọi đích.
7. **Theo dõi.** Giữ `kiem/dem_goi_skill.py` để thống kê phiên thật theo ngày. Xuất bảng gộp số phiên đủ, cắt, vắng và số lượt gọi từng nhóm. Không có nhãn ý định thì không suy ra gọi nhầm hay bỏ sót. Nếu hơn 30% phiên thuộc phạm vi thí điểm bị cắt hoặc vắng, hoặc không có phiên hợp lệ, ghi chưa đủ cơ sở kết luận. Giữ nguyên tiêu chí xét hiện hành của từng nhóm.

**Điều kiện xét thí điểm.** Ngày 14 là mốc sớm nhất. Theo hạn ghi trong phiếu thí điểm, cần ít nhất ba việc đủ điều kiện ở ba phiên khác nhau. Ghi cả việc không gọi skill. Ghép nhật ký công việc với sự kiện gọi theo phiên và khoảng thời gian của từng việc. Nếu không gán được sự kiện cho đúng việc thì chuyển sang rà riêng. Loại phiên cắt hoặc vắng khỏi phép tính tỷ lệ gọi đúng, vẫn tính chúng khi kiểm ngưỡng 30%. Thiếu mẫu thì chưa kết luận.

Trong các việc đủ điều kiện có mô tả đầy đủ, tỷ lệ có gọi phải từ 70%, người dùng đánh giá dùng được ít nhất ba việc và không có lần gọi nhầm khiến họ phải sửa. So ba việc viết mô tả với cách làm đối chứng, nếu kém ít nhất hai việc thì gỡ theo quy định thí điểm. Báo cáo ghép cặp chỉ dùng để tìm nguyên nhân, không thay các tiêu chí này.

### Cách đọc báo cáo

Giữ báo cáo lịch sử tách khỏi báo cáo ghép cặp mới. Bản ghi cũ có thể dùng để kiểm lại phép đếm lời gọi từ danh sách đã trích, nhưng thiếu bằng chứng về mô tả thì không dùng làm đối chứng mới. Khi ghép cặp, kiểm thêm mã băm danh mục sau khi loại riêng trường mô tả đích để phát hiện thay đổi ngoài dự kiến.

| Nhãn câu | Có gọi đích | Không gọi đích |
|---|---|---|
| Nên gọi | Gọi đúng | Bỏ sót |
| Không nên gọi | Gọi nhầm | Tránh gọi đúng |
| Chưa chấm | Chỉ ghi nhận | Chỉ ghi nhận |

Chấp nhận dừng do `error_max_turns` ở đúng giới hạn đã định nếu luồng sự kiện đầy đủ đến điểm dừng. Chỉ đo hành vi trong cửa sổ đó. Lỗi dịch vụ, thiếu kết quả cuối, dữ liệu hỏng hoặc mô tả sai điều kiện được ghi riêng, không tính đạt. Nếu thiếu lượt theo kế hoạch thì báo chưa đủ mẫu để xét.

Tỷ lệ gọi đúng và bỏ sót cùng chia cho số lượt dương hợp lệ. Tỷ lệ gọi nhầm chia cho số lượt âm hợp lệ. Mẫu số bằng 0 thì ghi chưa đo. So đủ với cắt chỉ trên cặp cùng câu, lần lặp, mô hình, phiên bản và cấu hình ngoài phần mô tả. Báo số cặp đủ, số bị loại, số chuyển từ đúng sang sai và ngược lại, cùng chênh lệch điểm phần trăm (cắt trừ đủ). Không diễn giải ba lần lặp cùng câu như ba người dùng độc lập.

### Khi nào cần sửa mô tả?

Chốt trước khi chạy bộ chính thức các câu và ngưỡng sau cho từng skill. Đây là ngưỡng đề xuất để mở việc sửa, không phải kiểm định thống kê. Bộ thăm dò hai câu chỉ kiểm cách đo.

1. Cần ít nhất hai câu dương và hai câu âm khác nhau cho mỗi skill. Mỗi câu đã chọn phải có đủ ba cặp hợp lệ. Thiếu thì ghi **chưa kết luận**, nêu câu cần bổ sung.
2. Đánh dấu một câu bị ảnh hưởng nếu ít nhất hai trong ba cặp chuyển từ đúng ở bản đủ sang sai ở bản cắt. Với câu dương, đó là gọi đúng chuyển thành bỏ sót. Với câu âm, đó là tránh gọi chuyển thành gọi nhầm.
3. **Đề nghị sửa** nếu ít nhất hai câu dương hoặc ít nhất hai câu âm bị ảnh hưởng. Đưa tín hiệu nên gọi hoặc điều kiện loại trừ tương ứng lên đầu mô tả, rồi thử lại cùng bộ câu trước khi đề nghị phát hành. Các trường hợp đủ mẫu còn lại **giữ mô tả** và ghi riêng câu bất ổn. Nếu cả hai bản cùng sai thì rà lại định tuyến riêng, chưa quy lỗi cho việc cắt.

Ca kiểm ranh giới dùng dữ liệu giả. Một câu dương chuyển sai cả ba lần và câu dương thứ hai chỉ chuyển sai một lần thì giữ. Đổi câu thứ hai thành hai lần thì đề nghị sửa. Xóa một cặp thì phải trả về chưa kết luận. Giữ nguyên các câu âm đều đúng trong cả ba ca.

## 5. Kế hoạch thực hiện

| Bước tại dự án đích | Người làm | Kết quả và công sức dự kiến |
|---|---|---|
| Chuẩn hóa bộ câu | Muse gợi ý câu giả lập, Codex medium đối chiếu nhãn riêng | Bộ câu có phiên bản và nhóm đối chứng, 1–2 giờ |
| Tách bộ chạy và chấm lại | Codex medium | Đọc được dữ liệu cũ, ghi rõ trường thiếu, kiểm thử tự động, 3–4 giờ |
| Kiểm tra trên máy đích | Antigravity | Xác minh danh sách thực nhận, cô lập phiên tạm, đối chiếu báo cáo, 1–2 giờ |
| Xét sau ít nhất 14 ngày | Codex medium | So nền, báo phần chưa đo, quyết định giữ hay sửa mô tả, 1 giờ |

Tổng 6–9 giờ công, chưa tính thời gian chờ hạn mức. Chạy các ca giả trong CI dự án đích, không gọi Claude hay đưa dữ liệu thật lên CI.

- **Ca đúng.** Một câu dương gọi đích hai lần trong một lượt vẫn chỉ ghi một lượt đúng. Một câu âm không gọi đích ghi một lượt tránh gọi đúng.
- **Ca cố ý sai.** Thay lời gọi bằng câu nhắc tên hoặc thao tác đọc SKILL.md phải làm câu dương thành bỏ sót. Chèn lời gọi vào câu âm phải tăng số gọi nhầm. Đổi mô tả mà dùng lại kết quả cũ phải bị từ chối. Làm mất danh sách đầu phiên hoặc chèn lỗi mạng phải giảm số cặp hợp lệ. Tạo 3 rồi 4 phiên cắt trong 10 phiên để kiểm ranh giới 30%.
- **Cách lùi.** Chạy song song hai cách chấm trên cùng bản ghi, không nhân đôi lượt Claude. Nếu kết quả lệch chưa giải thích được, tắt chế độ mới, dùng lại bộ chạy và bộ đếm cũ. Không thay bản skill đang phát hành.

### Ngân sách Claude và lịch chạy

Trước 25/12, khi hạn mức thấp, chỉ dựng ca giả và chấm lại ngoại tuyến, **0 lượt Claude**. Từ 25/12 với gói Pro, kiểm tra phần hạn mức còn lại trước mỗi đợt. Một lượt dưới đây là một lần khởi chạy CLI, không phải một yêu cầu mô hình hay một mức phí cố định.

- Thăm dò một câu dương và một câu âm ở hai điều kiện, mỗi câu ba lần, tối đa **12 lượt**. Dùng lượt đầu để kiểm bằng chứng, dừng ngay nếu không đọc được danh sách. Đây chỉ là kiểm tra cách đo.
- Với 20 câu chạy đủ và cắt, cần **120 lượt** cho một mô hình nếu chạy mới cả hai nhánh. Khi sửa mô tả, chỉ chạy lại nhóm chịu ảnh hưởng và kiểm lại điều kiện ghép cặp. Không tự chạy hằng ngày.
- Khi xét sau ít nhất 14 ngày, bộ chính 39 câu × 3 = **117 lượt**. Nếu 20 câu của bộ cắt đã có đủ 60 lượt bản đủ trong bộ chính cùng đợt, chỉ chạy thêm 60 lượt bản cắt, tổng **177 lượt**. Chỉ dùng lại khi từng khóa bản đủ ở bước 4 trùng khớp, có bằng chứng mô tả thực nhận và thỏa điều kiện ghép cặp ở mục 4. Nếu không dùng lại được lượt nào, tổng là **237 lượt** (117 + 120). Với k lượt đủ dùng lại được, tổng là 237 − k, trước khi thử lại.
- Năm câu người dùng bổ sung cần thêm 15 lượt quan sát. Nếu phải so thêm mô hình mặc định mới, tính riêng cùng số lượt cho mô hình đó. Thiếu hạn mức thì hoãn kết luận, không hạ số lần lặp để đạt ngưỡng.

## 6. Rủi ro và điều cần chủ dự án quyết

- **Sai điều kiện thử.** Danh mục lớn có thể khiến cả bản đủ bị cắt. Chỉ xác nhận cặp sau khi thấy đúng hai mô tả. Mô phỏng một độ dài chưa đại diện cho mọi phiên thật.
- **Riêng tư.** Lưu phiên tạm có thể giữ lại câu hỏi và dữ liệu ngoài ý muốn. Cần quyết định có cho phép lưu ngắn hạn trong vùng riêng nếu luồng trực tiếp thiếu bằng chứng hay dừng ở báo cáo ngoại tuyến.
- **Hạn mức.** Đề nghị duyệt trần thăm dò 12 lượt sau 25/12, sau đó xét riêng ngân sách khi đủ điều kiện xét. Không tự chuyển sang API có tính phí.
- **Phạm vi.** Đề nghị hoãn chạy toàn bộ SkillEvaluator. Khi cần đo chất lượng sản phẩm đầu ra, lập đợt riêng với đáp án, tiêu chí chấm độc lập và đối chứng không cài skill.
