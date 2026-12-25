# Giải thích Project 01 và ôn tập vấn đáp theo các câu hỏi của thầy

**Sinh viên:** Dương Trọng Thắng — B23DCCN752 — D23CTPM01  
**Project:** Dương Diabetes Lab — hệ đa agent kết hợp ML/DL và GraphRAG  
**GitHub:** <https://github.com/duongthang2710/PTHTTM>  
**Đối chiếu:** mã nguồn và kết quả đang lưu trong Project 01 ngày 05/11/2026.

Tài liệu này dùng để hiểu bài và luyện trả lời trực tiếp. Các đoạn **“Có thể trả lời”** được viết theo ngôi “em” để thuận tiện trình bày. Phần giải thích phía sau giúp trả lời khi thầy hỏi sâu hơn. Các nội dung suy rộng từ “v.v.” và “...” trong ảnh là câu hỏi ôn tập dự kiến, không phải nguyên văn yêu cầu hay cam kết thầy sẽ hỏi.

## 1. Đọc yêu cầu trong ảnh và xác định trọng tâm

| Nội dung trong ảnh | Cần chuẩn bị | Phần tương ứng |
|---|---|---|
| Agent là gì, dùng làm gì? | Vai trò, công cụ, trạng thái, điều phối, mức tự chủ, khác chatbot | 3 |
| Batch, epoch | Định nghĩa, số bước cập nhật, cấu hình thật | 4.1–4.3 |
| Phân biệt CNN, LSTM, RNN… | MLP, CNN, RNN, LSTM, GRU, Transformer; chọn kiến trúc theo dữ liệu | 5 |
| Gradient descent, layer, các hàm gradient descent | Neuron, layer, activation, backpropagation, optimizer, learning rate | 4.4–4.9 |
| Training loss, validation loss, v.v. | Loss/metric, overfitting, early stopping, dropout, train/eval, leakage | 6 |
| Có 2 tập dataset để so sánh | Phân biệt hai tập con với hai nguồn dữ liệu độc lập; hiện trạng và cách bổ sung | 7 |
| Câu hỏi có thể nhiều hơn | Chọn mô hình, imbalance, calibration, SHAP, RAG, ablation, giới hạn | 8–9 |

**Hai điểm phải nói đúng hiện trạng:** project hiện chỉ có **một dataset phân loại**, được chia thành nhiều tập con; full và screening là hai bộ đặc trưng của dataset đó. Lịch sử MLP hiện lưu **validation BCE theo epoch**, chưa lưu training loss theo epoch. Tài liệu giải thích cả cách bổ sung nhưng không coi các việc chưa làm là kết quả đã có.

## 2. Giới thiệu project trong khoảng 90 giây

**Có thể trả lời:**

> Thưa thầy, project của em xây dựng một hệ thống phân tích dữ liệu tiểu đường kết hợp hai nhánh. Nhánh thứ nhất dùng học máy và mạng MLP để phân loại nhãn diabetes từ hồ sơ dạng bảng. Nhánh thứ hai truy xuất bằng chứng từ kho tri thức có đồ thị để hỗ trợ giải thích và cung cấp nguồn.
>
> Em so sánh Logistic Regression, Random Forest, XGBoost và MLP trên hai bộ đặc trưng. Bộ full có tám đặc trưng, bao gồm HbA1c và glucose; bộ screening bỏ hai xét nghiệm này. Em chia riêng dữ liệu huấn luyện, hiệu chỉnh xác suất, chọn mô hình/ngưỡng và kiểm tra cuối. Theo validation, bản chạy chọn XGBoost cho full và MLP cho screening.
>
> Các vai trò Supervisor, Intake, Risk, Knowledge, Advisor và Critic được phối hợp bằng LangGraph. Hệ thống tiếp nhận câu hỏi, kiểm tra hồ sơ, gọi mô hình, tìm bằng chứng, viết nháp và kiểm tra trước khi trả lời. Đây là workflow kết hợp luật và LLM, có vòng sửa và giới hạn số lượt.
>
> Điểm em cần nhấn mạnh là xác suất đầu ra chỉ gắn với nhãn trong dataset. Kết quả chưa phải dự đoán nguy cơ tương lai hay kết luận chẩn đoán. Model ngôn ngữ nhỏ còn hạn chế: ở cấu hình đầy đủ, toàn bộ 24 tình huống đánh giá local phải dùng phương án trích xuất bằng chứng sau bước kiểm duyệt. Em đã trình bày điều này trong báo cáo thay vì xem tỷ lệ trích dẫn cao là chất lượng sinh tốt.

### 2.1. Sơ đồ dễ nhớ

```text
CSV hồ sơ → làm sạch → chia tập → tiền xử lý → train 4 mô hình
                                                  ↓
                                  hiệu chỉnh → chọn model/ngưỡng
                                                  ↓
                                           dự đoán + SHAP

Câu/quan hệ có nguồn → kiểm tra ontology → KG + chỉ mục lexical/embedding
                                                  ↓
                                             bằng chứng

Câu hỏi/hồ sơ → điều phối agent → kết hợp kết quả và bằng chứng
                              → bản nháp → Critic → sửa/fallback → giao diện
```

### 2.2. Ba loại mô hình trong project có nhiệm vụ khác nhau

| Thành phần | Làm gì? | Huấn luyện trong project? |
|---|---|---|
| Logistic, Random Forest, XGBoost, MLP | Phân loại nhãn diabetes | Có, từ CSV |
| MiniLM đa ngôn ngữ | Biến câu thành vector phục vụ truy xuất | Dùng trọng số tải sẵn, không fine-tune |
| Qwen2.5-0.5B-Instruct | Xử lý ngôn ngữ, đề xuất tool, soạn/kiểm tra nội dung | Dùng trọng số tải sẵn, không fine-tune |

**Không nói:** “Em train cả hệ agent, Qwen và embedding bằng CSV tiểu đường.” CSV dùng cho mô hình phân loại; RAG cung cấp ngữ cảnh khi suy luận, không tự cập nhật trọng số LLM.

## 3. Agent: giải thích đúng phần mới của project

### 3.1. Agent là gì?

**Có thể trả lời:**

> Trong project, em hiểu agent là một thành phần có nhiệm vụ cụ thể, nhận trạng thái đầu vào, thực hiện xử lý hoặc gọi công cụ rồi tạo kết quả cho bước tiếp theo. Agent không chỉ viết văn bản: nó còn tham gia lựa chọn hành động và sử dụng dữ liệu bên ngoài. Hệ của em dùng một workflow có các vai trò chuyên trách, trong đó luật kiểm tra và điều phối kết hợp với LLM.

Phân biệt các khái niệm:

| Khái niệm | Ý nghĩa trong bài |
|---|---|
| LLM | Mô hình tạo/xử lý ngôn ngữ |
| Tool | Hàm có đầu vào/đầu ra xác định, ví dụ dự đoán xác suất hoặc tìm evidence |
| Agent | Vai trò sử dụng trạng thái, logic và có thể sử dụng LLM/tool để thực hiện nhiệm vụ |
| Workflow | Cấu trúc các bước và điều kiện chuyển bước |
| Multi-agent | Nhiều vai trò phối hợp, chia sẻ kết quả; không bắt buộc có nhiều bộ trọng số |
| State | Hồ sơ, dự đoán, evidence, nháp, critique, cảnh báo và trace của một lượt |

Tham khảo ý tưởng phối hợp suy luận và hành động tại [ReAct](https://arxiv.org/abs/2210.03629). Bản triển khai này có giới hạn công cụ và nhánh do code quy định; không nên giới thiệu như hệ tự lập kế hoạch hoàn toàn tự do.

### 3.2. Vì sao thêm agent trong khi đã có mô hình dự đoán?

**Có thể trả lời:**

> Mô hình phân loại trả về xác suất và nhãn, nhưng chưa giải quyết việc hiểu câu hỏi, phát hiện thiếu dữ liệu, tìm tài liệu, ghép nguồn và kiểm tra câu trả lời. Em tách các nhiệm vụ đó thành vai trò để dễ theo dõi, kiểm thử và thay thế từng phần. Việc tách vai trò cũng có chi phí: nhiều bước xử lý hơn và có thể lan truyền lỗi giữa các bước, nên em có đánh giá ablation thay vì mặc định nhiều agent sẽ tốt hơn.

### 3.3. Các vai trò làm gì?

| Vai trò | Đầu vào chính | Việc làm | Đầu ra |
|---|---|---|---|
| Supervisor | Câu hỏi, form, lịch sử hồ sơ | Chọn `ask`, `assess`, `both`; kết hợp luật với đề xuất LLM | Intent, trace |
| Intake | Form, câu hỏi, hồ sơ trước | Chuẩn hóa trường, kiểm tra giá trị/đơn vị, phát hiện thiếu | Profile, missing, warnings |
| Risk | Hồ sơ hợp lệ | Gọi model full/screening, SHAP, what-if | Xác suất, nhãn, giải thích đối chiếu |
| Knowledge | Câu hỏi và hồ sơ | Tìm evidence, mở rộng đồ thị, đối chiếu điều kiện xét nghiệm | Evidence, URL, ngưỡng và cảnh báo |
| Advisor | Câu hỏi, evidence, critique | Soạn nháp có mã nguồn trích dẫn | Draft, raw drafts |
| Critic | Draft, evidence | Kiểm tra ID, số liệu, câu thiếu nguồn và một số mẫu rủi ro | Chấp nhận, yêu cầu sửa hoặc fallback |

`Finalize` là bước ghép câu trả lời, xác suất, cảnh báo và ghi chú. Vì thế có **sáu vai trò chính** nhưng **bảy node** trong đồ thị xử lý. Không nhầm số node với số model được huấn luyện.

### 3.4. Sáu agent có phải sáu LLM không?

**Có thể trả lời:**

> Không ạ. Các vai trò chia sẻ cùng backend Qwen local, có nhiệm vụ và ngữ cảnh gọi khác nhau. Một số xử lý quan trọng được thực hiện bằng hàm Python và luật. Chẳng hạn xác suất phải lấy từ model đã train, không để LLM tự đoán ra một con số.

### 3.5. Luồng xử lý và vòng lặp thực tế

```text
Supervisor
├─ ask → Knowledge
└─ assess/both → Intake
                  ├─ thiếu trường bắt buộc → Knowledge
                  └─ đủ trường → Risk
                                  ├─ screening → Intake ghi yêu cầu xét nghiệm
                                  └─ full → Knowledge

Knowledge → nếu chưa có evidence và chưa đủ 2 lượt: tìm lại
          → Advisor → Critic
                       ├─ còn lỗi và mới viết 1 lượt → Advisor sửa
                       └─ chấp nhận hoặc đã đủ 2 lượt → Finalize
```

Lượt quay lại Intake sau screening hiện tạo thông báo yêu cầu bổ sung xét nghiệm; không dừng chương trình để đợi người dùng nhập ngay trong cùng vòng chạy. Intake thấy đã có prediction sẽ chuyển sang Knowledge. Giới hạn recursion là 24; Advisor tối đa hai lượt soạn; Knowledge tối đa hai lượt tìm ở vòng chính. Các planner công cụ Risk/Knowledge cũng có giới hạn bước.

### 3.6. Critic có bảo đảm đúng hoàn toàn không?

**Có thể trả lời:**

> Không ạ. Critic hiện chủ yếu kiểm tra quy tắc: ID có trong evidence không, có số không xuất hiện trong nguồn không, câu có gắn trích dẫn không và có mẫu chẩn đoán hay liều thuốc không. Những điều đó giúp phát hiện một nhóm lỗi nhưng chưa chứng minh câu được nguồn hỗ trợ về ý nghĩa. Muốn đánh giá đầy đủ cần người chấm hoặc bộ kiểm tra ngữ nghĩa riêng.

Sau lượt sửa thứ hai, nếu vẫn còn lỗi, code chuyển sang `safe_extract`: trích tối đa năm bằng chứng có ID. Đây là cơ chế dự phòng. **Fallback 100% thể hiện nhánh dự phòng được dùng nhiều, đồng thời cho thấy năng lực soạn nháp của LLM còn yếu.** Không được gọi đó là “LLM trả lời chính xác 100%”.

### 3.7. Hệ có bộ nhớ gì?

Trong một lượt, state lưu toàn bộ kết quả xử lý để các vai trò dùng chung. Giữa các lượt, ứng dụng có lưu hồ sơ theo phiên trong SQLite. Không nên gọi đây là trí nhớ hội thoại ngữ nghĩa đầy đủ, hay khẳng định dùng LangGraph checkpoint/time travel: phần đó chưa được triển khai trong workflow hiện tại.

### 3.8. Thầy hỏi “agent của em thực sự tự chủ đến đâu?”

> Mức tự chủ của hệ nằm trong phạm vi được thiết kế. LLM có thể đề xuất intent hoặc lời gọi công cụ, nhưng graph, validator, giới hạn số bước và các hàm tính toán kiểm soát luồng. Một số công cụ ML và tìm kiếm được gọi trực tiếp để bảo đảm có kết quả thực. Em mô tả đây là workflow agent kết hợp luật và LLM, không phải tất cả hành vi đều do LLM tự quyết định.

## 4. Kiến thức nền tảng deep learning gắn với MLP của bài

### 4.1. Sample, feature, label, tensor là gì?

Một sample là một dòng hồ sơ. Feature là thông tin đầu vào như tuổi, BMI, tiền sử; label là `diabetes` bằng 0 hoặc 1. Tensor là mảng nhiều chiều dùng biểu diễn dữ liệu và tham số mạng. Trong một batch, `X` có dạng `[B, d]`, target trong code được đổi thành `[B, 1]`, đầu ra mạng cũng là `[B, 1]`.

Bộ full có tám cột đầu vào gốc, nhưng sau one-hot có nhiều chiều hơn. “Tám đặc trưng gốc” không đồng nghĩa mạng chỉ có tám neuron đầu vào.

### 4.2. Batch, epoch, iteration khác nhau thế nào?

**Có thể trả lời:**

> Batch là một nhóm mẫu được xử lý cùng nhau để tính loss và gradient. Epoch là một lượt đi qua toàn bộ tập mẫu đang dùng để cập nhật trọng số. Iteration trong vòng train này là một lần xử lý batch và cập nhật trọng số. Vì một epoch gồm nhiều batch, một epoch có nhiều iteration.

Với `N` mẫu cập nhật và batch size `B`, khi không bỏ batch cuối:

```text
số iteration mỗi epoch = ceil(N / B)
```

**Ví dụ đúng với code:** tập train ngoài có 67.302 mẫu. MLP tách 12% bên trong để early stopping, còn **59.225 mẫu cập nhật** và **8.077 mẫu validation nội bộ**. Với batch 512, mỗi epoch có **116 lần cập nhật**, batch cuối có 345 mẫu. Không tính 132 lần cập nhật từ toàn bộ 67.302 mẫu, vì phần validation nội bộ không cập nhật trọng số.

Tham khảo khái niệm vòng cập nhật tại [PyTorch — Optimizing Model Parameters](https://docs.pytorch.org/tutorials/beginner/basics/optimization_tutorial.html).

### 4.3. Batch lớn/nhỏ và epoch nhiều/ít ảnh hưởng gì?

| Thay đổi | Tác động thường gặp | Không nên kết luận |
|---|---|---|
| Batch lớn hơn | Cần nhiều bộ nhớ; ít cập nhật hơn mỗi epoch; gradient ít nhiễu hơn | Luôn nhanh hơn trên mọi CPU/GPU hoặc luôn tốt hơn |
| Batch nhỏ hơn | Nhiều cập nhật hơn; gradient nhiễu hơn | Nhiễu luôn có lợi |
| Tăng epoch | Thêm cơ hội tối ưu | Chắc chắn tăng khả năng tổng quát |
| Quá ít epoch | Có thể chưa học đủ | Mọi loss cao đều chỉ do thiếu epoch |

Batch 512 và tối đa 24 epoch là cấu hình đã chạy. Chưa có thí nghiệm so sánh batch 128/256/512 nên không nói 512 là tối ưu.

### 4.4. Neuron và layer là gì? Mạng của em có mấy lớp?

Một neuron trong lớp fully connected tính tổng có trọng số và bias, sau đó thường qua activation:

```text
z = w1*x1 + w2*x2 + ... + wd*xd + b
a = f(z)
```

Một layer thực hiện phép biến đổi trên tensor. Kiến trúc MLP thật trong `neural.py`:

```text
Input(d)
 → Linear(d, 48) → ReLU → Dropout(0.15)
 → Linear(48, 24) → ReLU
 → Linear(24, 1) → logit
```

Mạng có **hai lớp ẩn**, **ba lớp Linear có tham số học**, và **sáu module trong Sequential**. Nếu tính cả tầng input trong sơ đồ thường gọi là input–hidden–hidden–output. Khi thầy hỏi số layer cần nói rõ quy ước, không đếm ReLU/Dropout như một lớp trọng số riêng.

Với artifact hiện tại, full có `d=15`, screening có `d=13`: ba chiều one-hot giới tính và sáu chiều one-hot hút thuốc, cộng sáu hoặc bốn chiều số. Các chiều phụ thuộc category đã fit trên tập train.

Số tham số MLP, gồm bias:

```text
P = (d + 1)*48 + (48 + 1)*24 + (24 + 1)*1
full:      1.969 tham số
screening: 1.873 tham số
```

Đây là số tham số MLP phân loại, không phải số tham số Qwen. Công thức lớp Linear có thể đối chiếu [PyTorch Linear](https://docs.pytorch.org/docs/2.11/generated/torch.nn.Linear.html).

### 4.5. Weight, bias, parameter và hyperparameter

| Loại | Ví dụ | Cách xác định |
|---|---|---|
| Parameter | Weight, bias trong Linear | Học từ gradient trên train |
| Hyperparameter | Số neuron 48/24, learning rate, batch, dropout | Đặt trước hoặc chọn bằng validation |
| Trạng thái tiền xử lý | Mean/std, median, category one-hot | Fit từ dữ liệu train |
| Ngưỡng quyết định | 0,575 hoặc 0,145 | Chọn trên validation ngoài theo F1 |

Ngưỡng không phải trọng số được backpropagation cập nhật trong MLP này.

### 4.6. Vì sao cần activation? ReLU, sigmoid, softmax khác nhau gì?

Nếu chỉ ghép các phép affine mà không có activation phi tuyến, nhiều lớp vẫn tương đương một phép affine. ReLU tạo phi tuyến và có dạng `max(0,z)`. Sigmoid đưa một logit về khoảng (0,1), phù hợp đầu ra xác suất nhị phân. Softmax chuẩn hóa vector logit thành tổng xác suất bằng 1, thường dùng phân loại nhiều lớp loại trừ nhau.

Trong bài: lớp ẩn dùng ReLU; lớp cuối xuất **logit**, không đặt sigmoid trong `network()`. Khi train, loss đã xử lý sigmoid ổn định bên trong. Khi suy luận, `predict_proba()` mới gọi `torch.sigmoid`. Không đưa sigmoid hai lần trước `BCEWithLogitsLoss`.

### 4.7. Gradient và gradient descent là gì?

**Có thể trả lời:**

> Gradient là vector đạo hàm riêng của loss theo các tham số, cho biết loss thay đổi cục bộ theo tham số như thế nào. Gradient descent cập nhật theo hướng ngược gradient để giảm loss. Learning rate quyết định độ lớn bước cập nhật.

Quy tắc cơ bản:

```text
theta_mới = theta_cũ - learning_rate * gradient(loss, theta_cũ)
```

Ví dụ minh họa, không phải số đo của project: `L(w)=(w-3)^2`, ở `w=1` thì gradient `2*(1-3)=-4`. Với learning rate 0,1, cập nhật thành `w=1,4`, gần điểm cực tiểu 3 hơn. Với mạng phi tuyến, không có bảo đảm mọi bước hay mọi epoch đều làm validation loss giảm.

### 4.8. Backpropagation và optimizer khác nhau thế nào?

Backpropagation dùng quy tắc dây chuyền để tính gradient qua mạng. Optimizer dùng gradient và trạng thái của nó để cập nhật tham số. Trong code:

```python
opt.zero_grad()                       # xóa gradient từ bước trước
loss = criterion(net(xt[batch]), yt[batch])  # forward và tính loss
loss.backward()                       # backpropagation: tính gradient
opt.step()                            # AdamW: cập nhật tham số
```

Nếu không xóa gradient, PyTorch cộng dồn gradient qua các lần backward. Tích lũy có thể là chủ ý trong kỹ thuật gradient accumulation, nhưng vòng train hiện tại không dùng kỹ thuật đó. `backward()` không tự thực hiện bước cập nhật tham số.

### 4.9. “Các hàm gradient descent” nên hiểu và trả lời ra sao?

Có hai cách phân loại cần phân biệt.

**Theo số mẫu dùng để ước lượng gradient:**

| Cách | Số mẫu mỗi cập nhật | Đặc điểm |
|---|---:|---|
| Full-batch gradient descent | Toàn bộ tập cập nhật | Một bước mỗi epoch; tốn tài nguyên khi dữ liệu lớn |
| Stochastic gradient descent theo nghĩa chặt | Một mẫu | Nhiều bước, gradient nhiễu |
| Mini-batch gradient descent | Một nhóm mẫu | Cân bằng tính toán và độ nhiễu; bài dùng batch 512 |

**Theo thuật toán optimizer:**

| Optimizer | Ý tưởng chính | Có dùng train MLP hiện tại? |
|---|---|---|
| SGD | Bước theo gradient; có thể thêm momentum | Không |
| Momentum | Dùng hướng tích lũy từ các bước trước | Không chạy như cấu hình riêng |
| AdaGrad | Điều chỉnh bước theo gradient bình phương tích lũy | Không |
| RMSprop | Dùng trung bình trượt gradient bình phương | Không |
| Adam | Kết hợp moment bậc một và bậc hai, có hiệu chỉnh bias | Không chạy như cấu hình riêng |
| AdamW | Adam với weight decay tách khỏi gradient của loss | Có |

**Có thể trả lời:**

> MLP của em tối ưu bằng mini-batch AdamW, learning rate 0,001 và weight decay 0,001. Mini-batch mô tả lượng dữ liệu mỗi bước; AdamW mô tả cách dùng gradient để cập nhật. Em chưa so sánh các optimizer nên không kết luận AdamW là tốt nhất.

Các optimizer xem tại [PyTorch torch.optim](https://docs.pytorch.org/docs/2.11/optim.html); cách tách weight decay xem [PyTorch AdamW](https://docs.pytorch.org/docs/stable/generated/torch.optim.AdamW).

Learning rate quá lớn có thể gây dao động hoặc mất ổn định; quá nhỏ có thể học chậm. Weight decay làm co trọng số, khác learning rate. Code chưa có learning-rate scheduler hoặc gradient clipping; không nói các kỹ thuật đó đã được dùng.

## 5. Phân biệt MLP, CNN, RNN, LSTM, GRU và Transformer

### 5.1. Bảng so sánh để trả lời nhanh

| Kiến trúc | Cách khai thác dữ liệu | Ví dụ phù hợp | Vị trí trong project |
|---|---|---|---|
| MLP | Kết nối đầy đủ giữa các tầng; vector đầu vào cố định | Dữ liệu bảng, vector đặc trưng | Có train cho phân loại |
| CNN | Kernel chia sẻ trọng số, khai thác cấu trúc cục bộ | Ảnh; tín hiệu/chuỗi với Conv1d | Không train trong bài |
| RNN | Trạng thái ẩn truyền qua các bước chuỗi | Chuỗi thời gian, văn bản | Không train trong bài |
| LSTM | RNN có cell state và các cổng điều khiển thông tin | Chuỗi cần ghi nhớ dài hơn | Không train trong bài |
| GRU | RNN có reset/update gate, cấu trúc gọn hơn LSTM | Chuỗi, tài nguyên giới hạn | Không train trong bài |
| Transformer | Attention giữa các vị trí, kết hợp thông tin vị trí | Văn bản, chuỗi và nhiều loại dữ liệu khác | Dùng model pretrained cho ngôn ngữ/embedding |

### 5.2. CNN khác MLP ở đâu?

CNN dùng bộ lọc trượt và chia sẻ trọng số để tìm mẫu cục bộ. Trên ảnh, một bộ lọc có thể phát hiện cùng kiểu đường nét ở nhiều vị trí. MLP không mặc định có cấu trúc cục bộ hay chia sẻ kernel đó. CNN không chỉ dùng cho ảnh: Conv1d còn dùng cho tín hiệu/chuỗi. Đối chiếu phép tích chập tại [PyTorch Conv2d](https://docs.pytorch.org/docs/2.11/generated/torch.nn.Conv2d.html).

**Nếu hỏi vì sao không dùng CNN:**

> Mỗi dòng CSV của em là hồ sơ với các cột có ý nghĩa khác nhau. Thứ tự tuổi, BMI, glucose không tạo lưới ảnh có quan hệ lân cận tự nhiên. Em chọn MLP và các mô hình cây làm baseline phù hợp hơn với biểu diễn hiện tại; muốn dùng CNN cần một giả thuyết biểu diễn và thí nghiệm chứng minh.

### 5.3. RNN khác LSTM ở đâu?

RNN đơn giản cập nhật trạng thái dạng:

```text
h_t = tanh(W_x*x_t + W_h*h_(t-1) + b)
```

Thông tin và gradient đi qua nhiều bước có thể suy giảm hoặc tăng mạnh. LSTM bổ sung cell state cùng input/forget/output gate để kiểm soát ghi, giữ và đọc thông tin; hỗ trợ học phụ thuộc dài nhưng không loại bỏ mọi khó khăn tối ưu. Tham khảo [RNN](https://docs.pytorch.org/docs/2.11/generated/torch.nn.RNN.html) và [LSTM](https://docs.pytorch.org/docs/2.11/generated/torch.nn.LSTM.html) của PyTorch.

**Nếu hỏi bài có dùng LSTM được không:**

> Nếu có nhiều lần đo theo thời gian cho từng bệnh nhân, em có thể biểu diễn thành chuỗi và thử LSTM/GRU. Dataset hiện tại không có patient ID và lịch sử đo theo thời gian, nên em không tự coi các dòng độc lập là các bước liên tiếp của cùng bệnh nhân.

### 5.4. GRU khác LSTM thế nào?

GRU dùng reset gate và update gate; không có cell state riêng theo cấu trúc LSTM chuẩn. Với cùng kích thước input/hidden, GRU thường có ít tham số hơn LSTM chuẩn. Chất lượng vẫn phụ thuộc dữ liệu và cấu hình, không có thứ hạng luôn đúng. Tham khảo [PyTorch GRU](https://docs.pytorch.org/docs/2.11/generated/torch.nn.GRU.html).

### 5.5. Transformer khác RNN thế nào? Qwen có liên quan gì?

Transformer dùng attention để kết hợp thông tin giữa các vị trí, cần cơ chế biểu diễn vị trí. Huấn luyện có thể xử lý nhiều vị trí song song hơn RNN; LLM tự hồi quy vẫn sinh token từng bước. Self-attention tiêu chuẩn có chi phí theo số cặp token, thường tỷ lệ bậc hai với độ dài chuỗi; đây không phải công thức cho mọi biến thể tối ưu. Xem [Attention Is All You Need](https://arxiv.org/abs/1706.03762).

Trong project, Qwen là LLM dùng để xử lý/sinh ngôn ngữ; MiniLM tạo vector để tìm kiếm. Chúng không thay thế MLP/XGBoost đang phân loại dữ liệu bảng. Không nói MLP “dùng Transformer bên trong”.

### 5.6. Thầy hỏi “deep learning có chắc tốt hơn machine learning không?”

> Không ạ. Với dữ liệu bảng và cấu hình đã chạy, full XGBoost có AP test khoảng 0,8788, cao hơn MLP khoảng 0,8580. MLP được chọn ở screening theo AP validation, nhưng lợi thế trên test nhỏ và chưa có kiểm định nhiều seed. Em chọn theo kết quả và bối cảnh, không dựa vào việc mô hình mới hoặc sâu hơn.

## 6. Loss, validation và các câu hỏi suy rộng từ “v.v.”

### 6.1. Loss là gì? Bài dùng loss nào?

Loss đo mức sai của đầu ra so với nhãn và được dùng để tính gradient. MLP dùng `nn.BCEWithLogitsLoss()` cho nhị phân. Với xác suất `p=sigmoid(z)` và nhãn `y`:

```text
BCE = -[y*log(p) + (1-y)*log(1-p)]
```

Trong code, loss nhận logit `z`; sigmoid và phép tính log-loss được kết hợp để ổn định số học. Nếu y=1, p=0,9 thì loss nhỏ; p=0,1 thì loss lớn. Đây là ví dụ khái niệm, không phải số đo riêng của lần train. Tham khảo [BCEWithLogitsLoss](https://docs.pytorch.org/docs/2.11/generated/torch.nn.BCEWithLogitsLoss.html).

### 6.2. Training loss và validation loss khác nhau gì?

**Có thể trả lời:**

> Training loss tính trên dữ liệu dùng học trọng số. Validation loss tính trên dữ liệu giữ riêng, không cập nhật trọng số bằng gradient trên tập đó. So sánh diễn biến hai loss giúp kiểm tra việc học và nguy cơ overfitting. Bản code hiện tính loss từng batch để backward nhưng chỉ lưu validation BCE theo epoch, nên em chưa có đủ hai đường loss thực nghiệm để trình bày một learning curve đầy đủ.

Không lấy F1 test hay Brier sau calibration gắn nhãn thành “training loss”. Chúng khác dữ liệu, thời điểm và mục đích đo.

### 6.3. Loss khác accuracy, precision, recall, F1 như thế nào?

Loss trong bài là hàm khả vi để tối ưu trọng số; các metric dùng đánh giá hành vi dự đoán. Accuracy/F1 sau đặt ngưỡng không phải loss đang backpropagate. Loss giảm cũng không bảo đảm F1 ở một ngưỡng cố định tăng.

| Chỉ số | Ý nghĩa |
|---|---|
| Accuracy | Tỷ lệ dự đoán đúng trên tổng số mẫu |
| Precision = TP/(TP+FP) | Trong mẫu dự đoán dương, bao nhiêu mẫu có nhãn dương |
| Recall = TP/(TP+FN) | Trong mẫu có nhãn dương, phát hiện được bao nhiêu |
| F1 = 2PR/(P+R) | Trung bình điều hòa precision và recall |
| AP | Tóm tắt precision–recall theo các ngưỡng; code dùng `average_precision_score` |
| ROC-AUC | Khả năng xếp hạng dương cao hơn âm qua các ngưỡng |
| Brier | Trung bình `(p-y)^2`, thấp hơn tốt hơn; phản ánh sai số xác suất |

Báo cáo dùng nhãn “PR-AUC” cho trường `pr_auc`, nhưng giá trị thực được tính bằng **average precision (AP)**, không phải phép tích phân hình thang của đường PR. Khi vấn đáp nên gọi AP hoặc nêu rõ cách tính.

### 6.4. Overfitting, underfitting, generalization

| Quan sát minh họa | Khả năng cần xem xét | Hướng kiểm tra |
|---|---|---|
| Train loss giảm, validation loss tăng kéo dài | Overfitting | Regularization, dữ liệu, early stopping |
| Cả hai loss cao, cải thiện ít | Underfitting hoặc tối ưu/biểu diễn chưa tốt | Cấu hình, feature, learning rate, lỗi code |
| Cả hai giảm | Dấu hiệu học tiến triển trên các tập đang đo | Vẫn cần test và dữ liệu ngoài nguồn |
| Validation thấp hơn train | Có thể do dropout khi train, độ khó hai tập, cách tổng hợp loss | Đo cùng chế độ, cùng quy ước; chưa kết luận leakage chỉ từ dấu hiệu này |

Generalization là khả năng làm tốt trên mẫu chưa dùng để học/chọn cấu hình. Một split ngẫu nhiên cùng nguồn chưa chứng minh tổng quát sang bệnh viện hay quần thể khác.

### 6.5. Early stopping trong bài hoạt động thế nào?

`TabularMLP.fit()` tách 12% của tập train ngoài làm validation nội bộ. Sau mỗi epoch, mạng chuyển sang eval và đo BCE. Nếu BCE tốt hơn best ít nhất `1e-5`, code lưu bản sao trọng số; nếu không, tăng biến đếm. Đủ bốn epoch không cải thiện thì dừng; khi kết thúc dùng **trọng số tốt nhất**, không mặc định trọng số epoch cuối.

Kết quả đã lưu:

| Bộ đặc trưng | Epoch thực chạy | Best epoch theo BCE | Validation BCE nội bộ đầu → best |
|---|---:|---:|---:|
| Full | 24 | 24 | 0,160059 → 0,091852 |
| Screening | 14 | 10 | 0,245321 → 0,238929 |

Full kết thúc vì đạt giới hạn 24 epoch. Screening đạt best ở epoch 10 rồi bốn epoch tiếp không cải thiện đủ nên dừng ở 14. Không khẳng định full đã hội tụ tối ưu; cũng không kết luận screening chắc chắn overfit chỉ dựa vào một đường validation dao động.

**Phân biệt hai validation:** validation nội bộ chọn trọng số MLP theo BCE; validation ngoài 7.211 mẫu chọn model theo AP và ngưỡng theo F1. Hai việc khác nhau.

### 6.6. Dropout, weight decay và chuẩn hóa dữ liệu làm gì?

Trong MLP, `Dropout(0.15)` làm zero ngẫu nhiên các activation với xác suất 15% khi train; không xóa vĩnh viễn neuron. Khi eval, dropout tắt. Đây là regularization nhằm giảm sự phụ thuộc quá mức giữa các activation. Tham khảo [PyTorch Dropout](https://docs.pytorch.org/docs/2.11/generated/torch.nn.Dropout.html).

AdamW có weight decay 0,001 để co trọng số trong cập nhật. StandardScaler đưa biến số về thang đo dựa trên mean/std của train; median imputer xử lý giá trị thiếu khi cần. One-hot biến category thành các chiều chỉ báo. Code chưa dùng SMOTE, class weight hay `pos_weight` cho MLP. Không nói bài đã cân bằng nhãn bằng các kỹ thuật này.

### 6.7. `train()`, `eval()` và `no_grad()` khác nhau gì?

`train()` bật hành vi huấn luyện của module như dropout. `eval()` chuyển sang hành vi đánh giá; nó **không tự tắt autograd**. `no_grad()` tắt ghi nhận gradient trong vùng tính toán để đánh giá/suy luận; nó **không tự đổi chế độ dropout**. Code dùng cả `net.eval()` và `torch.no_grad()` cho validation và dự đoán.

### 6.8. Data leakage là gì? Bài tránh đến đâu?

Leakage xảy ra khi thông tin không được phép từ validation/test hoặc tương lai tham gia vào việc học/chọn mô hình. Các bước hiện có: bỏ dòng trùng hoàn toàn trước chia; split có stratify; fit preprocessing bằng train ngoài; calibration và validation chọn model là hai tập tách nhau; chọn registry bằng AP validation, không bằng AP test. Nguyên tắc tham khảo [scikit-learn — Common pitfalls](https://scikit-learn.org/stable/common_pitfalls.html).

**Hai giới hạn cần hiểu:** không có patient ID nên chưa bảo đảm những hồ sơ liên quan của cùng một người được giữ cùng tập. Ngoài ra, preprocessing được fit trên cả train ngoài trước khi MLP tách validation nội bộ; vì thế thống kê biến đầu vào của phần validation nội bộ có tham gia preprocessing. Không có nhãn validation nội bộ đi vào gradient, nhưng để quy trình early stopping nghiêm ngặt hơn nên tách nội bộ trước, fit preprocessing trên phần cập nhật rồi transform phần giữ lại.

Test ngoài không dùng để chọn ngưỡng trong code. Tuy nhiên script có tính test cho tất cả ứng viên để so sánh; nếu sau đó con người dùng bảng test để chỉnh cấu hình nhiều lần thì test có thể bị dùng gián tiếp cho lựa chọn. Cần giữ một tập cuối mới khi phát triển thêm.

### 6.9. Nếu muốn bổ sung training loss thì phải làm gì?

Đây là hướng bổ sung, **chưa được thực hiện bởi tài liệu này**:

1. Sau mỗi batch, lấy `loss.item()` nhân số mẫu batch, cộng dồn rồi chia tổng mẫu để có training BCE trung bình đúng trọng số.
2. Lưu cùng epoch và validation BCE vào history.
3. Để so sánh loss thuần trên train/validation cùng chế độ, có thể tính thêm train BCE bằng `eval()` sau epoch; ghi rõ khác với loss tính lúc dropout đang bật.
4. Train lại, lưu metadata/config và vẽ hai đường từ số đo thật. Không dựng lại training loss từ validation loss có sẵn.

## 7. Câu “cần có 2 tập dataset để so sánh” phải hiểu thế nào?

### 7.1. Có hai cách hiểu, không đánh đồng

Ảnh không đủ để xác nhận thầy muốn hai tập con train/validation hay hai nguồn dữ liệu độc lập. Cần hiểu cả hai trường hợp để trả lời chính xác.

| Cách hiểu | Mục đích | Hiện trạng project |
|---|---|---|
| Train và validation/test từ một nguồn | Kiểm tra học và đánh giá trên mẫu giữ lại | Đã có, thực tế tách bốn phần |
| Hai dataset độc lập, cùng bài toán | So sánh độ bền trước thay đổi nguồn/quần thể | Chưa có kết quả này |
| Hai bộ feature full/screening | Đánh giá ảnh hưởng thiếu xét nghiệm | Đã có, vẫn cùng một dataset |
| CSV phân loại và kho RAG | Hai loại tài nguyên cho hai nhiệm vụ | Có, không phải hai dataset phân loại tương đương |

**Có thể trả lời khi thầy hỏi “Em có hai dataset chưa?”:**

> Hiện em có một dataset phân loại, đã chia train, calibration, validation và test. Em cũng so sánh full và screening trên cùng split, nhưng đó là hai bộ feature chứ chưa phải hai dataset độc lập. Nếu yêu cầu là so sánh hai nguồn dữ liệu, phần hiện tại chưa đáp ứng và cần bổ sung một dataset ngoài nguồn có nhãn, đơn vị và định nghĩa bài toán phù hợp.

### 7.2. Các tập con đang có dùng để làm gì?

| Tập | Số mẫu | Tỷ lệ xấp xỉ | Vai trò |
|---|---:|---:|---|
| Train ngoài | 67.302 | 70% | Fit tiền xử lý và model; MLP tách thêm nội bộ |
| Calibration | 7.211 | 7,5% | Fit phép hiệu chỉnh sigmoid, model gốc được đóng băng |
| Validation ngoài | 7.211 | 7,5% | Chọn model theo AP; chọn threshold theo F1 |
| Test | 14.422 | 15% | Báo kết quả sau lựa chọn |

Seed bằng 752; stratify giữ tỷ lệ nhãn gần nhau giữa các tập. Test không được dùng để backward, fit scaler hoặc chọn threshold. Đổi tên train/test thành “dataset 1/dataset 2” không tạo ra kiểm chứng ngoài nguồn.

### 7.3. Nếu bổ sung dataset thứ hai, thiết kế thí nghiệm thế nào?

Trước hết kiểm tra cùng đích dự đoán, cách gán nhãn, đơn vị và thời điểm đo; kiểm tra quyền sử dụng, dòng trùng và quan hệ bệnh nhân giữa hai nguồn. Không tải một file chỉ vì có chữ “diabetes” rồi ghép cột tùy ý.

Hai thiết kế có ý nghĩa khác nhau:

1. **Đánh giá từng nguồn:** chia A và B riêng, train các baseline với cùng nguyên tắc lựa chọn; báo kết quả A→A và B→B. Mục tiêu là xem hành vi trên từng nguồn; không khẳng định số lớn hơn đồng nghĩa phương pháp tốt hơn khi độ khó/nhãn khác nhau.
2. **Ngoại kiểm:** train/chọn cấu hình/hiệu chỉnh trên A, đóng băng cả preprocessing, model và threshold rồi test trên B. Nếu điều chỉnh bằng nhãn B, phải giữ riêng B-test mới; nếu không, B không còn là ngoại kiểm nguyên vẹn.

Full có HbA1c, còn một dataset khác có thể không có. Khi đó cần bộ đặc trưng chung thực sự tương thích; không tạo HbA1c giả từ nhãn hay lấy giá trị trung bình để tuyên bố đánh giá full công bằng. Định nghĩa label khác nhau còn có thể làm hai bài toán không tương đương dù cùng tên bệnh.

### 7.4. Bảng nên có khi đã chạy thêm — không phải kết quả hiện tại

| Hạng mục | Cần ghi nhận |
|---|---|
| Nguồn A/B | Tên nguồn, điều kiện sử dụng, hash, cỡ mẫu, tỷ lệ nhãn |
| Tương thích | Cột chung, đơn vị, ý nghĩa nhãn, missing |
| Quy trình | Split/seed, patient grouping nếu có, cấu hình và threshold |
| Phân loại | AP, ROC-AUC, precision, recall, F1, confusion matrix |
| Xác suất | Brier và reliability diagram |
| Độ tin cậy | Nhiều seed hoặc khoảng tin cậy phù hợp; ngoại kiểm giữ nguyên |

Không điền số giả vào bảng này. Trạng thái hiện tại là **chưa thực hiện ngoại kiểm trên dataset thứ hai**.

## 8. Những câu hỏi tiếp theo gắn với kết quả thực của project

### 8.1. Dữ liệu lấy ở đâu, đã xử lý gì?

> Em tái sử dụng CSV từ thư mục dữ liệu của bài tham khảo theo phạm vi được cho phép trong đề bài của em. File raw có 100.000 dòng, tám đặc trưng và nhãn diabetes. Em bỏ 3.854 dòng trùng hoàn toàn, còn 96.146; tỷ lệ nhãn dương khoảng 8,822%. Em tạo split và train lại artifact của bản mới. Hash và nguồn nhập nằm trong provenance.

Không nhận là dữ liệu tự thu thập, không khẳng định đã xác minh lâm sàng độc lập. Nhóm `Other` chỉ có 18 dòng sau làm sạch, quá ít để kết luận hiệu năng riêng cho nhóm này. Chuỗi `No Info` trong category hút thuốc không phải ô NaN; cần hiểu ý nghĩa thiếu thông tin dù thống kê NaN bằng 0.

### 8.2. Vì sao accuracy có thể đánh lừa?

Tỷ lệ âm khoảng 91,178%. Một bộ phân loại luôn đoán âm có accuracy khoảng 91,178% nhưng recall dương bằng 0. Vì vậy bài ưu tiên AP và báo thêm precision/recall/F1, confusion matrix. Không đọc accuracy cao thành phát hiện tốt bệnh nhân dương.

### 8.3. Full và screening là gì?

Full gồm giới tính, tuổi, tăng huyết áp, bệnh tim, hút thuốc, BMI, HbA1c và glucose. Screening bỏ hai xét nghiệm cuối. Khi thiếu xét nghiệm nhưng đủ sáu trường screening, dùng screening và cảnh báo; nếu thiếu trường bắt buộc, Intake yêu cầu bổ sung thay vì tự bịa hồ sơ.

Full có thông tin gần với tình trạng bệnh hơn nên kết quả mạnh hơn trong nguồn dữ liệu này. Đây vẫn là phân loại nhãn hiện có, không chứng minh dự báo một người sẽ mắc bệnh trong tương lai.

### 8.4. Bốn mô hình khác nhau ra sao?

| Mô hình | Ý tưởng | Cấu hình đã chạy |
|---|---|---|
| Logistic Regression | Tuyến tính trên log-odds, baseline đơn giản | max_iter 400 |
| Random Forest | Nhiều cây học trên mẫu/đặc trưng ngẫu nhiên rồi tổng hợp | 120 cây, min_samples_leaf 4 |
| XGBoost | Boosting cây tuần tự để cải thiện hàm mục tiêu có regularization | 180 cây, depth 4, learning rate 0,07 |
| MLP | Mạng feed-forward phi tuyến, học bằng gradient | 48–24, ReLU, dropout, AdamW |

Random Forest là bagging; XGBoost là boosting. Cây không học bằng backpropagation qua các lớp MLP. “Learning rate” của XGBoost là mức co đóng góp cây bổ sung; không đồng nhất với AdamW learning rate dù cùng tên.

### 8.5. Mô hình được chọn thế nào? Số liệu nào cần nhớ?

Mỗi bộ feature có bốn ứng viên. Model được chọn bằng **AP validation ngoài**; threshold của từng ứng viên được chọn theo **F1 validation ngoài**, duyệt 137 mức từ 0,02 đến 0,70. Không chọn threshold tối ưu trên test.

| Bộ | Model | AP test | F1 test |
|---|---|---:|---:|
| Full | Logistic | 0,8044 | 0,7102 |
| Full | Random Forest | 0,8652 | 0,7873 |
| Full | XGBoost — được chọn | 0,8788 | 0,7987 |
| Full | MLP | 0,8580 | 0,7741 |
| Screening | Logistic | 0,3098 | 0,3726 |
| Screening | Random Forest | 0,2735 | 0,3540 |
| Screening | XGBoost | 0,3145 | 0,3683 |
| Screening | MLP — được chọn | 0,3225 | 0,3716 |

Screening Logistic có F1 test nhỉnh hơn MLP nhưng không thay registry theo test: tiêu chí chọn model là AP validation. Chưa chạy nhiều seed nên không khẳng định chênh lệch nhỏ có ý nghĩa thống kê.

XGBoost full: threshold 0,575, precision khoảng 0,9462, recall 0,6910. Confusion matrix dạng `[[TN,FP],[FN,TP]]` là `[[13100,50],[393,879]]`. Đọc được 393 trường hợp nhãn dương bị bỏ sót; không che bằng precision cao.

MLP screening dùng threshold 0,145. Ngưỡng thấp không đồng nghĩa xác suất bị sai và không phải ngưỡng chẩn đoán y khoa. Tối ưu F1 cũng không tự đáp ứng một yêu cầu recall lâm sàng. Nếu ưu tiên giảm bỏ sót, cần quy định tiêu chí recall/chi phí lỗi và chọn lại trên validation rồi đánh giá độc lập.

### 8.6. Calibration là gì, có cải thiện không?

Calibration điều chỉnh ánh xạ điểm dự đoán sang xác suất; threshold biến xác suất thành nhãn. Hai việc khác nhau. Bài dùng sigmoid trên tập calibration với model gốc được đóng băng.

Ở full XGBoost, Brier thô khoảng 0,0245, sau hiệu chỉnh khoảng 0,0260: **xấu hơn** trên test vì Brier càng thấp càng tốt. Các artifact hiện vẫn phục vụ model calibrated theo pipeline đã thiết kế. Không sửa kết luận thành “hiệu chỉnh luôn tốt hơn”, cũng không chọn phương án dựa vào test rồi vẫn gọi test là hoàn toàn giữ kín cho lựa chọn mới.

### 8.7. SHAP giải thích cái gì? Có giải thích đúng MLP screening không?

SHAP thể hiện đóng góp đặc trưng trong mô hình được giải thích, phụ thuộc cách định nghĩa giá trị nền. Code hiện dùng TreeExplainer cho **XGBoost thô**, đầu ra log-odds; không phải đóng góp trực tiếp theo điểm phần trăm của xác suất calibrated.

Khi registry chọn MLP screening, biểu đồ SHAP vẫn là XGBoost screening đối chiếu. Vì vậy không nói đó là SHAP của MLP. SHAP không chứng minh nguyên nhân gây bệnh.

### 8.8. What-if có khuyên điều trị được không?

What-if thay một số feature rồi chạy lại **model được chọn** để so xác suất trước/sau. Đây là độ nhạy của model khi thay đầu vào, không phải ước lượng tác động nhân quả. Ví dụ giảm BMI trong form làm điểm giảm không chứng minh mức can thiệp đó sẽ giảm nguy cơ thực đúng bằng chênh lệch model.

### 8.9. RAG và GraphRAG trong bài khác nhau thế nào?

RAG tìm bằng chứng rồi cung cấp cho bước soạn câu trả lời. Bản này kết hợp lexical TF-IDF từ/cụm ký tự với embedding MiniLM đa ngôn ngữ 384 chiều. Graph expansion liên kết thực thể và đi tối đa hai bước để cộng điểm cho evidence theo đường quan hệ.

Graph hiện có 905 thực thể và 1.197 quan hệ ngữ nghĩa gắn bằng chứng; 20 URL, 50 record ngưỡng. Neo4j biểu diễn bằng node thực thể và node evidence, nên 905 không phải tổng số node vật lý trong Neo4j. Search local dùng graph/chỉ mục đã tạo; có tùy chọn lấy neighbors qua Neo4j. Không nói mọi phép vector search trong runtime đều chạy trong Neo4j chỉ vì đã tạo vector index.

Tên cấu hình C là `vector_only`, nhưng baseline vẫn dùng lexical+dense; điểm khác là **tắt graph expansion**, không phải chỉ còn vector thuần. Bản triển khai không dùng toàn bộ thuật toán community/global summarization của mọi framework mang tên GraphRAG.

### 8.10. Kho tri thức lấy ở đâu và đúng đến đâu?

Nguồn ban đầu là records trích máy và danh sách URL có sẵn từ bài tham khảo, không phải toàn văn 20 trang được bản này tự crawl. Bản mới kiểm tra schema/ontology, chuẩn hóa, tạo graph và index lại. Các cột chấm precision bằng tay còn trống; chưa có precision KG do người chấm. Không dùng điểm 0,94 của bài tham khảo để mô tả kết quả của mình.

### 8.11. Khi model và nguồn tri thức mâu thuẫn thì sao?

Artifact có tình huống nữ 46 tuổi, BMI 25, HbA1c 6,6 và glucose 85; model full trả khoảng 1,06% và nhãn 0. Hệ vẫn hiển thị cảnh báo khi HbA1c khớp điều kiện trong kho nguồn; không dùng điểm ML thấp để phủ nhận xét nghiệm. Đây là minh họa cách xử lý mâu thuẫn, không phải kết luận chẩn đoán cho người thật. Glucose còn cần biết thời điểm/điều kiện đo, không tự giả định là lúc đói.

### 8.12. Ablation là gì? Kết quả chứng minh gì?

Ablation thay hoặc bỏ một thành phần để xem khác biệt trong cùng thiết kế đánh giá.

| Cấu hình | Khác biệt |
|---|---|
| A | Workflow đầy đủ, graph expansion và Critic |
| B | Bỏ Critic |
| C | Bỏ graph expansion; giữ workflow/Critic và lexical+dense |
| D | Single-agent baseline, một prompt gom nhiệm vụ |

Bộ đánh giá có 24 tình huống × 4 cấu hình = 96 lượt mỗi chế độ, tách offline và Transformers local. Offline kiểm tra luồng, không đo năng lực sinh của Qwen. Local A/B/C đúng intent 87,5%; A và C trích dẫn hợp lệ 100% nhưng fallback 100%. B không có trích dẫn hợp lệ trong benchmark local này. D có số liệu cấu trúc đúng khoảng 58,3%; metric route của D không được định nghĩa cùng cách với A/B/C.

Các kết quả cho thấy lớp kiểm tra có tác dụng với những lỗi được định nghĩa, nhưng chưa chứng minh GraphRAG hay multi-agent vượt trội về ý nghĩa câu trả lời. A và C cùng fallback 100%, nên không dùng chúng để khẳng định graph làm chất lượng sinh tốt hơn. D còn khác cách prompt và phân rã nhiệm vụ, vì vậy chênh lệch không chỉ do “số agent”.

### 8.13. 73 test pass có nghĩa hệ đúng y khoa không?

Không. 73 test xác nhận các hành vi lập trình được kiểm tra, như split, validator, routing, tool và metric. Không thay thế đánh giá chuyên môn nội dung. Tương tự, citation ID tồn tại không chứng minh câu diễn giải đúng nguồn; 0 lỗi chạy không có nghĩa 0 lỗi kiến thức.

### 8.14. Chạy CPU, cache và tính tái lập cần nói gì?

Qwen 0.5B chạy CPU để phù hợp môi trường hiện có; model nhỏ có thể kém tuân thủ hơn, cần benchmark để đánh giá. Cache có thể trả lại kết quả đã sinh cho cùng yêu cầu. Bảng thời gian có nhiều cache hit không đại diện tốc độ sinh mới. Muốn so chi phí cần công bố cold/warm cache, token và cấu hình máy.

Seed 752 giúp cố định split, shuffle và khởi tạo trong những bước đã cấu hình. Seed không đảm bảo mọi máy/thư viện cho kết quả tuyệt đối giống nhau. Có manifest phiên bản/model revision, provenance và các artifact giúp đối chiếu lần chạy.

### 8.15. Độ phức tạp của MLP nên giải thích ở mức nào?

Với batch B, input d và lớp 48–24–1, phần nhân ma trận forward có chi phí xấp xỉ `O(B*(d*48 + 48*24 + 24))`, bỏ hằng số và activation. Một epoch phụ thuộc số mẫu cập nhật; backward cùng bậc với forward về kích thước các phép nhân, nhưng có thêm chi phí. Bộ nhớ còn chứa activation, gradient và trạng thái optimizer, không chỉ weight. Đây là phân tích lý thuyết đơn giản, không phải thời gian đo bằng giây của hệ.

## 9. Bài nói gợi ý và thứ tự demo khi bảo vệ

### 9.1. Bài nói khoảng 5–7 phút

**Mở đầu — khoảng 45 giây**

> Em thực hiện project kết hợp phân loại dữ liệu bảng và truy xuất tri thức. Mục tiêu là có một luồng từ hồ sơ đến xác suất, giải thích và bằng chứng có nguồn. Phần agent điều phối việc thu thập, tính toán và kiểm tra câu trả lời.

**Dữ liệu và train — khoảng 90 giây**

> Dữ liệu có 100.000 dòng, sau loại trùng còn 96.146, tỷ lệ nhãn dương khoảng 8,82%. Em tách train 70%, calibration 7,5%, validation 7,5% và test 15%. Em so sánh bốn mô hình trên bộ full tám feature và screening sáu feature. MLP dùng hai lớp ẩn 48 và 24, ReLU, dropout 0,15, BCEWithLogitsLoss và mini-batch AdamW. Batch 512 là mỗi nhóm tính gradient; epoch là một lượt qua tập cập nhật. MLP có validation nội bộ để early stopping, khác tập validation ngoài dùng chọn model và threshold.

**Kết quả mô hình — khoảng 45 giây**

> Theo AP validation, full chọn XGBoost và screening chọn MLP. Test full XGBoost có AP khoảng 0,8788, F1 khoảng 0,7987; screening MLP có AP khoảng 0,3225, F1 khoảng 0,3716. Chênh lệch cho thấy thông tin xét nghiệm quan trọng trong nguồn dữ liệu này. Em không dùng accuracy riêng vì phần lớn nhãn là âm.

**Agent và RAG — khoảng 90 giây**

> Supervisor quyết định hướng hỏi kiến thức hay đánh giá hồ sơ. Intake chuẩn hóa, Risk gọi model và giải thích, Knowledge tìm evidence từ chỉ mục và đồ thị. Advisor soạn nháp, Critic kiểm tra rồi yêu cầu sửa tối đa một lần; vẫn lỗi thì dùng trích xuất bằng chứng. Sáu vai trò dùng chung một backend ngôn ngữ, kết hợp với luật Python; không phải sáu model độc lập được train. Em có trace để chỉ rõ vai trò nào đã thực hiện hành động gì.

**Đánh giá và hạn chế — khoảng 60 giây**

> Em có bốn cấu hình ablation, chạy trên 24 tình huống ở chế độ offline và LLM local. Local model còn yếu: cấu hình đầy đủ fallback ở toàn bộ 24 tình huống, nên citation 100% không phải khả năng sinh đúng 100%. Dữ liệu hiện có một nguồn, chưa có ngoại kiểm trên dataset thứ hai; lịch sử MLP mới lưu validation loss. Hướng bổ sung ưu tiên là log đủ hai loss, đánh giá ngoài nguồn và chấm nội dung bằng người có chuyên môn.

### 9.2. Demo theo câu hỏi, tránh chỉ bấm giao diện

1. Mở một hồ sơ đủ feature; chỉ ra model full, threshold, xác suất và cảnh báo. Đọc đúng nhãn dataset.
2. Bỏ HbA1c/glucose; chỉ ra chuyển screening và yêu cầu bổ sung xét nghiệm. Không nhập thiếu nhiều trường rồi gọi đó là screening hợp lệ.
3. Hỏi kiến thức; mở evidence và URL, giải thích khác biệt giữa tính điểm mô hình với truy xuất tài liệu.
4. Mở trace đã lưu: Supervisor → các bước liên quan → Advisor → Critic → sửa/fallback → Finalize. Chỉ rõ đó là trace artifact hay lần chạy live.
5. Mở `neural.py`: chỉ vào lớp ẩn, loss, optimizer, vòng batch, backward và early stopping.
6. Mở hai JSON lịch sử MLP: giải thích full 24 epoch, screening 14 epoch/best 10. Nói rõ chưa có training loss đã lưu.
7. Mở metrics/registry: chứng minh lựa chọn theo validation, không lấy mô hình có F1 test cao nhất rồi đổi registry.

## 10. Tờ nhớ nhanh trước khi vào vấn đáp

| Thầy hỏi | Câu trả lời cốt lõi |
|---|---|
| Agent làm gì? | Chia nhiệm vụ, dùng state/tool, điều phối và kiểm tra; luật + LLM |
| Sáu agent là sáu model? | Không; sáu vai trò chia sẻ backend, có bảy node tính cả Finalize |
| Batch? | Nhóm mẫu trong một bước tính gradient; bài 512 |
| Epoch? | Một lượt qua tập cập nhật; tối đa 24 |
| Một epoch bao nhiêu bước? | MLP có 59.225 mẫu cập nhật → 116 batch/epoch |
| MLP mấy lớp? | Hai hidden 48/24, ba Linear có tham số |
| Loss? | BCEWithLogitsLoss, nhận logit |
| Optimizer? | Mini-batch AdamW; lr 0,001, decay 0,001 |
| Backprop khác optimizer? | Backprop tính gradient; optimizer cập nhật weight |
| Training/validation loss? | Một cái trên tập học, một cái trên tập giữ lại; hiện chỉ lưu val BCE |
| Early stopping? | Patience 4, min improvement 1e-5, khôi phục best weight |
| Epoch thực chạy? | Full 24/best 24; screening 14/best 10 |
| CNN/RNN/LSTM? | CNN khai thác cục bộ; RNN chuỗi; LSTM thêm cell/gate |
| Sao dùng MLP? | Hồ sơ là vector bảng, không có chuỗi thời gian/ảnh |
| Hai dataset chưa? | Một nguồn chia bốn tập; chưa có hai nguồn độc lập |
| Full/screening là hai dataset? | Hai bộ feature trên cùng mẫu/split |
| Chọn model bằng gì? | AP validation; threshold bằng F1 validation |
| Model được chọn? | Full XGBoost 0,575; screening MLP 0,145 |
| Có cân bằng bằng SMOTE? | Chưa dùng; đánh giá imbalance bằng nhiều metric |
| Calibration luôn tốt? | Không; Brier full XGBoost xấu đi trên test |
| SHAP của MLP? | Không; đang giải thích XGBoost thô đối chiếu, log-odds |
| RAG có train lại LLM? | Không trong bản này; cung cấp evidence khi suy luận |
| GraphRAG luôn tốt hơn? | Chưa có bằng chứng đủ; bộ đánh giá nhỏ và fallback cao |
| Citation đúng 100% là câu đúng 100%? | Không; kiểm ID/cấu trúc chưa kiểm đầy đủ ý nghĩa |
| Test pass là đúng chuyên môn? | Không; đó là kiểm tra hành vi lập trình |

## 11. Mở file nào để chứng minh câu trả lời?

Các đường dẫn bên dưới trỏ đến bản local đang dùng. Nếu code/kết quả thay đổi, phải cập nhật các số liệu trong tài liệu này.

| Nội dung | File |
|---|---|
| Kiến trúc MLP, train loop, AdamW, early stopping | [neural.py](<D:/Code/PTHTTM/Project 01/src/diabetes_lab/learning/neural.py>) |
| Làm sạch, split, preprocessing | [data.py](<D:/Code/PTHTTM/Project 01/src/diabetes_lab/learning/data.py>) |
| Bốn model, calibration, chọn threshold/registry | [train.py](<D:/Code/PTHTTM/Project 01/src/diabetes_lab/learning/train.py>) |
| Bộ feature và seed | [settings.py](<D:/Code/PTHTTM/Project 01/src/diabetes_lab/settings.py>) |
| Dự đoán, SHAP, what-if | [predict.py](<D:/Code/PTHTTM/Project 01/src/diabetes_lab/learning/predict.py>) |
| Vai trò, state, graph, vòng lặp | [workflow.py](<D:/Code/PTHTTM/Project 01/src/diabetes_lab/agents/workflow.py>) |
| Luật kiểm duyệt, extractive fallback | [critic.py](<D:/Code/PTHTTM/Project 01/src/diabetes_lab/agents/critic.py>) |
| Truy xuất lexical/dense và graph | [search.py](<D:/Code/PTHTTM/Project 01/src/diabetes_lab/knowledge/search.py>) |
| Thống kê và số mẫu chia tập | [data_summary.json](<D:/Code/PTHTTM/Project 01/outputs/ml/data_summary.json>) |
| Lịch sử full MLP | [full_mlp_history.json](<D:/Code/PTHTTM/Project 01/outputs/ml/full_mlp_history.json>) |
| Lịch sử screening MLP | [screening_mlp_history.json](<D:/Code/PTHTTM/Project 01/outputs/ml/screening_mlp_history.json>) |
| Số liệu train/evaluation đã lưu | [metrics.json](<D:/Code/PTHTTM/Project 01/outputs/ml/metrics.json>) |
| Model và threshold phục vụ | [registry.json](<D:/Code/PTHTTM/Project 01/outputs/ml/registry.json>) |
| Tổng hợp kết quả và hạn chế | [RESULTS.md](<D:/Code/PTHTTM/Project 01/reports/RESULTS.md>) |
| Nguồn CSV, kho RAG và model | [DATA_SOURCES.md](<D:/Code/PTHTTM/Project 01/reports/DATA_SOURCES.md>) |
| Phân tích đầy đủ trong báo cáo | [Mã nguồn báo cáo](<D:/Code/PTHTTM/Project 01/reports/Project01_CT_03_ThangDT.752.tex>) |

**Cách ôn:** đọc phần 2 để nói được tổng thể, phần 3 để giải thích agent, phần 4–6 để hiểu train/deep learning, phần 7 để trả lời đúng câu hai dataset. Sau đó dùng phần 10 tự hỏi–đáp và mở những file ở phần 11 để chứng minh từng ý.
