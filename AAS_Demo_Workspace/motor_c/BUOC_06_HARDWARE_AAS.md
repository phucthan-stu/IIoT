# ESP32 → Serial → MQTT → BaSyx: kiểm thử phần cứng

Ngày 25/11/2026. Đã hoàn thành code và 5 kiểm thử offline; chưa nghiệm thu HTTP/Serial/MQTT thật cho bước này. Kết quả Serial → MQTT trước đó không thay thế kết quả tích hợp AAS.

## Chạy

Giữ firmware MotorC_SerialTelemetry đã nạp. Đóng Serial Monitor, dừng các chương trình giữ COM3. ESP32 vẫn cắm USB; lượt idle không cần nguồn motor. Docker Desktop, broker local và BaSyx phải đang chạy.

```powershell
& 'C:\Users\Admin\IIoT_AAS_Demo\.venv312\Scripts\python.exe' -B 'C:\Users\Admin\Documents\ChatGPT\IoT\AAS_Demo_Workspace\motor_c\hardware_basyx_check.py' --port COM3
```

Script tự kết thúc. Mặc định thu 20 mẫu, chờ thêm tối đa 15 giây để xác nhận stale tại BaSyx. Không cần Ctrl+C khi bình thường. Nếu preflight báo lỗi kết nối localhost:8082, kiểm tra BaSyx đang chạy; không đổi ID để tránh lỗi.

Kết quả đầy đủ phải có `HARDWARE AAS PASS`. Dòng `SERIAL MQTT PASS` chỉ xác nhận chặng truyền, không tự chứng minh AAS đạt. Kết quả cuối `Freshness=stale` là chủ ý vì nguồn Python đã ngừng publish sau lượt thu, không phải motor bị lỗi.

## Hồ sơ đích

Tạo hồ sơ minh họa phần cứng riêng `MotorCHardwareAAS`, submodel `HardwareTelemetry`.

- Shell ID: `urn:university:aas-demo:shell:motor-c-stepper-hardware`
- Submodel ID: `urn:university:aas-demo:submodel:motor-c-stepper:hardware-telemetry`
- Asset ID: `urn:university:aas-demo:asset:motor-c-stepper`
- API: `http://127.0.0.1:8082`
- Viewer: `http://localhost:3000/aasviewer`

Đây là hai hồ sơ demo cho cùng tài sản C: hồ sơ mô phỏng cũ và hồ sơ phần cứng mới. Không phải hai motor vật lý. Khi thống nhất mô hình cuối cùng có thể hợp nhất sau. A/B và schema mô phỏng cũ không bị sửa. Preflight GET cả hai ID mới trước POST; nếu metadata đã tồn tại khác kỳ vọng thì dừng, không ghi đè. Mỗi lần chạy dùng topic MQTT riêng có UUID và khóa tránh hai lượt hardware check đồng thời.

## Ý nghĩa thuộc tính

| Thuộc tính AAS | Nguồn/ý nghĩa |
|---|---|
| SourceKind | esp32_serial |
| ControllerState, Direction | Trạng thái firmware, gồm idle và none |
| CommandedSteps, RemainingSteps | Bộ đếm bước lệnh, không đo vị trí trục |
| CoilsEnergized | Trạng thái GPIO theo firmware, không đo dòng |
| Reason, Sequence, UptimeMs | Giữ đúng giá trị ESP32 |
| BridgeRunId, BridgeIndex | Phiên và thứ tự bridge Python; không phải boot ID ESP32 |
| PCReceivedAt | UTC lúc PC xử lý dòng Serial hoàn chỉnh |
| LastReceivedAt | UTC lúc adapter chấp nhận mẫu MQTT mới |
| Freshness | waiting/fresh/stale tại tầng nhận MQTT, ngưỡng 2 giây |
| HasSample | Phân biệt mẫu thật với giá trị khởi tạo |
| StaleAfterSeconds | 2.0 |

Không có RPM đo được, nhiệt độ, dòng điện hoặc UTC lấy mẫu của ESP32 trong schema này. GET/ghi lại giá trị không đổi LastReceivedAt.

## Các điều kiện và giới hạn

- Giữ nguyên payload nhận qua subscriber; từ chối retained, source_kind sai, schema sai, bridge_index/sequence cũ, timestamp PC cũ hơn 2 giây hoặc ở tương lai hơn 0,5 giây.
- Chỉ một bridge run trong mỗi phép thử. Reset ESP32 giữa lượt không được tự suy diễn thành phiên mới; sequence giảm làm phép thử không đạt. Chưa có boot-session ID từ thiết bị.
- Timestamp chỉ kiểm tuổi kể từ PC xử lý dòng; chưa chứng minh tuổi dữ liệu bên trong đệm USB hoặc tuổi đo tại nguồn.
- Watchdog riêng, writer HTTP riêng, ghi trạng thái mới nhất. Có thể ít lần ghi AAS hơn số mẫu MQTT; không tuyên bố lưu lịch sử mọi mẫu trên AAS.
- Log writes ghi cả thời điểm bắt đầu/kết thúc HTTP và trạng thái receiver lúc xong. Nếu HTTP chậm, AAS có thể tạm hiển thị fresh cũ trước khi writer ghi stale mới nhất. Khi adapter tắt, phải xét tuổi LastReceivedAt, không tin vô hạn cờ Freshness đã lưu.
- PASS yêu cầu transport đạt, ít nhất 3 lần đọc lại trạng thái fresh khớp, đủ mẫu chấp nhận, đọc lại trạng thái stale cuối khớp, không lỗi ghi HTTP. Chưa kiểm thử phục hồi từ stale trở về fresh trên AAS hoặc motor quay trong lượt này.
- Đây là phép thử có giới hạn, chưa phải gateway chạy liên tục và tự reconnect.

## Bằng chứng

`hardware-basyx-.../verification.json` có kết quả tổng và đường dẫn `transport_evidence` đến raw.bin/serial.jsonl/mqtt.jsonl. Cùng thư mục hardware còn có preflight.json, http.jsonl, receiver.jsonl, writes.jsonl. Dùng các log này đối chiếu đúng nguồn, giá trị, kiểu và thời điểm. Không dùng kết quả offline làm bằng chứng phần cứng.

## Kiểm thử offline đã đạt

Chạy `python -B -m unittest discover -s motor_c -p test_hardware_basyx.py -v` từ AAS_Demo_Workspace. Năm kiểm thử: mapping/ID tách biệt; từ chối mẫu sai không gia hạn freshness và nhận mẫu mới phục hồi; biên timestamp; chặn HTTP ghi ID mô phỏng; watchdog chuyển stale trong khi HTTP giả bị chặn, sau đó đọc lại stale đúng. Chưa thực hiện HTTP chậm trên BaSyx thật ở bước phần cứng.
