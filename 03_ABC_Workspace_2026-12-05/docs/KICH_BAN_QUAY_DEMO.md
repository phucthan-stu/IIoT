# Kịch bản quay demo ABC (khoảng 2 phút)

## Chuẩn bị

Chạy task 00 trong workspace VS Code hiện hành. Mở dashboard http://127.0.0.1:8090/ và terminal task 16. Chờ C và DHT có dữ liệu fresh. Đặt camera thấy ESP32, ULN2003, motor và DHT11; gắn dấu nhỏ trên trục để dễ nhìn chuyển động. Đóng các cửa sổ có mật khẩu. Không chạy lại script tạo tài khoản khi quay.

## Cảnh và lời nói

| Cảnh | Thao tác | Kết quả cần thấy | Lời nói gợi ý |
|---|---|---|---|
| 1 — Tổng quan, 20 giây | Hiện cả 4 ô dashboard; chờ A/B đổi số | A/B mô phỏng và C/DHT có dữ liệu | Hệ thống tích hợp hai nguồn mô phỏng Modbus TCP, OPC UA và nguồn phần cứng thật qua MQTT. Adapter ánh xạ dữ liệu vào hồ sơ AAS; dashboard đọc qua API BaSyx. |
| 2 — Phần cứng, 30 giây | Ở task 16 nhập F + Enter, quan sát quay; nhập R + Enter; nhập S + Enter khi đang quay | Trục đổi chiều và dừng; dashboard cập nhật trạng thái khi nhận được mẫu | Lệnh quay và dừng đi trực tiếp qua Serial. Trạng thái phần cứng được gửi qua MQTT rồi cập nhật lên AAS. Bộ đếm là số bước lệnh đã phát, chưa phải vị trí đo bằng encoder. |
| 3 — Ngắt và phục hồi, 35–50 giây | Sau S, Ctrl+C ở C; giữ A/B và dashboard chạy; đợi stale; chạy lại riêng task 16 | C/DHT stale, A/B tiếp tục đổi; sau khởi động C/DHT fresh | Khi luồng C dừng, dashboard nhận biết dữ liệu cũ theo tuổi mẫu. Hai nguồn A/B vẫn hoạt động. Khi C chạy lại, dữ liệu mới xuất hiện mà không cần khởi động lại toàn hệ thống. |
| 4 — Lịch sử, 15 giây | Kéo tới lịch sử môi trường, bấm Xuất CSV | File CSV tải được; mở nếu cần | Lịch sử này ghi nhận nhiệt độ và độ ẩm môi trường để xem lại. DHT đo không khí, không đo nhiệt độ cuộn dây motor. |
| 5 — Bảo mật, 15 giây | Hiện bảng kết quả bảo mật hoặc JSON bằng chứng đã có | Các kết quả xác thực và ACL | Đã kiểm thử từ chối đăng nhập ẩn danh, sai mật khẩu và gửi nhận ngoài quyền topic. Chưa triển khai TLS. |

Nếu dashboard không bắt được trạng thái stepping trong một lệnh ngắn, quay rõ phần cứng và terminal rồi đợi dữ liệu cập nhật; không diễn giải dashboard là phản hồi tức thời. Không cắt ghép để tạo cảm giác độ trễ thấp hơn thực tế.

## Bằng chứng để đưa lên slide

| Nội dung | Bằng chứng hiện có | Giới hạn |
|---|---|---|
| Khởi động chung bằng VS Code | Người dùng xác nhận task chạy được | Bản công khai cần cấu hình đường dẫn/baseline khi chuyển máy |
| C/DHT stale rồi fresh | Hai ảnh thử ngắt/chạy lại ngày 05/12 | Không suy ra thời gian phục hồi chính xác từ hai ảnh |
| A/B tiếp tục khi C dừng | Người dùng xác nhận quan sát | Nên quay cả A/B trong cảnh 3 để có bằng chứng hình ảnh |
| MQTT xác thực và chặn ghi | JSON mqtt-20261206T160215Z-c90347.json | Lượt này riêng quyền đọc còn INCONCLUSIVE |
| MQTT chặn nhận ngoài quyền | JSON read-acl-cdd066787bb84bce8babf3bb31f80f40.json | 3 bản tin đối chứng, cửa sổ quan sát 5 giây, 2 kiểm tra hợp lệ trước/sau |
| Thu hồi tài khoản thử | Output xóa security_probe, khôi phục ACL và HUP do người dùng cung cấp | Chưa thử đăng nhập lại tài khoản đã xóa |

Hai JSON bảo mật nằm trong evidence/mqtt-security của bản Git; hướng dẫn chi tiết ở MQTT_SECURITY_2026-12-06.md.

## Câu kết

Mô hình minh họa việc tập trung dữ liệu từ các giao thức khác nhau vào hồ sơ AAS để giám sát thống nhất, nhận biết dữ liệu cũ và kiểm soát truy cập MQTT theo topic.

## Không tuyên bố vượt bằng chứng

- Chưa đo độ chính xác cơ khí, chưa có encoder, không điều khiển vòng kín.
- Không điều khiển motor qua MQTT trong bản hiện hành.
- Motor C dùng ngưỡng 3 giây, DHT 6 giây; độ trễ môi trường còn để xử lý sau.
- CSV môi trường lưu trong RAM, tối đa 1.200 dòng; tải trước khi tắt dashboard. Không phải cơ sở dữ liệu lịch sử đầy đủ, chưa chứa A/B.
- MQTT có tài khoản/ACL; chưa có TLS và không đồng nghĩa toàn bộ BaSyx/API đã được bảo vệ.
