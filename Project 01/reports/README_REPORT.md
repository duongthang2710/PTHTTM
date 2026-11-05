# Báo cáo Project 01

Tệp chính: `Project01_CT_03_ThangDT.752.tex`. Bản PDF cùng tên nằm ngay trong thư mục này.

- `sections/`: nội dung theo chương và phụ lục.
- `latex-assets/tables/`: bảng tạo từ artifact thực nghiệm.
- `latex-assets/code/`: các trích đoạn mã nguồn được lấy từ project.
- `figures/`: đồ thị và ảnh giao diện của lần chạy.
- `latex-assets/ptit.jpg`: logo theo bìa Assignment 5.

Biên dịch trong PowerShell tại thư mục `reports`:

```powershell
.\compile_report.ps1
```

Hoặc chạy XeLaTeX ba lượt với tệp chính. Không cần bật shell-escape. Khi sao chép báo cáo sang nơi khác, giữ cả `sections`, `latex-assets` và `figures`, không chỉ chép riêng tệp `.tex`.

Nếu kết quả chạy hoặc code thay đổi, từ thư mục gốc Project 01 chạy:

```powershell
.\.venv\Scripts\python.exe tools/build_latex_assets.py
```

Sau đó đọc và cập nhật phần phân tích trong các chương cho phù hợp rồi biên dịch lại; tạo lại bảng không tự viết lại các nhận xét. Báo cáo hiện ghi nhận kết quả ngày 05/11/2026, gồm cả hạn chế fallback và ảnh kiểm tra giao diện offline.
