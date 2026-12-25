# Nguồn dữ liệu và tài nguyên

Dương Trọng Thắng, B23DCCN752, là tác giả bản triển khai Project 01. Dự án sử dụng dữ liệu từ tài liệu tham khảo *Báo cáo Project: Hệ đa agent dự đoán nguy cơ bệnh tiểu đường* trong `Reference/PTHTTM/src/Project`.

## Dữ liệu huấn luyện

CSV nhập từ `Reference/PTHTTM/src/Project/data/diabetes_prediction_dataset.csv`, không tải lại Kaggle. Danh mục thường được dẫn: https://www.kaggle.com/datasets/iammustafatz/diabetes-prediction-dataset. Bản local có 100.000 dòng, tám đặc trưng và nhãn diabetes. Hash, số byte và thời gian nhập nằm trong `data/provenance.json`. Chưa xác minh độc lập nguồn lâm sàng hoặc quyền phân phối lại CSV. Giữ nguyên bản raw; tiền xử lý và split tạo mới trong project.

## Kho bằng chứng

Nhập hai file dữ liệu `kb/processed/records.jsonl` và `kb/seed_urls.csv` từ bài tham khảo. Đây là quan hệ và câu trích máy từ 20 trang Long Châu, không phải toàn văn 20 trang và không phải nội dung bản này tự crawl. KG, bộ chuẩn hóa, ontology validation và các chỉ mục được xây mới. Có thể truy vết mọi evidence về URL; không cam kết nội dung trích máy hoàn toàn chính xác.

Các CSV chấm precision/gộp thực thể được tạo mới với cột đánh giá để trống. Chưa có người chấm thì precision phải là null, không dùng 0,94 từ bài tham khảo.

## Model được tải thật

- LLM CPU: https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct.
- Embedding đa ngôn ngữ: https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2.
- Revision và danh sách kích thước file tại `models/download_manifest.json`.
- Bộ train CSV và bằng chứng RAG không cần tải mới; chỉ tải các model trên và Neo4j Community portable từ https://neo4j.com/deployment-center/.
- Lưu giấy phép đi kèm model khi nhà phát hành cung cấp. Model nhỏ được dùng để chạy được CPU, không nhận là cùng năng lực model 9B của bài tham khảo.

## Tài liệu kỹ thuật đã đối chiếu

- Calibration/FrozenEstimator: https://scikit-learn.org/stable/modules/calibration.html.
- StateGraph: https://reference.langchain.com/python/langgraph/graph/state/StateGraph/add_conditional_edges.
- Neo4j driver: https://neo4j.com/docs/python-manual/current/query-simple/.
- Neo4j Windows: https://neo4j.com/docs/operations-manual/current/installation/windows/.

## Giới hạn để đưa vào báo cáo

Không có patient ID để chia theo bệnh nhân. Mô hình phân loại nhãn đã ghi nhận, không dự đoán tương lai. Không rõ thời điểm đo glucose trong CSV. Nhóm giới tính Other rất nhỏ. Hiệu chỉnh xác suất không chứng minh áp dụng lâm sàng và có thể làm Brier xấu đi. SHAP/what-if không là quan hệ nhân quả. Trích dẫn đúng ID không bảo đảm phát biểu được nguồn hỗ trợ. Cần bác sĩ thẩm định trước mọi sử dụng thực tế.
