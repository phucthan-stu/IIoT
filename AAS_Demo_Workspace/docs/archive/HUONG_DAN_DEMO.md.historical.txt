# Workspace trình bày AAS – bản tổ chức ngày 18/11/2026

Mở **AAS-Demo.code-workspace** bằng VS Code. Workspace chỉ mở các thư mục, không tự chạy chương trình. Dùng **Terminal → Run Task…** rồi chọn tác vụ theo số. Ba dịch vụ A/B/sync có terminal riêng; chuyển terminal bằng danh sách terminal của VS Code.

## Phạm vi và cấu trúc

- **Điều khiển demo**: tác vụ, hướng dẫn, `project.json`, bộ điều phối `demo.py`; các lượt recovery mới ở `runs/`.
- **Mã Dương – bản gốc**: simulator, adapter và HTTP client nguyên bản. Không sao chép hoặc sửa logic.
- **BaSyx – cấu hình hiện có**: tham chiếu `E:\IIoT_AAS_Demo\BaSyx`; không chạy Compose up/pull/build/down và không đổi volume.
- **Bằng chứng đã nghiệm thu**: kết quả ngày 17/11. Không chạy trực tiếp các bộ bọc trong đó vì chúng có thể ghi vào log cũ.

VS Code đặt các thư mục tham chiếu ở chế độ chỉ đọc trong editor để tránh sửa nhầm. Đây là bảo vệ ở editor, không phải quyền hệ điều hành. Cấu hình BaSyx có thể chứa bí mật: chỉ dùng cục bộ, không trình chiếu hoặc gửi nguyên thư mục đó. Khi trình bày hãy mở mã adapter, sơ đồ và báo cáo, không mở tệp cấu hình chứa mật khẩu/khóa.

## Kịch bản trình bày từng bước

| Bước / tác vụ | Thao tác và quan sát | Giải thích khi trình bày |
|---|---|---|
| 1 · Kiểm tra môi trường | Mở Docker Desktop, chờ Engine sẵn sàng. Chạy **01**. Xem Python, thư viện, danh tính container và trạng thái cổng. Nếu BaSyx đang dừng, bước kiểm tra API có thể báo lỗi; chạy 02 rồi kiểm tra lại. | Python sử dụng là 3.12.10 trong `.venv312`, không phải Python 3.14 mặc định. |
| 2 · Khởi động BaSyx | Chạy **02**. Đợi PostgreSQL healthy, API và Viewer trả thành công. Tác vụ chỉ start container có đúng ID/image/mount đã ghi nhận; thiếu hoặc khác sẽ dừng. | BaSyx và DB chạy thật. Không tạo lại container hoặc thay dữ liệu volume. `basyx_configuration` Exited(0) được giữ nguyên. |
| 3 · Nguồn A | Chạy **03**, giữ terminal A mở. | `motor_a_modbus.py`: nguồn Modbus TCP mô phỏng tại cổng 15020. |
| 4 · Nguồn B | Chạy **04**, giữ terminal B mở. | `motor_b_opcua.py`: nguồn OPC UA mô phỏng tại cổng 4840. Cả hai không phải cảm biến đo thật. |
| 5 · Adapter | Chạy **05**. Nó GET mô hình A/B, đọc thử đúng giao thức từ cả hai nguồn rồi mới chạy `aas_sync.py`. Xem các dòng `status: verified`, `raw`, `normalized`, `write_codes`. | Adapter chuẩn hóa dữ liệu khác giao thức rồi PATCH và GET đối soát bốn Property của mỗi motor. Modbus chia nhiệt độ cho 10, dòng cho 100; OPC UA đổi Kelvin sang °C. |
| 6 · Giao diện | Chạy **06**. Mở MotorAAAS và MotorBAAS → OperationalData; kiểm tra ID `urn:university:aas-demo:...`. Đối chiếu nhiệt độ, tốc độ, dòng điện và trạng thái với terminal sync. | Tránh nhầm với MotorA/B thuộc `urn:iiot-demo:...`. Ảnh đã nghiệm thu chỉ chứng minh mẫu cuối; không mặc định khẳng định UI đang tự cập nhật liên tục. |
| 7 · Kết thúc demo thông thường | Chạy **08**. Các terminal dịch vụ thoát; BaSyx vẫn chạy. | Dừng chỉ tiến trình do workspace tạo, không dừng Python khác hoặc container. |
| 8 · Phục hồi có bằng chứng, tùy chọn | Sau 08, chạy **07**. Đây là phép thử mới và có ghi dữ liệu vào hai Submodel Dương. Đọc đường dẫn NEW EVIDENCE trên terminal; mở `verification.json`, `independent-validation.json`, `timeline.jsonl`, `outages.json`. | Bộ kiểm thử lần lượt dừng A/B, xác minh nguồn còn lại và tự phục hồi mà không restart sync. Mỗi giai đoạn 60s, readiness 30s, sync tối đa 420s theo bộ kiểm thử gốc. |

Tác vụ 07 dùng một terminal điều phối, còn stdout của các tiến trình con nằm trong file log riêng của lượt mới, đúng bộ kiểm thử gốc. Các tác vụ chạy thủ công 03/04/05 có ba terminal riêng. Không chạy 07 cùng demo thủ công. Sau 07, bộ kiểm thử tự dừng các tiến trình đã tạo, giữ BaSyx chạy.

Khi mất nguồn, adapter giữ giá trị đã ghi gần nhất; chưa có timestamp/quality báo dữ liệu cũ. Một mẫu đang xử lý có thể ghi tiếp ngay sau khi dừng nguồn. `OperatingState=true` cũ không chứng minh nguồn vẫn đang chạy.

## Lệnh và môi trường chính xác

Mọi task gọi Python **C:\Users\Admin\IIoT_AAS_Demo\.venv312\Scripts\python.exe** với `-B`, rồi `demo.py <tác_vụ>`. Bộ điều phối chạy đúng file gốc bằng `runpy.run_path(..., run_name='__main__')`, như phương thức đã dùng trong bộ bọc nghiệm thu:

| Tác vụ | File / lệnh thực tế được gọi |
|---|---|
| 03 | `motor_a_modbus.py` trong đường `source` của project.json |
| 04 | `motor_b_opcua.py` tại cùng thư mục |
| 05 | `aas_sync.py` tại cùng thư mục |
| 02 | `docker inspect` để so ID/image/mount, rồi `docker start postgres_db`, `docker start aas-environment`, `docker start aas-web-ui` **chỉ nếu đang dừng** |
| 07 | Bản sao `run_recovery.py`, `controller.py`, `analyze_evidence.py` từ bằng chứng recovery; chỉ chỉnh đường dẫn nguồn/thư viện/baseline, đầu ra theo thư mục mới |

Thư viện: requests 2.32.3, pymodbus 3.11.0, asyncua 1.1.8. Đường thư viện requests mượn từ gói cũ được thêm **sau** thư viện của venv312 trong sys.path, tránh nạp nhầm dependency native Python 3.13. Không cài thêm package.

Môi trường con được đặt `AAS_SECURITY_MODE=local`, `AAS_BASE_URL=http://127.0.0.1:8082`, `POLL_PERIOD_S=1.0`; loại bỏ AAS_TOKEN_FILE, AAS_CA_BUNDLE và PYTHONPATH kế thừa. Không có task bootstrap: mô hình đã nghiệm thu được GET kiểm tra, thiếu mô hình phải giải quyết riêng trước khi sync.

## Chống trùng, chờ sẵn sàng và dừng an toàn

- Khóa theo dịch vụ ngăn chạy trùng giữa nhiều cửa sổ VS Code; kiểm tra cổng trước khi mở simulator. Sync/recovery kiểm tra thêm tiến trình Python ghi dữ liệu bên ngoài workspace bằng thông tin tiến trình Windows; nếu không đọc được thông tin này thì từ chối chạy.
- Sync chỉ bắt đầu sau GET mô hình đúng ID/Property/type và đọc giao thức A/B thành công. Chờ tối đa 30s mỗi nguồn; các HTTP request có timeout. Nếu chưa sẵn sàng, task báo lỗi, không tự dựng hạ tầng.
- Mỗi lần chạy có Windows Job riêng chứa tiến trình con và hậu duệ. Task 08 gửi tín hiệu cho đúng tác vụ của workspace, bộ điều phối đóng Job đó. Không dùng lệnh giết toàn bộ python.exe, không dựa riêng vào PID cũ.
- Ctrl+C hoặc đóng terminal điều phối cũng giải phóng Job; kernel dọn các tiến trình thuộc lượt đó. Dừng cưỡng bức recovery có thể để bằng chứng chưa hoàn tất: xem là lượt gián đoạn, không PASS. Để có báo cáo đầy đủ, chờ recovery tự kết thúc.
- Task 08 không đóng tab trình duyệt hoặc dừng BaSyx. Khóa cũ trên đĩa không đồng nghĩa dịch vụ còn sống: khóa hệ điều hành tự được giải phóng khi tiến trình thoát.

## Điều chỉnh đường dẫn

Sửa `project.json` trên bản workspace này nếu máy thay đổi đường dẫn, rồi chạy bằng Python đã cấu hình:

```powershell
& 'C:\Users\Admin\IIoT_AAS_Demo\.venv312\Scripts\python.exe' -B '.\make_workspace.py'
```

Lệnh chỉ tái tạo file workspace, không chạy demo. Mở lại workspace. Bộ recovery mới vẫn đối chiếu hash với baseline sync đã nghiệm thu; nếu mã Dương thay đổi, cần đánh giá lại trước khi thay baseline. Bộ kiểm tra container cũng cố ý từ chối ID/image/mount khác: workspace này dùng bộ BaSyx hiện có, không phải bộ cài tự động cho máy mới.

## Trạng thái kiểm tra ngày 18/11/2026

Xem `KIEM_TRA_WORKSPACE.md`. Việc tổ chức workspace không làm tăng phạm vi nghiệm thu: chưa xác minh phần cứng đo thật, bảo mật đầu cuối, hiệu năng dài hạn hoặc UI tự cập nhật liên tục. Mã chức năng do Dương cung cấp; workspace, kiểm tra điều kiện chạy, hướng dẫn trình bày và tổ chức bằng chứng là phần bổ sung.
