> Cách khởi động hiện hành: [hướng dẫn MQTT](../../docs/HUONG_DAN_CHAY_MO_PHONG_AB.md). Dashboard mặc định subscribe snapshot AAS đã đối soát và gửi lệnh C qua MQTT. Dùng `--transport http` để đọc API theo cách cũ. Các mô tả chỉ đọc/không MQTT bên dưới là tài liệu lịch sử.

# Dashboard A/B/C — tài liệu ban đầu

## Chạy trên máy hiện tại

Mở PowerShell thường, chạy:

```powershell
# Chạy từ thư mục gốc IIoT
& '.\.venv\Scripts\python.exe' -B '.\AAS_Demo_Workspace\dashboard\server.py'
```

Mở http://127.0.0.1:8090. Dừng server bằng Ctrl+C. Python dùng thư viện chuẩn, không cần pip. Server chỉ bind 127.0.0.1; không phục vụ LAN. Không mở file HTML trực tiếp vì giao diện cần `/api/snapshot`.

Kiểm tra API một lượt, không mở server:

```powershell
python -B server.py --check
```

Nếu cổng dashboard bận: `python -B server.py --port 8091`. Nếu API thực tế dùng cổng khác: `python -B server.py --basyx http://127.0.0.1:8082`. Chỉ nhận HTTP loopback, không tự tìm API và không tự đổi Docker.

## Cách hoạt động

Trình duyệt → server Python local → GET hồ sơ và submodel BaSyx. Server chỉ phục vụ ba file giao diện và endpoint snapshot; từ chối POST/PUT/PATCH/DELETE. Không dùng Serial, MQTT hoặc mã adapter để chạy dashboard. Mã A/B của Dương và mã C hiện hữu giữ nguyên.

Đọc bốn submodel độc lập; lỗi A không che dữ liệu B/C. Mỗi submodel được kiểm tra ID và liên kết shell. C dùng đúng shell `urn:university:aas-demo:shell:motor-c-stepper-hardware`; không lấy C mô phỏng. Các GET không tạo snapshot nguyên tử giữa hai submodel hoặc giữa các property A/B.

| Ô | Nguồn | Ý nghĩa |
|---|---|---|
| A | Mô phỏng Modbus TCP | °C, rpm, A đã được adapter chuẩn hóa |
| B | Mô phỏng OPC UA | °C đã đổi từ Kelvin; dashboard không đổi lại |
| Motor C | ESP32 qua Serial/MQTT | Bộ đếm bước đã phát, hướng lệnh, trạng thái firmware; không đo vị trí/RPM |
| Môi trường C | DHT11 | Nhiệt độ không khí °C và độ ẩm %RH; không đo nhiệt độ motor |

A/B luôn ghi **chưa xác định độ mới**, kể cả API trả 200. Thời điểm đọc API không phải thời điểm nhận telemetry.

C xét `HasSample`, cờ AAS, `LastReceivedAt`, `StaleAfterSeconds` (motor 2 s, DHT 6 s). Cờ fresh cũ không giữ ô xanh khi timestamp quá hạn. DHT còn phụ thuộc freshness của transport motor và cùng BridgeRunId. Timestamp thiếu/sai/ở tương lai, khác phiên hoặc không đọc được motor → không khẳng định DHT fresh. Tuổi hiển thị là tuổi kể từ lúc nhận theo đồng hồ PC, không phải thời gian lấy mẫu cảm biến chính xác. Cờ stale do adapter tính được giữ nguyên. `LatestAttemptValid=false` được hiển thị riêng kể cả khi mẫu tốt cuối đã stale.

Chưa có mẫu (`HasSample=false`) thì không hiển thị các giá trị khởi tạo như số đo. Lỗi API thì bỏ giá trị trên ô, ghi lỗi; không lấy giá trị giả hoặc log lịch sử làm dữ liệu trực tiếp. Các chu kỳ đọc nối tiếp, cách nhau 1 s sau khi hoàn tất; độ trễ API sẽ làm chu kỳ dài hơn.

## Duy trì telemetry C

Đã đọc `dht_basyx_check.py`, `serial_mqtt_check.py`, `hardware_basyx_check.py` và `environment_tracker.py`:

- `dht_basyx_check.py` đặt 40 mẫu, hạn thu 35 s; sau đó chờ hai submodel stale và kết thúc.
- Không có `--continuous`. Không dùng `--motion` để duy trì dashboard: tùy chọn này phát f/s/r thực sự.
- Không nên kéo dài bằng cách sửa thành một số mẫu rất lớn: chương trình lưu `seen`, danh sách readback/lỗi và log không giới hạn; tracker giả định một phiên và không hỗ trợ thiết bị reset trong phiên.
- Dashboard không duy trì nguồn C. Khi bài thử kết thúc, dữ liệu C cũ là trạng thái đúng.

Bước triển khai tiếp cho nguồn liên tục: tạo tiến trình thu thập riêng chỉ đọc Serial, giữ MQTT → adapter → BaSyx, dùng khóa COM/AAS chung; hàng đợi và log có giới hạn; xử lý mất Serial/MQTT, reset ESP32 và phiên mới; giữ watchdog khi nguồn mất. Khi shutdown không phát lệnh motor. Chỉ chạy và nghiệm thu luồng này khi đã sẵn sàng phần cứng. Phiên dashboard này chưa tạo/chạy dịch vụ đó.

## Kiểm tra và giới hạn nghiệm thu 27/11/2026

Đã đọc báo cáo `00_BAO_CAO_TONG_HOP.md` và mã pack `IIoT_ABC_Hardware_DHT11_BanGiao_Duong_2026-11-25.zip` tại workspace. 16 mục báo cáo/Python trong ZIP khớp bản giải nén được đọc. 17 file C mức gốc có bản tương ứng khớp pack; mã A/B hiện tại được đối chiếu riêng theo `project.json`.

Kiểm thử offline:

```powershell
python -B -m unittest -v test_dashboard
node --check app.js
```

Các test dùng model tổng hợp và handler trong bộ nhớ; không là bằng chứng chạy thiết bị hoặc HTTP trên BaSyx thật. Không có chế độ dữ liệu giả trong dashboard đang phục vụ.

GET `http://127.0.0.1:8082` và Viewer `http://localhost:3000/aasviewer` trong phiên triển khai bị chặn socket (`WinError 10013`). Không thể suy ra Docker/API đang tắt. Cần chạy lệnh `--check` trong PowerShell thường để xác minh trên máy người dùng. Chưa nghiệm thu giao diện trong trình duyệt và chưa nghiệm thu tích hợp trực tiếp. Không thay Docker, không mở COM3, không phát lệnh motor trong phiên này.
