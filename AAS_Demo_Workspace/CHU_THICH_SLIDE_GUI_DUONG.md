# Bằng chứng kiểm thử A/B để cập nhật slide

Nguồn bằng chứng là lượt recovery ngày 18/11/2026 tại `runs/recovery-20261118-153928-499f87`. Hai nguồn Modbus TCP và OPC UA là simulator. Adapter cập nhật lên BaSyx chạy thật. Mã chức năng do Dương cung cấp, phần bổ sung gồm tổ chức chạy qua workspace, kiểm thử tích hợp và thu bằng chứng.

## 1. Hai nguồn được xử lý độc lập

**Chú thích cho slide**

> Khi simulator A bị dừng, adapter ghi nhận lỗi kết nối A trong khi B vẫn tiếp tục ghi và đọc lại đối soát thành công trên BaSyx.

Chọn đoạn `adapter.jsonl` có lỗi A lúc 15:39:52,534 và B `verified` lúc 15:39:53,990 cùng 15:39:57,199. Các giờ ở đây là giờ Việt Nam ngày 18/11/2026, được đổi từ UTC trong log. `outages.json` xác nhận A đã dừng và ghi nhận ba chu kỳ B thành công trong khoảng mất nguồn theo tiêu chí kiểm thử.

## 2. Adapter tự phục hồi khi nguồn trở lại

**Chú thích cho slide**

> Khi simulator A khởi động lại, adapter tự tiếp tục cập nhật và đạt ba chu kỳ đối soát thành công sau khi nguồn sẵn sàng. Tiến trình sync giữ nguyên PID 23820 và duy trì hoạt động xuyên suốt phép thử.

Chọn trong `outages.json` các trường `source_ready`, `first_success_after_restart`, `successful_cycles_after_ready` và `sync_pid_unchanged` của A. Đối chiếu PID trong `timeline.jsonl`. Nguồn A được xác nhận sẵn sàng lúc 15:40:05,640 và lần đối soát đầu tiên sau khởi động lại hoàn tất lúc 15:40:09,340. Kiểm thử B cũng đạt ba chu kỳ sau mốc sẵn sàng và giữ tiến trình sync hoạt động.

## 3. Giới hạn khi nguồn mất kết nối

**Chú thích cho slide**

> Khi mất kết nối nguồn, BaSyx giữ giá trị cuối đã nhận. Hệ thống hiện chưa có cờ cảnh báo dữ liệu cũ, nên OperatingState=true chỉ thể hiện trạng thái ở lần cập nhật thành công gần nhất.

Chọn `after-first-error-A.json` và `end-stopped-A.json` để đối chiếu giá trị sau lỗi đọc đầu tiên và cuối khoảng A dừng. `outages.json` ghi `stable_after_error=true`. Một mẫu đã đọc trước lúc dừng có thể hoàn tất ghi sau thời điểm dừng, vì vậy cần dùng đúng hai mốc này khi giải thích dữ liệu giữ nguyên.

## Kết quả tổng thể và phạm vi

`verification.json` ghi A và B mỗi nguồn đạt 18 chu kỳ, 15 lỗi kết nối dự kiến, 0 lỗi ngoài dự kiến và các tiến trình kiểm thử đã dừng. `independent-validation.json` xác nhận 36 chu kỳ được kiểm tra, 144 PATCH trả 204 và 144 GET trả 200, cùng kiểm tra dữ liệu thô, phép chuẩn hóa và giá trị đối soát.

Ảnh UI A/B đã được người dùng kiểm tra trong lượt demo thông thường. Lượt recovery này có bằng chứng API và log, chưa có xác minh UI trong lúc mất nguồn/phục hồi. Chưa xác minh phần cứng đo thật, bảo mật đầu cuối hoặc hiệu năng dài hạn. Cảnh báo dữ liệu cũ là hướng phát triển được đề xuất, chưa triển khai.

## Tra cứu

- [Log adapter](runs/recovery-20261118-153928-499f87/adapter.jsonl)
- [Chi tiết mất nguồn và phục hồi](runs/recovery-20261118-153928-499f87/outages.json)
- [Dòng thời gian và PID](runs/recovery-20261118-153928-499f87/timeline.jsonl)
- [Giá trị A sau lỗi đầu tiên](runs/recovery-20261118-153928-499f87/after-first-error-A.json)
- [Giá trị A cuối khoảng dừng](runs/recovery-20261118-153928-499f87/end-stopped-A.json)
- [Kết quả kiểm thử](runs/recovery-20261118-153928-499f87/verification.json)
- [Đối soát độc lập](runs/recovery-20261118-153928-499f87/independent-validation.json)
