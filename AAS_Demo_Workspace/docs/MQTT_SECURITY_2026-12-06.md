# MQTT: xác thực và phân quyền topic

## Kết quả trên broker thật

Ngày 06/12/2026, người dùng chạy script trên máy demo và cung cấp output. Hai JSON bằng chứng được giữ nguyên trong evidence/mqtt-security của bản Git.

| Phép thử | Kết quả |
|---|---|
| Không đăng nhập | PASS: CONNACK 135 |
| Sai mật khẩu | PASS: CONNACK 135 |
| Đúng tài khoản | PASS: CONNACK 0 |
| Gửi/nhận đúng topic | PASS: PUBACK 0, nhận đúng payload riêng |
| Gửi ngoài quyền | PASS: PUBACK 135 |
| Nhận ngoài quyền | PASS trong cửa sổ kiểm tra 5 giây: 3 bản tin được tài khoản đối chứng nhận, C không nhận; 2 kiểm tra truyền hợp lệ trước/sau thành công |

Lượt đầu SUBACK=[1] chưa đủ kết luận về quyền đọc, nên JSON đầu vẫn ghi INCONCLUSIVE. Lượt đối chứng sau kiểm tra việc chuyển bản tin, bổ sung bằng chứng còn thiếu. Đây là kết quả phạm vi demo, không phải chứng nhận an toàn tổng thể.

## Cấu hình vận hành

- Broker: allow_anonymous false; password_file và acl_file trong /mosquitto/data/motorc-security.
- motorc_live được readwrite university/aas-demo/motor-c-stepper/v1/live/+.
- Một client Python vừa publish vừa subscribe; chưa tách danh tính publisher/subscriber.
- Mật khẩu phía Windows nằm ở LOCALAPPDATA/IIoT_AAS_Demo/mqtt.json, dạng văn bản thuần trong hồ sơ người dùng. Không commit file này hoặc bản hash mật khẩu broker. Không tuyên bố đã mã hóa bí mật lưu trên đĩa.
- Người dùng đã khôi phục ACL vận hành, xóa security_probe và gửi HUP sau kiểm thử. Output thao tác được xác nhận; chưa có phép thử đăng nhập lại security_probe sau thu hồi.
- Chưa triển khai TLS/mTLS; bảo mật MQTT không bao phủ API BaSyx hoặc xác nhận chuyển động cơ khí.

## Dùng trên máy khác

Cấu hình này dành cho broker Mosquitto hiện có, có bind mount mosquitto.local.conf và volume dữ liệu ghi được. Script enable_mqtt_security.ps1 kiểm tra mount, sao lưu cấu hình, bật cấu hình đề xuất và phục hồi cấu hình cũ nếu khởi động broker lỗi. Không tự cài broker hay bootstrap AAS.

1. Chạy motor_c/mqtt_credentials.py để lưu mật khẩu riêng cho motorc_live (ít nhất 16 ký tự).
2. Trong broker, tạo thư mục /mosquitto/data/motorc-security và tạo password file bằng mosquitto_passwd. Chỉ dùng -c khi file chưa tồn tại; dùng cùng mật khẩu như bước 1. Không đưa mật khẩu vào đối số dòng lệnh.
3. Gửi S rồi dừng chương trình C trước khi chạy enable_mqtt_security.ps1. Khởi động lại task 16, kiểm tra fresh.
4. Chạy test_mqtt_security_live.py. Timeout là thiếu bằng chứng, không phải bằng chứng chặn truy cập.
5. Để chạy test_mqtt_read_acl_live.py: thêm security_probe bằng mosquitto_passwd không có -c, tạm nạp motorc.read-test.acl, đảm bảo file thuộc mosquitto và mode 600, gửi HUP. Script hỏi mật khẩu riêng của security_probe và không lưu nó.
6. Sau thử, khôi phục motorc.proposed.acl, xóa security_probe bằng mosquitto_passwd -D, đặt lại owner/mode và gửi HUP.

Task C tự đọc thông tin đăng nhập khi khởi động. Nếu không có file, mã vẫn hỗ trợ chế độ ẩn danh cũ; broker đã bảo vệ sẽ từ chối kết nối đó. Không chạy lại các task C mô phỏng cũ với giả định chúng đã được cấp quyền.

## Câu dùng cho slide

Đã kiểm thử xác thực MQTT và phân quyền đọc/ghi theo topic: từ chối truy cập ẩn danh, sai mật khẩu và truy cập ngoài quyền. Chưa triển khai TLS.

Motor C giữ ngưỡng 3 giây; DHT 6 giây. Độ trễ môi trường tiếp tục để xử lý sau. A/B giữ kiến trúc của Dương.
