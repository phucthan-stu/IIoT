# Chạy bằng VS Code

1. Mở `AAS_Demo_Workspace/AAS-Demo.code-workspace`.
2. Dừng A/B/sync/dashboard đã mở thủ công nếu có.
3. Ctrl+Shift+B, chọn **00 - Bat dau mo phong A B - MQTT**.
4. Đợi task 15 chuẩn bị BaSyx, MQTT và mô hình A/B; sau đó 5 chương trình chạy trong terminal riêng.
5. Mở http://127.0.0.1:8090, kiểm tra adapter có `basyx_verified` cho A và B.
6. Task 08 dừng A/B/gateway/adapter/dashboard do launcher quản lý. Docker và C phần cứng không bị dừng bởi task này.

Task mặc định có MQTT nhưng không mở COM3. Khi dùng C, chuẩn bị mô hình bằng task 18, sau đó chạy task 16 với board đã sẵn sàng. Gửi S trên dashboard và kiểm tra motor dừng trước khi Ctrl+C ở C. Không chạy `continuous_c.py` cũ cùng gateway C mới.

Task 09–14 thuộc C mô phỏng cũ, chưa cấu hình lại broker trong đợt hợp nhất này.

Xem [README](../README.md) và [hướng dẫn Git Bash](../../docs/HUONG_DAN_CHAY_MO_PHONG_AB.md).
