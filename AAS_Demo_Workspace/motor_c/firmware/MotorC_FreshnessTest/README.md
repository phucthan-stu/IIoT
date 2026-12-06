# Kiểm thử Serial FRESH → STALE → FRESH

Đây là sketch thử riêng, không thay firmware MotorC_SerialTelemetry gốc.
Sketch luôn giữ motor nghỉ, bỏ qua lệnh Serial; không cần cấp nguồn motor.

1. Dừng Python bằng Ctrl+C nếu còn chạy.
2. Mở MotorC_FreshnessTest.ino trong Arduino IDE. Giữ cấu hình board ESP32-C3 và USB đã dùng thành công, chọn COM3, bấm Upload.
3. Đóng Serial Monitor/Plotter. Chạy serial_logger.py --port COM3 --stale-after 2 bằng Python của dự án.
4. Chờ khoảng 20 giây: dự kiến DATA FRESH → DATA STALE → DATA FRESH, sau đó Ctrl+C.

Sketch gửi 10 dòng, hoàn tất dòng cuối rồi tạm dừng telemetry 5 giây, tự gửi lại. Chỉ thử một lần mỗi lần reset. Nếu Serial Monitor đã tiêu thụ 10 dòng trước Python, đóng Monitor và chạy Python rồi bấm RESET một lần; nếu RESET làm cổng USB mất kết nối thì dừng và báo lỗi, không coi là đạt.

Đạt khi freshness.jsonl ghi fresh → stale → fresh trong cùng một lượt capture, raw/records khớp, không lỗi JSON. Sequence dự kiến liên tục qua khoảng im lặng; uptime_ms nhảy khoảng 5 giây. Có thể có dữ liệu USB đệm nên cần đối soát log thay vì chỉ nhìn màn hình.

Đã kiểm tra cấu trúc vòng lặp chỉ nghỉ và phép tính khoảng thời gian tại biên/rollover. Chưa biên dịch bằng ESP32 toolchain hoặc chạy phần cứng trong phiên trợ lý; Arduino IDE phải Upload thành công trước khi thử.

Sau khi chốt thử nghiệm, nạp lại MotorC_SerialTelemetry.ino gốc để dùng các lệnh motor. Không dùng sketch thử cho demo vận hành.
