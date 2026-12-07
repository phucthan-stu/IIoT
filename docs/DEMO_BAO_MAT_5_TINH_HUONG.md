# Demo bảo mật — 5 tình huống

## 1. Mục tiêu và phạm vi

Dựa trên **mục 7, đặc biệt mục 7.4** của [báo cáo Word gốc](../../../AAS_Digital_Twin_Windows_Bao_mat_Hoan_chinh/AAS_Windows_Bao_mat_2026/AAS_Bao_cao_Windows_Bao_mat.docx): xác thực, phân quyền, toàn vẹn bản tin, chống phát lại và giới hạn yêu cầu.

Demo có hai phần:

- **`MODEL_OFFLINE`:** so sánh trước/sau bảo vệ bằng mô hình chính sách theo báo cáo. Các mã 401/403/400/409/429 là kết quả mô hình, không phải phản hồi đo từ BaSyx.
- **`PROJECT_CODE_OFFLINE`:** gọi trực tiếp handler và bộ xử lý hiện tại trong bộ nhớ; dùng tài khoản, SQLite và MQTT giả dành riêng cho demo.

Không cần Docker hoặc board. Script không gửi bản tin mạng, không ghi BaSyx, không quay motor và không đổi mật khẩu vận hành đang dùng. File Word gốc được giữ nguyên.

## 2. Cách chạy

Mở **Git Bash tại thư mục gốc `IIoT`**, sử dụng môi trường `.venv` đã cài dependencies của project:

```bash
./.venv/Scripts/python.exe -B AAS_Demo_Workspace/security_demo.py
```

Lệnh chạy cả hai phần cho đủ 5 tình huống. Có thể chọn riêng:

```bash
# Mô hình trước/sau bảo vệ theo báo cáo
./.venv/Scripts/python.exe -B AAS_Demo_Workspace/security_demo.py --scope model

# Đối chiếu code project hiện tại
./.venv/Scripts/python.exe -B AAS_Demo_Workspace/security_demo.py --scope project

# Chỉ trình bày tình huống sửa bản tin
./.venv/Scripts/python.exe -B AAS_Demo_Workspace/security_demo.py --case 3
```

Trong workspace VS Code có task **`22 - Demo bao mat - 5 tinh huong`**. Kết quả JSON được lưu vào `AAS_Demo_Workspace/state/security-demo/` và được Git bỏ qua.

## 3. Năm tình huống theo báo cáo

| Case | Thao tác giả lập | Chưa bảo vệ | Có bảo vệ trong mô hình | Ý nghĩa thuyết trình |
| --- | --- | --- | --- | --- |
| 1. Không xác thực | Ghi nhiệt độ 25°C không có token | Chấp nhận; 69,5 → 25°C | **401**, giữ 69,5°C | Cần xác định danh tính bên ghi |
| 2. Vượt quyền | Người xem yêu cầu ghi 25°C | Chấp nhận | **403**, giữ 69,5°C | Đăng nhập và quyền ghi là hai kiểm tra khác nhau |
| 3. Sửa bản tin | Ký HMAC cho 95°C, sau đó sửa thành 25°C | Nhận 25°C | **400**, giữ 69,5°C | Giá trị hợp lệ về miền vẫn có thể đã bị sửa |
| 4. Phát lại | Nhận seq 1 = 25°C, seq 2 = 95°C, rồi phát lại seq 1 | Quay về 25°C | **409**, giữ 95°C | Dữ liệu cũ không được ghi đè mẫu mới |
| 5. Vượt giới hạn | Gửi 12 yêu cầu đọc trong cùng cửa sổ 10 giây | Nhận cả 12 | Nhận **5**, từ chối **7** với **429** | Hạn chế yêu cầu theo danh tính và cửa sổ thời gian |

Case 5 còn kiểm tra danh tính khác và cửa sổ kế tiếp vẫn đọc được. Kiểm tra đối chứng: bên đồng bộ ghi **72°C → 204**, người xem đọc **72°C → 200**.

## 4. Project hiện tại bảo vệ đến đâu?

| Case | Kiểm chứng bằng code hiện tại | Kết luận |
| --- | --- | --- |
| 1 | Sai mật khẩu: **401**; điều khiển chưa đăng nhập: **403**; operator hợp lệ: **200**, chỉ ghi vào MQTT giả | Có xác thực trước khi điều khiển |
| 2 | Viewer đọc snapshot: **200**; sửa ngưỡng: **403**, dữ liệu giữ nguyên; operator sửa: **204** | Có phân quyền trên dashboard |
| 3 | Telemetry A bị sửa từ 95°C thành 25°C vẫn được bộ nhận chấp nhận; JSON chứa NaN bị từ chối | **`LIMITATION_CONFIRMED`: chưa có HMAC trên pipeline** |
| 4 | Bộ nhận nhận seq 1, seq 2 rồi từ chối seq 1; giữ 95°C | Có kiểm tra thứ tự trước bước ghi AAS; đây không phải HTTP 409 từ broker |
| 5 | 5 lần đăng nhập sai trả **401**, lần thứ 6 trả **400**; sau 60 giây đăng nhập lại được | Có giới hạn lỗi đăng nhập theo tiến trình; chưa phải giới hạn mọi API và không trả 429 |

**`PASS` nghĩa là kết quả đúng với kiểm tra đã nêu, không chứng minh toàn hệ thống an toàn.** HMAC và giới hạn 5 yêu cầu/10 giây của báo cáo chỉ được thực hiện trong mô hình lab. HMAC không mã hóa dữ liệu. Project chưa có TLS xuyên suốt; demo này không kiểm tra chống DDoS hay bảo vệ đường Modbus/OPC UA/Serial. Trạng thái chống phát lại trong bộ nhớ không thay thế chính sách lưu bền sau khởi động lại.

## 5. Trình tự thuyết trình khoảng 5 phút

1. **30 giây:** giới thiệu luồng nguồn → gateway → MQTT → adapter → HTTP → BaSyx và snapshot về dashboard.
2. **2 phút:** chạy `--scope model`, giải thích 5 dòng kết quả trước/sau bảo vệ ở bảng trên.
3. **2 phút:** chạy `--scope project`, chỉ ra xác thực, phân quyền và chặn phát lại đang có; dùng case 3 giải thích khoảng trống HMAC.
4. **30 giây:** mở JSON kết quả, nêu phần đã kiểm chứng và phần cần triển khai tiếp nếu đưa ra môi trường thật.

Muốn kiểm tra thêm **xác thực/ACL trên broker thật**, dùng bài tích hợp riêng:

```bash
./.venv/Scripts/python.exe -B AAS_Demo_Workspace/check_mqtt_integration.py --run
```

Bài này cần Docker, dùng stack kiểm thử riêng (MQTT **1886**, BaSyx **18082**), kiểm tra MQTT/BaSyx và dùng Serial giả; không xác nhận phần cứng thật, HMAC hoặc TLS. Không cần chạy bài này cho demo offline ở trên.

**Tham khảo:** [Workflow hệ thống](WORKFLOW_IOT_DIGITAL_TWIN.md) · [Topic MQTT](MQTT_TOPICS.md) · [Mật khẩu vận hành](HUONG_DAN_MAT_KHAU_VAN_HANH.md).
