# Hiểu hệ thống và trả lời vấn đáp Project 01

**Project:** Dương Diabetes Lab — Multi-Agent Development for Diabetes  
**Phạm vi:** mô tả mã nguồn MAS phiên bản `3.0.0` đang có trong workspace và trả lời chi tiết các câu 39–51 trong ngân hàng câu hỏi.  
**Cách đọc:** bắt đầu từ phần 1–5 để hiểu hệ thống, sau đó học phần 6 để luyện trả lời từng câu.

> **Lưu ý về phiên bản:** Tài liệu ôn tập 51 câu và báo cáo thực nghiệm cũ có mô tả nhánh `full` chọn XGBoost theo registry. Registry đó vẫn tồn tại, nhưng **Prediction Agent trong workflow MAS 3.0 hiện gọi chiến lược `dl`, tức dùng MLP cho cả `full` và `screening`**. Những con số ablation và lượt fallback của báo cáo cũ cũng thuộc lần đánh giá/kiến trúc cũ; không tự gán cho bản 3.0. Tài liệu này phân biệt rõ hai phần.

---

## 1. Hệ thống giải quyết bài toán gì?

Project xây dựng một ứng dụng chạy cục bộ, nhận **câu hỏi về tiểu đường** và/hoặc **hồ sơ gồm các đặc trưng sức khỏe**. Ứng dụng có thể:

1. Kiểm tra và chuẩn hóa hồ sơ người dùng.
2. Nếu có đủ dữ liệu cần thiết, gọi mô hình MLP để ước lượng xác suất nhãn `diabetes=1` trong dataset.
3. Áp dụng các quy tắc minh bạch để đánh dấu trường hợp cần xem xét, ví dụ thiếu bối cảnh đo glucose hoặc kết quả mô hình và bằng chứng ngưỡng không thống nhất.
4. Truy xuất các câu bằng chứng, URL và quan hệ từ Knowledge Graph và các chỉ mục văn bản/vector.
5. Soạn, kiểm tra, ghép câu trả lời cùng nguồn và cảnh báo.
6. Hiển thị kết quả, trạng thái từng bước, thông tin mô hình, đồ thị, bằng chứng và báo cáo có thể tải.
7. Lưu thông tin phiên và audit để kiểm tra lại từng yêu cầu.

**Giới hạn cần nhớ:** đây là prototype phục vụ học tập. Xác suất gắn với nhãn của dataset, không phải kết luận chẩn đoán hay xác suất mắc bệnh trong tương lai đã được thẩm định lâm sàng.

### 1.1. Ba thành phần AI dễ bị nhầm

| Thành phần | Đầu vào → đầu ra | Vai trò trong project |
|---|---|---|
| **MLP** | Hồ sơ bảng → xác suất và nhãn | Dự đoán `diabetes` từ các đặc trưng có cấu trúc; được huấn luyện từ CSV |
| **Embedding MiniLM** | Câu hỏi/câu bằng chứng → vector 384 chiều | Hỗ trợ tìm đoạn có nội dung gần về ngữ nghĩa; dùng model tải sẵn |
| **LLM Qwen** | Câu hỏi + bằng chứng + chỉ dẫn → văn bản/JSON | Hỗ trợ phân loại intent, viết nháp và một số bước kiểm tra; dùng model tải sẵn |

MLP không tự truy xuất tài liệu. Embedding không phải mô hình phân loại bệnh. LLM không tự thay số xác suất do MLP trả. Việc đưa evidence vào prompt RAG không đồng nghĩa huấn luyện lại trọng số của LLM.

## 2. Sơ đồ kiến trúc tổng thể

Sơ đồ sau là sơ đồ **các thành phần**. Các mũi tên thể hiện trao đổi dữ liệu/điều khiển; chúng không có nghĩa mọi thành phần chạy song song hoặc đều được gọi trong mọi yêu cầu.

```mermaid
flowchart TB
    U["Người dùng<br/>Câu hỏi + form hồ sơ"] --> UI["Giao diện web<br/>HTML / CSS / JavaScript"]
    UI -->|"POST /api/chat<br/>JSON"| API["Flask API<br/>server.py"]
    API -->|"stream NDJSON"| UI
    API <--> SESSION[("SQLite sessions<br/>Hồ sơ theo phiên")]
    API --> COORD["Coordinator / LangGraph<br/>Điều phối state và agent"]

    COORD --> PAT["Patient Data Agent<br/>Kiểm tra và chuẩn hóa"]
    COORD --> SUP["Supervisor<br/>ask / assess / both"]
    COORD --> RISK["DL Prediction Agent<br/>Risk"]
    COORD --> RULE["Rule-Based Agent<br/>R001–R007"]
    COORD --> KNOW["Knowledge Retrieval Agent<br/>Hybrid GraphRAG"]
    COORD --> ADV["Advisor<br/>Soạn bản nháp"]
    COORD --> CRIT["Critic<br/>Kiểm tra bản nháp"]
    COORD --> EXP["Explanation Agent<br/>Ghép báo cáo"]
    COORD --> MON["Monitoring Agent<br/>Lưu audit"]

    RISK --> MODEL["MLP full / screening<br/>Artifact + preprocessing"]
    RISK --> ANALYSIS["SHAP XGBoost đối chiếu<br/>What-if MLP"]
    RULE --> THRESH["Kho ngưỡng<br/>có evidence + URL"]
    KNOW --> INDEX["TF-IDF từ/ký tự<br/>+ embedding MiniLM"]
    KNOW --> GRAPH[("Neo4j hoặc graph local<br/>Thực thể + evidence")]
    ADV --> LLM["Backend ngôn ngữ<br/>Ollama / Transformers / offline"]
    CRIT --> LLM
    MON --> AUDIT[("SQLite audit<br/>request_id + report")]
    EXP --> API
```

**Đọc sơ đồ:** Flask là cửa nhận/trả dữ liệu; Coordinator quyết định đường đi; các agent xử lý từng phần; MLP và kho tri thức cung cấp kết quả; Explanation đóng gói câu trả lời; Monitoring ghi audit. `offline` là chế độ kiểm tra luồng không sinh bằng LLM, không phải một model thứ ba.

### 2.1. Sơ đồ luồng thực thi theo code

Trong `Coordinator._build()`, node đầu tiên là **Intake**, rồi mới tới Supervisor. Đây là thứ tự hiện tại trong code, khác một số sơ đồ mô tả phiên bản trước.

```mermaid
flowchart TD
    START(["Bắt đầu: tạo request_id"]) --> INTAKE["Intake / Patient Data Agent<br/>Kiểm tra và chuẩn hóa"]
    INTAKE -->|"Dữ liệu không hợp lệ<br/>hoặc thiếu trường bắt buộc"| FINAL["Finalize / Explanation Agent<br/>Tạo báo cáo"]
    INTAKE -->|"Hợp lệ, chưa định tuyến"| SUP["Supervisor<br/>ask / assess / both"]
    SUP -->|"ask: kiến thức chung"| RULE["Rule-Based Agent"]
    SUP -->|"assess / both, đủ hồ sơ"| RISK["Risk / DL Prediction Agent"]
    SUP -->|"Cần thu thập hồ sơ"| INTAKE
    RISK -->|"full hoặc lỗi dự đoán"| RULE
    RISK -->|"screening"| LAB["Intake ghi yêu cầu<br/>bổ sung xét nghiệm"]
    LAB --> RULE
    RULE --> KNOW["Knowledge Retrieval Agent"]
    KNOW -->|"Chưa có evidence, chưa lỗi,<br/>chưa đủ 2 lượt"| KNOW
    KNOW -->|"Đã có kết quả / đã hết lượt / lỗi"| AGG["Coordinator tổng hợp"]
    AGG --> ADV["Advisor viết nháp"]
    ADV -->|"Bật Critic"| CRIT["Critic kiểm tra"]
    ADV -->|"Cấu hình bỏ Critic"| FINAL
    CRIT -->|"Có lỗi và mới 1 lượt"| ADV
    CRIT -->|"Đạt hoặc đã hết 2 lượt"| FINAL
    FINAL --> MON["Monitoring: ghi audit"]
    MON --> END(["Trả kết quả"])
```

Lưu ý khi thuyết trình:

- Nhánh screening quay lại Intake để ghi cảnh báo nên bổ sung xét nghiệm; **không dừng chờ người dùng ngay trong cùng một lượt chạy**.
- Knowledge tối đa hai lượt ở vòng chính; Advisor tối đa hai bản nháp; graph đặt `recursion_limit=24`.
- Nếu bản nháp thứ hai vẫn có lỗi, Critic chuyển sang trích xuất evidence bằng `safe_extract`.
- Với lỗi hồ sơ, hệ đi tới Finalize rồi Monitoring để trả báo cáo và ghi audit; không gọi MLP bằng dữ liệu thiếu.

## 3. Giải thích từng phần theo code

### 3.1. Giao diện, API và phiên

Giao diện ở `apps/web/`, backend ở `src/diabetes_lab/interface/server.py`. Người dùng gửi câu hỏi và form; JavaScript gửi JSON tới Flask.

| Endpoint | Chức năng |
|---|---|
| `GET /` | Trả trang web |
| `GET /api/health` | Kiểm tra trạng thái/cấu hình backend |
| `GET /api/metrics` | Trả metric mô hình và thống kê kho tri thức |
| `POST /api/chat` | Chạy workflow và stream state bằng NDJSON |
| `POST /api/analyze` | Chạy workflow và trả toàn bộ kết quả JSON |
| `POST /api/clear` | Xóa dữ liệu phiên tương ứng |
| `GET /api/audit/<request_id>` | Tra audit của một yêu cầu |

`/api/chat` dùng cookie session, đọc hồ sơ cũ từ `outputs/sessions.sqlite`, rồi gọi `Coordinator.stream(...)`. Các state được gửi dần tới trình duyệt. Sau khi hoàn thành, ứng dụng lưu hồ sơ và một số cặp hỏi–đáp gần nhất. Tuy nhiên, code hiện đưa **profile** đã lưu vào workflow, không truyền toàn bộ hội thoại như một bộ nhớ ngữ nghĩa dài hạn.

Server dùng một `threading.Lock` quanh quá trình chạy coordinator; đây là một điểm hạn chế về xử lý đồng thời. `outputs/audit.sqlite` là kho audit riêng, không phải cùng chức năng với bộ nhớ phiên.

### 3.2. Agent, node và message

Trong code có cả **vai trò agent** và **node điều phối**. Một node LangGraph có thể gọi một agent class, hoặc thực hiện bước trung gian. Tên trên trace như `Risk`, `Advisor`, `Finalize` không phải lúc nào cũng trùng tên class/message.

| Vai trò trong code/trace | Tên message hoặc class | Nhận gì? | Làm gì và trả gì? |
|---|---|---|---|
| Intake | `PatientDataAgent` | Câu hỏi, form, hồ sơ cũ, intent ban đầu | Chuẩn hóa, validate, trả profile, trường thiếu, notes hoặc lỗi |
| Supervisor | `CoordinatorAgent` | Câu hỏi, form, dấu hiệu cá nhân | Định tuyến `ask`, `assess`, `both` bằng luật và có thể dùng đề xuất LLM |
| Risk | `DiabetesPredictionAgent` | Profile đủ điều kiện | Gọi `RiskModels.predict(..., strategy="dl")`, trả MLP, mode, xác suất, threshold, metadata |
| Rules | `RuleBasedAgent` | Profile, prediction, question | Trả flags R001–R007, ngưỡng và nguồn liên quan |
| Knowledge | `KnowledgeRetrievalAgent` | Câu hỏi, kết quả rules, cấu hình graph | Trả evidence, URL, thông tin truy vấn và phiên bản KG/embedding |
| Aggregate | `CoordinatorAgent` | Prediction, rules, retrieval, trạng thái | Ghép kết quả có cấu trúc để tiếp tục xử lý |
| Advisor | `ExplanationDraftAgent` | Câu hỏi, evidence, critique | Soạn nháp dựa trên evidence; offline dùng trích xuất |
| Critic | `CriticAgent` | Draft, evidence và context | Kiểm ID, số, trích dẫn, một số mẫu rủi ro; chấp nhận hoặc yêu cầu sửa |
| Finalize | `ExplanationAgent` | State và các message | Ghép báo cáo gồm prediction, nguồn, rules, limitations, errors và answer |
| Monitor | `MonitoringAgent` | Báo cáo, trace, metadata | Ghi audit SQLite theo request ID |

Một số thao tác SHAP/what-if được thực hiện trong node Risk. `ModelAnalysisAgent` có thể xuất hiện trong message khi phần phân tích model gặp lỗi; không nên đồng nhất mọi tên message với một LLM độc lập.

**AgentMessage** trong `agents/contracts.py` có các trường chính: `request_id`, `agent`, `status`, `payload`, `evidence`, `version`, `model_version`, `error`, `elapsed_ms`. Trạng thái gồm `ok`, `error`, `skipped`, `degraded`. Hàm `invoke` đo thời gian và chuyển exception của agent thành message lỗi để hệ thống vẫn có thể tổng hợp.

### 3.3. Bước Patient Data: hồ sơ được xử lý thế nào?

Các đặc trưng chính:

| Feature | Ý nghĩa |
|---|---|
| `gender` | Giới tính theo các giá trị trong dataset |
| `age` | Tuổi |
| `hypertension` | Tiền sử tăng huyết áp, 0/1 |
| `heart_disease` | Tiền sử bệnh tim, 0/1 |
| `smoking_history` | Nhóm lịch sử hút thuốc |
| `bmi` | Chỉ số BMI |
| `HbA1c_level` | HbA1c |
| `blood_glucose_level` | Glucose máu |

Code có thể tính BMI từ chiều cao/cân nặng nếu thiếu BMI; đổi glucose từ mmol/L sang mg/dL; kiểm tra kiểu, miền và giá trị không hữu hạn; nhận `glucose_context` là `unknown`, `fasting` hoặc `random`. Một số thông tin có thể được trích từ câu hỏi bằng regex. Form là nguồn thông tin rõ ràng; hệ không được tự bịa thêm giá trị chưa có.

Với yêu cầu đánh giá cá nhân, sáu trường screening là bắt buộc. Thiếu HbA1c và/hoặc glucose vẫn có thể dùng screening, nhưng thiếu một trường bắt buộc như BMI thì báo thiếu thay vì tạo dự đoán giả.

### 3.4. Dữ liệu, huấn luyện và suy luận MLP

CSV được dùng trong project có 100.000 dòng; sau loại 3.854 dòng trùng hoàn toàn còn 96.146. Đây là **một dataset**, không phải hai dataset độc lập. Nhãn là `diabetes` bằng 0/1.

| Phần | Số mẫu | Mục đích |
|---|---:|---|
| Train | 67.302 | Fit preprocessing và model |
| Calibration | 7.211 | Fit sigmoid calibration |
| Validation | 7.211 | Chọn model/ngưỡng theo quy trình thực nghiệm |
| Test | 14.422 | Đánh giá cuối |

Cột số đi qua median imputation và `StandardScaler`; `gender` và `smoking_history` đi qua `OneHotEncoder(handle_unknown="ignore")`. Bộ biến đổi được fit trên train. MLP còn tách nội bộ 12% từ train để theo dõi validation BCE và early stopping.

```text
Profile gốc
   ↓ kiểm tra và chọn trường
Median imputation / StandardScaler / One-hot đã fit trên train
   ↓ vector số
Linear(d, 48) → ReLU → Dropout(0.15)
   → Linear(48, 24) → ReLU → Linear(24, 1)
   ↓ logit → xác suất → sigmoid calibration đã fit riêng
   ↓ so với threshold
Xác suất, nhãn, mode, metadata và cảnh báo
```

Huấn luyện MLP dùng `BCEWithLogitsLoss`, AdamW learning rate 0,001, weight decay 0,001, batch 512, tối đa 24 epoch; early stopping khi validation BCE không cải thiện đủ trong bốn epoch. MLP xuất logit trong lúc train, không áp sigmoid hai lần trước `BCEWithLogitsLoss`.

**Hai chế độ suy luận trong MAS 3.0:**

| Mode | Điều kiện | Artifact agent sử dụng | Threshold đã lưu |
|---|---|---|---:|
| `full` | Có đủ tám feature, bao gồm HbA1c và glucose | `outputs/ml/full_mlp.joblib` | 0,630 |
| `screening` | Đủ sáu feature nền, nhưng thiếu ít nhất một xét nghiệm | `outputs/ml/screening_mlp.joblib` | 0,145 |

`RiskModels.predict(profile, strategy="selected")` vẫn tồn tại và đọc `registry.json`: nó chọn XGBoost full, MLP screening. Nhưng `DLPredictionAgent.run()` gọi `strategy="dl"`; vì vậy khi nói **luồng MAS 3.0**, mô hình full là **MLP**, không phải XGBoost. Khi chỉ có một xét nghiệm, code chọn screening và không tự tạo xét nghiệm còn thiếu.

Kết quả test của **MLP** trên 14.422 mẫu:

| Mode | AP / PR-AUC | ROC-AUC | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|
| Full MLP | 0,8580 | 0,9718 | 0,9414 | 0,6572 | 0,7741 |
| Screening MLP | 0,3225 | 0,8326 | 0,2981 | 0,4929 | 0,3716 |

Ở ngưỡng đã chọn, full MLP có confusion matrix `[[13098, 52], [436, 836]]` theo thứ tự `[[TN, FP], [FN, TP]]`: vẫn còn 436 mẫu dương bị bỏ sót. So sánh full/screening cho thấy mức tín hiệu khác nhau trong dataset, không chứng minh khả năng chẩn đoán thực tế.

**SHAP và what-if:** `explain()` dùng TreeExplainer của **XGBoost thô** làm model đối chiếu, trên thang log-odds; đây không phải giải thích trực tiếp xác suất MLP. What-if của Risk dùng chiến lược `dl`: nếu BMI lớn hơn 25, thử thay BMI về 25 và so sánh dự đoán. Đây là phân tích độ nhạy, không chứng minh quan hệ nhân quả hoặc hiệu quả điều trị.

### 3.5. Rules: mô hình và tri thức được đối chiếu ra sao?

| Rule | Khi nào có thể xuất hiện? | Ý nghĩa |
|---|---|---|
| R001 | Feature vượt min/max của train | Cảnh báo đầu vào ngoài khoảng dữ liệu train |
| R002 | Có glucose nhưng chưa biết bối cảnh đo | Yêu cầu bổ sung thông tin về thời điểm/bối cảnh |
| R003 | Xét nghiệm khớp một điều kiện trong record nguồn | Ghi điều kiện và evidence cần người chuyên môn xem xét |
| R004 | Model trả nhãn 0 nhưng có điều kiện nguồn liên quan được khớp | Giữ hai thông tin và báo có điểm cần xem xét |
| R005 | Đang chạy screening | Thông báo có thể bổ sung hai xét nghiệm để chạy full |
| R006 | `gender=Other` | Cảnh báo nhóm có ít mẫu trong dataset |
| R007 | Câu hỏi chứa một số mẫu yêu cầu kê đơn/liều | Yêu cầu người chuyên môn xử lý |

Mỗi flag có mã, mức độ, lời giải thích và có thể kèm evidence ID/URL. Rule không tự thay nhãn mô hình. Các rule/ngưỡng cũng cần được thẩm định, không nên trình bày như bộ luật lâm sàng đã chứng nhận.

### 3.6. Knowledge Graph và Neo4j

Kho tri thức được dựng từ bản trích đã lưu kèm URL. Trong 1.202 dòng gốc, 4 dòng không hợp lệ và 1 dòng trùng bị loại trước khi rà soát. Từ 1.197 quan hệ còn lại, hệ thống giữ 920, sửa 185 và cách ly 92. Đồ thị phục vụ truy vấn có **842 thực thể, 1.105 quan hệ ngữ nghĩa, 20 URL và 45 bản ghi ngưỡng**. Xem [báo cáo làm sạch và kiểm thử](KET_QUA_SUA_KG_RAG_LAN_5.md).

Ontology quy định 26 loại quan hệ cùng kiểu thực thể ở hai đầu. Ví dụ, `Disease -[:HAS_SYMPTOM]-> Symptom` diễn tả triệu chứng, còn `TestContext -[:AFFECTS_TEST_RESULT]-> Test` mô tả bối cảnh có thể ảnh hưởng kết quả xét nghiệm. Xem [định nghĩa đầy đủ](../src/diabetes_lab/knowledge/schema.py).

Trong Neo4j, cách biểu diễn đơn giản hóa:

```mermaid
flowchart LR
    H["Project01Entity<br/>head: Disease"] -->|"PROJECT01_HEAD"| E["Project01Evidence<br/>id, text, relation, URL, embedding"]
    E -->|"PROJECT01_TAIL"| T["Project01Entity<br/>tail: Test / Symptom / ..."]
    H -->|"Quan hệ ngữ nghĩa<br/>có evidence_id"| T
```

Neo4j lưu riêng 839 nút thực thể và 1.105 nút bằng chứng. Mỗi bằng chứng liên kết với hai đầu của một quan hệ ngữ nghĩa. Hồ sơ người dùng được lưu theo phiên trong SQLite.

Truy vấn thực tế `neo4j/queries/neighbors.cypher`:

```cypher
MATCH (root:Project01Entity {id: $entity_id})-[r]-(other:Project01Entity)
WHERE r.evidence_id IS NOT NULL AND ($relation IS NULL OR type(r) = $relation)
MATCH (e:Project01Evidence {id: r.evidence_id})
RETURN DISTINCT e.id AS id, e.head_name AS head, e.relation AS relation,
       e.tail_name AS tail, e.text AS evidence, e.url AS source
ORDER BY id LIMIT $limit;
```

`$entity_id`, `$relation`, `$limit` là tham số truyền vào. Ngoài ra có truy vấn fulltext, vector, graph path 1–2 hop và lấy evidence theo ID. Code chạy các tệp Cypher đã viết sẵn, không thực thi Cypher tùy ý do LLM sinh.

### 3.7. Hybrid GraphRAG: từ câu hỏi đến bằng chứng

```mermaid
flowchart LR
    Q["Câu hỏi"] --> N["Chuẩn hóa + entity linking"]
    N --> L["TF-IDF từ và ký tự"]
    N --> V["MiniLM → vector 384 chiều"]
    N --> G["Graph path 1–2 hop"]
    L --> C["Tập ứng viên + điểm"]
    V --> C
    G --> C
    C --> F["Kiểm tra lexical support,<br/>lọc, bỏ trùng, giới hạn nguồn"]
    F --> EV["Evidence + ID + URL"]
    EV --> A["Advisor / LLM"]
    A --> K["Critic + sửa / trích xuất"]
    K --> OUT["Câu trả lời có nguồn"]
```

Theo `knowledge/search.py`, lexical score ban đầu kết hợp TF-IDF từ và ký tự theo tỷ trọng 0,6/0,4; khi có dense embedding, điểm lexical và dense tiếp tục được kết hợp 0,6/0,4. Có cổng lexical support để tránh coi một kết quả chỉ gần vector là đủ liên quan. Entity linking xét tên/alias, tối đa sáu entity; graph mở rộng tối đa hai hop, có thể lọc theo loại quan hệ. Các evidence trên graph path được cộng điểm; kết quả được lọc điểm thấp, câu trùng, giới hạn ba câu mỗi URL và một số ngữ cảnh không phù hợp.

Knowledge Agent có thể ưu tiên tối đa hai evidence liên quan ngưỡng khớp từ rules, gộp với kết quả search và giữ tối đa tám record. Khi `GRAPH_STORE=neo4j`, code dùng các truy vấn Cypher để lấy ứng viên/evidence; `local` dùng graph NetworkX. Nếu Neo4j lỗi, không tự khẳng định đã chuyển sang local: workflow ghi lỗi thành phần theo đường xử lý hiện có.

Advisor nhận một số evidence và được yêu cầu trích ID. Critic kiểm ID không hợp lệ, thiếu citation, số ngoài evidence và một số mẫu liều/chẩn đoán. Sau hai bản nháp còn lỗi, `safe_extract` chọn tối đa năm câu evidence phù hợp với các heuristic. ID đúng chỉ cho thấy ID tồn tại trong tập evidence, chưa chứng minh toàn bộ phát biểu đúng ngữ nghĩa.

### 3.8. LLM, tool và mức tự chủ

- `transformers`: model Qwen local trong project, mặc định `Qwen2.5-0.5B-Instruct`.
- `ollama`: gọi dịch vụ Ollama và model theo cấu hình; README ghi ví dụ `qwen2.5:3b`. Model thực dùng phụ thuộc cấu hình và dịch vụ đang chạy.
- `offline`: dùng xử lý tất định/trích xuất, không tính là kết quả sinh LLM.

Hệ có registry tool và kiểm tra đầu vào/đầu ra, nhưng luồng chính MAS 3.0 dùng những lời gọi xác định cho Prediction, Rules và Knowledge. Không nên mô tả toàn bộ hệ như nhiều agent LLM tự do lập kế hoạch hay khẳng định mọi request đều đi qua một vòng LLM tool-calling. Các vai trò có thể chia sẻ backend; số agent không bằng số model LLM.

### 3.9. Xử lý lỗi và audit

Trong `ExplanationAgent`, lỗi PatientData dẫn tới status `error`; nếu có lỗi thành phần khác nhưng vẫn tổng hợp được, báo cáo có thể là `degraded`. Prediction lỗi không tự tạo xác suất thay thế. Knowledge lỗi được ghi vào message/report. Monitoring lưu request ID, status, report, trace, thông tin phiên bản, usage và thời gian; endpoint audit cho phép đọc bản ghi.

Phần mềm hiện lưu thông tin liên quan hồ sơ trong SQLite local. Khi nói về triển khai thật, cần nhắc chính sách dữ liệu, xác thực/phân quyền, mã hóa và kiểm soát truy cập chưa được chứng minh đầy đủ ở prototype.

## 4. Đọc hiểu một lượt chạy cụ thể

Artifact `outputs/evaluation/mas_v3/offline/threshold_conflict.json` ghi kịch bản:

```json
{
  "question": "Đánh giá nguy cơ và giải thích HbA1c",
  "profile": {
    "gender": "Female", "age": 46,
    "hypertension": 0, "heart_disease": 0,
    "smoking_history": "never", "bmi": 25,
    "HbA1c_level": 6.6, "blood_glucose_level": 85
  }
}
```

Luồng và kết quả được ghi:

1. Intake xác nhận hồ sơ; Supervisor định tuyến `both`.
2. Risk gọi **full MLP**, xác suất khoảng **1,18%**, threshold **0,630**, nhãn model `0`.
3. Rule-Based Agent ghi cảnh báo về glucose thiếu bối cảnh và điều kiện xét nghiệm khớp evidence; đồng thời ghi mâu thuẫn cần review khi nhãn model là 0.
4. Knowledge truy xuất **7 evidence**; artifact ghi **5 truy vấn Cypher**.
5. Chế độ offline dùng các câu trích; Critic chấp nhận trong lượt đó; Explanation ghép phần dự đoán, evidence, warnings và disclaimer.
6. Monitoring ghi audit. Artifact ghi `llm_calls=0`, vì vậy đây không phải đầu ra do LLM sinh.

Con số 1,18% là kết quả của **artifact MLP 3.0 được lưu trong lần chạy đó**; nó khác 1,06% của ví dụ XGBoost trong báo cáo cũ. Nếu thay artifact, dữ liệu hoặc code, kết quả thực tế có thể thay đổi. Trường hợp này chỉ minh họa hai nguồn thông tin khác nhau, không tự kết luận bệnh hay kết luận model sai về lâm sàng.

## 5. Kết quả đã lưu và cách nói chính xác

### 5.1. Đánh giá MAS 3.0 offline

Từ `outputs/evaluation/mas_v3/offline/summary.json`:

- Có **24 scenario**, backend `offline`, graph store `neo4j`.
- **22** lượt có status `ok`, **2** lượt `error`; hai lỗi ứng với `missing_bmi` và `missing_many`, là tình huống kiểm tra hồ sơ thiếu.
- **24/24** yêu cầu được ghi audit theo `all_audited`.
- Theo `route_correct` trong artifact, **23/24** trùng intent kỳ vọng; scenario `text_profile` không trùng. Hai case bị dừng sớm vì thiếu dữ liệu vẫn có intent ban đầu để so sánh, nên không hiểu đây là 23 lượt Supervisor đã hoàn tất.
- `model_correct` khớp mode kỳ vọng cho 24 scenario, bao gồm các case kỳ vọng **không** dự đoán. Đây là đúng chế độ, không phải accuracy dự đoán bệnh.
- Ở lượt đầu có thời gian rất lớn so với các lượt còn lại; không coi con số đó hoặc các lượt sau là benchmark latency production đại diện.

Đây là bộ scenario do dự án chuẩn bị, dùng backend offline; nó kiểm tra hành vi phần mềm và điều phối trong phạm vi bộ test, không đánh giá độ đúng lâm sàng của mọi câu trả lời.

### 5.2. Kiểm thử và smoke test đã lưu

`outputs/validation_v3/verification_summary.json` và `tests.xml` ghi một lần chạy trước đây có **102 test, 0 failures, 0 errors, 0 skipped**; có kiểm tra import Cypher và UI. File cũng ghi một smoke test Ollama status `ok`, model dự đoán `mlp`, ba LLM calls và không cache hit. Đây là bằng chứng của lần chạy đã lưu, không phải kết quả vừa chạy lại trong lúc viết tài liệu. Một smoke test không đại diện cho độ chính xác hay latency toàn hệ thống.

### 5.3. Bảng cũ và bảng mới

Báo cáo cũ có thực nghiệm 24 tình huống × 4 cấu hình A/B/C/D, tách offline và Transformers, cùng kết quả fallback của Qwen 0.5B. Đó là thực nghiệm của kiến trúc/phiên bản trước. Bộ `mas_v3/offline` hiện là 24 scenario cho workflow mới. Không cộng hai bộ, không dùng 100% fallback của bộ cũ làm số đo của MAS 3.0, và không suy ra multi-agent tốt hơn chỉ vì một metric cấu trúc cao.

---

## 6. Trả lời chi tiết các câu hỏi về project và ứng dụng

### Câu 39 — Ứng dụng dự đoán tiểu đường

> **Câu hỏi:** Hãy trình bày ứng dụng dự đoán tiểu đường của bạn. Bạn dùng dataset nào? Đặc trưng đầu vào, biến mục tiêu, kiến trúc Deep Learning và đầu ra dự đoán là gì?

**Có thể trả lời:**

> Thưa thầy, em dùng bộ dữ liệu bảng về tiểu đường có 100.000 dòng ban đầu; sau loại bản ghi trùng hoàn toàn còn 96.146 dòng. Biến mục tiêu là `diabetes`, nhận giá trị 0 hoặc 1. Tám đặc trưng gốc là giới tính, tuổi, tiền sử tăng huyết áp, bệnh tim, hút thuốc, BMI, HbA1c và glucose máu.
>
> Em xây dựng hai bộ đặc trưng. Full dùng đủ tám trường, còn screening chỉ dùng sáu trường nền khi thiếu một hoặc cả hai xét nghiệm. Các cột số được điền thiếu bằng trung vị và chuẩn hóa; các cột phân loại được one-hot. Các bước này fit trên train và được lưu cùng mô hình để dùng lại lúc suy luận.
>
> MLP PyTorch có hai lớp ẩn 48 và 24 neuron với ReLU, dropout 0,15 và một logit đầu ra. Em dùng BCEWithLogitsLoss, AdamW và early stopping. Ở workflow MAS phiên bản 3.0, cả hai mode đều dùng MLP tương ứng; ngưỡng của full là 0,630 và screening là 0,145. Hệ trả xác suất nhãn dương trong dataset, nhãn theo ngưỡng, mode, metadata và cảnh báo.
>
> Trên tập test, full MLP đạt AP khoảng 0,8580 và F1 khoảng 0,7741; screening có AP khoảng 0,3225 và F1 khoảng 0,3716. Đây là đánh giá nội bộ, không thay thế chẩn đoán hay ngoại kiểm y tế.

**Nếu thầy hỏi tại sao hai threshold khác nhau:** mỗi mô hình được chọn ngưỡng trên validation cho bộ feature tương ứng. Threshold 0,145 không có nghĩa người dùng có 14,5% nguy cơ mắc bệnh trong tương lai; nó là ngưỡng phân lớp trên xác suất của mô hình trong thiết lập này.

### Câu 40 — Phát triển và triển khai ứng dụng

> **Câu hỏi:** Hãy giải thích cách bạn phát triển và triển khai ứng dụng dự đoán tiểu đường. Mô tả tương tác giữa giao diện, backend, mô hình và dịch vụ dự đoán.

**Có thể trả lời:**

> Em bắt đầu bằng khảo sát CSV, loại trùng và chia train/calibration/validation/test. Em xây pipeline tiền xử lý, huấn luyện các mô hình, đánh giá và lưu artifact. Khi chạy ứng dụng, giao diện HTML/JavaScript gửi câu hỏi và profile ở dạng JSON đến Flask API `/api/chat` hoặc `/api/analyze`.
>
> Backend kiểm tra request rồi gọi Coordinator. Intake chuẩn hóa dữ liệu; nếu cần dự đoán và hồ sơ hợp lệ, DL Prediction Agent nạp MLP artifact phù hợp và gọi pipeline đã lưu. Xác suất, nhãn và metadata được ghi vào state. Các agent rules, knowledge, advisor và critic xử lý tiếp. API `/api/chat` stream các state dạng NDJSON về giao diện để hiển thị tiến trình và báo cáo cuối.
>
> Ứng dụng hiện chạy tại localhost, có SQLite lưu phiên/audit. Nó là demo cục bộ; để phục vụ nhiều người dùng thật cần bổ sung hạ tầng và các cơ chế bảo vệ dữ liệu phù hợp.

**Điểm nên chỉ trên code:** `interface/server.py` cho endpoint; `agents/workflow.py` cho graph; `learning/predict.py` cho nạp artifact và `predict_proba`.

### Câu 41 — So sánh diabetes, cổ phiếu và giá nhà

> **Câu hỏi:** Hãy so sánh ứng dụng dự đoán tiểu đường với ứng dụng giá cổ phiếu và giá nhà về đầu vào, mục tiêu, đầu ra và metric.

| Nội dung | Diabetes Project 01 | Amazon Assignment 6 | House price Assignment 3 |
|---|---|---|---|
| Dữ liệu | Một hồ sơ bảng y sinh | Chuỗi 60 giá `Close` gần nhất | Đặc trưng bất động sản, vị trí và diện tích |
| Bài toán | Classification nhị phân | Regression theo thời gian | Regression |
| Đầu ra | Xác suất nhãn `diabetes=1`, sau đó phân lớp | Giá Close phiên tiếp theo | Giá liên tục |
| Model tiêu biểu | MLP trong MAS | RNN PyTorch/Keras | MLP NumPy trong benchmark |
| Metric | Precision, recall, F1, AP, ROC-AUC | MAE, RMSE, MAPE, R² và persistence baseline | MAE, RMSE, RMSLE, R² |
| Lưu ý | Imbalance, threshold, calibration | Chia theo thời gian, không dùng thông tin tương lai | Biến phân loại, thiếu dữ liệu, outlier, giá lệch |

> Điểm khác cốt lõi là diabetes dự đoán lớp, còn hai bài giá dự đoán số liên tục. Với Amazon, baseline lấy giá gần nhất đã tốt hơn hai RNN trong kết quả đã báo cáo; em không mặc định mô hình sâu luôn thắng baseline.

### Câu 42 — Theo dấu một mẫu mới

> **Câu hỏi:** Hãy minh họa cách một mẫu mới được xử lý từ lúc người dùng nhập đến khi nhận kết quả dự đoán.

**Cách trình bày với Project 01:**

1. Người dùng điền form và bấm gửi; browser tạo JSON gồm `question`, `profile`, `backend`.
2. Flask kiểm tra cấu trúc JSON, backend và giới hạn câu hỏi. `/api/chat` lấy hồ sơ trước đó theo cookie phiên.
3. Coordinator tạo `request_id`, khởi tạo state và chạy graph.
4. Patient Data Agent validate/chuẩn hóa profile, phát hiện trường thiếu.
5. Nếu yêu cầu cần đánh giá và đủ đầu vào, Prediction Agent chọn mode theo đủ/thiếu hai xét nghiệm, nạp MLP bundle phù hợp.
6. Pipeline áp dụng đúng biến đổi đã fit, tạo xác suất đã calibration và so threshold của artifact.
7. Rules và Knowledge bổ sung cảnh báo và evidence; Advisor/Critic/Explanation xử lý phản hồi.
8. API stream state và trả report; Monitoring ghi audit; giao diện hiển thị số, nhãn, nguồn và giới hạn.

**Nếu input thiếu:** hệ báo trường thiếu, không fit lại model và không tự tạo giá trị còn thiếu. Nếu chỉ hỏi kiến thức chung, hệ có thể bỏ qua dự đoán cá nhân.

### Câu 43 — Kiến trúc tổng thể và lý do chọn MAS

> **Câu hỏi:** Hãy trình bày kiến trúc tổng thể của project. Giải thích các thành phần chính và mối quan hệ giữa chúng. Vì sao chọn Multi-Agent System thay vì single-agent?

**Có thể trả lời:**

> Project của em có lớp giao diện web, Flask API, lớp điều phối LangGraph và hai nguồn năng lực chính: mô hình dự đoán MLP và kho tri thức GraphRAG. Dữ liệu người dùng đi vào Patient Data Agent để chuẩn hóa. Coordinator xác định đường xử lý; Prediction Agent gọi model khi đủ hồ sơ; Rule-Based Agent kiểm tra các điều kiện; Knowledge Agent lấy evidence từ Neo4j/chỉ mục. Advisor tạo nháp, Critic kiểm tra, Explanation Agent đóng gói câu trả lời và Monitoring Agent lưu audit.
>
> Em tách vai trò vì dự đoán số, truy xuất tài liệu, kiểm tra quy tắc và soạn giải thích là những nhiệm vụ có tiêu chí đúng khác nhau. Cách này cho phép kiểm thử từng phần, ghi trace, thay thế model hoặc kho tri thức, đồng thời không giao việc tính xác suất cho LLM. Điểm đánh đổi là kiến trúc phức tạp hơn, có độ trễ, lỗi giữa các bước và cần đánh giá phối hợp.
>
> Em có baseline single-agent và các cấu hình ablation trong thực nghiệm cũ, nhưng không kết luận rằng nhiều agent luôn tốt hơn. MAS hiện tại là workflow kết hợp các bước xác định với LLM, có giới hạn và các nhánh rõ ràng.

Khi chỉ sơ đồ, nói chính xác **Intake là node đầu tiên của graph hiện tại**, rồi tới Supervisor; không khẳng định tất cả vai trò đều chạy song song hay là các LLM riêng.

### Câu 44 — Trách nhiệm từng agent

> **Câu hỏi:** Hãy xác định các agent trong hệ thống. Với mỗi agent, giải thích trách nhiệm, đầu vào, đầu ra và cách tương tác với agent khác.

**Có thể trả lời theo nhóm:**

1. **Patient Data Agent:** nhận form/câu hỏi/profile phiên; trả profile đã validate hoặc lỗi thiếu/sai dữ liệu. Coordinator dùng kết quả quyết định có đi tiếp không.
2. **Coordinator/Supervisor:** nhận request và state; chọn `ask`, `assess`, `both`, điều khiển graph, sau đó aggregate các output. Supervisor có rule và có thể tham khảo LLM cho trường hợp mơ hồ.
3. **DL Prediction Agent:** nhận profile hợp lệ; gọi MLP full/screening; trả probability, label, threshold, mode, model version và metadata.
4. **Rule-Based Agent:** nhận profile, prediction và question; trả flags có mã, lý do và evidence; phát hiện tình huống cần xem xét.
5. **Knowledge Retrieval Agent:** nhận câu hỏi và thông tin từ rules; truy xuất/hợp nhất evidence, URL, graph store và Cypher trace.
6. **Advisor và Critic:** Advisor dùng evidence để soạn nháp; Critic kiểm tra và có thể yêu cầu một lượt sửa hoặc fallback sau hai bản nháp.
7. **Explanation Agent:** ghép prediction, rule, evidence, errors và giới hạn thành báo cáo cuối.
8. **Monitoring Agent:** nhận báo cáo/trace/usage, ghi SQLite audit theo request ID.

Các thành phần trao đổi qua `Case` state và `AgentMessage`, không cần sáu hay tám LLM riêng. Tên agent, node và message là các cách nhìn khác nhau về cùng workflow; bảng ở phần 3.2 giúp chỉ vào code.

### Câu 45 — Tích hợp Deep Learning vào MAS

> **Câu hỏi:** Mô hình dự đoán tiểu đường được tích hợp vào MAS như thế nào? Agent nào gọi mô hình và kết quả được truyền cho các agent khác ra sao?

**Có thể trả lời:**

> `DLPredictionAgent` được Coordinator gọi ở node Risk. Agent gọi `RiskModels.predict(profile, strategy="dl")`. Hàm dựa trên sự có mặt của tám feature để chọn full hoặc screening, nạp `full_mlp.joblib` hay `screening_mlp.joblib`, tạo DataFrame theo thứ tự feature của bundle và gọi pipeline đã calibration.
>
> Kết quả gồm xác suất, nhãn, threshold, mode, model, các feature ngoài khoảng train và metadata. Prediction Agent trả kết quả trong `AgentMessage`, rồi Risk ghi vào `state.prediction`. Các bước rules và tổng hợp/giải thích đọc state; số hiển thị cuối được lấy từ prediction có cấu trúc chứ không để LLM tự tính lại.
>
> Nếu không đủ sáu trường screening, Intake báo lỗi và không chạy model. Nếu thiếu chỉ một xét nghiệm, hệ dùng screening thay vì tự điền xét nghiệm còn thiếu. Khi model lỗi, message lỗi được ghi nhận thay vì bịa ra xác suất.

**Phân biệt khi bị hỏi sâu:** registry lựa chọn model benchmark có XGBoost full, nhưng lệnh `strategy="dl"` của MAS 3.0 chủ động dùng MLP full. SHAP hiển thị là XGBoost đối chiếu, không giải thích trực tiếp MLP.

### Câu 46 — KG, Neo4j và truy vấn Cypher

> **Câu hỏi:** Knowledge Graph và Neo4j được sử dụng trong project như thế nào? Bạn đã triển khai entity, relationship nào và truy vấn Cypher nào?

**Có thể trả lời:**

> Em dựng đồ thị từ các đoạn có nguồn. Sau kiểm tra cấu trúc và loại trùng có 1.197 quan hệ. Em giữ 920, sửa 185 và tách 92 quan hệ thiếu căn cứ ra khỏi truy vấn. Kho đang chạy có 842 thực thể và 1.105 quan hệ thuộc 26 loại, lấy từ 20 URL. Ví dụ, em tách tương tác thuốc khỏi chống chỉ định và phân biệt các yếu tố ảnh hưởng kết quả xét nghiệm với các yếu tố nguy cơ mắc bệnh. Mỗi cạnh vẫn truy được đoạn nguồn bằng mã EV.
>
> Trong Neo4j, mỗi thực thể có label `Project01Entity`, mỗi evidence có label `Project01Evidence`, lưu ID, câu trích, URL và embedding. Các cạnh liên kết head–evidence–tail và có thêm quan hệ ngữ nghĩa để duyệt. Hệ hỗ trợ fulltext, vector search và đường đi tối đa hai hop. KG không lưu hồ sơ bệnh nhân như node Patient; profile được xử lý riêng.
>
> Khi người dùng hỏi về một entity, code chạy truy vấn có tham số trong `neighbors.cypher` để tìm cạnh và evidence liên quan, sau đó trả tên quan hệ, câu trích và nguồn. Em có thể mở trực tiếp tệp đó để minh họa.

**Điểm nói thêm:** kiểm tra schema/domain/range giúp lọc record sai hình thức; nó không chứng minh mọi quan hệ đúng ngữ nghĩa y khoa. Nguồn gốc đầu vào là record trích sẵn; chưa nên nhận là tự crawl và thẩm định toàn văn 20 trang.

### Câu 47 — RAG và giảm hallucination

> **Câu hỏi:** RAG được tích hợp vào trợ lý như thế nào? Hệ thống truy xuất thông tin, tạo câu trả lời dựa trên kho tri thức và giảm hallucination ra sao?

**Có thể trả lời:**

> Khi nhận câu hỏi, Knowledge Agent chuẩn hóa câu, liên kết tên/alias entity, tìm ứng viên bằng TF-IDF từ/ký tự và embedding MiniLM đa ngôn ngữ. Nếu có entity, hệ còn duyệt graph tối đa hai hop, kết hợp điểm và loại bằng chứng trùng hoặc ít liên quan. Record ngưỡng khớp từ Rule-Based Agent có thể được ưu tiên. Mỗi evidence có ID, câu trích và URL.
>
> Advisor nhận câu hỏi và một số evidence, được yêu cầu chỉ viết dựa trên chúng và gắn citation ID. Critic kiểm tra ID, số không có trong evidence, câu thiếu citation và một số mẫu chẩn đoán hoặc liều. Nếu cần, Advisor sửa một lần; sau hai bản nháp còn lỗi, hệ chuyển sang trích xuất evidence an toàn theo heuristic. Offline dùng trích xuất thay vì LLM.
>
> Các bước này giảm một số lỗi nhưng không bảo đảm tính đúng đắn: retrieval có thể lấy sai ngữ cảnh, nguồn gốc có thể chưa được thẩm định và ID đúng không chứng minh câu được nguồn hỗ trợ về nghĩa.

### Câu 48 — Toàn bộ luồng khi có câu hỏi

> **Câu hỏi:** Hãy mô tả luồng thực thi của hệ thống khi người dùng hỏi về tiểu đường; giải thích coordinator, prediction, retrieval và response agent nếu có.

**Có thể trả lời:**

> Request vào Flask, được tạo request ID rồi đi vào Intake. Intake kiểm tra/chuẩn hóa hồ sơ; nếu không hợp lệ thì chuyển sang báo lỗi và audit. Nếu hợp lệ, Supervisor phân loại câu hỏi chung, đánh giá cá nhân hoặc cả hai.
>
> Với câu hỏi chung, hệ đi qua rules và knowledge mà không bắt buộc dự đoán. Với hồ sơ đủ điều kiện, Risk gọi MLP; nếu thiếu xét nghiệm thì dùng screening và ghi gợi ý bổ sung xét nghiệm. Sau đó Rule-Based Agent đánh giá cảnh báo, Knowledge Agent lấy evidence, Coordinator tổng hợp, Advisor soạn và Critic kiểm. Explanation Agent tạo report; Monitoring ghi audit. Flask stream state và gửi báo cáo cuối cho UI.

Khi trả lời, chỉ ra `request_id`, `agent_messages`, `prediction`, `rule_results`, `retrieved_evidence` và `trace` trong output. Đây là bằng chứng cho thấy hệ thực sự truyền kết quả giữa các vai trò.

### Câu 49 — Demo hệ thống

> **Câu hỏi:** Hãy trình diễn Multi-Agent System trên laptop. Chọn một tình huống thực tế và giải thích các bước xử lý, tương tác agent, tri thức truy xuất và câu trả lời cuối.

**Kịch bản đề nghị:** dùng `threshold_conflict` ở phần 4 và mở file artifact để có phương án dự phòng nếu dịch vụ chạy chậm.

1. Khởi động môi trường theo phần 7; xác nhận web và Neo4j hoạt động. Chọn backend mong muốn, ghi rõ offline hay Ollama.
2. Nhập hồ sơ mẫu trong phần 4 và câu hỏi “Đánh giá nguy cơ và giải thích HbA1c”. Đây là dữ liệu minh họa, không phải hồ sơ bệnh nhân thực.
3. Trên giao diện, chỉ các bước Intake → Supervisor → Risk → Rules → Knowledge → tổng hợp → Advisor/Critic → Finalize → Monitoring.
4. Chỉ mode/model/probability/threshold và giải thích ngưỡng phân lớp.
5. Mở bảng rules để chỉ R002/R003/R004 nếu chúng xuất hiện, rồi mở evidence và URL/graph.
6. Chỉ request ID và báo cáo/audit. Giải thích vì sao giữ cả kết quả model và cảnh báo từ nguồn.

Artifact offline đã lưu trả full MLP khoảng 1,18%, threshold 0,630, 7 evidence và 5 truy vấn Cypher. **Đó là con số của lần chạy đã lưu**; khi demo mới cần đọc số thực tế trên màn hình. Không nói offline là câu trả lời do LLM sinh. Nếu thiếu môi trường, trình bày artifact đã lưu và nói rõ chưa chạy trực tiếp.

### Câu 50 — Đánh giá hệ thống

> **Câu hỏi:** Bạn đánh giá MAS thế nào về mô hình Deep Learning, chất lượng truy xuất, độ chính xác câu trả lời, điều phối agent, thời gian và độ tin cậy?

**Có thể trả lời theo sáu tầng:**

1. **Prediction:** dùng test tách biệt, AP/PR-AUC, ROC-AUC, precision, recall, F1, confusion matrix và Brier. Với full MLP, F1 0,7741, recall 0,6572; không chỉ nhìn accuracy.
2. **Retrieval/KG:** kiểm ontology, ID/URL, số evidence, đường graph, Cypher và mẫu cần chuyên gia review. Chưa có gold evidence độc lập được chuyên gia chấm, nên chưa khẳng định retrieval precision theo ngữ nghĩa.
3. **Response:** kiểm citation, ID, số ngoài nguồn và một số mẫu câu rủi ro. Những phép này là heuristic; muốn đo factual accuracy cần người chấm và tập đáp án/evidence chuẩn.
4. **Coordination:** kiểm intent, mode dự đoán, `AgentMessage`, trace, lỗi và audit theo 24 scenario. Bản offline v3 có 22 `ok`, 2 `error` do thiếu dữ liệu, 24/24 được audit; 23/24 intent khớp kỳ vọng theo metric lưu.
5. **Reliability:** báo cáo kiểm thử đã lưu ghi 102 test pass, gồm kiểm tra validation, agent, model, KG, API và lỗi. Đây là kết quả lần chạy đã lưu, không phải chứng nhận lâm sàng.
6. **Thời gian:** đo riêng cold/warm, thời gian nạp model, cache hit, backend và số request đồng thời. Không dùng một smoke test hoặc thời gian có cache làm kết luận production.

Nhớ nói rõ `model_correct` trong benchmark đang đo **mode full/screening/không dự đoán có khớp kỳ vọng**, không phải độ chính xác chẩn đoán.

### Câu 51 — Hạn chế, rủi ro và hướng phát triển

> **Câu hỏi:** Hãy thảo luận hạn chế và rủi ro của hệ thống. Bạn sẽ cải thiện kiến trúc, điều phối, chất lượng tri thức, bảo mật và triển khai như thế nào?

**Có thể trả lời:**

> Hạn chế đầu tiên là dữ liệu và model: em dùng một dataset, chưa có patient ID và chưa ngoại kiểm trên quần thể độc lập; full/screening chỉ là hai bộ feature. Một số nhóm ít mẫu, calibration chưa chắc cải thiện mọi cấu hình, và xác suất không được xem là chẩn đoán.
>
> Thứ hai là tri thức: các record xuất phát từ nguồn đã trích máy, thiếu đầy đủ ngữ cảnh gốc và chưa có chấm độc lập toàn diện. Retrieval hoặc entity linking có thể lấy sai evidence; ID đúng vẫn không bảo đảm phát biểu đúng nghĩa.
>
> Thứ ba là agent và LLM: quyết định phân tuyến có thể sai; model có thể tạo câu thiếu nguồn; Critic chỉ bắt được một số mẫu; nhiều bước làm hệ phức tạp và tăng chi phí. Khi một thành phần lỗi, em ghi message/status và audit, nhưng cần kiểm thử thêm các lỗi thực tế.
>
> Cuối cùng, đây là ứng dụng local, có dữ liệu phiên/audit trong SQLite và chưa được chứng minh đủ các yêu cầu của sản phẩm y tế. Nếu phát triển tiếp, em sẽ bổ sung dữ liệu ngoại kiểm, đánh giá nhóm và calibration; nhờ chuyên gia thẩm định KG, nguồn và câu trả lời; xây bộ gold độc lập; so sánh model/thiết kế agent trên cùng điều kiện cache lạnh; thêm xác thực, phân quyền, mã hóa, giới hạn tool, kiểm thử prompt injection, giám sát và chính sách lưu/xóa dữ liệu.

**Trả lời khi thầy hỏi về RL:** Agent 01/02 có Q-learning minh họa học tăng cường, nhưng RL là phần mở rộng; workflow diabetes MAS 3.0 hiện không được chứng minh là dùng Q-learning để điều phối.

---

## 7. Chuẩn bị demo trên laptop

Chạy từ thư mục project, theo README hiện có:

```powershell
cd 'D:\Code\PTHTTM\Project 01'
.\start_project.ps1
```

Mở [ứng dụng local](http://127.0.0.1:8051) và, khi Neo4j đang chạy, [Neo4j Browser](http://127.0.0.1:17474). Script có thể khởi động dịch vụ local; trạng thái thực tế phụ thuộc môi trường và model đã cài. Nếu chỉ muốn chạy web theo README:

```powershell
.\.venv\Scripts\python.exe run.py doctor
.\.venv\Scripts\python.exe run.py serve
```

Chạy `doctor` để kiểm tra điều kiện thực tế trước buổi thi. Không chạy `train`, `knowledge`, `export-cypher` hoặc `evaluate-mas` chỉ để mở demo: các lệnh này có thể tạo lại/ghi đè artifact hoặc kết quả tương ứng. Nếu muốn chạy lại cần chủ động chuẩn bị thời gian và sao lưu kết quả cần giữ.

**Bộ file nên mở sẵn:**

| Cần trình bày | File |
|---|---|
| Sơ đồ và câu trả lời | `reports/HIEU_HE_THONG_VA_VAN_DAP_PROJECT_V3.md` |
| Kiến trúc LangGraph | `src/diabetes_lab/agents/workflow.py` |
| Lớp agent và rules | `src/diabetes_lab/agents/components.py` |
| Hợp đồng trao đổi | `src/diabetes_lab/agents/contracts.py` |
| MLP và mode | `src/diabetes_lab/learning/neural.py`, `learning/predict.py` |
| RAG | `src/diabetes_lab/knowledge/search.py` |
| Query minh họa | `neo4j/queries/neighbors.cypher`, `graph_paths.cypher` |
| Kết quả ML | `outputs/ml/metrics.json`, `outputs/ml/registry.json` |
| Kết quả MAS v3 | `outputs/evaluation/mas_v3/offline/summary.json` |
| Kịch bản mẫu | `outputs/evaluation/mas_v3/offline/threshold_conflict.json` |
| Kiểm thử đã lưu | `outputs/validation_v3/verification_summary.json` |

## 8. Mẫu giới thiệu project trong khoảng 90 giây

> Thưa thầy, project của em là Dương Diabetes Lab, một ứng dụng local kết hợp mô hình dự đoán tiểu đường với Knowledge Graph, RAG và workflow đa agent.
>
> Nhánh dữ liệu sử dụng CSV 100.000 dòng, sau loại trùng còn 96.146. Em chia riêng train, calibration, validation và test. Em so sánh một số model; trong workflow MAS 3.0, Prediction Agent dùng MLP cho cả chế độ full và screening, tùy có đủ hai xét nghiệm hay không. Kết quả là xác suất của nhãn trong dataset, không phải chẩn đoán.
>
> Nhánh tri thức có 842 thực thể và 1.105 evidence/quan hệ ngữ nghĩa có nguồn. Knowledge Agent kết hợp tìm kiếm từ khóa, cụm từ đặc trưng, embedding và duyệt graph để cung cấp evidence. Các vai trò Patient Data, Prediction, Rule-Based, Knowledge, Advisor, Critic, Explanation và Monitoring được Coordinator điều phối bằng LangGraph. Kết quả có thể xem theo từng bước, kèm nguồn và audit.
>
> Em đánh giá model trên test và đánh giá hệ thống bằng 24 tình huống offline cùng các kiểm thử đã lưu. Điểm còn hạn chế là chưa ngoại kiểm lâm sàng, nguồn tri thức chưa được thẩm định toàn diện và các phép kiểm citation chưa chứng minh câu trả lời đúng hoàn toàn. Vì vậy em coi đây là prototype hỗ trợ học tập và phân tích.
