# Bảo vệ Dương Diabetes Lab – 12 câu hỏi và cách chỉ code

Mở thư mục `D:\Code\PTHTTM\Project 01` trong VS Code. Nhấn **Ctrl+P**, gõ tên file kèm dòng, ví dụ `components.py:78`. Chọn bản trong `src/diabetes_lab`, tránh bản sao trong `reports/TRICH_XUAT_CODE_AGENT`. Khi đã mở file, dùng **Ctrl+G** để nhảy dòng. **Ctrl+Shift+V** mở bản xem trước tài liệu này kèm biểu đồ.

## 1. Hệ thống giải quyết bài toán gì? Tại sao chia thành nhiều agent?

“Hệ thống của em có thể trả lời câu hỏi từ kho tri thức, đánh giá một hồ sơ bằng mô hình đã học, hoặc kết hợp hai việc. Em tách các bước để truy được xác suất do mô hình nào tính, cảnh báo do luật nào sinh và câu trả lời dựa trên đoạn trích nào. Nếu một bước lỗi, em có thể lần theo mã yêu cầu. Đổi lại, em phải quản lý trạng thái và thời gian xử lý qua nhiều bước.”

Mở [workflow.py](src/diabetes_lab/agents/workflow.py#L562) ở dòng 562 để chỉ đồ thị LangGraph. Các cạnh có điều kiện quyết định bước tiếp theo. Các bước này có thể chạy trong cùng một tiến trình Python.

## 2. Có bao nhiêu agent? Từng agent nhận gì và gửi gì?

“Theo [bảng đối chiếu kiến trúc](reports/DOI_CHIEU_YEU_CAU_KIEN_TRUC.md), em có **7 thành phần chính**, gồm 6 agent chuyên trách và Coordinator. Trong [báo cáo câu 44](../Thi/Project/sections/05-agents.tex#L14), em trình bày thêm Advisor và Critic thành **9 vai trò**. Hai vai trò đó là phương thức của Coordinator. Đồ thị có **10 node** vì phần điều phối có cả supervisor và aggregate.”

| Vai trò | Mở ở đâu | Đầu vào → đầu ra |
|---|---|---|
| Patient Data | [components.py:32](src/diabetes_lab/agents/components.py#L32) | Câu hỏi, form, lịch sử → hồ sơ đã chuẩn hóa, trường thiếu hoặc lỗi |
| Coordinator | [workflow.py:108](src/diabetes_lab/agents/workflow.py#L108), 141, 348 | Quản lý luồng, chọn nhánh và tập hợp kết quả |
| DL Prediction | [components.py:70](src/diabetes_lab/agents/components.py#L70) | Hồ sơ hợp lệ → xác suất, ngưỡng, nhãn, chế độ, phiên bản. Trong thông điệp có tên DiabetesPredictionAgent |
| Rule-Based | [components.py:100](src/diabetes_lab/agents/components.py#L100) | Hồ sơ, dự đoán, câu hỏi → cờ cảnh báo, nguồn và yêu cầu xem xét |
| Knowledge Retrieval | [components.py:208](src/diabetes_lab/agents/components.py#L208) | Câu hỏi và kết quả luật → đoạn trích, URL, dấu vết truy vấn |
| Advisor | [workflow.py:366](src/diabetes_lab/agents/workflow.py#L366) | Bằng chứng → chọn câu hoặc soạn bản nháp tùy backend |
| Critic | [workflow.py:428](src/diabetes_lab/agents/workflow.py#L428) | Bản nháp và bằng chứng → chấp nhận, yêu cầu sửa hoặc dùng trích dẫn dự phòng |
| Explanation | [components.py:254](src/diabetes_lab/agents/components.py#L254) | Các kết quả → báo cáo có cảnh báo, nguồn và giới hạn |
| Monitoring | [components.py:325](src/diabetes_lab/agents/components.py#L325) | Báo cáo và trace → nhật ký SQLite trong `outputs/audit.sqlite` |

Chỉ [Case ở dòng 29](src/diabetes_lab/agents/workflow.py#L29) để giải thích trạng thái chung của một lượt. Mở [AgentMessage dòng 20](src/diabetes_lab/agents/contracts.py#L20) để chỉ phong bì kết quả của agent, gồm request_id, agent, status, payload, evidence, version, lỗi và thời gian. Các node trả phần trạng thái cần cập nhật. Không cần gửi HTTP giữa từng cặp agent.

## 3. Dữ liệu gồm mấy tập? Nặng bao nhiêu sau giải nén?

“Em có hai nhóm đầu vào, gồm một bộ dữ liệu bảng để học và một kho bằng chứng để tra cứu. Trên đĩa có ba tệp thô. Riêng bảng học được chia thành bốn phần.”

| Tệp trong [data/raw](data/raw) | Byte | Mục đích |
|---|---:|---|
| diabetes.csv | 3.910.357 | 3,910 MB, xấp xỉ 3,73 MiB. Tám biến đầu vào và nhãn diabetes |
| evidence_records.jsonl | 748.068 | 1.202 dòng bằng chứng ban đầu |
| source_urls.csv | 2.313 | Danh mục 20 URL |
| Tổng | 4.660.738 | 4,661 MB, xấp xỉ 4,44 MiB |

Đây là kích thước tệp thô thực tế, chưa cộng mô hình, chỉ mục và môi trường Python. Mở [provenance.json](data/provenance.json) để chỉ nguồn nhập. CSV được sao chép từ bộ tham khảo, metadata dẫn tới Diabetes Prediction Dataset trên Kaggle và ghi rõ chưa xác minh độc lập nguồn gốc CSV.

Mở [data_summary.json](outputs/ml/data_summary.json) rồi [data.py:11–38](src/diabetes_lab/learning/data.py#L11). 100.000 dòng trừ 3.854 trùng còn 96.146, khoảng 8,82% nhãn 1. Chia phân tầng với seed 752.

| Phần | Số dòng | Mục đích |
|---|---:|---|
| Train 70% | 67.302 | Học tham số. MLP tách tiếp 12% bên trong phần này để theo dõi dừng sớm |
| Calibration 7,5% | 7.211 | Hiệu chỉnh xác suất bằng sigmoid |
| Validation 7,5% | 7.211 | Chọn ngưỡng theo F1 và so sánh mô hình theo AP |
| Test 15% | 14.422 | Báo cáo kết quả cuối trên dữ liệu giữ riêng |

## 4. KB xây từ bao nhiêu nguồn? Có phải 26 link? Có PDF không?

“Em dùng **20 URL thuộc cùng một website Nhà thuốc Long Châu**. Con số 26 là số loại quan hệ của đồ thị. Hai mươi trang này cùng một nhà xuất bản nên mức độ độc lập của nguồn còn hạn chế.”

1. Mở [source_urls.csv](data/raw/source_urls.csv) để chỉ danh sách, rồi [evidence_records.jsonl](data/raw/evidence_records.jsonl) dòng 1. Chỉ lần lượt head ‘Đái tháo đường’, relation HAS_RISK_FACTOR, tail ‘Thiếu sản xuất insulin của tuỵ’, câu evidence và source_url. URL giúp truy nguyên, ứng dụng dùng bản trích đã lưu khi trả lời.
2. Mở [pipeline.py:18](src/diabetes_lab/knowledge/pipeline.py#L18). Hàm build_knowledge đọc JSONL, cộng bản ghi mới nếu có, kiểm tra cấu trúc, lọc trùng, áp dụng quyết định rà soát và chuẩn hóa thực thể. Từ 1.202 dòng, 4 bị loại, 1 trùng, 1.197 qua rà soát, 92 cách ly, còn 1.105. 185 bản sửa nằm trong thống kê rà soát.
3. Chỉ [stats.json](outputs/knowledge/stats.json) và [báo cáo KG](../Thi/Project/sections/04-knowledge.tex). Có 776 thực thể, 1.105 cạnh gắn bằng chứng, 928 bộ ba khác nhau, 26 loại quan hệ và 45 bản ghi ngưỡng. Một bộ ba có thể có nhiều câu làm căn cứ.
4. PDF báo cáo và đề bài có trong workspace. **KB hiện tại không dùng PDF làm nguồn.** [documents.py:13,62,72](src/diabetes_lab/knowledge/documents.py#L13) hỗ trợ PdfReader. Để bổ sung, đặt PDF có lớp văn bản trong `data/documents`, gọi import_documents() để chia đoạn, rồi extract_chunks(client, chunks) với client LLM tương thích để tạo new_records.json. Mã kiểm tra câu trích thuộc đoạn gốc và quan hệ hợp lệ. Rà soát rồi mới dựng lại bằng `run.py knowledge` và đồng bộ Neo4j bằng `run.py neo4j`. Chỉ chép PDF vào thư mục chưa đủ. Hai lệnh cuối thay đổi dữ liệu nên không cần chạy lúc bảo vệ.

## 5. File Cypher ở đâu? Nó có vai trò gì?

Tên đúng là **Cypher**, ngôn ngữ truy vấn đồ thị của Neo4j. KB là kho tri thức, KG là cách biểu diễn bằng thực thể và quan hệ, Neo4j lưu và truy vấn đồ thị. RAG lấy bằng chứng phù hợp để hỗ trợ tạo câu trả lời.

- Mở [DB_diabet.cypher](neo4j/DB_diabet.cypher) dòng 6–10 để chỉ ràng buộc ID duy nhất, chỉ mục văn bản và vector 384 chiều. Dòng 13–20 dọn bản ghi cũ có điều kiện. Từ dòng 22, LOAD CSV đọc dữ liệu và MERGE tìm hoặc tạo node theo ID. Đây là script dựng dữ liệu, có DELETE nên khi demo chỉ đọc.
- Mở [neighbors.cypher](neo4j/queries/neighbors.cypher) dòng 1–6. MATCH tìm thực thể kề, WHERE lọc cạnh có mã bằng chứng, MATCH tiếp nối mã với node bằng chứng, RETURN trả câu trích và URL. [search.py:68,95](src/diabetes_lab/knowledge/search.py#L68) là nơi xem cách tra cứu. Chế độ local dùng chỉ mục và đồ thị cục bộ.
- Khi Neo4j đã chạy, mở [Neo4j Browser](http://127.0.0.1:17474) và minh họa bằng truy vấn chỉ đọc sau. Mỗi dòng trả về cho biết hai thực thể liên hệ thế nào và dựa vào câu nào.

```cypher
MATCH (a:Project01Entity)-[r:HAS_SYMPTOM]->(b:Project01Entity)
MATCH (e:Project01Evidence {id: r.evidence_id})
RETURN a.name, type(r), b.name, e.id, e.text, e.url
LIMIT 5
```

## 6. Các nguồn mâu thuẫn thì xử lý thế nào? Cảnh báo ở đâu?

**Hỏi rõ loại mâu thuẫn trong câu trả lời.**

- **Hai tài liệu trái nhau.** Hệ lưu riêng câu trích, ID và URL. [pipeline.py:43](src/diabetes_lab/knowledge/pipeline.py#L43) dùng cả URL và câu trích khi lọc trùng. [cleanup.py](src/diabetes_lab/knowledge/cleanup.py) và [nhật ký rà soát](outputs/knowledge/cleanup_audit.csv) cho thấy bước sửa hoặc cách ly bản ghi. [search.py:274](src/diabetes_lab/knowledge/search.py#L274) xét loại xét nghiệm, bối cảnh, đơn vị, toán tử và khoảng giá trị. Hai ngưỡng khác bối cảnh có thể cùng hợp lệ. **Chưa có bộ tự động phát hiện và phân xử mọi bất đồng giữa hai tài liệu**. Nếu cùng điều kiện mà vẫn trái nhau, cần đối chiếu hai trích dẫn và nhờ chuyên môn rà soát. Có thể đề xuất bổ sung cờ riêng theo điều kiện, thời điểm và độ tin cậy của nguồn.
- **Mô hình và KB trái nhau.** [components.py:88](src/diabetes_lab/agents/components.py#L88) lọc điều kiện khớp đúng thực thể bệnh. [Dòng 148–160](src/diabetes_lab/agents/components.py#L148) kiểm tra `if matched and prediction and prediction["label"] == 0:`. Khi đó R004 giữ nhãn 0, gắn ID ngưỡng, URL và yêu cầu xem xét. Luật này chỉ bắt chiều vừa mô tả. Không có điều kiện khớp chưa đủ để kết luận KB phản đối nhãn 1.
- **Form khác với câu nhập.** Cuối [intake.py](src/diabetes_lab/agents/intake.py#L174), trường form được ghi sau thông tin trích từ câu hỏi và dữ liệu phiên nên có ưu tiên cao nhất. Phép đo glucose mới xóa bối cảnh cũ.
- **Bản nháp thiếu căn cứ.** [critic.py:33](src/diabetes_lab/agents/critic.py#L33) và [workflow.py:428](src/diabetes_lab/agents/workflow.py#L428) kiểm tra bản nháp, có thể yêu cầu sửa một lần rồi dùng trích dẫn dự phòng. Kiểm tra căn cứ vẫn phụ thuộc chất lượng tài liệu.

Mở [components.py:107–198](src/diabetes_lab/agents/components.py#L107) để chỉ 7 mã. R001 ngoài khoảng train, R002 thiếu bối cảnh glucose, R003 khớp ngưỡng có nguồn, R004 xung đột nêu trên, R005 dùng screening, R006 nhóm Other ít mẫu, R007 yêu cầu kê đơn hoặc liều thuốc. Chỉ cần một cờ có severity bằng review thì review_required bật. [lab.js:97,117](apps/web/static/lab.js#L97) hiển thị cờ và cảnh báo trên web. Đây là tín hiệu cần xem xét, chưa có bước tự gửi thông báo cho bác sĩ.

## 7. Huấn luyện mấy mô hình? Mỗi mạng có mấy lớp, nặng bao nhiêu?

Mở [train.py:41](src/diabetes_lab/learning/train.py#L41). Có **4 thuật toán × 2 bộ đặc trưng = 8 cấu hình**. Logistic Regression, Random Forest, XGBoost là ba phương pháp ML đối chứng. MLP là mạng học sâu cho dữ liệu bảng. Mô hình ngôn ngữ và mô hình embedding có nhiệm vụ riêng.

| MLP | Trường gốc | Sau tiền xử lý | Kích thước mạng | Tham số học | Tệp joblib |
|---|---:|---:|---|---:|---:|
| full | 8 | 15 | 15 → 48 → 24 → 1 | 1.969 | 13.748 byte |
| screening | 6 | 13 | 13 → 48 → 24 → 1 | 1.873 | 12.913 byte |

Screening dùng gender, age, hypertension, heart_disease, smoking_history và bmi. Full thêm HbA1c_level và blood_glucose_level. Thiếu một trong hai xét nghiệm thì MLP screening bỏ cả hai cột xét nghiệm. Luật vẫn có thể xét giá trị đã cung cấp.

Chỉ [data.py:38](src/diabetes_lab/learning/data.py#L38). Các biến số được điền trung vị khi cần và chuẩn hóa. One-hot tạo 3 cột giới tính và 6 cột lịch sử hút thuốc. Full có 6 cột số + 9 cột one-hot. Screening có 4 + 9.

Chỉ [neural.py:11–19](src/diabetes_lab/learning/neural.py#L11). Cả hai có **2 lớp ẩn, 3 lớp Linear có trọng số**. Nếu tính cả đầu vào, sơ đồ có 4 tầng. Sequential có 6 module gồm Linear, ReLU, Dropout 0,15, Linear, ReLU, Linear. ReLU tạo phi tuyến. Dropout tạm tắt ngẫu nhiên một phần kích hoạt khi học. Lớp cuối cho một logit. Mỗi Linear có (số đầu vào + 1 bias) × số đầu ra tham số. Full có 16×48 + 49×24 + 25 = 1.969. Tệp joblib còn chứa tiền xử lý, hiệu chỉnh và metadata.

## 8. Thêm hoặc bớt lớp thì sao?

“Thêm lớp có thể giúp học tương tác phức tạp hơn, đồng thời tăng chi phí và nguy cơ quá khớp. Bớt lớp có thể nhanh hơn, nhưng mạng quá nhỏ dễ bỏ sót quan hệ. Em chưa có thí nghiệm chứng minh hai lớp là tối ưu.”

Ví dụ chèn Linear(24, 24) và ReLU trước đầu ra sẽ thêm 600 tham số. Đổi 48 thành 64 là tăng chiều rộng. Tăng epoch là tăng số lượt học. Muốn so độ sâu, giữ nguyên split, quy trình tiền xử lý và ngân sách huấn luyện, so 1, 2, 3 lớp ẩn qua nhiều seed trên validation, đo AP, F1, độ hiệu chỉnh và thời gian. Chốt cấu hình trước khi xem test.

## 9. Visualize ở đâu và giải thích thế nào?

Mở [notebook 02](notebooks/02_Models_and_Calibration.ipynb), kéo tới bảng kết quả rồi ba hình ở các ô 6–7, đếm cả ô Markdown. Có thể xem output đã lưu, không cần train lại. [train.py:132–154](src/diabetes_lab/learning/train.py#L132) vẽ và lưu các đường so sánh.

![Precision–Recall full](reports/figures/pr_full.png)

**Precision–Recall.** Trục ngang là tỷ lệ phát hiện trong số mẫu dương thật. Trục dọc là tỷ lệ đúng trong số mẫu bị dự đoán dương. Mỗi điểm ứng với một ngưỡng. Khi cố bắt thêm mẫu dương, mô hình có thể báo nhầm nhiều hơn. Ở recall khoảng 0,8, đường xanh lá XGBoost cao hơn đường đỏ MLP trên hình full. AP tóm tắt đường cong, càng cao càng tốt. Mã dùng average_precision_score và đặt tên trường pr_auc. AP 0,88 không có nghĩa accuracy 88%. [Mở hình screening](reports/figures/pr_screening.png) để thấy chất lượng xếp hạng giảm khi thiếu hai xét nghiệm.

![Hiệu chỉnh full](reports/figures/calibration_full.png)

**Reliability.** Trục ngang là xác suất dự đoán trung bình của từng nhóm, trục dọc là tỷ lệ dương thật trong nhóm đó. Đường chấm chéo thể hiện hiệu chỉnh lý tưởng. Điểm đỏ gần (0,75, 0,36) cho thấy MLP dự đoán cao hơn tỷ lệ quan sát trong nhóm đó. Đường xanh dương khá sát đường chéo ở nhiều khoảng dù AP thấp hơn. Khả năng xếp hạng và độ sát của xác suất là hai tiêu chí riêng. [Xem screening](reports/figures/calibration_screening.png).

**Loss theo epoch.** Ô 7 vẽ validation_bce của full. Trục ngang là epoch, trục dọc là lỗi cross-entropy trên phần giữ lại nội bộ, thấp hơn tốt hơn. [neural.py:37–72](src/diabetes_lab/learning/neural.py#L37) dùng AdamW, BCEWithLogitsLoss, batch 512, tối đa 24 epoch, lưu trọng số tốt nhất và dừng sau 4 lượt không cải thiện đủ. [Full](outputs/ml/full_mlp_history.json) tốt nhất ở epoch 24, BCE khoảng 0,09185. [Screening](outputs/ml/screening_mlp_history.json) tốt nhất ở epoch 10, dừng ở 14. Chỉ một đường validation chưa đủ kết luận quá khớp.

**Nếu được hỏi SHAP**, mở [hình full](reports/figures/shap_full.png) rồi [predict.py:81–103](src/diabetes_lab/learning/predict.py#L81). TreeExplainer giải thích XGBoost theo log-odds thô. Độ lớn SHAP cho biết mức đóng góp, dấu cho biết hướng nếu đang xem giá trị có dấu. Không dùng hình này để khẳng định từng biến làm xác suất MLP thay đổi bao nhiêu.

## 10. Cuối cùng chọn mô hình nào?

| Thuật toán | AP validation full | AP test full | AP validation screening | AP test screening |
|---|---:|---:|---:|---:|
| Logistic Regression | 0,8021 | 0,8044 | 0,3133 | 0,3098 |
| Random Forest | 0,8654 | 0,8652 | 0,2786 | 0,2735 |
| XGBoost | **0,8807** | 0,8788 | 0,3268 | 0,3145 |
| MLP | 0,8564 | 0,8580 | **0,3277** | 0,3225 |

“Khi so sánh thực nghiệm, em chọn theo AP validation vì lớp dương chỉ khoảng 8,82%. XGBoost thắng full và MLP thắng screening. Riêng nhánh dự đoán của hệ đa agent được lập trình dùng MLP ở cả hai chế độ để thực hiện vai trò DL Prediction.”

1. [train.py:81–98](src/diabetes_lab/learning/train.py#L81) hiệu chỉnh rồi thử 137 ngưỡng từ 0,02 đến 0,70 để tối đa F1 validation cho từng mô hình. F1 cân bằng precision và recall bằng trung bình điều hòa.
2. [train.py:137](src/diabetes_lab/learning/train.py#L137) chọn mô hình theo AP validation. [registry.json](outputs/ml/registry.json) lưu full XGBoost ngưỡng 0,575 và screening MLP 0,145 cho strategy selected.
3. [components.py:78](src/diabetes_lab/agents/components.py#L78) gọi strategy dl. [metrics.json](outputs/ml/metrics.json) ghi MLP full ngưỡng **0,630**, F1 test 0,7741. MLP screening ngưỡng **0,145**, F1 test 0,3716. Chênh lệch AP validation screening giữa MLP và XGBoost chỉ khoảng 0,0009. Chưa có cơ sở nói MLP luôn tốt hơn.

## 11. Bấm Submit thì dữ liệu đi đâu, kết quả về đâu?

1. [lab.js:166–190](apps/web/static/lab.js#L166) chặn reload, gom FormData, gửi POST /api/chat với question, profile, profile_mode và backend. Web dùng replace cho form.
2. [server.py:101–148](src/diabetes_lab/interface/server.py#L101) nhận JSON, kiểm tra yêu cầu, lấy phiên theo cookie, xử lý hồ sơ qua chat_inputs và gọi Coordinator.stream.
3. [workflow.py:644–693](src/diabetes_lab/agents/workflow.py#L644) tạo request_id và trạng thái ban đầu, tính ý định sơ bộ bằng rule_route, chạy LangGraph. [Dòng 577–641](src/diabetes_lab/agents/workflow.py#L577) cho thấy node đầu tiên là intake. Thiếu trường bắt buộc khi cần đánh giá thì đi finalize và monitor.
4. Supervisor chọn ask, assess hoặc both. Ask đi thẳng sang rules, bỏ qua risk. Khi cần đánh giá và đủ trường, risk gọi MLP. Nếu screening, luồng quay về intake để ghi chú cần xét nghiệm rồi dùng tiếp dự đoán đã có.
5. Rules tính cảnh báo. Yêu cầu kê đơn hoặc liều thuốc đi thẳng đến finalize. Nhánh thường qua knowledge, có thể thử tìm lần hai khi chưa có bằng chứng và không có lỗi. Aggregate tập hợp kết quả, advisor tạo nội dung, critic kiểm tra nếu bật, finalize đóng gói, monitor ghi log.
6. [server.py:148–161](src/diabetes_lab/interface/server.py#L148) trả nhiều dòng JSON ngay trên kết nối POST, lưu hồ sơ và hội thoại theo phiên, cuối cùng gửi done. [lab.js:213–215](apps/web/static/lab.js#L213) nhận state, gọi render(msg.data) cập nhật màn hình. Theo dõi bằng F12 → Network → chat → Payload và Response. Tìm prediction, warnings, trace và request_id.

## 12. Chỉ chính xác dòng Deep Learning nhận đầu vào

| Nhấn Ctrl+P rồi gõ | Chỉ vào đâu và nói gì |
|---|---|
| [workflow.py:230](src/diabetes_lab/agents/workflow.py#L230) | `p = s["profile"]` rồi invoke chuyển hồ sơ từ trạng thái cho agent |
| [components.py:78](src/diabetes_lab/agents/components.py#L78) | `prediction = self.models.predict(profile, strategy="dl")` là chỗ agent gọi dịch vụ dự đoán |
| [predict.py:16](src/diabetes_lab/learning/predict.py#L16) | Chọn full hoặc screening, nạp tệp MLP đã train và giữ trong bộ nhớ |
| [predict.py:30](src/diabetes_lab/learning/predict.py#L30) | Tạo DataFrame một dòng theo thứ tự b["features"]. Dòng 31 gọi `b["calibrated"].predict_proba(x)[0, 1]` lấy xác suất lớp 1 sau hiệu chỉnh |
| [neural.py:82](src/diabetes_lab/learning/neural.py#L82) | **Đây là dòng mạng trực tiếp nhận tensor khi dự đoán**. X đã qua tiền xử lý, đổi sang float32, chuyển tensor, gọi net rồi sigmoid |
| [predict.py:35–43](src/diabetes_lab/learning/predict.py#L35) | So sánh p với threshold của bundle để lấy nhãn. [workflow.py:239,257](src/diabetes_lab/agents/workflow.py#L239) đọc payload và đưa prediction về trạng thái chung |

Nếu thầy hỏi **lúc huấn luyện**, mở [neural.py:57](src/diabetes_lab/learning/neural.py#L57). `net(xt[batch])` nhận một lô dữ liệu, loss so với yt[batch], backward tính gradient, opt.step cập nhật trọng số. Khi submit, net.eval và torch.no_grad dùng trọng số đã lưu. Câu hỏi tiếng Việt không được truyền nguyên văn vào MLP.

## Kịch bản demo cuối buổi

Trong PowerShell tại Project 01, có thể dùng cấu hình cục bộ sau rồi vào [web](http://127.0.0.1:8051) chọn offline. Nếu cần trình diễn Neo4j, dùng `.\start_project.ps1` trong cửa sổ mới thay cho cấu hình local.

```powershell
$env:GRAPH_STORE = 'local'
.\.venv\Scripts\python.exe run.py serve
```

1. Xóa phiên, bỏ trống form, hỏi “Triệu chứng tiểu đường tuýp 2 là gì?” để chỉ đường dẫn bằng chứng và nhánh bỏ qua dự đoán.
2. Dùng [full.json](examples/full.json), nhập nữ, 52 tuổi, tăng huyết áp 1, bệnh tim 0, chưa từng hút thuốc, BMI 28, HbA1c 6,7, glucose 150 mg/dL, bối cảnh chưa rõ. Hỏi “Đánh giá nguy cơ của tôi”. Lượt chạy offline trả **0,55723 < 0,630 → nhãn 0**, đồng thời có cảnh báo thiếu bối cảnh, khớp ngưỡng và mâu thuẫn. Mở [test R004](tests/test_mas_architecture.py#L100) nếu cần chứng minh bằng kiểm thử.
3. Xóa phiên, dùng [screening.json](examples/screening.json), nam, 48 tuổi, tăng huyết áp 0, bệnh tim 0, đã bỏ hút thuốc, BMI 29, không nhập xét nghiệm. Cùng câu hỏi cho **0,05362 < 0,145 → nhãn 0** và nhắc bổ sung xét nghiệm. Hai mẫu là hai hồ sơ khác nhau nên không thể quy toàn bộ chênh lệch cho hai xét nghiệm.

Kết thúc bằng cách chỉ ngược từ cảnh báo trên web → luật R004 → prediction → dòng 82 của mạng. Các con số là đầu ra của mô hình trên dữ liệu dự án, không đủ để xác nhận hoặc loại trừ bệnh.
