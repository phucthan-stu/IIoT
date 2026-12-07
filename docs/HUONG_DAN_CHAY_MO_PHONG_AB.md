# Chạy mô phỏng A/B/C và chuyển sang C phần cứng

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

## 2. Mở 6 terminal Git Bash tại gốc IIoT

Terminal vừa chuẩn bị hạ tầng có thể dùng làm terminal 1. Giữ cả 6 chương trình chạy. Mô phỏng C không mở COM hoặc truy cập board.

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

### Terminal 5 — C mô phỏng, cùng schema và lệnh với C thật

```bash
./.venv/Scripts/python.exe -B AAS_Demo_Workspace/mqtt_gateway_c.py --mode sim --control
```

Nguồn C và DHT11 đều giả lập; không cần board. F/R phát 512 bước lệnh, S dừng giữa chừng. Topic, shell AAS và submodel của C mô phỏng tách biệt với C phần cứng.

### Terminal 6 — Dashboard chọn C mô phỏng

```bash
./.venv/Scripts/python.exe -B AAS_Demo_Workspace/dashboard/server.py --c-mode sim
```

Mở **http://127.0.0.1:8090**. A/B/C/DHT phải có dữ liệu; DHT giả lập cần khoảng 2,5 giây để có mẫu đầu. C và DHT ghi rõ **Mô phỏng**. Đăng nhập bằng [mật khẩu vận hành](HUONG_DAN_MAT_KHAU_VAN_HANH.md), vào Điều khiển C, thử F/R/S và xem bảng **Digital Twin C · Dự kiến / phản hồi** trên Tổng quan.

Mô hình dự kiến dùng 512 bước/lệnh, 4 ms/bước; không đo vị trí cơ khí. Mất nguồn hoặc mất MQTT/adapter làm dữ liệu chuyển `stale`; không suy ra motor thực đang dừng hay quay.

## Cách chạy bằng VS Code

Thay cho 6 terminal thủ công, mở `AAS_Demo_Workspace/AAS-Demo.code-workspace`, nhấn Ctrl+Shift+B và chọn **00 - Demo A B C mo phong - MQTT**. Không chạy hai cách đồng thời. Task mặc định không mở Serial hoặc quay motor thật.

## 3. Dừng hệ thống

Ctrl+C ở gateway C mô phỏng, gateway A/B, adapter, A/B và dashboard. Nếu dùng VS Code, task **08 - Dung mo phong MQTT** dừng các tiến trình mô phỏng do launcher quản lý; tiến trình mở thủ công cần dừng tại terminal riêng.

```bash
docker compose -f simulation/compose.yaml stop
```

Dữ liệu AAS và lịch sử SQLite được giữ lại. Không dùng `down -v` nếu cần giữ dữ liệu.

## C phần cứng — tùy chọn

Chỉ thực hiện khi board và dây nối đã sẵn sàng. Giữ A/B, gateway A/B và adapter; dừng gateway C mô phỏng và dashboard. Không chạy đồng thời `continuous_c.py` cũ.

```bash
./.venv/Scripts/python.exe -B AAS_Demo_Workspace/demo.py models-c
./.venv/Scripts/python.exe -B AAS_Demo_Workspace/mqtt_gateway_c.py --mode serial --port COM3 --control
```

Lệnh gateway chạy liên tục trong terminal riêng. Ở terminal khác, chạy dashboard:

```bash
./.venv/Scripts/python.exe -B AAS_Demo_Workspace/dashboard/server.py --c-mode serial
```

Tải lại trang và kiểm tra nhãn **Phần cứng** trước khi gửi lệnh. Với VS Code: dừng task mô phỏng trước, chọn riêng **20 - Demo A B C phan cung - MQTT**; COM3 có thể chỉnh theo máy. Task phần cứng không tự phát lệnh quay.

Gateway dùng firmware Serial hiện có, không cần flash lại. Dùng cùng mật khẩu vận hành để đăng nhập và gửi F/R/S. C mô phỏng và C thật dùng cùng giao diện, nhưng lệnh chỉ đi tới nguồn đã chọn. Lịch sử C/DHT và CSV được lọc theo chế độ; không trộn số đo giả lập với số đo thật.

Gửi S và quan sát motor dừng trước khi Ctrl+C gateway C. Ctrl+C không tự gửi lệnh dừng. `sent` chỉ xác nhận ghi byte Serial. Xem [kiến trúc MQTT](../AAS_Demo_Workspace/docs/MQTT_ARCHITECTURE.md).

## Giới hạn đối chiếu Digital Twin

Mô hình dự kiến trên PC khởi tạo từ telemetry đầu phiên, sau đó tiến triển theo lệnh F/R/S đã xử lý. Bảng đối chiếu hiển thị trạng thái, hướng, bước đã phát và bước còn lại của mô hình so với nguồn đang chọn. Khi chưa có lệnh, chỉ ghi nhận baseline; khi dữ liệu cũ, không kết luận khớp/sai.

Với phần cứng, đây là phản hồi bộ điều khiển ESP32, không phải góc/tốc độ trục đo bằng encoder. Độ trễ Serial hoặc lịch firmware có thể tạo chênh lệch; không dùng chênh lệch đó để kết luận mất bước cơ khí. DHT11 đo không khí, không đo nhiệt độ cuộn dây. Giá trị dự kiến nằm trong snapshot MQTT; AAS lưu telemetry nguồn đã quan sát.

## Vị trí mã

| Thành phần | File / thư mục |
| --- | --- |
| Simulator A/B | `01_ABC_2026-11-22/01_AB_Duong/04_Ma_nguon_Duong/` |
| Gateway A/B | `AAS_Demo_Workspace/mqtt_gateway_ab.py` |
| Gateway C | `AAS_Demo_Workspace/mqtt_gateway_c.py` |
| Adapter MQTT → HTTP AAS | `AAS_Demo_Workspace/mqtt_aas_adapter.py` |
| Dashboard | `AAS_Demo_Workspace/dashboard/` |
| Hạ tầng | `simulation/compose.yaml` |
