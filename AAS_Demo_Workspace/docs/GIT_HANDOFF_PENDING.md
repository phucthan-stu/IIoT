# Cập nhật chờ bàn giao qua Git

Ngày 05/12/2026: người dùng yêu cầu lưu ý cập nhật mã để anh Dương xem tại https://github.com/phucthan-stu/IIoT.git.

- Cấu hình hiện hành: Motor C 3 giây; tuổi mẫu DHT11 6 giây. Đã hoàn nguyên từ 7 về 6 giây theo yêu cầu người dùng; xử lý trễ môi trường để sau. Chưa xác định nguyên nhân motor trễ. DHT vẫn báo stale khi luồng truyền Motor C mất quá 3 giây.
- Ngưỡng DHT dùng chung một hằng số cho tracker và Property StaleAfterSeconds, tránh lệch cấu hình.
- Có kiểm thử mẫu DHT còn fresh ở 5,5 giây, stale tại 6 giây, và phục hồi khi nhận lần đọc mới.
- Khởi động lại continuous_c.py để áp dụng. Dashboard đọc ngưỡng từ AAS sau PATCH thành công; không cần nạp firmware.
- FRESHNESS_3S.md là ghi chú lần sửa trước, khi DHT còn 6 giây. Mô tả metadata cũ về transport 2 giây chưa được di chuyển trên máy chủ; hành vi hiện hành dùng ngưỡng motor 3 giây.
- Các phần cần bàn giao cùng nhau: điều khiển F/R/S qua chương trình COM3, dashboard đọc nền và lịch sử/CSV, ngưỡng mới, kiểm thử và hướng dẫn vận hành.
- Thư mục làm việc hiện chưa phải Git checkout. Chưa commit/push các thay đổi này. Khi đồng bộ phải đối chiếu nhánh và mã hiện có, giữ kiến trúc A/B của Dương; chỉ đưa mã và tài liệu cần thiết, loại log, dữ liệu chạy, môi trường ảo và thông tin bí mật.

CSV môi trường: http://127.0.0.1:8090/history.csv hoặc nút Xuất CSV ở phần lịch sử. Lịch sử nằm trong RAM, cần tải trước khi dừng dashboard.
