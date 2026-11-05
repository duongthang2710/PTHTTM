# Đối chiếu chức năng với bài tham khảo

Mục tiêu là tương đương nhóm chức năng, không sao chép kiến trúc file hoặc tự nhận kết quả của tác giả tham khảo.

| Nhóm chức năng | Hiện thực mới | Khác biệt chủ ý |
|---|---|---|
| EDA + kiểm tra nhãn | learning/train.py: eda, notebook 01 | Tách phân tích vào notebook, đầu ra reports |
| Full và screening | learning/data.py, train.py | Giữ 18 mẫu Other; báo hạn chế nhóm |
| 4 mô hình ML/DL | Logistic, RF, XGBoost, MLP PyTorch | MLP tự viết, kiến trúc 48→24, early stopping |
| Calibration | CalibratedClassifierCV + sigmoid | Calibration và chọn ngưỡng trên hai tập tách biệt |
| Chọn mô hình | PR-AUC validation | Không dùng test để chọn; không mặc định XGBoost thắng |
| SHAP | local và global, learning/predict.py + diagnostics.py | XGBoost raw log-odds được ghi rõ |
| What-if | RiskModels.what_if | Kiểm tra trường được phép, không khẳng định nhân quả |
| Thu nhận tài liệu | knowledge/documents.py | HTML/PDF/text local, không mở hàng loạt tab hay vượt chặn web |
| LLM extraction | extract_chunks, JSON + ontology + verbatim validation | Trích mới là tùy chọn riêng; dữ liệu ban đầu được ghi nhận là tái sử dụng |
| Ontology | knowledge/schema.py | Validate domain/range, source và giới hạn chuỗi |
| Chuẩn hóa/gần trùng | entity_key + alias + CSV review | Không tự gộp khác nghĩa theo cosine |
| Graph | NetworkX MultiDiGraph + JSON | Dựng lại từ evidence, không dùng graph.json của tham khảo |
| Neo4j | knowledge/neo4j_store.py | Projection có namespace riêng, MERGE, không DELETE |
| Fulltext/vector index | Neo4j projection + dense local index | MiniLM đa ngôn ngữ thay BGE-M3 để chạy CPU |
| GraphRAG | Entity linking + 2-hop + dense/lexical ranking | Evidence sentences thay full-page chunks do raw pages không được cung cấp |
| Ngưỡng xét nghiệm | EvidenceGraph.thresholds | Giữ cận mở/đóng; không đoán glucose lúc đói |
| Feature/drug bridge | explain_feature, drug_info, compare_tests | Tool registry tập trung |
| 6 agent | agents/workflow.py | Vai trò và state tập trung, module công cụ riêng, tên flow khác bản tham khảo |
| Tool calling | LanguageClient.tools | Protocol JSON whitelist, dùng cả Transformers và Ollama |
| Intake tự nhiên | regex + LLM + form + session | Đơn vị/BMI/miền giá trị kiểm bằng code |
| Supervisor động | LLM + guard | Có fallback được ghi vào warnings |
| Các vòng phản hồi | Risk→Intake, Knowledge lặp, Critic→Advisor | Bounded graph, trace từng bước |
| Critic | deterministic + LLM, tối đa 2 bản nháp | Lưu raw drafts; hết ngân sách thì extractive fallback |
| Đối chứng single agent | agents/single.py | Cùng tool registry, không nhân bản logic đa agent |
| Giao diện | Flask streaming NDJSON + JS | Layout bàn phân tích riêng, có mobile, JSON và hồ sơ phiên |
| Trace/SHAP/graph/evidence | 4 tab + timeline cập nhật | Không sao chép giao diện Gradio |
| Đánh giá ablation | 24 tình huống mới × 4 cấu hình | Tách offline/live, không chép câu hỏi/kết quả cũ |
| Kiểm thử | tests/ + JUnit XML | Có parser, validation, SHAP, loops, tools, session isolation và API |
| Notebook trình bày | 6 notebook có output | Phân luồng theo giai đoạn dễ tìm |

Những việc cần đánh giá con người không thể thay bằng code: precision y khoa của quan hệ, quyết định gộp các thực thể khác nghĩa và chất lượng câu trả lời lâm sàng. Các biểu mẫu và đường chạy được cung cấp đầy đủ, nhưng không tạo điểm chấm giả.
