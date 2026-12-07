# Bước 5: ESP32 → Serial → MQTT, 25/11/2026

Chạy `serial_mqtt_check.py` bằng Python dự án, sau khi nạp lại MotorC_SerialTelemetry và đóng Serial Monitor cùng các chương trình giữ COM3.

```powershell
docker start motorc_mqtt-broker-1
& 'C:\Users\Admin\IIoT_AAS_Demo\.venv312\Scripts\python.exe' -B 'C:\Users\Admin\Documents\ChatGPT\IoT\AAS_Demo_Workspace\motor_c\serial_mqtt_check.py' --port COM3
```

Broker phải sẵn sàng tại 127.0.0.1:1883. Lệnh docker chỉ khởi động container local hiện có; không dùng compose cũ. Nếu Docker Engine chưa mở, mở Docker Desktop, chờ Engine sẵn sàng rồi chạy lại.

Script tạo publisher và subscriber riêng, chờ CONNACK/SUBACK rồi mới mở Serial. Mặc định thu ít nhất 20 mẫu, tối đa 30 giây thu; sau đó tự đóng cổng, chờ MQTT hoàn tất và lưu tổng kết. Không cần Ctrl+C nếu chạy bình thường. Xử lý hết chunk cuối nên có thể nhiều hơn 20 mẫu. Nếu có dòng cuối chưa đủ, phép thử báo NOT PASSED để kiểm tra lại, không bỏ dữ liệu thô.

Topic riêng mỗi lượt: university/aas-demo/motor-c-stepper/v1/serial-check/<run-id>. QoS 1, retain false. Không ghi BaSyx và không gửi lệnh motor. Motor có thể giữ nghỉ, không cần nguồn motor cho lượt này.

Payload bọc nguyên 8 trường firmware trong `telemetry`, thêm `source_kind=esp32_serial`, `bridge_run_id`, `bridge_index`, `pc_received_at`, `schema_version=1`. bridge_run_id là phiên Python, không phải phiên boot ESP32. pc_received_at là giờ PC xử lý dòng, không phải thời điểm lấy mẫu UTC của ESP32. Không tự thêm tốc độ RPM hoặc số đo vật lý.

MQTT chờ PUBACK và đối chiếu subscriber trong worker riêng; vòng đọc Serial tiếp tục theo dõi fresh/stale 2 giây. Queue giới hạn 64 mẫu, lỗi hoặc đầy queue làm phép thử không đạt; không có cơ chế lưu và gửi bù lâu dài. Đây là phép kiểm tra truyền dữ liệu có giới hạn, chưa phải bridge vận hành liên tục. Freshness đang theo dõi tại Serial, chưa chứng minh freshness ở adapter MQTT/BaSyx. Subscriber có thể nhận lặp QoS 1; ghi riêng duplicate deliveries.

Mỗi lượt lưu raw.bin, serial.jsonl, mqtt.jsonl, freshness.jsonl, summary.json. Chỉ PASS nếu đủ mẫu, tất cả mẫu được subscriber nhận đúng, không lỗi JSON/sequence/transport, không dư dòng. MQTT MATCH chứng minh payload tại subscriber; không có nghĩa AAS đã cập nhật.

Đã kiểm thử offline với Serial/MQTT giả: truyền đúng payload đạt; dòng sai và MQTT sai payload phải không đạt. Phiên trợ lý bị WinError 10013 khi kết nối localhost, nên chưa chạy MQTT thật hoặc Serial thật bằng script mới. Người dùng chạy lệnh trên để có bằng chứng phần cứng.

Adapter hiện có chỉ nhận source_kind=simulator, direction forward/reverse và yêu cầu speed/timestamp nguồn. Cần thiết kế mapping riêng cho schema phần cứng trước khi nối adapter; không giả danh simulator hoặc tự tạo số đo để vượt validator.
