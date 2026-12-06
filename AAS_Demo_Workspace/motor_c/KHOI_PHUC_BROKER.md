# Khôi phục broker local

Các bước này chỉ dùng khi cần rollback, không tự chạy trong triển khai. Snapshot trước thay đổi nằm dưới `backups/broker-<thời điểm>`. Thư mục có bản sao password hash trong volume auth, được giới hạn quyền cho tài khoản Windows hiện tại. Không đưa thư mục backup vào gói bàn giao hoặc Git.

## Nội dung sao lưu

`old-container.json` ghi ID, image, mounts và port của broker cũ. `image.json` ghi image ID/digest. `compose.yaml` và `mosquitto.conf` là cấu hình gốc. `volume-backups.json` ánh xạ tên volume đến archive tar và SHA256. Ba archive chứa toàn bộ nội dung data, log và auth trước khi chạy broker mới. `migration.json` ghi tên dự phòng và ID container mới sau khi tạo. Các helper sao lưu dùng cùng image, entrypoint tar, network none, volume chỉ đọc; chúng không chạy Mosquitto.

## Rollback container

1. Dừng các simulator/adapter C nếu đang chạy.
2. Đọc `migration.json`, xác nhận ID của container tên `motorc_mqtt-broker-1` khớp `new_id` trước khi thao tác.
3. `docker stop motorc_mqtt-broker-1`. Kiểm tra container dừng và không còn container chạy dùng ba volume trong `volume-backups.json`.
4. Đổi tên container local thành một tên dự phòng mới, ví dụ `motorc_mqtt-broker-local-rollback-20261120`. Sau đó đổi tên container cũ từ `backup_container` về `motorc_mqtt-broker-1` bằng `docker rename`. Giữ cả hai dừng trong lúc khôi phục volume nếu cần.
5. Cấu hình gốc trên ổ E được giữ nguyên; cấu hình local nằm riêng ở `motor_c/mosquitto.local.conf`. Nếu sau này cần phục hồi file gốc đã bị chỉnh, sao chép bản trong backup về đúng đường gốc ghi ở `old-container.json` khi broker dừng.

Container cũ vẫn có lỗi bind IP LAN 192.168.1.13 đã ghi nhận. Đổi tên trở lại chỉ khôi phục danh tính cũ, chưa làm nó chạy được trên mạng hiện tại. Cần sửa vấn đề mạng riêng trước khi start container cũ. Không khởi động đồng thời hai broker dùng chung volume.

## Khôi phục dữ liệu volume chính xác

Thực hiện khi cả hai broker đã dừng. Kiểm tra SHA256 của từng tar theo manifest trước. Phục hồi sẽ thay nội dung volume hiện tại bằng snapshot, nên chỉ làm khi đã quyết định bỏ các thay đổi sau backup.

Với từng mục trong `volume-backups.json`, dùng helper từ đúng image ID đã lưu, `--network none`, mount duy nhất volume cần phục hồi vào `/restore`, thư mục backup vào `/backup:ro`. Sau khi kiểm tra `docker inspect` xác nhận đúng tên volume, chạy trong helper Linux một lệnh cố định:

```sh
find /restore -mindepth 1 -maxdepth 1 -exec rm -rf -- {} \; && tar -xf /backup/TEN_ARCHIVE_TRONG_MANIFEST.tar -C /restore
```

Đây là lệnh xóa và khôi phục trong volume đã chọn, không chạy trên đường dẫn Windows. Thay tên archive bằng tên thực tế trong manifest. Giữ dấu chấm cuối archive và quyền file do tar phục hồi. Không dùng `docker volume rm` hoặc `docker compose down -v`. Không mount volume BaSyx vào helper.

Sau phục hồi, dùng helper chỉ đọc để kiểm tra danh sách file/nội dung với archive. Chỉ start một broker sau khi chọn cấu hình cổng hợp lệ. Các bước rollback chưa được thực thi trên volume gốc trong lượt này.
