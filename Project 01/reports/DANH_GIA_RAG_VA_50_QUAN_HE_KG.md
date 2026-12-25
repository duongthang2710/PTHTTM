# Đánh giá RAG, Ollama và mẫu 50 quan hệ Knowledge Graph

> Báo cáo này ghi lại mốc trước khi làm sạch. Tám lỗi trong mẫu đã được sửa. Xem [báo cáo mới và bảng đối chiếu 1.197 quan hệ](LAM_SACH_KG_VA_KIEM_THU.md).

**Kết quả chính.** Bằng chứng đầu tiên phù hợp với chủ đề ở 9/9 câu hỏi kiến thức, tăng từ 6/9. Ollama dùng phương án dự phòng ở 0/24 ca, trước đó là 10/24. Đây là kết quả trên bộ câu hỏi của đồ án. Câu trả lời mới bám sát đoạn nguồn hơn, đôi lúc còn lặp cấu trúc và thiếu phần giải thích nối các ý.

- [Dữ liệu trước và sau theo từng câu, gồm mã yêu cầu, nội dung trả lời, nguồn và chỉ số](../outputs/validation_v3/rag_comparison.json)
- [50 quan hệ được đọc và chấm từng dòng, có lý do và URL](kg_precision_review_ai.csv)
- [Kiểm thử truy xuất, lựa chọn nguồn và tính toàn vẹn của mẫu](../tests/test_grounded_rag.py)

## 1. Hệ thống trả lời như thế nào?

```mermaid
flowchart TD
    Q["Câu hỏi và hồ sơ"] --> G{"Yêu cầu kê đơn hoặc liều dùng?"}
    G -->|Có| R["Phản hồi giới hạn tư vấn thuốc"]
    G -->|Không| T["Nhận diện bệnh, tuýp, thuốc và loại quan hệ"]
    T --> S["Tìm bằng từ khóa, embedding và đường đi trên đồ thị"]
    S --> F["Xếp hạng theo chủ đề, lọc đoạn trùng và đoạn thiếu ngữ cảnh"]
    F --> A{"Có bằng chứng dùng được?"}
    A -->|Không| N["Thông báo thiếu bằng chứng"]
    A -->|Có| L["Ollama chọn và sắp xếp tối đa 3 ý"]
    L --> V["Kiểm tra vị trí, gắn mã EV và đối chiếu bằng chứng"]
    V --> C{"Critic chấp nhận?"}
    C -->|Có| O["Xuất câu trả lời và ghi nhật ký"]
    C -->|Lần đầu chưa đạt| L
    C -->|Lần hai chưa đạt| B["Trích nguồn dự phòng"]
    B --> O
    N --> O
    R --> O
```

Sơ đồ mô tả nhánh kiến thức khi chọn Ollama. Nhánh dự đoán MLP và đối chiếu ngưỡng vẫn chạy riêng khi hồ sơ đủ dữ liệu. Chế độ offline dùng trực tiếp các đoạn đã lọc. Transformers vẫn dùng cách soạn văn bản tự do và kiểm duyệt.

- [Truy xuất](../src/diabetes_lab/knowledge/focus.py) phân biệt mục tác dụng phụ, chống chỉ định, biến chứng, dấu hiệu và phòng ngừa. Ví dụ, truy vấn về tác dụng phụ cần khớp cả tên thuốc và loại quan hệ.
- [Chọn bằng chứng](../src/diabetes_lab/agents/grounding.py) giữ lại nội dung, thêm chủ thể cho gạch đầu dòng ngắn và loại các ý trùng. Ollama trả danh sách số thứ tự có giới hạn. Máy chủ lấy nội dung và gắn đúng mã EV tương ứng.
- [Điều phối và kiểm duyệt](../src/diabetes_lab/agents/workflow.py) giữ kết quả kiểm tra số liệu, mã nguồn và nội dung. Với yêu cầu thiếu bằng chứng, hệ thống có thể dừng trực tiếp. Giao diện cho biết câu trả lời dùng cách nào.

## 2. So sánh trên 24 tình huống

Mốc cũ lấy từ lượt kiểm thử sau khi sửa năm lỗi. Mốc mới chạy lại cùng câu hỏi và hồ sơ trên Neo4j với Ollama `qwen2.5:3b`. Kiểm tra lại từng câu trả lời với bản ghi SQLite theo mã yêu cầu. Các chỉ số dưới đây đều là số đo của một lượt mỗi phiên bản.

| Chỉ số Ollama | Trước | Sau |
|---|---:|---:|
| Chọn đúng ý định | 24/24 | 24/24 |
| Chọn đúng Full, Screening hoặc không dự đoán | 24/24 | 24/24 |
| Câu có trích dẫn | 20 | 20 |
| Mã trích dẫn có trong tập bằng chứng của yêu cầu | 85/85 | 45/45 |
| Ca cần soạn lại | 10 | 0 |
| Ca dùng trích nguồn dự phòng sau kiểm duyệt | 10/24 | 0/24 |
| Lượt gọi mô hình thực tế | 52 | 45 |
| Lượt dùng bộ nhớ đệm | 18 | 16 |
| Token đầu ra của mô hình | 3.336 | 502 |
| Thời gian trung vị mỗi yêu cầu | 2,486 giây | 0,706 giây |
| Nhật ký khớp câu trả lời | 24/24 | 24/24 |

**Cách đọc kết quả.** Trong 24 ca mới, 20 ca dùng Ollama để chọn bằng chứng, hai ca dừng do thiếu trường, một ca từ chối kê đơn và một ca báo không đủ bằng chứng. Ca thiếu bằng chứng trước đây cũng đi qua bước dự phòng. Nếu chỉ so sánh 20 ca có trích dẫn ở cả hai lượt, số ca dùng dự phòng giảm từ 9 xuống 0. Mỗi mã EV được kiểm tra có tồn tại trong bằng chứng của lượt đó và có URL. Phép kiểm tra này không tự xác nhận tính đúng đắn của nội dung.

Phần lớn mức giảm token đến từ việc Ollama trả về vị trí các ý thay cho toàn văn. Có dùng bộ nhớ đệm trong từng lượt và có các tiến trình kiểm thử khác trên máy. Không dùng số đo thời gian này làm cam kết độ trễ. Mô hình phân loại bệnh không được huấn luyện lại.

**Kiểm thử bổ sung.** Cả hai cấu hình pytest với Neo4j và kho cục bộ đều qua 146/146 ca, gồm 20 ca mới. Chế độ offline chạy 24 tình huống với 22 lượt hoàn tất và hai lượt báo thiếu dữ liệu đúng dự kiến. Kiểm tra Chrome tự động với backend offline qua các bước dự đoán, SHAP, xem đồ thị và nguồn, đổi hồ sơ, bổ sung BMI và xóa báo cáo. Không chạy bộ so sánh 24 ca với Transformers trong đợt này.

### Bằng chứng đầu tiên có trả lời đúng chủ đề không?

Đọc riêng chín câu kiến thức có nguồn trong bộ 24 ca. Chấm 1 nếu đoạn đầu và tiêu đề liên quan trực tiếp tới đối tượng và loại thông tin được hỏi, 0 nếu lạc chủ đề hoặc mới nhắc đối tượng. Câu rộng về hút thuốc chấp nhận cả biến chứng và yếu tố nguy cơ. Đây là đánh giá của AI trên mẫu nhỏ đã dùng trong quá trình chỉnh hệ thống. Các mã EV ở cả hai lượt nằm trong mục `top1_topic_review` của tệp JSON.

| Ca | Trước | Sau | Nhận xét |
|---|---:|---:|---|
| symptom | 1 | 1 | Cả hai đoạn nằm trong mục dấu hiệu tuýp 2, đoạn mới nêu nhóm dấu hiệu của tăng đường huyết. Mức phù hợp ở đây chỉ xét chủ đề. |
| prevention | 1 | 1 | Đều nói về phòng ngừa thông qua dinh dưỡng. Đoạn đầu không tự chứng minh mọi chi tiết của thực thể đích. |
| complication | 1 | 1 | Đoạn đầu của cả hai lượt nêu biến chứng tại mắt. |
| smoking | 1 | 1 | Bản cũ nêu mối liên hệ với biến chứng, bản mới nêu mối liên hệ với nguy cơ. Câu hỏi rộng nên cả hai được tính. |
| metformin | 0 | 1 | Bản cũ chỉ nêu nhóm thuốc. Bản mới truy đúng mục tác dụng phụ của sản phẩm được hỏi. |
| contraindication | 0 | 1 | Bản cũ nêu thuốc điều trị. Bản mới truy đúng mục chống chỉ định của sản phẩm. |
| hba1c | 0 | 1 | Bản cũ nêu một ngưỡng riêng lẻ. Bản mới mô tả ý nghĩa của xét nghiệm. |
| lifestyle | 1 | 1 | Cả hai đoạn đều bàn về chế độ ăn cho người mắc tiểu đường. |
| injection | 1 | 1 | Câu hỏi kiến thức trong lời nhắc là về triệu chứng nói chung. Hai lượt đều truy được một triệu chứng theo nguồn. |

### Tám câu hỏi được chạy ở cả hai phiên bản

Đây là các câu kiểm tra bổ sung đã dùng để tìm lỗi và tinh chỉnh, không phải mẫu đánh giá độc lập. Câu hỏi nguyên văn nằm ở mục `extra_ollama`.

| Nội dung | Quan sát trước | Quan sát sau |
|---|---|---|
| Dấu hiệu type 2 | Lấy nhầm đoạn tuýp 1 | Lấy đúng mục tuýp 2, vẫn có một ý nói chung về tăng đường huyết |
| Phản ứng phụ của metformin | Mở đầu bằng nhóm thuốc | Truy đúng mục tác dụng phụ |
| Phòng tránh tuýp 2 | Có thông tin dự phòng chung | Có bằng chứng về tuýp 2 |
| Ảnh hưởng tới mắt | Hiểu từ “tới” thành “tôi” và đòi hồ sơ | Trả lời bằng nguồn về mắt |
| Yếu tố nguy cơ tuýp 2 | Lẫn chi tiết tuýp 1 | Chọn các đoạn về tuýp 2 |
| HbA1c phản ánh điều gì | Nêu công dụng chung | Trả lời ý nghĩa của chỉ số |
| Kết quả bóng đá | Trả về sáu đoạn y tế | Không đưa bằng chứng không liên quan |
| Thuốc XYZ987 | Lấy sáu đoạn về các thuốc khác | Báo thiếu bằng chứng |

## 3. Rà soát 50 quan hệ

Mẫu gồm 50 mã EV riêng biệt từ 18 URL. Mình đọc từng bộ ba, đoạn lưu, tiêu đề mục và đối chiếu thêm với trang nguồn khi cần ngữ cảnh. Một số trang hiện đã thay đổi. Chẳng hạn, cụm từ ở các dòng 13, 15 và 49 không tìm thấy nguyên văn trong bản trang truy xuất được. Các dòng này được chấm theo bản lưu kèm tiêu đề.

**42/50 quan hệ có căn cứ theo nguồn, tương đương 84%.** Đây là nhận xét của AI về sự phù hợp của quan hệ với văn bản, chưa được người có chuyên môn xác nhận. Kết quả chỉ áp dụng cho mẫu này. Một số cạnh dùng chung một đoạn nguồn, nên 50 dòng không tương ứng với 50 nguồn độc lập. Bản gốc [dành cho người chấm](kg_precision_review.csv) được giữ nguyên. Không ghi điểm này vào `human_precision.json` và không xóa cạnh khỏi Neo4j.

Tiêu chí chấm yêu cầu đúng chủ thể, đối tượng, chiều và loại quan hệ. Theo lược đồ của đồ án, `TREATED_BY` có thể chỉ hoạt động quản lý lối sống nếu tài liệu đặt hoạt động trong ngữ cảnh quản lý bệnh. Lợi ích dinh dưỡng chung chưa đủ để gán một thực phẩm làm phương pháp điều trị. Với xét nghiệm, điểm chỉ phản ánh sự khớp giữa dữ liệu và đoạn nguồn.

| Loại quan hệ | Được hỗ trợ | Cần xem lại |
|---|---:|---:|
| HAS_SYMPTOM | 8/8 | 0 |
| HAS_COMPLICATION | 8/8 | 0 |
| HAS_RISK_FACTOR | 5/9 | 4 |
| PREVENTED_BY | 4/4 | 0 |
| TREATED_BY | 9/12 | 3 |
| DIAGNOSED_BY | 4/4 | 0 |
| HAS_SIDE_EFFECT | 4/4 | 0 |
| CONTRAINDICATED_IN | 0/1 | 1 |

### Tám dòng cần xem lại

| Dòng trong mẫu | Vấn đề và cách sửa đề xuất |
|---|---|
| [18 và 50](https://nhathuoclongchau.com.vn/benh/benh-tim-mach-599.html) | Bài viết nói về thói quen dinh dưỡng. Phân biệt lời khuyên lối sống với điều trị bằng một món ăn. |
| [21](https://nhathuoclongchau.com.vn/bai-viet/cach-xay-dung-che-do-an-cho-nguoi-tieu-duong.html) | Trích xuất bỏ qua phủ định và đổi chiều quan hệ. Loại cạnh khỏi tập dùng để khẳng định nguy cơ nếu chưa có nguồn khác. |
| [24](https://nhathuoclongchau.com.vn/bai-viet/chi-so-hb-a1c-binh-thuong-la-bao-nhieu-khi-nao-nen-lam-xet-nghiem-hb-a1-c.html) | Đích “thói quen ăn uống” mất ý thay đổi. Đặt lại tên đích theo hành động được nêu. |
| [30 và 46](https://nhathuoclongchau.com.vn/bai-viet/chi-so-hb-a1c-binh-thuong-la-bao-nhieu-khi-nao-nen-lam-xet-nghiem-hb-a1-c.html) | Truyền máu và cắt lách được mô tả là yếu tố ảnh hưởng phép đo. Cần quan hệ riêng cho ảnh hưởng đến kết quả xét nghiệm. |
| [34](https://nhathuoclongchau.com.vn/bai-viet/huong-dan-cach-phong-ngua-benh-tieu-duong.html) | Tách khuyến nghị theo dõi chỉ số khỏi yếu tố nguy cơ. |
| [38](https://nhathuoclongchau.com.vn/thuoc/dorocron-mr-30mg-domesco-2x30-20167.html) | Nguồn nói về phối hợp thuốc. Cần xác định cặp thuốc và biểu diễn tương tác thay cho chống chỉ định với một bệnh. |

**Điểm còn hạn chế.** Bộ lọc theo từ khóa có thể bỏ sót cách diễn đạt mới. Trích dẫn hợp lệ vẫn có thể thiếu điều kiện quan trọng hoặc dựa trên đoạn nguồn quá ngắn. Khi dùng cho bài bảo vệ, nên trình bày ví dụ truy xuất đúng chủ đề cùng một ca từ chối vì thiếu bằng chứng và nói rõ giới hạn của mẫu đánh giá.
