# Bước 7 — Thuận → dừng giữa chừng → nghịch, đối chiếu AAS

Giữ firmware MotorC_SerialTelemetry, không nạp lại. Cắm USB ESP32, cấp nguồn motor theo cách đấu đã dùng thành công; đóng Serial Monitor và Python cũ giữ COM3. Broker và BaSyx phải đang chạy. Đặt motor ổn định, để trục quay tự do.

Lệnh này THỰC SỰ gửi lệnh quay motor. Chỉ chạy khi phần cứng đã sẵn sàng:

```powershell
& 'C:\Users\Admin\IIoT_AAS_Demo\.venv312\Scripts\python.exe' -B 'C:\Users\Admin\Documents\ChatGPT\IoT\AAS_Demo_Workspace\motor_c\hardware_basyx_check.py' --port COM3 --motion
```

Không có `--motion` thì script vẫn chỉ đọc như bước 6. Có `--motion`, mặc định thu 40 mẫu (~20 giây), rồi chờ xác nhận stale tại AAS. Toàn bộ phép thử tự kết thúc.

## Trình tự tự động

1. Nhận trạng thái idle, cuộn dây tắt, remaining_steps=0. Ghi bộ đếm bước ban đầu.
2. Chờ 2 giây; gửi `f` (lệnh 512 bước thuận).
3. Khoảng 1,25 giây sau lệnh f, gửi `s`. Thời điểm thực tế phụ thuộc vòng đọc Serial 0,25 giây và lịch máy tính. Yêu cầu log có trạng thái stepping thuận, sau đó idle/stop_command; số bước tăng lớn hơn 0 nhưng nhỏ hơn 512.
4. Sau khi nhận xác nhận dừng, chờ 3 giây rồi gửi `r` (512 bước nghịch).
5. Yêu cầu có stepping nghịch rồi idle/completed, cuộn dây tắt, số bước tăng thêm đúng 512 kể từ lần dừng trước.
6. Tiếp tục thu đến đủ mẫu, ngừng publish, kiểm tra AAS stale như bước 6.

Các lệnh đi từ Python qua USB Serial; đây chưa phải điều khiển qua MQTT hoặc website. MQTT mang telemetry đi đến adapter/AAS.

## Tiêu chí đạt

Phải có `MOTION AAS PASS`, không chỉ SERIAL MQTT PASS. Tiêu chí gồm:

- Serial/MQTT đủ mẫu, khớp, không lỗi hoặc cảnh báo sequence.
- Telemetry ghi nhận đủ thuận, dừng giữa chừng, nghịch, hoàn tất.
- AAS đọc lại được cả bốn pha theo đúng thứ tự với Freshness=fresh và bộ đếm khớp; writer vẫn ghi trạng thái mới nhất, không bắt buộc lưu mọi mẫu.
- AAS đọc lại stale cuối, không lỗi HTTP.

Nếu HTTP chậm làm bỏ lỡ pha ngắn, phép thử báo NOT PASSED dù motor có thể đã quay. Đọc log để phân biệt, không tự coi là thành công.

`physical_motion_verified=false` luôn được ghi trong kết quả tự động: không có encoder phản hồi trong luồng này. Người dùng cần báo riêng có thấy quay thuận, dừng, quay ngược hay không. Không suy ra RPM/vị trí trục thực từ CommandedSteps. CommandedSteps là tổng bước phát theo cả hai chiều, nên quay nghịch bộ đếm vẫn tăng. Direction giữ hướng lệnh cuối kể cả khi idle.

## Dừng và lỗi

Ctrl+C kết thúc phép thử; chương trình cố gửi `s` nếu motor có thể còn chạy, rồi đóng cổng. Đây không phải xác nhận dừng vật lý. Khi USB đứt hoặc process bị kill, lệnh dừng có thể không đến thiết bị; mỗi lệnh f/r của firmware vẫn bị giới hạn 512 bước, không có lệnh quay vô hạn.

Nếu quá 2 giây không có telemetry trong lúc thử hoặc một pha chờ quá hạn, chương trình dừng thử và cố gửi s. Không tự lặp lại lệnh f/r, không tự nối lại cổng.

## Bằng chứng

Trong thư mục hardware-basyx-...: `commands.jsonl` ghi ý định/lệnh đã ghi vào cổng, `receiver.jsonl`, `writes.jsonl`, `http.jsonl`, `verification.json`. Verification có `motion`, `aas_motion`, đường dẫn log transport. Lệnh ghi vào cổng thành công không tự chứng minh thiết bị đã thực thi; dùng telemetry và quan sát người dùng đối chiếu.

Code được kiểm thử offline bằng các lớp giả; chưa chạy lệnh quay trên phần cứng trong phiên trợ lý. Bộ kiểm thử bao gồm thứ tự f/s/r, dừng khi mất telemetry, từ chối coi đủ 512 bước thuận là dừng giữa chừng, và đủ bốn pha AAS đúng thứ tự, cộng kiểm thử hồi quy bước 6.
