# Bước 2 — simulator C và bộ nhận kiểm tra độ mới

> Bước 3 đã bổ sung adapter ghi BaSyx và kiểm thử HTTP chậm thật qua proxy local. Xem [bước 3](BUOC_03_ADAPTER_BASYX.md). Các mục “chưa nối BaSyx” bên dưới mô tả riêng phạm vi bước 2.

Ngày 20/11/2026. Bước này hoàn thành luồng **simulator C → MQTT → receiver kiểm tra mẫu**. Phần writer ghi BaSyx thuộc bước tiếp theo. Trong các phép thử ở đây, chương trình không gọi API BaSyx.

## Thực hành qua VS Code

1. Chọn **10 - Motor C - Receiver va freshness**, chờ dòng `READY receiver C`. Terminal in thư mục bằng chứng mới.
2. Chọn **11 - Motor C - Simulator MQTT**. Terminal simulator in `published`, receiver in `kind=accepted` và `freshness=fresh`.
3. Trong riêng terminal simulator, nhấn Ctrl+C. Giữ receiver chạy. Khoảng 5 giây từ mẫu hợp lệ cuối, receiver in `kind=stale`. Giá trị mẫu và `last_received_at` được giữ.
4. Chạy lại task 11. Simulator tạo session mới, sequence bắt đầu từ 1. Receiver chấp nhận các mẫu mới và trở lại fresh.
5. Chọn **12 - Motor C - Dung rieng C** để dừng receiver và simulator C. Broker tiếp tục chạy. Task 08 cũ dành cho A/B, task 12 dành cho C.

Mỗi dịch vụ có terminal dedicated. Bộ chạy kiểm tra khóa chống trùng giữa các cửa sổ VS Code và yêu cầu receiver sẵn sàng trước khi mở simulator. Windows Job quản lý đúng tiến trình con của từng task; dừng task chỉ tác động tiến trình C được tạo bởi bộ chạy này.

## Payload và ý nghĩa

Mẫu có các trường `schema_version`, `source_kind`, `session_id`, `session_started_at`, `sequence`, `sampled_at`, `setpoint_speed_rpm`, `controller_state`, `direction`, `commanded_steps`.

- `setpoint_speed_rpm=5.0` là tốc độ đặt mô phỏng.
- `controller_state=stepping` là trạng thái bộ điều khiển mô phỏng đang phát bước.
- `commanded_steps` tăng 20 mỗi mẫu. Đây là bộ đếm giả lập để minh họa telemetry, chưa quy đổi từ bước sang vòng quay của 28BYJ-48 và chưa chứng minh bước cơ khí thực hiện.
- `session_started_at` được thêm để phân biệt phiên nguồn mới với phiên cũ. `session_id` là UUID mới mỗi lần khởi động. `sequence` tăng trong một phiên.
- `sampled_at` ghi giờ UTC có timezone tại lúc tạo mẫu. Đồng hồ nguồn/receiver ở cùng máy trong mốc này. ESP32 cần phương án đồng bộ giờ riêng trước khi dùng quy tắc timestamp này.

Topic trạng thái là `university/aas-demo/motor-c-stepper/v1/state`. QoS 1, retain false. Chưa có đường lệnh điều khiển hoặc số đo nhiệt độ/dòng/tốc độ thực.

## Bản đồ code mới

| File / hàm | Công việc |
|---|---|
| `telemetry.py`, `make_sample()` | Tạo một mẫu số đã biết, gắn session, sequence và thời gian. |
| `telemetry.py`, `run_simulator()` | Phát mỗi khoảng 1 giây, chờ PUBACK và in payload. |
| `telemetry.py`, `Receiver.on_message()` | Nhận JSON, gọi tracker kiểm tra rồi đưa sự kiện vào queue. Không có HTTP trong callback. |
| `freshness.py`, `validate()` | Kiểm tra schema, kiểu, giá trị điều khiển và tuổi timestamp. |
| `freshness.py`, `FreshnessTracker.accept()` | Chỉ cập nhật thời điểm nhận mới khi mẫu qua toàn bộ điều kiện. |
| `telemetry.py`, `Receiver.watch()` | Thread riêng kiểm tra deadline mỗi 50 ms, đưa sự kiện stale vào queue. |
| `freshness.py`, `snapshot()` / `save()` | Đọc trạng thái và lưu checkpoint. Đọc snapshot không làm mới thời điểm nhận. Disk I/O nằm ngoài khóa dùng bởi watchdog. |
| `run_c.py` | Khóa theo dịch vụ C, yêu cầu READY, chuyển log về terminal và dọn tiến trình theo Job. |
| `check_freshness.py` | Phép thử giới hạn trên topic riêng, lưu raw payload và kết quả. |

Checkpoint là bản lưu trạng thái để receiver khởi động lại có thể nhận biết mẫu đã nhận. Khi nạp checkpoint, trạng thái là stale và thời điểm nhận được giữ. Việc lưu chạy sau xử lý sự kiện; chưa nghiệm thu mất điện/cưỡng bức kill đúng giữa lúc chấp nhận và ghi checkpoint. Không coi cơ chế này là lưu bền vững giao dịch hoặc bảo mật chống giả mạo.

## Quy tắc freshness hiện tại

- Nhận mẫu live hợp lệ mới gia hạn freshness.
- Từ chối retained message ở mốc này, kể cả payload còn mới, để không coi replay lúc subscribe là mẫu vừa phát.
- Trong cùng session, sequence phải tăng và thời gian mẫu phải tăng. Sequence trùng hoặc giảm không cập nhật `last_received_at`.
- Mẫu quá 2 giây tuổi hoặc ở tương lai quá 0,5 giây bị từ chối. Đây là giới hạn cho mô phỏng cùng máy, phải đánh giá lại khi triển khai thiết bị thật.
- Session mới phải có thời điểm bắt đầu mới hơn session trước, thời gian mẫu mới hơn mẫu trước. Session đã nghỉ bị từ chối khi gửi lại.
- Freshness chuyển stale sau 5 giây tính bằng monotonic kể từ mẫu hợp lệ cuối được nhận. Các lần xem trạng thái hoặc mẫu bị từ chối không kéo dài deadline.
- Giá trị cũ được giữ để truy vết, kèm freshness stale. Đã có `last_received_at` để phân biệt tuổi dữ liệu với thời điểm người dùng đọc.

## Kết quả đã chạy

Phép thử ở [freshness-20261120-005259-a2d5c54a](evidence/freshness-20261120-005259-a2d5c54a/verification.json) đạt:

| Kiểm tra | Kết quả |
|---|---|
| Payload biết trước | Nhận đúng và chấp nhận. Ba khoảng giữa bốn mẫu đo được đều 1,0 giây. |
| Mẫu trùng | Bị từ chối, thời điểm nhận mẫu cuối không tăng. |
| Sequence sai thứ tự | Bị từ chối, không gia hạn freshness. |
| Mẫu hết hạn | Bị từ chối. |
| Retained cũ một ngày từ broker gửi lại | Bị từ chối, receiver mới chưa có last_received_at. |
| Mất mẫu mới | Chuyển stale sau 5,047 giây, nằm trong tiêu chí kiểm thử 5,0–5,3 giây. |
| Worker phía sau bị chặn 7 giây | Watchdog vẫn chuyển stale khi worker đó còn bị chặn. Đây là worker giả lập, chưa phải PATCH/GET thật. |
| Nạp checkpoint / đọc lại mẫu cũ | Không gia hạn freshness. |
| Nguồn restart | Session mới được nhận ít nhất ba mẫu; replay session trước bị từ chối. |

Phép thử qua đúng lệnh task ở [task-check-20261120-005405](evidence/task-check-20261120-005405/verification.json) xác nhận chống chạy trùng, có ≥3 mẫu nhận, dừng nguồn tạo stale, nguồn restart có ≥3 mẫu mới trong khi receiver giữ nguyên, task 12 kết thúc các tiến trình đã tạo. Stdout của các task được lưu trong cùng thư mục. Các khoảng phát của simulator trong lượt này có thể đọc thêm từ trường monotonic trong log.

Mã A/B và 115 file bằng chứng gốc đã được kiểm tra hash vẫn khớp. Các test C dùng topic riêng hoặc topic C mới. Chưa kiểm thử đầy đủ A/B chạy đồng thời với nhánh C ghi BaSyx.

## Phần tiếp theo cần nghiệm thu

Tạo riêng AAS/Submodel C sau khi GET lại ID. Nối một worker HTTP với receiver và tách hoàn toàn thời gian chờ PATCH/GET khỏi watchdog. Thử HTTP bị chậm thật, ghi/đọc lại Property đúng ID và kiểu, kiểm tra dữ liệu cũ/recovery trên BaSyx, đối chiếu A/B trước/sau. Báo riêng thời điểm phát hiện stale nội bộ và thời điểm ghi cờ lên BaSyx, vì khi API không sẵn sàng thì cờ trên server có thể cập nhật trễ.

Hiện task 10 là receiver kiểm tra freshness, chưa phải adapter ghi BaSyx hoàn chỉnh. Ngưỡng 5 giây đã được kiểm tra ở tầng receiver; khả năng biểu diễn freshness trên BaSyx còn chờ bước tích hợp.
