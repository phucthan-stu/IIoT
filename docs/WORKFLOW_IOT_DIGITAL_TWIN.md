# Workflow hệ thống IIoT và Digital Twin

> Phạm vi: tích hợp nguồn Modbus TCP, OPC UA và C mô phỏng/phần cứng; giám sát, điều khiển hai chiều và đối chiếu mô hình bộ điều khiển. Tài liệu mô tả phiên bản mã nguồn hiện hành.

## 1. Mục tiêu và đối tượng

Hệ thống chuẩn hóa dữ liệu từ nhiều giao thức, cập nhật hồ sơ số **AAS — Asset Administration Shell** trên **Eclipse BaSyx**, rồi cung cấp dashboard giám sát và điều khiển.

| Nguồn | Thiết bị / chương trình | Dữ liệu |
| --- | --- | --- |
| Motor A | Python mô phỏng, Modbus TCP | Nhiệt độ, tốc độ, dòng điện, trạng thái |
| Motor B | Python mô phỏng, OPC UA | Các thông số tương tự A; nhiệt độ nguồn dùng Kelvin |
| C mô phỏng | Bộ điều khiển motor và DHT giả lập bằng Python | Trạng thái, hướng, bước lệnh, nhiệt độ/độ ẩm giả lập |
| C phần cứng | ESP32-C3 + ULN2003 + 28BYJ-48 + DHT11 | Phản hồi bộ điều khiển và nhiệt độ/độ ẩm không khí |

**C là đối tượng chính cho phần Digital Twin.** A/B minh họa khả năng tích hợp đa giao thức. Không thay phần cứng hoặc firmware khi chuyển giữa hai chế độ C hiện có.

## 2. Kiến trúc giám sát

```mermaid
flowchart LR
    A["Motor A mô phỏng"] -->|Modbus TCP| GAB["Gateway A/B"]
    B["Motor B mô phỏng"] -->|OPC UA| GAB
    CS["C mô phỏng bằng Python"] --> GC["Gateway C theo chế độ"]
    CH["ESP32 + step motor + DHT11"] -->|USB Serial| GC
    GAB -->|MQTT telemetry| M["MQTT broker · 1885"]
    GC -->|MQTT telemetry| M
    M -->|Subscribe telemetry| AD["AAS adapter"]
    AD -->|HTTP PATCH / GET| BAS["BaSyx · hồ sơ AAS"]
    AD -->|MQTT snapshot sau đối soát| M
    M -->|Subscribe snapshot| D["Dashboard server · 8090"]
    D -->|HTTP| W["Trình duyệt"]
```

Hai nhánh C là hai lựa chọn nguồn; dashboard chỉ sử dụng chế độ đã chọn khi khởi động.

| Thành phần | Trách nhiệm |
| --- | --- |
| Gateway | Đọc nguồn, chuẩn hóa và publish telemetry; gateway C tiếp nhận F/R/S |
| MQTT broker | Phân phối dữ liệu/lệnh theo topic; xác thực và kiểm soát quyền truy cập |
| AAS adapter | Kiểm tra mẫu, ánh xạ thuộc tính, ghi BaSyx và đọc lại xác nhận |
| BaSyx | Lưu và cung cấp hồ sơ AAS cùng trạng thái nguồn đã cập nhật |
| Dashboard | Nhận snapshot đã đối soát, hiển thị, lưu lịch sử/CSV và gửi lệnh sau đăng nhập |

## 3. Luồng cập nhật dữ liệu

1. **Thu thập:** gateway đọc A/B qua Modbus/OPC UA hoặc nhận C qua nguồn mô phỏng/Serial.
2. **Chuẩn hóa:** đổi hệ số thanh ghi, Kelvin → °C; thống nhất tên thuộc tính và đơn vị.
3. **Truyền MQTT:** telemetry mang thiết bị, phiên nguồn, sequence và thời điểm đọc. Adapter loại mẫu sai, trùng hoặc quá hạn.
4. **Cập nhật AAS:** adapter gọi HTTP `PATCH`, sau đó `GET` để đối soát giá trị. Bản tin đến broker chưa đồng nghĩa AAS đã được cập nhật.
5. **Hiển thị:** chỉ sau khi đối soát khớp, adapter gửi snapshot xác nhận qua MQTT cho dashboard. Lỗi cập nhật được hiển thị là không khả dụng.

**MQTT** là kênh trao đổi chung giữa các tiến trình. **HTTP** là giao diện đọc/ghi BaSyx và giao tiếp trình duyệt; hai giao thức bổ sung cho nhau.

## 4. Luồng điều khiển C và phản hồi

```text
Người vận hành đăng nhập → Dashboard → MQTT command → Gateway C
                                                       │
                         ┌─────────────────────────────┴──────────────────┐
                         ↓                                                ↓
                  Nguồn C mô phỏng                              Serial → ESP32
                         └───────── Chỉ tới chế độ đã chọn ────────────────┘

Gateway → MQTT command-result → Dashboard
Nguồn C → telemetry → AAS adapter → BaSyx → snapshot đối soát → Dashboard
```

| Lệnh | Hành vi nguồn C |
| --- | --- |
| `F` | Phát lệnh thuận 512 bước |
| `R` | Phát lệnh ngược 512 bước; thay chuyển động đang thực hiện |
| `S` | Dừng và nhả cuộn dây thật/ảo |

Lệnh có ID, phiên C đích và hạn dùng tối đa 1 giây. Gateway kiểm tra, chống xử lý lặp trong bộ nhớ và không tự gửi lại lệnh lỗi.

**Phân biệt hai phản hồi:** `sent` xác nhận gateway đã ghi lệnh tới nguồn; telemetry tiếp theo cho biết trạng thái bộ điều khiển. Với phần cứng, `sent` không phải xác nhận motor đã quay đúng.

## 5. Mapping mô phỏng và phần cứng

| Nội dung | Chế độ `sim` | Chế độ `serial` |
| --- | --- | --- |
| Nguồn | Phần mềm; không mở COM | ESP32 qua USB Serial |
| Schema và lệnh | Cùng cấu trúc telemetry, F/R/S | Cùng cấu trúc telemetry, F/R/S |
| Topic root | `iiot/v1/motor-c-sim` | `iiot/v1/motor-c` |
| Snapshot C / môi trường | `C_SIM` / `DHT_SIM` | `C` / `DHT` |
| AAS, lịch sử và CSV | Tách riêng, gắn nhãn mô phỏng | Tách riêng, gắn nhãn phần cứng |

Nhờ cùng giao diện, có thể kiểm tra workflow bằng mô phỏng trước, rồi thay nguồn bằng phần cứng. Dữ liệu giả lập không ghi đè hồ sơ C thật; lệnh không được phát đồng thời tới cả hai nguồn.

## 6. Vai trò Digital Twin và giới hạn

Gateway duy trì **mô hình bộ điều khiển lý tưởng: 512 bước/lệnh, 4 ms/bước**. Mô hình khởi tạo từ telemetry đầu phiên, sau đó tiến triển theo lệnh đã xử lý thành công. Dashboard đối chiếu:

| Mô hình dự kiến | Phản hồi nguồn |
| --- | --- |
| Trạng thái, hướng, bước đã phát, bước còn lại | C mô phỏng hoặc bộ điều khiển ESP32 |

Phạm vi hiện tại là **nguyên mẫu hồ sơ số, điều khiển hai chiều và mô hình tham chiếu bộ điều khiển**:

- Không có encoder: bộ đếm bước không xác nhận góc quay, tốc độ trục hoặc mất bước cơ khí.
- Chênh lệch dự kiến/phản hồi có thể do lịch firmware và độ trễ Serial; không tự kết luận hỏng motor.
- DHT11 đo không khí, không đo nhiệt độ cuộn dây. Dữ liệu DHT giả lập được gắn nhãn riêng.
- Prediction nằm trong snapshot MQTT; AAS lưu telemetry nguồn. Chưa có mô hình vật lý hoặc dự đoán hỏng hóc.

## 7. Độ mới, quyền truy cập và kiểm chứng

| Cơ chế | Hành vi |
| --- | --- |
| Freshness | A/B/C: 3 giây; DHT: 6 giây và phụ thuộc transport C |
| Mất nguồn/broker/adapter | Dữ liệu chuyển `stale`; heartbeat không gia hạn tuổi mẫu nguồn |
| MQTT | QoS 1, `retain=false`; có tài khoản và ACL theo vai trò |
| Dashboard | Người xem đọc dữ liệu; operator gửi lệnh và sửa ngưỡng sau đăng nhập |
| Phạm vi triển khai | Localhost; chưa triển khai TLS hoặc MQTT trực tiếp từ ESP32 qua Wi-Fi |

Đã kiểm tra bằng test offline và tích hợp MQTT–BaSyx trên stack riêng, gồm F/R/S, 512 bước, dừng giữa chừng, tách nguồn và reconnect. Nhánh Serial trong kiểm thử tích hợp dùng Serial giả; **chưa xác nhận trên board thật trong lượt triển khai này**.

## 8. Kịch bản thuyết trình ngắn

Phần bảo mật có [5 tình huống demo riêng](DEMO_BAO_MAT_5_TINH_HUONG.md), phân biệt mô hình theo báo cáo với cơ chế hiện có trong code.

1. **Giới thiệu:** ba nguồn khác giao thức được đưa về hồ sơ AAS chung.
2. **Giám sát:** chỉ ra luồng gateway → MQTT → adapter → BaSyx → snapshot dashboard.
3. **Demo C mô phỏng:** đăng nhập, gửi F/R/S, quan sát bảng dự kiến/phản hồi.
4. **Mapping phần cứng:** đổi sang nguồn Serial, giữ giao diện; giải thích topic/AAS tách riêng.
5. **Kết luận phạm vi:** hệ thống có dữ liệu và điều khiển hai chiều; phản hồi hiện là trạng thái bộ điều khiển, chưa phải đo chuyển động cơ khí.

**Tài liệu liên quan:** [Danh sách topic MQTT](MQTT_TOPICS.md) · [Hướng dẫn chạy](HUONG_DAN_CHAY_MO_PHONG_AB.md) · [Mật khẩu vận hành](HUONG_DAN_MAT_KHAU_VAN_HANH.md) · [Chi tiết MQTT và định danh AAS](../AAS_Demo_Workspace/docs/MQTT_ARCHITECTURE.md).
