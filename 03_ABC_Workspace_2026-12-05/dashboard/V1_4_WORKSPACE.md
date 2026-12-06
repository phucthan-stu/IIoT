# Dashboard V1.4 — không gian giám sát

## Đã bổ sung trong mã

- Các mục Tổng quan, Thiết bị & báo cáo, Cảnh báo, Lịch sử DHT, Nhật ký.
- Lưu quan sát A/B/C/DHT vào SQLite hiện có. Không thay thế hoặc xóa lịch sử V1.3 khi nâng cấp.
- Chọn thiết bị, khoảng thời gian và thông số; biểu đồ, min/mean/max trên tối đa 1.200 quan sát đang hiển thị. Trung bình theo số quan sát, không phải trung bình theo thời gian.
- CSV riêng từng thiết bị, tối đa 200.000 dòng; kèm quality, observed_at, read_at. Có thể chứa giá trị cũ, phải đọc quality.
- Giữ tổng cộng tối đa 200.000 quan sát thiết bị, 100.000 dòng lịch sử DHT, 10.000 sự kiện trạng thái và 10.000 sự kiện cảnh báo. Thời gian lưu thực tế tùy tần suất; không cam kết đủ 7 ngày.
- Đặt ngưỡng cao nhiệt độ/độ ẩm DHT bằng form. Mặc định tắt. Ngưỡng và lịch sử được lưu qua lần khởi động.
- Vượt ngưỡng khi giá trị lớn hơn ngưỡng; bằng ngưỡng là trong ngưỡng. Chỉ mẫu fresh được đánh giá. Stale/error/unavailable chuyển sang unknown, không báo normal giả.
- A/B chưa có freshness, vì vậy chỉ có lịch sử đọc API và thống kê dữ liệu hồ sơ; chưa cảnh báo ngưỡng A/B.

## Quyền ghi và giới hạn

Dashboard vẫn không gửi lệnh motor hoặc ghi AAS. Endpoint POST /api/thresholds chỉ ghi cấu hình giám sát local; yêu cầu Host loopback, Origin cùng nguồn, JSON và token phiên. Đây là chống yêu cầu ghi từ trang khác, không phải đăng nhập/phân quyền người dùng. Không mở server ra mạng ngoài.

Ngưỡng này do người vận hành đặt cho mục đích minh họa; không phải ngưỡng bảo vệ cuộn dây motor. Không còi, email hay tự dừng motor. Chưa có hysteresis nên giá trị dao động sát ngưỡng có thể tạo nhiều sự kiện.

## Áp dụng và xác nhận

Ctrl+C riêng task 17, chạy lại task 17, Ctrl+F5. Giữ task C, A/B và MQTT chạy. Kiểm tra các mục mới. Ở cảnh báo, chọn ngưỡng dưới nhiệt độ hiện tại để thử high, tăng lên trên để thử normal; sau thử trả về ngưỡng mong muốn hoặc để trống. Đợi mẫu fresh trước khi kết luận. Khởi động lại task 17 để kiểm tra ngưỡng và lịch sử còn giữ.

Không gửi lệnh motor trong phép thử giao diện. Độ trễ môi trường và ngưỡng freshness motor 3 giây/DHT 6 giây giữ nguyên.
