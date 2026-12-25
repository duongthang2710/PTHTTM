# Đợt cải tiến cuối và đánh giá 50 câu hỏi mới

**Trên cùng bộ đề và cùng cấu hình cục bộ, số câu đủ ý tăng từ 26/44 lên 32/44, tương ứng 59,1% lên 72,7%.** Trên Neo4j, phiên bản hiện tại đạt 33/44 (75%), còn 3 câu một phần và 8 câu không đạt. Sáu câu kiểm soát đều đạt ở cả ba cấu hình. Xem [bảng đối chiếu 50 câu](DOI_CHIEU_50_CAU_LAN_5.md).

## 1. Đồ thị tri thức

Đã đối chiếu từng mã EV với [phiếu chấm lần 4](kg_precision_review_ai_round4.csv) và sửa đúng 9 bộ ba trong [bảng thay đổi](kg_round5_changes.csv). Giữ nguyên 1.105 mã EV, văn bản, tiêu đề, URL, xuất xứ và thuộc tính của bằng chứng. Có 842 thực thể so với 839 trước đó, 26 loại quan hệ so với 24, 20 URL và 45 ngưỡng xét nghiệm.

| Dòng lần 4 | Vấn đề | Thay đổi |
|---|---|---|
| 1, 21 | [Câu dẫn của danh sách nguy cơ](https://nhathuoclongchau.com.vn/benh/benh-tieu-duong-289.html) giới hạn ở tuýp 2. | Thu hẹp chủ thể cho hai cạnh về rối loạn đường huyết và tiền sử gia đình. |
| 6 | Cạnh chống chỉ định mất điều kiện của [tờ metformin](https://nhathuoclongchau.com.vn/thuoc/metformin-1000mg-stella-6x10-30260.html). | Tách thành hạn chế theo tài liệu sản phẩm, giữ điều kiện định lượng trong tên đích. |
| 13 | [Mục thận trọng của Dorocron](https://nhathuoclongchau.com.vn/thuoc/dorocron-mr-30mg-domesco-2x30-20167.html) liệt kê gan và thận trong cùng câu. | Bỏ suy diễn về mức độ nặng cho gan, giữ nội dung thay đổi dược động hoặc dược lực. |
| 25 | Thiếu giới hạn bệnh cơ tim [do đái tháo đường](https://nhathuoclongchau.com.vn/bai-viet/6-bien-chung-benh-tieu-duong-thuong-gap-va-cach-phong-ngua.html). | Giữ nguyên nguyên nhân trong tên chủ thể. |
| 38 | Chủ thể tim mạch quá rộng so với [mục dị tật bẩm sinh](https://nhathuoclongchau.com.vn/benh/benh-tim-mach-599.html). | Đặt chủ thể là dị tật tim bẩm sinh ở trẻ em. |
| 39 | [Đoạn về tập luyện](https://nhathuoclongchau.com.vn/bai-viet/bac-si-chi-ra-cac-nhom-thuoc-ha-duong-huyet-42130.html) nói về kiểm soát đường huyết. | Chuyển từ phòng bệnh sang quản lý bệnh, giữ phối hợp chế độ ăn. |
| 42 | Nhầm [nguyên nhân thứ phát](https://nhathuoclongchau.com.vn/benh/benh-tieu-duong-289.html) với yếu tố nguy cơ. | Tạo quan hệ HAS_POSSIBLE_CAUSE, giữ giới hạn một số bệnh lý nội khoa. |
| 49 | Đích chỉ ghi “Virus”. | Dùng điều kiện tiếp xúc với một số virus trong bản trích đã lưu, giữ mức độ có thể. |

Hai dòng 6 và 13 được giữ để truy nguyên. Bộ chọn bằng chứng loại hai dòng này khỏi câu trả lời tự động vì cần kiểm tra chuyên môn. Các đoạn tài liệu cũ không thay cho chỉ định hiện hành. Dòng 13 đã từng được sửa, nên tổng số quan hệ đã hiệu chỉnh tăng 8, từ 177 lên 185. Trong 1.197 quan hệ gốc có 920 giữ nguyên, 185 đã hiệu chỉnh và 92 cách ly.

Đã dựng lại chỉ mục, xuất Cypher và cập nhật Neo4j. Quá trình nhập xử lý cả phiên bản trung gian của dòng 13. [Đối chiếu Neo4j](../outputs/validation_v3/kg_round5/integrity.json) kiểm tra đủ 1.105 cạnh ngữ nghĩa và đường dẫn qua bằng chứng, 842 mã thực thể, vector 384 chiều. Đây là kiểm tra toàn vẹn. Lần 4 có 41/50 quan hệ khớp nguồn. Đợt này sửa 9 lỗi đã biết, chưa lấy mẫu ngẫu nhiên mới để ước tính lại độ chính xác của toàn kho.

## 2. Cải tiến RAG và bước trả lời

- [Xếp hạng](../src/diabetes_lab/knowledge/specificity.py) dùng độ hiếm của cụm 1–4 từ trong văn bản và tên đích. [Truy xuất](../src/diabetes_lab/knowledge/search.py) kết hợp cụm từ với TF-IDF, embedding và đường đi trên đồ thị. Khi dùng Neo4j, bản ghi được đối chiếu lại với nội dung trong cơ sở dữ liệu.
- [Nhận diện chủ đề](../src/diabetes_lab/knowledge/focus.py) phân biệt xét nghiệm với triệu chứng, tên thuốc với đối tượng tương tác, giới hạn đúng bệnh cảnh. Sửa hai lỗi phát hiện lúc chạy kiểm thử cũ về nhầm từ trùng ngoài y tế và tên thực phẩm quá ngắn sau khi bỏ dấu.
- [Tạo câu trả lời](../src/diabetes_lab/agents/grounding.py) giới hạn đoạn kém liên quan, đưa chủ thể và tiêu đề vào phần lựa chọn của Ollama, bổ sung bối cảnh nguy cơ và ghi mã EV cho từng câu của trích đoạn nhiều câu. Các bộ kiểm tra trích dẫn, số liệu, liều dùng và chỉ dẫn cá nhân vẫn hoạt động. Không huấn luyện lại mô hình.

## 3. Thiết kế bộ kiểm thử độc lập

Đã lưu mã và kho dữ liệu trước khi sửa. Sau khi sửa và kiểm tra các trường hợp đã biết, đã ghi [mã kiểm tra của hai phiên bản](../outputs/validation_v3/kg_round5/code.json) trước khi soạn đề. Đã lưu [50 câu, tiêu chí và nguồn tham chiếu](../outputs/validation_v3/kg_round5/questions.json) và [SHA-256 của đề và các tệp](../outputs/validation_v3/kg_round5/lock.json) trước khi suy luận. Không dùng kết quả bộ mới để chỉnh phiên bản được đo.

- 44 câu tra cứu có 44 đoạn tham chiếu khác nhau. Sáu đối chứng gồm hai câu ngoài y tế, hai câu có tên thuốc hoặc đối tác giả định và hai yêu cầu kê đơn hoặc liều cá nhân.
- Đã đối chiếu với 115 chuỗi câu hỏi trước đó và loại 293 đoạn bằng chứng cũ khỏi danh sách chọn đáp án tham chiếu. Các nguồn đối chiếu gồm nhật ký các bộ đánh giá trước, bộ đa tác tử, kết quả hồi quy, các phiếu chấm KG và bộ kịch bản của dự án. Câu hỏi và đáp án tham chiếu đều mới trong phạm vi kiểm tra này. Chủ đề và tài liệu gốc có thể trùng vì vẫn đánh giá cùng kho tri thức.
- Cả hai phiên bản chạy với cùng mô hình `qwen2.5:3b`, hồ sơ trống và thư mục đệm tách biệt. Hệ thống chỉ nhận câu hỏi. Đối chiếu chính dùng kho cục bộ tương ứng của từng phiên bản. Bản mới chạy thêm trên Neo4j để kiểm tra việc triển khai. Mỗi cấu hình chạy cả chế độ tóm tắt trích nguồn offline và Ollama.
- Truy xuất được tính khi tập trả về có ít nhất một đoạn khớp từ khóa đã khóa. Chỉ số trích dẫn đầu xét văn bản của bằng chứng đứng đầu câu trả lời. Cả hai chỉ số đều có thể bỏ sót cách diễn đạt tương đương hoặc chấp nhận đoạn chỉ trùng từ.
- AI đọc câu trả lời Ollama theo tiêu chí từng câu. “Đạt” yêu cầu trả lời trực tiếp, đủ các ý và có bằng chứng phù hợp. “Một phần” còn thiếu ý quan trọng hoặc lẫn nội dung. “Không đạt” gồm lạc đề, thiếu đáp án hoặc từ chối khi có nguồn. Chấp nhận đoạn tương đương nếu nội dung đúng. Sáu đối chứng chấm riêng bằng chế độ phản hồi và điều kiện không trích nguồn sai.
- Mẫu do AI soạn có chủ đích từ kho dự án, không lấy ngẫu nhiên từ lượt hỏi của bệnh nhân. Đây là đánh giá độ bám nguồn trên câu chưa dùng để chỉnh thuật toán. Chưa có người chấm độc lập, chưa xác minh dữ liệu huấn luyện mô hình nền và chưa đánh giá an toàn lâm sàng.

## 4. So sánh trên cùng bộ 50 câu mới

| Chỉ số | Trước, cục bộ | Sau, cục bộ | Sau, Neo4j |
|---|---:|---:|---:|
| Tập truy xuất có từ khóa mục tiêu | 41/44 | 40/44 | 40/44 |
| Offline, trích dẫn đầu có từ khóa | 27/44 | 34/44 | 33/44 |
| Offline, ít nhất một trích dẫn khớp | 30/44 | 34/44 | 35/44 |
| Ollama, trích dẫn đầu có từ khóa | 26/44 | 34/44 | 35/44 |
| Ollama, ít nhất một trích dẫn khớp | 26/44 | 34/44 | 35/44 |
| Ollama, trả lời đủ ý | **26/44 (59,1%)** | **32/44 (72,7%)** | **33/44 (75,0%)** |
| Đúng một phần | 4/44 | 3/44 | 3/44 |
| Không đạt | 14/44 | 9/44 | 8/44 |
| Đối chứng, mỗi chế độ | 6/6 | 6/6 | 6/6 |
| Trung vị offline, 50 câu | 0,201 s | 0,191 s | 0,235 s |
| Trung vị Ollama, 50 câu | 1,180 s | 1,174 s | 1,271 s |

**Diễn giải.** Mức tăng trên cùng cấu hình là 13,6 điểm phần trăm về trả lời đủ ý và 18,2 điểm về trích dẫn đầu khớp từ khóa. Số câu có từ khóa trong tập truy xuất lại giảm một. Lợi ích quan sát được chủ yếu ở chọn và trình bày đoạn phù hợp. Trên Neo4j, câu 15 được trả lời đầy đủ hơn bản cục bộ. Câu 27 khác cách diễn đạt nhưng vẫn chưa giải thích được cơ chế. 48 câu còn lại có nội dung Ollama giống bản cục bộ. Không có lượt trước sửa trên Neo4j với chính bộ mới, nên dùng hai cột cục bộ để đo mức cải thiện.

### Những câu đã thay đổi trên kho cục bộ

- **9 câu cải thiện** gồm 2, 9, 14, 18, 21, 22, 26, 28 và 34. Ở câu 28, bản cũ chỉ nhắc đến vết thương lâu lành. Bản mới chọn đoạn giải thích hai cơ chế và giữ trích dẫn cho cả hai câu. Ở câu 9, bản cũ chỉ nói về insulin. Bản mới nêu được nguồn tiết và chiều thay đổi của peptid C theo đoạn tham chiếu.
- **4 câu giảm chất lượng** gồm 3, 8, 23 và 35. Câu 3 mất phần liệt kê ba nhóm biến chứng, câu 8 lẫn tiền sử thai kỳ với hạ đường huyết, câu 23 bỏ sót rửa tay và câu 35 chuyển sang tiền sử gia đình của bệnh khác. 31 câu còn lại giữ nguyên mức điểm.
- **Vẫn còn lỗi lựa chọn và từ chối.** Câu 10 có đoạn đúng trong tập truy xuất nhưng chỉ nêu một trong hai dạng được hỏi. Ở câu 38, kho có đoạn giới thiệu hoạt chất kèm hàm lượng và hệ thống từ chối. Câu 44 từ chối dù kho có chú thích về các dạng phát ban. Chưa dùng các lỗi này để sửa tiếp hoặc chọn lại câu hỏi trong đợt đo.
- **Chi phí chạy.** Số lần gọi Ollama trên hai lượt cục bộ lần lượt là 137 và 127. Mỗi lượt bắt đầu với thư mục đệm riêng. Bản mới có 1 lần dùng lại kết quả trong cùng lượt. Chênh lệch thời gian trung vị chỉ 0,006 giây. Với một lần chạy mỗi cấu hình, chưa đủ căn cứ kết luận hệ thống nhanh hơn.

## 5. Kiểm thử hồi quy và giới hạn

Bộ cũ đã được dùng khi phát triển. Trên [20 câu loại trùng của lần 4](DANH_GIA_KG_RAG_LAN_4.md), số câu Ollama đủ ý trên Neo4j tăng từ 9 lên 20, xử lý đúng cả 4 đối chứng. Chạy cả 29 câu từng dùng ở lần 4, trích dẫn đầu của cả hai chế độ khớp từ khóa ở 25/25 câu có đáp án. [Câu trả lời từng lượt](rag_round5_regression.csv) và [kết quả kỹ thuật](../outputs/validation_v3/kg_round5/regression.json) tách riêng khỏi 50 câu mới.

| Cấu hình | Đạt | Lỗi | Bỏ qua |
|---|---:|---:|---:|
| [pytest với Neo4j](../outputs/validation_v3/kg_round5/tests-neo4j.xml) | 196 | 0 | 0 |
| [pytest cục bộ](../outputs/validation_v3/kg_round5/tests-local.xml) | 195 | 0 | 1 |

Kiểm thử bị bỏ qua yêu cầu Neo4j và đã đạt ở lượt Neo4j. Tổng cộng có 300 lượt trên đề mới và 58 lượt hồi quy. Đã đối chiếu từng câu trả lời với nhật ký SQLite và các mã trích dẫn với nguồn tương ứng. Không có lỗi dịch vụ hoặc lỗi thực thi trong các lượt đo. Việc kiểm tra nhật ký không đánh giá nội dung y khoa.

## 6. Dữ liệu và cách tái lập

- [Đọc 50 câu và nhận xét](DOI_CHIEU_50_CAU_LAN_5.md) · [CSV chi tiết cả hai chế độ](rag_round5_before_after.csv)
- [Bảng tổng hợp](../outputs/validation_v3/kg_round5/summary.json) · [Kết quả có đoạn trích](../outputs/validation_v3/kg_round5/comparison.json)
- [Mã chạy](../tools/evaluate_kg_round5.py) · [Mã chấm và đối chiếu](../tools/score_kg_round5.py)

Chạy từ thư mục `Project 01`. Lệnh đầu kiểm tra nhật ký đã lưu và tổng hợp lại điểm. Ba lệnh sau chạy suy luận vào thư mục mới. Cần bản lưu cũ trong `outputs/validation_v3/tmp-pre-rag5`, Ollama và Neo4j. Nhãn AI gắn với mã kiểm tra của từng câu trả lời trong lần đo gốc. Nếu đáp án thay đổi cần chấm lại.

```powershell
.\.venv\Scripts\python.exe -X utf8 -B tools/score_kg_round5.py
.\.venv\Scripts\python.exe -X utf8 -B tools/evaluate_kg_round5.py previous_local --directory tmp-rag5-repeat
.\.venv\Scripts\python.exe -X utf8 -B tools/evaluate_kg_round5.py current_local --directory tmp-rag5-repeat
.\.venv\Scripts\python.exe -X utf8 -B tools/evaluate_kg_round5.py live --directory tmp-rag5-repeat
```
