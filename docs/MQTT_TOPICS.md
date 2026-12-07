# Topic MQTT sử dụng trong hệ thống

## 1. Quy ước chung

- **Broker vận hành:** `127.0.0.1:1885`; broker kiểm thử riêng dùng cổng `1886`.
- **Prefix:** `iiot/v1/`. `v1` là phiên bản quy ước bản tin của ứng dụng, không phải phiên bản giao thức MQTT.
- **Định dạng:** JSON, QoS 1, `retain=false`. Subscriber từ chối retained message và QoS khác 1.
- Topic phân biệt chữ hoa/thường: `twin/C_SIM` khác `twin/c_sim`.

Hệ thống có **14 topic cụ thể**, chia thành 4 nhóm: telemetry, snapshot AAS, lệnh và kết quả lệnh.

## 2. Danh sách topic và bên giao tiếp

### 2.1. Telemetry — gateway gửi dữ liệu nguồn

| Topic | Publisher | Subscriber | Nội dung |
| --- | --- | --- | --- |
| `iiot/v1/motor-a/telemetry` | Gateway A/B | AAS adapter | Dữ liệu A đọc qua Modbus, đã chuẩn hóa |
| `iiot/v1/motor-b/telemetry` | Gateway A/B | AAS adapter | Dữ liệu B đọc qua OPC UA, đã đổi Kelvin sang °C |
| `iiot/v1/motor-c/telemetry` | Gateway C Serial | AAS adapter | Telemetry ESP32/DHT11 và mô hình dự kiến |
| `iiot/v1/motor-c-sim/telemetry` | Gateway C mô phỏng | AAS adapter | Cùng cấu trúc với C thật, gắn nhãn giả lập |

### 2.2. Snapshot — adapter gửi dữ liệu sau đối soát AAS

| Topic | Publisher | Subscriber | Nguồn biểu diễn |
| --- | --- | --- | --- |
| `iiot/v1/twin/A` | AAS adapter | Dashboard | Motor A mô phỏng |
| `iiot/v1/twin/B` | AAS adapter | Dashboard | Motor B mô phỏng |
| `iiot/v1/twin/C` | AAS adapter | Dashboard chọn `serial` | Bộ điều khiển C thật |
| `iiot/v1/twin/DHT` | AAS adapter | Dashboard chọn `serial` | DHT11 thật |
| `iiot/v1/twin/C_SIM` | AAS adapter | Dashboard chọn `sim` | Bộ điều khiển C mô phỏng |
| `iiot/v1/twin/DHT_SIM` | AAS adapter | Dashboard chọn `sim` | Dữ liệu môi trường giả lập |

Adapter chỉ đánh dấu snapshot `aas_verified=true` sau khi HTTP `PATCH` và `GET` BaSyx đối soát khớp. Nếu cập nhật lỗi, snapshot mang `ok=false`, `aas_verified=false` và thông tin lỗi.

**Telemetry đến broker chưa đồng nghĩa hồ sơ AAS đã cập nhật.** Dashboard sử dụng nhóm snapshot thay vì hiển thị trực tiếp telemetry chưa đối soát.

### 2.3. Lệnh và kết quả — điều khiển C

| Topic | Publisher | Subscriber |
| --- | --- | --- |
| `iiot/v1/motor-c/command` | Dashboard sau đăng nhập operator | Gateway C Serial |
| `iiot/v1/motor-c/command-result` | Gateway C Serial | Dashboard chọn `serial` |
| `iiot/v1/motor-c-sim/command` | Dashboard sau đăng nhập operator | Gateway C mô phỏng |
| `iiot/v1/motor-c-sim/command-result` | Gateway C mô phỏng | Dashboard chọn `sim` |

Dashboard chỉ gửi lệnh tới chế độ đã chọn khi khởi động. C mô phỏng không gửi lệnh tới topic phần cứng.

## 3. Cấu trúc bản tin

Các ví dụ dưới là dữ liệu minh họa, không phải lệnh để publish trực tiếp. Timestamp cần phản ánh thời gian chạy thực tế.

### Telemetry A/B

Ví dụ trên `iiot/v1/motor-a/telemetry`:

```json
{
  "schema_version": 1,
  "device": "A",
  "session": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "sequence": 12,
  "sampled_at": 1800000000.0,
  "values": {
    "MotorTemperature": 65.5,
    "MotorSpeed": 1400.0,
    "MotorCurrent": 3.2,
    "OperatingState": true
  }
}
```

| Trường | Ý nghĩa |
| --- | --- |
| `schema_version` | Phiên bản schema, hiện là `1` |
| `device` | `A`, `B`, `C` hoặc `C_SIM`, phù hợp với topic |
| `session` | ID phiên nguồn, 32 ký tự hex |
| `sequence` | Thứ tự mẫu trong phiên; hỗ trợ loại mẫu trùng/cũ |
| `sampled_at` | Unix timestamp theo giây; A/B là lúc gateway đọc xong, C là lúc PC nhận dòng Serial/nguồn mô phỏng |
| `values` | Các thuộc tính chuẩn hóa của A/B: °C, rpm, A và boolean |

### Telemetry C

C thật và C mô phỏng giữ các trường nhận diện chung phía trên, nhưng dùng `envelope` thay cho `values`, đồng thời có `mode` và `prediction`:

| Trường | Nội dung chính |
| --- | --- |
| `mode` | `serial` hoặc `sim` |
| `envelope.source_kind` | `esp32_serial` hoặc `simulator` |
| `envelope.telemetry` | Trạng thái, hướng, bộ đếm bước, uptime, trạng thái cuộn dây và dữ liệu môi trường |
| `prediction` | Trạng thái/hướng/bước dự kiến của mô hình lý tưởng, kèm ID lệnh tham chiếu |

Adapter kiểm tra topic, mode và source kind khớp nhau trước khi cập nhật tracker/AAS. C mô phỏng và C thật có định danh AAS riêng.

### Snapshot AAS

| Trường | Ý nghĩa |
| --- | --- |
| `device` | `A`, `B`, `C`, `DHT`, `C_SIM` hoặc `DHT_SIM` |
| `session`, `sequence` | Phiên và thứ tự bản tin của adapter |
| `sampled_at` | Thời điểm adapter tạo snapshot/heartbeat, không phải thời điểm lấy mẫu cảm biến |
| `fresh_until` | Hạn độ mới của dữ liệu nguồn; heartbeat không gia hạn hạn này |
| `item.values` | Các giá trị nguồn đã ghi/đối soát AAS |
| `item.quality` | Trạng thái độ mới/chất lượng dữ liệu |
| `item.aas_verified` | Kết quả xác nhận cập nhật AAS |
| `item.comparison` | Đối chiếu dự kiến/phản hồi bộ điều khiển C, nếu có |

### Lệnh C và kết quả

Ví dụ lệnh trên `iiot/v1/motor-c-sim/command`:

```json
{
  "id": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
  "command": "f",
  "mode": "sim",
  "target_session": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "created_at": 1800000000.0,
  "expires_at": 1800000001.0
}
```

`command` nhận `f` (thuận 512 bước), `r` (ngược 512 bước) hoặc `s` (dừng). ID và phiên đích hỗ trợ chống lặp/chặn lệnh cho phiên cũ; hạn dùng tối đa 1 giây.

Kết quả trên `iiot/v1/motor-c-sim/command-result`:

```json
{
  "id": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
  "state": "sent",
  "mode": "sim",
  "target_session": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "command": "f"
}
```

| `state` | Ý nghĩa |
| --- | --- |
| `queued` | Đang chờ xử lý; trên dashboard có thể là yêu cầu vừa được đưa vào MQTT |
| `sent` | Đã ghi tới Serial thật hoặc đã áp dụng vào nguồn mô phỏng |
| `rejected` | Bị từ chối, ví dụ sai phiên/mode, chưa bật điều khiển hoặc đang có lệnh chờ |
| `expired` | Lệnh hết hạn |
| `cancelled` | Lệnh bị hủy/thay thế |
| `uncertain` | Lỗi ghi tới nguồn, chưa xác định kết quả |
| `unknown` | Dashboard chưa xác định kết quả; không phải xác nhận thực thi từ gateway |

QoS 1 có thể giao bản tin lặp; ứng dụng kiểm tra ID/phiên/sequence và không tự gửi lại lệnh lỗi. Chống lặp có giới hạn bộ nhớ, không phải bảo đảm thực thi đúng một lần vĩnh viễn. Với phần cứng, `sent` không xác nhận chuyển động cơ khí; trạng thái tiếp theo quay về qua telemetry.

## 4. Subscription và phân quyền

| Tài khoản | Quyền chính |
| --- | --- |
| `gateway_ab` | Publish hai topic telemetry A/B |
| `gateway_c` | Publish telemetry/kết quả và nhận lệnh cho hai namespace C |
| `aas_adapter` | Nhận `iiot/v1/+/telemetry`, publish `iiot/v1/twin/+` |
| `dashboard` | Nhận snapshot/kết quả, publish lệnh C |

`+` đại diện đúng một cấp topic. ACL cho phép nhóm topic theo vai trò; code dashboard vẫn chỉ subscribe và điều khiển nguồn C đang chọn. Không có topic riêng cho DHT đầu vào: dữ liệu DHT đi chung telemetry C, sau đó adapter tách thành snapshot/submodel môi trường.

BaSyx được cập nhật bằng **HTTP REST**, không tự subscribe các topic trên. Broker C lịch sử tại cổng 1883 và topic `university/aas-demo/...` thuộc nhánh cũ, không dùng cho workflow hiện hành.

## 5. Mã nguồn và tài liệu liên quan

- [Khai báo topic và MQTT client](../AAS_Demo_Workspace/mqtt_bus.py).
- [Profile C mô phỏng/phần cứng](../AAS_Demo_Workspace/c_profiles.py).
- [ACL của broker](../simulation/mqtt/acl).
- [Workflow thuyết trình](WORKFLOW_IOT_DIGITAL_TWIN.md) · [Hướng dẫn chạy](HUONG_DAN_CHAY_MO_PHONG_AB.md).
