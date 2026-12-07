# Hướng dẫn demo

Xem [README hiện hành](README.md) và [lệnh Git Bash](../docs/HUONG_DAN_CHAY_MO_PHONG_AB.md).

Mở `AAS-Demo.code-workspace`, chọn task mặc định **00 - Demo A B C mo phong - MQTT**, rồi mở http://127.0.0.1:8090. Dừng các tiến trình cũ trước khi chọn task tổng. A/B/C mô phỏng đi qua MQTT → adapter → HTTP BaSyx; dashboard nhận snapshot đã đối soát, có bảng mô hình dự kiến/phản hồi C. Task mặc định không truy cập board.

Muốn dùng C thật, dừng demo mô phỏng và chọn riêng **20 - Demo A B C phan cung - MQTT**. Topic, AAS, lịch sử và đích điều khiển C được tách khỏi mô phỏng.

Task 08 dừng các tiến trình do launcher quản lý. Docker được giữ chạy; dùng Compose stop để dừng và giữ volume. Task 16 là phần cứng C chọn riêng, cần chuẩn bị hạ tầng và board trước.

Tài liệu cũ được giữ tại `docs/archive/HUONG_DAN_DEMO.md.historical.txt`.
