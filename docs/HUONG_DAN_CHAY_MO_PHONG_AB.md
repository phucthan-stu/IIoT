# Chạy mô phỏng A/B qua MQTT

Dùng Windows và Git Bash. Mọi lệnh chạy từ thư mục gốc `IIoT`.

```bash
cd '/e/Master_TDTU_Nguyen Kha Duong/Môn_học/Kiến trúc và giao thức IoT/cuối_ky_2/source_code/IIoT'
```

## Chuẩn bị

Docker Desktop, `.venv` và dependencies đã có trên máy hiện tại. Trên máy mới, cài dependencies bằng:

```bash
./.venv/Scripts/python.exe -m pip install -r AAS_Demo_Workspace/requirements.txt
```

Trước khi chuyển, Ctrl+C ở `aas_sync.py`, dashboard và các terminal A/B cũ. Không chạy `aas_sync.py` cùng MQTT AAS adapter vì cả hai cùng ghi AAS.

## 1. Khởi động Docker và hạ tầng

Mở Docker Desktop, đợi Engine running. Trong Git Bash:

```bash
export PATH="/c/Users/Windows 11/AppData/Local/Programs/DockerDesktop/resources/bin:$PATH"
./.venv/Scripts/python.exe -B AAS_Demo_Workspace/demo.py basyx
```

Lệnh chuẩn bị credentials cục bộ, khởi động Compose, đợi BaSyx, kiểm tra/tạo mô hình A/B và kiểm tra MQTT.

Kiểm tra khi cần:

```bash
docker compose -f simulation/compose.yaml ps -a
curl http://127.0.0.1:8082/health
```

`postgres`, `aas_environment`, `mqtt` phải chạy. `basyx_configuration` và `mqtt_init` có `Exited (0)` là bình thường. Health phải trả `{"status":"UP"}`.

Broker chung dùng `127.0.0.1:1885`, độc lập với broker C cũ tại 1883. Credentials nằm trong `simulation/.mqtt/`, được Git bỏ qua. Không cần cài lại thư viện mỗi lần mở máy.

## 2. Mở 5 terminal Git Bash tại gốc IIoT

Terminal vừa chuẩn bị hạ tầng có thể dùng làm terminal 1. Giữ cả 5 chương trình chạy.

### Terminal 1 — Motor A, Modbus TCP

```bash
./.venv/Scripts/python.exe -B "01_ABC_2026-11-22/01_AB_Duong/04_Ma_nguon_Duong/motor_a_modbus.py"
```

### Terminal 2 — Motor B, OPC UA

```bash
./.venv/Scripts/python.exe -B "01_ABC_2026-11-22/01_AB_Duong/04_Ma_nguon_Duong/motor_b_opcua.py"
```

### Terminal 3 — Gateway A/B sang MQTT

```bash
./.venv/Scripts/python.exe -B AAS_Demo_Workspace/mqtt_gateway_ab.py
```

Chờ log `A MQTT published` và `B MQTT published`.

### Terminal 4 — MQTT sang AAS/BaSyx

```bash
./.venv/Scripts/python.exe -B AAS_Demo_Workspace/mqtt_aas_adapter.py
```

Chờ `A basyx_verified` và `B basyx_verified`. Snapshot gửi tới dashboard chỉ được xác nhận sau khi ghi và đọc lại AAS khớp.

### Terminal 5 — Dashboard

```bash
./.venv/Scripts/python.exe -B AAS_Demo_Workspace/dashboard/server.py
```

Mở **http://127.0.0.1:8090**. A/B phải có dữ liệu và nhãn `fresh`. Chưa có C/DHT khi chưa bật gateway C là bình thường. A/B mất nguồn quá khoảng 3 giây hoặc mất MQTT/adapter sẽ chuyển sang `stale`; nhãn này không xác nhận chuyển động cơ khí.

## Cách chạy bằng VS Code

Thay cho 5 terminal thủ công, mở `AAS_Demo_Workspace/AAS-Demo.code-workspace`, nhấn Ctrl+Shift+B và chọn **00 - Bat dau mo phong A B - MQTT**. Không chạy hai cách đồng thời. Task mặc định không mở Serial hoặc quay motor.

## 3. Dừng hệ thống

Ctrl+C ở gateway A/B, adapter, A/B và dashboard. Nếu dùng VS Code, task **08 - Dung mo phong MQTT** dừng các tiến trình do launcher quản lý; tiến trình mở thủ công cần dừng tại terminal riêng.

```bash
docker compose -f simulation/compose.yaml stop
```

Dữ liệu AAS và lịch sử SQLite được giữ lại. Không dùng `down -v` nếu cần giữ dữ liệu.

## C phần cứng — tùy chọn

Chỉ thực hiện khi board và dây nối đã sẵn sàng. Giữ adapter và dashboard đang chạy; không chạy đồng thời `continuous_c.py` cũ.

```bash
./.venv/Scripts/python.exe -B AAS_Demo_Workspace/demo.py models-c
./.venv/Scripts/python.exe -B AAS_Demo_Workspace/mqtt_gateway_c.py --port COM3 --control
```

Gateway dùng firmware Serial hiện có, không cần flash lại để thêm MQTT trên PC. Để điều khiển web, tạo mật khẩu bằng `./.venv/Scripts/python.exe -B AAS_Demo_Workspace/dashboard/operator_auth.py`, đăng nhập tab Điều khiển C rồi gửi F/R/S.

Gửi S và quan sát motor dừng trước khi Ctrl+C gateway C. Ctrl+C không tự gửi lệnh dừng. `sent` chỉ xác nhận ghi byte Serial. Xem [kiến trúc MQTT](../AAS_Demo_Workspace/docs/MQTT_ARCHITECTURE.md).

## Vị trí mã

| Thành phần | File / thư mục |
| --- | --- |
| Simulator A/B | `01_ABC_2026-11-22/01_AB_Duong/04_Ma_nguon_Duong/` |
| Gateway A/B | `AAS_Demo_Workspace/mqtt_gateway_ab.py` |
| Gateway C | `AAS_Demo_Workspace/mqtt_gateway_c.py` |
| Adapter MQTT → HTTP AAS | `AAS_Demo_Workspace/mqtt_aas_adapter.py` |
| Dashboard | `AAS_Demo_Workspace/dashboard/` |
| Hạ tầng | `simulation/compose.yaml` |
