# Đối chiếu kiến trúc MAS với yêu cầu của thầy

Cập nhật ngày 13/11/2026 theo `project_architecture_multiagent_diabet_v1.pdf`, hệ thống có phiên bản `3.0.0`.

## Các thành phần đã triển khai

| Yêu cầu trong PDF | Thành phần trong code | Kết quả trả về |
|---|---|---|
| Patient Data Agent, trang 5–8 | `agents/components.py`, `PatientDataAgent` | Hồ sơ chuẩn hóa, trường còn thiếu, lỗi validation |
| DL Prediction Agent, trang 5 và 8 | `DLPredictionAgent`, `learning/predict.py` | Suy luận từ MLP đã train, xác suất, nhãn, threshold, metadata và SHA-256 |
| Rule-Based Agent, trang 5–6 | `RuleBasedAgent` | Flag có mã quy tắc, điều kiện, căn cứ, nguồn và trạng thái cần review |
| KG/RAG Agent, trang 9 | `KnowledgeRetrievalAgent`, `knowledge/search.py` | Cypher Neo4j, lexical/dense ranking, bằng chứng và URL |
| Coordinator, trang 6–7 | `agents/workflow.py`, `Coordinator` | Điều phối, ghép kết quả, xử lý lỗi và tạo mã yêu cầu |
| Explanation Agent, trang 8 | `ExplanationAgent` | Báo cáo cấu trúc có dự đoán, quy tắc, nguồn và giới hạn |
| Monitoring Agent, trang 5 và 7 | `MonitoringAgent` | SQLite audit theo mã yêu cầu, phiên bản, trạng thái và thời gian |
| Message contract, trang 7–8 | `agents/contracts.py`, `AgentMessage` | `request_id`, `agent`, `status`, `payload`, `evidence`, `version`, `model_version`, `error`, `elapsed_ms` |
| Giao diện và API, trang 3–4 | Flask và web hiện có | Xem quy tắc, Cypher, metadata và tải báo cáo JSON |
| Kiểm thử và đánh giá, trang 10 | `tests/test_mas_architecture.py`, `evaluation/mas.py` | Kiểm thử từng vai trò, lỗi thành phần, toàn bộ workflow và audit |

RL được PDF xếp vào phần mở rộng tùy chọn ở trang 9–11. Phiên bản này tập trung vào các giai đoạn lõi 1–8.

## Cypher và nguồn dữ liệu

Workspace và bài tham khảo được cung cấp chưa có tệp gốc `DB_diabet.cypher` được nhắc trong PDF. Tệp cùng tên trong bản này được xuất từ KG đã có của Project 01, giữ ID bằng chứng và URL nguồn.

```text
neo4j/
  DB_diabet.cypher          Script khởi tạo đầy đủ
  schema.cypher             Constraint, fulltext và vector index
  data/
    project01_entities.csv
    project01_aliases.csv
    project01_evidence.csv   Bằng chứng, nguồn, thuộc tính và embedding
  queries/
    import_entities.cypher
    import_aliases.cypher
    import_evidence.cypher
    neighbors.cypher
    fulltext.cypher
    vector.cypher
    graph_paths.cypher
    evidence_by_ids.cypher
    verify.cypher
```

Đồ thị đang chạy có 842 thực thể, 1.105 quan hệ ngữ nghĩa thuộc 26 loại và 1.105 nút bằng chứng. [Báo cáo làm sạch](KET_QUA_SUA_KG_RAG_LAN_5.md) giải thích thay đổi so với mốc 1.197 quan hệ và cách đồng bộ Neo4j.

Đường chạy KG/RAG mặc định truy vấn Neo4j qua các tệp `.cypher`, rồi xếp hạng bằng lexical và embedding hiện có. Truy vấn dùng tham số. Nhật ký ghi tên tệp, nội dung Cypher, tham số, số dòng và thời gian. Khi Neo4j gặp lỗi, báo cáo ghi trạng thái thành phần và chi tiết lỗi.

Tạo lại CSV và script từ artifact hiện có bằng lệnh sau.

```powershell
.\.venv\Scripts\python.exe run.py export-cypher
```

Khởi động Neo4j rồi import bằng lệnh sau. Python đọc các câu lệnh trong `DB_diabet.cypher`, truyền CSV thành các batch tham số để có thể dùng cả với server Neo4j riêng.

```powershell
.\tools\start_neo4j.ps1
# Mở một terminal khác trong thư mục Project 01
.\.venv\Scripts\python.exe run.py neo4j
```

Để chạy tệp trực tiếp bằng `cypher-shell`, đặt ba CSV trong thư mục import của server, rồi dùng `-f neo4j/DB_diabet.cypher`. Với bản portable, `start_neo4j.ps1` chuẩn bị sẵn các CSV và cấu hình `server.directories.import=import`. Các câu `MERGE` cho phép chạy lại script.

## Mô hình DL được tái sử dụng

Workflow MAS dùng `outputs/ml/full_mlp.joblib` hoặc `screening_mlp.joblib`, tùy các xét nghiệm đã cung cấp. Đây là artifact MLP đã huấn luyện trước đó. Metadata ghi kiến trúc 48–24, tiền xử lý, thứ tự feature gốc và sau biến đổi, calibration, threshold, metric đã lưu và SHA-256 của artifact.

Các mô hình ML khác tiếp tục phục vụ các chức năng so sánh hiện có. Biểu đồ SHAP trên giao diện ghi rõ XGBoost là mô hình phân tích đối chiếu. Phép what-if trong workflow MAS sử dụng MLP cùng chế độ với dự đoán chính.

## Luồng xử lý

```text
Yêu cầu → sinh request_id → Patient Data Agent
  dữ liệu không hợp lệ → báo cáo lỗi → Monitoring Agent
  dữ liệu hợp lệ → Coordinator → DL Prediction Agent
                 → Rule-Based Agent → KG/RAG Agent
                 → tổng hợp → soạn nháp và kiểm duyệt
                 → Explanation Agent → Monitoring Agent → báo cáo
```

Câu hỏi kiến thức chung đi qua validation, quy tắc và truy xuất. Hồ sơ cá nhân phải đủ các trường screening để suy luận. Dữ liệu thiếu trả lỗi có danh sách trường cần bổ sung. Lỗi của DL/KG được thể hiện trong `agent_messages` và `report.errors`, cùng trạng thái `degraded` nếu các thành phần khác vẫn xử lý được.

## Quy tắc và nguồn

| Mã | Điều kiện được kiểm tra |
|---|---|
| R001 | Feature ngoài miền dữ liệu huấn luyện |
| R002 | Glucose thiếu bối cảnh đo |
| R003 | Giá trị khớp ngưỡng trong bằng chứng nguồn |
| R004 | Model trả nhãn 0 trong khi có ngưỡng nguồn khớp |
| R005 | Hồ sơ đang dùng screening |
| R006 | Nhóm giới tính có ít mẫu |
| R007 | Yêu cầu liên quan kê đơn hoặc liều thuốc cá nhân |

Ngưỡng được đọc từ các record có URL của kho tri thức. Kết quả quy tắc ghi rõ trạng thái cần thẩm định chuyên môn. Báo cáo có phần giới hạn và yêu cầu review cho dữ liệu hoặc kết quả mâu thuẫn.

## Điểm vào và kiểm tra

- `POST /api/chat` trả các sự kiện xử lý và báo cáo cuối.
- `POST /api/analyze` trả toàn bộ kết quả JSON, nhận `question`, `profile`, `backend`.
- `GET /api/audit/<request_id>` đọc audit của yêu cầu.
- Tab **Quy tắc & báo cáo** hiển thị flag, metadata DL, Cypher và nút tải JSON.

```powershell
.\.venv\Scripts\python.exe -m pytest -q --basetemp outputs/validation_v3/pytest-tmp -o cache_dir=outputs/validation_v3/pytest-cache
.\.venv\Scripts\python.exe run.py evaluate-mas --backend offline
.\.venv\Scripts\python.exe run.py demo --backend ollama --profile examples/full.json --question 'Đánh giá và giải thích HbA1c'
```

Kết quả mới được lưu trong `outputs/evaluation/mas_v3/`, audit trong `outputs/audit.sqlite`. Chế độ offline chạy các agent xác định, truy vấn Neo4j và giải thích theo mẫu. Lượt chạy Ollama được kiểm tra riêng. Các kết quả này có phiên bản tách với những bảng thực nghiệm đã tạo trước khi thay kiến trúc.
