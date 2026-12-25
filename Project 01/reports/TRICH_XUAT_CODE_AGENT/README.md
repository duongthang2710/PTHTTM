# Mã nguồn các agent trong Project 01

Bộ trích xuất chứa toàn bộ 9 file Python trong `src/diabetes_lab/agents`, giữ nguyên nội dung và cấu trúc thư mục tương đối để đọc và trình bày code.

Để chạy demo với các mô hình, cấu hình và kho tri thức hiện có, sử dụng project tại `D:/Code/PTHTTM/Project 01` và lệnh `./start_project.ps1 -Ollama` trong PowerShell.

## Bảy vai trò agent chính

| Agent | Nhiệm vụ | Vị trí code trong bộ trích xuất |
|---|---|---|
| Patient Data Agent | Kiểm tra và chuẩn hóa hồ sơ đầu vào. | [PatientDataAgent.run()](<D:/Code/PTHTTM/Project 01/reports/TRICH_XUAT_CODE_AGENT/src/diabetes_lab/agents/components.py:34>) |
| Prediction Agent | Gọi mô hình MLP đã lưu để dự đoán. | [DLPredictionAgent.run()](<D:/Code/PTHTTM/Project 01/reports/TRICH_XUAT_CODE_AGENT/src/diabetes_lab/agents/components.py:75>) |
| Rule Based Agent | Đánh giá các luật và phát hiện mâu thuẫn. | [RuleBasedAgent.run()](<D:/Code/PTHTTM/Project 01/reports/TRICH_XUAT_CODE_AGENT/src/diabetes_lab/agents/components.py:94>) |
| Knowledge Retrieval Agent | Truy xuất bằng chứng qua RAG và Neo4j. | [KnowledgeRetrievalAgent.run()](<D:/Code/PTHTTM/Project 01/reports/TRICH_XUAT_CODE_AGENT/src/diabetes_lab/agents/components.py:220>) |
| Coordinator Agent | Phân loại, điều phối và tổng hợp kết quả. | [Coordinator](<D:/Code/PTHTTM/Project 01/reports/TRICH_XUAT_CODE_AGENT/src/diabetes_lab/agents/workflow.py:96>) |
| Explanation Agent | Đóng gói báo cáo và câu trả lời cuối. | [ExplanationAgent.run()](<D:/Code/PTHTTM/Project 01/reports/TRICH_XUAT_CODE_AGENT/src/diabetes_lab/agents/components.py:253>) |
| Monitoring Agent | Ghi nhật ký và truy xuất lịch sử theo request_id. | [MonitoringAgent.run()](<D:/Code/PTHTTM/Project 01/reports/TRICH_XUAT_CODE_AGENT/src/diabetes_lab/agents/components.py:324>) |

Coordinator nằm trong `workflow.py`. Sáu lớp agent còn lại cùng nằm trong `components.py`.

## Các bước điều phối và giải thích

| Bước | Vị trí code |
|---|---|
| Phân loại yêu cầu | [Coordinator.supervisor()](<D:/Code/PTHTTM/Project 01/reports/TRICH_XUAT_CODE_AGENT/src/diabetes_lab/agents/workflow.py:129>) |
| Kiểm tra dữ liệu | [Coordinator.intake()](<D:/Code/PTHTTM/Project 01/reports/TRICH_XUAT_CODE_AGENT/src/diabetes_lab/agents/workflow.py:178>) |
| Chạy dự đoán | [Coordinator.risk()](<D:/Code/PTHTTM/Project 01/reports/TRICH_XUAT_CODE_AGENT/src/diabetes_lab/agents/workflow.py:215>) |
| Kiểm tra luật | [Coordinator.rules()](<D:/Code/PTHTTM/Project 01/reports/TRICH_XUAT_CODE_AGENT/src/diabetes_lab/agents/workflow.py:253>) |
| Truy xuất tri thức | [Coordinator.knowledge()](<D:/Code/PTHTTM/Project 01/reports/TRICH_XUAT_CODE_AGENT/src/diabetes_lab/agents/workflow.py:275>) |
| Tổng hợp kết quả | [Coordinator.aggregate()](<D:/Code/PTHTTM/Project 01/reports/TRICH_XUAT_CODE_AGENT/src/diabetes_lab/agents/workflow.py:303>) |
| Advisor viết bản nháp | [Coordinator.advisor()](<D:/Code/PTHTTM/Project 01/reports/TRICH_XUAT_CODE_AGENT/src/diabetes_lab/agents/workflow.py:321>) |
| Critic kiểm tra và yêu cầu sửa | [Coordinator.critic()](<D:/Code/PTHTTM/Project 01/reports/TRICH_XUAT_CODE_AGENT/src/diabetes_lab/agents/workflow.py:369>) |
| Tạo báo cáo | [Coordinator.finalize()](<D:/Code/PTHTTM/Project 01/reports/TRICH_XUAT_CODE_AGENT/src/diabetes_lab/agents/workflow.py:422>) |
| Ghi nhật ký | [Coordinator.monitor()](<D:/Code/PTHTTM/Project 01/reports/TRICH_XUAT_CODE_AGENT/src/diabetes_lab/agents/workflow.py:433>) |
| Thứ tự và điều kiện chuyển giữa các node | [Coordinator._build()](<D:/Code/PTHTTM/Project 01/reports/TRICH_XUAT_CODE_AGENT/src/diabetes_lab/agents/workflow.py:461>) |
| Bắt đầu một lượt xử lý | [Coordinator.stream()](<D:/Code/PTHTTM/Project 01/reports/TRICH_XUAT_CODE_AGENT/src/diabetes_lab/agents/workflow.py:537>) |

## Các file hỗ trợ

| File | Nội dung |
|---|---|
| [contracts.py](<D:/Code/PTHTTM/Project 01/reports/TRICH_XUAT_CODE_AGENT/src/diabetes_lab/agents/contracts.py>) | Cấu trúc AgentMessage và mã yêu cầu. |
| [intake.py](<D:/Code/PTHTTM/Project 01/reports/TRICH_XUAT_CODE_AGENT/src/diabetes_lab/agents/intake.py>) | Trích xuất, chuẩn hóa và kiểm tra hồ sơ. |
| [language.py](<D:/Code/PTHTTM/Project 01/reports/TRICH_XUAT_CODE_AGENT/src/diabetes_lab/agents/language.py>) | Kết nối Ollama hoặc mô hình local, sinh văn bản và JSON. |
| [critic.py](<D:/Code/PTHTTM/Project 01/reports/TRICH_XUAT_CODE_AGENT/src/diabetes_lab/agents/critic.py>) | Kiểm tra bản nháp và trích xuất bằng chứng làm phương án dự phòng. |
| [tools.py](<D:/Code/PTHTTM/Project 01/reports/TRICH_XUAT_CODE_AGENT/src/diabetes_lab/agents/tools.py>) | Danh mục công cụ, được dùng trong nhánh single-agent đối chứng. |
| [single.py](<D:/Code/PTHTTM/Project 01/reports/TRICH_XUAT_CODE_AGENT/src/diabetes_lab/agents/single.py>) | Single-agent baseline để so sánh với hệ đa agent. |
| [__init__.py](<D:/Code/PTHTTM/Project 01/reports/TRICH_XUAT_CODE_AGENT/src/diabetes_lab/agents/__init__.py>) | Khởi tạo package agent. |

## Code mô hình và RAG được các agent gọi trong project

| Phần | Vị trí code gốc |
|---|---|
| Dự đoán MLP | [RiskModels.predict()](<D:/Code/PTHTTM/Project 01/src/diabetes_lab/learning/predict.py:16>) |
| Kiến trúc mạng PyTorch | [network()](<D:/Code/PTHTTM/Project 01/src/diabetes_lab/learning/neural.py:11>) |
| Truy xuất bằng chứng | [EvidenceGraph.search()](<D:/Code/PTHTTM/Project 01/src/diabetes_lab/knowledge/search.py:74>) |
| Chọn ứng viên từ Neo4j | [search_candidates()](<D:/Code/PTHTTM/Project 01/src/diabetes_lab/knowledge/neo4j_store.py:96>) |
| Thực thi truy vấn Cypher | [execute_read()](<D:/Code/PTHTTM/Project 01/src/diabetes_lab/knowledge/neo4j_store.py:27>) |
| Khởi tạo Knowledge Graph | [DB_diabet.cypher](<D:/Code/PTHTTM/Project 01/neo4j/DB_diabet.cypher>) |
