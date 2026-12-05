# Cập nhật ngưỡng Motor C: 3 giây

Theo yêu cầu người dùng ngày 05/12/2026, STALE_SECONDS của phần cứng Motor C đổi từ 2 lên 3 giây. Tracker và Property StaleAfterSeconds cùng dùng hằng số này; dashboard đọc Property và tự áp dụng sau khi continuous_c khởi động lại, nhận mẫu và PATCH thành công. DHT giữ ngưỡng mẫu cảm biến 6 giây và phụ thuộc luồng motor với ngưỡng mới 3 giây.

Đây là thay đổi tiêu chí tuổi dữ liệu chấp nhận được, không phải kết quả giảm độ trễ. Những kết quả/ngưỡng 2 giây trong báo cáo cũ là cấu hình trước thay đổi. Mô tả metadata DHT trên BaSyx cũ có câu về transport 2 seconds; chưa sửa metadata máy chủ để giữ kiểm tra mô hình hiện có. Ngưỡng vận hành lấy từ Property motor và tracker mới. Bộ lọc mẫu MQTT đến trễ vẫn giữ giới hạn riêng 2 giây; không phải ngưỡng stale.

Áp dụng: gửi S + Enter ở terminal C, Ctrl+C, chạy lại continuous_c.py --port COM3 --control. Không cần khởi động lại dashboard hay nạp firmware. Kiểm tra ô Motor C hiển thị Ngưỡng: 3.0 s.

Xuất CSV: kéo xuống Lịch sử môi trường tại C và bấm Xuất CSV, hoặc mở http://127.0.0.1:8090/history.csv. File motor_c_history.csv được trình duyệt tải xuống. Chứa lịch sử DHT (nhiệt độ, độ ẩm), thời điểm quan sát/nhận, phiên, sequence, quality; chưa gồm A/B. Mẫu lỗi/cũ có ô giá trị trống. Tối đa 1.200 bản ghi trong RAM, phải xuất trước khi dừng server dashboard.
