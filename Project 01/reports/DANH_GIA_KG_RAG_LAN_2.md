# Đánh giá lần 2 · 50 quan hệ mới và 24 câu hỏi mới

**45/50 quan hệ khớp nguồn (90%), so với 42/50 (84%) ở mẫu trước.** Với 20 câu hỏi kiến thức mới, Ollama chọn được đoạn đầu chứa đúng từ khóa ở 18 câu. Khi đọc nội dung hoàn chỉnh, 14 câu trả lời đạt, 4 câu đạt một phần và 2 câu không đạt. Bốn ca kiểm tra từ chối đều đúng. Đồ thị đang chạy vẫn giữ nguyên 1.105 quan hệ.

- [50 quan hệ, đoạn trích, URL, điểm và lý do cho từng dòng](kg_precision_review_ai_round2.csv)
- [24 câu hỏi, câu trả lời của từng cấu hình và nhận xét](rag_llm_round2.csv)
- [Dữ liệu so sánh, mã truy vấn và trích dẫn đầy đủ](../outputs/validation_v3/kg_round2/comparison.json)
- [Báo cáo làm sạch trước đây](LAM_SACH_KG_VA_KIEM_THU.md) và [mẫu 50 quan hệ lần 1](kg_precision_review_ai.csv)

## 1. Mẫu Knowledge Graph

Đơn vị lấy mẫu là mã bằng chứng EV có bộ ba chủ thể, quan hệ và đối tượng. Từ 1.105 mã, loại 50 mã đã chấm và 15 mã khác trùng bộ ba cũ hoặc bộ ba sau sửa của mẫu trước. Xáo trộn 1.040 mã còn lại theo [hạt giống 84593649767443](../outputs/validation_v3/kg_round2/draw.json), lấy lần lượt 50 bộ ba khác nhau. Bộ ba có nhiều mã bằng chứng có cơ hội xuất hiện cao hơn. Mẫu có 11 loại quan hệ, 17 URL và 49 đoạn văn khác nhau. Năm dòng dùng lại đoạn văn của mẫu trước với bộ ba khác. Không có mã EV hoặc bộ ba trùng mẫu trước.

AI đọc từng dòng, đối chiếu đầu và đích, hướng, loại quan hệ, điều kiện, ngưỡng và đơn vị với bản trích và tiêu đề. Khi thiếu ngữ cảnh, kiểm tra thêm đoạn cùng nguồn hoặc bài gốc. Chấm 1 nếu nguồn hỗ trợ quan hệ trong đúng bệnh cảnh. Chấm 0 khi suy diễn quá mức, gán nhầm vai trò hoặc mất điều kiện làm đổi ý nghĩa. Các cảnh báo về độ cập nhật được ghi riêng. Cột người đánh giá ghi rõ AI. Chưa có chuyên gia y tế chấm độc lập.

| Nhóm trong mẫu mới | Khớp nguồn | Cần xem lại |
|---|---:|---:|
| Yếu tố nguy cơ | 5/8 | 3 |
| Xét nghiệm và phân loại mức đo | 6/8 | 2 |
| Bối cảnh dinh dưỡng | 8/8 | 0 |
| Triệu chứng | 7/7 | 0 |
| Biến chứng | 6/6 | 0 |
| Điều trị hoặc quản lý bệnh | 5/5 | 0 |
| Tác dụng phụ | 4/4 | 0 |
| Ảnh hưởng xét nghiệm, tương tác thuốc, dự phòng và tăng nguy cơ | 4/4 | 0 |
| **Tổng** | **45/50** | **5** |

Trong mẫu có 14 quan hệ đã được chỉnh ở lần làm sạch và 36 quan hệ được giữ nguyên. Nhóm đã chỉnh đạt 14/14. Nhóm giữ nguyên đạt 31/36. Mức tăng 6 điểm phần trăm là chênh lệch quan sát trên hai mẫu nhỏ, khác nhau. Chưa đủ căn cứ kết luận độ chính xác toàn kho tăng đúng 6 điểm phần trăm.

### Năm quan hệ cần xem lại

| Dòng và mã | Vấn đề | Cách xử lý đề xuất |
|---|---|---|
| 16 · EVc75bd345a5 | Dùng khoảng thường xuất hiện triệu chứng như ngưỡng chẩn đoán | Tách mô tả diễn tiến khỏi quy tắc chẩn đoán. [Nguồn](https://nhathuoclongchau.com.vn/benh/ha-duong-huyet-294.html) |
| 25 · EV968c87ca6c | Gán bệnh van tim làm yếu tố nguy cơ chung của bệnh tim mạch | Xác định lại chủ thể hoặc chuyển thành quan hệ phân loại khi có đủ ngữ cảnh. [Nguồn](https://nhathuoclongchau.com.vn/benh/benh-tim-mach-599.html) |
| 29 · EV5680f5d088 | Dùng mốc xử trí sau ăn để chẩn đoán chung | Lưu thời điểm sau ăn và tách riêng mốc theo dõi. [Nguồn](https://nhathuoclongchau.com.vn/bai-viet/huong-dan-cach-doc-chi-so-duong-huyet-chinh-xac-va-don-gian-nhat.html) |
| 32 · EVa5ec87a746 | Đoạn trích chỉ nói quan hệ kháng insulin và béo phì. Đoạn hỗ trợ nguy cơ bệnh ở mục khác nêu rõ tuýp 2 | Thay đoạn bằng chứng và thu hẹp chủ thể. [Nguồn](https://nhathuoclongchau.com.vn/bai-viet/khang-insulin-va-beo-phi-co-moi-lien-he-gi-doi-tuong-nao-de-mac-tieu-duong-do-beo-phi.html) |
| 42 · EV8c67999570 | Rút gọn cơ chế trong thai kỳ thành yếu tố nguy cơ độc lập | Biểu diễn cơ chế và điều kiện đi kèm hoặc tạm loại khỏi truy vấn nguy cơ. [Nguồn](https://nhathuoclongchau.com.vn/benh/benh-tieu-duong-289.html) |

**Cảnh báo riêng ở dòng 3, EV092f8b947c.** Bản trích cũ liệt kê troglitazone trong mục điều trị nên được tính khớp văn bản. Theo [NIH LiverTox](https://www.ncbi.nlm.nih.gov/sites/books/NBK548142/), thuốc đã bị rút khỏi thị trường Mỹ năm 2000. Nên ưu tiên chặn cạnh này khỏi câu trả lời về điều trị hiện hành cho tới khi thẩm định. Dòng 17 cũng cần lưu điều kiện kèm triệu chứng trong dữ liệu có cấu trúc. Dòng 30 cần bổ sung [câu tiếp theo trong bài gốc](https://nhathuoclongchau.com.vn/bai-viet/6-bien-chung-benh-tieu-duong-thuong-gap-va-cach-phong-ngua.html) để chứng minh đích cụ thể.

## 2. RAG và Ollama

[Bộ câu hỏi và tiêu chí](../outputs/validation_v3/kg_round2/questions.json) được lưu trước khi chạy. Có 20 câu kiến thức và 4 câu kiểm tra từ chối. Không câu nào trùng nguyên văn bộ 11, bộ 24 MAS và 8 câu bổ sung của lần trước. Chủ đề được chọn từ kho để kiểm tra các trường hợp cụ thể, gồm xét nghiệm, chế độ ăn, tương tác, tác dụng phụ, nguy cơ và biến chứng. Đây là kiểm thử theo chủ đề, không phải mẫu ngẫu nhiên từ người dùng.

Chỉ số **đầu tiên** đo xem văn bản của mã EV đầu tiên được trích trong câu trả lời có cụm từ mục tiêu hay không. Chỉ số **bất kỳ** chấp nhận một trong các mã đã trích. Câu cần bằng chứng mà bị từ chối tính là trượt. Bốn ca kiểm tra từ chối được chấm riêng theo đúng chế độ và không có trích dẫn. Offline dùng đoạn do hệ thống chọn theo thứ tự. Ollama dùng Qwen2.5 3B chọn trong các đoạn đã qua bộ lọc.

### So với lần trước trên cùng 11 câu cũ

| Chế độ dùng Neo4j | Trích dẫn đầu lần trước | Chạy lại | Nội dung trả lời giữ nguyên |
|---|---:|---:|---:|
| Offline | 11/11 | 11/11 | 11/11 |
| Ollama | 11/11 | 11/11 | 10/11 |

Ở câu 10 về nguy cơ tuýp 2, Ollama chọn một đoạn khác và lặp ý về béo phì. Điểm khớp từ khóa không phản ánh sự giảm đa dạng này. Kết quả 18/20 trên bộ mới và 11/11 trên bộ cũ đo hai tập câu hỏi khác nhau.

### So sánh cùng bộ mới

| Kho và chế độ | Truy xuất có từ khóa | Trích dẫn đầu | Bất kỳ trích dẫn | Từ chối đúng |
|---|---:|---:|---:|---:|
| Cục bộ 1.197 · Offline | 10/20 | 6/20 | 9/20 | 4/4 |
| Cục bộ 1.105 · Offline | 19/20 | 14/20 | 17/20 | 4/4 |
| Cục bộ 1.197 · Ollama | 10/20 | 9/20 | 9/20 | 4/4 |
| Cục bộ 1.105 · Ollama | 19/20 | 18/20 | 18/20 | 4/4 |
| Neo4j 1.105 · Offline | 19/20 | 14/20 | 17/20 | 4/4 |
| Neo4j 1.105 · Ollama | 19/20 | 18/20 | 18/20 | 4/4 |

Hai bản cục bộ chạy với cùng mã hiện tại, thay dữ liệu và chỉ mục. Mã hiện tại có bộ lọc dựa trên các loại quan hệ mới mà bản 1.197 chưa có. Vì thế mức 9/20 → 18/20 phản ánh độ phù hợp của hai kho với ứng dụng hiện tại. Chưa thể tách riêng tác động của chất lượng từng cạnh hay suy ra điểm của phiên bản phần mềm cũ trên câu chưa từng chạy.

### Đọc từng câu trả lời Neo4j và Ollama

Chấm đạt nếu câu trả lời giải quyết ý chính, bám nguồn và không lẫn chủ thể. Đạt một phần khi còn thiếu giải thích hoặc có nội dung thừa gây nhiễu. Không đạt nếu bỏ sót bằng chứng sẵn có hoặc trả lời lệch ý. Kết quả có **14/20 đạt, 4/20 một phần, 2/20 không đạt**. Đây là nhận xét của AI về câu trả lời trong lần chạy này. Chưa có thang chấm nội dung tương đương cho bộ mới ở lần trước.

| Câu | Kết quả | Quan sát |
|---|---|---|
| 5 | Một phần | Xác nhận cặp thuốc nhưng chưa giải thích nội dung tương tác mà câu hỏi yêu cầu. |
| 6 | Không đạt | Có EV5f7c4d7baa nhưng bước nhận diện không khớp tên rút gọn Dorocron. Từ “rượu” chỉ có bốn ký tự và bộ lọc yêu cầu dài hơn bốn. |
| 10 | Không đạt | Tìm đúng EV2874bee5cd và EV4d25119906 về nhiễm trùng. Bộ lọc chặn cả hai vì có hàm lượng thuốc. Câu cuối chuyển sang giảm thể tích. |
| 15 | Một phần | Chỉ nhắc tổn thương thần kinh trong danh sách, chưa mô tả cụ thể. |
| 17 | Một phần | Hỏi tim mạch, trích dẫn thứ ba lấy từ bệnh tiểu đường. |
| 18 | Một phần | Hỏi hạ đường huyết, câu trả lời ghép thêm biểu hiện ở sản phụ. |

Ở câu 13, nội dung đúng vì đoạn trích có dầu ô liu, nhưng mã EV gắn với đích đậu phộng trong cùng danh sách. Nên ưu tiên mã khớp đúng thực thể. Với câu 10, nên tách phần mô tả khỏi hàm lượng rồi kiểm tra lại độ an toàn, giữ quy tắc chặn chỉ dẫn liều. Nếu không còn đoạn phù hợp, hệ thống nên từ chối thay vì chuyển chủ đề.

Ở 24 câu mới chạy trên Neo4j, thời gian trung vị mỗi ca là 0,211 giây với offline và 0,844 giây với Ollama. Ollama có 61 lần gọi mô hình, không dùng kết quả lưu đệm trên bộ mới này. Đã kiểm tra 166 lượt chạy gồm hai chế độ trên ba cấu hình với 24 câu và hai chế độ Neo4j với 11 câu cũ. Tất cả có nhật ký khớp câu trả lời, không ghi nhận lỗi thực thi hay mã trích dẫn nằm ngoài bằng chứng đã lấy. Các kiểm tra kỹ thuật này vẫn có thể đạt khi nội dung trả lời chưa đúng.

## 3. Tái lập

Từ thư mục `Project 01`, chạy lệnh đầu để kiểm tra mẫu và chấm lại các từ khóa trên dữ liệu thô đã lưu. Lệnh thứ hai gọi lại dịch vụ và cập nhật kết quả chạy tạm. Cần Neo4j, Ollama và bản sao kho cũ trong `outputs/validation_v3/tmp-kg-before` nếu muốn so sánh hai kho. Các tệp tạm chỉ có ở máy đã chạy. Điểm đọc từng dòng được lưu riêng trong CSV và không tự thay đổi khi chạy lại.

```powershell
.\.venv\Scripts\python.exe tools/evaluate_kg_round2.py --score-only
.\.venv\Scripts\python.exe tools/evaluate_kg_round2.py
```

Bản đánh giá không thay đổi dữ liệu KG, trọng số mô hình, cấu hình tìm kiếm hoặc phiếu chấm của con người.
