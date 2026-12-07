# Bản cập nhật ABC — 05/12/2026

Bản mã hiện hành để anh Dương xem: C thật chạy liên tục, điều khiển F/R/S qua Serial, dashboard A/B/C/DHT và xuất CSV môi trường.

## Đã kiểm tra
- 32 kiểm thử offline phần C/điều khiển/freshness đã qua sau khi hoàn nguyên DHT về 6 giây.
- 23 kiểm thử dashboard đã qua.
- Người dùng xác nhận task khởi động VS Code chạy được trên máy thật.
- Người dùng đã thử quay hai chiều và dừng giữa chừng; đây không phải phép đo độ chính xác cơ khí.

## Cấu hình hiện hành
Motor C: 3 giây; DHT: 6 giây. DHT vẫn phụ thuộc luồng truyền C; mất truyền quá 3 giây có thể làm DHT stale. Lỗi trễ môi trường để xử lý sau, chưa khẳng định đã khắc phục.
Dashboard V1.3 lưu quan sát DHT trong SQLite qua các lần khởi động, tối đa 100.000 dòng; biểu đồ hiển thị 1.200 dòng mới nhất theo bộ lọc. CSV xuất theo khoảng thời gian. Chưa có lịch sử phép đo A/B.

## Chạy trên máy hiện tại
Mở AAS-Demo.code-workspace trong VS Code, Ctrl+Shift+B, chọn 00 - Bat dau demo ABC.
Xem [hướng dẫn VS Code](docs/VS_CODE_START.md). Cắm COM3 và đóng Serial Monitor.
Task mở Docker nếu cần rồi khởi động container hiện có; không tạo lại container, không tự quay motor.
Khi nghỉ: xuất CSV, nhập S + Enter trong terminal C, kiểm tra dừng; Ctrl+C ở C và dashboard; task 08 dừng A/B/sync.

## Khi chuyển sang máy khác
Đây là snapshot môi trường Windows đang chạy, chưa phải bộ cài một lệnh cho máy mới.
project.json, workspace và start_infra.ps1 chứa đường dẫn của máy Admin; phải sửa Python, nguồn A/B, BaSyx và bằng chứng kiểm tra theo máy đích.
demo.py xác minh hash nguồn và định danh container từ evidence/runtime của máy gốc. Các dữ liệu này không đi kèm repo; cần chuẩn bị cấu hình/baseline hợp lệ trước khi dùng task tổng.
Mã A/B gốc vẫn nằm ở ../01_ABC_2026-11-22/01_AB_Duong/04_Ma_nguon_Duong.
Mô hình C phải được tạo trước theo tài liệu bàn giao phần cứng; continuous_c.py kiểm tra mô hình, không tự bootstrap.
Các task 09–14 thuộc C mô phỏng cũ; task 00 dùng C thật.
requirements.txt liệt kê các phiên bản Python package của môi trường hiện hành; dashboard chỉ dùng thư viện chuẩn.

## Giới hạn
Không có encoder xác nhận chuyển động. DHT đo không khí, không phải nhiệt độ cuộn dây.
Giữ kiến trúc A/B của Dương. Đã kiểm thử xác thực MQTT và ACL ngày 06/12/2026; chưa triển khai TLS.
Tài liệu lịch sử có thể ghi ngưỡng/chu kỳ cũ; cấu hình hiện hành ở trên là mốc tham chiếu.
Không đưa log chạy, state, khóa tiến trình, môi trường ảo hay dữ liệu máy chủ vào snapshot.


## Cấu hình mẫu đã làm sạch
Snapshot công khai dùng `python` từ PATH và `project.example.json`. Sao chép thành `project.json`, điền đường dẫn tuyệt đối trên máy đích và chọn đúng môi trường Python trước khi chạy. Workspace chỉ mở thư mục snapshot. Bản chạy trên máy hiện tại không bị thay đổi.


## Bảo mật MQTT — cập nhật 06/12/2026

Đã kiểm thử tài khoản và quyền đọc/ghi topic trên broker thật. Xem [hướng dẫn và kết quả](docs/MQTT_SECURITY_2026-12-06.md). Hai JSON bằng chứng được lưu trong `evidence/mqtt-security/`. Tài khoản kiểm thử đã được thu hồi theo output thao tác của người dùng. Chưa triển khai TLS.


## Dashboard V1.3

[Lịch sử bền vững, bộ lọc thời gian, CSV và nhật ký trạng thái](dashboard/V1_3_HISTORY.md). 25 kiểm thử offline đạt; cần khởi động lại riêng task 17 để áp dụng trên máy demo. Không đưa database cá nhân lên Git.


## Dashboard V1.4 — bản nâng cấp hiện hành

- [Hướng dẫn giao diện, lịch sử thiết bị và cảnh báo](dashboard/V1_4_WORKSPACE.md).
- [Nội dung triển khai dành cho nhóm làm PPT](docs/NOI_DUNG_TRIEN_KHAI_CHO_PPT.md), không lặp phần lý thuyết.
- 5 mục điều hướng; lịch sử A/B/C/DHT, biểu đồ, thống kê trên phần dữ liệu hiển thị và CSV theo thiết bị; ngưỡng DHT lưu trong SQLite và nhật ký cảnh báo.
- 27 kiểm thử offline đạt. V1.3 đã được người dùng xác nhận chạy; V1.4 cần xác nhận giao diện/vận hành thật sau khi khởi động lại riêng task 17.
- Dashboard nay có POST cấu hình ngưỡng local (Origin/token); không ghi AAS hoặc gửi lệnh motor. Chưa có tài khoản web. Các mô tả RAM-only/chưa có lịch sử A/B phía trên là lịch sử phiên bản cũ, được thay bằng hướng dẫn V1.4.


## Dashboard V1.5 — bản hiện hành

[Hướng dẫn kích hoạt đăng nhập và điều khiển web](dashboard/V1_5_CONTROL.md). Viewer đọc dữ liệu; operator gửi F/R/S và sửa ngưỡng. Bridge local chuyển lệnh tới chương trình C giữ COM3. Mật khẩu và token nằm ngoài repo. Các mô tả chưa có tài khoản/không gửi lệnh ở phiên bản cũ không còn áp dụng cho V1.5.

29 kiểm thử dashboard/auth và 34 kiểm thử C/bridge đạt offline; cần nghiệm thu giao diện và motor thật sau khi khởi động lại task 16/17. Nội dung PPT trong docs đã cập nhật, ghi rõ giới hạn bằng chứng.
