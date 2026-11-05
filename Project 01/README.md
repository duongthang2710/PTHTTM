# Project 01 · Dương Diabetes Lab

**Dương Trọng Thắng — B23DCCN752 — D23CTPM01**  
Môn Phát triển hệ thống thông minh · https://github.com/duongthang2710/PTHTTM

Hệ thống kết hợp phân loại dữ liệu tiểu đường, Knowledge Graph và các agent cộng tác để tạo phản hồi có bằng chứng. Đây là bản triển khai mới thay thế hoàn toàn bản cũ; dùng bài tham khảo để đối chiếu chức năng, không sao chép các module thực thi hoặc kết quả đánh giá của tác giả.

## Mở gì trước?

| Mục đích | File/thư mục |
|---|---|
| Chạy ứng dụng | `run.py serve` → http://127.0.0.1:8051 |
| Xem bài làm tuần tự | `notebooks/01_Exploration.ipynb` → `06_Interpretability_and_Limits.ipynb` |
| Đọc code ML/DL | `src/diabetes_lab/learning/` |
| Đọc code KG/RAG | `src/diabetes_lab/knowledge/` |
| Đọc code agent và tool | `src/diabetes_lab/agents/` |
| Kết quả đã chạy | `outputs/` và `reports/RESULTS.md` |
| Nguồn dữ liệu/model | `reports/DATA_SOURCES.md`, `data/provenance.json`, `models/download_manifest.json` |
| Đối chiếu bài tham khảo | `reports/FEATURE_COVERAGE.md` |

## Cấu trúc thư mục

```text
Project 01/
├── run.py                       Điểm chạy duy nhất
├── pyproject.toml               Khai báo package và thư viện
├── .env.example                 Cấu hình mẫu
├── src/diabetes_lab/
│   ├── learning/                Tiền xử lý, EDA, 4 ML/DL, calibration, SHAP, what-if
│   ├── knowledge/               Đọc tài liệu, ontology, xây KG, GraphRAG, Neo4j, review
│   ├── agents/                  LLM adapter, intake, tools, LangGraph, critic, single baseline
│   ├── interface/               Streaming API và bộ nhớ hồ sơ theo phiên
│   └── evaluation/              24 tình huống và 4 cấu hình đối chứng
├── apps/web/                    HTML, CSS và JavaScript giao diện
├── notebooks/                   6 notebook có giải thích và output
├── data/
│   ├── raw/                     Bản sao CSV và bằng chứng tham khảo, giữ nguyên
│   ├── documents/               HTML/PDF/text bổ sung của người dùng
│   └── processed/               Chunks, quan hệ trích mới, tình huống đánh giá
├── outputs/
│   ├── ml/                      Mô hình đã train, splits, metrics, lịch sử MLP
│   ├── knowledge/               KG, evidence, thresholds, index và thống kê
│   ├── evaluation/              Kết quả offline và LLM thật, tách riêng
│   └── llm_cache/               Cache có model/input/output và token
├── reports/                     Bảng, hình, nguồn và ghi nhận cho báo cáo
├── tests/                       Bộ kiểm thử pytest
├── examples/                    Hồ sơ full và screening
├── tools/                       Chạy notebook, Neo4j portable, kiểm tra UI
├── models/                      LLM + embedding đã tải, không đưa lên Git
└── runtime/                     Neo4j portable của riêng project, không cài service
```

## Chạy trên máy hiện tại

Đã có môi trường `.venv`, dữ liệu, mô hình ML/DL, LLM local và chỉ mục embedding:

```powershell
cd 'D:\Code\PTHTTM\Project 01'
.\.venv\Scripts\python.exe run.py serve
```

Mở http://127.0.0.1:8051. Chọn **LLM local · Qwen** để dùng LLM thật. Chọn **Offline · kiểm tra luồng** để kiểm tra kỹ thuật không sinh LLM. **Ollama** cần dịch vụ riêng và model được cấu hình. Giao diện mặc định sáng, có layout điện thoại, cập nhật sau từng agent, bốn tab phản hồi/SHAP/đồ thị/bằng chứng. Hồ sơ được nhớ trong phiên trên máy, có nút xóa.

```powershell
.\.venv\Scripts\python.exe run.py demo --backend transformers --question 'Triệu chứng tiểu đường tuýp 2 là gì?'
.\.venv\Scripts\python.exe run.py demo --backend transformers --question 'Đánh giá và giải thích HbA1c' --profile examples/full.json
.\.venv\Scripts\python.exe run.py doctor
```

Lượt đầu cần nạp model nên chậm hơn. Qwen 0.5B chạy CPU có thể trả JSON sai hoặc thiếu trích dẫn; các fallback được ghi rõ trong trace/usage, không giấu hoặc coi là thành công của LLM.

## Tái tạo từ đầu trên máy khác

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe run.py prepare
.\.venv\Scripts\python.exe run.py download-models
.\.venv\Scripts\python.exe run.py eda
.\.venv\Scripts\python.exe run.py train
.\.venv\Scripts\python.exe run.py explain
.\.venv\Scripts\python.exe run.py knowledge
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe run.py evaluate --backend offline
.\.venv\Scripts\python.exe run.py evaluate --backend transformers --live
.\.venv\Scripts\python.exe run.py serve
```

`prepare` mặc định tìm `../Reference/PTHTTM/src/Project`; có thể chỉ định `--reference 'đường-dẫn'`. Nếu đã có `data/raw`, không cần chạy lại. Các lệnh train/build ghi đè artifact tương ứng. Không tự xóa dữ liệu ngoài project. Không dùng các file joblib từ nguồn không tin cậy.

## ML/DL và phương pháp thực nghiệm

- Loại trùng hoàn toàn trước chia; giữ giới tính Other, không âm thầm bỏ nhóm nhỏ.
- Train 70%, test 15%, calibration 7,5%, validation chọn mô hình/ngưỡng 7,5%; seed 752.
- Logistic Regression, Random Forest, XGBoost và MLP PyTorch. MLP early stopping trên một phần train nội bộ.
- Hai bộ full (8 đặc trưng) và screening (bỏ HbA1c/glucose).
- Sigmoid calibration trên tập riêng; chọn mô hình theo average precision validation; chọn ngưỡng F1 trên validation. Không chọn theo test.
- Báo PR-AUC (average precision), ROC-AUC, precision, recall, F1, Brier và confusion matrix; so sánh Brier thô/hiệu chỉnh.
- SHAP TreeExplainer cho XGBoost thô theo log-odds, local và global. Nếu MLP được chọn, SHAP XGBoost là giải thích mô hình đối chiếu, không phải giải thích trực tiếp MLP.
- What-if giữ các biến còn lại và thay BMI; không diễn giải như tác động nhân quả.

## Knowledge Graph và RAG

Ontology đóng có chín loại quan hệ. Mỗi quan hệ có evidence ID, câu bằng chứng, URL, loại thực thể, thuộc tính ngưỡng khi có. Kiểm tra domain/range, loại trùng, chuẩn hóa tên và alias, xuất danh sách gần trùng để duyệt. Các ngưỡng giữ phép so sánh và cận trên mở/đóng theo dữ liệu nguồn. Không so glucose khi chưa biết bối cảnh đo.

GraphRAG kết hợp embedding đa ngôn ngữ, TF-IDF từ/ký tự, entity linking và duyệt graph tối đa hai bước. Vector baseline dùng cùng nguồn/chỉ mục nhưng bỏ graph expansion. Bằng chứng giữ URL và đồ thị con. Có `explain_feature`, `drug_info`, `graph_neighbors`, `compare_tests` trong tool registry.

Tài liệu mới: đặt HTML/PDF/text có quyền sử dụng vào `data/documents/`, chạy `import_documents()` và `extract_chunks(LanguageClient(...), chunks)` từ `knowledge/documents.py`, rồi `run.py knowledge`. Extraction chỉ giữ câu evidence xuất hiện nguyên văn trong chunk và qua ontology. Không tự nhận trích xuất máy là tri thức đã được bác sĩ xác minh.

`reports/kg_precision_review.csv` có 50 mẫu để chấm `correct=0/1`; `precision_report()` chỉ tính dòng đã chấm. Không dùng precision công bố của bài tham khảo làm kết quả của bản này. `entity_merge_review.csv` dùng để duyệt các cặp tên tương tự; không tự gộp chỉ dựa cosine.

## Neo4j riêng cho project

Đã tải Community portable dưới `runtime/`, Java 25 trên máy được dùng. Không cài Windows service, không thay cấu hình Neo4j khác.

```powershell
# Cửa sổ 1: để tiến trình này chạy, Ctrl+C để dừng
.\tools\start_neo4j.ps1

# Cửa sổ 2: projection idempotent, không DELETE dữ liệu
$env:NEO4J_LOCAL_DEMO='1'
$env:NEO4J_URI='bolt://127.0.0.1:17687'
.\.venv\Scripts\python.exe run.py neo4j
```

Browser http://127.0.0.1:17474. Bản portable demo **chỉ bind loopback**, tắt auth và chứa dữ liệu minh họa công khai. Không mở port này ra mạng. Với DB riêng có auth, dùng `NEO4J_URI/USER/PASSWORD`, bỏ `NEO4J_LOCAL_DEMO`. Projection có nhãn/constraint/index riêng, fulltext và vector index. Công cụ `graph_neighbors` có thể đọc Neo4j khi đặt `GRAPH_STORE=neo4j`; graph cục bộ vẫn phục vụ việc xếp hạng đường đi và demo không cần server.

## Agent và kiểm duyệt

LangGraph điều phối các vai trò: Supervisor phân loại ý định; Intake lấy dữ liệu từ hội thoại/form/bộ nhớ; Risk gọi công cụ dự đoán/SHAP/what-if; Knowledge gọi công cụ truy xuất; Advisor viết bản nháp; Critic kiểm tra số, trích dẫn, liều thuốc và chẩn đoán cá nhân, kết hợp đánh giá LLM. Vòng Risk → Intake xin xét nghiệm, Knowledge tự truy xuất lại và Critic → Advisor đều có giới hạn. Sau hai bản nháp không đạt thì dùng evidence trích xuất, có trace rõ.

LLM adapter có hai backend thật: Transformers local và Ollama. Tool protocol JSON có whitelist, trả lỗi công cụ về model, không eval mã hoặc chạy Cypher do model sinh. Cache và usage ghi riêng số call/token/error/cache-hit; đây không phải mô phỏng gọi tool.

## Notebook và kiểm thử

```powershell
.\.venv\Scripts\python.exe run.py notebooks
.\.venv\Scripts\python.exe -m ipykernel install --prefix .jupyter --name project01
.\.venv\Scripts\python.exe tools/execute_notebooks.py
.\.venv\Scripts\python.exe -m pytest -q --junitxml=outputs/test_results.xml
```

Notebook 02 mặc định đọc kết quả đã train; đặt `RETRAIN=True` để train lại. Notebook 04 mặc định demo offline để mở nhanh; đặt `RUN_LIVE=True` để sinh LLM. Kết quả đánh giá LLM thật nằm riêng trong `outputs/evaluation/transformers`.

Khi mở notebook trong VS Code, chọn Python của `.venv` trong project. Khi đổi model, hãy dùng cache riêng hoặc xóa cache cũ để không trộn các lần thực nghiệm.

## Đọc đúng kết quả

24 tình huống × 4 cấu hình; file từng câu chứa scenario, response, trace, raw drafts và metrics. Citation precision bỏ qua trường hợp không có citation bằng giá trị trống, đồng thời báo cited_evidence để tránh hiểu nhầm 100%. Các chỉ số cấu trúc không chứng minh độ đúng lâm sàng, sự phù hợp từng nguồn hoặc ưu thế tuyệt đối của multi-agent. Đọc `reports/RESULTS.md`, không lấy con số của người tham khảo. Không cộng chung offline và LLM thật, không dùng thời gian có cache làm cold latency.
