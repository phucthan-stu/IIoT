# C telemetry liên tục - 27/11/2026

> Cập nhật V1.3 ngày 29/11/2026: có chế độ nhập lệnh tùy chọn `--control`. Xem `CONTROL_V1_3.md`. Các mô tả không gửi lệnh bên dưới áp dụng cho chế độ mặc định không có `--control`.

Đã thêm `continuous_c.py`; mã kiểm thử 40 mẫu và mã A/B giữ nguyên.

## Chạy trên máy hiện tại

Giữ dashboard đang mở. Đóng Arduino Serial Monitor và mọi bài kiểm thử đang giữ COM3. Firmware phải là MotorC_DHT11Telemetry hiện hữu; không cần nạp lại. Chỉ cần ESP32/DHT hoạt động để kiểm tra giám sát, không cần chạy motor. Mở Serial có thể làm một số board reset; chương trình không phát bất cứ byte lệnh motor nào.

Trong PowerShell thường:

```powershell
cd C:\Users\Admin\Documents\ChatGPT\IoT\AAS_Demo_Workspace\motor_c
& 'C:\Users\Admin\IIoT_AAS_Demo\.venv312\Scripts\python.exe' -B continuous_c.py --check
```

Lệnh `--check` chỉ GET hai model C để kiểm tra đúng metadata, không mở Serial/MQTT và không sửa AAS. Nếu báo model không khớp thì dừng để đối chiếu, không xóa model.

Sau khi check đạt, khởi động đúng broker local hiện có nếu đang dừng (không chạy bản backup):

```powershell
docker start motorc_mqtt-broker-1
& 'C:\Users\Admin\IIoT_AAS_Demo\.venv312\Scripts\python.exe' -B continuous_c.py --port COM3
```

Đây là lệnh để người dùng chạy khi sẵn sàng; phiên triển khai chưa chạy broker hay COM3. Chương trình không tự thay Docker. Broker cần có sẵn ở 127.0.0.1:1883; API 127.0.0.1:8082. Môi trường Python trên máy đã có pyserial và paho-mqtt. Trên máy khác cần Python Windows với pyserial==3.5 và paho-mqtt==2.1.0.

## Kiểm thử thật từng bước

1. Chạy trên 60 giây, xác nhận không dừng ở mẫu 40; thấy MOTOR: fresh và ENVIRONMENT: fresh. Quan sát Sequence motor/cảm biến và LastReceivedAt thay đổi trên dashboard. Hai sequence không cần bằng nhau.
2. Ctrl+C tại cửa sổ continuous_c, giữ dashboard/BaSyx mở. Chờ C chuyển stale; khi adapter đã dừng, cờ lưu trong AAS có thể vẫn fresh nhưng dashboard phải tính tuổi timestamp và báo stale.
3. Chạy lại cùng lệnh. Chờ các mẫu mới; kiểm tra motor và môi trường trở lại fresh, BridgeRunId mới. Không suy ra cảm biến chính xác chỉ từ fresh.
4. Khi cần kiểm thử mất USB/MQTT, ghi riêng thời điểm ngắt, khôi phục và readback. Chưa coi các tình huống này đã đạt trên phần cứng chỉ vì unit test đạt.

Log vận hành: `runtime_continuous/runtime.jsonl` và tối đa hai bản xoay, mỗi bản khoảng 2 MiB. Log có accepted qua MQTT, PATCH/GET/readback, rejected và lỗi. Đây là log xoay, không phải kho bằng chứng vô hạn; sao chép log cần giữ trước khi bị xoay mất. Không có verification.json tự tuyên bố PASS.

## Thiết kế và giới hạn

- Serial chỉ đọc → publish MQTT QoS 1, không retain → subscriber trên cùng tiến trình → tracker → hai writer AAS. Không đưa thẳng payload Serial vào AAS; subscriber phải nhận lại qua broker. Không có lệnh f/s/r, kể cả khi thoát.
- Topic riêng mỗi lần chạy; chỉ nhận phiên bridge do tiến trình này tạo. QoS 1 có thể trùng: tracker loại mẫu trùng, cũ, retain và timestamp hết hạn. Queue nhận 32; queue gửi MQTT 8; không lưu danh sách readback vô hạn.
- Tự thử lại mở Serial sau lỗi; reconnect MQTT và đăng ký lại topic; HTTP lỗi thì thử lại, ưu tiên trạng thái mới nhất. Khi broker chưa sẵn sàng, vẫn tiêu thụ Serial nhưng không gửi bù toàn bộ lịch sử.
- Khi mở lại Serial hoặc phát hiện bộ đếm nguồn đi lùi, tạo BridgeRunId mới và reset tracker sau khi nhận mẫu MQTT hợp lệ đầu tiên. Đây là phiên thu tại PC, không phải boot ID của ESP32. Firmware không cung cấp boot ID; phát hiện reset bằng bộ đếm là suy luận, không bảo đảm nhận ra mọi reset trong mọi tình huống.
- Sau reset, mẫu tốt của phiên trước không được gán cho phiên mới. DHT đọc lặp không làm mới timestamp. Motor 2 s; DHT 6 s và phụ thuộc transport.
- Dùng khóa `hardware-basyx.lock` chung với bài kiểm thử để tránh hai writer C trong cùng thư mục. Khóa không bảo vệ một bản sao chạy từ thư mục khác; không chạy song song nhiều bản.
- Chỉ kiểm tra model đã tồn tại, PATCH đúng hai submodel C và GET đối soát; không bootstrap, không sửa A/B/C mô phỏng. Hai writer không phải giao dịch nguyên tử; dashboard xét phiên khi đánh giá DHT.
- Đây là tiến trình local cần cửa sổ PowerShell mở; chưa cài Windows service, chưa tự khởi động cùng máy, chưa nghiệm thu chạy lâu dài trên phần cứng.

## Kiểm thử đã thực hiện

11 test offline mới đạt: silence/recovery, session mới, từ chối phiên cũ/mẫu trùng/trễ, DHT giữ mẫu tốt, không làm mới DHT lặp, wrap/reset, Serial giả mất/nối lại không write, MQTT callback disconnect/reconnect/suback, HTTP giả lỗi rồi phục hồi, xoay log và queue giới hạn. 19 test offline hiện hữu cũng đạt. Mọi Serial/MQTT/HTTP trong unit test đều giả lập; không tạo bằng chứng phần cứng.

Lần đầu kiểm thử log tại thư mục Temp do sandbox ánh xạ bị lỗi rename Windows 650. Đã chuyển test sang thư mục tạm trong workspace và thêm kiểm tra đủ ba file xoay cùng giới hạn kích thước; chạy lại đạt. Mã xoay log sử dụng RotatingFileHandler chuẩn.

Lệnh GET preflight thật trong phiên phát triển bị WinError 10013; chưa nghiệm thu kết nối thật của continuous_c. Dashboard 4/4 submodel và trạng thái C stale đã được người dùng cung cấp ảnh xác nhận trước bước này.

```powershell
& 'C:\Users\Admin\IIoT_AAS_Demo\.venv312\Scripts\python.exe' -B -m unittest -v test_continuous_c
```
