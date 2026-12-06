# Bước 1 — MQTT local đã đạt, ngày 20/11/2026

> Bước 2 đã được bổ sung sau khi người dùng chạy task 09 thành công. Xem [simulator và freshness](BUOC_02_SIMULATOR_VA_FRESHNESS.md). Những mục ghi chưa triển khai bên dưới mô tả thời điểm chốt bước 1.

Broker đang chạy tại **127.0.0.1:1883**. Cấu hình này chỉ phục vụ chương trình trên máy, **chưa phục vụ ESP32 qua Wi-Fi**.

## Kết quả triển khai

- Container hiện hành `motorc_mqtt-broker-1`, ID `64699883153fde6f009d919431d04618d42d33ca3132dfc2c4d244e9f59e8805`.
- Container cũ được giữ dừng với tên `motorc_mqtt-broker-1-backup-20261120-003625`.
- Hai container dùng đúng image ID `sha256:75d6662dee52c947dc9dd9c29f1d8d7ffef78ddaf38001caa09755681e8bbc98`. Chỉ container mới đang chạy và dùng các volume broker.
- Cổng localhost 1883 đã được kiểm tra trống trước khi tạo container. Port binding sau tạo được inspect xác nhận chỉ có `127.0.0.1:1883`.
- Cấu hình local nằm tại `mosquitto.local.conf`, khai báo listener 1883, anonymous và persistence false. File gốc ở ổ E đã sao lưu và không sửa. Listener xác thực cũ không được mở trong cấu hình local này.
- Trước thay đổi đã sao lưu cấu hình và ba volume bằng tar, kiểm tra đọc archive và ghi SHA256. Data/log rỗng tại lúc sao lưu; auth có password file. Backup ở `backups/broker-20261120-003625`, được giới hạn quyền cho tài khoản hiện tại.
- Docker Desktop được mở vì Engine ban đầu chưa chạy. BaSyx tự khởi động theo cấu hình Docker có sẵn. Quy trình migration không gọi start/stop/recreate hoặc ghi API BaSyx. Snapshot trước/sau xác nhận ID, image, mount và port của BaSyx khớp.
- Hash mã A/B và 115 file bằng chứng gốc vẫn khớp. Hướng dẫn rollback ở [KHOI_PHUC_BROKER.md](KHOI_PHUC_BROKER.md). Rollback volume chưa thực thi.

## Tự thao tác lại trong VS Code

1. Mở `AAS-Demo.code-workspace`. Nếu chưa thấy task mới, mở lại workspace.
2. Chọn Terminal → Run Task → **09 - Motor C - Kiem tra MQTT local**.
3. Quan sát các dòng PASS transport và kết thúc `MQTT LOCAL PASS`.
4. Mở thư mục được in sau `EVIDENCE`, xem `messages.json` và `verification.json`.

Task tự tạo publisher và subscriber, chờ kết nối/subscription thành công rồi phát mẫu. Mỗi lượt dùng topic probe riêng và thư mục bằng chứng mới. Kết thúc task đóng đúng các MQTT client đã tạo và xóa retained message trên topic probe. Khóa file và instanceLimit ngăn chạy trùng task. Broker tiếp tục phục vụ. Ctrl+C cũng đi qua cleanup của phép thử khi đang trong phần thử chính.

Nếu Docker vừa được mở lại và broker đang dừng, dùng `docker start motorc_mqtt-broker-1` để start đúng broker local. Container cũ vẫn để dừng. Không chạy compose up trên cấu hình cũ.

## Payload đã biết và kết quả

Mẫu chính có `setpoint_speed_rpm=5.0`, `controller_state=stepping`, `direction=forward`, `commanded_steps=120`, `source_kind=simulator`, sequence 1 và session mới. Subscriber nhận đúng toàn bộ JSON, QoS 1, retain false.

| Phép thử | Kết quả ở tầng truyền MQTT |
|---|---|
| Mẫu biết trước | Gửi và nhận JSON khớp. |
| Gửi lại cùng session/sequence 1 | Broker chuyển mẫu trùng đến subscriber. |
| Gửi sequence 0 sau sequence 1 | Subscriber nhận sequence 0 như đã phát. Đây là thứ tự mẫu ứng dụng cố tình sai, không phải lỗi thứ tự của MQTT. |
| Lưu mẫu có timestamp cũ một ngày bằng retain, rồi subscriber mới kết nối | Subscriber nhận đúng mẫu cũ và cờ retain=true. |

Hai lần kiểm tra riêng đều đạt. Lần sau có khóa chống trùng trong script:

- [Lượt đầu 00:37:40](evidence/mqtt-local-20261120-003740-c5c6cfc2ac/verification.json).
- [Lượt kiểm tra lại 00:39:09](evidence/mqtt-local-20261120-003909-913f876853/verification.json).
- [Payload và phản hồi lượt sau](evidence/mqtt-local-20261120-003909-913f876853/messages.json).
- [Kiểm tra container, volume và bind](evidence/broker-local-verification-2026-11-20.json).

## Giải thích code mới

Trong `mqtt_local_check.py`, `Probe.start()` mở kết nối và chờ CONNACK. `subscribe()` chờ SUBACK để chắc subscriber sẵn sàng. `publish()` phát QoS 1 và chờ PUBACK. `on_message()` đưa bản nhận vào queue, tức hàng đợi, gồm payload, thời điểm nhận và cờ retain. `main()` so toàn bộ JSON đã gửi với JSON nhận rồi lưu bằng chứng. Đây là phép thử MQTT, chưa có ghi vào BaSyx.

Broker chuyển mẫu trùng hoặc cũ đến ứng dụng là hành vi cần xử lý ở adapter. PASS transport ở các hàng đó có nghĩa nhận đúng mẫu thử, chưa có nghĩa adapter đã lọc được mẫu cũ.

## Bước kế tiếp — tiêu chí bắt buộc cho adapter C

Phần simulator/adapter ghi lên BaSyx và freshness chưa triển khai trong bước 1. Khi triển khai cần:

1. Kiểm tra schema, timestamp, session và sequence trước khi công nhận mẫu mới. Mẫu trùng, sequence giảm, retained cũ hoặc mẫu quá hạn không đổi LastReceivedAt và không kéo dài freshness. Các trường hợp này phải có bằng chứng riêng.
2. Đo chu kỳ phát thực tế của simulator mục tiêu 1 giây. Kiểm tra stale sau 5 giây kể từ mẫu mới hợp lệ cuối, có số đo monotonic và sai số của lịch chạy. Không suy ra đạt từ cấu hình.
3. Dùng bộ nhận/kiểm tra mẫu, bộ theo dõi deadline và bộ ghi HTTP tách biệt. Callback MQTT không thực hiện PATCH/GET. Worker HTTP dùng timeout, không giữ khóa trạng thái trong lúc chờ mạng.
4. Kiểm thử cố tình làm PATCH/GET chậm hơn ngưỡng stale. Bộ theo dõi nội bộ vẫn phải chuyển stale đúng hạn. Nếu BaSyx đang chậm hoặc lỗi, việc hiển thị cờ stale trên BaSyx có thể trễ; log phải phân biệt thời điểm phát hiện và thời điểm ghi thành công. Giá trị GET cũ không được dùng làm tín hiệu có mẫu mới.
5. Session mới khi simulator restart phải được xử lý có quy tắc, chặn replay session cũ và kiểm tra sequence reset. Khi chuyển ESP32 cần chốt đồng bộ thời gian hoặc quy ước timestamp phù hợp.

Tạm chốt bước học ở MQTT local. Đầu ra này chưa chứng minh freshness 5 giây hoặc chống replay của adapter C đã đạt.
