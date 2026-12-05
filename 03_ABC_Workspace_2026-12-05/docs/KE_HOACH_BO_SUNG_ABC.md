# Bổ sung bài AAS đa giao thức sau khi tham khảo bài giám sát tủ điện

## Bài toán và đóng góp

Thiết bị dùng các giao thức, tên biến và đơn vị khác nhau khiến ứng dụng giám sát phải xử lý riêng từng nguồn. Mô hình thử nghiệm tích hợp A (Modbus TCP mô phỏng), B (OPC UA mô phỏng) và C (ESP32/stepper/DHT11 thật), chuyển dữ liệu vào các hồ sơ AAS xác định rõ thiết bị, thuộc tính và ý nghĩa; dashboard đọc chung qua API BaSyx.

AAS tổ chức thông tin; adapter thực hiện đọc giao thức, chuyển đơn vị và ánh xạ. Mô hình chưa chứng minh tương thích mọi hãng, độ chính xác cảm biến hay độ tin cậy công nghiệp 24/7.

## Kiến trúc hiện tại

```mermaid
flowchart TD
 A["A mô phỏng / Modbus TCP"] --> AB["Adapter Dương"]
 B["B mô phỏng / OPC UA"] --> AB
 C["ESP32 / DHT11 / stepper"] -->|USB Serial| P["Python trên PC"]
 P -->|Publish| M["MQTT broker"]
 M -->|Subscribe| CA["Adapter C trong Python"]
 AB -->|HTTP| BAS["AAS trên BaSyx"]
 CA -->|HTTP| BAS
 BAS -->|GET| D["Dashboard / lịch sử / CSV"]
 K["Bàn phím F/R/S"] --> P
 P -->|Lệnh Serial| C
```

Nhánh lệnh điều khiển hiện không qua MQTT. DHT11 đo không khí, bộ đếm motor là số bước lệnh đã phát, không phải vị trí trục đo được.

## Trạng thái và việc tiếp theo

| Mục | Trạng thái |
|---|---|
| Giãn lịch đọc, bộ đệm chung, biểu đồ/CSV | Đã triển khai dashboard V1.2; chờ thử thật |
| F/R/S cùng telemetry | Người dùng đã thử và cung cấp ảnh ngày 29/11; không suy rộng sang bản mới chưa chạy |
| A/B cùng C | Có ảnh dữ liệu thay đổi ngày 05/12; độ trễ C còn đang đánh giá |
| Ngắt C trong khi A/B tiếp tục và phục hồi | Chưa chốt kiểm thử tích hợp mới |
| Bảng số liệu trước/sau tối ưu | Có số liệu trước, chờ sau |
| Bảo mật MQTT bằng tài khoản và ACL topic | Chưa triển khai trong đợt sửa dashboard; cần kiểm tra cấu hình broker và các client trước khi áp dụng |

## Bảo mật: phạm vi cần kiểm tra trước khi bổ sung

Dashboard chỉ bind loopback và từ chối phương thức ghi; đây là giới hạn truy cập của dashboard, không bảo đảm toàn bộ BaSyx/MQTT được bảo vệ. Không tuyên bố đã có TLS, xác thực hoặc ACL khi chưa kiểm tra cấu hình đang chạy.

Giai đoạn tiếp: đọc cấu hình broker có chọn lọc, kiểm kê client, chuẩn bị tài khoản riêng cho publisher/subscriber và quyền topic tối thiểu. Kiểm thử đúng tài khoản/đúng topic được phép; sai mật khẩu, publish/subscribe ngoài quyền bị từ chối; telemetry hợp lệ vẫn chạy. Không đưa mật khẩu/khóa vào slide hoặc gói bàn giao công khai. TLS/mTLS và 2FA là phạm vi riêng, chưa thực hiện.

Ưu tiên hoàn thành nghiệm thu dashboard trước khi thay cấu hình broker đang chạy để tránh trộn nguyên nhân lỗi. Giữ adapter A/B của Dương và firmware hiện có.
