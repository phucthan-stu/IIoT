# Bước 3 — Motor C qua MQTT tới BaSyx thật

Ngày 20/11/2026. Luồng mô phỏng đã được kiểm thử là **simulator C → broker local → adapter C → Submodel riêng trên BaSyx**. MQTT bind 127.0.0.1, chưa phục vụ ESP32 qua Wi-Fi. Các giá trị mô tả tốc độ đặt và trạng thái điều khiển mô phỏng. Chưa có tốc độ, vị trí, nhiệt độ hoặc dòng điện đo thật.

## Cách tự demo

Task 10/11/14 hiện kiểm tra đúng image, nhãn container local và port 127.0.0.1:1883, bảo đảm không có container khác đang dùng volume broker rồi kiểm tra kết nối MQTT. Nếu broker local đang dừng, task start chính container hiện có và chờ MQTT sẵn sàng. Docker Desktop vẫn cần có Engine hoạt động. Cơ chế này đã được thử từ trạng thái broker Exited đến `READY adapter C` khi khắc phục lỗi kết nối ngày 20/11/2026.

1. Khi các task C trước đã dừng, chạy **13 - Motor C - Kiem tra va tao mo hinh BaSyx**. Chờ `C model ready`. Tác vụ GET kiểm tra metadata trước khi tạo tài nguyên thiếu. Hai tài nguyên C đã được tạo trong lượt nghiệm thu nên bình thường bước này chỉ đọc kiểm tra.
2. Chạy **14 - Motor C - Adapter MQTT sang BaSyx**. Chờ `READY adapter C`. Task 14 đã có bộ nhận MQTT và watchdog, không chạy đồng thời task 10 receiver.
3. Chạy **11 - Motor C - Simulator MQTT**. Terminal adapter có `kind=accepted`, tiếp theo `kind=basyx_verified` kèm sequence và freshness đã ghi.
4. Dùng task 06 mở Viewer, chọn **MotorCStepperAAS → StepControlTelemetry**. Kiểm tra đúng ID kết thúc bằng `motor-c-stepper:telemetry`. Xem SetpointSpeedRPM, CommandedSteps, Sequence, LastReceivedAt, Freshness và HasSample. MotorC cũ vẫn là tài nguyên khác.
5. Nhấn Ctrl+C ở riêng terminal task 11. Giữ task 14 chạy. Receiver sẽ báo stale sau khoảng 5 giây kể từ mẫu hợp lệ cuối. Khi worker HTTP ghi thành công, xem Freshness=stale trên API/UI sau khi làm mới dữ liệu. LastReceivedAt và mẫu số cuối được giữ.
6. Chạy lại task 11. SessionId mới, Sequence bắt đầu từ 1 và có dữ liệu fresh. Adapter tiếp tục chạy xuyên suốt.
7. Dừng simulator trước, chờ log `freshness_written=stale` nếu muốn kết thúc với cờ stale đã lưu, rồi chạy **12 - Motor C - Dung rieng C**. Task 12 dừng các tiến trình C thuộc workspace, broker và BaSyx vẫn chạy.

Nếu dừng cả adapter khi dữ liệu còn fresh, cờ Freshness trên BaSyx có thể còn giữ giá trị cũ. Khi đánh giá phải xem tuổi LastReceivedAt so với giờ hiện tại. AAS Viewer hiện chỉ hiển thị Property, chưa có logic riêng tự tính tuổi dữ liệu hoặc đổi màu cảnh báo.

## Mô hình và ID

- AAS `urn:university:aas-demo:shell:motor-c-stepper`, idShort `MotorCStepperAAS`.
- Asset `urn:university:aas-demo:asset:motor-c-stepper`.
- Submodel `urn:university:aas-demo:submodel:motor-c-stepper:telemetry`, idShort `StepControlTelemetry`.

Cả hai ID AAS/Submodel trả 404 ngay trước khi tạo trong lượt test. Bootstrap chỉ POST tài nguyên thiếu. Tài nguyên có sẵn phải đúng metadata và tham chiếu; khác biệt gây lỗi, không tự ghi đè metadata.

| Property | Kiểu | Ý nghĩa |
|---|---|---|
| SourceKind | xs:string | Hiện là simulator. |
| SetpointSpeedRPM | xs:double | Tốc độ đặt, đơn vị rpm. |
| ControllerState | xs:string | idle/stepping của bộ điều khiển mô phỏng. |
| Direction | xs:string | Chiều đã đặt forward/reverse. |
| CommandedSteps | xs:integer | Số bước phát lệnh mô phỏng trong session, chưa xác minh chuyển động cơ khí. |
| SessionId | xs:string | Định danh phiên nguồn. |
| Sequence | xs:integer | Số thứ tự mẫu mới hợp lệ cuối trong phiên. |
| SessionStartedAt | xs:dateTime | Thời điểm bắt đầu phiên nguồn. |
| SampledAt | xs:dateTime | Thời điểm nguồn tạo mẫu. |
| LastReceivedAt | xs:dateTime | Thời điểm adapter nhận mẫu mới hợp lệ. GET và mẫu bị từ chối không gia hạn. |
| Freshness | xs:string | waiting/fresh/stale, phải xét cùng tuổi LastReceivedAt nếu adapter ngừng. |
| HasSample | xs:boolean | False khi chưa nhận mẫu, giúp phân biệt số 0 khởi tạo với dữ liệu nguồn. |
| StaleAfterSeconds | xs:double | Ngưỡng 5 giây hiện hành. |

Timestamp khởi tạo dùng epoch cùng HasSample=false, không có nghĩa vừa nhận mẫu vào thời điểm bootstrap. Các trường mô tả đã được kiểm tra trên BaSyx thật, gồm xs:dateTime và xs:integer.

## Code mới hoạt động thế nào?

### basyx_c.py

`models()` định nghĩa mô hình và metadata. `bootstrap()` GET cả hai tài nguyên và kiểm tra tài nguyên có sẵn trước khi POST. `API.request()` giới hạn POST theo mô hình C đã định nghĩa và PATCH theo đúng đường C `/$value`; phương thức khác ngoài GET/POST/PATCH bị từ chối.

`values_for()` ánh xạ snapshot của tracker sang 13 Property. `verify_values()` đọc lại toàn bộ Submodel, kiểm ID, metadata, kiểu và giá trị. Số thực dùng sai số tuyệt đối 1e-9, integer/string/boolean được so theo biểu diễn tương ứng; dateTime so thời điểm với sai số tối đa một microsecond.

Worker gửi một PATCH chứa toàn bộ 13 giá trị vào Submodel `/$value`, sau đó GET đầy đủ Submodel. Phép thử đã xác nhận đường API này hoạt động. Chưa thực hiện kiểm thử giao dịch nguyên tử hoặc ghi đồng thời từ nhiều writer để khẳng định tính atomic của server.

### adapter_c.py

`Adapter.start()` kiểm metadata C trên BaSyx, mở receiver MQTT rồi khởi động hai thread riêng cho ghi sự kiện/checkpoint và HTTP.

`record_events()` lưu accepted/rejected/stale vào `receiver.jsonl`. `write_latest()` lấy snapshot rất ngắn dưới khóa, rồi thả khóa trước PATCH/GET. Watchdog của Receiver vẫn có thread riêng, chu kỳ kiểm tra khoảng 50 ms.

Worker HTTP luôn lấy trạng thái mới nhất ở vòng tiếp theo. Khi MQTT nhanh hơn BaSyx, một số mẫu trung gian có thể chỉ có trong log nhận và không được ghi từng mẫu lên BaSyx. Đây là lựa chọn cập nhật giá trị hiện thời, chưa phải chức năng lưu lịch sử đầy đủ trên server.

Đầu ra `basyx_verified` chỉ xác nhận giá trị gửi đã được đọc lại khớp. `receiver_now` cho biết freshness nội bộ hiện tại có thể đã thay đổi trong khi HTTP đang chờ. Một write fresh đang trên đường truyền có thể hoàn tất sau mốc stale; vòng sau sẽ gửi trạng thái mới nhất. LastReceivedAt giúp người đọc nhận biết tuổi mẫu trong khoảng trễ này.

HTTP production có timeout 4 giây mỗi request. Lỗi HTTP được ghi trong `writes.jsonl`, worker chờ ngắn rồi thử lại trạng thái mới nhất. Việc GET lại mẫu cũ không gọi `accept()` của tracker và không gia hạn deadline.

## Kết quả kiểm thử riêng bước 3

### Lượt tích hợp và gây trễ HTTP

Thư mục [basyx-c-test-20261120-011430-5e220ec3](evidence/basyx-c-test-20261120-011430-5e220ec3/verification.json).

| Tình huống | Kết quả |
|---|---|
| Tạo C sau GET 404 | Đạt, đúng AAS/Submodel và metadata 13 Property. |
| Payload biết trước | 7,5 rpm đặt, reverse, 1234 bước lệnh, đúng session/sequence và timestamps; GET đúng ID/kiểu/giá trị. |
| Mẫu trùng và sequence không hợp lệ | Receiver từ chối, không gia hạn LastReceivedAt. |
| Nguồn ngừng phát | Chuyển stale và ghi/đọc lại stale trên BaSyx; giữ LastReceivedAt và mẫu cuối. |
| Session nguồn mới | Ba mẫu mới được ghi và đối soát thành công mà không restart adapter. |
| PATCH bị giữ 7 giây | Watchdog phát hiện stale sau 5,016 giây; stale trên BaSyx được GET xác nhận sau 8,922 giây. |
| GET bị giữ 7 giây | Watchdog phát hiện stale sau 5,031 giây; stale trên BaSyx được GET xác nhận sau 9,000 giây. |
| A/B và tài nguyên cũ | Snapshot toàn bộ tài nguyên ngoài hai ID C mới trước/sau khớp. Hash nguồn Dương khớp. |

Phép thử HTTP chậm dùng proxy local tạm thời giữ một request 7 giây rồi chuyển tiếp tới BaSyx thật. Client test cho timeout 12 giây để quan sát request còn chờ qua mốc 5 giây. Đây là trễ được chủ động chèn vào đường HTTP C, không phải đo độ trễ tự nhiên của BaSyx hoặc chỉnh timeout production. Proxy và MQTT client đã đóng sau lượt thử.

Đọc `http.jsonl` để xem request/response, `receiver.jsonl` để xem thời điểm phát hiện stale, `writes.jsonl` để xem đối soát, `slow-http.jsonl` để xem thời điểm chèn/kết thúc trễ, `unrelated-before.json` và `unrelated-after.json` để đối chiếu tài nguyên khác.

Các phép thử mẫu sai thứ tự hợp lệ, retained cũ, replay session và chu kỳ 1 giây được ghi riêng ở bước 2. Lượt này không cộng gộp số liệu với bước 2 hoặc các lượt A/B.

### Lượt chạy qua task thông thường

Thư mục [adapter-task-check-20261120-011628](evidence/adapter-task-check-20261120-011628/verification.json).

Đã chạy đúng lệnh task 13, task 14, task 11 và task 12. Có ít nhất ba đối soát thành công, dừng tiến trình simulator gây stale, restart simulator có ít nhất ba đối soát mới trong khi adapter tiếp tục chạy. Chạy adapter trùng bị từ chối; receiver-only và adapter không được chạy đồng thời qua task. Các tiến trình lượt thử đã thoát; tài nguyên ngoài C mới trước/sau khớp.

UI của C chưa được xác minh bằng ảnh trong bước này. A/B được giữ idle khi so snapshot để xác định không có tác động từ C; chưa chạy benchmark A/B/C đồng thời. Mã A/B và 115 file bằng chứng gốc vẫn khớp kiểm tra hash.

## Giới hạn còn lại

- Bộ lọc timestamp đang dành cho simulator cùng máy. ESP32 cần đồng bộ thời gian và kiểm tra giao thức payload trước khi áp dụng.
- Chưa có firmware, điều khiển 28BYJ-48, cảm biến, dashboard hoặc thử bảo mật end-to-end.
- Chưa thử crash/power loss giữa lúc nhận mẫu và lưu checkpoint. Không xem checkpoint là giao dịch bền vững.
- Nếu adapter dừng hoặc BaSyx lỗi, cờ Freshness đã lưu có thể cũ. Tuổi LastReceivedAt vẫn cần được đánh giá tại nơi sử dụng dữ liệu.
- Các thời gian trên là kết quả của lượt hữu hạn trên máy hiện tại, không phải cam kết thời gian thực.
