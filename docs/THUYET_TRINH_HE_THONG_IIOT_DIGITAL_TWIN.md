# HỆ THỐNG IIoT VÀ DIGITAL TWIN DỰA TRÊN AAS

**Tài liệu thuyết trình dự án**  
**Phiên bản nội dung:** 08/12/2026 · **Môi trường:** Windows, triển khai local  
**Phạm vi:** tích hợp đa giao thức, giám sát, điều khiển C hai chiều, mô hình tham chiếu và demo bảo mật.

> Thông điệp chính: Hệ thống đưa các nguồn khác giao thức về một cấu trúc dữ liệu chung, cập nhật hồ sơ AAS và kết nối giám sát–điều khiển với mô hình bộ điều khiển C.

## Mục lục

1. Bài toán và mục tiêu
2. Đối tượng và phần cứng
3. Kiến trúc hệ thống
4. Vai trò các giao thức
5. Mô hình dữ liệu AAS
6. Workflow giám sát
7. Workflow điều khiển
8. Digital Twin và mô hình tham chiếu
9. Mapping mô phỏng–phần cứng
10. Dashboard và dữ liệu lịch sử
11. Chất lượng dữ liệu và xử lý lỗi
12. Bảo mật và năm tình huống demo
13. Tổ chức mã nguồn
14. Kiểm chứng và giới hạn
15. Kịch bản thuyết trình
16. Câu hỏi phản biện và hướng phát triển

## 1. Bài toán và mục tiêu

Trong hệ thống công nghiệp, mỗi thiết bị có thể sử dụng giao thức và cách biểu diễn dữ liệu khác nhau. Phần mềm giám sát phải hiểu các nguồn này, chuẩn hóa đơn vị, nhận biết dữ liệu còn mới và liên kết dữ liệu với đúng thiết bị.

Dự án giải quyết bài toán đó bằng ba lớp: **gateway thu thập**, **AAS chuẩn hóa hồ sơ số** và **dashboard tương tác**. MQTT kết nối các tiến trình; BaSyx cung cấp nơi lưu và truy cập hồ sơ AAS.

| Mục tiêu | Cách hiện thực trong dự án |
| --- | --- |
| Tích hợp đa giao thức | Nhận Modbus TCP, OPC UA và USB Serial |
| Thống nhất dữ liệu | Gateway chuẩn hóa tên, đơn vị; adapter ánh xạ sang AAS |
| Giám sát có kiểm chứng | Ghi BaSyx, đọc lại đối soát rồi gửi snapshot |
| Tương tác hai chiều | Operator gửi F/R/S và quan sát phản hồi C |
| Minh họa Digital Twin | So sánh mô hình bộ điều khiển lý tưởng với telemetry C |
| Trình bày bảo mật | Xác thực, phân quyền, chống lặp và bộ demo năm tình huống |

**Kết quả hướng tới:** một nguyên mẫu IIoT có thể trình diễn bằng phần mềm, sau đó chuyển nguồn C sang phần cứng với cùng giao diện vận hành.

## 2. Đối tượng và phần cứng

| Đối tượng | Nguồn | Dữ liệu/chức năng |
| --- | --- | --- |
| Motor A | Python mô phỏng Modbus TCP | Nhiệt độ, tốc độ, dòng điện, trạng thái |
| Motor B | Python mô phỏng OPC UA | Tương tự A; nhiệt độ nguồn dùng Kelvin |
| C mô phỏng | Bộ điều khiển và DHT giả lập | F/R/S, bộ đếm bước, trạng thái, môi trường giả lập |
| C phần cứng | ESP32-C3, ULN2003, 28BYJ-48, DHT11 | Điều khiển step motor và thu thập môi trường |

![Hình 1 — Kết nối chức năng của phần cứng C](images/mo_hinh_phan_cung.svg)

*Hình 1. Máy tính trao đổi với ESP32 qua USB Serial; DHT11 đo không khí. Đây là hình minh họa chức năng, không phải sơ đồ đấu chân.*

**A/B** minh họa khả năng tích hợp thiết bị công nghiệp khác giao thức. **C** là đối tượng trọng tâm để trình bày vòng điều khiển hai chiều và đối chiếu Digital Twin. ESP32 hiện không kết nối MQTT trực tiếp; gateway trên máy tính thực hiện phần này.

## 3. Kiến trúc hệ thống

![Hình 2 — Kiến trúc hệ thống: giám sát và điều khiển](images/kien_truc_he_thong.svg)

*Hình 2. Kiến trúc triển khai local, đọc từng cột từ trên xuống. Màu xanh biểu diễn dữ liệu/phản hồi; màu cam biểu diễn lệnh điều khiển. Các khối lặp lại là cùng thành phần, được vẽ ở từng bước để tránh giao cắt. Hai luồng dùng chung broker nhưng khác nhóm topic.*

[Mở hình kiến trúc kích thước đầy đủ](images/kien_truc_he_thong.svg).

| Thành phần | Trách nhiệm chính |
| --- | --- |
| Gateway A/B | Đọc nguồn, chuẩn hóa và publish telemetry |
| Gateway C | Quản lý nguồn C, xử lý lệnh và tạo trạng thái mô hình dự kiến |
| MQTT broker | Chuyển tiếp bản tin theo topic, xác thực và phân quyền |
| AAS adapter | Kiểm tra dữ liệu, cập nhật BaSyx, đối soát và publish snapshot |
| BaSyx/PostgreSQL | Lưu và cung cấp hồ sơ AAS |
| Dashboard/SQLite | Hiển thị, điều khiển, ghi lịch sử, nhật ký và xuất CSV |

## 4. Vai trò các giao thức

| Giao thức | Vị trí | Lý do sử dụng |
| --- | --- | --- |
| Modbus TCP | Motor A → gateway | Minh họa dữ liệu công nghiệp dạng thanh ghi |
| OPC UA | Motor B → gateway | Minh họa nguồn có các node dữ liệu |
| USB Serial | ESP32 ↔ gateway C | Sử dụng firmware và phần cứng hiện có |
| MQTT | Gateway ↔ adapter/dashboard qua broker | Tách bên phát và bên nhận, phân phối dữ liệu và lệnh theo topic |
| HTTP REST | Adapter ↔ BaSyx | Truy cập API đọc/ghi hồ sơ AAS |
| HTTP | Trình duyệt ↔ dashboard | Hiển thị dữ liệu và tiếp nhận thao tác người dùng |

**Vì sao vẫn dùng HTTP sau MQTT?** Adapter nhận sự kiện qua MQTT, sau đó cập nhật tài nguyên AAS bằng API HTTP của BaSyx. Đây là hai nhiệm vụ khác nhau trong cùng workflow.

MQTT dùng JSON, **QoS 1**, **retain=false**. QoS 1 có thể giao lặp, nên ứng dụng còn kiểm tra sequence, phiên và ID lệnh.

| Nhóm topic | Ví dụ | Bên phát → bên nhận |
| --- | --- | --- |
| Telemetry | `iiot/v1/motor-a/telemetry` | Gateway → adapter |
| Snapshot | `iiot/v1/twin/C_SIM` | Adapter → dashboard |
| Command | `iiot/v1/motor-c-sim/command` | Dashboard → gateway C |
| Command result | `iiot/v1/motor-c-sim/command-result` | Gateway C → dashboard |

Danh sách đầy đủ nằm trong [tài liệu topic MQTT](MQTT_TOPICS.md).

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

Gateway đổi nhiệt độ B từ Kelvin sang °C trước khi đưa vào pipeline chung. Dữ liệu mô phỏng và dữ liệu C thật có định danh riêng. **Giá trị mô hình dự kiến được đưa vào snapshot MQTT; AAS lưu telemetry nguồn đã quan sát.**

## 6. Workflow giám sát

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
    G->>M: Publish telemetry
    M->>A: Chuyển telemetry
    A->>A: Kiểm tra schema, thứ tự, độ mới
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

## 7. Workflow điều khiển C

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

Lệnh có hạn dùng tối đa **1 giây**, gắn với phiên C đích. Gateway không tự gửi lại lệnh lỗi. Trạng thái `sent` cho biết lệnh đã được chuyển tới nguồn; với phần cứng, điều đó chưa xác nhận trục motor đã quay đúng. Nút dừng là lệnh phần mềm, không phải dừng khẩn cấp phần cứng.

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

Mô hình dùng **512 bước/lệnh, 4 ms/bước**. Khi chạy đủ lệnh, thời gian phát 512 bước lý tưởng khoảng **2,048 giây**; đây không phải thời gian chuyển động thực đo trên trục. Dashboard so sánh trạng thái, hướng, bước đã phát và bước còn lại.

Ví dụ: người vận hành chọn F; mô hình dự kiến bắt đầu tiến bước; nguồn C cũng thực hiện lệnh. Khi nhận snapshot, dashboard đặt hai bộ giá trị cạnh nhau. Nếu gửi S giữa chừng, mô hình và nguồn đều chuyển theo lệnh dừng; phản hồi mới cho phép quan sát kết quả.

**Giới hạn diễn giải:** không có encoder nên bộ đếm là số bước lệnh, không chứng minh vị trí/góc quay hoặc mất bước cơ khí. Chênh lệch có thể đến từ độ trễ Serial và lịch firmware. Dự án chưa triển khai mô hình vật lý động cơ hoặc dự báo hỏng hóc.

## 9. Mapping mô phỏng và phần cứng

| Tiêu chí | C mô phỏng | C phần cứng |
| --- | --- | --- |
| Nguồn | Bộ điều khiển Python | ESP32 qua USB Serial |
| Giao diện lệnh | F/R/S | F/R/S |
| Cấu trúc dữ liệu | Schema C chung, nhãn `sim` | Schema C chung, nhãn `serial` |
| Namespace MQTT | `motor-c-sim` | `motor-c` |
| Snapshot | `C_SIM`, `DHT_SIM` | `C`, `DHT` |
| AAS/lịch sử/CSV | Tách riêng, gắn nhãn giả lập | Tách riêng, gắn nhãn phần cứng |
| Ý nghĩa môi trường | Giá trị giả lập | Nhiệt độ/độ ẩm không khí từ DHT11 |

Việc đổi nguồn giữ nguyên workflow tổng thể. Dashboard chọn một chế độ C khi khởi động; lệnh chỉ đi đến nguồn đã chọn. Điều này cho phép trình diễn logic trước khi dùng board, đồng thời tránh trộn dữ liệu giả lập với dữ liệu thật.

## 10. Dashboard và dữ liệu lịch sử

### 10.1. Sản phẩm đang chạy — màn hình tổng quan

![Dashboard thực tế với A/B/C mô phỏng và 4 nguồn đã đối soát](images/product/dashboard-overview.png)

*Hình 7. Ảnh chụp trực tiếp `http://127.0.0.1:8090`, ngày 08/12/2026 khoảng 01:22 giờ Việt Nam. Đây là phần mềm đang chạy thật với nguồn A/B/C và môi trường **mô phỏng**, không phải số đo từ board.*

**Các điểm có thể chỉ trực tiếp khi thuyết trình:**

- Thanh kết nối báo **4/4 nguồn đã đối soát AAS**; các thẻ hiển thị nhãn `fresh`.
- A/B có nhiệt độ, tốc độ, dòng điện và trạng thái từ hai nguồn khác giao thức.
- C và môi trường có nhãn **mô phỏng**, tách rõ với phần cứng.
- Bảng Digital Twin hiển thị mô hình dự kiến cạnh phản hồi nguồn. Trong ảnh, C đang `idle`, bộ đếm bằng 0 và **chưa có lệnh MQTT trong phiên để đối chiếu**; ảnh này minh chứng giao diện/baseline, chưa minh chứng thực thi F/R/S.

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
| Dữ liệu sai cấu trúc | Kiểm tra schema, giá trị và nguồn/mode | Loại dữ liệu không phù hợp trước khi ghi |
| Mất nguồn hoặc kết nối | Freshness: A/B/C 3 giây; DHT 6 giây, phụ thuộc transport C | Giá trị cũ không được coi là mẫu mới |
| Adapter ghi BaSyx lỗi | Snapshot báo không khả dụng | Không tuyên bố cập nhật AAS thành công |
| Lệnh đến trễ | TTL và phiên đích | Từ chối lệnh hết hạn/sai phiên |
| MQTT giao lặp | ID lệnh và bộ nhớ chống lặp | Giảm xử lý lặp; không bảo đảm exactly-once vĩnh viễn |

Heartbeat không gia hạn tuổi của mẫu nguồn. `fresh` mô tả độ mới, không chứng minh độ chính xác cảm biến; `stale` không chứng minh motor đã dừng.

## 12. Bảo mật và năm tình huống demo

### 12.1. Cơ chế hiện có

- Broker có tài khoản và ACL theo vai trò gateway, adapter, dashboard.
- Dashboard cho phép người xem đọc; thao tác điều khiển/sửa ngưỡng yêu cầu operator.
- Mật khẩu operator lưu dạng hash scrypt; API thay đổi dữ liệu kiểm tra phiên và yêu cầu từ giao diện hợp lệ.
- Sequence, phiên nguồn, TTL và kiểm tra ID hỗ trợ chống bản tin/lệnh cũ hoặc lặp.
- Dịch vụ demo triển khai local; chưa có TLS xuyên suốt hoặc HMAC cho telemetry vận hành.

### 12.2. Năm tình huống theo mục 7 của báo cáo Word

| Tình huống | Minh họa mô hình lab | Đối chiếu project hiện tại |
| --- | --- | --- |
| Không xác thực | Chặn ghi thiếu token: 401 | Sai mật khẩu 401; điều khiển chưa đăng nhập 403 |
| Vượt quyền | Viewer ghi bị chặn: 403 | Viewer không sửa được ngưỡng |
| Sửa bản tin | HMAC phát hiện thay đổi: 400 | Chưa có HMAC; giá trị bị sửa nhưng còn hợp lệ có thể được nhận |
| Phát lại | Chặn sequence cũ: 409 | Bộ nhận loại mẫu cũ trước bước ghi AAS |
| Vượt giới hạn | Nhận 5/12 yêu cầu trong 10 giây, phần còn lại 429 | Chỉ có giới hạn lỗi đăng nhập: sau 5 lần sai, yêu cầu tiếp theo bị chặn với 400 |

Các mã của mô hình lab không phải kết quả đo từ BaSyx. Demo không chứng minh chống DDoS, mã hóa đường truyền hay an toàn toàn hệ thống. Chi tiết và kết quả mong đợi: [năm tình huống bảo mật](DEMO_BAO_MAT_5_TINH_HUONG.md).

### 12.3. Hình minh họa kết quả đã thực thi

![Kết quả năm tình huống bảo mật: lab và code project](images/product/security-cases.svg)

*Hình 10. Đồ họa tổng hợp từ kết quả demo offline đã chạy, không phải ảnh chụp tấn công vào broker hoặc BaSyx đang vận hành.*

**Cách trình bày hình:** đọc từng hàng từ tình huống → kết quả mô hình → kết quả code hiện tại. Hàng màu cam là khoảng trống đã được bài thử xác nhận: giá trị 95°C bị sửa thành 25°C vẫn nằm trong miền hợp lệ, nên kiểm tra schema/miền giá trị không thay thế HMAC.

| Bằng chứng | Chứng minh điều gì? | Không suy ra điều gì? |
| --- | --- | --- |
| Ảnh điều khiển ở vai trò người xem | Giao diện có bước đăng nhập trước thao tác | Chỉ nhìn nút bị khóa chưa chứng minh API được bảo vệ |
| Handler từ chối yêu cầu thiếu quyền | Kiểm tra quyền phía server trong bài thử offline | Không phải thử xâm nhập toàn hệ thống |
| Sequence cũ bị từ chối | Bộ nhận không cho mẫu cũ ghi đè mẫu mới trong bài thử | Không chứng minh chống phát lại bền vững qua mọi lần khởi động |
| HMAC lab phát hiện bản tin bị sửa | Cơ chế toàn vẹn hoạt động trong mô hình | Pipeline hiện hành chưa được bổ sung HMAC |
| Giới hạn đăng nhập hoạt động | Sau 5 lần sai, yêu cầu kế tiếp bị chặn trong cửa sổ thời gian | Chưa có giới hạn tải tổng hoặc kiểm chứng chống DDoS |

Nguồn và phạm vi ảnh/kết quả được ghi tại [hồ sơ hình minh họa](images/product/README.md). Ba ảnh giao diện là ảnh chụp sản phẩm thật đang chạy ở chế độ mô phỏng; hình bảo mật là đồ họa diễn giải kết quả thực thi. Chưa có ảnh board/đấu nối thực nghiệm trong bộ ảnh này.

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
| `AAS_Demo_Workspace/security_demo.py` | Demo bảo mật offline |
| `docs/` | Hướng dẫn và tài liệu thuyết trình |

## 14. Kiểm chứng và giới hạn

| Mức kiểm chứng | Nội dung | Giới hạn |
| --- | --- | --- |
| Kiểm thử offline | Logic MQTT, phân tách mode, mô hình C, quyền dashboard và demo bảo mật | Không chứng minh đường truyền/phần cứng thực |
| Tích hợp trên stack riêng | Broker/BaSyx thật, dữ liệu A/B/C, lệnh F/R/S, reconnect, xác thực/ACL | Nhánh Serial dùng đối tượng giả trong kiểm thử |
| Chạy với board | Cần quan sát thiết bị và telemetry khi trình diễn thực tế | Không có encoder để đo chuyển động trục |

Bộ kiểm tra chạy khi bổ sung demo bảo mật có **42 test đạt** ở nhóm workspace/MQTT/C/security. Đây là kết quả cho phạm vi kiểm tra đó, không phải chứng nhận bảo mật hay xác nhận phần cứng.

Các giới hạn chính: triển khai local; chưa TLS xuyên suốt; chưa HMAC telemetry; trạng thái chống lặp chủ yếu trong bộ nhớ; mô hình C lý tưởng; DHT11 đo môi trường; chưa có mô hình dự báo hỏng hóc.

## 15. Kịch bản thuyết trình đề xuất — 15 phút

| Thời gian | Nội dung | Điểm cần minh họa |
| --- | --- | --- |
| 0–2 phút | Bài toán và đối tượng | Hình 1, vai trò A/B/C |
| 2–5 phút | Kiến trúc, giao thức và AAS | Hình 2–4; lý do MQTT kết hợp HTTP |
| 5–8 phút | Dashboard và C mô phỏng | Nhãn nguồn, dữ liệu mới, F/R/S và phản hồi |
| 8–10 phút | Digital Twin và mapping phần cứng | Hình 5–6; so sánh dự kiến/phản hồi |
| 10–13 phút | Bảo mật | Chọn các case không xác thực, sửa bản tin, phát lại |
| 13–15 phút | Kiểm chứng, giới hạn và phản biện | Phân biệt bộ đếm lệnh với chuyển động đo được |

**Đoạn mở đầu gợi ý:** “Đề tài xây dựng hệ thống IIoT tích hợp ba nguồn khác giao thức. Dữ liệu được chuẩn hóa vào hồ sơ AAS, giám sát qua dashboard và điều khiển hai chiều với nguồn C. Mô hình bộ điều khiển trên máy tính cho phép đối chiếu trạng thái dự kiến với phản hồi nguồn.”

**Đoạn kết gợi ý:** “Kết quả là một nguyên mẫu tích hợp đa giao thức, đồng bộ hồ sơ số và điều khiển hai chiều. Phạm vi Digital Twin hiện tập trung vào bộ điều khiển C; để xác nhận chuyển động cơ khí và dự báo tình trạng thiết bị cần thêm khả năng đo và mô hình phù hợp.”

## 16. Câu hỏi phản biện và hướng phát triển

| Câu hỏi | Trả lời trọng tâm |
| --- | --- |
| Vì sao không dùng MQTT cho mọi kết nối? | MQTT trao đổi sự kiện; adapter dùng API HTTP để cập nhật tài nguyên AAS trên BaSyx |
| Vì sao có cả command-result và telemetry? | Một bên báo xử lý lệnh, một bên báo trạng thái nguồn sau đó |
| AAS có phải toàn bộ Digital Twin? | AAS biểu diễn hồ sơ; dự án bổ sung đồng bộ, điều khiển và mô hình tham chiếu |
| C mô phỏng có khớp phần cứng không? | Cùng schema/workflow/lệnh, nhưng độ trễ và chuyển động cơ khí không được bảo đảm giống nhau |
| `aas_verified` có chứng minh số đo đúng không? | Chỉ xác nhận đối soát đọc/ghi AAS, không xác nhận cảm biến hay motor |
| Vì sao demo HMAC chặn được mà project còn thiếu? | HMAC đã được minh họa trong lab; pipeline vận hành chưa tích hợp chữ ký bản tin |

Hướng phát triển theo thứ tự: bổ sung TLS và chính sách bảo vệ API; tích hợp kiểm tra toàn vẹn có quản lý khóa; lưu bền trạng thái chống phát lại; mở rộng quan sát độ trễ và lỗi. Nếu cần Digital Twin cơ khí chính xác hơn, phải có phép đo chuyển động và mô hình được hiệu chỉnh tương ứng.

## Tài liệu và mã nguồn đối chiếu

- [Workflow hiện hành](WORKFLOW_IOT_DIGITAL_TWIN.md).
- [Topic và schema MQTT](MQTT_TOPICS.md).
- [Kiến trúc MQTT và định danh AAS](../AAS_Demo_Workspace/docs/MQTT_ARCHITECTURE.md).
- [Mô hình C](../AAS_Demo_Workspace/c_motor_model.py), [adapter AAS](../AAS_Demo_Workspace/mqtt_aas_adapter.py), [ACL broker](../simulation/mqtt/acl).
- [Demo bảo mật](DEMO_BAO_MAT_5_TINH_HUONG.md).
- [Hướng dẫn vận hành riêng](HUONG_DAN_CHAY_MO_PHONG_AB.md) và [mật khẩu operator](HUONG_DAN_MAT_KHAU_VAN_HANH.md).

*Cách xem: mở Markdown Preview để xem bảng, ảnh PNG và hình SVG. Các sơ đồ Mermaid cần trình xem hỗ trợ Mermaid. Hình 7–9 là ảnh chụp dashboard đang chạy với nguồn mô phỏng; các hình khác minh họa kiến trúc/chức năng hoặc diễn giải kết quả, theo chú thích từng hình.*
