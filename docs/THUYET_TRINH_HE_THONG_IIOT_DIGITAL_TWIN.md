# HỆ THỐNG IIoT VÀ DIGITAL TWIN DỰA TRÊN AAS

**Tài liệu kỹ thuật hệ thống**

**Thuật ngữ chính:** Internet vạn vật công nghiệp (Industrial Internet of Things — IIoT); hồ sơ quản trị tài sản (Asset Administration Shell — AAS); bản sao số (Digital Twin).

**Phiên bản nội dung:** 11/12/2026 · **Môi trường:** Windows, triển khai trên máy cục bộ

**Phạm vi:** tích hợp đa giao thức, giám sát, điều khiển C hai chiều, mô hình tham chiếu và trình diễn bảo mật.

Hệ thống chuẩn hóa dữ liệu từ các nguồn khác giao thức, cập nhật hồ sơ AAS và kết nối chức năng giám sát, điều khiển với mô hình tham chiếu bộ điều khiển C.

## Mục lục

0. Hướng dẫn sử dụng và thuật ngữ
1. Bài toán và mục tiêu
2. Đối tượng và phần cứng
3. Kiến trúc hệ thống
4. Vai trò các giao thức
5. Mô hình dữ liệu AAS
6. Luồng giám sát
7. Luồng điều khiển
8. Digital Twin và mô hình tham chiếu
9. Ánh xạ giữa mô phỏng và phần cứng
10. Dashboard và dữ liệu lịch sử
11. Chất lượng dữ liệu và xử lý lỗi
12. Bảo mật và năm tình huống trình diễn
13. Tổ chức mã nguồn
14. Kiểm chứng và giới hạn
15. Vận hành và kiểm tra chức năng
16. Các vấn đề kỹ thuật và hướng phát triển
17. Danh sách kiểm tra vận hành

## 0. Hướng dẫn sử dụng và thuật ngữ

### 0.1. Thuật ngữ và chữ viết tắt

| Thuật ngữ | Định nghĩa | Vai trò hoặc ví dụ trong dự án |
| --- | --- | --- |
| IIoT | Internet vạn vật công nghiệp | Kết nối các nguồn A/B/C với phần mềm giám sát và điều khiển |
| AAS | Hồ sơ quản trị tài sản | Tổ chức định danh và thuộc tính của thiết bị |
| Digital Twin | Bản sao số liên kết và cập nhật theo đối tượng nguồn | Hồ sơ, đồng bộ trạng thái và mô hình tham chiếu C trong phạm vi đề tài |
| MQTT | Giao thức truyền bản tin theo mô hình phát hành–đăng ký | Chuyển telemetry, snapshot, lệnh và kết quả lệnh |
| TCP | Transmission Control Protocol — giao thức điều khiển truyền vận | Giao thức truyền vận của kết nối Modbus TCP |
| OPC UA | Open Platform Communications Unified Architecture — kiến trúc truyền thông thống nhất OPC | Giao thức trao đổi dữ liệu của nguồn B |
| USB | Universal Serial Bus — chuẩn kết nối USB | Kết nối máy tính và ESP32; dữ liệu trao đổi qua Serial |
| Serial | Giao tiếp nối tiếp | Gateway C nhận dữ liệu và gửi byte lệnh tới ESP32 |
| JSON | JavaScript Object Notation — định dạng biểu diễn dữ liệu có cấu trúc | Định dạng telemetry Serial và bản tin MQTT |
| HTTP | Hypertext Transfer Protocol — giao thức truyền tải siêu văn bản | Giao tiếp với BaSyx và giữa trình duyệt với dashboard |
| API | Application Programming Interface — giao diện lập trình ứng dụng | Adapter gọi API để cập nhật và đọc lại hồ sơ |
| REST | Representational State Transfer — kiểu kiến trúc giao diện truy cập tài nguyên | API HTTP của BaSyx |
| Gateway | Chương trình thu thập và chuyển dữ liệu sang kênh chung | Đọc nguồn, chuẩn hóa và gửi telemetry |
| Telemetry | Dữ liệu trạng thái nguồn gửi về | Nhiệt độ A, hướng và bộ đếm bước C |
| Broker | Máy chủ chuyển bản tin MQTT tới bên đăng ký nhận | Mosquitto tại cổng 1885 |
| Topic | Tên kênh phân loại bản tin MQTT | `iiot/v1/motor-a/telemetry` |
| Publish / subscribe | Phát hành bản tin / đăng ký nhận bản tin | Gateway phát hành; adapter đăng ký nhận |
| Adapter | Chương trình ánh xạ dữ liệu sang cấu trúc đích | Ánh xạ telemetry sang thuộc tính AAS |
| BaSyx | Nền tảng phục vụ hồ sơ AAS và API truy cập | Adapter truy cập tại cổng 8082 |
| Dashboard | Giao diện giám sát và vận hành | Hiển thị dữ liệu, lịch sử và điều khiển C tại cổng 8090 |
| Snapshot | Gói trạng thái tại một lần cập nhật | Giá trị, chất lượng và kết quả đối soát gửi tới dashboard |
| Schema | Quy định cấu trúc và kiểu dữ liệu của bản tin | Trường `sequence` có kiểu số nguyên |
| Session / sequence | Phiên nguồn / số thứ tự mẫu trong phiên | Phân biệt lần chạy và phát hiện mẫu trùng hoặc cũ |
| QoS | Quality of Service — mức chất lượng dịch vụ MQTT | Dự án sử dụng QoS 1 |
| TTL | Time to Live — thời gian hiệu lực | Lệnh C có thời gian hiệu lực tối đa khoảng 1 giây |
| ACL | Access Control List — danh sách kiểm soát truy cập | Quy định tài khoản được đọc hoặc ghi topic nào |
| CSV | Comma-Separated Values — dữ liệu bảng phân tách bằng dấu phẩy | Định dạng xuất lịch sử |
| TLS | Transport Layer Security — giao thức bảo vệ dữ liệu trên đường truyền | Chưa triển khai xuyên suốt trong dự án |
| HMAC | Hash-based Message Authentication Code — mã xác thực bản tin sử dụng hàm băm và khóa bí mật | Có trong mô hình thử nghiệm bảo mật; chưa tích hợp vào telemetry vận hành |
| DDoS | Distributed Denial of Service — tấn công từ chối dịch vụ phân tán | Ngoài phạm vi kiểm chứng hiện tại |
| RAM | Random Access Memory — bộ nhớ truy cập ngẫu nhiên | Lưu trạng thái xử lý trong thời gian tiến trình hoạt động |
| ID | Identifier — mã định danh | Định danh thiết bị, phiên hoặc lệnh tùy ngữ cảnh |
| PC | Personal Computer — máy tính cá nhân | Máy tính chạy gateway, adapter và dashboard |
| RPM | Revolutions per Minute — số vòng quay mỗi phút | A/B có tốc độ mô phỏng; C chưa có phép đo RPM trục |
| SVG / PNG | Scalable Vector Graphics / Portable Network Graphics | Định dạng hình minh họa trong tài liệu |
| Firmware / encoder | Phần mềm trên vi điều khiển / cảm biến phản hồi vị trí hoặc chuyển động | ESP32 chạy firmware; cấu hình hiện tại chưa có encoder |
| Viewer / operator | Vai trò người xem / người vận hành có quyền điều khiển sau xác thực | Phân quyền trên dashboard |
| Heartbeat / baseline | Bản tin trạng thái định kỳ / trạng thái tham chiếu ban đầu | Theo dõi cập nhật và khởi tạo mô hình C |

Tên linh kiện ESP32-C3, ULN2003, 28BYJ-48 và DHT11 được giữ theo mã sản phẩm. Thuật ngữ tiếng Anh được giữ khi cần đối chiếu với giao diện hoặc mã nguồn; phần diễn giải sử dụng tiếng Việt.

### 0.2. Mục đích và đối tượng sử dụng

Tài liệu mô tả bài toán, kiến trúc, luồng dữ liệu, cơ chế điều khiển, mô hình tham chiếu và giới hạn của hệ thống. Tài liệu phục vụ các thành viên nghiên cứu, vận hành và kiểm tra dự án.

- Mục 1–9 giải thích bài toán, thành phần hệ thống và cơ chế xử lý.
- Mục 10–12 mô tả giao diện, chất lượng dữ liệu và bảo mật.
- Mục 13–14 cung cấp tham chiếu mã nguồn, kết quả kiểm thử và giới hạn.
- Mục 15 hướng dẫn kiểm tra chức năng và xử lý sự cố.
- Mục 16–17 tổng hợp các vấn đề kỹ thuật và danh sách kiểm tra vận hành.

### 0.3. Phạm vi trách nhiệm và tài liệu tham chiếu

Giao thức quy định cách trao đổi dữ liệu; schema quy định cấu trúc bản tin; AAS tổ chức hồ sơ; mô hình tham chiếu tính trạng thái dự kiến; dashboard hiển thị kết quả và tiếp nhận thao tác vận hành.

Tài liệu mô tả luồng MQTT hiện hành. Một số tài liệu lịch sử, gồm `GIT_HANDOFF_PENDING.md`, `NOI_DUNG_TRIEN_KHAI_CHO_PPT.md` và phần nội dung cũ trong README dashboard, mô tả kiến trúc điều khiển trước khi chuyển sang MQTT, A/B chưa có đánh giá độ mới hoặc lịch sử chỉ lưu trong RAM. Đối với luồng hiện hành, tham chiếu tài liệu này cùng [luồng xử lý hiện hành](WORKFLOW_IOT_DIGITAL_TWIN.md) và [README workspace](../AAS_Demo_Workspace/README.md).

## 1. Bài toán và mục tiêu

### 1.1. Bối cảnh và nhu cầu vận hành

Xét tình huống giả định: một nhà máy cần màn hình giám sát chung cho nhiều thiết bị. Người vận hành cần xác định thiết bị nào đang hoạt động, các thông số vận hành và thời điểm cập nhật gần nhất. Tuy nhiên, các thiết bị có thể sử dụng giao thức, cấu trúc dữ liệu và đơn vị khác nhau.

Trong dự án, A và B là nguồn mô phỏng trao đổi dữ liệu qua Modbus TCP và OPC UA. C có chế độ mô phỏng hoặc phần cứng ESP32 qua USB Serial. Tình huống nhà máy dùng để giải thích nhu cầu vận hành; dự án hiện triển khai trên máy cục bộ, chưa phải hệ thống đã triển khai tại nhà máy.

### 1.2. Bốn yêu cầu cần giải quyết

**Thu thập đúng giao thức.** Với A, gateway đọc các thanh ghi Modbus TCP. Với B, gateway đọc các node OPC UA. Với C phần cứng, gateway nhận telemetry JSON qua USB Serial. Mỗi nguồn cần cơ chế đọc phù hợp trước khi dữ liệu được đưa vào luồng MQTT chung.

**Chuẩn hóa cách biểu diễn.** Giả sử A và B cùng có nhiệt độ 35°C. Hai nguồn có thể cung cấp các giá trị sau:

| Nguồn | Giá trị nguồn | Phép chuyển đổi trong dự án | Giá trị hiển thị |
| --- | --- | --- | --- |
| A — Modbus TCP | Thanh ghi nhiệt độ `350` | `350 / 10` | 35°C |
| B — OPC UA | Nhiệt độ `308,15 K` | `308,15 − 273,15` | 35°C |

Các con số trong bảng là ví dụ tính toán, không phải số đo của một phiên trình diễn. Hàm `normalize()` trong `01_ABC_2026-11-22/01_AB_Duong/04_Ma_nguon_Duong/aas_sync.py` thực hiện các phép chuyển đổi này. Sau chuẩn hóa, hai nguồn cùng sử dụng thuộc tính `MotorTemperature` với đơn vị °C.

**Phân biệt dữ liệu hiện tại và dữ liệu cũ.** Giả sử A gửi mẫu 35°C lúc 10:00:00 rồi ngừng gửi dữ liệu. Đến 10:00:10, AAS vẫn có thể lưu giá trị 35°C, nhưng giá trị này chỉ phản ánh lần nhận cuối. Hệ thống đánh dấu dữ liệu A là `stale` khi tuổi mẫu đạt ngưỡng 3 giây mà chưa có mẫu mới. Việc đọc được giá trị trong AAS chưa đủ xác nhận nguồn còn cập nhật; trạng thái `stale` cũng chưa xác nhận motor đã dừng.

**Gắn dữ liệu với đúng thiết bị.** Nếu nhận được 35°C và 80°C mà thiếu định danh nguồn, người vận hành không biết giá trị nào thuộc A hoặc B. Hệ thống sử dụng topic và định danh nguồn để kiểm tra, sau đó cập nhật đúng hồ sơ AAS. Với C, nhiệt độ DHT11 thuộc nhóm dữ liệu môi trường, không được diễn giải thành nhiệt độ cuộn dây motor.

### 1.3. Mục tiêu và cách tiếp cận của dự án

Dự án tổ chức hệ thống thành ba nhóm chức năng: gateway thu thập và chuẩn hóa dữ liệu; AAS adapter cập nhật và đối soát hồ sơ trên BaSyx; dashboard hiển thị dữ liệu và tiếp nhận thao tác vận hành. MQTT chuyển bản tin giữa các tiến trình. Các phần sau trình bày chi tiết kiến trúc và luồng xử lý.

| Mục tiêu | Cách hiện thực trong dự án |
| --- | --- |
| Tích hợp đa giao thức | Đọc A qua Modbus TCP, B qua OPC UA và C phần cứng qua USB Serial |
| Thống nhất dữ liệu và định danh | Gateway chuẩn hóa tên, đơn vị; adapter ánh xạ vào đúng hồ sơ AAS |
| Giám sát có đối soát và đánh giá độ mới | Ghi BaSyx, đọc lại đối soát; snapshot cung cấp thông tin để dashboard đánh giá độ mới |
| Tương tác hai chiều | Người vận hành đăng nhập với quyền operator để gửi F/R/S và quan sát phản hồi C |
| Minh họa Digital Twin | So sánh mô hình bộ điều khiển lý tưởng với telemetry C |
| Kiểm tra cơ chế bảo mật | Xác thực, phân quyền, chống lặp và năm tình huống kiểm tra |

**Kết quả hướng tới:** một nguyên mẫu IIoT có thể trình diễn bằng phần mềm, sau đó chuyển nguồn C sang phần cứng với cùng giao diện vận hành.

### 1.4. Phạm vi AAS và mô hình tham chiếu

AAS tổ chức hồ sơ số; AAS adapter thực hiện ánh xạ và cập nhật; mô hình tham chiếu C tính trạng thái dự kiến. Ba thành phần có trách nhiệm riêng và cùng tham gia hệ thống. Phạm vi hiện tại chưa có encoder để xác nhận chuyển động trục và chưa có mô hình dự báo hỏng hóc.

## 2. Đối tượng và phần cứng

| Đối tượng | Nguồn | Dữ liệu/chức năng |
| --- | --- | --- |
| Motor A | Python mô phỏng Modbus TCP | Nhiệt độ, tốc độ, dòng điện, trạng thái |
| Motor B | Python mô phỏng OPC UA | Tương tự A; nhiệt độ nguồn dùng kelvin |
| C mô phỏng | Bộ điều khiển và DHT giả lập | F/R/S, bộ đếm bước, trạng thái, môi trường giả lập |
| C phần cứng | ESP32-C3, ULN2003, 28BYJ-48, DHT11 | Điều khiển động cơ bước và thu thập môi trường |

```mermaid
flowchart LR
    PC["Máy tính: gateway C"] <-->|USB Serial| ESP["ESP32-C3: firmware"]
    ESP -->|Tín hiệu điều khiển| DRV["Driver ULN2003"]
    DRV -->|Kích cuộn dây| MOTOR["Động cơ bước 28BYJ-48"]
    DHT["Cảm biến DHT11"] -->|Nhiệt độ và độ ẩm| ESP
```

*Hình 1. Máy tính trao đổi với ESP32 qua USB Serial; DHT11 đo không khí. Đây là hình minh họa chức năng, không phải sơ đồ đấu chân.*

![Sơ đồ phần cứng dạng SVG](images/mo_hinh_phan_cung.svg)

**A/B** minh họa khả năng tích hợp nguồn dữ liệu khác giao thức. **C** là đối tượng thực hiện điều khiển hai chiều và đối chiếu mô hình tham chiếu trong nguyên mẫu Digital Twin. ESP32 hiện không kết nối MQTT trực tiếp; gateway trên máy tính thực hiện phần này.

| Phần cứng C | Nhiệm vụ cần giải thích |
| --- | --- |
| ESP32-C3 | Chạy firmware, nhận byte lệnh Serial và phát telemetry JSON |
| ULN2003 | Mạch driver đóng/ngắt cuộn dây theo tín hiệu điều khiển |
| 28BYJ-48 | Động cơ bước thực hiện chuyển động theo chuỗi kích cuộn dây |
| DHT11 | Đo nhiệt độ và độ ẩm không khí |
| USB Serial | Kết nối dữ liệu giữa máy tính và ESP32 |

Dashboard có bốn ô A/B/C/môi trường nhưng chỉ có ba đối tượng motor A/B/C. Ô môi trường là nhóm dữ liệu DHT đi cùng nguồn C. Khi chọn chế độ mô phỏng, cả C và môi trường của C đều là giả lập.

## 3. Kiến trúc hệ thống

```mermaid
flowchart TB
    A["Motor A mô phỏng"] -->|Modbus TCP| GAB["Gateway A/B"]
    B["Motor B mô phỏng"] -->|OPC UA| GAB
    CS["C mô phỏng"] <-->|Giao diện trong tiến trình| GC["Gateway C theo chế độ"]
    CH["ESP32 và thiết bị C"] <-->|USB Serial| GC
    GAB -->|Telemetry| M["MQTT broker: 1885"]
    GC -->|Telemetry và kết quả lệnh| M
    M -->|Telemetry| AD["AAS adapter"]
    AD <-->|HTTP PATCH và GET| BAS["BaSyx và PostgreSQL: hồ sơ AAS"]
    AD -->|Snapshot sau đối soát| M
    M -->|Snapshot và kết quả lệnh| D["Dashboard và SQLite: 8090"]
    D -->|Lệnh C| M
    M -->|Lệnh theo chế độ C| GC
    W["Trình duyệt"] <-->|HTTP| D
```

*Hình 2. Kiến trúc triển khai trên máy cục bộ. Hai nhánh C là hai lựa chọn nguồn; dashboard sử dụng chế độ đã chọn. Luồng telemetry, snapshot, lệnh và kết quả lệnh dùng chung broker nhưng khác topic. Giao tiếp giữa gateway C và nguồn mô phỏng được thực hiện trong tiến trình Python.*

![Mở hình kiến trúc kích thước đầy đủ](images/kien_truc_he_thong.svg)

| Thành phần | Trách nhiệm chính |
| --- | --- |
| Gateway A/B | Đọc nguồn, chuẩn hóa và gửi telemetry |
| Gateway C | Quản lý nguồn C, xử lý lệnh và tạo trạng thái mô hình dự kiến |
| MQTT broker | Chuyển tiếp bản tin theo topic, xác thực và phân quyền |
| AAS adapter | Kiểm tra dữ liệu, cập nhật BaSyx, đối soát và gửi snapshot |
| BaSyx/PostgreSQL | Lưu và cung cấp hồ sơ AAS |
| Dashboard/SQLite | Hiển thị, điều khiển, ghi lịch sử, nhật ký và xuất CSV |

## 4. Vai trò các giao thức

| Giao thức | Vị trí | Lý do sử dụng |
| --- | --- | --- |
| Modbus TCP | Motor A → gateway | Minh họa dữ liệu công nghiệp dạng thanh ghi |
| OPC UA | Motor B → gateway | Minh họa nguồn có các nút dữ liệu (node) |
| USB Serial | ESP32 ↔ gateway C | Sử dụng firmware và phần cứng hiện có |
| MQTT | Gateway ↔ adapter/dashboard qua broker | Tách bên phát và bên nhận, phân phối dữ liệu và lệnh theo topic |
| HTTP REST | Adapter ↔ BaSyx | Truy cập API đọc/ghi hồ sơ AAS |
| HTTP | Trình duyệt ↔ dashboard | Hiển thị dữ liệu và tiếp nhận thao tác người dùng |

**Vì sao vẫn dùng HTTP sau MQTT?** Adapter nhận sự kiện qua MQTT, sau đó cập nhật tài nguyên AAS bằng API HTTP của BaSyx. Đây là hai nhiệm vụ khác nhau trong cùng luồng xử lý.

MQTT dùng JSON, **QoS 1**, **retain=false**. QoS 1 có thể giao lặp, nên ứng dụng còn kiểm tra sequence, phiên và ID lệnh.

| Nhóm topic | Ví dụ | Bên phát → bên nhận |
| --- | --- | --- |
| Telemetry | `iiot/v1/motor-a/telemetry` | Gateway → adapter |
| Snapshot | `iiot/v1/twin/C_SIM` | Adapter → dashboard |
| Command | `iiot/v1/motor-c-sim/command` | Dashboard → gateway C |
| Command result | `iiot/v1/motor-c-sim/command-result` | Gateway C → dashboard |

Danh sách đầy đủ nằm trong [tài liệu topic MQTT](MQTT_TOPICS.md).

`QoS 1` hỗ trợ giao bản tin ít nhất một lần trong phạm vi cơ chế MQTT, nên có khả năng lặp. Dự án vẫn có giới hạn hàng đợi và kiểm tra hạn dùng; không bảo đảm lưu mọi mẫu hoặc thực thi lệnh khi mất kết nối. `retain=false` nghĩa là không yêu cầu broker giữ bản tin cuối dưới dạng retained cho bên đăng ký mới; lịch sử dashboard được lưu riêng trong SQLite.

## 5. Mô hình dữ liệu AAS

**AAS — Asset Administration Shell** là cấu trúc biểu diễn thông tin của tài sản. Trong dự án, shell định danh đối tượng; submodel nhóm dữ liệu; property chứa giá trị cụ thể. BaSyx là nền tảng phục vụ các hồ sơ này.

```mermaid
flowchart LR
    AS["Tài sản: motor / cảm biến"] --> SH["AAS · định danh tài sản"]
    SH --> SM["Submodel · nhóm dữ liệu"]
    SM --> P1["Property · nhiệt độ"]
    SM --> P2["Property · trạng thái"]
    SM --> P3["Property · thông số khác"]
```

*Hình 3. Quan hệ khái niệm giữa tài sản, shell, submodel và property; các thuộc tính cụ thể phụ thuộc từng nguồn.*

| Nguồn | Dữ liệu được biểu diễn |
| --- | --- |
| A/B | `MotorTemperature`, `MotorSpeed`, `MotorCurrent`, `OperatingState` |
| C | Trạng thái bộ điều khiển, hướng, bước đã phát/còn lại, trạng thái cuộn dây và thông tin phiên |
| Môi trường C | Nhiệt độ không khí, độ ẩm và thông tin chất lượng mẫu |

Gateway đổi nhiệt độ B từ kelvin sang °C trước khi đưa vào luồng xử lý chung. Dữ liệu mô phỏng và dữ liệu C thật có định danh riêng. **Giá trị mô hình dự kiến được đưa vào snapshot MQTT; AAS lưu telemetry nguồn đã quan sát.**

**Ví dụ cấu trúc để giải thích:** shell Motor A định danh đối tượng; submodel Operational nhóm dữ liệu vận hành; property `MotorTemperature` chứa nhiệt độ đã chuẩn hóa. AAS giúp ứng dụng đọc một cấu trúc hồ sơ thống nhất sau khi gateway/adapter đã xử lý khác biệt nguồn.

## 6. Luồng giám sát

```mermaid
sequenceDiagram
    participant S as Nguồn A/B/C
    participant G as Gateway
    participant M as MQTT broker
    participant A as AAS adapter
    participant B as BaSyx
    participant D as Dashboard
    S->>G: Dữ liệu nguồn
    G->>G: Chuẩn hóa + phiên + sequence + timestamp
    G->>M: Gửi telemetry
    M->>A: Chuyển telemetry
    A->>A: Kiểm tra cấu trúc bản tin, thứ tự, độ mới
    A->>B: HTTP PATCH thuộc tính
    A->>B: HTTP GET đọc lại
    B-->>A: Giá trị AAS
    alt Đối soát khớp
        A->>M: Snapshot aas_verified=true
    else Ghi hoặc đối soát lỗi
        A->>M: Snapshot không khả dụng, kèm lỗi
    end
    M->>D: Snapshot
    D->>D: Hiển thị và ghi lịch sử phù hợp
```

*Hình 4. Một vòng cập nhật dữ liệu. Bản tin đến broker chưa chứng minh AAS đã được cập nhật.*

Dashboard nhận **snapshot sau bước đối soát**, giúp phân biệt “đã nhận dữ liệu nguồn” với “đã cập nhật hồ sơ số”. Đối soát xác nhận giá trị đọc lại, không thay thế kiểm chứng tính đúng đắn của cảm biến hoặc một giao dịch nguyên tử cho mọi thuộc tính.

### 6.1. Ví dụ: quá trình xử lý một mẫu nhiệt độ

Các con số dưới đây là **ví dụ tính toán**, không phải kết quả đo của một phiên demo.

| Bước | Motor A | Motor B |
| --- | --- | --- |
| Đọc nguồn | Thanh ghi nhiệt độ = 350 | Node `TemperatureK` = 308,15 K |
| Chuẩn hóa | 350 / 10 = 35°C | 308,15 − 273,15 = 35°C |
| Tạo telemetry | `MotorTemperature=35`, kèm các thuộc tính A/B còn lại, phiên, sequence và timestamp | Cùng tên thuộc tính và đơn vị đầu ra |
| Truyền | Gateway publish topic A | Gateway publish topic B |
| Lưu hồ sơ | Adapter kiểm tra, PATCH submodel A rồi GET đối soát | Adapter thực hiện tương tự với B |
| Hiển thị | Snapshot có kết quả đối soát và độ mới | Dashboard hiển thị B cùng đơn vị với A |

## 7. Luồng điều khiển C

```mermaid
sequenceDiagram
    actor O as Operator
    participant D as Dashboard
    participant M as MQTT broker
    participant G as Gateway C
    participant C as C mô phỏng / ESP32
    O->>D: Đăng nhập và chọn F/R/S
    D->>D: Kiểm tra quyền và nguồn C còn mới
    D->>M: Lệnh có ID, mode, phiên đích, hạn dùng
    M->>G: Command
    G->>G: Kiểm tra phiên, hạn dùng và chống lặp
    G->>C: Áp dụng mô phỏng hoặc ghi Serial
    G-->>M: Command result
    M-->>D: Trạng thái xử lý lệnh
    C-->>G: Telemetry tiếp theo
    Note over G,D: Telemetry đi qua adapter và BaSyx trước khi thành snapshot
```

*Hình 5. Kết quả xử lý lệnh và telemetry phản hồi là hai kênh thông tin bổ sung cho nhau.*

| Lệnh | Ý nghĩa |
| --- | --- |
| F | Thuận, 512 bước lệnh |
| R | Ngược, 512 bước lệnh; thay chuyển động đang thực hiện |
| S | Dừng và nhả cuộn dây |

Lệnh có hạn dùng tối đa **1 giây**, gắn với phiên C đích. Gateway không tự gửi lại lệnh lỗi. Trạng thái `sent` cho biết lệnh đã được chuyển tới nguồn; đối với phần cứng, điều đó chưa xác nhận trục motor đã quay đúng. Nút dừng là lệnh phần mềm, không phải dừng khẩn cấp phần cứng.

**Ví dụ:** khi người vận hành chọn F, dashboard kiểm tra quyền điều khiển và độ mới của phiên C, sau đó tạo lệnh có ID. Gateway kiểm tra phiên đích và hạn dùng rồi chuyển byte `f` tới nguồn đã chọn. Bản tin `command-result` báo trạng thái xử lý lệnh; telemetry tiếp theo cung cấp trạng thái `stepping`, hướng và bộ đếm bước. Phần trình diễn cần quan sát cả kết quả lệnh và telemetry.

Trong firmware, biến `commandedSteps` ghi tổng số bước đã phát ở cả hai chiều; telemetry biểu diễn giá trị này bằng trường `commanded_steps`. Gửi R không có nghĩa bộ đếm tổng sẽ giảm; chiều quay nằm ở trường `direction`. Một lệnh F/R mới đặt lại số bước còn lại thành 512.

## 8. Digital Twin và mô hình tham chiếu

Digital Twin trong phạm vi dự án gồm ba phần: **hồ sơ số**, **đồng bộ trạng thái** và **mô hình tham chiếu có tương tác hai chiều**. C là nguồn tích hợp cả ba phần này.

```mermaid
flowchart LR
    CMD["Lệnh F/R/S đã xử lý"] --> REF["Mô hình lý tưởng trên PC"]
    CMD --> SRC["Nguồn C được chọn"]
    REF -->|Dự kiến| CMP["Đối chiếu trên dashboard"]
    SRC -->|Telemetry nguồn| PIPE["MQTT → adapter → AAS"]
    PIPE -->|Phản hồi đối soát| CMP
```

*Hình 6. So sánh dự kiến/phản hồi bộ điều khiển. Mô hình được khởi tạo từ telemetry đầu phiên.*

Sơ đồ thể hiện quan hệ dữ liệu. Giá trị dự kiến đi kèm telemetry qua adapter và snapshot MQTT tới dashboard; adapter chỉ ghi telemetry nguồn vào AAS.

Mô hình dùng **512 bước/lệnh, 4 ms/bước**. Khi chạy đủ lệnh, thời gian phát 512 bước lý tưởng khoảng **2,048 giây**; đây không phải thời gian chuyển động thực đo trên trục. Dashboard so sánh trạng thái, hướng, bước đã phát và bước còn lại.

Ví dụ: người vận hành chọn F; mô hình dự kiến bắt đầu tiến bước; nguồn C cũng thực hiện lệnh. Khi nhận snapshot, dashboard đặt hai bộ giá trị cạnh nhau. Nếu gửi S giữa chừng, mô hình và nguồn đều chuyển theo lệnh dừng; phản hồi mới cho phép quan sát kết quả.

**Giới hạn diễn giải:** không có encoder nên bộ đếm là số bước lệnh, không chứng minh vị trí/góc quay hoặc mất bước cơ khí. Chênh lệch có thể đến từ độ trễ Serial và lịch firmware. Dự án chưa triển khai mô hình vật lý động cơ hoặc dự báo hỏng hóc.

Mô hình chỉ lấy telemetry đầu phiên làm trạng thái khởi tạo, sau đó tiến triển theo thời gian và lệnh đã chuyển thành công. Khi chưa có lệnh trong phiên, bảng chỉ có trạng thái tham chiếu ban đầu; khi dữ liệu ở trạng thái `stale`, không kết luận khớp/sai.

**Giới hạn kiểm chứng mô hình:** C mô phỏng và mô hình tham chiếu cùng sử dụng lớp `MotorModel`. Kết quả khớp trong chế độ mô phỏng xác nhận tính nhất quán của luồng xử lý trong phạm vi kiểm tra; kết quả này chưa xác thực độc lập mô hình với chuyển động cơ khí. Đánh giá độ chính xác vật lý cần phép đo độc lập và mô hình được hiệu chỉnh.

## 9. Ánh xạ giữa mô phỏng và phần cứng

| Tiêu chí | C mô phỏng | C phần cứng |
| --- | --- | --- |
| Nguồn | Bộ điều khiển Python | ESP32 qua USB Serial |
| Giao diện lệnh | F/R/S | F/R/S |
| Cấu trúc dữ liệu | Schema C chung, nhãn `sim` | Schema C chung, nhãn `serial` |
| Namespace MQTT | `motor-c-sim` | `motor-c` |
| Snapshot | `C_SIM`, `DHT_SIM` | `C`, `DHT` |
| AAS/lịch sử/CSV | Tách riêng, gắn nhãn giả lập | Tách riêng, gắn nhãn phần cứng |
| Ý nghĩa môi trường | Giá trị giả lập | Nhiệt độ/độ ẩm không khí từ DHT11 |

Việc đổi nguồn giữ nguyên luồng xử lý tổng thể. Dashboard chọn một chế độ C khi khởi động; lệnh chỉ đi đến nguồn đã chọn. Điều này cho phép trình diễn logic trước khi dùng phần cứng, đồng thời tránh trộn dữ liệu giả lập với dữ liệu thật.

## 10. Dashboard và dữ liệu lịch sử

### 10.1. Sản phẩm đang chạy — màn hình tổng quan

![Dashboard thực tế với A/B/C mô phỏng và 4 nguồn đã đối soát](images/product/dashboard-overview.png)

*Hình 7. Ảnh chụp trực tiếp `http://127.0.0.1:8090`, ngày 08/12/2026 khoảng 01:22 giờ Việt Nam. Đây là phần mềm đang đang vận hành với nguồn A/B/C và môi trường **mô phỏng**, không phải số đo từ phần cứng.*

Các thông tin được ghi nhận trong ảnh:

- Thanh kết nối báo **4/4 nguồn đã đối soát AAS**; các thẻ hiển thị nhãn `fresh`.
- A/B có nhiệt độ, tốc độ, dòng điện và trạng thái từ hai nguồn khác giao thức.
- C và môi trường có nhãn **mô phỏng**, tách rõ với phần cứng.
- Bảng Digital Twin hiển thị mô hình dự kiến cạnh phản hồi nguồn. Trong ảnh, C đang `idle`, bộ đếm bằng 0 và **chưa có lệnh MQTT trong phiên để đối chiếu**; ảnh này minh chứng giao diện và trạng thái tham chiếu ban đầu, chưa minh chứng thực thi F/R/S.

### 10.2. Lịch sử môi trường và xuất dữ liệu

![Lịch sử nhiệt độ và độ ẩm trên dashboard đang chạy](images/product/dashboard-history.png)

*Hình 8. Ảnh chụp tab Lịch sử DHT của cùng phiên dashboard. Biểu đồ là dữ liệu môi trường giả lập của C, không phải phép đo DHT11 thật.*

Ảnh hiển thị hai đại lượng **nhiệt độ không khí** và **độ ẩm**, khoảng thời gian quan sát, số bản ghi và nút xuất CSV. Có thể giải thích cách người vận hành theo dõi biến thiên thay vì chỉ xem giá trị tức thời. Khoảng đứt trên đồ thị được giữ nguyên; riêng ảnh này không đủ xác định nguyên nhân mất đoạn dữ liệu. Nút CSV minh họa chức năng có sẵn; lượt chụp này không thực hiện xuất file.

### 10.3. Điều khiển và quyền truy cập

![Màn hình điều khiển C mô phỏng khi chưa đăng nhập operator](images/product/dashboard-control.png)

*Hình 9. Ảnh chụp tab Điều khiển C ở vai trò người xem. Giao diện yêu cầu đăng nhập operator; các nút điều khiển chưa cho thao tác.*

Đây là điểm nối giữa sản phẩm và phần bảo mật: **xem dữ liệu** và **gửi lệnh điều khiển** có quyền khác nhau. Kiểm tra quyền ở API được minh chứng bằng bài thử trong mục 12, không chỉ bằng trạng thái nút giao diện. Lượt chụp không đăng nhập, không đổi ngưỡng và không gửi lệnh tới nguồn C.

### 10.4. Tổng hợp chức năng

| Chức năng | Nội dung |
| --- | --- |
| Tổng quan | Dữ liệu A/B/C, môi trường và nhãn chất lượng |
| Thiết bị và báo cáo | Thông tin nguồn và dữ liệu phục vụ xem báo cáo |
| Cảnh báo | Ngưỡng môi trường và trạng thái cảnh báo |
| Lịch sử DHT | Theo dõi nhiệt độ/độ ẩm theo thời gian, xuất CSV |
| Nhật ký | Theo dõi sự kiện vận hành |
| Điều khiển C | Đăng nhập operator, F/R/S và kết quả xử lý |
| Đối chiếu Digital Twin C | Giá trị dự kiến và phản hồi nguồn |

BaSyx/PostgreSQL lưu hồ sơ AAS; SQLite phục vụ lịch sử dashboard. Hai nơi lưu có mục đích khác nhau. Lịch sử C/DHT được phân biệt theo chế độ. Thời điểm dashboard quan sát dữ liệu không mặc nhiên là thời điểm cảm biến thực hiện phép đo.

## 11. Chất lượng dữ liệu và xử lý lỗi

| Tình huống | Cơ chế | Cách giải thích |
| --- | --- | --- |
| Mẫu trùng/cũ | Phiên nguồn và sequence | Tránh mẫu cũ ghi đè mẫu mới |
| Dữ liệu sai cấu trúc | Kiểm tra cấu trúc bản tin, giá trị, nguồn và chế độ | Loại dữ liệu không phù hợp trước khi ghi |
| Mất nguồn hoặc kết nối | Độ mới: A/B/C 3 giây; DHT 6 giây, phụ thuộc luồng truyền C | Giá trị cũ không được coi là mẫu mới |
| Adapter ghi BaSyx lỗi | Snapshot báo không khả dụng | Không tuyên bố cập nhật AAS thành công |
| Lệnh đến trễ | TTL và phiên đích | Từ chối lệnh hết hạn/sai phiên |
| MQTT giao lặp | ID lệnh và bộ nhớ chống lặp | Giảm xử lý lặp; không bảo đảm mỗi lệnh chỉ thực thi một lần qua mọi lần khởi động |

Heartbeat không gia hạn tuổi của mẫu nguồn. `fresh` mô tả độ mới, không chứng minh độ chính xác cảm biến; `stale` không chứng minh motor đã dừng.

**Ví dụ về tuổi dữ liệu:** A có mẫu cuối lúc giây 0; tới giây 3 vẫn chưa có mẫu mới thì chuyển stale, dù adapter vẫn gửi heartbeat. DHT có ngưỡng mẫu 6 giây nhưng có thể stale sớm hơn nếu luồng C mất quá 3 giây.

Firmware DHT11 hiện chỉ thử đọc môi trường khi motor nghỉ, với khoảng cách tối thiểu 2,5 giây giữa các lần thử đọc. Trong lúc motor chạy, telemetry có thể tiếp tục chứa mẫu môi trường gần nhất. Gửi nhiều chuyển động nối tiếp có thể làm mẫu DHT cũ đi; phải xem tuổi mẫu và chất lượng, không lấy việc có bản tin mới để suy ra có phép đo DHT mới.

| Nhãn/trạng thái | Câu hỏi nó trả lời | Điều cần kiểm tra thêm |
| --- | --- | --- |
| `fresh` | Mẫu còn trong giới hạn tuổi sử dụng? | Độ chính xác và ý nghĩa phép đo |
| `aas_verified` | Lần cập nhật đã ghi/đọc AAS khớp? | Tuổi mẫu hiện tại và độ đúng nguồn |
| `sent` | Gateway đã chuyển lệnh tới nguồn? | Telemetry tiếp theo và chuyển động thực |

Cảnh báo nhiệt độ/độ ẩm là chức năng giám sát. Trong phạm vi hiện tại, cảnh báo không tự dừng motor và không thay thế bảo vệ phần cứng.

## 12. Bảo mật và năm tình huống trình diễn

### 12.1. Cơ chế hiện có

- Broker có tài khoản và ACL theo vai trò gateway, adapter, dashboard.
- Dashboard cho phép người xem đọc; thao tác điều khiển/sửa ngưỡng yêu cầu operator.
- Mật khẩu operator lưu dạng giá trị băm scrypt; API thay đổi dữ liệu kiểm tra phiên và yêu cầu từ giao diện hợp lệ.
- Sequence, phiên nguồn, TTL và kiểm tra ID hỗ trợ chống bản tin/lệnh cũ hoặc lặp.
- Dịch vụ trình diễn triển khai trên máy cục bộ; chưa có TLS xuyên suốt hoặc HMAC cho telemetry vận hành.

### 12.2. Năm tình huống theo mục 7 của báo cáo Word

| Tình huống | Minh họa mô hình thử nghiệm | Đối chiếu dự án hiện tại |
| --- | --- | --- |
| Không xác thực | Chặn ghi thiếu token: 401 | Sai mật khẩu 401; điều khiển chưa đăng nhập 403 |
| Vượt quyền | Viewer ghi bị chặn: 403 | Viewer không sửa được ngưỡng |
| Sửa bản tin | HMAC phát hiện thay đổi: 400 | Chưa có HMAC; giá trị bị sửa nhưng còn hợp lệ có thể được nhận |
| Phát lại | Chặn sequence cũ: 409 | Bộ nhận loại mẫu cũ trước bước ghi AAS |
| Vượt giới hạn | Nhận 5/12 yêu cầu trong 10 giây, phần còn lại 429 | Chỉ có giới hạn lỗi đăng nhập: sau 5 lần sai, yêu cầu tiếp theo bị chặn với 400 |

Các mã của mô hình thử nghiệm không phải kết quả đo từ BaSyx. Demo không chứng minh chống DDoS, mã hóa đường truyền hay an toàn toàn hệ thống. Chi tiết và kết quả mong đợi: [năm tình huống bảo mật](DEMO_BAO_MAT_5_TINH_HUONG.md).

### 12.3. Hình minh họa kết quả đã thực thi

![Kết quả năm tình huống bảo mật: mô hình thử nghiệm và mã nguồn dự án](images/product/security-cases.svg)

*Hình 10. Đồ họa tổng hợp từ kết quả trình diễn ngoại tuyến đã chạy, không phải ảnh chụp tấn công vào broker hoặc BaSyx đang vận hành.*

**Diễn giải kết quả:** mỗi hàng liên kết tình huống với kết quả mô hình và kết quả kiểm tra mã nguồn hiện tại. Hàng màu cam là khoảng trống đã được bài thử xác nhận: giá trị 95°C bị sửa thành 25°C vẫn nằm trong miền hợp lệ, nên kiểm tra cấu trúc bản tin và miền giá trị không thay thế HMAC.

| Bằng chứng | Chứng minh điều gì? | Không suy ra điều gì? |
| --- | --- | --- |
| Ảnh điều khiển ở vai trò người xem | Giao diện có bước đăng nhập trước thao tác | Chỉ nhìn nút bị khóa chưa chứng minh API được bảo vệ |
| Bộ xử lý yêu cầu từ chối yêu cầu thiếu quyền | Kiểm tra quyền phía máy chủ trong bài thử ngoại tuyến | Không phải thử xâm nhập toàn hệ thống |
| Sequence cũ bị từ chối | Bộ nhận không cho mẫu cũ ghi đè mẫu mới trong bài thử | Không chứng minh chống phát lại bền vững qua mọi lần khởi động |
| HMAC trong mô hình thử nghiệm phát hiện bản tin bị sửa | Cơ chế toàn vẹn hoạt động trong mô hình | Luồng xử lý hiện hành chưa được bổ sung HMAC |
| Giới hạn đăng nhập hoạt động | Sau 5 lần sai, yêu cầu kế tiếp bị chặn trong cửa sổ thời gian | Chưa có giới hạn tải tổng hoặc kiểm chứng chống DDoS |

Nguồn và phạm vi ảnh/kết quả được ghi tại [hồ sơ hình minh họa](images/product/README.md). Ba ảnh giao diện là ảnh chụp sản phẩm thật đang chạy ở chế độ mô phỏng; hình bảo mật là đồ họa diễn giải kết quả thực thi. Chưa có ảnh phần cứng và đấu nối thực nghiệm trong bộ ảnh này.

## 13. Tổ chức mã nguồn

| Vị trí | Vai trò |
| --- | --- |
| `01_ABC_2026-11-22/01_AB_Duong/04_Ma_nguon_Duong/` | Simulator Modbus A và OPC UA B |
| `AAS_Demo_Workspace/mqtt_gateway_ab.py` | Thu thập A/B và đưa lên MQTT |
| `AAS_Demo_Workspace/mqtt_gateway_c.py` | Gateway C cho mô phỏng hoặc Serial |
| `AAS_Demo_Workspace/c_motor_model.py` | Mô hình tham chiếu C |
| `AAS_Demo_Workspace/mqtt_aas_adapter.py` | Ánh xạ và đối soát BaSyx |
| `AAS_Demo_Workspace/mqtt_bus.py` | Topic, client và kiểm tra bản tin MQTT |
| `AAS_Demo_Workspace/dashboard/` | Giao diện, API, quyền truy cập và lịch sử |
| `simulation/` | Docker Compose, Mosquitto và ACL |
| `AAS_Demo_Workspace/security_demo.py` | Trình diễn bảo mật ngoại tuyến |
| `docs/` | Hướng dẫn và tài liệu kỹ thuật |

Các mô tả kỹ thuật được đối chiếu với các điểm triển khai sau:

| Nội dung | Tệp và thành phần triển khai |
| --- | --- |
| Chuẩn hóa Modbus và OPC UA | `01_ABC_2026-11-22/01_AB_Duong/04_Ma_nguon_Duong/aas_sync.py`: hàm `normalize()` |
| Kiểm tra thứ tự mẫu | `AAS_Demo_Workspace/mqtt_bus.py`: phương thức `OrderedSamples.accept()` |
| Ghi và đối soát A/B | `AAS_Demo_Workspace/mqtt_aas_adapter.py`: hàm `write_ab()` |
| Cập nhật AAS và tạo snapshot | `AAS_Demo_Workspace/mqtt_aas_adapter.py`: phương thức `Adapter.writer()` |
| Tạo lệnh và kiểm tra phiên nguồn còn mới | `AAS_Demo_Workspace/mqtt_dashboard.py`: phương thức `MQTTDashboard.control()` |
| Kiểm tra lệnh và cập nhật mô hình dự kiến | `AAS_Demo_Workspace/mqtt_gateway_c.py`: phương thức `Gateway.command()` và `Gateway.send_pending()` |
| Mô hình bước lý tưởng | `AAS_Demo_Workspace/c_motor_model.py`: lớp `MotorModel`, hằng số `STEP_SECONDS` và `STEPS_PER_COMMAND` |
| Chế độ mô phỏng sử dụng chung mô hình | `AAS_Demo_Workspace/c_simulator.py`: lớp `SimulatedController` |
| Ngưỡng độ mới motor và môi trường | `AAS_Demo_Workspace/motor_c/hardware_model.py` và `AAS_Demo_Workspace/motor_c/environment_model.py`: hằng số `STALE_SECONDS` |
| Phát bước và hoãn đọc DHT khi motor chạy | `AAS_Demo_Workspace/motor_c/firmware/MotorC_DHT11Telemetry/MotorC_DHT11Telemetry.ino`: hàm `updateMotor()` và `updateEnvironment()` |
| Lựa chọn chế độ và lưu lịch sử | `AAS_Demo_Workspace/dashboard/server.py`: tham số `--c-mode` và đối tượng `HistoryStore` |
| Phân quyền topic | `simulation/mqtt/acl` |

## 14. Kiểm chứng và giới hạn

| Mức kiểm chứng | Nội dung | Giới hạn |
| --- | --- | --- |
| Kiểm thử ngoại tuyến | Logic MQTT, phân tách chế độ, mô hình C, quyền dashboard và trình diễn bảo mật | Không chứng minh đường truyền/phần cứng thực |
| Tích hợp trên hệ thống kiểm thử riêng | Broker/BaSyx thật, dữ liệu A/B/C, lệnh F/R/S, reconnect, xác thực/ACL | Nhánh Serial dùng đối tượng giả trong kiểm thử |
| Chạy với phần cứng | Cần quan sát thiết bị và telemetry khi trình diễn thực tế | Không có encoder để đo chuyển động trục |

Bộ kiểm tra nhóm workspace/MQTT/C/security được chạy lại ngày **11/12/2026: 42 kiểm thử đạt**, bằng lệnh dưới đây trong thư mục `AAS_Demo_Workspace`:

```powershell
& '..\.venv\Scripts\python.exe' -B -m unittest test_workspace test_mqtt_pipeline test_c_modes test_security_demo
```

Đây là kiểm thử ngoại tuyến, có các đối tượng nguồn/Serial/MQTT/HTTP giả trong những bài thử tương ứng. Lượt rà soát tài liệu ngày 11/12 không chạy lại Docker, tích hợp mạng hoặc phần cứng thật. Các kết quả tích hợp và ảnh ngày 08/12 là bằng chứng đã được ghi nhận trước đó, không phải kết quả mới của lượt rà soát này. Kết quả kiểm chứng cần đi kèm ngày thực hiện và phạm vi của từng bằng chứng.

Các giới hạn chính: triển khai trên máy cục bộ; chưa TLS xuyên suốt; chưa HMAC telemetry; trạng thái chống lặp chủ yếu trong bộ nhớ; mô hình C lý tưởng; DHT11 đo môi trường; chưa có mô hình dự báo hỏng hóc.

**Lưu ý về metadata lịch sử:** chuỗi mô tả của thuộc tính `StaleAfterSeconds` trong `AAS_Demo_Workspace/motor_c/environment_model.py` còn nhắc ngưỡng im lặng luồng truyền 2 giây. Hành vi hiện hành sử dụng `hardware_model.STALE_SECONDS = 3.0` cho motor và `environment_model.STALE_SECONDS = 6.0` cho mẫu môi trường. Tài liệu sử dụng các ngưỡng thực thi này; lượt biên tập không thay đổi mã nguồn hoặc metadata triển khai.

## 15. Vận hành và kiểm tra chức năng

### 15.1. Chuẩn bị môi trường

1. Chọn chế độ C mô phỏng hoặc C phần cứng. Chỉ sử dụng chế độ phần cứng khi thiết bị, kết nối và cổng Serial đã được kiểm tra.
2. Kiểm tra Docker Desktop đang chạy và môi trường Python đã cài các thư viện phụ thuộc. Dừng các tiến trình `aas_sync.py`, dashboard và gateway cũ trước khi chạy luồng hiện hành.
3. Với chế độ mô phỏng, mở `AAS_Demo_Workspace/AAS-Demo.code-workspace` trong Visual Studio Code; nhấn **Ctrl+Shift+B**, chọn **00 - Demo A B C mo phong - MQTT**. Không chạy đồng thời bộ tiến trình tương đương bằng terminal thủ công.
4. Mở `http://127.0.0.1:8090`; kiểm tra dữ liệu A/B/C/môi trường, nhãn **Mô phỏng**, chất lượng dữ liệu và kết quả đối soát. Nguồn môi trường mô phỏng cần khoảng 2,5 giây để có mẫu đầu.
5. Kiểm tra đăng nhập operator theo [hướng dẫn mật khẩu](HUONG_DAN_MAT_KHAU_VAN_HANH.md). Không ghi mật khẩu hoặc thông tin xác thực vào tài liệu và kết quả kiểm tra.
6. Xác định terminal của từng nguồn, gateway, adapter và dashboard để có thể dừng hoặc khởi động lại riêng từng thành phần.

Hướng dẫn đầy đủ về lệnh, dừng tiến trình và chuyển sang phần cứng: [chạy mô phỏng và phần cứng](HUONG_DAN_CHAY_MO_PHONG_AB.md). Khi dùng phần cứng, dừng tiến trình mô phỏng liên quan rồi chọn task **20 - Demo A B C phan cung - MQTT**, kiểm tra cổng COM và nhãn **Phần cứng**. Task phần cứng không tự phát lệnh quay. Gửi S và quan sát motor dừng trước khi Ctrl+C gateway; Ctrl+C không tự gửi S.

### 15.2. Quy trình kiểm tra chức năng

| Bước | Thao tác | Kết quả cần quan sát |
| --- | --- | --- |
| 1 | Mở Tổng quan | A/B/C/môi trường có dữ liệu, nhãn đúng chế độ và trạng thái chất lượng phù hợp |
| 2 | Kiểm tra quyền người xem, sau đó đăng nhập operator tại Điều khiển C | Người xem không gửi được lệnh; operator hợp lệ có quyền điều khiển |
| 3 | Gửi F, chờ hoàn thành; gửi R, chờ hoàn thành | Hướng và bộ đếm thay đổi; số bước còn lại về 0 nếu chạy đủ lệnh |
| 4 | Gửi F rồi S trước khi chuyển động hoàn thành; kiểm tra bảng dự kiến/phản hồi | Có kết quả xử lý lệnh dừng và telemetry mới; số bước còn lại về 0 |
| 5 | Ctrl+C riêng simulator A, chờ quá 3 giây rồi chạy lại A | A chuyển `stale` rồi phục hồi khi nhận mẫu mới; B/C tiếp tục nếu các tiến trình liên quan vẫn hoạt động |
| 6 | Mở Lịch sử DHT và xuất CSV | Biểu đồ có dữ liệu quan sát đã tích lũy; tệp CSV chứa dữ liệu tương ứng với chế độ đã chọn |

Để chạy lại riêng A, mở terminal PowerShell ở gốc repo:

```powershell
& '.\.venv\Scripts\python.exe' -B '.\01_ABC_2026-11-22\01_AB_Duong\04_Ma_nguon_Duong\motor_a_modbus.py'
```

Thời gian phát bước lý tưởng của một lệnh khoảng 2,05 giây. Để kiểm tra dừng giữa chừng, gửi S trước khi chuyển động hoàn thành. Nếu S đến sau thời điểm hoàn thành, kết quả chỉ xác nhận tiếp nhận lệnh dừng khi nguồn đã nghỉ. Tần suất snapshot và lịch xử lý có thể khiến giao diện bỏ qua một số trạng thái trung gian; kết quả kiểm tra chỉ ghi nhận các trạng thái đã quan sát được.

### 15.3. Xử lý sự cố

| Hiện tượng | Kiểm tra và xử lý | Giới hạn diễn giải |
| --- | --- | --- |
| Không truy cập được dashboard | Kiểm tra terminal máy chủ, cổng 8090 và tiến trình chạy trùng | Chưa xác nhận được trạng thái giao diện |
| Dữ liệu `unavailable` | Kiểm tra log adapter, BaSyx, MQTT và tiến trình nguồn | Chưa có snapshot khả dụng; dữ liệu lưu trước đó chưa phản ánh trạng thái hiện tại |
| Dữ liệu `stale` | Kiểm tra nguồn, gateway, broker và adapter; chờ mẫu mới sau khi phục hồi | Dữ liệu đã cũ; chưa đủ cơ sở kết luận motor đã dừng |
| Lệnh `rejected`, `expired` hoặc `unknown` | Kiểm tra quyền operator, chế độ, phiên C và độ mới; quan sát telemetry trước thao tác tiếp theo | Chưa xác nhận lệnh được thực hiện |
| Không có mẫu DHT mới | Cho motor nghỉ, chờ lần đọc mới và kiểm tra chất lượng mẫu | Firmware hoãn đọc DHT trong lúc phát bước |
| Phần cứng hoặc cổng COM không sẵn sàng | Kiểm tra kết nối, cổng Serial và tiến trình đang giữ cổng; sử dụng chế độ mô phỏng riêng nếu cần kiểm tra phần mềm | Kết quả mô phỏng không xác nhận vận hành phần cứng |

## 16. Các vấn đề kỹ thuật và hướng phát triển

| Câu hỏi | Trả lời trọng tâm |
| --- | --- |
| Vì sao không dùng MQTT cho mọi kết nối? | MQTT trao đổi sự kiện; adapter dùng API HTTP để cập nhật tài nguyên AAS trên BaSyx |
| Vì sao có cả command-result và telemetry? | Một bên báo xử lý lệnh, một bên báo trạng thái nguồn sau đó |
| AAS có phải toàn bộ Digital Twin? | AAS biểu diễn hồ sơ; dự án bổ sung đồng bộ, điều khiển và mô hình tham chiếu |
| C mô phỏng có khớp phần cứng không? | Cùng cấu trúc bản tin, luồng xử lý và lệnh, nhưng độ trễ và chuyển động cơ khí không được bảo đảm giống nhau |
| `aas_verified` có chứng minh số đo đúng không? | Chỉ xác nhận đối soát đọc/ghi AAS, không xác nhận cảm biến hay motor |
| Vì sao mô hình thử nghiệm có HMAC nhưng luồng vận hành chưa có? | HMAC đã được minh họa trong mô hình thử nghiệm; luồng vận hành chưa tích hợp mã xác thực bản tin HMAC |
| Tại sao dùng cả PostgreSQL và SQLite? | PostgreSQL là nơi lưu hồ sơ AAS của hệ thống BaSyx; SQLite lưu lịch sử và dữ liệu phục vụ dashboard |
| A/B có phải motor thật không? | A/B hiện là simulator Python, dùng giao thức Modbus TCP và OPC UA thật để trao đổi |
| ESP32 có gửi bản tin MQTT bằng Wi-Fi không? | Hiện ESP32 dùng USB Serial; gateway Python trên PC trao đổi MQTT |
| Khi gửi R, bộ đếm bước có giảm không? | Bộ đếm tổng cộng cả hai chiều; hướng nằm ở trường `direction` |
| Ngắt dashboard thì có tiếp tục ghi lịch sử không? | Không có quan sát mới từ dashboard khi server dừng; dữ liệu đã lưu SQLite vẫn được giữ |
| Đọc DHT mỗi 2,5 giây tại sao ngưỡng stale là 6 giây? | Khoảng thử đọc và giới hạn tuổi mẫu là hai tham số khác nhau; việc đọc còn bị hoãn khi motor chạy, và DHT phụ thuộc luồng truyền C |
| Kết quả khớp giữa mô hình dự kiến và C mô phỏng xác nhận điều gì? | Minh họa luồng xử lý và tính nhất quán phần mềm; hai phía dùng chung lớp `MotorModel` nên chưa xác thực độc lập chuyển động cơ khí |
| Mất MQTT motor có tự dừng không? | Không được suy ra như vậy; chưa có cơ chế dừng an toàn phần cứng được xác nhận. S là lệnh phần mềm, không thay dừng khẩn cấp |
| 42 kiểm thử đạt có nghĩa toàn hệ thống đã nghiệm thu? | Chỉ xác nhận các bài thử ngoại tuyến đã nêu; cần kiểm tra tích hợp và quan sát phần cứng riêng |

Hướng phát triển theo thứ tự: bổ sung TLS và chính sách bảo vệ API; tích hợp kiểm tra toàn vẹn có quản lý khóa; lưu bền trạng thái chống phát lại; mở rộng quan sát độ trễ và lỗi. Nếu cần Digital Twin cơ khí chính xác hơn, phải có phép đo chuyển động và mô hình được hiệu chỉnh tương ứng.

## 17. Danh sách kiểm tra vận hành

Danh sách dưới đây xác định các nội dung cần kiểm tra trong từng phiên vận hành. Đánh dấu hoàn thành chỉ khi có quan sát hoặc kết quả kiểm tra tương ứng.

- [ ] Các tiến trình nguồn, gateway, adapter, broker, BaSyx và dashboard hoạt động theo cấu hình đã chọn.
- [ ] Giao diện hiển thị đúng nhãn mô phỏng hoặc phần cứng cho C và môi trường.
- [ ] Dữ liệu A/B sử dụng đúng tên thuộc tính và đơn vị sau chuẩn hóa.
- [ ] Snapshot cập nhật thành công có kết quả đối soát AAS; lỗi ghi hoặc đọc lại được thể hiện đúng.
- [ ] Dữ liệu chuyển `stale` khi quá hạn và phục hồi khi nhận mẫu mới.
- [ ] Người xem không có quyền điều khiển; operator hợp lệ gửi được F/R/S.
- [ ] Kết quả lệnh và telemetry được kiểm tra riêng; `sent` không được dùng làm xác nhận chuyển động cơ khí.
- [ ] Bảng dự kiến/phản hồi sử dụng đúng nguồn C; phép đối chiếu chỉ được diễn giải khi dữ liệu còn mới và có ngữ cảnh lệnh phù hợp.
- [ ] Lịch sử và CSV được phân biệt theo chế độ; nhiệt độ môi trường được xác định đúng là dữ liệu không khí.
- [ ] Kết quả kiểm tra ghi rõ thời điểm, chế độ nguồn, phạm vi phần mềm/phần cứng và các thành phần giả lập nếu có.
- [ ] Mật khẩu, token và thông tin xác thực không xuất hiện trong tài liệu hoặc kết quả kiểm tra được chia sẻ.
- [ ] Với phần cứng, lệnh S được gửi và trạng thái dừng được quan sát trước khi dừng gateway.

## Tài liệu và mã nguồn đối chiếu

- [Luồng xử lý hiện hành](WORKFLOW_IOT_DIGITAL_TWIN.md).
- [Topic và schema MQTT](MQTT_TOPICS.md).
- [Kiến trúc MQTT và định danh AAS](../AAS_Demo_Workspace/docs/MQTT_ARCHITECTURE.md).
- [Mô hình C](../AAS_Demo_Workspace/c_motor_model.py), [adapter AAS](../AAS_Demo_Workspace/mqtt_aas_adapter.py), [ACL broker](../simulation/mqtt/acl).
- [Trình diễn bảo mật](DEMO_BAO_MAT_5_TINH_HUONG.md).
- [Hướng dẫn vận hành riêng](HUONG_DAN_CHAY_MO_PHONG_AB.md) và [mật khẩu operator](HUONG_DAN_MAT_KHAU_VAN_HANH.md).

*Cách xem: mở Markdown Preview để xem bảng, ảnh PNG và hình SVG. Các sơ đồ Mermaid cần trình xem hỗ trợ Mermaid. Hình 7–9 là ảnh chụp dashboard đang chạy với nguồn mô phỏng; các hình khác minh họa kiến trúc/chức năng hoặc diễn giải kết quả, theo chú thích từng hình.*
