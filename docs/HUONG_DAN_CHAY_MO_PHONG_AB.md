# Hướng dẫn chạy mô phỏng Motor A/B mỗi lần mở máy

Hướng dẫn dành cho Windows và Git Bash, sau khi đã cài Docker Desktop, tạo môi trường Python `.venv`, cài dependencies và tạo hồ sơ AAS cho A/B thành công.

Phạm vi hiện tại: Motor A mô phỏng Modbus TCP, Motor B mô phỏng OPC UA, adapter đồng bộ dữ liệu lên BaSyx và dashboard. Chưa chạy Motor C mô phỏng hoặc phần cứng; không cần cắm board hay flash firmware.

## Các thư mục sử dụng

| Thành phần | Thư mục / file |
| --- | --- |
| Motor A/B mô phỏng và adapter đồng bộ | `01_ABC_2026-11-22/01_AB_Duong/04_Ma_nguon_Duong/` |
| Dashboard | `03_ABC_Workspace_2026-12-05/dashboard/` |
| Cấu hình Docker/BaSyx cho mô phỏng | `simulation/compose.yaml` |

Tất cả lệnh bên dưới chạy từ thư mục gốc `IIoT`. Khi mở terminal mới, có thể dùng lệnh sau để vào đúng thư mục:

```bash
cd '/e/Master_TDTU_Nguyen Kha Duong/Môn_học/Kiến trúc và giao thức IoT/cuối_ky_2/source_code/IIoT'
```

## 1. Mở Docker Desktop

Mở ứng dụng Docker Desktop và đợi Engine chạy. Giữ Docker Desktop hoạt động trong lúc chạy mô phỏng.

## 2. Khởi động BaSyx

Mở Git Bash tại thư mục gốc `IIoT`, chạy:

```bash
export PATH="/c/Users/Windows 11/AppData/Local/Programs/DockerDesktop/resources/bin:$PATH"
docker compose -f simulation/compose.yaml up -d
curl http://127.0.0.1:8082/health
```

Khi nhận `{"status":"UP"}`, tiếp tục. Nếu API chưa sẵn sàng, đợi vài giây rồi chạy lại lệnh `curl`.

Đường dẫn Docker trên là vị trí cài trên máy hiện tại. Lệnh `export PATH` chỉ áp dụng cho terminal đang chạy; ở terminal mới cần đặt lại nếu chưa nhận lệnh `docker`.

Có thể kiểm tra trạng thái container bằng:

```bash
docker compose -f simulation/compose.yaml ps -a
```

Kết quả mong đợi:

- `postgres`: đang chạy, healthy.
- `basyx_configuration`: `Exited (0)` là bình thường; đây là bước khởi tạo cấu hình/database.
- `aas_environment`: đang chạy, healthy.

Không cần cài lại thư viện hoặc chạy lại `aas_bootstrap.py` mỗi lần mở máy khi `.venv` và dữ liệu AAS đã được giữ lại.

## 3. Chạy mô phỏng trong bốn terminal

Mở bốn terminal Git Bash tại thư mục gốc `IIoT`. Terminal khởi động BaSyx ở bước 2 có thể dùng làm Terminal 1 sau khi các lệnh đã kết thúc. Mỗi chương trình bên dưới chạy trong một terminal riêng; giữ các terminal mở trong suốt phiên mô phỏng.

### Terminal 1 — Motor A

```bash
./.venv/Scripts/python.exe -B "01_ABC_2026-11-22/01_AB_Duong/04_Ma_nguon_Duong/motor_a_modbus.py"
```

### Terminal 2 — Motor B

```bash
./.venv/Scripts/python.exe -B "01_ABC_2026-11-22/01_AB_Duong/04_Ma_nguon_Duong/motor_b_opcua.py"
```

Terminal A/B có thể không in dữ liệu liên tục. Giữ hai chương trình chạy trước khi khởi động bộ đồng bộ.

### Terminal 3 — Đồng bộ dữ liệu

```bash
export AAS_SECURITY_MODE=local
export AAS_BASE_URL=http://127.0.0.1:8082
export POLL_PERIOD_S=1.0
unset AAS_TOKEN_FILE AAS_CA_BUNDLE

./.venv/Scripts/python.exe -B "01_ABC_2026-11-22/01_AB_Duong/04_Ma_nguon_Duong/aas_sync.py"
```

Kiểm tra log có `"status": "verified"` cho cả `"motor": "A"` và `"motor": "B"`. Trạng thái này xác nhận adapter đã đọc nguồn, chuẩn hóa dữ liệu, ghi lên BaSyx và đọc lại khớp.

### Terminal 4 — Dashboard

```bash
./.venv/Scripts/python.exe -B "03_ABC_Workspace_2026-12-05/dashboard/server.py"
```

## 4. Mở trình duyệt

Truy cập [http://127.0.0.1:8090](http://127.0.0.1:8090).

Kiểm tra nhiệt độ, tốc độ, dòng điện và trạng thái mô phỏng của A/B. Dashboard đọc A/B khoảng 10 giây một lần, cộng thời gian API phản hồi; đợi khoảng 10–15 giây để quan sát giá trị thay đổi khi hệ thống phản hồi bình thường.

Các trạng thái sau phù hợp với phạm vi chỉ chạy A/B:

- **Đọc được 2/4 submodel**: đã đọc được A/B, chưa có hai submodel phần cứng C/DHT.
- **Chưa xác định độ mới** ở A/B: mã A/B chưa cung cấp cơ chế freshness. Nếu nguồn dừng, dashboard có thể giữ giá trị cuối; xem log đồng bộ để xác định lỗi nguồn.
- **HTTP 404** ở C/DHT và biểu đồ môi trường trống: chưa tạo/chạy các nguồn phần cứng này trong môi trường mô phỏng hiện tại.

## 5. Dừng hệ thống

Nhấn **Ctrl+C** theo thứ tự:

1. Terminal 3 — đồng bộ dữ liệu.
2. Terminal 1 và 2 — Motor A/B.
3. Terminal 4 — dashboard.

Sau đó, tại terminal đã có lệnh Docker trong PATH, chạy:

```bash
docker compose -f simulation/compose.yaml stop
```

Dữ liệu AAS được giữ trong Docker volume cho lần chạy sau. Lần mở máy tiếp theo, thực hiện lại từ bước 1. Không dùng `docker compose down -v` nếu muốn giữ dữ liệu AAS.
