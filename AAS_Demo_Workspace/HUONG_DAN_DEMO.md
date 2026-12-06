# Hướng dẫn demo

Xem [README hiện hành](README.md) và [lệnh Git Bash](../docs/HUONG_DAN_CHAY_MO_PHONG_AB.md).

Mở `AAS-Demo.code-workspace`, chọn task mặc định **00 - Bat dau mo phong A B - MQTT**, rồi mở http://127.0.0.1:8090. Dừng các tiến trình cũ, đặc biệt `aas_sync.py` và dashboard, trước khi chọn task tổng. Luồng mới dùng gateway A/B → MQTT → adapter → HTTP BaSyx; dashboard nhận snapshot đã đối soát qua MQTT.

Task 08 dừng các tiến trình do launcher quản lý. Docker được giữ chạy; dùng Compose stop để dừng và giữ volume. Task 16 là phần cứng C chọn riêng, cần chuẩn bị hạ tầng và board trước.

Tài liệu cũ được giữ tại `docs/archive/HUONG_DAN_DEMO.md.historical.txt`.
