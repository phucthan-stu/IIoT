# Ghi chú học riêng — firmware Motor C

Không phải tài liệu gửi nhóm; không sửa gói bàn giao hoặc bằng chứng cũ.

## Mốc quan sát do người học báo lại

- ESP32-C3 SuperMini, Arduino IDE; IN1/2/3/4 nối GPIO3/4/5/6.
- Motor nhãn 5V, nguồn ngoài 5V–1A, GND chung; ESP32 lấy nguồn USB.
- Đã báo motor quay với f và đảo chiều với r trên sketch thử ban đầu.
- Đã khắc phục Serial sau bước kiểm USB CDC On Boot. Chưa lưu bằng chứng đo tốc độ/góc hoặc video chuyển động trong ghi chú này.

## Các ý đã trao đổi

- Mảng đánh số từ 0. pins[2] tương ứng GPIO5/IN3.
- phases là bảng kích cuộn dây; mỗi hàng gồm mức cho IN1–IN4.
- % lấy số dư phép chia nguyên: 7 % 8 = 7; 16 % 8 = 0. Không lấy phần thập phân.
- phaseIndex = (phaseIndex + direction + 8) % 8 cuộn chỉ số quanh 0–7.
- delay(8) chờ gấp đôi delay(4), tốc độ phát bước giảm xấp xỉ một nửa.
- Ngừng đổi pha không tự ngắt cuộn dây; releaseMotor đặt bốn ngõ LOW.
- 512 là số bước lệnh, chưa xác nhận 512 bước cơ khí. Đây là vòng hở.
- Freshness xác nhận độ mới của dữ liệu, không chứng minh motor không kẹt.
- Chương trình tuần tự vẫn có thể xử lý xen kẽ. Bản cũ giữ loop trong moveMotor khoảng 2 giây; bản mới kiểm lệnh giữa các lần phát bước.
- Dừng khi phần mềm đọc được s không có độ trễ bằng 0; ngắt cuộn không phải phanh giữ trục.

## Bản mới để học và thử

Sketch: [MotorC_NonBlocking.ino](../motor_c/firmware/MotorC_NonBlocking/MotorC_NonBlocking.ino).

- handleSerial(): đọc tối đa một ký tự mỗi lượt; f/r bắt đầu hoặc thay thế bằng 512 bước mới, s hủy số bước còn lại và ngắt kích.
- updateMotor(): nếu đang chạy và đủ 4 ms thì phát một bước, không dùng delay hoặc vòng chạy hết 512 bước.
- loop(): xử lý Serial trước, rồi xét bước/hoàn tất. Bước cuối được giữ đủ khoảng thời gian trước khi ngắt kích.
- millis dùng thời gian từ khi board khởi động, không phải timestamp UTC; phép trừ unsigned chịu được quay vòng đồng hồ.
- Mỗi lệnh hoàn tất tự ngắt kích. Không Wi-Fi/MQTT, không cảm biến phản hồi, không tăng/giảm tốc.
- f/r khi đang chạy thay thế lệnh, không xếp hàng chuyển động. Các ký tự Serial vẫn được đọc theo thứ tự; không gửi một chuỗi dài để thử dừng.
- Bản này chưa biên dịch/nạp hoặc nghiệm thu trên phần cứng khi viết ghi chú. Serial log vẫn có thể gây trễ; đây không phải bảo đảm thời gian thực hay mạch dừng khẩn.

Tiếp theo: người học thử f rồi s trước khi 512 bước hoàn tất, báo kết quả; giải thích từng hàm, mỗi lượt một câu hỏi. Không coi toàn bộ firmware/thread/MQTT đã hiểu.

## Cập nhật sau lượt học và thử

Người học đã báo motor dừng khi gửi s, kèm STOP - coils OFF trên bản NonBlocking. Đây là quan sát người dùng, chưa phải đo độ trễ dừng. Đã trả lời đúng về modulo, chu kỳ loop, thời gian chờ, remainingSteps là bước lệnh, lệnh r thay thế bằng 512 bước mới và s ngắt kích khi được xử lý. Chưa coi đã hiểu toàn bộ firmware.

Bước được chọn tiếp: [MotorC_SerialTelemetry.ino](../motor_c/firmware/MotorC_SerialTelemetry/MotorC_SerialTelemetry.ino), giữ nguyên hai sketch trước, không sửa adapter hoặc broker.

- Giữ f/r/s và 512 bước mỗi lệnh; chỉ xuất JSON, không còn dòng STOP/DONE dạng chữ riêng.
- reportTelemetry chụp trạng thái khoảng mỗi 500 ms khi kết nối Serial và dòng trước đã gửi hết. Gửi từng đoạn tối đa 32 byte theo availableForWrite; không bảo đảm thời gian thực. Nếu Serial chậm, bản tin có thể tới trễ; không ghi lại mọi sự kiện trung gian.
- commanded_steps tăng sau mỗi bước đã phát, cộng cả hai chiều từ khi reset, không reset theo lệnh. Không phải vị trí có dấu hoặc bước đo thực tế. Bộ đếm uint32_t có giới hạn và có thể quay vòng.
- remaining_steps là số bước lệnh còn lại; controller_state stepping/idle là trạng thái chương trình; direction giữ chiều lệnh gần nhất khi idle, ban đầu none.
- coils_energized là trạng thái kích GPIO phần mềm đã yêu cầu, không xác nhận dòng điện cuộn dây. reason là nguyên nhân đổi trạng thái gần nhất: boot/start_command/stop_command/completed.
- sequence đếm bản tin; uptime_ms là millis lúc chụp, không phải UTC và không phải LastReceivedAt. Cả hai khởi đầu lại khi reset (millis cũng quay vòng).
- Đây là JSON học Serial riêng, CHƯA tương thích payload MQTT của adapter hiện tại: chưa có SessionId, timestamp UTC, source_kind và các trường yêu cầu khác. Không đưa trực tiếp vào topic C cũ. Chưa có Wi-Fi/MQTT, không tự gán dữ liệu phần cứng là simulator.
- Không tìm thấy arduino-cli trong PATH lúc tạo bản mới; chưa biên dịch/nạp/thử phần cứng bản SerialTelemetry. Lượt tiếp người dùng nạp bằng Arduino IDE (USB CDC On Boot Enabled), kiểm JSON lúc idle, f rồi s.
