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

## C mô phỏng và C phần cứng

Gateway C chọn `--mode sim` hoặc `--mode serial`. Dashboard chọn `--c-mode sim` (mặc định MQTT) hoặc `--c-mode serial`. Cùng schema telemetry, F/R/S và pipeline, nhưng định danh nguồn khác nhau:

| Thuộc tính | C mô phỏng | C phần cứng |
| --- | --- | --- |
| Nguồn | `SimulatedController` trên PC | Firmware ESP32 qua USB Serial |
| Topic root | `iiot/v1/motor-c-sim` | `iiot/v1/motor-c` |
| Snapshot | `twin/C_SIM`, `twin/DHT_SIM` | `twin/C`, `twin/DHT` |
| SourceKind | `simulator` | `esp32_serial` |
| SensorType | `DHT11_SIMULATED` | `DHT11` |
| Shell | `urn:university:aas-demo:shell:motor-c-stepper-simulation` | `urn:university:aas-demo:shell:motor-c-stepper-hardware` |
| Submodel motor | `urn:university:aas-demo:submodel:motor-c-stepper:simulated-telemetry` | `urn:university:aas-demo:submodel:motor-c-stepper:hardware-telemetry` |
| Submodel môi trường | `urn:university:aas-demo:submodel:motor-c-stepper:simulated-environment-telemetry` | `urn:university:aas-demo:submodel:motor-c-stepper:environment-telemetry` |

Adapter giữ tracker riêng cho hai nguồn và từ chối SourceKind/topic/mode không khớp. Dashboard chỉ subscribe và điều khiển chế độ đã chọn. Lịch sử thiết bị dùng khóa `C_SIM/DHT_SIM` hoặc `C/DHT`; CSV môi trường có `source_mode`. Bản ghi lịch sử trước khi bổ sung mode được coi là nguồn Serial. Nhật ký có thể chứa cả hai nguồn nhưng mang định danh nguồn/mode.

Mô phỏng không mở Serial và không publish vào topic phần cứng. F/R phát 512 bước lệnh với khoảng lý tưởng 4 ms/bước; S dừng và nhả cuộn dây ảo; DHT giả lập cập nhật mỗi 2,5 giây khi motor nghỉ. Các giá trị môi trường giả lập được gắn nhãn rõ, không phải số đo DHT11 thật.

## Mô hình dự kiến / phản hồi

`c_motor_model.py` mô tả bộ điều khiển lý tưởng. Gateway khởi tạo baseline từ telemetry đầu phiên, sau đó chỉ cập nhật mô hình theo lệnh đã được ghi thành công tới nguồn. Mỗi telemetry kèm prediction; adapter tạo bảng đối chiếu với cùng mẫu nguồn, chỉ gửi tới dashboard sau khi đối soát telemetry AAS thành công.

Dashboard hiển thị trạng thái, hướng, tổng bước đã phát và bước còn lại dự kiến so với phản hồi. Chưa có lệnh thì ghi baseline, dữ liệu stale/lỗi thì không kết luận đối chiếu. Prediction nằm trong snapshot MQTT; AAS lưu telemetry nguồn, không có thêm submodel prediction trong phiên bản này.

Với C thật, số bước là lệnh firmware đã phát, không phải vị trí trục đo được. Mô hình lý tưởng khác lịch thực thi thực tế và có độ trễ Serial; chênh lệch không chứng minh mất bước cơ khí. Cần mô tả đây là nguyên mẫu hồ sơ số và điều khiển hai chiều có mô hình tham chiếu bộ điều khiển, không tuyên bố có mô hình vật lý/encoder hoặc dự đoán hỏng hóc.

## Topic

| Topic | Publisher | Subscriber |
| --- | --- | --- |
| `iiot/v1/motor-a/telemetry` | Gateway A/B | Adapter |
| `iiot/v1/motor-b/telemetry` | Gateway A/B | Adapter |
| `iiot/v1/motor-c/telemetry` | Gateway C | Adapter |
| `iiot/v1/twin/A`, `B`, `C`, `DHT` | Adapter | Dashboard |
| `iiot/v1/motor-c/command` | Dashboard sau đăng nhập operator | Gateway C |
| `iiot/v1/motor-c/command-result` | Gateway C | Dashboard |
| `iiot/v1/motor-c-sim/telemetry` | Gateway C mô phỏng | Adapter |
| `iiot/v1/twin/C_SIM`, `iiot/v1/twin/DHT_SIM` | Adapter | Dashboard chọn sim |
| `iiot/v1/motor-c-sim/command` | Dashboard chọn sim | Gateway C mô phỏng |
| `iiot/v1/motor-c-sim/command-result` | Gateway C mô phỏng | Dashboard chọn sim |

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
../.venv/Scripts/python.exe -B -m unittest test_workspace test_mqtt_pipeline test_c_modes
```

Tích hợp chủ động, từ gốc repo:

```bash
./.venv/Scripts/python.exe -B AAS_Demo_Workspace/check_mqtt_integration.py --run
```

Test dùng project `iiot-mqtt-validation`, MQTT 1886, BaSyx 18082 và volume riêng. C phần cứng dùng Serial giả; C mô phỏng chạy nguồn phần mềm thật. Test không mở COM. Nếu cổng A/B trống, test tự chạy simulator và dọn đúng tiến trình của nó khi xong; nguồn đang chạy sẵn chỉ được đọc. Test kiểm tra F/R/S, hoàn thành 512 bước, dừng giữa chừng, chống lặp, tách mode, mất broker/reconnect. Giữ volume test để tra cứu; không đổi dashboard hay BaSyx tại 8082.
