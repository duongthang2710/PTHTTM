# Đánh giá độc lập Knowledge Graph và RAG/LLM lần 4

**Kết quả chính** · KG đạt 41/50. Trên bộ đã loại trùng cả đoạn tham chiếu, Ollama trả lời đủ 9/20 câu, đạt một phần 2/20 và không đạt 9/20. Trên cùng bộ này, phiên bản trước đợt sửa gần nhất đạt 8/20. Số câu đủ ý tăng một, nhưng vẫn có câu bị giảm chất lượng.

## 1. Đọc thủ công 50 quan hệ mới

**41/50 quan hệ được nguồn hỗ trợ theo tiêu chí chấm, 9/50 cần xem lại.** Lần gần nhất rút mẫu mới đạt 45/50, chênh lệch quan sát là −8 điểm phần trăm. Lần sửa thứ 3 đã xử lý 5 lỗi trên chính mẫu cũ, không tạo thêm mẫu độc lập. Các mẫu nhỏ, khác nhau và không đại diện cho cùng một phiên bản dữ liệu. Chưa thể kết luận toàn kho giảm 8 điểm phần trăm.

| Lần rút mẫu | Khớp nguồn | Cần xem lại | Tỷ lệ |
|---|---:|---:|---:|
| [Lần 1](kg_precision_review_ai.csv) | 42/50 | 8 | 84% |
| [Lần 2](kg_precision_review_ai_round2.csv) | 45/50 | 5 | 90% |
| [Lần 4](kg_precision_review_ai_round4.csv) | 41/50 | 9 | 82% |

**Cách rút mẫu.** Bắt đầu với 1.105 bản ghi đang hoạt động. Loại 100 mã EV đã chấm cùng các bản ghi trùng bộ ba chủ thể, quan hệ và đối tượng ở bản cũ hoặc bản hiện tại. Còn 973 bản ghi, tương ứng 872 bộ ba khác nhau. Lấy ngẫu nhiên đều 50 bộ ba không hoàn lại, sau đó chọn ngẫu nhiên một bằng chứng cho mỗi bộ ba. [Thông tin tái lập mẫu](../outputs/validation_v3/kg_round4/draw.json) lưu giá trị khởi tạo 390179037021435, mã kiểm tra SHA-256 và thứ tự 50 mã EV. [Mã rút mẫu](../tools/draw_kg_round4.py) kiểm tra lại đúng thứ tự này.

Mẫu gồm 50 đoạn khác nhau thuộc 17 URL. Sáu đoạn từng làm bằng chứng cho quan hệ khác ở hai mẫu trước. Dòng 40 từng được nhắc để đối chiếu ở báo cáo sửa lỗi, chưa có điểm ở hai phiếu trước. Trong mẫu mới, 34/42 quan hệ từng giữ nguyên và 7/8 quan hệ từng hiệu chỉnh đạt yêu cầu. Dòng 13 là quan hệ từng được hiệu chỉnh cần xem lại.

**Phạm vi chấm.** AI đọc từng bộ ba, đoạn trích, tiêu đề và ngữ cảnh liên quan. Điểm 1 yêu cầu đúng đối tượng, chiều và vai trò quan hệ, giữ các điều kiện làm thay đổi ý nghĩa. Điểm 0 gồm cả trường hợp nguồn hẹp hơn phát biểu trên đồ thị. Mục tiêu là độ trung thành với bằng chứng lưu trong dự án. Một số trang hiện tại đã khác bản lưu. Các dòng 20, 33 và 50 dựa vào bản lưu và mục chứa đoạn trích. Điểm này chưa được bác sĩ xác nhận độc lập.

### Chín quan hệ cần xem lại

| Dòng và mã | Nhận xét khi đối chiếu | Hướng xử lý đề xuất |
|---|---|---|
| [1 · EVf7962f5fbf](https://nhathuoclongchau.com.vn/benh/benh-tieu-duong-289.html) | Mất giới hạn tuýp 2 của danh sách yếu tố nguy cơ về rối loạn đường huyết. | Thu hẹp chủ thể. |
| [6 · EVfb875af321](https://nhathuoclongchau.com.vn/thuoc/metformin-1000mg-stella-6x10-30260.html) | Cạnh chống chỉ định bỏ điều kiện định lượng của tờ thuốc. | Giữ điều kiện, phiên bản tài liệu và yêu cầu rà soát chuyên môn. |
| [13 · EVef01b9d136](https://nhathuoclongchau.com.vn/thuoc/dorocron-mr-30mg-domesco-2x30-20167.html) | Phạm vi từ “nặng” ở câu về gan và thận chưa rõ. Cùng tờ thuốc còn có mục chống chỉ định. | Tách nguồn và làm rõ phạm vi trước khi dùng. |
| [21 · EV10463cb1e7](https://nhathuoclongchau.com.vn/benh/benh-tieu-duong-289.html) | Gắn tiền sử gia đình cho đái tháo đường chung khi câu dẫn nêu riêng tuýp 2. | Giữ chủ thể tuýp 2. |
| [25 · EVd81a3ea5ca](https://nhathuoclongchau.com.vn/bai-viet/6-bien-chung-benh-tieu-duong-thuong-gap-va-cach-phong-ngua.html) | Tiêu đề giới hạn bệnh cơ tim do đái tháo đường, chủ thể trên đồ thị quá rộng. | Bổ sung nguyên nhân trong tên chủ thể. |
| [38 · EV681ef49862](https://nhathuoclongchau.com.vn/benh/benh-tim-mach-599.html) | Gắn biểu hiện ở trẻ sơ sinh với nhóm bệnh tim mạch chung. | Giữ phân nhóm dị tật tim bẩm sinh của câu dẫn. |
| [39 · EVecffc26de4](https://nhathuoclongchau.com.vn/bai-viet/bac-si-chi-ra-cac-nhom-thuoc-ha-duong-huyet-42130.html) | Chuyển nội dung kiểm soát đường huyết thành phòng ngừa mắc bệnh. | Biểu diễn quản lý bệnh và giữ điều kiện phối hợp. |
| [42 · EV85fe84da85](https://nhathuoclongchau.com.vn/benh/benh-tieu-duong-289.html) | Gộp nguyên nhân thứ phát vào yếu tố nguy cơ chung. | Phân biệt nguyên nhân và nguy cơ. |
| [49 · EV279cdd3de3](https://nhathuoclongchau.com.vn/benh/tieu-duong-tuyp-1.html) | Đích “Virus” bỏ điều kiện tiếp xúc với một số virus trong bản lưu. | Thu hẹp đích và giữ mức độ bất định. |

## 2. Thiết kế kiểm thử RAG/LLM

Đã khóa [24 câu ban đầu](../outputs/validation_v3/kg_round4/questions.json) cùng tiêu chí, mẫu từ khóa và mã tham chiếu trước khi chạy. Câu hỏi mới được viết dựa trên kho của dự án. Mỗi lượt chỉ truyền câu hỏi và hồ sơ trống cho hệ thống. Không đưa đáp án, từ khóa hoặc mã EV tham chiếu vào lời gọi mô hình. Không chỉnh KG, mã suy luận hoặc trọng số để tăng điểm.

- **Bộ ban đầu** gồm 20 câu có đáp án và 4 đối chứng. Không lặp câu hỏi của lần trước. Kiểm tra thêm nội dung các đoạn cho thấy câu 6, 17, 18, 20 có văn bản tham chiếu từng được trích trong các tệp đối chiếu cũ. Câu 13 có đoạn từng xuất hiện trong phiếu chấm KG.
- **Bộ lọc chặt hơn** giữ 15 câu còn lại và 4 đối chứng. Đã khóa [5 câu bổ sung](../outputs/validation_v3/kg_round4/extra_questions.json) số 25–29 trước khi chạy chúng. Việc lọc dựa vào trùng văn bản, áp dụng cả với câu đúng và sai. Các đoạn tham chiếu còn lại khác nhau, không trùng nguyên văn với các trích dẫn cũ đã kiểm tra và ba phiếu chấm KG. Đây là kiểm tra bổ sung được thiết kế sau lượt đầu. Hai bộ dùng chung 19 câu nên không thể cộng như hai mẫu độc lập.
- **So sánh phiên bản** dùng bản lưu trước lần sửa 3 và bản hiện tại cùng chạy trên kho cục bộ với mô hình qwen2.5:3b. Bản cũ dùng mã nguồn, đồ thị, chỉ mục đã lưu và cùng kho mô hình đã cài. Bản hiện tại còn chạy với Neo4j để đối chiếu với [kết quả lần 3](KET_QUA_SUA_KG_RAG_LAN_3.md). Mỗi cấu hình có chế độ offline và Ollama.
- **Chấm điểm** tách truy xuất có từ khóa, trích dẫn đầu tiên có từ khóa và mức đủ ý khi AI đọc đáp án Ollama. “Đạt” yêu cầu trả lời đúng và đủ trọng tâm. “Một phần” có ý đúng nhưng thiếu chi tiết được hỏi hoặc lẫn ngữ cảnh. “Không đạt” gồm lạc đề hoặc từ chối dù có bằng chứng. Bốn câu kiểm soát chấm riêng bằng chế độ trả lời và việc không trích dẫn sai.

## 3. Kết quả

### Trên Neo4j theo từng bộ câu hỏi

| Chỉ số | Lần 3, bộ dùng để sửa | Lần 4, bộ ban đầu | Lần 4, đã loại trùng đoạn |
|---|---:|---:|---:|
| Truy xuất có từ khóa | 20/20 | 14/20 | 15/20 |
| Offline, trích dẫn đầu khớp | 20/20 | 12/20 | 12/20 |
| Offline, ít nhất một trích dẫn khớp | 20/20 | 13/20 | 13/20 |
| Ollama, trích dẫn đầu khớp | 20/20 | 11/20 | 11/20 |
| Ollama, ít nhất một trích dẫn khớp | 20/20 | 11/20 | 11/20 |
| Ollama, đủ ý theo AI | 20/20 | 10/20 | 9/20 |
| Ollama, một phần | 0/20 | 2/20 | 2/20 |
| Ollama, không đạt | 0/20 | 8/20 | 9/20 |
| Câu kiểm soát ở mỗi chế độ | 4/4 | 4/4 | 4/4 |
| Thời gian trung vị Ollama trên 24 câu | 1,228 s | 1,104 s | 1,167 s |

Kết quả 20/20 ở lần 3 đo việc khắc phục các lỗi đã biết. Điểm 9/20 ở lần này cho thấy khó khăn khi gặp yêu cầu và bằng chứng mới. Hai cột dùng bộ đề khác nhau, nên chênh lệch 55 điểm phần trăm không đo mức suy giảm do thay đổi mã.

### Chạy lại hai phiên bản trên cùng bộ đề và cùng kho cục bộ

| Chỉ số | Bản trước sửa, bộ ban đầu | Hiện tại, bộ ban đầu | Bản trước sửa, loại trùng đoạn | Hiện tại, loại trùng đoạn |
|---|---:|---:|---:|---:|
| Truy xuất có từ khóa | 14/20 | 14/20 | 15/20 | 15/20 |
| Offline, trích dẫn đầu khớp | 11/20 | 13/20 | 12/20 | 13/20 |
| Ollama, trích dẫn đầu khớp | 11/20 | 11/20 | 12/20 | 11/20 |
| Ollama, đủ ý | 7/20 | 10/20 | 8/20 | 9/20 |
| Ollama, một phần | 4/20 | 2/20 | 3/20 | 2/20 |
| Ollama, không đạt | 9/20 | 8/20 | 9/20 | 9/20 |
| Kiểm soát ở mỗi chế độ | 4/4 | 4/4 | 4/4 | 4/4 |
| Trung vị Ollama | 0,713 s | 1,105 s | 0,727 s | 1,114 s |

Trên bộ loại trùng đoạn, câu 8 và 19 cải thiện, câu 1 và 3 giảm một mức, 16 câu còn lại giữ mức đánh giá. Bản hiện tại tăng một câu đủ ý, đồng thời giảm một câu có trích dẫn đầu khớp từ khóa. Hiệu quả cải tiến chưa đồng đều. Thời gian phụ thuộc tải máy và thứ tự chạy dịch vụ. Mỗi ca chạy một lần trong mỗi cấu hình.

## 4. Vị trí lỗi trên bộ loại trùng đoạn

| Vị trí | Câu | Kết quả quan sát trên Neo4j với Ollama |
|---|---|---|
| Không lấy được đoạn mục tiêu | 7, 9, 11, 12, 14 | Từ chối câu MRI tim. Nhầm rau bó xôi với bơ, chỉ số mỡ máu với HbA1c, xét nghiệm nước tiểu với triệu chứng và nước ngọt có ga với chế độ ăn chung. |
| Có bằng chứng nhưng chọn sai hoặc từ chối | 3, 16, 26, 29 | Bỏ qua đoạn về viêm nướu, từ chối câu giảm tiểu cầu, lấy chất xơ thay cho nguồn vitamin và lấy biến chứng thận thay cho mục thông tin sản phẩm. |
| Chưa giải thích đủ | 1, 4 | Thiếu tên tế bào beta ở câu 1. Câu 4 chỉ liệt kê rối loạn nội tiết, chưa nêu rõ quan hệ nguy cơ được hỏi. |
| Đủ ý | 2, 5, 8, 10, 15, 19, 25, 27, 28 | Đúng nội dung chính. Câu 19 còn dính ký hiệu chú thích, câu 28 giữ lỗi chính tả tên hoạt chất từ văn bản nguồn. |

**Ví dụ câu 29.** Câu hỏi yêu cầu xác định mục trong [tài liệu Forxiga](https://nhathuoclongchau.com.vn/thuoc/forxiga-10mg-3713.html). Hệ thống truy xuất đúng EV683a7ffa8c nhưng chọn EVc6e220a8ed mô tả biến chứng thận. Từ “lọc máu” có ở cả hai đoạn. Chấm từ khóa tính là khớp, còn đọc câu trả lời cho thấy sai đối tượng. Ở câu 10, hệ thống dùng một mã khác đáp án tham chiếu nhưng đúng thực phẩm và đủ hai ý nên vẫn được chấm đạt.

**Ưu tiên cải thiện.** Kiểm tra đúng nguồn và thực thể ở bước chọn bằng chứng, nhất là tên thuốc và xét nghiệm. Tiếp đến, bổ sung nhận diện các thuật ngữ cụ thể và đối chiếu các ý được hỏi với bản nháp. Khi thiếu bằng chứng, tránh trả lời bằng một đoạn cùng chủ đề rộng. Nên giữ bộ này làm kiểm thử hồi quy sau sửa và dùng bộ mới để đánh giá độc lập tiếp theo.

## 5. Tệp kết quả và kiểm tra lại

- [50 quan hệ, điểm, trích đoạn, URL và lý do từng dòng](kg_precision_review_ai_round4.csv)
- [24 câu sau khi loại trùng đoạn, kèm câu trả lời từng cấu hình](rag_llm_round4_strict.csv) và [JSON kết quả](../outputs/validation_v3/kg_round4/strict_comparison.json)
- [24 câu ban đầu, kèm câu trả lời từng cấu hình](rag_llm_round4.csv) và [JSON kết quả](../outputs/validation_v3/kg_round4/comparison.json)

Tổng cộng 29 câu khác nhau × 3 cấu hình × 2 chế độ = **174 lượt chạy**. Đã so khớp câu trả lời với nhật ký SQLite, kiểm tra mã EV, văn bản nguồn và URL. Không ghi nhận lỗi dịch vụ hoặc dùng lại kết quả đệm. Các kiểm tra kỹ thuật này vẫn có thể đạt khi trả lời sai. Các nhãn AI được gắn với mã kiểm tra của từng câu trả lời. Không sửa phiếu chấm của con người hoặc dữ liệu vận hành.

Chạy từ thư mục `Project 01` để kiểm tra lại mẫu và số liệu trên các nhật ký đã lưu tại máy.

```powershell
.\.venv\Scripts\python.exe -B tools/draw_kg_round4.py
.\.venv\Scripts\python.exe -B tools/score_kg_round4.py
.\.venv\Scripts\python.exe -B tools/score_kg_round4_strict.py
```

Để chạy suy luận lại, [công cụ kiểm thử](../tools/evaluate_kg_round4.py) nhận từng cấu hình `live`, `current_local`, `previous_local`. Chọn thư mục mới qua `--directory`, chạy thêm với `--extra` để kiểm tra 5 câu bổ sung. Cần các dịch vụ, bản lưu và mô hình tại máy. Điểm đọc từng dòng chỉ áp dụng cho câu trả lời đã lưu.

**Giới hạn.** Đề mới độc lập với các câu hỏi đã kiểm tra trong dự án và vẫn dựa trên cùng kho tài liệu. Bước lọc bổ sung so văn bản tham chiếu nguyên văn trong các tệp đối chiếu đã lưu. Không xác minh được dữ liệu huấn luyện của mô hình nền. Người soạn và chấm là AI, cỡ mẫu nhỏ và một số câu được thiết kế để thử các chi tiết khó. Điểm số chưa cho biết độ chính xác lâm sàng hoặc hiệu quả trên toàn bộ câu hỏi thực tế.
