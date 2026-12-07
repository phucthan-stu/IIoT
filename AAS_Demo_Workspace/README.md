# AAS Demo Workspace

Thư mục làm việc chính sau hợp nhất ngày 07/12/2026. Giữ mã Motor C, firmware, dashboard, log, backup và database hiện có.

## Chạy mô phỏng A/B/C

Từ gốc `IIoT`, dùng [hướng dẫn Git Bash](../docs/HUONG_DAN_CHAY_MO_PHONG_AB.md).

Hoặc mở `AAS-Demo.code-workspace` bằng VS Code, nhấn **Ctrl+Shift+B**, chọn **00 - Demo A B C mo phong - MQTT**. Task chuẩn bị Docker/BaSyx/MQTT, mô hình A/B và AAS C mô phỏng, rồi chạy 6 chương trình: A, B, gateway A/B, adapter, C mô phỏng và dashboard. Dừng các tiến trình cũ trước khi chuyển. Không mở COM hoặc gửi lệnh tới board.

Mở http://127.0.0.1:8090. Task 06 mở trang khi dashboard đã chạy. Task **08 - Dung mo phong MQTT** chỉ dừng tiến trình do launcher quản lý; chương trình chạy thủ công cần Ctrl+C tại terminal riêng. Docker vẫn chạy. Từ gốc repo, chạy `docker compose -f simulation/compose.yaml stop` để dừng hạ tầng và giữ dữ liệu.

## Cấu hình

- Python: `../.venv/Scripts/python.exe`.
- Mã A/B: `../01_ABC_2026-11-22/01_AB_Duong/04_Ma_nguon_Duong/`.
- Compose: `../simulation/compose.yaml`.
- `project.example.json` là mẫu đường dẫn tương đối; `project.json` là ghi đè cục bộ, có thể bỏ qua khi dùng cấu hình mặc định. Mô phỏng không còn phụ thuộc hash/container của máy Admin cũ.
- Nếu sửa `project.json`, chạy lại `make_workspace.py` bằng Python của dự án để sinh lại task.
- `requirements.txt` gồm A/B, MQTT và Serial. Các dependencies đã cài trên máy hiện tại; trên máy mới chạy `./.venv/Scripts/python.exe -m pip install -r AAS_Demo_Workspace/requirements.txt`.
- Broker chung tại `127.0.0.1:1885`; credentials sinh cục bộ trong `simulation/.mqtt/`, được Git bỏ qua. Xem [kiến trúc MQTT](docs/MQTT_ARCHITECTURE.md).

## Motor C và dữ liệu

Task 09–14 là công cụ C mô phỏng lịch sử tại broker 1883, không dùng cho luồng hiện hành. Task 19 là C mô phỏng mới tại broker 1885, cùng schema và F/R/S với C thật nhưng topic/AAS riêng. Task 17 mở dashboard `--c-mode sim`; task 21 mở `--c-mode serial`.

Để chuyển sang phần cứng: dừng demo mô phỏng trước, chọn riêng **20 - Demo A B C phan cung - MQTT**. Task này chuẩn bị mô hình C thật và gateway COM3; không tự phát lệnh quay. Gửi S và quan sát motor dừng trước khi Ctrl+C gateway thật. Không chạy `continuous_c.py` cũ cùng gateway mới.

Lịch sử dashboard lưu tại `dashboard/data/history.sqlite3`; database và các file WAL/SHM không đưa lên Git. Dữ liệu AAS nằm trong Docker volume ngoài thư mục mã nguồn.

A/B có freshness nguồn trong snapshot MQTT; AAS A/B vẫn giữ 4 thuộc tính cũ. C có bảng **Digital Twin C · Dự kiến / phản hồi**: mô hình lý tưởng 512 bước/lệnh, 4 ms/bước đối chiếu với bộ đếm nguồn đã quan sát. Đây không phải góc quay đo bằng encoder. DHT mô phỏng được gắn nhãn giả lập; DHT11 thật đo không khí. Lịch sử/CSV C được tách theo mode.

[Điều khiển MQTT hiện hành](docs/MQTT_ARCHITECTURE.md); [điều khiển HTTP cũ](dashboard/V1_5_CONTROL.md), [bảo mật broker C cũ](docs/MQTT_SECURITY_2026-12-06.md).

## Kiểm tra

Demo 5 tình huống bảo mật theo mục 7 của báo cáo Word: xem [kịch bản và giới hạn kiểm chứng](../docs/DEMO_BAO_MAT_5_TINH_HUONG.md). Chạy offline bằng task **22 - Demo bao mat - 5 tinh huong** hoặc lệnh từ gốc repo:

```bash
./.venv/Scripts/python.exe -B AAS_Demo_Workspace/security_demo.py
```

Chạy từ gốc repo:

```bash
./.venv/Scripts/python.exe -B AAS_Demo_Workspace/validate_workspace.py
./.venv/Scripts/python.exe -B AAS_Demo_Workspace/demo.py selftest
```

Validator kiểm tra offline; selftest thử khóa và dọn tiến trình con, không chạy dịch vụ demo. `make_workspace.py` chỉ sinh workspace.

Các ghi chú học có thể nhắc đường dẫn máy cũ. Cách chạy hiện hành nằm trong README này và hướng dẫn Git Bash. Cấu hình/launcher trước hợp nhất, manifest SHA-256 và bản ZIP dự phòng nằm trong `docs/archive/`. Các file `.historical.txt` chỉ để tra cứu. Recovery runner lịch sử yêu cầu dữ liệu ngoài repo nên không có trong task hiện hành.
