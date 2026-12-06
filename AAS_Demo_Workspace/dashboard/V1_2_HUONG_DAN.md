# Dashboard V1.2 – lịch đọc độc lập và lịch sử môi trường

## Thay đổi đã triển khai

- C có worker đọc riêng; chờ 0,1 giây sau mỗi phản hồi. Một worker khác đọc DHT (chờ tối thiểu 3 giây), A/B (10 giây) sau mỗi phản hồi. Đây không phải chu kỳ lấy mẫu chính xác; thời gian API và lịch worker được cộng thêm.
- Trình duyệt đọc bộ đệm chung mỗi 0,5 giây sau phản hồi, không tự tạo thêm truy vấn BaSyx. Nút Đọc lại cập nhật giao diện từ bộ đệm, không ép đọc thiết bị.
- Mỗi lần trả bộ đệm đều tính lại tuổi từ LastReceivedAt gốc. Không làm mới timestamp hay nâng ngưỡng. DHT vẫn phụ thuộc C và cùng BridgeRunId.
- Hai worker GET đối soát của continuous_c chờ 10 giây sau lượt đọc thay vì 1 giây. PATCH vẫn hoạt động độc lập. Đối soát thưa hơn chỉ xác minh các snapshot quan sát được, không chứng minh mọi mẫu đều đã được đọc lại.
- Biểu đồ nhiệt độ/độ ẩm DHT và CSV chứa tối đa 1.200 bản ghi quan sát. Loại bỏ bản ghi trùng cùng phiên/sequence/timestamp/trạng thái. Dữ liệu stale/error/unknown/unavailable có ô số trống và ngắt nét. Không nối khác phiên hoặc khoảng quan sát >6 giây.
- Lịch sử nằm trong RAM của server; mở tab lại không mất, khởi động lại server sẽ mất. Xuất CSV trước khi tắt nếu cần giữ. Đây là lịch sử các mẫu dashboard quan sát được, không phải bộ thu tất cả mẫu cảm biến.
- A/B vẫn ghi chưa xác định độ mới; dữ liệu A/B có thể là dữ liệu cũ. Giao diện có thời điểm đọc API trong phần chi tiết.

## Chạy bản mới

Giữ A/B, sync, Docker và MQTT chạy. Không nạp lại firmware.

1. Tại terminal C: gửi S + Enter, rồi Ctrl+C. Chạy lại:

```powershell
cd C:\Users\Admin\Documents\ChatGPT\IoT\AAS_Demo_Workspace\motor_c
& 'C:\Users\Admin\IIoT_AAS_Demo\.venv312\Scripts\python.exe' -B continuous_c.py --port COM3 --control
```

2. Tại terminal dashboard: Ctrl+C, rồi chạy lại:

```powershell
cd C:\Users\Admin\Documents\ChatGPT\IoT\AAS_Demo_Workspace\dashboard
& 'C:\Users\Admin\IIoT_AAS_Demo\.venv312\Scripts\python.exe' -B server.py
```

3. Mở http://127.0.0.1:8090 và Ctrl+F5. Ban đầu các ô có thể đang chờ lượt đọc đầu. Đợi 20 giây rồi quan sát trong 2 phút.

## Kiểm tra thật cần thực hiện

| Thử | Kỳ vọng | Trạng thái bản V1.2 |
|---|---|---|
| Chạy A/B/C trong 2 phút | Sequence tiếp tục tăng; ghi nhận số lần C stale và tuổi mẫu | Chờ người dùng chạy |
| Mở thêm tab | Không sinh thêm worker đọc BaSyx | Đã kiểm thử logic bộ đệm; chưa đo thật |
| Gửi S rồi Ctrl+C ở C | C/DHT chuyển stale, timestamp giữ nguyên; A/B vẫn được đọc | Chờ thử thật |
| Chạy lại C | Phiên mới; nhận mẫu mới rồi fresh; biểu đồ không nối qua phiên | Chờ thử thật |
| Xuất CSV | Có thời điểm, phiên, sequence, quality; mẫu lỗi/cũ không tạo số đo mới | Đã kiểm thử offline; chờ dùng thật |

23 test dashboard và 27 test continuous/environment đạt offline. JavaScript được kiểm tra cú pháp. Các test dùng dữ liệu giả lập, không phải bằng chứng vận hành thực. Chưa kiểm tra hình thức giao diện bằng trình duyệt trong phiên triển khai.

## Số liệu trước sửa do người dùng cung cấp

| Phép đo xen kẽ, 5 lượt mỗi chế độ | Đọc trung bình | Tuổi C trung bình |
|---|---:|---:|
| C_ONLY | 1,078 s | 1,358 s |
| ALL_4 | 1,578 s | 1,769 s |

FULL và VALUE đều khoảng 0,98 giây dù kích thước khác nhau. Chưa có số liệu sau sửa. Bộ đệm giảm số truy vấn do trình duyệt nhưng bản thân cũng có tuổi; không đảm bảo C luôn fresh khi BaSyx chậm. Không được diễn giải stale là chắc chắn thiết bị mất kết nối.
