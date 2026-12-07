# Nguồn hình ảnh sản phẩm và bảo mật

## Ảnh chụp dashboard

Chụp trực tiếp trang `http://127.0.0.1:8090` ngày **08/12/2026**, khoảng **01:22 (UTC+7)**, bằng trình duyệt ở kích thước 1440 px. Ảnh giữ nguyên nội dung trang; không thay số liệu hoặc trạng thái.

| File | Nội dung | Phạm vi |
| --- | --- | --- |
| `dashboard-overview.png` | Tổng quan, 4/4 nguồn đã đối soát, nhãn fresh và baseline Digital Twin C | A/B/C và môi trường mô phỏng; chưa có lệnh C trong phiên |
| `dashboard-history.png` | Biểu đồ lịch sử nhiệt độ/độ ẩm | Dữ liệu môi trường giả lập; không phải cảm biến thật |
| `dashboard-control.png` | Điều khiển C ở quyền người xem | Chưa đăng nhập; không gửi F/R/S |

Thông tin thời điểm và tóm tắt API tại lúc chụp: `capture-info.json`. API được đọc sau loạt ảnh nên timestamp/giá trị không nhất thiết trùng từng khung hình. Bản tóm tắt không chứa mật khẩu hoặc token.

## Đồ họa bảo mật

`security-cases.svg` diễn giải các kết quả trong báo cáo:

`AAS_Demo_Workspace/state/security-demo/report-20261207T180739Z-a6aa4f.json`

Báo cáo sinh lúc **01:07:39 ngày 08/12/2026 (UTC+7)** từ `security_demo.py`. File gốc nằm trong thư mục state được Git bỏ qua. Các kết quả được chép vào bảng dưới để tài liệu vẫn đọc được khi chuyển máy.

| Case | Mô hình chưa bảo vệ | Mô hình có bảo vệ | Code project offline |
| --- | --- | --- | --- |
| 1 | Ghi 25°C được nhận, 204 | 401, giữ 69,5°C | Login sai 401; control ẩn danh 403; operator 200; chỉ ghi MQTT giả |
| 2 | Viewer ghi được, 204 | 403, giữ 69,5°C | Viewer đọc 200, sửa ngưỡng 403; operator sửa 204 |
| 3 | Nhận giá trị đã sửa 25°C | HMAC chặn 400, giữ 69,5°C | Vẫn nhận 25°C: `LIMITATION_CONFIRMED`; JSON NaN bị loại |
| 4 | Phát lại khiến 95°C về 25°C | 409, giữ 95°C | Mẫu cũ bị loại; giữ 95°C trước bước ghi AAS |
| 5 | Nhận 12/12 yêu cầu | Nhận 5, chặn 7 với 429 | 5 lần login sai 401; lần thứ 6 trả 400; hồi phục sau 60 giây |

Đối chứng mô hình: ghi 72°C trả 204, đọc lại 72°C trả 200. Phần lab và code project đều chạy offline; không phát lưu lượng tấn công, không ghi vào AAS vận hành và không gửi lệnh motor. HMAC/giới hạn tải tổng chưa được triển khai vào pipeline. Không dùng hình này làm bằng chứng TLS, chống DDoS hoặc kiểm chứng board thật.
