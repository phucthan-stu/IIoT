# V1.5 — Điều khiển web và quyền vận hành

> Tài liệu này mô tả HTTP bridge cũ, dùng với dashboard `--transport http` và `continuous_c.py`. Luồng mặc định mới dùng MQTT và `mqtt_gateway_c.py`; xem [hướng dẫn hiện hành](../../docs/HUONG_DAN_CHAY_MO_PHONG_AB.md).

## Kích hoạt

1. Từ thư mục workspace, chạy Python của dự án với `-B dashboard/operator_auth.py`. Nhập mật khẩu mới ít nhất 16 ký tự hai lần; không gửi mật khẩu lên chat hoặc Git. Đây là mật khẩu dashboard, độc lập với MQTT.
2. Trong task 16 đang giữ COM3: gửi S, quan sát motor dừng, rồi Ctrl+C. Chạy lại task 16 với `--control` như cấu hình hiện tại.
3. Khởi động lại task 17 dashboard, tải lại trang, mở tab **Điều khiển C** và đăng nhập.
4. Thử F, quan sát motor và telemetry; thử S, rồi R/S. Đối chiếu lịch sử sự kiện. Việc kiểm thử này do người vận hành thực hiện tại phần cứng.

Người xem được đọc dữ liệu, lịch sử, CSV. Người vận hành được gửi F/R/S và sửa ngưỡng cảnh báo. Đăng xuất không dừng motor. Phiên hết hạn sau một giờ; khởi động lại dashboard thu hồi toàn bộ phiên.

## Luồng triển khai

Browser → dashboard 127.0.0.1:8090 (session + kiểm tra Origin/CSRF) → bridge 127.0.0.1:8091 (token nội bộ) → hàng đợi chương trình C → Serial COM3. Chương trình C tiếp tục sở hữu COM3; dashboard không mở cổng Serial thứ hai. Luồng đọc BaSyx vẫn hoạt động riêng.

Mỗi yêu cầu có ID; bridge giữ kết quả gần nhất trong bộ nhớ để chống xử lý lặp. Lệnh chờ quá một giây bị bỏ. S thay lệnh đang chờ. Mất kết nối hủy lệnh chờ. Không tự gửi lại lệnh khi mất phản hồi. Chống lặp không tồn tại qua lần khởi động lại bridge hoặc khi ID đã bị loại khỏi bộ nhớ.

`sent` chỉ xác nhận ghi một byte Serial, không phải ACK firmware hay phản hồi chuyển động. `uncertain`/`unknown` yêu cầu quan sát phần cứng, không suy ra motor đã dừng. Nút S là lệnh phần mềm, không phải nút dừng khẩn cấp phần cứng.

## Phạm vi bảo mật và bằng chứng

Một tài khoản operator cục bộ; viewer không cần đăng nhập. Mật khẩu được lưu dạng scrypt có salt ngoài mã nguồn tại LOCALAPPDATA/IIoT_AAS_Demo/operator.json. Cookie HttpOnly/SameSite=Strict, phiên lưu trong RAM; giới hạn năm lần đăng nhập thất bại trong 60 giây. Bridge dùng token ngẫu nhiên ngoài mã nguồn. Chỉ bind loopback; chưa TLS, chưa 2FA, chưa quản lý nhiều tài khoản. Người có quyền truy cập tài khoản Windows vẫn có thể đọc token bridge; đây không phải cách ly khỏi người dùng hệ điều hành.

Kiểm thử tự động dùng Serial giả và handler HTTP giả, không gửi lệnh motor thật. Bao phủ mật khẩu, phiên/hết hạn/đăng xuất, giới hạn thử đăng nhập, Origin/CSRF/quyền sửa ngưỡng, token bridge, ID trùng, S thay lệnh và lỗi ghi không retry. Cần nghiệm thu giao diện và điều khiển trên phần cứng sau khi khởi động lại task.
