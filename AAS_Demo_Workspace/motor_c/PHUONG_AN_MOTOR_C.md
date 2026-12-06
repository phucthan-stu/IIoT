# Motor C qua MQTT — khảo sát và phương án ngày 19/11/2026

> Cập nhật 20/11/2026: phương án broker local đã được người dùng duyệt và triển khai. Xem [kết quả bước 1](BUOC_01_MQTT_LOCAL.md). Các mô tả broker lỗi/chưa áp dụng bên dưới là trạng thái khảo sát ngày 19/11. Adapter C và kiểm thử freshness vẫn chờ bước tiếp theo.

## Kết quả khảo sát

- Workspace đang dùng Python 3.12.10 tại `C:\Users\Admin\IIoT_AAS_Demo\.venv312\Scripts\python.exe`. Có sẵn `paho-mqtt 2.1.0`. HTTP client có thể dùng thư viện chuẩn Python như bridge cũ để tránh cài thêm dependency.
- Broker hiện có tên `motorc_mqtt-broker-1`, container ID `4d411216215ffe11a6984e8cd59b69714fbc70b087877d3a9b538d8b466a8164`.
- Image thực tế `sha256:75d6662dee52c947dc9dd9c29f1d8d7ffef78ddaf38001caa09755681e8bbc98`, RepoDigest `eclipse-mosquitto@sha256:75d6662dee52c947dc9dd9c29f1d8d7ffef78ddaf38001caa09755681e8bbc98`.
- Cấu hình cũ ở `E:\IIoT_AAS_Demo\MotorC_MQTT`. File `mosquitto.conf` có listener 1883 cho local và listener 1884 dùng password file trong volume `motorc_mqtt_auth`. Không đọc hoặc sao chép mật khẩu.
- `compose.yaml` ghi ánh xạ LAN `192.168.1.13:1883:1884`, trong khi Ethernet hiện có IP `192.168.1.4`. HostConfig của container inspect lại thể hiện ánh xạ loopback, nhưng hai lần start đều thất bại ở bind `192.168.1.13:1883`. Đây là trạng thái không nhất quán cần xử lý trước khi dùng broker; chưa kết luận chi tiết nguyên nhân nội bộ Docker.
- Docker Desktop đã được mở trong lượt khảo sát. Các container BaSyx tự chạy lại theo cấu hình có sẵn, API sau đó sẵn sàng. Broker vẫn exited vì lỗi start.
- Bridge cũ `motor_c_bridge.py` dùng topic `lab/motor-c/telemetry`, ID `urn:iiot-demo:aas:motor-c` và `urn:iiot-demo:submodel:motor-c:operational-data`. Bridge lấy `speed_rpm` và suy `OperatingState = speed > 0`; chưa phù hợp yêu cầu phân biệt giá trị đặt, trạng thái điều khiển và số đo thực tế.
- GET danh sách shells/submodels không có trang tiếp. GET riêng hai ID dự kiến bên dưới trả 404. Snapshot và inspect đã lưu tại [evidence/survey-2026-11-19](evidence/survey-2026-11-19).

## Nhánh riêng dự kiến

Luồng Simulator C → MQTT broker → adapter C → BaSyx.

- AAS ID `urn:university:aas-demo:shell:motor-c-stepper`.
- Submodel ID `urn:university:aas-demo:submodel:motor-c-stepper:telemetry`.
- Topic trạng thái `university/aas-demo/motor-c-stepper/v1/state`.
- Topic lệnh dự trù `university/aas-demo/motor-c-stepper/v1/command`. Mốc đầu không có bên gửi lệnh hoặc thực thi lệnh.
- Code mới đặt trong `motor_c/`; các task C riêng dùng khóa dịch vụ riêng và cơ chế dọn tiến trình theo Windows Job đã có. Task dừng C chỉ đóng tiến trình C do workspace tạo. Broker là hạ tầng dùng chung, không tự dừng cùng simulator.

## Payload minh họa để chốt trước khi triển khai

```json
{
  "schema_version": 1,
  "source_kind": "simulator",
  "session_id": "uuid-moi-cho-moi-lan-khoi-dong",
  "sequence": 1,
  "sampled_at": "2026-11-19T00:00:00Z",
  "setpoint_speed_rpm": 5.0,
  "controller_state": "stepping",
  "direction": "forward",
  "commanded_steps": 120
}
```

Đây là ví dụ định dạng, không phải mẫu runtime. `sampled_at` phải được simulator tạo tại thời điểm phát mẫu thực tế. `setpoint_speed_rpm` là tốc độ đặt. `controller_state` mô tả bộ điều khiển đang phát bước hoặc idle, không xác nhận trục thực sự quay. `commanded_steps` là số bước điều khiển kể từ đầu session, không xác nhận vị trí cơ khí hoặc không mất bước. Không đưa nhiệt độ/dòng điện/tốc độ đo vào schema khi chưa có nguồn đo.

Property dự kiến gồm `SourceKind` (xs:string), `SetpointSpeedRPM` (xs:double), `ControllerState` (xs:string), `Direction` (xs:string), `CommandedSteps` (xs:integer), `SessionId` (xs:string), `Sequence` (xs:integer), `SampledAt` (xs:dateTime), `LastReceivedAt` (xs:dateTime), `Freshness` (xs:string với waiting/fresh/stale). Metadata cần mô tả rõ những đại lượng là đặt hoặc trạng thái điều khiển. Kiểu và đường PATCH thực tế phải được thử trên BaSyx trước khi kết luận hỗ trợ.

## Độ mới của dữ liệu

- Simulator dự kiến phát mỗi giây, QoS 1, không retain trạng thái ở mốc đầu. QoS 1 có thể giao lặp nên phải loại trùng.
- Chỉ ghi nhận mẫu mới khi payload hợp lệ, session/sequence hợp lệ và thời gian mẫu nằm trong ngưỡng cho phép. Kiểm tra mẫu trùng, giảm sequence, mẫu hết hạn và session cũ phải có test cụ thể.
- GET BaSyx, vòng lặp reconnect hoặc nhận lại cùng sample không được đổi `LastReceivedAt` hay kéo dài thời hạn fresh.
- Dự kiến ngưỡng stale là 5 giây từ mẫu mới hợp lệ gần nhất. Adapter dùng monotonic để đo timeout; timestamp UTC phục vụ truy vết. Khi timeout, giữ dữ liệu cuối và chuyển `Freshness=stale`.
- Mẫu của session mới sau restart có thể bắt đầu sequence từ đầu. Cần lưu session đã chấp nhận và chặn replay của session cũ trong phạm vi thiết kế.
- Nếu adapter cũng dừng, cờ Freshness lưu trên BaSyx có thể bị giữ lại. Khi đánh giá phải xem tuổi `LastReceivedAt` so với giờ hiện tại, không chỉ nhìn cờ. Cờ tự chuyển stale chỉ được bảo đảm khi adapter còn chạy và ghi được API.
- Khi chuyển sang ESP32, cơ chế đồng bộ giờ hoặc quy ước timestamp phải được chốt và kiểm thử riêng. Không dùng timestamp chưa đồng bộ để tuyên bố độ mới vật lý.

## Các bước thực hiện cùng người học

1. Khắc phục broker hiện có, kiểm tra MQTT local bằng subscriber/publisher thử trên topic kiểm tra riêng. Dùng đúng image đã lưu. Có bản cấu hình local đề xuất ở `broker-local.proposed.yaml`, chưa áp dụng.
2. Chốt schema bằng một mẫu số đã biết; giải thích ý nghĩa từng trường. GET lại ID rồi bootstrap riêng C, giữ snapshot trước ghi.
3. Tạo simulator C và adapter C, task riêng cho mỗi dịch vụ. Kiểm tra subscription sẵn sàng trước khi phát mẫu. Adapter giới hạn ghi đúng ID C.
4. Gửi mẫu biết trước, GET kiểm tra ID, từng giá trị và kiểu; lưu raw payload, kết quả kiểm tra, request/response và trạng thái.
5. Dừng nguồn C khi adapter vẫn chạy; xác nhận timeout stale và LastReceivedAt không tăng do GET. Khởi động nguồn lại với session mới; xác nhận cập nhật tiếp.
6. Kiểm thử mẫu trùng/retained/cũ, kiểm tra snapshot A/B và toàn bộ ID cũ trước/sau, hash mã gốc và dừng đúng các tiến trình của lượt thử. Kiểm tra runtime A/B cùng C, nếu thực hiện, phải có tiêu chí riêng và sự phân biệt với so sánh snapshot A/B khi đang idle.

Các bước 2–6 chưa triển khai và chưa nghiệm thu. Dashboard, điều khiển lệnh, firmware ESP32, driver motor và cảm biến liên động nằm ngoài mốc telemetry mô phỏng đầu tiên.

## Vấn đề cần chốt ở bước 1

Container broker hiện có không start được. Phương án dự phòng là thay container broker bằng cấu hình local chỉ publish `127.0.0.1:1883`, dùng đúng image digest cùng các volume và file cấu hình đã có. Giữ container cũ ở trạng thái dừng với tên dự phòng để có thể khôi phục, dùng lại tên phục vụ cho container thay thế. Việc này thay ID container broker và cần được người dùng đồng ý trước khi áp dụng. Không chạy lệnh compose up trên file gốc vì nó chứa IP LAN cũ và tag image có thể thay đổi.

Sau khi broker local được xác nhận, kết nối ESP32 qua Wi-Fi/LAN là bước riêng cần chọn địa chỉ bind, xác thực và kiểm tra mạng phù hợp. Cấu hình local này chỉ phục vụ mốc mô phỏng trên máy.
