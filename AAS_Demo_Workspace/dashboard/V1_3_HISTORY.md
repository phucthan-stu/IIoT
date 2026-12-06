# Dashboard V1.3 — lịch sử bền vững và sự kiện

- SQLite tại dashboard/data/history.sqlite3 tự tạo khi server chạy; dữ liệu còn sau khi khởi động lại. Không đưa thư mục data lên Git.
- Lưu tối đa 100.000 quan sát DHT và 10.000 sự kiện. Bản cũ chỉ giữ trong RAM nên không thể phục hồi dữ liệu RAM sau khi đã tắt; tải CSV cũ trước lần nâng cấp này nếu cần.
- Bộ lọc 1/6/24 giờ, 7 ngày hoặc toàn bộ phần còn lưu. Biểu đồ/API lịch sử lấy tối đa 1.200 dòng mới nhất trong khoảng chọn. CSV xuất tối đa 100.000 dòng còn lưu theo cùng bộ lọc.
- Nhật ký ghi khi trạng thái A/B/C/DHT đổi; mỗi lần mở server bắt đầu một đợt quan sát mới. Giao diện hiển thị 50 sự kiện mới nhất; API trả tối đa 200 sự kiện trong khoảng chọn.
- A/B chỉ ghi khả năng đọc API, không được suy ra độ mới của nguồn. Mất API hoặc stale của C/DHT không được ghi thành phép đo mới hợp lệ. Không đổi timestamp của mẫu cũ.
- Lịch sử là những gì dashboard quan sát khi đang chạy, không thu thập được trong thời gian server tắt. Dữ liệu C chi tiết và biểu đồ A/B chưa được lưu trong đợt này.
- Áp dụng: tải CSV RAM cũ nếu cần, Ctrl+C riêng task 17 rồi chạy lại task 17, Ctrl+F5 trên trình duyệt. Không cần dừng C, A/B hoặc MQTT.
- Ngưỡng motor 3 giây và DHT 6 giây, lịch đọc BaSyx và luồng điều khiển F/R/S giữ nguyên. Độ trễ môi trường chưa được xử lý trong bản này.
