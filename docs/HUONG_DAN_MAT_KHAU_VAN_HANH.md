# Mật khẩu người vận hành dashboard

Project không có mật khẩu mặc định. Bạn tự tạo mật khẩu trên máy đang chạy dashboard.

## 1. Tạo mật khẩu

Mở Git Bash tại thư mục gốc `IIoT`, chạy:

```bash
./.venv/Scripts/python.exe -B AAS_Demo_Workspace/dashboard/operator_auth.py
```

1. Tại `New dashboard operator password (16+ characters):`, nhập mật khẩu ít nhất **16 ký tự**, rồi Enter.
2. Tại `Repeat password:`, nhập lại đúng mật khẩu, rồi Enter.
3. Thông báo `Operator password hash saved outside source tree` xác nhận đã lưu.

Terminal không hiển thị ký tự khi nhập mật khẩu là bình thường. Nếu mật khẩu quá ngắn hoặc hai lần nhập khác nhau, chương trình không lưu thay đổi.

## 2. Đăng nhập

Mở [http://127.0.0.1:8090](http://127.0.0.1:8090), tải lại trang, chọn **Điều khiển C**, nhập mật khẩu vừa tạo và bấm **Đăng nhập vận hành**.

| Vai trò | Quyền |
| --- | --- |
| Người xem, chưa đăng nhập | Xem dữ liệu, lịch sử và tải CSV |
| Người vận hành, đã đăng nhập | Thêm quyền sửa ngưỡng cảnh báo và gửi F/R/S tới gateway C |

Chỉ chạy mô phỏng A/B thì không cần đăng nhập. Đăng nhập không tự khởi động gateway hoặc board C. Muốn điều khiển C cần gateway, mô hình AAS và phần cứng đang hoạt động.

Phiên đăng nhập có hạn **1 giờ**. Sau 5 lần đăng nhập thất bại trong 60 giây, đợi 60 giây kể từ lần thử thất bại gần nhất rồi thử lại.

## 3. Đổi hoặc quên mật khẩu

Chạy lại lệnh ở bước 1 và nhập mật khẩu mới. Mật khẩu mới thay thế mật khẩu cũ, không cần nhập mật khẩu cũ.

Sau khi đổi, khởi động lại riêng dashboard để thu hồi các phiên đăng nhập cũ:

1. Nhấn Ctrl+C tại terminal dashboard.
2. Từ gốc `IIoT`, chạy lại:

```bash
./.venv/Scripts/python.exe -B AAS_Demo_Workspace/dashboard/server.py
```

3. Tải lại trình duyệt và đăng nhập bằng mật khẩu mới.

Nếu dashboard đang chạy bằng task VS Code, dừng và chạy lại task **17 - Dashboard A B C** thay cho lệnh thủ công, tránh mở hai server trên cổng 8090.

## 4. Mật khẩu được lưu ở đâu?

Chương trình chỉ lưu **salt và hash scrypt**, không lưu mật khẩu gốc, tại:

```text
%LOCALAPPDATA%\IIoT_AAS_Demo\operator.json
```

File nằm ngoài repository, theo tài khoản Windows đang chạy chương trình. Mật khẩu vận hành dashboard độc lập với credentials MQTT trong `simulation/.mqtt/`. Không ghi mật khẩu thật vào tài liệu hoặc đưa lên Git.

Đăng xuất hoặc dừng dashboard không tự gửi lệnh dừng motor. Khi sử dụng phần cứng C, gửi **S** và quan sát motor dừng trước khi kết thúc gateway.
