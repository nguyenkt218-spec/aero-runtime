# AERO — Tối ưu phần cứng và tài nguyên

AERO là ứng dụng desktop Windows theo dõi CPU, RAM và ổ đĩa theo thời gian thực. Ứng dụng có biểu đồ lịch sử, ghi CSV, cảnh báo theo ngưỡng, gợi ý xử lý và hiển thị các tiến trình đang dùng RAM nhiều nhất.

## Tải bản Windows

Sau khi repository được đưa lên GitHub, mở tab **Actions**, chọn workflow **Build AERO for Windows**, rồi tải artifact `AERO-Windows-x64` ở lần chạy thành công gần nhất. Giải nén ZIP và chạy `AERO.exe`.

Bạn cũng có thể tạo bản chạy trên máy Windows bằng PowerShell:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\build.ps1
```

Bản build nằm trong `outputs\AERO-Windows-x64.zip`. Script tạo môi trường build riêng `.venv-build` và dùng PyInstaller để đóng gói.

## Chạy từ mã nguồn

Cần Python 3.10 trở lên và Tkinter (thường có trong bộ cài Python chính thức).

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

## Tính năng

- Cập nhật CPU, RAM và dung lượng ổ đĩa mỗi giây.
- Biểu đồ lịch sử gần đây cho CPU và RAM.
- Cảnh báo khi CPU hoặc RAM từ 85%, ổ đĩa từ 90%.
- Gợi ý xem tiến trình dùng RAM nhiều nhất; AERO không tự đóng ứng dụng hoặc xóa tệp.
- Kiểm tra trạng thái Memory Compression của Windows và yêu cầu bật tính năng qua xác nhận/UAC.
- Ghi mẫu đo mỗi giây vào `logs/aero_YYYYMMDD_HHMMSS.csv`.

Windows tự quyết định mức nén bộ nhớ. AERO không đặt phần trăm nén thủ công. Bật Memory Compression cần quyền quản trị và thay đổi thiết lập toàn hệ thống.

## Cấu trúc

- `main.py` — điểm chạy ứng dụng.
- `src/aero/app.py` — giao diện và logic đo tài nguyên.
- `requirements.txt` — thư viện cần thiết để chạy từ mã nguồn.
- `requirements-build.txt` và `build.ps1` — công cụ và script tạo bản Windows.
- `.github/workflows/build.yml` — tự build artifact Windows trên GitHub Actions.
- `docs/PROJECT_BRIEF.md` — đề cương dự án.

## Ghi chú

CSV được lưu trong thư mục `logs`. Các số liệu là ảnh chụp tải tại thời điểm đo, không phải chẩn đoán sức khỏe phần cứng. Hãy so sánh trong điều kiện chạy tương tự.
