# Nội dung triển khai để nhóm làm PPT

Phạm vi: mã nguồn, cách triển khai và kết quả; không lặp lại lý thuyết giao thức. Các chức năng V1.4 mới kiểm tra offline, cần xác nhận giao diện và vận hành thật trước khi ghi là nghiệm thu.

## 1. Các chương trình trong hệ thống

**Chữ trên slide:** A/B: simulator và adapter gốc của Dương; C: firmware ESP32 và continuous_c.py; dashboard: server.py, history_store.py và giao diện web. VS Code gom lệnh chạy vào task 00.

**Lời trình bày:** Mỗi nguồn có nhiệm vụ riêng. A/B giữ mã adapter ban đầu; phần C bổ sung thu thập Serial, truyền MQTT, cập nhật AAS và nhận lệnh bàn phím. Dashboard đọc hồ sơ chung trên BaSyx.

**Hình:** sơ đồ các tiến trình và ảnh danh sách task, không chèn nguyên file code dài.

## 2. Thu thập và cập nhật C

**Chữ trên slide:** ESP32 → USB Serial → Python → MQTT → xử lý C → HTTP cập nhật BaSyx. Sequence và mã phiên giúp phân biệt các lần chạy. Hai submodel riêng cho motor và môi trường.

**Lời trình bày:** continuous_c.py gồm các luồng thu thập, nhận MQTT, ghi motor/môi trường và kiểm tra lại. Cùng tiến trình nhưng vai trò được tách; điều này không có nghĩa hệ thống đã được kiểm thử công nghiệp 24/7.

**Hình:** terminal có PATCH fresh và hai ô C/DHT.

## 3. Lệnh motor và giới hạn đo

**Chữ trên slide:** F/R/S nhập tại terminal Python; lệnh đi qua Serial. S ngắt kích cuộn dây. CommandedSteps là số bước lệnh phát, không phải encoder.

**Lời trình bày:** Đã thử quay hai chiều và dừng giữa chừng trên phần cứng. Không tuyên bố điều khiển qua MQTT hoặc điều khiển vị trí vòng kín.

**Hình:** đoạn video phần cứng và trạng thái dashboard.

## 4. Chất lượng dữ liệu

**Chữ trên slide:** Tuổi mẫu dựa LastReceivedAt; motor 3 giây, DHT 6 giây; đọc lại API không làm mới timestamp. DHT phụ thuộc luồng C. A/B chưa có freshness.

**Lời trình bày:** Cờ fresh cũ có thể còn lưu trong AAS khi chương trình dừng. Dashboard tự tính tuổi mẫu để tránh hiển thị dữ liệu cũ như dữ liệu đang truyền.

**Bằng chứng:** ảnh C/DHT stale sau ngắt và fresh sau chạy lại; A/B tiếp tục theo xác nhận quan sát người dùng. Không suy ra thời gian phục hồi chính xác từ ảnh rời.

## 5. Dashboard và lưu trữ

**Chữ trên slide:** Đọc nền dùng bộ đệm chung; SQLite lưu qua khởi động; chọn thiết bị/thông số/khoảng thời gian; biểu đồ và CSV; nhật ký trạng thái.

**Lời trình bày:** Đây là lịch sử quan sát tại dashboard, không phải toàn bộ mẫu phát từ thiết bị. Không có thu thập khi server tắt. A/B được ghi rõ là mô phỏng, C/DHT là phần cứng thật.

**Trạng thái:** V1.3 đã được người dùng xác nhận chạy. Lịch sử A/B/C và các mục giao diện V1.4 chờ xác nhận thật.

## 6. Cảnh báo môi trường V1.4

**Chữ trên slide:** Đặt ngưỡng nhiệt độ/độ ẩm; lưu cấu hình; ghi đổi trạng thái. Chỉ đánh giá mẫu DHT fresh; mất dữ liệu chuyển unknown.

**Lời trình bày:** Cảnh báo giám sát không tự dừng motor. DHT đo không khí, ngưỡng do người vận hành lựa chọn, không phải thông số bảo vệ cuộn dây.

**Hình cần bổ sung:** thử ngưỡng dưới/trên giá trị hiện tại và nhật ký high → normal. Chỉ ghi kết quả sau khi thực hiện thật.

## 7. Bảo mật MQTT đã kiểm thử

**Chữ trên slide:** motorc_live có quyền đọc/ghi đúng phạm vi topic; mật khẩu nằm ngoài repo; chặn ẩn danh, sai mật khẩu, publish và nhận ngoài quyền. Chưa TLS.

**Bằng chứng:** JSON thứ nhất ghi 5 PASS và một INCONCLUSIVE về subscribe; JSON thứ hai chứng minh chặn chuyển 3 bản tin ngoài quyền trong 5 giây, với 2 kiểm tra đúng quyền trước/sau. Không sửa JSON đầu thành toàn PASS.

**Lời trình bày:** Broker có thể chấp nhận đăng ký topic nhưng lọc bản tin khi chuyển. Vì vậy cần kiểm thử chuyển bản tin có đối chứng, không chỉ nhìn SUBACK. Tài khoản thử đã được xóa theo output thao tác.

## 8. Tổng hợp kết quả và phần chưa hoàn tất

**Đã có bằng chứng:** khởi động chung VS Code; C quay/dừng; stale/phục hồi; MQTT xác thực/ACL; V1.3 lưu lịch sử chạy được theo xác nhận người dùng.

**Cần xác nhận tiếp:** giao diện/CSV/cảnh báo V1.4 và đăng nhập/điều khiển web V1.5 trên máy thật. **Giới hạn:** chưa encoder, TLS, 2FA, quản lý nhiều tài khoản hay kiểm thử dài hạn; lịch sử là quan sát dashboard, không bảo đảm thu đủ mọi mẫu thiết bị; độ trễ môi trường còn để sau.

**Câu kết:** Phần triển khai tạo một luồng giám sát thống nhất qua AAS cho nguồn khác giao thức, có phần cứng thật, phân biệt dữ liệu cũ và kiểm soát truy cập MQTT theo topic.

## 9. Bổ sung phần mềm V1.5 — đăng nhập và điều khiển web

**Chữ trên slide:** Viewer đọc dữ liệu/lịch sử/CSV. Operator đăng nhập để gửi F/R/S và sửa ngưỡng. Dashboard chuyển lệnh tới chương trình C đang giữ COM3 qua bridge local có token; không điều khiển qua MQTT.

**Lời trình bày:** Mật khẩu web lưu dạng scrypt có salt ngoài repo. Phiên một giờ, cookie HttpOnly/SameSite; kiểm tra Origin và CSRF cho thao tác ghi. Lệnh có mã riêng, hết hạn nếu chờ quá một giây; S thay lệnh đang chờ. Mất phản hồi không tự gửi lại. Đã gửi Serial không đồng nghĩa motor thực hiện đúng vì chưa có encoder.

**Bằng chứng hiện có:** 29 kiểm thử dashboard/auth và 34 kiểm thử C/bridge/mapping chạy offline đạt. Serial và HTTP bridge được giả lập trong test. Chưa nghiệm thu điều khiển web trên phần cứng; không dùng kết quả quay bằng terminal để thay bằng chứng web.

**Hình cần bổ sung:** màn hình viewer, operator đăng nhập, F/R/S và video motor thật; thử viewer không được điều khiển. Phạm vi hiện tại là một operator trên máy local, chưa phải hệ thống tài khoản nhiều người hay triển khai Internet.
