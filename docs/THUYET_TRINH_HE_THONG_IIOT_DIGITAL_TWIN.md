# HỆ THỐNG IIoT VÀ DIGITAL TWIN DỰA TRÊN AAS

**Tài liệu học chung và tập thuyết trình cho toàn nhóm**

**Thuật ngữ chính:** Internet vạn vật công nghiệp (Industrial Internet of Things — IIoT); hồ sơ quản trị tài sản (Asset Administration Shell — AAS); bản sao số (Digital Twin).

**Phiên bản nội dung:** 11/12/2026 · **Môi trường:** Windows, triển khai trên máy cục bộ

**Phạm vi:** tích hợp đa giao thức, giám sát, điều khiển C hai chiều, mô hình tham chiếu và trình diễn bảo mật.

> Thông điệp chính: Hệ thống đưa các nguồn khác giao thức về một cấu trúc dữ liệu chung, cập nhật hồ sơ AAS và kết nối giám sát–điều khiển với mô hình bộ điều khiển C.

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
15. Kịch bản thuyết trình
16. Câu hỏi phản biện và hướng phát triển
17. Phân công, tập dượt và tự kiểm tra kiến thức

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

### 0.2. Mục đích và cách sử dụng

Tài liệu cung cấp kiến thức chung, nội dung kỹ thuật và kịch bản trình bày cho các thành viên. Mỗi trang chiếu trình bày một thông điệp chính, kèm sơ đồ hoặc các ý cần thiết. Phần diễn giải và lời trình bày gợi ý được sử dụng làm ghi chú cho người thuyết trình.

- **Tất cả thành viên:** đọc mục 0–9, 11, 14 và 16 để giải thích được luồng dữ liệu và luồng điều khiển.
- **Người biên soạn trang chiếu:** sử dụng trình tự 10 trang chiếu ở mục 15 cùng hình và chú thích trong các mục tương ứng.
- **Người vận hành trình diễn:** thực hành theo mục 15.2–15.4; kiểm tra đăng nhập và nhãn nguồn trước buổi báo cáo.
- **Toàn nhóm:** sử dụng mục 17 để đánh giá kiến thức ở cả phần phụ trách và phần liên quan.

**Năm nội dung cốt lõi:**

- A/B là nguồn mô phỏng khác giao thức; C có thể là mô phỏng hoặc ESP32 qua Serial.
- Gateway thu thập và chuẩn hóa; MQTT chuyển bản tin; adapter ghi và đối soát AAS trên BaSyx.
- Dashboard hiện hành nhận snapshot qua MQTT sau bước đối soát và cho phép operator gửi lệnh C.
- Digital Twin C sử dụng mô hình bộ điều khiển lý tưởng; bộ đếm bước chưa xác nhận chuyển động trục.
- `fresh`, `aas_verified` và `sent` lần lượt biểu thị độ mới của dữ liệu, kết quả đối soát AAS và trạng thái chuyển lệnh tới nguồn.

### 0.3. Phạm vi trách nhiệm và tài liệu tham chiếu

Giao thức quy định cách trao đổi dữ liệu; schema quy định cấu trúc bản tin; AAS tổ chức hồ sơ; mô hình tham chiếu tính trạng thái dự kiến; dashboard hiển thị kết quả và tiếp nhận thao tác vận hành.

Tài liệu mô tả luồng MQTT hiện hành. Một số tài liệu lịch sử, gồm `GIT_HANDOFF_PENDING.md`, `NOI_DUNG_TRIEN_KHAI_CHO_PPT.md` và phần nội dung cũ trong README dashboard, mô tả kiến trúc điều khiển trước khi chuyển sang MQTT, A/B chưa có đánh giá độ mới hoặc lịch sử chỉ lưu trong RAM. Khi biên soạn trang chiếu, sử dụng tài liệu này cùng [luồng xử lý hiện hành](WORKFLOW_IOT_DIGITAL_TWIN.md) và [README workspace](../AAS_Demo_Workspace/README.md).

## 1. Bài toán và mục tiêu

Trong hệ thống công nghiệp, mỗi thiết bị có thể sử dụng giao thức và cách biểu diễn dữ liệu khác nhau. Phần mềm giám sát phải hiểu các nguồn này, chuẩn hóa đơn vị, nhận biết dữ liệu còn mới và liên kết dữ liệu với đúng thiết bị.

Dự án tổ chức hệ thống thành ba nhóm chức năng: thu thập và chuẩn hóa tại gateway; ánh xạ và cập nhật hồ sơ AAS tại adapter/BaSyx; giám sát và tương tác tại dashboard. MQTT kết nối các tiến trình; BaSyx cung cấp API lưu và truy cập hồ sơ AAS.

| Mục tiêu | Cách hiện thực trong dự án |
| --- | --- |
| Tích hợp đa giao thức | Nhận Modbus TCP, OPC UA và USB Serial |
| Thống nhất dữ liệu | Gateway chuẩn hóa tên, đơn vị; adapter ánh xạ sang AAS |
| Giám sát có kiểm chứng | Ghi BaSyx, đọc lại đối soát rồi gửi snapshot |
| Tương tác hai chiều | Operator gửi F/R/S và quan sát phản hồi C |
| Minh họa Digital Twin | So sánh mô hình bộ điều khiển lý tưởng với telemetry C |
| Trình bày bảo mật | Xác thực, phân quyền, chống lặp và năm tình huống kiểm tra |

**Kết quả hướng tới:** một nguyên mẫu IIoT có thể trình diễn bằng phần mềm, sau đó chuyển nguồn C sang phần cứng với cùng giao diện vận hành.

**Lời trình bày gợi ý:** “Nếu mỗi thiết bị dùng một giao thức và đơn vị khác nhau, ứng dụng phải xử lý nhiều kiểu dữ liệu. Nhóm xây dựng gateway để thu thập và chuẩn hóa, dùng AAS để tổ chức hồ sơ, rồi cung cấp một dashboard chung. Phần C bổ sung điều khiển và mô hình trạng thái dự kiến.”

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

![Hình phần cứng dạng SVG để sử dụng trên trang chiếu](images/mo_hinh_phan_cung.svg)

**A/B** minh họa khả năng tích hợp thiết bị công nghiệp khác giao thức. **C** là đối tượng trọng tâm để trình bày vòng điều khiển hai chiều và đối chiếu Digital Twin. ESP32 hiện không kết nối MQTT trực tiếp; gateway trên máy tính thực hiện phần này.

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

**Trình tự giải thích sơ đồ:** bắt đầu ở A/B/C bên nguồn, theo mũi tên tới gateway, broker, adapter và BaSyx; sau đó chỉ snapshot quay về dashboard. Cuối cùng mới theo chiều lệnh từ dashboard về C. Hai chiều dùng chung broker nhưng khác topic.

**Lời trình bày gợi ý:** “Gateway làm việc với giao thức thiết bị. Adapter làm việc với mô hình AAS. Broker nối các chương trình qua bản tin. Dashboard nhận kết quả đã đối soát để người vận hành theo dõi và tương tác.”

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

**Lời trình bày gợi ý:** “MQTT giúp dữ liệu đến nơi nhận. AAS giúp phần mềm biết dữ liệu đó thuộc thiết bị nào và được tổ chức ra sao. BaSyx cung cấp API để lưu và truy cập hồ sơ ấy.”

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

Điểm cần trình bày: dashboard nhận **snapshot sau bước đối soát**, giúp phân biệt “đã nhận dữ liệu nguồn” với “đã cập nhật hồ sơ số”. Đối soát xác nhận giá trị đọc lại, không thay thế kiểm chứng tính đúng đắn của cảm biến hoặc một giao dịch nguyên tử cho mọi thuộc tính.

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

**Lời trình bày gợi ý:** “Cùng 35°C nhưng nguồn A và B biểu diễn khác nhau. Gateway xử lý khác biệt đó. Adapter tiếp tục đưa dữ liệu vào đúng hồ sơ AAS và kiểm tra lại trước khi gửi snapshot lên dashboard.”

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

Digital Twin trong phạm vi dự án được trình bày qua ba phần: **hồ sơ số**, **đồng bộ trạng thái** và **mô hình tham chiếu có tương tác hai chiều**. C là nguồn dùng để minh họa đầy đủ ba phần này.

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

**Lời trình bày gợi ý:** “Nhóm triển khai nguyên mẫu Digital Twin ở phạm vi bộ điều khiển C. Chúng em có hồ sơ số, cập nhật trạng thái, điều khiển hai chiều và mô hình dự kiến. Phản hồi phần cứng hiện là telemetry của ESP32; để xác nhận chuyển động trục cần bổ sung encoder.”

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

**Các điểm có thể chỉ trực tiếp khi thuyết trình:**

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

| Chức năng | Nội dung dùng khi thuyết trình |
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

**Cách trình bày hình:** đọc từng hàng từ tình huống → kết quả mô hình → kết quả mã nguồn hiện tại. Hàng màu cam là khoảng trống đã được bài thử xác nhận: giá trị 95°C bị sửa thành 25°C vẫn nằm trong miền hợp lệ, nên kiểm tra cấu trúc bản tin và miền giá trị không thay thế HMAC.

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
| `docs/` | Hướng dẫn và tài liệu thuyết trình |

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

Đây là kiểm thử ngoại tuyến, có các đối tượng nguồn/Serial/MQTT/HTTP giả trong những bài thử tương ứng. Lượt rà soát tài liệu ngày 11/12 không chạy lại Docker, tích hợp mạng hoặc phần cứng thật. Các kết quả tích hợp và ảnh ngày 08/12 là bằng chứng đã được ghi nhận trước đó, không phải kết quả mới của lượt rà soát này. Khi báo cáo, nêu rõ ngày và phạm vi của từng bằng chứng.

Các giới hạn chính: triển khai trên máy cục bộ; chưa TLS xuyên suốt; chưa HMAC telemetry; trạng thái chống lặp chủ yếu trong bộ nhớ; mô hình C lý tưởng; DHT11 đo môi trường; chưa có mô hình dự báo hỏng hóc.

**Lưu ý về metadata lịch sử:** chuỗi mô tả của thuộc tính `StaleAfterSeconds` trong `AAS_Demo_Workspace/motor_c/environment_model.py` còn nhắc ngưỡng im lặng luồng truyền 2 giây. Hành vi hiện hành sử dụng `hardware_model.STALE_SECONDS = 3.0` cho motor và `environment_model.STALE_SECONDS = 6.0` cho mẫu môi trường. Tài liệu sử dụng các ngưỡng thực thi này; lượt biên tập không thay đổi mã nguồn hoặc metadata triển khai.

## 15. Kịch bản thuyết trình đề xuất — 15 phút

### 15.1. Mười trang chiếu và lời trình bày gợi ý

Kịch bản có tổng thời lượng 15 phút, gồm khoảng 3 phút trình diễn; thời gian phản biện tính riêng. Các bảng kỹ thuật cung cấp nội dung tham khảo. Người trình bày lựa chọn thông tin phù hợp với từng trang chiếu và sử dụng phần lời trình bày gợi ý để luyện tập.

| Trang chiếu | Thời lượng | Chữ chính trên trang chiếu | Hình/bằng chứng |
| --- | --- | --- | --- |
| 1. Bài toán | 1 phút | Nhiều giao thức → dữ liệu chung → giám sát và tương tác | Tên đề tài và ba đối tượng A/B/C |
| 2. Đối tượng | 1 phút | A: Modbus; B: OPC UA; C: mô phỏng/Serial | Hình 1 và bảng mục 2 |
| 3. Kiến trúc | 2 phút | Gateway → MQTT → adapter → BaSyx → snapshot | Hình 2 |
| 4. Chuẩn hóa và AAS | 1,5 phút | Đổi đơn vị; shell → submodel → property | Ví dụ 35°C và hình 3 |
| 5. Đối soát và độ mới | 1 phút | PATCH → GET; fresh/stale | Hình 4 và ba nhãn ở mục 11 |
| 6. Điều khiển C | 1 phút | Operator → command → gateway → nguồn C | Hình 5; F/R/S |
| 7. Digital Twin C | 1,5 phút | Mô hình 512 bước, 4 ms/bước; dự kiến/phản hồi | Hình 6 |
| 8. Trình diễn sản phẩm | 3 phút | Tổng quan → F/R/S → stale/phục hồi → lịch sử | Dashboard đang chạy |
| 9. Bảo mật | 2 phút | Xác thực, ACL, chống lặp; phân biệt mô hình thử nghiệm và dự án | Hình 10, bảng mục 12.2 |
| 10. Kết quả và giới hạn | 1 phút | Tích hợp, đối soát, điều khiển, mô hình tham chiếu | Phạm vi kiểm chứng ở mục 14 |

**Trang chiếu 1 — bài toán:** “Thiết bị công nghiệp có thể sử dụng giao thức và cách biểu diễn dữ liệu khác nhau. Dự án xây dựng nguyên mẫu thu thập và chuẩn hóa các nguồn này vào hồ sơ AAS, hỗ trợ giám sát trên dashboard và tương tác hai chiều với nguồn C.”

**Trang chiếu 2 — đối tượng:** “A và B là hai nguồn mô phỏng trao đổi dữ liệu qua Modbus TCP và OPC UA. Nguồn C có hai chế độ: mô phỏng bằng phần mềm hoặc phần cứng gồm ESP32, động cơ bước và DHT11. Giao diện hiển thị nhãn chế độ để phân biệt dữ liệu giả lập và dữ liệu phần cứng.”

**Trang chiếu 3 — kiến trúc:** “Gateway đọc và chuẩn hóa dữ liệu nguồn. Broker MQTT chuyển telemetry tới adapter. Adapter cập nhật AAS bằng API BaSyx, đọc lại để đối soát, sau đó gửi snapshot qua MQTT về dashboard. Theo chiều điều khiển, dashboard gửi lệnh qua broker tới gateway C.”

**Trang chiếu 4 — chuẩn hóa và AAS:** “Ví dụ cùng 35°C: A có thể biểu diễn bằng thanh ghi 350, còn B là 308,15 K. Gateway đưa về cùng °C. Sau đó dữ liệu được gắn vào thuộc tính của đúng hồ sơ thiết bị. Shell định danh, submodel nhóm thông tin, property chứa giá trị.”

**Trang chiếu 5 — đối soát và độ mới:** “Adapter đối soát để xác nhận giá trị đọc lại từ AAS khớp với giá trị đã ghi. Dashboard đánh giá độ mới để xác định mẫu còn trong thời hạn sử dụng. Giá trị cuối có thể vẫn lưu trong AAS sau khi nguồn dừng, nên việc đọc được giá trị chưa đủ xác nhận nguồn còn hoạt động.”

**Trang chiếu 6 — điều khiển:** “Người vận hành đăng nhập với quyền operator để gửi F/R/S. Gateway kiểm tra ID, phiên đích và hạn dùng rồi chuyển lệnh tới nguồn C. Bản tin kết quả báo trạng thái xử lý lệnh; telemetry tiếp theo báo trạng thái bộ điều khiển. Với phần cứng, trạng thái `sent` chỉ xác nhận gateway đã ghi lệnh Serial.”

**Trang chiếu 7 — mô hình tham chiếu:** “Mô hình dự kiến dùng 512 bước mỗi lệnh và 4 ms mỗi bước. Dashboard đặt dự kiến cạnh phản hồi nguồn. Hiện phản hồi là trạng thái bộ điều khiển; việc xác định góc trục thực và mất bước cần phép đo bằng encoder. Chế độ mô phỏng dùng chung lớp mô hình nên chỉ minh họa tính nhất quán của luồng xử lý.”

**Trang chiếu 8 — trình diễn:** “Phần trình diễn kiểm tra ba chức năng: hiển thị dữ liệu đa nguồn trên cùng giao diện; điều khiển C và đối chiếu phản hồi; phát hiện dữ liệu cũ khi ngắt nguồn và phục hồi khi nhận mẫu mới.” Thực hiện theo mục 15.3. Khi sử dụng ảnh dự phòng, ghi rõ ảnh thuộc phiên mô phỏng ngày 08/12/2026. Ảnh trạng thái tham chiếu ban đầu chưa chứng minh lệnh đã thực thi.

**Trang chiếu 9 — phân biệt triển khai và minh họa:** “Dự án có tài khoản MQTT, ACL theo topic và operator trên dashboard. Bộ trình diễn bảo mật tách mô hình chính sách khỏi kiểm tra mã nguồn hiện có. HMAC phát hiện sửa bản tin trong mô hình thử nghiệm, còn luồng telemetry hiện chưa tích hợp HMAC; TLS cũng là phần cần bổ sung.” Với 2 phút, dùng bảng/hình kết quả đã chuẩn bị; nếu chạy cả năm tình huống và giải thích chi tiết cần dành thêm khoảng 5 phút hoặc giảm phần khác.

**Trang chiếu 10 — kết quả và hướng tiếp theo:** “Nhóm đã xây dựng luồng tích hợp đa giao thức, ghi/đọc đối soát AAS, giám sát và điều khiển C, cùng mô hình tham chiếu. Bộ 42 kiểm thử ngoại tuyến đã được chạy lại. Bước tiếp theo là xác thực thêm với phần cứng, bổ sung đo chuyển động, TLS, kiểm tra toàn vẹn bản tin và lưu bền trạng thái chống phát lại.”

### 15.2. Chuẩn bị trước buổi trình bày

1. Chọn trước **C mô phỏng** hoặc **C phần cứng**. Nên tập bản mô phỏng trước; chỉ bổ sung phần cứng khi đã thử trọn luồng thực tế.
2. Kiểm tra Docker Desktop chạy và môi trường Python đã cài các thư viện phụ thuộc. Dừng các bản `aas_sync.py`, dashboard hoặc gateway cũ trước khi chạy luồng hiện hành.
3. Mở `AAS_Demo_Workspace/AAS-Demo.code-workspace` trong VS Code; nhấn **Ctrl+Shift+B**, chọn **00 - Demo A B C mo phong - MQTT**. Không chạy thêm bộ terminal thủ công cùng lúc.
4. Mở `http://127.0.0.1:8090`; kiểm tra A/B/C/môi trường có dữ liệu, nhãn **Mô phỏng**, chất lượng và kết quả đối soát. DHT mô phỏng cần khoảng 2,5 giây để có mẫu đầu.
5. Kiểm tra đăng nhập operator trước buổi báo cáo theo [hướng dẫn mật khẩu](HUONG_DAN_MAT_KHAU_VAN_HANH.md). Không đưa mật khẩu hoặc tệp thông tin xác thực lên trang chiếu.
6. Tập F, R và S; biết terminal nào chạy simulator A để trình diễn ngắt riêng nguồn. Chuẩn bị ảnh/video đã ghi với nhãn nguồn và thời điểm rõ ràng.
7. Để sẵn tab Tổng quan, Điều khiển C, Lịch sử DHT và tài liệu hình kiến trúc. Người nói và người thao tác thống nhất tín hiệu chuyển bước.

Hướng dẫn đầy đủ về lệnh, dừng tiến trình và chuyển sang phần cứng: [chạy mô phỏng và phần cứng](HUONG_DAN_CHAY_MO_PHONG_AB.md). Khi dùng phần cứng, dừng tiến trình mô phỏng liên quan rồi chọn task **20 - Demo A B C phan cung - MQTT**, kiểm tra COM và nhãn **Phần cứng**. Task phần cứng không tự phát lệnh quay. Gửi S và quan sát motor dừng trước khi Ctrl+C gateway; Ctrl+C không tự gửi S.

### 15.3. Trình diễn chính khoảng ba phút

| Bước | Thao tác | Quan sát mong đợi | Câu giải thích |
| --- | --- | --- | --- |
| 1 · 25 giây | Mở Tổng quan | A/B/C/môi trường có dữ liệu và nhãn đúng chế độ | “A/B khác giao thức nhưng đã được chuẩn hóa về cùng giao diện.” |
| 2 · 25 giây | Mở Điều khiển C, đăng nhập operator | Quyền điều khiển được cấp sau đăng nhập | “Người xem có quyền đọc; quyền gửi lệnh được kiểm tra ở server.” |
| 3 · 40 giây | Gửi F, chờ hoàn thành; gửi R, chờ hoàn thành | Trạng thái, hướng và bộ đếm thay đổi; số bước còn lại về 0 nếu chạy đủ | “Đây là bước đã phát của bộ điều khiển; chiều nằm ở direction.” |
| 4 · 30 giây | Gửi F rồi S sớm; xem bảng dự kiến/phản hồi | Có phản hồi lệnh dừng và telemetry mới; số bước còn lại về 0 | “Command-result và telemetry cung cấp hai loại xác nhận khác nhau.” |
| 5 · 35 giây | Ctrl+C riêng simulator A; chờ quá 3 giây; chạy lại A | A chuyển stale rồi phục hồi khi có mẫu mới; B/C tiếp tục nếu các tiến trình khác vẫn chạy | “Heartbeat không biến mẫu cũ thành mẫu mới.” |
| 6 · 25 giây | Mở Lịch sử DHT và xuất CSV | Có biểu đồ và tệp CSV được xuất nếu đã tích lũy đủ dữ liệu | “SQLite lưu lịch sử dashboard quan sát, tách dữ liệu theo chế độ C.” |

Để chạy lại riêng A, mở terminal PowerShell ở gốc repo:

```powershell
& '.\.venv\Scripts\python.exe' -B '.\01_ABC_2026-11-22\01_AB_Duong\04_Ma_nguon_Duong\motor_a_modbus.py'
```

Thời gian phát bước lý tưởng của một lệnh khoảng 2,05 giây. Để kiểm tra dừng giữa chừng, gửi S trước khi chuyển động hoàn thành. Nếu S đến sau thời điểm hoàn thành, kết quả chỉ xác nhận tiếp nhận lệnh dừng khi nguồn đã nghỉ. Tần suất snapshot và lịch xử lý có thể khiến giao diện bỏ qua một số trạng thái trung gian; phần báo cáo chỉ sử dụng các trạng thái đã quan sát được.

### 15.4. Khi trình diễn không cho kết quả mong đợi

| Hiện tượng | Cách kiểm tra/xử lý | Cách trình bày trung thực |
| --- | --- | --- |
| Không mở được dashboard | Xem terminal server và cổng 8090; kiểm tra có chạy trùng tiến trình | Chuyển sang ảnh/video đã chuẩn bị, ghi rõ thời điểm và nguồn |
| Ô dữ liệu unavailable | Xem log adapter, trạng thái BaSyx/MQTT và tiến trình nguồn | “Chưa nhận được snapshot khả dụng”; không gọi giá trị cũ là dữ liệu đang được cập nhật |
| Dữ liệu stale | Kiểm tra nguồn, gateway, broker và adapter; chờ mẫu mới sau phục hồi | Giải thích ý nghĩa tuổi mẫu, không kết luận thiết bị đã dừng |
| Lệnh rejected/expired/unknown | Kiểm tra operator, chế độ, phiên C và dữ liệu fresh; quan sát telemetry trước thao tác tiếp | Không nói lệnh thành công khi chưa có bằng chứng |
| Không có mẫu DHT mới | Cho motor nghỉ, chờ lần đọc mới và kiểm tra chất lượng | Giải thích cơ chế hoãn đọc DHT trong lúc phát bước |
| Phần cứng hoặc cổng COM không sẵn sàng | Dùng chế độ mô phỏng đã tập, gắn nhãn rõ | Không dùng dữ liệu mô phỏng để tuyên bố đã đo/chạy phần cứng trong buổi đó |

Nếu sự cố chưa được xử lý trong thời gian trình diễn, sử dụng bằng chứng dự phòng có chú thích nguồn và thời điểm. Phần trình bày tiếp tục theo kiến trúc và phạm vi đã kiểm chứng.

## 16. Câu hỏi phản biện và hướng phát triển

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

## 17. Phân công, tập dượt và tự kiểm tra kiến thức

### 17.1. Phân công theo vai trò, điều chỉnh theo số thành viên

Bảng dưới đề xuất bốn vai trò. Nhóm điều chỉnh việc ghép hoặc tách vai trò theo số thành viên và phân công thực tế.

| Vai trò | Phần trình bày chính | Phải giải thích được | Câu chuyển phần gợi ý |
| --- | --- | --- | --- |
| Người 1 · bài toán và đối tượng | Trang chiếu 1–2 | A/B/C là gì, đâu là mô phỏng/phần cứng | “Từ các nguồn khác nhau này, phần tiếp theo giải thích cách nhóm đưa dữ liệu về luồng chung.” |
| Người 2 · kiến trúc và dữ liệu | Trang chiếu 3–5 | Gateway, broker, adapter, AAS, ví dụ 35°C, đối soát và độ mới | “Sau luồng giám sát, phần tiếp theo mô tả luồng lệnh từ người vận hành tới nguồn C.” |
| Người 3 · điều khiển và mô hình | Trang chiếu 6–8 | F/R/S, sent và telemetry, mô hình C, giới hạn phép đo | “Phần trình diễn cho thấy luồng tương tác; phần tiếp theo là các kiểm soát truy cập và giới hạn kiểm chứng.” |
| Người 4 · bảo mật và kết quả | Trang chiếu 9–10 | ACL, viewer/operator, mô hình thử nghiệm và dự án, phạm vi kiểm thử | “Nguyên mẫu đã có luồng tích hợp và tương tác; các bước tiếp theo tập trung vào đo thực và bảo vệ đường truyền.” |

Người vận hành trình diễn có thể khác người thuyết trình. Mỗi bước có một người chịu trách nhiệm thao tác giao diện và terminal để tránh thao tác đồng thời. Tất cả thành viên cần giải thích được năm nội dung cốt lõi ở mục 0.2.

### 17.2. Một buổi tập chung khoảng 45 phút

1. **10 phút — vẽ lại kiến trúc:** mỗi người tự vẽ luồng dữ liệu và luồng lệnh; so với mục 3, 6 và 7, sửa các mũi tên còn thiếu.
2. **10 phút — giải thích chéo:** từng người giải thích ví dụ 35°C và lệnh F trong 60–90 giây, không đọc nguyên văn. Người nghe kiểm tra trách nhiệm của từng thành phần và bằng chứng xác nhận từng bước.
3. **15 phút — chạy toàn bài:** tập đúng thứ tự trang chiếu, câu chuyển phần và thao tác trình diễn; một người bấm giờ. Nếu quá giờ, rút phần chi tiết kỹ thuật, giữ bài toán, luồng chính, phần trình diễn và giới hạn.
4. **10 phút — phản biện:** hỏi ngẫu nhiên câu ở mục 16 cho thành viên không phụ trách phần đó. Tập chuyển sang ảnh/video nếu dịch vụ chưa sẵn sàng.

### 17.3. Danh sách kiểm tra trước khi hoàn tất nội dung

- [ ] Mỗi người giải thích được gateway, MQTT, adapter, AAS, BaSyx và dashboard bằng lời của mình.
- [ ] Mỗi thành viên mô tả đúng luồng xử lý một mẫu dữ liệu A/B và luồng gửi một lệnh C.
- [ ] Trang chiếu và lời trình bày thống nhất: A/B mô phỏng; C theo chế độ đã chọn; DHT đo không khí.
- [ ] Phân biệt được `fresh`, `aas_verified`, `sent` và phản hồi cơ khí thực.
- [ ] Biết dự kiến nằm trong snapshot MQTT, còn AAS lưu telemetry nguồn.
- [ ] Không gọi bộ đếm bước là góc đo, RPM thực hoặc bằng chứng không mất bước.
- [ ] Phân biệt được kết quả mô hình bảo mật ngoại tuyến, kiểm tra mã nguồn và kiểm tra broker thật.
- [ ] Có người vận hành trình diễn, người dự phòng, ảnh/video có chú thích nguồn và thời điểm.
- [ ] Đã thử đăng nhập, F/R/S, stale/phục hồi và xuất CSV trước buổi báo cáo.
- [ ] Nói đúng phạm vi 42 kiểm thử ngoại tuyến; chỉ tuyên bố chạy phần cứng nếu có quan sát/bằng chứng tương ứng.

### 17.4. Bài tự kiểm tra nhanh — trả lời trước khi xem gợi ý

| Câu hỏi | Ý chính cần có |
| --- | --- |
| Một mẫu tới broker rồi, vì sao dashboard chưa báo AAS verified? | Còn bước kiểm tra, PATCH và GET đối soát ở adapter |
| AAS còn giá trị 35°C thì có đủ gọi nguồn đang online không? | Cần kiểm tra tuổi mẫu/kênh cập nhật; giá trị lưu có thể đã cũ |
| F đã sent nhưng trục không quay, có mâu thuẫn không? | Sent chỉ xác nhận chuyển lệnh; cần telemetry và quan sát cơ khí |
| Tại sao DHT stale dù C còn phát bản tin? | Mẫu DHT có tuổi riêng và có thể chưa được đọc lại khi motor chạy |
| Có thể lấy ảnh C mô phỏng để chứng minh phần cứng hoạt động không? | Không; phải gắn đúng nguồn và dùng bằng chứng phần cứng riêng |
| Mô hình sai lệch 10 bước có đủ kết luận motor mất bước không? | Không; bộ đếm chưa đo trục, sai lệch còn do lịch xử lý/độ trễ |
| Schema hợp lệ có ngăn sửa 95°C thành 25°C không? | Không nếu giá trị mới vẫn hợp lệ; pipeline hiện chưa có HMAC |

Khi trả lời phản biện, nêu kết quả đã kiểm chứng, giới hạn của bằng chứng và phép đo hoặc bài thử cần bổ sung. Không suy diễn kết quả ngoài phạm vi kiểm tra.

## Tài liệu và mã nguồn đối chiếu

- [Luồng xử lý hiện hành](WORKFLOW_IOT_DIGITAL_TWIN.md).
- [Topic và schema MQTT](MQTT_TOPICS.md).
- [Kiến trúc MQTT và định danh AAS](../AAS_Demo_Workspace/docs/MQTT_ARCHITECTURE.md).
- [Mô hình C](../AAS_Demo_Workspace/c_motor_model.py), [adapter AAS](../AAS_Demo_Workspace/mqtt_aas_adapter.py), [ACL broker](../simulation/mqtt/acl).
- [Trình diễn bảo mật](DEMO_BAO_MAT_5_TINH_HUONG.md).
- [Hướng dẫn vận hành riêng](HUONG_DAN_CHAY_MO_PHONG_AB.md) và [mật khẩu operator](HUONG_DAN_MAT_KHAU_VAN_HANH.md).

*Cách xem: mở Markdown Preview để xem bảng, ảnh PNG và hình SVG. Các sơ đồ Mermaid cần trình xem hỗ trợ Mermaid. Hình 7–9 là ảnh chụp dashboard đang chạy với nguồn mô phỏng; các hình khác minh họa kiến trúc/chức năng hoặc diễn giải kết quả, theo chú thích từng hình.*
