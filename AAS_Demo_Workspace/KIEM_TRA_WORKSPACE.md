# Kết quả kiểm tra workspace – 18/11/2026

| Hạng mục | Kết quả thực tế |
|---|---|
| VS Code CLI | 1.144.0, x64, commit 2c33b50b16c472efe58357d1d2a8a5414bc23fbf; kiểm tra `code --version` thành công. |
| Python | Đã chạy Python 3.12.10 tại đường `.venv312` trong project.json; import thành công requests 2.32.3, pymodbus 3.11.0, asyncua 1.1.8. |
| Đường dẫn | Cả bốn thư mục workspace, Python, thư viện mượn, runtime JSON và ba tệp Compose đều tồn tại. |
| Mã gốc | Hash của aas_sync.py, aas_http.py và hai simulator khớp baseline đã chạy thành công. Không sửa nguồn. |
| Bằng chứng cũ | 115 file được đối chiếu SHA256 với gói bàn giao, đều nguyên vẹn. |
| File workspace | JSON hợp lệ, đủ 8 task, mỗi task terminal dedicated, không có runOn; tự chạy task bị tắt. Chưa xác minh bằng thao tác trực tiếp trong cửa sổ VS Code. |
| Điều phối tiến trình | Đã chạy selftest bằng tiến trình ngủ giả: khóa ngăn trùng, giải phóng khóa, Windows Job kết thúc đúng tiến trình con. Chưa thử đóng VS Code khi chạy các dịch vụ thật. |
| Phát hiện sync ngoài project | Đã chạy kiểm tra chỉ đọc danh sách tiến trình Windows; không thấy sync/recovery bên ngoài. |
| 01 · Kiểm tra môi trường | Đã chạy; qua bước đường dẫn/Python/hash, dừng ở Docker Engine chưa sẵn sàng. Không coi toàn bộ môi trường là PASS. |
| 02 · Start BaSyx | Đã gọi; từ chối trước thao tác start vì không kết nối được pipe dockerDesktopLinuxEngine. Không container nào được khởi động/thay đổi trong lượt tổ chức này. |
| 03 / 04 · Simulator A/B | Chưa chạy qua workspace mới. Đã xác minh đường dẫn, hash, thư viện và cú pháp bộ điều phối; không thay bằng kết luận runtime. |
| 05 · Sync | Chưa chạy qua workspace mới, chưa PATCH dữ liệu. Logic nguồn giữ nguyên; đường chạy mới cần nghiệm thu khi Docker sẵn sàng. |
| 06 · Viewer | Chưa mở trình duyệt qua task; cổng 3000 chưa có listener tại lúc kiểm tra. |
| 07 · Recovery | Chưa chạy phép thử. Đã tạo bản sao tạm và kiểm tra cú pháp/đường baseline, sau đó dọn bản sao tạm; chưa tạo kết quả recovery mới. |
| 08 · Dừng | Đã chạy khi không có dịch vụ của workspace: kết thúc bình thường, danh sách dừng rỗng. Cơ chế đóng Job được thử riêng bằng tiến trình giả; chưa kiểm thử end-to-end dừng A/B/sync thật qua task. |

Cổng 15020, 4840, 8082 và 3000 không có listener tại lúc kiểm tra. Không tự mở Docker Desktop hoặc chạy toàn bộ kịch bản. Không pull/build/recreate, không thay volume, không chạy bootstrap hoặc ghi dữ liệu BaSyx trong lượt này.

Kiểm tra có thể lặp lại mà không chạy demo:

```powershell
& 'C:\Users\Admin\IIoT_AAS_Demo\.venv312\Scripts\python.exe' -B '.\validate_workspace.py'
& 'C:\Users\Admin\IIoT_AAS_Demo\.venv312\Scripts\python.exe' -B '.\demo.py' selftest
```

`static-validation.json` là kết quả kiểm tra cấu trúc và tính nguyên vẹn. Selftest chỉ tạo một tiến trình ngủ thuộc Job rồi kết thúc nó, không tạo simulator hay ghi API. Việc chạy thành công mã Dương trong đợt 17/11 vẫn được lưu riêng trong bằng chứng; không đồng nhất với việc đã chạy thử tám tác vụ mới.
