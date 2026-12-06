# Chạy bằng VS Code

1. Mở `AAS_Demo_Workspace/AAS-Demo.code-workspace`.
2. Dừng A/B/sync/dashboard đã mở thủ công nếu có.
3. Ctrl+Shift+B, chọn **00 - Bat dau mo phong A B**.
4. Đợi task 15 chuẩn bị BaSyx và mô hình A/B; sau đó các chương trình chạy trong terminal riêng.
5. Mở http://127.0.0.1:8090, kiểm tra sync có `verified` cho A và B.
6. Task 08 dừng A/B/sync/dashboard do launcher quản lý. Docker và C phần cứng không bị dừng bởi task này.

Task mặc định không mở COM3 hoặc MQTT. Task 16 C phần cứng cần chuẩn bị riêng broker, credentials, mô hình C và board. Gửi S và kiểm tra motor dừng trước khi Ctrl+C ở C.

Task 09–14 thuộc C mô phỏng cũ, chưa cấu hình lại broker trong đợt hợp nhất này.

Xem [README](../README.md) và [hướng dẫn Git Bash](../../docs/HUONG_DAN_CHAY_MO_PHONG_AB.md).
