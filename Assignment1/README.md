# Assignment 01 – Hai hệ thống học máy

Dự án gồm hai hệ thống hoàn chỉnh:

- `Diagnosis`: phân loại nguy cơ tiểu đường từ 8 đặc trưng bệnh nhân.
- `House_Price_Prediction`: hồi quy giá nhà Việt Nam từ 10 đặc trưng số/phân loại.

Mỗi hệ thống có 3 biểu đồ phân phối, baseline, 5 mô hình, 5 độ đo, thí nghiệm siêu tham số, thí nghiệm biểu diễn, mô hình tốt nhất, ứng dụng web FastAPI và ứng dụng mobile Flet.

## Môi trường

```powershell
cd "D:\Tài liệu\Kì 1 N4\PTHTTM\Demo1"
& "House_Price_Prediction\venv\Scripts\Activate.ps1"
```

Nếu tạo môi trường mới, cài `Diagnosis/requirements.txt` hoặc `House_Price_Prediction/requirements.txt`.

## Tái huấn luyện

```powershell
python Diagnosis\train_model.py
python House_Price_Prediction\train_model.py
```

Hai lệnh tạo lại biểu đồ, CSV kết quả thí nghiệm, `training_summary.json` và `best_model.pkl` với `random_state=42`.

## Chạy web

Mở hai terminal:

```powershell
python Diagnosis\web_app.py
# http://127.0.0.1:8001
```

```powershell
python House_Price_Prediction\web_app.py
# http://127.0.0.1:8002
```

Thiết bị mobile cùng mạng LAN có thể truy cập `http://<IP-máy-tính>:8001` và `:8002` vì server lắng nghe `0.0.0.0`.

## Chạy ứng dụng mobile/desktop Flet

```powershell
python Diagnosis\main.py
python House_Price_Prediction\main.py
```

Đóng gói Android (cần Android SDK/Flutter theo hướng dẫn Flet):

```powershell
flet build apk Diagnosis
flet build apk House_Price_Prediction
```

## Notebook và báo cáo

- `Diagnosis/Diagnosis_System_Complete.ipynb`
- `House_Price_Prediction/House_Price_Prediction_Complete.ipynb`
- Báo cáo Word và PDF nằm trong `docs_assignment_01_2`.

Trước khi nộp, điền họ tên, lớp, mã sinh viên và đổi tên theo mẫu `A01_04_tenho.123.PDF`. Đồng thời xác nhận URL nguồn gốc chính xác của hai CSV; bản sao trong dự án là nguồn dữ liệu dùng để tái lập kết quả.

## Lưu ý

Hệ chẩn đoán chỉ phục vụ học tập, không thay thế kết luận hoặc tư vấn của bác sĩ. Kết quả giá nhà là ước lượng thống kê và không phải chứng thư thẩm định giá.
