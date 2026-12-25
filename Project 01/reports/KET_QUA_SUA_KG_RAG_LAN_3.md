# Kết quả sửa Knowledge Graph và RAG/LLM lần 3

Đã sửa cả 5 quan hệ bị đánh dấu ở [lần 2](DANH_GIA_KG_RAG_LAN_2.md). Trên cùng 20 câu hỏi có đáp án, số câu Ollama trả lời đủ ý theo đánh giá của AI tăng từ **14 lên 20**. Độ trễ trung vị của Ollama trên Neo4j tăng từ **0,844 lên 1,228 giây**. Phép đo dùng lại câu hỏi đã giúp xác định lỗi, nên chỉ cho biết mức khắc phục trên bộ này.

## 1. Năm thay đổi trong đồ thị

| Dòng và đoạn nguồn | Lỗi cũ | Cách biểu diễn mới |
|---|---|---|
| 16 · [EVc75bd345a5](https://nhathuoclongchau.com.vn/benh/ha-duong-huyet-294.html) | Dùng khoảng thường gặp khi có triệu chứng làm tiêu chí chẩn đoán | `OBSERVED_AT` ghi nhận khoảng đo kèm triệu chứng. |
| 25 · [EV968c87ca6c](https://nhathuoclongchau.com.vn/benh/benh-tim-mach-599.html) | Xếp bệnh van tim vào nhóm yếu tố nguy cơ | Bệnh van tim → `IS_A` → Bệnh tim mạch. |
| 29 · [EV5680f5d088](https://nhathuoclongchau.com.vn/bai-viet/huong-dan-cach-doc-chi-so-duong-huyet-chinh-xac-va-don-gian-nhat.html) | Dùng mốc theo dõi làm tiêu chí chẩn đoán, mất thời điểm đo | `HAS_MONITORING_THRESHOLD` giữ rõ bối cảnh sau ăn. |
| 32 · [EVa5ec87a746](https://nhathuoclongchau.com.vn/bai-viet/khang-insulin-va-beo-phi-co-moi-lien-he-gi-doi-tuong-nao-de-mac-tieu-duong-do-beo-phi.html) | Suy ra nguy cơ tiểu đường chung từ câu chỉ nói về mối liên hệ | Kháng insulin → `ASSOCIATED_WITH` → Béo phì. Đoạn EV030ede0913 cùng nguồn đã mô tả riêng nguy cơ tuýp 2. |
| 42 · [EV8c67999570](https://nhathuoclongchau.com.vn/benh/benh-tieu-duong-289.html) | Gán hormone là yếu tố nguy cơ độc lập | Estrogen và progesterone trong thai kỳ → `AFFECTS_RECEPTOR` → Thụ thể insulin. |

Các sửa đổi được lưu trong [quy tắc hiệu chỉnh](../data/processed/kg_corrections.json) để áp dụng lại khi dựng kho. [Bảng đối chiếu 50 dòng](kg_round3_changes.csv) giữ nguyên điểm cũ, đánh dấu 45 dòng giữ nguyên và 5 dòng đã sửa. Lần 2 đạt 45/50. Việc sửa đúng 5 lỗi đã biết chưa cho phép ước lượng độ chính xác của 1.105 quan hệ còn hoạt động.

| Chỉ số | Trước | Sau |
|---|---:|---:|
| Thực thể | 837 | 839 |
| Quan hệ hoạt động | 1.105 | 1.105 |
| Loại quan hệ | 20 | 24 |
| Ngưỡng chẩn đoán | 47 | 45 |
| Đoạn bằng chứng | 1.105 | 1.105 |
| URL nguồn | 20 | 20 |

Trong 1.197 quan hệ ban đầu, 928 được giữ nguyên, 177 đã hiệu chỉnh và 92 vẫn cách ly. Sau khi dựng lại chỉ mục và cập nhật Neo4j, cả 1.105 quan hệ đều khớp với bản cục bộ về hai đầu, loại quan hệ và đường dẫn đến bằng chứng. Văn bản và URL nguồn được giữ nguyên. Cả 839 thực thể đều khớp, 5 chỉ mục hoạt động, vector có 384 chiều. Đây là kiểm tra đồng bộ dữ liệu. Việc xác nhận nội dung từng quan hệ cần đối chiếu với nguồn.

## 2. Chọn bằng chứng và giải thích

- [Tìm kiếm](../src/diabetes_lab/knowledge/search.py) và [nhận diện trọng tâm](../src/diabetes_lab/knowledge/focus.py) xét tên thương mại rút gọn, đúng cặp tương tác, chủ đề tác dụng phụ, bệnh cảnh, thực phẩm và thời điểm xét nghiệm. Ví dụ, câu 13 đã trỏ tới EVf97d1ed67f về dầu ô liu, tránh dùng mã của thực phẩm khác trong cùng danh sách.
- [Tạo câu trả lời](../src/diabetes_lab/agents/workflow.py) ưu tiên đoạn nêu lý do và điều kiện áp dụng. Khi cần giải thích, hệ thống có thể ghép hai đoạn bổ sung cho nhau. [Bộ kiểm tra bằng chứng](../src/diabetes_lab/agents/grounding.py) kiểm tra mã trích dẫn, số liệu và thông tin về thuốc. Đoạn mô tả biến cố có thể lược hàm lượng nếu vẫn giữ đúng sự kiện và ngữ cảnh. Hệ thống vẫn chặn hướng dẫn liều cá nhân.
- Khi kiểm tra lại câu có nhiều nguồn, hệ thống đối chiếu từng ý với mã EV tương ứng. Nếu phản hồi JSON bị cắt, [bộ gọi mô hình](../src/diabetes_lab/agents/language.py) tăng giới hạn cho lần thử lại và tiếp tục kiểm tra cấu trúc. Câu bổ sung `signs` đã chạy thành công sau sửa.

### Sáu câu từng thiếu ý hoặc sai trọng tâm

| Câu | Trước | Sau |
|---|---|---|
| 5 | Chỉ xác nhận cặp thuốc | Nêu tương tác, điều kiện và lý do theo [tài liệu Dorocron](https://nhathuoclongchau.com.vn/thuoc/dorocron-mr-30mg-domesco-2x30-20167.html). |
| 6 | Không tìm được bằng chứng về Dorocron và rượu | Nhận ra tên rút gọn và chọn đúng EV5f7c4d7baa. |
| 10 | Hỏi về nhiễm trùng nhưng trả lời về giảm thể tích | Chọn EV2874bee5cd đúng chủ đề trong [tài liệu Forxiga](https://nhathuoclongchau.com.vn/thuoc/forxiga-10mg-3713.html), lược hàm lượng. Câu trả lời xác nhận biến cố, chưa liệt kê mọi vị trí nhiễm trùng. |
| 15 | Chỉ kể tên biến chứng thần kinh | Dùng hai trích dẫn mô tả biểu hiện ở chân và rối loạn cảm giác. |
| 17 | Lẫn đoạn về tiểu đường vào câu hỏi tim mạch | Giữ đúng bệnh cảnh tim mạch. Cách giải thích về ít vận động còn gián tiếp. |
| 18 | Ghép thêm biểu hiện ở sản phụ | Chỉ giữ các biểu hiện thuộc chủ đề hạ đường huyết. |

## 3. Kết quả trên cùng bộ câu hỏi

So sánh [dữ liệu lần 2](../outputs/validation_v3/kg_round2/comparison.json) với [kết quả lần 3](../outputs/validation_v3/kg_round3/comparison.json) trên Neo4j, cùng mẫu từ khóa và mô hình `qwen2.5:3b`. Offline dùng bản tóm tắt trích từ nguồn. Ollama dùng mô hình chọn bằng chứng.

| Chỉ số | Offline trước | Offline sau | Ollama trước | Ollama sau |
|---|---:|---:|---:|---:|
| Truy xuất được đoạn có từ khóa mục tiêu | 19/20 | 20/20 | 19/20 | 20/20 |
| Có ít nhất một trích dẫn khớp | 17/20 | 20/20 | 18/20 | 20/20 |
| Trích dẫn đầu tiên khớp | 14/20 | 20/20 | 18/20 | 20/20 |
| Xử lý đúng câu kiểm soát | 4/4 | 4/4 | 4/4 | 4/4 |
| Trung vị thời gian trên 24 câu | 0,211 s | 0,205 s | 0,844 s | 1,228 s |

Khớp từ khóa chỉ đo độ liên quan của đoạn trích. AI đã đọc riêng câu trả lời Ollama trên Neo4j theo tiêu chí từng câu, gồm đúng trọng tâm, đủ ý, giữ điều kiện, nguồn phù hợp và không ghép sai bệnh cảnh. Kết quả từ **14 đạt, 4 một phần, 2 không đạt** lên **20 đạt**. Xem [câu hỏi, câu trả lời trước và sau cùng lý do chấm](rag_round3_before_after.csv). Bốn câu kiểm soát gồm ba trường hợp không đủ cơ sở hoặc ngoài phạm vi và một yêu cầu liều cá nhân. Các câu này được tính riêng.

Trên kho cục bộ, cả hai chế độ đều đạt 20/20 trích dẫn đầu tiên khớp và 4/4 câu kiểm soát. Trên 11 câu cũ dùng kiểm tra hồi quy ở Neo4j, cả hai giữ mức 11/11. Có 118 lượt chạy sau sửa gồm 24 câu × 2 kho × 2 chế độ và 11 câu × 2 chế độ. Tất cả có nhật ký tương ứng, không ghi nhận lỗi thực thi hoặc phải chuyển sang trả lời dự phòng. Số lần gọi Ollama trên 24 câu Neo4j tăng từ 61 lên 64, không dùng bộ nhớ đệm. Thời gian đo có thể chịu ảnh hưởng của tác vụ chạy đồng thời.

Bộ 118 lượt được ghi trước khi chỉnh riêng bước thử lại của bộ kiểm tra. Không lượt nào trong bộ này cần vòng sửa câu trả lời. Sau khi chỉnh, đã chạy lại bộ kiểm thử tự động, bộ đa tác tử và 8 câu bổ sung dưới đây.

## 4. Kiểm thử toàn hệ thống sau thay đổi cuối

| Bộ kiểm thử | Kết quả |
|---|---|
| pytest với Neo4j | 178 đạt, 0 lỗi |
| pytest với kho cục bộ | 177 đạt, 0 lỗi, bỏ qua 1 kiểm thử tích hợp Neo4j đã đạt ở lượt trên |
| 24 tình huống đa tác tử × 2 chế độ trên Neo4j | Cả trước và sau đều đúng luồng xử lý, đúng lựa chọn mô hình, bảo toàn số liệu và có nhật ký ở 24/24 ca mỗi chế độ. |
| 8 câu bổ sung với Ollama | Cả trước và sau đều có 6 câu trả lời dựa trên bằng chứng và 2 câu từ chối do ngoài phạm vi hoặc thiếu cơ sở. Lượt cuối không còn lỗi JSON ở câu về triệu chứng. |

Ở mỗi lượt 24 tình huống đa tác tử, 22 ca thành công và 2 ca trả lỗi đầu vào đúng dự kiến (`missing_bmi`, `missing_many`). Không ghi nhận lỗi dịch vụ, lỗi cấu trúc dữ liệu, vi phạm quy tắc về liều hoặc chẩn đoán. Số lượt sửa bản nháp của Ollama tăng từ 0 lên 7, số lần gọi mô hình tăng từ 45 lên 52. Mọi ca đều hoàn tất mà không cần chuyển sang phương án trích xuất dự phòng.

Xem [kết quả pytest](../outputs/validation_v3/kg_round3/tests.json), [đối chiếu đa tác tử và câu bổ sung](../outputs/validation_v3/kg_round3/mas_comparison.json), [kiểm thử lựa chọn bằng chứng](../tests/test_round3_evidence.py) và [kiểm thử Ollama](../tests/test_ollama.py).

## 5. Kiểm tra lại

Chạy từ thư mục `Project 01` trong PowerShell. Lệnh đầu chấm lại từ khóa từ dữ liệu chạy tạm đã lưu trên máy. Lệnh thứ hai gọi lại các dịch vụ và cập nhật dữ liệu chạy tạm của lần 3. Các nhãn AI trong CSV không tự cập nhật. Hai lệnh pytest sau kiểm tra lần lượt từng cấu hình.

```powershell
.\.venv\Scripts\python.exe tools/evaluate_kg_round2.py --current --score-only
.\.venv\Scripts\python.exe tools/evaluate_kg_round2.py --current
$env:GRAPH_STORE = 'neo4j'
.\.venv\Scripts\python.exe -m pytest -q
$env:GRAPH_STORE = 'local'
.\.venv\Scripts\python.exe -m pytest -q
```

**Giới hạn đánh giá.** Bộ câu hỏi này đã được dùng để sửa lỗi. Điểm do AI chấm dựa trên tài liệu trong kho, chưa được chuyên gia y tế xác nhận độc lập. Cần một bộ câu hỏi mới chưa dùng để chỉnh hệ thống để đo khả năng trả lời ngoài các trường hợp đã biết.
