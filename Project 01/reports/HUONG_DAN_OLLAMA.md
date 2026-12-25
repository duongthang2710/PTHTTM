# Cấu hình Ollama cho Project 01

## Vì sao chọn Ollama nhưng chưa chạy được?

Máy này đã được cài **Ollama 0.40.15** ngày 06/11/2026. Dịch vụ local ở `http://127.0.0.1:11434`; `.env` chọn backend Ollama và model **qwen2.5:3b**. Bản 7B được giữ lại để dùng khi cần: lượt thử đầu tiên mất khoảng 100 giây cho 15 output token, chạy chia CPU/GPU trên RTX 3050 4 GB. Các bước dưới đây dùng khi kiểm tra lại hoặc cài trên máy khác.

Model Hugging Face đã tải trong project dùng cho chế độ **LLM local · Qwen**. Ollama là dịch vụ khác, dùng kho model riêng; việc chọn Ollama không tự cài hay tải model.

## 1. Cài và mở Ollama

Cài bản Windows từ [Ollama](https://ollama.com/download/windows), sau đó mở ứng dụng Ollama từ Start. Mở PowerShell mới để nhận PATH vừa cài. Theo [tài liệu Windows chính thức](https://docs.ollama.com/windows), dịch vụ mặc định phục vụ API tại cổng 11434.

```powershell
ollama --version
ollama list
```

Nếu chưa có dịch vụ chạy, mở một PowerShell riêng và chạy:

```powershell
ollama serve
```

Giữ cửa sổ đó hoạt động. Nếu báo cổng đã được sử dụng, Ollama có thể đang chạy nền; kiểm tra bằng lệnh liệt kê model trước, không mở thêm nhiều server.

## 2. Tải model khớp cấu hình

```powershell
ollama pull qwen2.5:3b
ollama list
```

Bản [qwen2.5:3b](https://ollama.com/library/qwen2.5:3b) có dung lượng tải khoảng 1,9 GB. Bản [qwen2.5:7b](https://ollama.com/library/qwen2.5:7b) khoảng 4,7 GB cũng đã được tải. Dung lượng tệp không phải toàn bộ bộ nhớ cần khi chạy. Có thể đổi `OLLAMA_MODEL` để chuyển giữa hai bản rồi khởi động lại web.

Nếu bạn đã có model khác, có thể dùng tên chính xác từ `ollama list` làm `OLLAMA_MODEL` thay vì tải lại. Chất lượng, tốc độ và khả năng tuân thủ của model khác cần được kiểm tra riêng; số liệu cũ trong báo cáo không phải số liệu Ollama mới.

## 3. Kiểm tra `.env` trong thư mục gốc Project 01

```dotenv
LLM_BACKEND=ollama
HF_LLM_MODEL=Qwen/Qwen2.5-0.5B-Instruct
OLLAMA_HOST=http://127.0.0.1:11434
OLLAMA_MODEL=qwen2.5:3b
OLLAMA_TIMEOUT=300
EMBED_MODEL=sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
CPU_THREADS=4
```

`LLM_BACKEND=ollama` đặt mặc định cho giao diện và các lệnh có đọc cấu hình backend, như `demo`. Khi chọn một chế độ khác trên giao diện hoặc dùng `--backend`, lựa chọn đó có hiệu lực. Có thể đổi về `transformers` để dùng Qwen Hugging Face đã tải sẵn. Lệnh `evaluate` vẫn có quy tắc chọn backend riêng: truyền rõ `--backend ollama` khi cần đánh giá Ollama.

`OLLAMA_HOST` là địa chỉ dịch vụ; `OLLAMA_MODEL` phải khớp tên đã cài; `OLLAMA_TIMEOUT` là số giây đợi phản hồi mỗi lần gọi, không phải tổng thời gian tối đa cả workflow. Không cần API key cho Ollama local. Biến môi trường đã đặt trong PowerShell/Windows có thể được ưu tiên hơn `.env`; nếu sửa file mà không thấy đổi, kiểm tra các biến đó. Dừng và chạy lại Python sau mỗi lần đổi cấu hình.

## 4. Kiểm tra rồi chạy project

```powershell
cd 'D:\Code\PTHTTM\Project 01'
.\.venv\Scripts\python.exe run.py doctor --backend ollama
```

Kết quả cần có:

```json
"ollama": {
  "ready": true,
  "host": "http://127.0.0.1:11434",
  "model": "qwen2.5:3b"
}
```

`ready=true` xác nhận dịch vụ truy cập được và model xuất hiện trong danh sách; chưa xác nhận model đủ RAM hay đã sinh câu trả lời thành công. Có thể thử sinh trực tiếp:

```powershell
ollama run qwen2.5:3b "Trả lời ngắn bằng tiếng Việt: xin chào."
```

Sau đó khởi động project:

```powershell
.\.venv\Scripts\python.exe run.py serve
```

Mở <http://127.0.0.1:8051>, chọn **Ollama · theo cấu hình** và gửi câu hỏi. Ollama phải tiếp tục chạy nền. Không cần train lại model phân loại hoặc xây lại graph chỉ để đổi backend ngôn ngữ.

## 5. Bảng xử lý lỗi

| Biểu hiện | Cách xử lý |
|---|---|
| Không nhận lệnh `ollama` | Cài Ollama, mở PowerShell mới; nếu cài riêng thì dùng đường dẫn thực thi đúng |
| Không kết nối được cổng 11434 | Mở Ollama hoặc chạy `ollama serve`; kiểm tra host |
| Dịch vụ chạy nhưng thiếu model | `ollama pull` đúng tên, hoặc sửa `OLLAMA_MODEL` theo `ollama list` |
| HTTP 404 model not found | Kiểm tra cả địa chỉ dịch vụ và tên/tag model |
| Timeout hoặc lỗi thiếu bộ nhớ | Xem thông báo Ollama, kiểm tra khả năng chạy model trực tiếp; tăng timeout chỉ giúp khi máy chậm, không khắc phục thiếu RAM |
| Đã sửa `.env` nhưng vẫn dùng cấu hình cũ | Khởi động lại Python; kiểm tra biến môi trường được đặt từ trước |
| Chạy được nhưng thường fallback | Xem raw draft, critique và trace; kết nối thành công không bảo đảm model tuân thủ đủ JSON/trích dẫn |

## Các sửa lỗi đã thực hiện trong code

- Kiểm tra dịch vụ và model trước khi bắt đầu workflow Ollama trên web; hiển thị hướng xử lý thay vì âm thầm chạy nhiều bước dự phòng do không kết nối được.
- Thêm `doctor --backend ollama` để kiểm tra riêng backend.
- Chuẩn hóa host khi thiếu `http://` hoặc vô tình thêm `/api/`.
- Cache Ollama phân biệt host và model, tránh dùng lại câu trả lời của model cũ khi đổi model.
- Thêm timeout cấu hình được và giữ thông báo HTTP từ Ollama để dễ tìm nguyên nhân.

API đã đối chiếu: [liệt kê model `/api/tags`](https://docs.ollama.com/api/tags), [chat `/api/chat`](https://docs.ollama.com/api/chat).

## Lượt kiểm tra sau cài đặt ngày 06/11/2026

Đã gửi hồ sơ `examples/full.json` qua API web với câu hỏi “Đánh giá và giải thích HbA1c”. Ứng dụng dùng Ollama/Qwen 3B, hoàn tất qua Supervisor, Intake, Risk, Knowledge, Advisor, Critic và Finalize. Thời gian khoảng 55,8 giây, gồm nạp dữ liệu và toàn bộ workflow; phần gọi LLM ghi nhận 6 call, 1.192 input token, 468 output token, không cache hit và không lỗi backend. `ollama ps` xác nhận model 3B chạy 100% GPU ở context 4.096 token. Đây là một lượt smoke test, không phải kết quả đánh giá toàn bộ bộ câu hỏi.

Critic vẫn yêu cầu sửa nháp rồi dùng extractive fallback ở lượt thử này. Vì vậy chạy thành công không có nghĩa model đã đạt chất lượng nội dung hoàn hảo. Các bảng benchmark trong báo cáo ngày 05/11 vẫn là kết quả Transformers/Qwen 0.5B trước đó; chưa thay bằng điểm benchmark Ollama mới.

Chi tiết được lưu tại `outputs/runtime/ollama_run_verification.json` và `outputs/runtime/ollama_full_response.json`. Lượt thử 7B riêng nằm tại `outputs/runtime/ollama_setup_verification.json`. Sau cài đặt, toàn bộ 83 kiểm thử đã đạt và giao diện Chrome đã được kiểm tra chọn mặc định Ollama, không có lỗi JavaScript.
