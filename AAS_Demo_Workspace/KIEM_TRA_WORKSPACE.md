# Kiểm tra workspace

Chạy từ gốc `IIoT`:

```bash
./.venv/Scripts/python.exe -B AAS_Demo_Workspace/validate_workspace.py
./.venv/Scripts/python.exe -B AAS_Demo_Workspace/demo.py selftest
```

Validator chạy offline. Selftest kiểm tra khóa và dọn tiến trình con, không chạy simulator hoặc truy cập phần cứng.

Khi Docker và mô hình A/B đã sẵn sàng, chạy `./.venv/Scripts/python.exe -B AAS_Demo_Workspace/demo.py check` để đọc trạng thái container và mô hình.

Tài liệu nghiệm thu trên máy cũ nằm trong `docs/archive/`.
