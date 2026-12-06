# Motor C V1.3 – điều khiển qua terminal Python

Đã sửa trực tiếp continuous_c.py trong workspace. Không cần nạp lại firmware MotorC_DHT11Telemetry nếu board đang dùng đúng bản này.

1. Ctrl+C ở terminal continuous_c cũ. Đóng Arduino Serial Monitor.
2. Chạy trong PowerShell:

```powershell
cd C:\Users\Admin\Documents\ChatGPT\IoT\AAS_Demo_Workspace\motor_c
& 'C:\Users\Admin\IIoT_AAS_Demo\.venv312\Scripts\python.exe' -B continuous_c.py --port COM3 --control
```

3. Đợi dữ liệu fresh, nhập F rồi Enter ngay trong terminal này. Nhập R rồi Enter để đổi chiều; S rồi Enter để dừng và nhả cuộn dây. Chấp nhận cả chữ hoa/thường.
4. Xem dashboard và quan sát motor. Mỗi F/R phát 512 bước, khoảng 2 giây hoặc lâu hơn tùy vòng lặp firmware, rồi tự dừng. Muốn đổi chiều giữa chừng phải nhập R trước khi kết thúc.
5. Gửi S trước khi Ctrl+C. Ctrl+C chỉ dừng telemetry, không tự gửi lệnh dừng motor.

Python gửi một byte f/r/s trực tiếp qua Serial; telemetry vẫn đi Serial → MQTT → AAS → dashboard. Đây chưa phải điều khiển qua MQTT hay dashboard. Thông báo Sent chỉ xác nhận ghi byte, không xác nhận chuyển động cơ khí. Dashboard có thể bỏ lỡ trạng thái quay ngắn giữa hai lần làm mới.

Không có --control: giữ chế độ chỉ đọc cũ. Không tự quay khi khởi động/kết nối lại. Lệnh chờ hết hạn sau 1 giây; mất kết nối xóa lệnh chờ, không phát lại lệnh lỗi. S thay lệnh đang chờ. Serial đọc có timeout 0,25 giây nên đây không phải dừng khẩn cấp thời gian thực.

Kiểm thử offline: 27 test đạt (test_continuous_c và test_environment), gồm gửi đúng byte, ưu tiên S, từ chối lệnh sai/mất kết nối, không phát lại lệnh lỗi/hết hạn và tiếp tục publish telemetry khi điều khiển. Chưa kiểm thử lệnh trên phần cứng thật trong phiên sửa này.

ZIP bản vá gồm chương trình, test và hướng dẫn; các dependency còn lại dùng workspace hiện có.
