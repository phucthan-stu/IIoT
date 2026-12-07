# Chạy bằng VS Code

1. Mở `AAS_Demo_Workspace/AAS-Demo.code-workspace`.
2. Dừng A/B/sync/dashboard đã mở thủ công nếu có.
3. Ctrl+Shift+B, chọn **00 - Demo A B C mo phong - MQTT**.
4. Đợi task 15 chuẩn bị BaSyx, MQTT và mô hình A/B/C mô phỏng; sau đó 6 chương trình chạy trong terminal riêng.
5. Mở http://127.0.0.1:8090, kiểm tra adapter có `basyx_verified` cho A/B/C_SIM/DHT_SIM. DHT giả lập cần khoảng 2,5 giây để có mẫu.
6. Đăng nhập và thử F/R/S ở chế độ Mô phỏng; xem bảng dự kiến/phản hồi trên Tổng quan.
7. Task 08 dừng A/B/gateway/adapter/C mô phỏng/dashboard do launcher quản lý. Docker và gateway C thật không bị dừng bởi task này.

Task mặc định không mở COM3. Để dùng C thật, dừng demo mô phỏng rồi chọn riêng **20 - Demo A B C phan cung - MQTT**. Dashboard sẽ ở chế độ Phần cứng. Gửi S và kiểm tra motor dừng trước khi Ctrl+C gateway thật. Không chạy `continuous_c.py` cũ cùng gateway C mới.

Task 09–14 thuộc C mô phỏng cũ, chưa cấu hình lại broker trong đợt hợp nhất này.

Xem [README](../README.md) và [hướng dẫn Git Bash](../../docs/HUONG_DAN_CHAY_MO_PHONG_AB.md).
