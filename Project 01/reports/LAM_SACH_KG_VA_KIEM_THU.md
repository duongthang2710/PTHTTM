# Làm sạch Knowledge Graph và kiểm thử trước – sau

**Đã xử lý cả 8 lỗi trong mẫu 50 quan hệ.** Rà soát toàn bộ 1.197 mã bằng chứng cho kết quả giữ 933, sửa 172 và cách ly 92. Đồ thị phục vụ truy vấn hiện có 1.105 quan hệ. Trong số 172 bản sửa có 164 trường hợp ngoài tám lỗi ban đầu. Các bản sửa bao gồm cả việc làm rõ điều kiện, đổi kiểu thực thể và phân loại lại quan hệ.

- [Bảng đối chiếu đủ 1.197 dòng](../outputs/knowledge/cleanup_audit.csv) có mã EV, bộ ba trước và sau, trạng thái, lý do thay đổi, tiêu đề, đoạn trích và URL. Lọc cột `status` theo `corrected`, `quarantined` hoặc `kept`.
- [92 bản ghi cách ly](../outputs/knowledge/quarantined.json) vẫn lưu nguyên bản để xem xét lại. Chúng không nằm trong chỉ mục tìm kiếm, đồ thị đang chạy hoặc tập ngưỡng.
- [Kết quả chi tiết từng câu trước và sau](../outputs/validation_v3/kg_comparison.json) gồm câu hỏi, câu trả lời, mã trích dẫn, nguồn, tiêu chí dò từ khóa và chỉ số của hai chế độ.
- [Quyết định chỉnh sửa](../data/processed/kg_corrections.json) dùng mã EV của bản trích gốc. [Dữ liệu gốc](../data/raw/evidence_records.jsonl) và [mẫu chấm bằng AI trước đây](kg_precision_review_ai.csv) được giữ nguyên.

## 1. Phạm vi và cách rà soát

Từ 1.202 dòng gốc, bộ kiểm tra loại bốn dòng sai cấu trúc và một dòng trùng trước khi rà soát. Đơn vị đếm là một quan hệ gắn mã bằng chứng. Nhiều đoạn có thể cùng mô tả một bộ ba. Hai cạnh cùng nguồn cũng có thể dùng chung một câu.

Đã rà các bộ ba theo nhóm chủ thể, loại quan hệ và đối tượng, kiểm tra kiểu thực thể, nguồn, hướng, trùng lặp, phủ định, hành động bị mất và vai trò của xét nghiệm. Với nhóm nghi vấn, đối chiếu thêm nội dung trích và tiêu đề mục. Một số trang trực tuyến đã thay đổi, đặc biệt bài tim mạch. Bản trích lưu trong dự án là căn cứ để tái lập kết quả. Đây là rà soát bằng mã và AI, chưa có chuyên gia y tế thẩm định độc lập từng dòng.

| Chỉ số | Trước | Sau |
|---|---:|---:|
| Thực thể | 905 | 837 |
| Quan hệ có bằng chứng | 1.197 | 1.105 |
| Loại quan hệ | 9 | 20 |
| URL nguồn | 20 | 20 |
| Bản ghi ngưỡng | 50 | 47 |
| Dòng bị bộ quy tắc đánh dấu cần xem xét | 52 | 8 |
| Lỗi cũ trong mẫu 50 còn nguyên bộ ba sai | 8 | 0 |

Ba bản ghi ngưỡng được cách ly vì đoạn nguồn nói về kiểm soát hoặc mức đường huyết mà chưa đủ căn cứ dùng như ngưỡng chẩn đoán đã gán. Các cảnh báo quy tắc chỉ hỗ trợ tìm trường hợp nghi vấn. Tám cảnh báo còn lại **khác tám lỗi ban đầu**. Khi xem lại, dòng 533 khớp nhầm từ “cả” với “cá” khi bỏ dấu, dòng 932 nêu hành động điều chỉnh chế độ ăn, các dòng 996–999 và 1001–1002 thuộc phần mô tả biện pháp dự phòng trong nguồn. Giữ tám dòng này và để lại cờ để người đọc kiểm tra. Số dòng tính từ 1 theo thứ tự dữ liệu trước khi sửa, không tính dòng tiêu đề CSV.

| Nhóm ban đầu | Giữ | Sửa | Cách ly |
|---|---:|---:|---:|
| HAS_RISK_FACTOR | 190 | 44 | 27 |
| HAS_SYMPTOM | 186 | 6 | 11 |
| TREATED_BY | 113 | 46 | 20 |
| PREVENTED_BY | 93 | 45 | 16 |
| HAS_COMPLICATION | 122 | 1 | 6 |
| HAS_SIDE_EFFECT | 112 | 2 | 6 |
| DIAGNOSED_BY | 93 | 8 | 3 |
| CONTRAINDICATED_IN | 23 | 18 | 2 |
| BELONGS_TO | 1 | 2 | 1 |
| **Tổng** | **933** | **172** | **92** |

## 2. Tám quan hệ sai trong mẫu ban đầu

| Mã EV | Trước | Sau và căn cứ |
|---|---|---|
| EV912f0eb36c | Coi cá mòi là điều trị bệnh tim mạch | `HAS_DIETARY_CONTEXT` theo bản trích phần ăn uống của [bài tim mạch](https://nhathuoclongchau.com.vn/benh/benh-tim-mach-599.html) |
| EVfcfae49ef9 | Coi tần suất ăn cá là điều trị | `HAS_DIETARY_CONTEXT` theo cùng phần dinh dưỡng |
| EV87f666b37b | Biến mục tiêu có phủ định thành yếu tố nguy cơ | `HAS_DIETARY_GOAL` giữ cụm “không làm gia tăng nguy cơ” trong [nguyên tắc chế độ ăn](https://nhathuoclongchau.com.vn/bai-viet/cach-xay-dung-che-do-an-cho-nguoi-tieu-duong.html) |
| EVc435a8bab1 | Đích chỉ ghi “Thói quen ăn uống” | Giữ `TREATED_BY`, sửa đích thành “Thay đổi thói quen ăn uống” theo [mục tiền tiểu đường](https://nhathuoclongchau.com.vn/bai-viet/chi-so-hb-a1c-binh-thuong-la-bao-nhieu-khi-nao-nen-lam-xet-nghiem-hb-a1-c.html) |
| EV962d2e78eb | Gán sau truyền máu thành bệnh có yếu tố nguy cơ | Bối cảnh sau truyền máu → `AFFECTS_TEST_RESULT` → HbA1c theo mục yếu tố ảnh hưởng trong cùng bài |
| EV2d9669ec85 | Gán cắt lách thành bệnh có yếu tố nguy cơ | Bối cảnh cắt lách → `AFFECTS_TEST_RESULT` → HbA1c theo cùng mục |
| EV778cd1b511 | Gán “đường huyết” thành yếu tố nguy cơ | `MONITORED_BY` với đích kiểm tra đường huyết định kỳ theo [đoạn theo dõi](https://nhathuoclongchau.com.vn/bai-viet/huong-dan-cach-phong-ngua-benh-tieu-duong.html) |
| EV11245913bf | Danazol → chống chỉ định → đái tháo đường típ 2 | Dorocron MR → `INTERACTS_WITH` → Danazol theo [mục tương tác sản phẩm](https://nhathuoclongchau.com.vn/thuoc/dorocron-mr-30mg-domesco-2x30-20167.html) |

Mẫu cũ đạt 42/50 theo AI. Cả 42 dòng trước đó được chấp nhận vẫn giữ nguyên, tám dòng còn lại đã có kiểm thử xác nhận bộ ba mới. Mẫu này đã được dùng để chỉnh hệ thống nên chưa thể suy ra độ chính xác trên toàn kho hoặc báo cáo tỷ lệ 100% trên mẫu độc lập.

## 3. Ảnh hưởng tới RAG và Ollama

Đã cập nhật cả dữ liệu, cách chọn loại quan hệ theo câu hỏi, ưu tiên thực thể được nêu đích danh và cách đưa ngữ cảnh vào trích dẫn. Kết quả bên dưới đo tác động chung của các thay đổi đó. Không thể tách riêng mức đóng góp của bước làm sạch từ phép so sánh này.

**11 câu kiểm tra trọng điểm** chạy cùng câu hỏi trên Neo4j ở chế độ offline trước và sau. Đọc đoạn gốc của mã EV đầu tiên thực sự được trích trong câu trả lời, dò cụm từ theo chủ đề, không phân biệt chữ hoa và chữ thường. Câu không trích dẫn được tính là không khớp. Dò thêm trên tất cả các mã EV để phân biệt cải thiện thứ tự với việc tìm được nội dung mới.

| Chủ đề cần thấy trong trích dẫn | Đầu tiên trước | Đầu tiên sau |
|---|---|---|
| Cá mòi | Không | Có |
| Rối loạn chuyển hóa lipid máu | Không | Có |
| Thay đổi thói quen ăn uống | Có | Có |
| Truyền máu | Không | Có |
| Cắt lách | Không | Có |
| Kiểm tra hoặc theo dõi đường huyết | Không | Có |
| Danazol | Không | Có |
| Thiếu máu | Không | Có |
| Hút thuốc | Có | Có |
| Yếu tố nguy cơ tuýp 2 như béo phì, hút thuốc, tuổi cao hoặc tăng huyết áp | Có | Có |
| Tim mạch, cơ tim hoặc mạch vành | Có | Có |
| **Có cụm từ ở trích dẫn đầu tiên** | **4/11** | **11/11** |
| **Có cụm từ ở ít nhất một trích dẫn** | **6/11** | **11/11** |

Ví dụ, trước đây câu hỏi về cắt lách lấy các ngưỡng HbA1c. Sau sửa, câu này trích EV2d9669ec85, đúng mục yếu tố có thể ảnh hưởng kết quả xét nghiệm. Với câu hỏi về cá mòi, đoạn phù hợp đã có ở vị trí thứ ba và nay lên đầu. Riêng câu hỏi về tương tác, hệ thống trước đây từ chối do thiếu căn cứ, nay xác định được đúng mục của sản phẩm.

Ollama chạy thêm 11 câu sau sửa, 11/11 có từ khóa ở trích dẫn đầu tiên. Không có mốc Ollama trước sửa cho riêng nhóm này. Đây là bộ câu hỏi tập trung vào lỗi đã biết, đã dùng trong quá trình tinh chỉnh. Khớp từ khóa chỉ đo một phần độ liên quan của nguồn. Cần một bộ câu hỏi mới và người chấm độc lập để đánh giá khả năng khái quát và độ chính xác y khoa.

## 4. Kiểm thử hồi quy và đồng bộ

Cùng bộ 24 tình huống MAS trên Neo4j, chạy riêng offline và Ollama. Mốc trước lấy từ lần đánh giá RAG ngay trước khi làm sạch. Cả hai lần đều có 22 ca trả kết quả và hai ca chủ động báo thiếu dữ liệu đầu vào (`missing_bmi`, `missing_many`).

| Chỉ số | Offline trước → sau | Ollama trước → sau |
|---|---:|---:|
| Định tuyến đúng | 24/24 → 24/24 | 24/24 → 24/24 |
| Chọn đúng chế độ dự đoán | 24/24 → 24/24 | 24/24 → 24/24 |
| Ghi nhật ký kiểm toán | 24/24 → 24/24 | 24/24 → 24/24 |
| Câu trả lời có trích dẫn | 20 → 20 | 20 → 20 |
| Số lượt trích dẫn | 55 → 55 | 45 → 42 |
| Lỗi backend, lỗi định dạng, chuyển sang phương án dự phòng | 0 → 0 | 0 → 0 |
| Vi phạm liều thuốc hoặc chẩn đoán do bộ kiểm tra phát hiện | 0 → 0 | 0 → 0 |
| Thời gian trung vị mỗi ca | 0,217 → 0,238 giây | 0,706 → 0,745 giây |

Thời gian trung vị tăng nhẹ trong lần đo này. Có dùng bộ nhớ đệm và chạy các kiểm thử khác cùng lúc, nên chưa thể kết luận về tốc độ. Trên tám câu Ollama bổ sung, sáu câu có nguồn và hai câu ngoài phạm vi hoặc thuốc lạ được từ chối. Số lượt trích dẫn có thể thay đổi giữa các lần chọn của mô hình.

- **Pytest** trước đây có 146 ca. Sau khi thêm kiểm thử, Neo4j đạt 157/157. Chế độ cục bộ đạt 156, bỏ qua một ca chỉ kiểm tra Neo4j. Xem [kiểm thử mới](../tests/test_kg_cleanup.py).
- **Neo4j** nhập hai lần cho cùng 837 thực thể và 1.105 cạnh. Đã so khớp toàn bộ thực thể, mã EV, bộ ba, liên kết qua nút bằng chứng, nội dung và URL. Mỗi bản ghi có vector 384 chiều, cả năm chỉ mục đều hoạt động. [Kết quả xác minh Neo4j](../outputs/knowledge/neo4j_verification.json).
- **Dựng lại độc lập** cho cùng dữ liệu đồ thị, bằng chứng, bản ghi loại bỏ và cách ly, ngưỡng, bảng rà soát và thống kê. Hai ma trận TF-IDF giống nhau. Vector ngữ nghĩa khớp trong dung sai tuyệt đối 10⁻⁵.
- **Giao diện Chrome** đã kiểm tra trả kết quả theo luồng, dự đoán hồ sơ, liên kết nguồn, biểu đồ SHAP, hình đồ thị và giao diện di động. Không ghi nhận ngoại lệ JavaScript trong kịch bản kiểm thử.

## 5. Cách tái lập

Dùng môi trường của dự án tại thư mục `Project 01`. Khi Neo4j demo cục bộ đã chạy, dùng PowerShell với cấu hình kết nối của dự án.

```powershell
.\.venv\Scripts\python.exe run.py knowledge
.\.venv\Scripts\python.exe run.py neo4j
.\.venv\Scripts\python.exe tools/check_neo4j.py
$env:GRAPH_STORE = 'neo4j'
.\.venv\Scripts\python.exe -m pytest -q
$env:GRAPH_STORE = 'local'
.\.venv\Scripts\python.exe -m pytest -q
```

Pipeline tạo mã EV theo bản gốc trước khi áp dụng các quyết định, rồi kiểm tra lại kiểu và hai đầu quan hệ. Lệnh nhập Neo4j dùng giao dịch để gỡ đúng bộ ba cũ có mã và hai đầu khớp, nạp dữ liệu mới, sau đó loại các thực thể đã nghỉ dùng nếu không còn liên kết. Khi chạy giao diện trong tiến trình đã mở từ trước lúc dựng lại, khởi động lại tiến trình để nạp chỉ mục mới.
