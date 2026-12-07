---
title: "Motor C — Ghi chú MQTT, BaSyx và freshness"
date: 2026-11-21
tags: [IIoT, AAS, MQTT, MotorC, hoc-code]
---

# Motor C — Ghi chú học và ngữ cảnh tiếp tục

Tổng hợp ngày 21/11/2026 từ phiên học, đọc lại mã và bằng chứng có sẵn. Không chạy lại thử nghiệm hoặc thay đổi mã trong lần tổng hợp này. Các kết quả bên dưới thuộc từng lượt riêng, không cộng gộp.

Tài liệu A/B giữ riêng: [Ghi chú học A/B](IIoT_AAS_Ghi_chu_hoc_code_2026-11-19.md). Tài liệu gửi nhóm: [CHU_THICH_SLIDE_GUI_DUONG.md](../CHU_THICH_SLIDE_GUI_DUONG.md); ghi chú này không thay thế hay tự cập nhật tài liệu gửi Dương.

## 1. Mục tiêu và phạm vi hiện tại

Thêm một nguồn mô phỏng motor bước, truyền dữ liệu qua MQTT vào mô hình AAS riêng trên BaSyx thật. AAS (Asset Administration Shell) là mô hình số mô tả tài sản; Submodel nhóm các thông tin liên quan, mỗi Property giữ một thuộc tính.

```mermaid
flowchart LR
  S[Simulator C] -->|MQTT state| B[Broker local]
  B --> R[Receiver và bộ lọc mẫu]
  R --> T[Trạng thái mẫu mới nhất]
  W[Watchdog theo dõi timeout] --> T
  T --> H[Worker HTTP: PATCH rồi GET]
  H --> A[BaSyx thật: Submodel C]
  A --> U[AAS Viewer]
```

Broker là máy chủ chuyển thông điệp giữa bên phát và bên đăng ký nhận. Adapter nhận mẫu, kiểm tính hợp lệ/độ mới, ánh xạ sang Property và ghi BaSyx. UI đọc BaSyx, không trực tiếp đọc simulator. Trong mốc này chỉ có đường dữ liệu đi lên; chưa có đường lệnh điều khiển motor.

**Đã kiểm chứng:** MQTT local, bộ lọc mẫu, watchdog, ghi/đối soát BaSyx, mất nguồn mô phỏng và phục hồi. **Chưa kiểm chứng bằng ảnh trong hồ sơ C:** UI Motor C, đặc biệt cập nhật liên tục. Không dùng ảnh UI A/B để thay bằng chứng UI C.

## 2. Đường dẫn, ID và môi trường

- Workspace: `C:\Users\Admin\Documents\ChatGPT\IoT\AAS_Demo_Workspace`.
- Mã mở rộng: thư mục `motor_c` của workspace.
- Python đã dùng: `C:\Users\Admin\IIoT_AAS_Demo\.venv312\Scripts\python.exe` (3.12.10).
- MQTT: `127.0.0.1:1883`; topic `university/aas-demo/motor-c-stepper/v1/state`.
- BaSyx API: `http://127.0.0.1:8082`; Viewer: `http://127.0.0.1:3000/aasviewer`.
- AAS: `urn:university:aas-demo:shell:motor-c-stepper`, tên `MotorCStepperAAS`.
- Submodel: `urn:university:aas-demo:submodel:motor-c-stepper:telemetry`, tên `StepControlTelemetry`.

Motor C cũ có tiền tố `urn:iiot-demo:...` là tài nguyên khác, không phải đích ghi nhánh mới. Kiểm thử đã GET thấy ID mới chưa có trước khi tạo.

Broker hiện dùng container `motorc_mqtt-broker-1`; broker cũ được giữ dừng dự phòng. Image giữ nguyên: `sha256:75d6662dee52c947dc9dd9c29f1d8d7ffef78ddaf38001caa09755681e8bbc98`. Cổng chỉ bind loopback, chưa cho ESP32 kết nối Wi-Fi. Cấu hình local cho phép anonymous, không phải kết quả kiểm thử bảo mật đầu cuối. Xem [khôi phục broker](../motor_c/KHOI_PHUC_BROKER.md); bản sao lưu riêng có thể chứa dữ liệu xác thực, không đưa vào gói chia sẻ.

## 3. Bản đồ mã nguồn

| File và hàm/lớp | Vai trò |
|---|---|
| [telemetry.py](../motor_c/telemetry.py): `make_sample()`, `run_simulator()` | Tạo payload, phiên mới mỗi lần chạy, phát khoảng một giây/mẫu. |
| `telemetry.py`: `Receiver.on_message()` | Giải mã JSON, gọi bộ lọc, ghi sự kiện accepted/rejected vào hàng đợi. |
| `telemetry.py`: `Receiver.watch()` | Thread riêng kiểm timeout khoảng mỗi 50 ms. |
| [freshness.py](../motor_c/freshness.py): `validate()` | Kiểm schema, kiểu, giá trị và timestamp. |
| `FreshnessTracker.accept()` | Chấp nhận mẫu mới hoặc từ chối mẫu trùng/cũ/sai thứ tự. |
| `FreshnessTracker.tick()`, `snapshot()`, `save()` | Đổi stale, lấy bản chụp trạng thái, lưu checkpoint. |
| [adapter_c.py](../motor_c/adapter_c.py): `Adapter.start()` | Kiểm metadata BaSyx, mở receiver, thread ghi sự kiện và thread HTTP. |
| `record_events()`, `write_latest()` | Lưu log/checkpoint; PATCH trạng thái mới nhất rồi GET đối soát. |
| [basyx_c.py](../motor_c/basyx_c.py): `models()`, `bootstrap()` | Định nghĩa mô hình, kiểm tài nguyên có sẵn trước khi tạo tài nguyên thiếu. |
| `values_for()`, `verify_values()`, `API.request()` | Ánh xạ, kiểm kiểu/giá trị đọc lại, giới hạn thao tác ghi vào mô hình C. |
| [run_c.py](../motor_c/run_c.py) | Launcher: kiểm broker, chống chạy trùng, quản lý/dừng đúng tiến trình C. |
| [mqtt_local_check.py](../motor_c/mqtt_local_check.py): `Probe` | Kết nối MQTT; kiểm thử vận chuyển payload biết trước. |

Mã C là phần mở rộng riêng; không gán nó cho mã nguồn A/B Dương cung cấp. Phần người học đã thực hành gồm chạy task, quan sát log, mất nguồn/phục hồi và giải thích ý nghĩa dữ liệu/freshness.

## 4. Payload và ý nghĩa các Property

Trích `make_sample()`:

```python
'setpoint_speed_rpm': 5.0, 'controller_state': 'stepping',
'direction': 'forward', 'commanded_steps': sequence * 20
```

Đầu vào là phiên, thời điểm bắt đầu phiên và số thứ tự. Đầu ra là JSON gồm schema_version=1, source_kind=simulator, session_id, session_started_at, sequence, sampled_at và bốn trường trên.

**5 rpm là tốc độ đặt**, không phải tốc độ đo trên trục. `stepping` mô tả trạng thái bộ điều khiển mô phỏng. `CommandedSteps=120` không chứng minh trục thực tế đã đi 120 bước: motor thật có thể kẹt hoặc mất bước. Công thức tăng 20 bước/mẫu hiện chỉ minh họa telemetry, chưa hiệu chuẩn theo 28BYJ-48 hay quy đổi nhất quán với 5 rpm.

| Property | Kiểu | Ý nghĩa |
|---|---|---|
| SourceKind | string | simulator |
| SetpointSpeedRPM | double | Tốc độ đặt, rpm |
| ControllerState | string | idle/stepping của bộ điều khiển |
| Direction | string | forward/reverse được đặt |
| CommandedSteps | integer | Số bước lệnh mô phỏng trong phiên |
| SessionId | string | Định danh phiên nguồn |
| Sequence | integer | Thứ tự mẫu trong phiên |
| SessionStartedAt | dateTime | Thời điểm nguồn bắt đầu phiên |
| SampledAt | dateTime | Thời điểm nguồn tạo mẫu |
| LastReceivedAt | dateTime | Thời điểm adapter nhận mẫu hợp lệ mới nhất |
| Freshness | string | waiting/fresh/stale |
| HasSample | boolean | Đã có mẫu hay chưa |
| StaleAfterSeconds | double | Ngưỡng 5 giây |

BaSyx dùng các kiểu với tiền tố `xs:` tương ứng. Giá trị số 0/timestamp epoch khởi tạo đi cùng HasSample=false là chỗ giữ ban đầu, không phải số đo. Không có nhiệt độ/dòng điện giả gắn nhãn số đo thật.

## 5. Freshness: mới về thời gian, không chỉ đọc được

Freshness là độ mới của mẫu. Watchdog là bộ theo dõi thời hạn nhận mẫu. Trong mã:

```python
if self.quality == 'fresh' and time.monotonic() - self.last_mono >= STALE_SECONDS:
    self.quality = 'stale'
```

Đồng hồ monotonic đo khoảng thời gian nội bộ; timestamp UTC phục vụ ghi nhận/đối chiếu. Chỉ mẫu được `accept()` chấp nhận mới cập nhật `last_mono` và `LastReceivedAt`. GET, đọc checkpoint, mẫu bị từ chối không gia hạn.

Quy tắc thực tế:

- Schema đúng; sequence là integer từ 1; commanded_steps integer không âm; tốc độ đặt hữu hạn, không âm; các trạng thái thuộc danh sách cho phép.
- Mẫu quá 2 giây tuổi hoặc hơn 0,5 giây trong tương lai bị từ chối. Đây là kiểm timestamp nguồn, khác ngưỡng mất mẫu 5 giây.
- Cùng session: sequence và thời điểm mẫu phải tăng; thông tin bắt đầu phiên không đổi.
- Khác session: thời điểm bắt đầu và thời điểm mẫu phải mới hơn; phiên đã bị thay thế không được quay lại. Đổi tên session tùy ý chưa đủ để được nhận.
- Mọi thông điệp có cờ retained bị từ chối trong cơ chế hiện tại. Retained là mẫu broker giữ để gửi cho bên đăng ký sau; việc vừa nhận lại không chứng minh mẫu vừa được tạo.
- Khởi động lại từ checkpoint giữ mẫu/thời điểm cũ nhưng đặt stale, không tự làm mới.

### Ví dụ minh họa đã học — không phải số đo kiểm thử

1. Mẫu mới nhận tại giây 0; mẫu trùng đến giây 3: stale khoảng giây **5**, không phải 6 hoặc 8.
2. Mẫu hợp lệ mới nhận tại giây 3: stale khoảng giây **8** nếu sau đó im lặng.
3. S1 đã tới sequence=100; S2 mới bắt đầu sequence=1: không loại chỉ vì 1 nhỏ hơn 100; vẫn phải kiểm điều kiện phiên/thời gian.
4. PATCH chậm 7 giây: watchdog vẫn phát hiện stale khoảng mốc 5 giây từ lần nhận hợp lệ cuối. Ghi stale lên server có thể chậm hơn.

`LastReceivedAt=10:00:00`, giờ hiện tại 10:00:06, ngưỡng 5 giây: dữ liệu đã cũ dù cờ lưu trên BaSyx còn fresh. So giờ giữa các máy cần đồng bộ thời gian; chưa giải quyết ESP32 trong mốc này.

**Mẫu nào?** Xem session/sequence. **Cũ bao lâu?** Xem LastReceivedAt. **Diễn biến trước đó?** Xem log. Một timestamp hoặc ID không tự tạo lịch sử.

## 6. PATCH/GET và giới hạn

Trích `write_latest()`:

```python
state = self.receiver.tracker.snapshot()
expected = values_for(state)
status, _ = self.api.request('PATCH', SM_PATH+'/$value', expected)
actual = verify_values(self.api.get(SM_PATH), expected)
```

Worker gửi toàn bộ 13 giá trị trong một PATCH rồi GET Submodel kiểm ID, metadata, kiểu và giá trị. Số thực dùng sai số tuyệt đối 1e-9; thời điểm sai tối đa một microsecond. Chưa kiểm tính giao dịch nguyên tử của server hay nhiều writer ghi đồng thời.

HTTP thực hiện ngoài khóa tracker nên không chặn watchdog. Timeout production là 4 giây/request. Lỗi được ghi log, worker chờ ngắn rồi thử lại trạng thái mới nhất. Nếu nhận nhanh hơn ghi, mẫu trung gian có thể chỉ xuất hiện trong log nhận: đây là lưu trạng thái hiện thời trên BaSyx, chưa phải kho lịch sử mọi mẫu.

`verified` nghĩa là dữ liệu gửi được đọc lại khớp. Không chứng minh chuyển động thật, đúng cảm biến, hoặc mọi ánh xạ đều đúng về ý nghĩa. Nếu cùng ghi/đọc nhầm một đích, vẫn có thể khớp; phải kiểm độc lập ID và payload biết trước. GET lại giá trị cũ không có nghĩa vừa nhận mẫu nguồn.

Nếu tắt adapter khi cờ đang fresh, BaSyx có thể giữ fresh. UI hiện chưa tự tính tuổi/đổi màu cảnh báo. Phân biệt thời điểm watchdog phát hiện với thời điểm server lưu và người xem đọc được stale.

## 7. Bằng chứng — tách riêng từng lượt

Các liên kết dẫn tới hồ sơ có sẵn, không phải kết quả chạy ngày viết ghi chú.

| Lượt | Kết quả và giới hạn |
|---|---|
| [MQTT task 09 của người dùng](../motor_c/evidence/mqtt-local-20261120-004918-60e136699e/) | Kiểm vận chuyển payload biết trước, trùng, sai thứ tự, retained. PASS transport không đồng nghĩa đã lọc freshness. |
| [Freshness độc lập](../motor_c/evidence/freshness-20261120-005259-a2d5c54a/verification.json) | Chu kỳ kiểm đo 1 giây; trùng/sai thứ tự/hết tuổi/retained/phiên cũ không gia hạn; checkpoint không gia hạn; session mới phục hồi. Stale 5,047 giây khi worker giả bị chặn. Không truy cập BaSyx, không phải phép thử HTTP chậm thật. |
| [BaSyx tích hợp và HTTP chậm](../motor_c/evidence/basyx-c-test-20261120-011430-5e220ec3/verification.json) | Đúng ID/metadata; payload 7,5 rpm đặt, reverse, 1234 bước lệnh; stale; 3 mẫu phục hồi không restart adapter. Tài nguyên ngoài C và mã Dương không đổi. |
| [Task thông thường](../motor_c/evidence/adapter-task-check-20261120-011628/verification.json) | Chống adapter trùng, xung đột receiver/adapter; mất nguồn/phục hồi; tài nguyên ngoài C không đổi; tiến trình thử thoát. |
| [Lượt người dùng](../motor_c/evidence/adapter-c-20261120-181734-700f1ab6/) | Đếm lại log: 125 accepted, 2 sự kiện stale, 126 verified, không có write_error. Đây là số mẫu nhận và số lần ghi khác loại; không coi 126 là 126 mẫu nguồn. |

Trong lượt HTTP chậm, proxy tạm giữ một request 7 giây trước khi chuyển tới BaSyx thật; timeout client kiểm thử 12 giây, không đổi timeout production:

| Request bị giữ | Watchdog phát hiện stale | GET xác nhận stale trên BaSyx |
|---|---:|---:|
| PATCH | 5,016 giây | 8,922 giây |
| GET | 5,031 giây | 9,000 giây |

Đây là kết quả hữu hạn có gây trễ chủ động, không phải cam kết thời gian thực. Tra `receiver.jsonl` cho accepted/rejected/stale; `writes.jsonl` cho expected/observed; `http.jsonl` cho request/response; `slow-http.jsonl` cho trễ; `unrelated-before.json` và `unrelated-after.json` cho tài nguyên khác. A/B giữ idle trong phép so snapshot; chưa chứng minh hiệu năng khi A/B/C cùng tải lâu dài.

## 8. Những điểm đã học và cần củng cố

| Câu trả lời/ý ban đầu | Cách hiểu cần giữ |
|---|---|
| “Tốc độ đặt” | Đúng: SetpointSpeedRPM không phải tốc độ trục đo được. |
| “Không thể kết luận như thế” về bước thực tế | Đúng: số bước lệnh chưa chứng minh cơ khí di chuyển. |
| Cho rằng mẫu trùng có thể gia hạn | Mẫu trùng không cập nhật LastReceivedAt; chỉ mẫu hợp lệ mới gia hạn. |
| Đoán stale giây 6 | Ví dụ mẫu cuối giây 0, ngưỡng 5: khoảng giây 5. |
| Trả lời giây 8 khi mẫu mới ở giây 3 | Đúng với ngưỡng 5 giây. |
| “S2 là phiên mới nên tính lại” | Đúng về sequence theo phiên, nhưng phiên mới vẫn phải qua kiểm thời gian và chống quay về phiên cũ. |
| “Watchdog chạy riêng… mốc 5s” | Đúng về phát hiện nội bộ; không bảo đảm BaSyx đã lưu stale tại đúng mốc đó. |
| “Timestamp… lịch sử… ID + Session” | Đúng hướng; tên cần nhớ là LastReceivedAt. Lịch sử nằm ở log riêng; session/sequence giúp nhận diện mẫu, không thay timestamp. |

Chưa kiểm tra mức độ tự viết/giải thích toàn bộ callback MQTT, thread/lock, thư viện mạng, firmware hoặc bảo mật của người học. Không coi các mục đó đã học xong chỉ vì chương trình chạy được.

## 9. Tự demo và lời giải thích ngắn

Đây là hướng dẫn chạy lại, **không được thực thi trong lần tổng hợp**. Xem chi tiết [bước 3](../motor_c/BUOC_03_ADAPTER_BASYX.md).

1. Docker Engine và BaSyx sẵn sàng; task 02 dùng container BaSyx hiện có khi cần.
2. Task 13 kiểm mô hình C; chỉ tạo tài nguyên thiếu sau kiểm metadata.
3. Task 14 mở adapter, chờ READY. Không chạy task 10 đồng thời vì task 14 đã có receiver.
4. Task 11 mở simulator. Quan sát accepted rồi basyx_verified.
5. Task 06 mở Viewer, chọn đúng MotorCStepperAAS → StepControlTelemetry. Việc cần bổ sung là ảnh/log cùng mẫu để xác minh UI C.
6. Ctrl+C riêng simulator; giữ adapter; quan sát stale, giữ mẫu cuối và LastReceivedAt. Chạy lại task 11 để thấy session mới và cập nhật tiếp.
7. Muốn lưu kết thúc stale: dừng simulator, chờ stale đã ghi/đối soát, rồi task 12 dừng C. Task 08 dành A/B; task 12 giữ broker/BaSyx.

Lời trình bày khoảng một phút:

> Nhánh C mô phỏng bộ điều khiển motor bước, phát dữ liệu qua MQTT khoảng mỗi giây. Broker chuyển mẫu cho adapter. Adapter kiểm kiểu, phiên, số thứ tự và thời gian, rồi ánh xạ vào Submodel riêng trên BaSyx. Tốc độ hiện tại là tốc độ đặt, số bước là số bước lệnh, chưa phải số đo chuyển động thật. Sau khi ghi, adapter GET lại để đối chiếu ID, kiểu và giá trị. Nếu quá năm giây không nhận mẫu hợp lệ mới, watchdog đánh dấu dữ liệu cũ. Mẫu trùng hoặc đọc lại BaSyx không gia hạn thời gian này. Khi nguồn trở lại với phiên hợp lệ, adapter tiếp tục cập nhật. HTTP chậm không chặn việc phát hiện stale, nhưng cờ trên BaSyx có thể cập nhật muộn; vì vậy cần xem thêm LastReceivedAt.

Hỏi nhanh để tự ôn:

- **MQTT nhận được là dữ liệu mới?** Không; có thể là trùng, sai thứ tự hoặc retained cũ.
- **Stale nghĩa motor dừng?** Không; chỉ biết quá hạn nhận mẫu hợp lệ.
- **Fresh nghĩa motor quay đúng tốc độ?** Không; chỉ nói độ mới, không nói chất lượng đo/chuyển động.
- **GET khớp chứng minh gì?** Giá trị gửi được lưu/đọc lại khớp theo kiểm tra; không xác nhận vật lý.
- **Vì sao phiên mới sequence=1 vẫn nhận?** Thứ tự theo phiên, kèm điều kiện thời gian/phiên mới.
- **BaSyx fresh nhưng dữ liệu đã cũ?** Có, nếu cập nhật chậm hoặc adapter ngừng; kiểm LastReceivedAt.

## 10. Điểm dừng và hướng tiếp theo chưa triển khai

Đã có nhánh mô phỏng C độc lập, broker local tái sử dụng image, mô hình riêng, freshness, task và bằng chứng. Bản A/B và tài liệu đã nghiệm thu giữ riêng.

Ưu tiên có thể chọn ở phiên sau: xác minh UI C đúng mẫu; củng cố giải thích code; rồi khảo sát chuyển nguồn sang phần cứng. Chưa tự triển khai các bước này.

Chưa có firmware ESP32-C3 + 28BYJ-48, kiểm driver/nguồn/đấu dây, hiệu chuẩn bước/vòng, đồng bộ thời gian thiết bị, số đo tốc độ/vị trí thật, dashboard, kho lịch sử, đường lệnh điều khiển tách riêng, cảm biến liên động, kiểm bảo mật đầu cuối, benchmark lâu dài hay kiểm crash giữa nhận và lưu checkpoint. Broker loopback không phục vụ Wi-Fi. Bộ lọc timestamp/session không phải cơ chế xác thực chống nguồn giả mạo.

## Ngữ cảnh để tiếp tục ở phiên chat mới

Tôi đang làm bài IIoT AAS nhóm với Dương. Bản A/B do Dương cung cấp đã kiểm thử và có ghi chú học riêng; giữ nguyên nguồn và bằng chứng. Workspace là `C:\Users\Admin\Documents\ChatGPT\IoT\AAS_Demo_Workspace`, file mở `AAS-Demo.code-workspace`. Đọc ghi chú này và tài liệu `motor_c/BUOC_03_ADAPTER_BASYX.md` trước khi tiếp tục.

Nhánh Motor C đã có simulator → MQTT local → adapter → BaSyx thật. Mã tại `motor_c`; Python dùng `C:\Users\Admin\IIoT_AAS_Demo\.venv312\Scripts\python.exe`. Broker hiện có `motorc_mqtt-broker-1`, chỉ 127.0.0.1:1883, giữ image và backup cũ, không pull/recreate. ID Submodel mới `urn:university:aas-demo:submodel:motor-c-stepper:telemetry`; không chạm Motor C cũ `urn:iiot-demo:...`.

Task 13 kiểm/tạo mô hình, 14 adapter, 11 simulator, 12 dừng C; 10 receiver-only không chạy cùng 14. Task đã biết tự kiểm/start đúng broker hiện có. Không giả định các dịch vụ đang chạy ở phiên mới; kiểm thực tế trước thao tác cần chúng.

Đã có test payload biết trước, lọc trùng/sai thứ tự/retained/phiên cũ, stale 5 giây, nguồn phục hồi, HTTP chậm không chặn watchdog. Xem bảng bằng chứng trong ghi chú, không cộng lẫn các lượt. UI C chưa có ảnh đối soát trong hồ sơ; phần cứng, bảo mật, dashboard và lệnh điều khiển chưa làm.

Tôi vừa học ý nghĩa tốc độ đặt/số bước lệnh, session/sequence, freshness, watchdog và LastReceivedAt. Cần củng cố tên Property LastReceivedAt; timestamp không tự tạo lịch sử. Hãy dạy mỗi lượt một phần, chỉ rõ file/hàm, hỏi một câu và chờ tôi trả lời. Chưa coi tôi đã hiểu toàn bộ thread/lock/MQTT hay firmware. Trước khi mở rộng, cùng tôi chọn bước tiếp theo; không tự chạy thử hay sửa mã chỉ để ôn bài. Giữ riêng ghi chú học và `CHU_THICH_SLIDE_GUI_DUONG.md` dành gửi nhóm.
