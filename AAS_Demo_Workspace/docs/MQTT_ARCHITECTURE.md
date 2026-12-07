# MQTT chung cho A/B/C

## Luồng dữ liệu

```text
A Modbus TCP ─┐
B OPC UA ─────┼→ gateway → MQTT telemetry → AAS adapter → HTTP PATCH/GET → BaSyx
C USB Serial ┘                              │
                                            └→ MQTT snapshot đã đối soát → dashboard → HTTP → browser

browser → HTTP + operator auth → dashboard → MQTT command → gateway C → Serial → ESP32
                                            ↑ MQTT command-result ← gateway C
```

Broker mới bind `127.0.0.1:1885`, có tài khoản và ACL riêng cho gateway A/B, gateway C, adapter, dashboard. Broker C lịch sử tại 1883 và credentials cũ không bị thay đổi. Chưa có TLS hoặc Wi-Fi trực tiếp từ board.

## Topic

| Topic | Publisher | Subscriber |
| --- | --- | --- |
| `iiot/v1/motor-a/telemetry` | Gateway A/B | Adapter |
| `iiot/v1/motor-b/telemetry` | Gateway A/B | Adapter |
| `iiot/v1/motor-c/telemetry` | Gateway C | Adapter |
| `iiot/v1/twin/A`, `B`, `C`, `DHT` | Adapter | Dashboard |
| `iiot/v1/motor-c/command` | Dashboard sau đăng nhập operator | Gateway C |
| `iiot/v1/motor-c/command-result` | Gateway C | Dashboard |

Tất cả dùng QoS 1, `retain=false`, phiên MQTT sạch và tự subscribe lại sau reconnect. Subscriber từ chối retained và QoS khác 1. Hàng đợi có giới hạn; đây là trạng thái mới nhất, không đảm bảo lưu mọi mẫu.

Telemetry có schema, thiết bị, phiên, sequence, thời điểm đọc nguồn. A/B chứa dữ liệu chuẩn hóa; C chứa envelope Serial hiện có. Mẫu trùng, cũ, quá hạn hoặc sai schema bị từ chối. Chỉ snapshot đã PATCH và GET đối soát khớp mới có `aas_verified=true`; lỗi HTTP được gửi dưới dạng unavailable.

Heartbeat snapshot khoảng một giây/lần không gia hạn tuổi mẫu nguồn. A/B hết hạn sau 3 giây; C 3 giây; DHT 6 giây và phụ thuộc transport C. Mất broker hoặc heartbeat adapter làm dữ liệu stale dù AAS vẫn giữ giá trị cuối.

Lệnh có ID, phiên C đích và hạn dùng tối đa 1 giây. Gateway chống lặp trong bộ nhớ, kiểm tra phiên trước khi ghi Serial, không tự gửi lại lệnh lỗi. Phiên mới không nhận lệnh cho phiên cũ. `sent` không phải ACK firmware hay xác nhận cơ khí. Stop không phải dừng khẩn cấp phần cứng.

Mô hình AAS A/B vẫn có 4 thuộc tính; metadata freshness A/B nằm trong snapshot MQTT. Dashboard cũ có thể chạy với `--transport http`, khi đó không có freshness nguồn A/B và dùng HTTP bridge điều khiển cũ.

## Chạy và kiểm thử

Xem [hướng dẫn chạy](../../docs/HUONG_DAN_CHAY_MO_PHONG_AB.md). Dừng `aas_sync.py` và dashboard cũ trước khi chuyển.

Credentials tạo một lần bằng `prepare_mqtt.py`, nằm trong `simulation/.mqtt/` và không đưa lên Git. `mqtt_init` tạo password hash trong volume Mosquitto; client đọc credentials cùng bộ. Không xóa một nửa bộ credentials.

Offline, từ thư mục workspace:

```bash
../.venv/Scripts/python.exe -B -m unittest test_workspace test_mqtt_pipeline
```

Tích hợp chủ động, từ gốc repo:

```bash
./.venv/Scripts/python.exe -B AAS_Demo_Workspace/check_mqtt_integration.py --run
```

Test dùng project `iiot-mqtt-validation`, MQTT 1886, BaSyx 18082 và volume riêng. C dùng Serial giả, không mở COM. Cần simulator A/B đang chạy để đọc giao thức thật. Test dừng gateway/broker của chính nó để kiểm tra stale/reconnect; giữ volume test để tra cứu. Không thay đổi nguồn A/B, dashboard hiện có hoặc BaSyx tại 8082.
