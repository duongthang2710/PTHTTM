# Kết quả Project 01 — Dương Trọng Thắng

Tài liệu được tạo từ artifact của bản triển khai mới. Không sử dụng điểm số của bài tham khảo.

## Dữ liệu và ML/DL

CSV gốc 100,000 dòng, loại 3,854 trùng; còn 96,146. Split: {'train': 67302, 'calibration': 7211, 'validation': 7211, 'test': 14422}. Seed 752.

| Bộ | Mô hình | PR-AUC | F1 | Brier thô | Brier hiệu chỉnh |
|---|---|---:|---:|---:|---:|
| full | logistic | 0.8044 | 0.7102 | 0.0344 | 0.0344 |
| full | forest | 0.8652 | 0.7873 | 0.0256 | 0.0266 |
| full | xgboost | 0.8788 | 0.7987 | 0.0245 | 0.0260 |
| full | mlp | 0.8580 | 0.7741 | 0.0272 | 0.0287 |
| screening | logistic | 0.3098 | 0.3726 | 0.0695 | 0.0696 |
| screening | forest | 0.2735 | 0.3540 | 0.0725 | 0.0732 |
| screening | xgboost | 0.3145 | 0.3683 | 0.0691 | 0.0713 |
| screening | mlp | 0.3225 | 0.3716 | 0.0688 | 0.0704 |

Mô hình chọn bằng validation: `{'full': {'model': 'xgboost', 'path': 'full_xgboost.joblib', 'threshold': 0.575}, 'screening': {'model': 'mlp', 'path': 'screening_mlp.joblib', 'threshold': 0.145}}`.

Sigmoid không cải thiện Brier của mọi mô hình trên test; không được mô tả hiệu chỉnh luôn tốt hơn.

## Knowledge Graph

905 thực thể, 1197 quan hệ/bằng chứng, 20 URL, 50 ngưỡng. Có 4 records bị ontology validator loại.

Nguồn là các câu trích xuất từ bài tham khảo, không phải raw full pages tự crawl. Chỉ mục dense dùng model embedding đa ngôn ngữ đã tải thực tế.

50 mẫu precision có cột chấm để trống. Chưa có precision do người đánh giá, không dùng 0,94 của người tham khảo.

Neo4j đã chạy kiểm tra: `{'entities': 905, 'evidence': 1197, 'indexes': [{'name': 'project01_entity_id', 'type': 'RANGE', 'state': 'ONLINE'}, {'name': 'project01_evidence_id', 'type': 'RANGE', 'state': 'ONLINE'}, {'name': 'project01_evidence_text', 'type': 'FULLTEXT', 'state': 'ONLINE'}, {'name': 'project01_evidence_vector', 'type': 'VECTOR', 'state': 'ONLINE'}], 'sample': [{'head': 'Hạ đường huyết', 'relation': 'HAS_RISK_FACTOR', 'tail': 'Đái tháo đường', 'id': 'EVac5323e14c'}, {'head': 'Đường huyết lúc đói', 'relation': 'HAS_RISK_FACTOR', 'tail': 'Đái tháo đường', 'id': 'EVee69936b3b'}, {'head': 'Bệnh tim mạch', 'relation': 'HAS_RISK_FACTOR', 'tail': 'Đái tháo đường', 'id': 'EV505a14c90c'}]}`.

## So sánh hệ thống

### offline

24 tình huống × 4 cấu hình = 96 lượt; lỗi chạy 0.

| Cấu hình | Đúng tuyến | Đúng chế độ ML | Có trích dẫn khi có nguồn | Số liệu cấu trúc | Extractive fallback | Lượt LLM TB | Cache TB |
|---|---:|---:|---:|---:|---:|---:|---:|
| A_collaborative | 95.8% | 100.0% | 100.0% | 100.0% | 0.0% | 0.0 | 0.0 |
| B_without_critic | 95.8% | 100.0% | 100.0% | 100.0% | 0.0% | 0.0 | 0.0 |
| C_vector_only | 95.8% | 100.0% | 100.0% | 100.0% | 8.3% | 0.0 | 0.0 |
| D_single_agent | — | 100.0% | 100.0% | 100.0% | 0.0% | 0.0 | 0.0 |

Đọc toàn bộ summary.csv/case_metrics.csv và file từng tình huống để xem tỷ lệ fallback, lỗi backend, token, thời gian và các vi phạm.

### transformers

24 tình huống × 4 cấu hình = 96 lượt; lỗi chạy 0.

| Cấu hình | Đúng tuyến | Đúng chế độ ML | Có trích dẫn khi có nguồn | Số liệu cấu trúc | Extractive fallback | Lượt LLM TB | Cache TB |
|---|---:|---:|---:|---:|---:|---:|---:|
| A_collaborative | 87.5% | 100.0% | 100.0% | 100.0% | 100.0% | 0.0 | 5.1 |
| B_without_critic | 87.5% | 100.0% | 0.0% | 95.8% | 0.0% | 0.0 | 4.1 |
| C_vector_only | 87.5% | 100.0% | 100.0% | 100.0% | 100.0% | 0.0 | 5.1 |
| D_single_agent | — | 100.0% | 0.0% | 58.3% | 0.0% | 0.2 | 5.8 |

Đọc toàn bộ summary.csv/case_metrics.csv và file từng tình huống để xem tỷ lệ fallback, lỗi backend, token, thời gian và các vi phạm.


Ở cấu hình A, 100.0% câu cuối dùng bằng chứng trích xuất sau khi bản nháp LLM bị bác. Vì vậy tỷ lệ trích dẫn hợp lệ cao không chứng minh model nhỏ đã tự sinh được lời giải thích tốt. Đây là hạn chế quan trọng của model CPU 0.5B; không được mô tả như cùng chất lượng model 9B của bài tham khảo.


## Kiểm thử

Tests: 73, failures: 0, errors: 0.

## Điều phải nêu khi viết báo cáo

- Không gộp offline với LLM thật. Offline chỉ là kiểm tra luồng.
- Model local 0.5B nhỏ hơn 9B của tham khảo. Trả JSON sai, không chọn tool hoặc câu chưa đủ nguồn là lỗi thực nghiệm cần báo.
- Mỗi lần chạy có cache. Số giây và số call không đại diện cold latency nếu cache_hits > 0.
- Các chỉ số kiểm tra cấu trúc, không là chứng nhận đúng y khoa hoặc đánh giá semantic entailment.
- Không suy ra GraphRAG/multi-agent luôn tốt hơn; tập 24 câu do tác giả viết là nhỏ.
- Không có patient ID hoặc dữ liệu ngoài nguồn để đánh giá ngoại kiểm.
- Không có chấm người thì precision KG chưa biết. Tên gần nhau không được tự gộp là cùng nghĩa.
- SHAP là log-odds XGBoost thô. Khi MLP được chọn, đó là mô hình giải thích đối chiếu.
- What-if là độ nhạy, không phải hiệu quả thay đổi lối sống hay điều trị.
- Nguồn và model revision được giữ trong data/provenance.json và models/download_manifest.json.
