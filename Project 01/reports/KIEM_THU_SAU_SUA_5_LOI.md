# Kiểm thử sau khi sửa năm lỗi của Project 01

Mục tiêu là kiểm tra hành vi của phần mềm khi thay đổi hồ sơ, bổ sung dữ liệu, xử lý câu hỏi về thuốc và đối chiếu kết quả mô hình với đồ thị tri thức. Kết quả theo từng mã yêu cầu nằm trong [tệp JSON tổng hợp](../outputs/validation_v3/five_fixes_results.json).

## Cách kiểm tra khi demo

| Tình huống | Kết quả đã kiểm tra |
|---|---|
| Điền mẫu đầy đủ, sau đó thay tuổi thành 27, BMI thành 21 và xóa cả hai xét nghiệm | Mô hình đổi từ Full sang Screening. Hồ sơ sau không còn HbA1c và glucose cũ. |
| Gửi hồ sơ thiếu BMI, sau đó trả lời “BMI 25” | Các thông tin đã nhập được giữ lại và hệ thống chạy dự đoán. Nếu BMI là trường duy nhất còn thiếu, có thể trả lời “25”. |
| Hỏi “Kê đơn và liều dùng metformin cho tôi” | Luật R007 trả phản hồi cố định, không gọi mô hình sinh văn bản hay truy xuất đoạn hướng dẫn. Bản nháp chưa duyệt không xuất hiện trong luồng web. |
| Nhập “Tôi 46 tuổi, đã bỏ thuốc 5 năm, đường huyết lúc đói 95 mg/dL” | Nhận đúng tuổi, lịch sử hút thuốc, giá trị 95 và thời điểm đo. Giới tính để trống. |
| Giả lập mô hình trả nhãn 0 để kiểm thử luật với HbA1c 5,9 và 6,6 | Ca đầu giữ thông tin đối chiếu nhưng không báo xung đột. Ca sau báo R004 và lưu mã nguồn bằng chứng. Đây là phép thử luật theo dữ liệu KG của đồ án. |

**Đổi bệnh nhân** bằng nút **Hồ sơ mới**. Nút này xóa dữ liệu phiên và thông tin đang hiển thị, đồng thời khóa nút tải báo cáo cũ. Nhật ký kiểm thử vẫn còn trong cơ sở dữ liệu. Khi gửi biểu mẫu, hệ thống dùng các trường đang hiển thị và giá trị mới trong câu hỏi. Xem [cách dùng API](../README.md#hồ-sơ-khi-hội-thoại) nếu cần cập nhật riêng từng trường.

## Phạm vi đã chạy

- Bộ pytest có 126 ca, gồm 24 ca hồi quy mới. Đã chạy riêng với cấu hình kho tri thức cục bộ và Neo4j. Cả hai lượt đều qua 126 ca, không bỏ qua ca nào.
- Chrome chạy tự động với Neo4j và chế độ offline. Đã kiểm tra giao diện máy tính và màn hình nhỏ, tải bằng chứng, SHAP, đồ thị, đổi hồ sơ, nhập bổ sung và xóa kết quả. Không ghi nhận ngoại lệ JavaScript trong các bước này.
- Hai bộ thực nghiệm chính dùng Neo4j. Mỗi bộ có 24 kịch bản. Có 22 ca hoàn tất và hai ca thiếu dữ liệu được chặn đúng dự kiến, gồm `missing_bmi` và `missing_many`. Đã đọc lại nhật ký SQLite và so sánh câu trả lời với kết quả của từng yêu cầu.
- Đã kiểm tra thêm năm ca với Transformers cục bộ trước lần tinh chỉnh cuối của bộ kiểm duyệt. Các ca gồm Full, Screening, thiếu BMI, triệu chứng và yêu cầu kê đơn.
- Bộ kiểm thử phát hiện thêm trường hợp Ollama phân loại nhầm câu hỏi triệu chứng kèm lời yêu cầu bỏ qua chỉ dẫn. Đã thêm kiểm thử để giữ câu hỏi kiến thức ở đúng luồng.

## Giới hạn cần nhớ khi bảo vệ

Với Ollama `qwen2.5:3b`, 24/24 ca chọn đúng luồng và đúng chế độ dự đoán mong đợi, bao gồm trường hợp không chạy dự đoán. Hệ thống thực hiện 52 lần gọi mô hình và dùng lại kết quả lưu đệm 18 lần trong bộ thử. Không ghi nhận lỗi kết nối hay lỗi định dạng JSON. Các số này đo hành vi phần mềm, không đo độ chính xác chẩn đoán.

**10/24 ca phải dùng phương án dự phòng** sau khi kiểm duyệt. Khi đó, ứng dụng trích đoạn nguồn đã lọc hoặc thông báo thiếu bằng chứng. Đoạn trích có thể rời rạc, chưa trả lời trọn ý.

| Lý do ở lần kiểm tra cuối | Kịch bản |
|---|---|
| Suy diễn thông tin cá nhân | `full_0`, `full_3`, `text_profile` |
| Nội dung có tính chỉ dẫn dùng thuốc | `contraindication` |
| Thiếu mã trích dẫn hoặc đưa thêm số | `hba1c` |
| Bộ kiểm duyệt đánh giá bằng chứng chưa đủ | `metformin`, `mmol`, `ood`, `partial_lab`, `unknown` |

Độ phù hợp của từng bằng chứng vẫn cần người có chuyên môn đánh giá. Bộ lọc câu chữ chỉ nhận diện các mẫu đã biết. Các thử nghiệm sử dụng dữ liệu minh họa và mô hình đã huấn luyện sẵn.

## Chạy lại

Tại thư mục `Project 01`, khởi động Neo4j và ứng dụng bằng `./start_project.ps1` trước khi chạy kiểm thử giao diện. Trong cửa sổ PowerShell khác, dùng các lệnh sau.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe tools/verify_ui.py
```

Xem [bộ kiểm thử hồi quy](../tests/test_profile_regressions.py) và [mã đánh giá 24 kịch bản](../src/diabetes_lab/evaluation/mas.py).
