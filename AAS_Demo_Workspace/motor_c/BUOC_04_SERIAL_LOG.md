# Bước 4: ESP32 → USB Serial → Python ghi log

Ngày 24/11/2026 (Việt Nam). Dùng firmware MotorC_SerialTelemetry hiện có, COM3, 115200 baud. Chưa nối MQTT/BaSyx, chưa thay đổi firmware hoặc nguồn A/B.

## Chạy trong PowerShell của bạn

Đóng Serial Monitor/Serial Plotter của Arduino IDE trước. Một cổng không được đồng thời dùng bởi Monitor và Python. Bộ đọc này không có chức năng gửi f/r/s. Lượt đầu chỉ thu trạng thái idle; không cần motor quay.

```powershell
& 'C:\Users\Admin\IIoT_AAS_Demo\.venv312\Scripts\python.exe' -m pip install -r 'C:\Users\Admin\Documents\ChatGPT\IoT\AAS_Demo_Workspace\motor_c\requirements-serial.txt'
& 'C:\Users\Admin\IIoT_AAS_Demo\.venv312\Scripts\python.exe' -B 'C:\Users\Admin\Documents\ChatGPT\IoT\AAS_Demo_Workspace\motor_c\serial_logger.py' --port COM3
```

Chờ khoảng 10 dòng rồi Ctrl+C. Chương trình in đường dẫn thư mục mới `evidence/serial-c-<UTC>-<id>/`:

- `raw.bin`: byte gốc đã đọc từ cổng, kể cả dòng sai hoặc dòng cuối chưa đủ. Không phải log chép từ ảnh.
- `records.jsonl`: mỗi dòng hoàn chỉnh có thời điểm PC xử lý nhận dòng, kết quả kiểm tra và payload nếu hợp lệ.
- `summary.json`: số byte, dòng hoàn chỉnh/hợp lệ/sai, cảnh báo sequence, trạng thái kết thúc và lỗi nếu có.

`valid_lines + invalid_lines = complete_lines`. Dòng cuối thiếu LF không tính là dòng hoàn chỉnh; kiểm tra `trailing_partial_bytes` và `trailing_line_overflow`. `raw.bin` giữ cả phần đó. Dòng quá 4096 byte được bỏ khỏi bộ đệm parser đến LF nhưng vẫn lưu thô. Timeout không cắt dòng JSON thành nhiều mẫu.

Khi không mở được cổng, summary ghi lỗi; raw/records có thể chưa được tạo. Khi mất USB chương trình kết thúc và ghi summary, không tự kết nối lại. Nếu tiến trình bị kill hoặc mất điện, summary có thể chưa được ghi; không coi lượt đó hoàn tất.

## Đọc code từng phần

- `validate_line()`: kiểm đúng 8 trường firmware, kiểu và miền giá trị; từ chối trường dư/thiếu, khóa trùng, số bool giả int. Hợp lệ ở đây là đúng cấu trúc, không xác nhận động cơ chuyển động.
- `Lines.feed()`: ghép nhiều đoạn USB thành dòng kết thúc bằng LF.
- `capture()`: đọc byte, lưu raw, gọi validator, lưu bản ghi và đếm. Không có `Serial.write()`.
- `self_test()`: dữ liệu tổng hợp kiểm parser offline, không mở cổng và không tạo bằng chứng phần cứng.

`pc_received_at` là giờ UTC trên PC lúc xử lý dòng hoàn chỉnh, có thể trễ do đệm USB/phần mềm. Đây chưa phải Property `LastReceivedAt` trên BaSyx. `uptime_ms` thuộc ESP; không thể trừ trực tiếp hai loại thời gian đó.

`capture_id` xác định lượt ghi trên PC, KHÔNG phải `SessionId` của ESP. Sequence không liên tục chỉ tạo cảnh báo và vẫn lưu bản ghi; không tự kết luận reset, mất mẫu hay phiên mới. Bộ đọc này chưa có freshness/watchdog, không dùng sự im lặng để khẳng định motor dừng.

Mở cổng có thể tác động DTR/RTS/reset tùy board/driver. Nếu sequence bắt đầu lại cần kiểm tra, không suy ra Python đã gửi lệnh motor. Chương trình không gửi byte điều khiển; cũng không bảo đảm board không reset khi mở cổng.

## Trạng thái kiểm tra khi tạo

Parser được kiểm tra offline bằng `--self-test`. Chưa thu Serial thật bằng chương trình này. Lệnh pip trong phiên trợ lý gặp `[WinError 5] Access is denied` tại `.venv312/Lib/site-packages/serial`; chưa xác nhận cài xong. Không sửa ACL hoặc cấu hình hệ thống. Chạy lệnh cài bên trên trong terminal thường của bạn trước khi thu.

## Cập nhật 25/11/2026: theo dõi fresh/stale

Chạy như trước, thêm `--stale-after 2` nếu muốn chỉ rõ ngưỡng (mặc định 2 giây).
- `waiting`: chưa nhận mẫu hợp lệ và chưa hết ngưỡng chờ.
- `fresh`: vừa nhận dòng JSON hoàn chỉnh, hợp lệ theo schema.
- `stale`: từ lúc mở cổng hoặc lần nhận mẫu hợp lệ cuối đã qua ít nhất 2 giây.
- Nhận mẫu hợp lệ trở lại tự chuyển `fresh`. Dòng sai, byte rời và timeout đọc không làm mới bộ đếm.

Dùng đồng hồ monotonic trên PC; vòng đọc timeout 0,25 giây nên thời điểm báo có thể trễ thêm do vòng đọc/lập lịch. Đây là độ mới theo lúc PC xử lý mẫu, không chứng minh tuổi dữ liệu tại nguồn; mẫu trùng sequence vẫn hợp lệ về schema và có cảnh báo sequence như trước.

`freshness.jsonl` ghi mỗi lần đổi trạng thái; `summary.json` bổ sung ngưỡng, trạng thái cuối, số lần đổi trạng thái và thời điểm PC nhận mẫu hợp lệ cuối. Ba file dữ liệu cũ giữ ý nghĩa như trước. Trạng thái cuối chỉ phản ánh lúc ghi, không tiếp tục cập nhật sau khi chương trình dừng.

Rút USB có thể gây lỗi Serial và kết thúc chương trình ngay; khi đó xem `status/error`, không yêu cầu phải có sự kiện stale. Chưa có tự kết nối lại. Stale không có nghĩa motor dừng. Không gửi lệnh motor, không nối MQTT ở bước này.

Đã PASS self-test và kiểm thử capture bằng Serial giả: nhận hợp lệ → nhận sai sau ngưỡng → im lặng → nhận lại hợp lệ; sự kiện fresh → stale → fresh, byte thô giữ nguyên. Chưa kiểm thử watchdog trên phần cứng thật.
