# AAS Demo Workspace

Thư mục làm việc chính sau hợp nhất ngày 07/12/2026. Giữ mã Motor C, firmware, dashboard, log, backup và database hiện có.

## Chạy mô phỏng A/B

Từ gốc `IIoT`, dùng [hướng dẫn Git Bash](../docs/HUONG_DAN_CHAY_MO_PHONG_AB.md).

Hoặc mở `AAS-Demo.code-workspace` bằng VS Code, nhấn **Ctrl+Shift+B**, chọn **00 - Bat dau mo phong A B**. Task chuẩn bị Docker/BaSyx và mô hình A/B, rồi mở terminal riêng cho A, B, sync và dashboard. Dừng các tiến trình tương ứng đã mở thủ công trước khi chạy task tổng.

Mở http://127.0.0.1:8090. Task 06 mở trang khi dashboard đã chạy. Task **08 - Dung A B sync dashboard** chỉ dừng tiến trình do launcher quản lý; chương trình chạy thủ công cần Ctrl+C tại terminal riêng. Docker vẫn chạy. Từ gốc repo, chạy `docker compose -f simulation/compose.yaml stop` để dừng hạ tầng và giữ dữ liệu.

## Cấu hình

- Python: `../.venv/Scripts/python.exe`.
- Mã A/B: `../01_ABC_2026-11-22/01_AB_Duong/04_Ma_nguon_Duong/`.
- Compose: `../simulation/compose.yaml`.
- `project.example.json` là mẫu đường dẫn tương đối; `project.json` là ghi đè cục bộ, có thể bỏ qua khi dùng cấu hình mặc định. Mô phỏng không còn phụ thuộc hash/container của máy Admin cũ.
- Nếu sửa `project.json`, chạy lại `make_workspace.py` bằng Python của dự án để sinh lại task.
- `requirements.txt` gồm cả dependencies C. Môi trường hiện tại mới có dependencies A/B. Để chuẩn bị thêm C, từ gốc repo chạy `./.venv/Scripts/python.exe -m pip install -r AAS_Demo_Workspace/requirements.txt`.

## Motor C và dữ liệu

Task 09–14 là công cụ C mô phỏng cũ, cần chuẩn bị broker riêng. Task 16 dùng COM3 và bật nhận lệnh F/R/S, yêu cầu broker, credentials, mô hình C và board sẵn sàng. Task mặc định chỉ chạy mô phỏng A/B và dashboard.

Lịch sử dashboard lưu tại `dashboard/data/history.sqlite3`; database và các file WAL/SHM không đưa lên Git. Dữ liệu AAS nằm trong Docker volume ngoài thư mục mã nguồn.

A/B chưa có freshness nguồn; C không có encoder; DHT đo không khí. Xem [điều khiển C](dashboard/V1_5_CONTROL.md) và [bảo mật MQTT](docs/MQTT_SECURITY_2026-12-06.md).

## Kiểm tra

Chạy từ gốc repo:

```bash
./.venv/Scripts/python.exe -B AAS_Demo_Workspace/validate_workspace.py
./.venv/Scripts/python.exe -B AAS_Demo_Workspace/demo.py selftest
```

Validator kiểm tra offline; selftest thử khóa và dọn tiến trình con, không chạy dịch vụ demo. `make_workspace.py` chỉ sinh workspace.

Các ghi chú học có thể nhắc đường dẫn máy cũ. Cách chạy hiện hành nằm trong README này và hướng dẫn Git Bash. Cấu hình/launcher trước hợp nhất, manifest SHA-256 và bản ZIP dự phòng nằm trong `docs/archive/`. Các file `.historical.txt` chỉ để tra cứu. Recovery runner lịch sử yêu cầu dữ liệu ngoài repo nên không có trong task hiện hành.
