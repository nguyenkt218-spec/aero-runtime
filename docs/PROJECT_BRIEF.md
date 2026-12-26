# Đề cương dự án AERO

## Tên
AERO — Hardware and Resource Optimization

## Bài toán
Việc tối ưu máy tính thường bắt đầu từ cảm nhận thay vì số liệu có thể so sánh. AERO sẽ tạo một quy trình đo và phân tích để xác định tài nguyên nào đang giới hạn tác vụ, sau đó đánh giá thay đổi bằng benchmark có thể lặp lại.

## Người dùng dự kiến
Người dùng cá nhân hoặc nhóm kỹ thuật muốn hiểu hiệu năng phần cứng và mức tiêu thụ tài nguyên của các tác vụ trên máy.

## Phạm vi khởi đầu
- Nhận diện cấu hình hệ thống ở mức cần thiết cho benchmark.
- Thu thập chỉ số CPU, RAM, lưu trữ và thời gian tác vụ.
- Xuất kết quả có cấu trúc để lưu trữ và so sánh.
- Đưa ra hướng dẫn đọc kết quả và ghi nhận thử nghiệm.

## Ngoài phạm vi khởi đầu
- Tự ép xung, chỉnh BIOS hoặc thay đổi thiết lập hệ thống.
- Tự động dừng tiến trình hay xóa dữ liệu.
- Khẳng định mức tăng hiệu năng khi chưa có benchmark thực tế.

## Tiêu chí hoàn thành mốc đầu
- Có thể chạy cùng một phép đo nhiều lần và lưu đầu ra.
- Mỗi kết quả có thông tin thiết bị, cấu hình phép đo và phiên bản công cụ.
- Có hướng dẫn tái lập benchmark và giải thích giới hạn số liệu.

## Quyết định cần chốt trước khi triển khai công cụ
1. Nền tảng ưu tiên: Windows, Linux hay đa nền tảng.
2. Nhóm tác vụ: ứng dụng thường ngày, game, AI/ML, máy chủ hay tác vụ khác.
3. Ngôn ngữ và định dạng đầu ra mong muốn.
