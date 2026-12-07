---
title: Ghi chú học code IIoT AAS — bản A/B
date: 2026-11-19
tags:
  - IIoT
  - AAS
  - BaSyx
  - on-tap
---

# Ghi chú học code IIoT AAS — bản A/B

Tổng hợp phiên học kết thúc ngày 19/11/2026, theo giờ Việt Nam. Căn cứ gồm cuộc trò chuyện, mã Dương đã đọc và bằng chứng chạy ngày 17–18/11/2026. Tài liệu này phục vụ học và ôn thuyết trình. Bản dành cho nhóm được giữ riêng tại [CHU_THICH_SLIDE_GUI_DUONG.md](../CHU_THICH_SLIDE_GUI_DUONG.md).

**Quy ước đọc tài liệu**

- **Đã kiểm chứng** có kết quả chạy hoặc ảnh/log cụ thể trong phạm vi nêu kèm.
- **Đọc mã / minh họa** là giải thích hành vi theo mã và ví dụ để học. Ví dụ không mặc nhiên là một phép thử đã thực hiện.
- **Chưa triển khai / chưa kiểm chứng** là phần cần bổ sung, không đưa vào thành tích đã đạt.

Người học đã tham gia hỏi–đáp về luồng dữ liệu và kiểm thử A/B. Một số câu được trả lời sau gợi ý hoặc lựa chọn A/B. Việc đó chưa chứng minh khả năng tự viết lại toàn bộ chương trình hoặc giải thích độc lập mọi chi tiết.

## 1. Bài này làm gì?

Mục tiêu của bản hiện tại là đưa dữ liệu vận hành từ hai nguồn dùng giao thức khác nhau về cùng một mô hình AAS trên BaSyx, kiểm tra việc ghi dữ liệu và hiển thị qua Web UI. IIoT là Industrial Internet of Things, tức Internet vạn vật trong công nghiệp. Bản demo thể hiện kết nối dữ liệu công nghiệp qua Modbus TCP, OPC UA và mô hình thông tin AAS.

Hai motor được mô phỏng bằng chương trình Python. Nhiệt độ, tốc độ và dòng điện thay đổi theo công thức sin. BaSyx và Web UI chạy thật trong container Docker, tức môi trường chạy ứng dụng được đóng gói. Phép đo từ phần cứng thật chưa được tích hợp vào bản A/B này.

```mermaid
flowchart LR
    A[Simulator A\nHolding registers Modbus] -->|Adapter chủ động đọc Modbus TCP| AD[Adapter Python\nĐọc và chuẩn hóa]
    B[Simulator B\nCác biến OPC UA] -->|Adapter chủ động đọc OPC UA| AD
    AD -->|HTTP PATCH cập nhật| BX[BaSyx\nAAS và Submodel]
    BX -->|HTTP GET trả giá trị đối soát| AD
    UI[AAS Web UI] -->|Yêu cầu đọc dữ liệu| BX
    BX -->|Mô hình và giá trị| UI
```

Luồng nhiệt độ A cụ thể là simulator lưu `678` vào thanh ghi, adapter đọc và chia 10 thành `67.8 °C`, PATCH giá trị vào BaSyx rồi GET đọc lại đối soát. UI lấy dữ liệu từ BaSyx để hiển thị.

**Đã kiểm chứng** luồng A/B với simulator, adapter nguyên bản, BaSyx thật và ảnh UI mẫu cuối. Chưa có nghiệm thu dài hạn hoặc kiểm chứng đầy đủ UI cập nhật liên tục.

## 2. Vai trò từng thành phần

| Thành phần / thuật ngữ | Vai trò trong bài |
|---|---|
| Simulator A | Chương trình mô phỏng nguồn motor A, lưu bốn số nguyên vào vùng holding registers của Modbus. |
| Modbus TCP | Giao thức đọc/ghi dữ liệu thiết bị qua mạng TCP. Adapter đọc theo địa chỉ thanh ghi và quy ước register map. |
| Holding register | Ô dữ liệu của Modbus. Ý nghĩa vật lý, hệ số nhân và đơn vị do hai phía thống nhất. |
| Simulator B | Chương trình tạo server OPC UA, đối tượng `MotorB` và bốn biến có tên. |
| OPC UA | Giao thức trao đổi dữ liệu công nghiệp có cấu trúc đối tượng/biến. B dùng các node, tức các nút dữ liệu có định danh và kiểu. |
| Adapter | Chương trình trung gian đọc hai nguồn, chuẩn hóa, xác định đích ghi và gọi API BaSyx. |
| AAS | Asset Administration Shell, vỏ quản trị tài sản. Trong bài, mỗi AAS có định danh, thông tin tài sản và tham chiếu tới Submodel. |
| Submodel | Mô hình con chứa một nhóm thông tin. `OperationalData` chứa bốn đại lượng vận hành. |
| Property | Phần tử chứa một giá trị cùng tên, kiểu dữ liệu và metadata, tức thông tin mô tả giá trị. |
| BaSyx | Nền tảng cung cấp API lưu và truy xuất mô hình AAS/Submodel. Adapter truy cập cổng `8082`. |
| API | Giao diện lập trình để các chương trình trao đổi yêu cầu/phản hồi. Bản này dùng HTTP với JSON, định dạng dữ liệu văn bản có cấu trúc. |
| Web UI | Giao diện AAS Viewer tại cổng `3000`, đọc mô hình và giá trị từ BaSyx. |
| Bootstrap | Bước tạo trước AAS, Submodel và Property để sync có đích cập nhật. |
| Sync | Tiến trình chạy liên tục, đọc nguồn và cập nhật giá trị. |

`OperatingState` mô tả trạng thái vận hành trong dữ liệu nguồn. Nó chưa phải chỉ báo kết nối hoặc chỉ báo dữ liệu còn mới. Cả hai simulator hiện luôn tạo trạng thái chạy là `1` hoặc `True`.

## 3. Bản đồ mã nguồn thực tế

Thư mục mã Dương dùng trong phiên học là `C:\Users\Admin\Documents\IoT\AAS_Digital_Twin_Windows_Bao_mat_Hoan_chinh\AAS_Windows_Bao_mat_2026\demo`.

| File | Hàm / phần quan trọng | Đầu vào → xử lý → đầu ra |
|---|---|---|
| `motor_a_modbus.py` | `main()`, hàm con `update_registers()` | Thời gian → tính số liệu sin, mã hóa thành số nguyên → bốn thanh ghi Modbus. `StartAsyncTcpServer()` phục vụ việc đọc. |
| `motor_b_opcua.py` | `main()` | Khởi tạo server, namespace và node → cập nhật số liệu mô phỏng → bốn biến OPC UA. |
| `aas_sync.py` | `read_motor_a()` | Kết nối A → đọc bốn thanh ghi từ địa chỉ 0, kiểm tra phản hồi → danh sách thô. |
| `aas_sync.py` | `read_motor_b()` | Kết nối B → tìm namespace, đối tượng và node → danh sách thô theo thứ tự nhiệt độ/tốc độ/trạng thái/dòng. |
| `aas_sync.py` | `normalize(raw, protocol)` | Danh sách thô → kiểm tra, đổi đơn vị và kiểu → dictionary bốn Property. Dictionary là cấu trúc ánh xạ tên tới giá trị. |
| `aas_sync.py` | `encoded_submodel_id(motor)` | A/B → ghép ID Submodel → Base64 URL-safe để dùng trong URL. |
| `aas_sync.py` | `update_and_verify(motor, sample)` | Motor và mẫu chuẩn hóa → PATCH rồi GET từng Property → danh sách mã HTTP, hoặc phát sinh lỗi. |
| `aas_sync.py` | `worker(motor)` | Lặp đọc → chuẩn hóa → ghi/đối soát → log `verified` hoặc `error`, rồi thử vòng tiếp. |
| `aas_sync.py` | `main()` | Kiểm tra cấu hình → chạy đồng thời `worker("A")` và `worker("B")`. |
| `aas_sync.py` | `log()` | Bản ghi sự kiện → thêm giờ UTC → in JSON ra terminal. |
| `aas_http.py` | `configuration()` | Biến môi trường → kiểm tra URL, chế độ local/protected, token và CA → cấu hình HTTP. |
| `aas_http.py` | `request()` | Phương thức, đường dẫn và dữ liệu → gửi HTTP tới BaSyx → phản hồi. |
| `aas_bootstrap.py` | `property_element()` | Tên, kiểu, giá trị ban đầu → mô tả Property gồm semanticId và description. |
| `aas_bootstrap.py` | `submit()` | Tài nguyên JSON → POST; khi gặp 409 thì GET và kiểm tra metadata → kết quả hoặc lỗi. |
| `aas_bootstrap.py` | `main()` | Tạo định danh A/B → dựng Submodel và AAS có liên kết → gửi tạo tài nguyên. |

`aas_bootstrap.py` và `aas_sync.py` cùng gọi `aas_http.py`. UI chạy trong container `aas-web-ui`, không có hàm UI Python trong các file trên.

### 3.1. Simulator A tạo thanh ghi

Đoạn trích từ `update_registers()`:

```python
raw_values = [round(temperature_c * 10), speed_rpm, running, round(current_a * 100)]
device.setValues(3, 0, raw_values)
await asyncio.sleep(1.0)
```

Đầu vào là số liệu mô phỏng ở đơn vị vật lý. Xử lý gồm nhân nhiệt độ với 10, dòng với 100 và làm tròn. Đầu ra là bốn thanh ghi từ địa chỉ 0. Số `3` trong lời gọi `setValues()` chọn vùng holding registers, còn `DEVICE_ID` được khai báo riêng là `1`. Server lắng nghe `127.0.0.1:15020`.

### 3.2. Simulator B tạo biến OPC UA

Đoạn trích từ `main()`:

```python
temp_node = await motor.add_variable(namespace_idx, "TemperatureK", 338.15)
speed_node = await motor.add_variable(namespace_idx, "SpeedRPM", 1450.0)
running_node = await motor.add_variable(namespace_idx, "Running", True)
current_node = await motor.add_variable(namespace_idx, "CurrentA", 3.1)
```

Server ở `opc.tcp://127.0.0.1:4840/motor-b/`. Namespace `urn:aas-demo:motors` là không gian tên để phân biệt các node. Các biến nằm dưới đối tượng `MotorB`. Vòng lặp gọi `write_value()` rồi chờ một giây. Nhiệt độ dùng Kelvin, dòng dùng ampere trực tiếp.

### 3.3. Adapter đọc nguồn

Trích `read_motor_a()`:

```python
result = client.read_holding_registers(address=0, count=4, device_id=1)
if result.isError() or len(result.registers) != 4:
    raise ValueError("Invalid Modbus response")
return list(result.registers)
```

Hàm kiểm tra kết nối, đọc đủ bốn thanh ghi, trả dữ liệu thô rồi đóng client trong `finally`. Dữ liệu A vẫn còn hệ số nhân ở bước này.

Trích `read_motor_b()`:

```python
nodes = [await motor.get_child([f"{idx}:{name}"]) for name in
         ("TemperatureK", "SpeedRPM", "Running", "CurrentA")]
return await client.read_values(nodes)
```

Trước đoạn này, hàm tìm chỉ số namespace theo URI, rồi tìm đối tượng `MotorB`. Đầu ra theo cùng thứ tự logic với A. Mỗi lần đọc tạo phiên OPC UA mới, kết thúc phiên qua `async with`.

### 3.4. Vòng lặp điều phối

Trích phần chính trong `worker()`:

```python
sample = normalize(raw, "modbus" if motor == "A" else "opcua")
codes = await asyncio.to_thread(update_and_verify, motor, sample)
```

`raw` được đọc trước đoạn này. Sau khi `update_and_verify()` hoàn tất, worker mới in `verified`. Khi lỗi xảy ra, `except Exception` in `error`; vòng `while True` tiếp tục sau thời gian chờ. `main()` dùng:

```python
await asyncio.gather(worker("A"), worker("B"))
```

Đây là cơ sở để một nguồn báo lỗi trong khi nguồn còn lại vẫn được xử lý. Chi tiết cơ chế bất đồng bộ `asyncio`, luồng nền `to_thread` và lập lịch chưa được học sâu trong phiên.

## 4. Chuẩn hóa và ánh xạ

### 4.1. Quy tắc chuyển đổi

| Đại lượng | A — vị trí / dạng thô | B — tên / dạng thô | Kết quả chuẩn hóa | Kiểu Python → kiểu AAS |
|---|---|---|---|---|
| Nhiệt độ | Thanh ghi 0, °C × 10 | `TemperatureK`, Kelvin | A chia 10; B trừ 273,15 → °C | `float` → `xs:double` |
| Tốc độ | Thanh ghi 1, rpm | `SpeedRPM`, rpm | Giữ đơn vị rpm | `float` → `xs:double` |
| Trạng thái | Thanh ghi 2, 0 hoặc 1 | `Running`, boolean | `False` / `True` | `bool` → `xs:boolean` |
| Dòng điện | Thanh ghi 3, A × 100 | `CurrentA`, ampere | A chia 100; B giữ nguyên → A | `float` → `xs:double` |

`xs:double` mô tả kiểu số thực, `xs:boolean` mô tả đúng/sai. Trong các GET đã thu, `value` được biểu diễn bằng chuỗi JSON như `"67.8"` hoặc `"true"`, còn `valueType` nêu kiểu ngữ nghĩa. Không suy ra kiểu Property chỉ từ việc JSON trả chuỗi.

Trích `normalize()`:

```python
t, rpm, state, current = raw
if protocol == "modbus":
    if state not in (0, 1):
        raise ValueError("Modbus operating state must be 0 or 1")
    t, current = t / 10.0, current / 100.0
else:
    if not isinstance(state, bool) or float(t) < 0:
        raise ValueError("Invalid OPC UA state or Kelvin temperature")
    t = float(t) - 273.15
```

Hàm còn từ chối số không hữu hạn như NaN/vô cực. Ba đại lượng số được đổi sang `float` và làm tròn hai chữ số thập phân. Trạng thái được đổi bằng `bool(state)`. Nhánh `else` hiện phục vụ OPC UA do worker chỉ truyền `modbus` hoặc `opcua`; không nên hiểu hàm đã kiểm tra mọi tên giao thức tùy ý.

### 4.2. Các ví dụ đã học — minh họa

| Dữ liệu | Diễn giải |
|---|---|
| A `[678, 1449, 1, 328]` | 67,8 °C; **1449 rpm**; chạy; 3,28 A. |
| A `[652, 1480, 1, 305]` | 65,2 °C; 1480 rpm; chạy; 3,05 A. |
| B `[340.95, 1480.5, True, 3.28]` | 67,8 °C; 1480,5 rpm; chạy; 3,28 A. |
| A `[678, 1449, 2, 328]` | Bị từ chối vì trạng thái `2` ngoài quy ước. Vòng đó không có mẫu chuẩn hóa để ghi. |
| A `[678, 1449, 0, 328]` | Qua kiểm tra trạng thái, cho `OperatingState=False`. Đây là ví dụ, vì simulator hiện luôn đặt trạng thái chạy. |
| A bị đảo thành `[1449, 678, 1, 328]` | Mã hiện tại hiểu sai thành 144,9 °C và 678 rpm. Kiểm tra đủ bốn thanh ghi không phát hiện đảo ý nghĩa. |

Register map là bảng quy ước địa chỉ, ý nghĩa và hệ số mã hóa. Mã hiện tại chưa kiểm tra một khoảng nhiệt độ vật lý đủ để bắt ví dụ đảo thứ tự trên.

### 4.3. Xác định đúng đích

| Motor | ID AAS | ID Submodel |
|---|---|---|
| A | `urn:university:aas-demo:shell:motor-a` | `urn:university:aas-demo:submodel:motor-a:operational` |
| B | `urn:university:aas-demo:shell:motor-b` | `urn:university:aas-demo:submodel:motor-b:operational` |

Cả hai Submodel có `idShort=OperationalData`. Adapter dùng **ID riêng của Submodel** để định tuyến, rồi dùng tên Property như `MotorTemperature` để chọn phần tử. AAS dùng trường `submodels` tham chiếu tới đúng ID Submodel. `globalAssetId` xác định tài sản, khác với ID của vỏ AAS.

```python
identifier = f"{BASE_URN}:submodel:motor-{motor.lower()}:operational"
return base64.urlsafe_b64encode(identifier.encode()).decode().rstrip("=")
```

Base64 URL-safe chuyển ID sang dạng dùng được trong URL. Đây là biểu diễn dữ liệu, không phải mã hóa bảo mật. `semanticId` là định danh ý nghĩa Property; các URN hiện có do demo định nghĩa, chưa chứng minh đã ánh xạ sang một từ điển ngữ nghĩa công nghiệp được chuẩn hóa bên ngoài.

## 5. Ghi và đọc lại đối soát

`configuration()` trong `aas_http.py` lấy `AAS_BASE_URL=http://127.0.0.1:8082` và chế độ `local`. `request()` ghép địa chỉ nền với đường dẫn API để gửi HTTP. Chế độ local giới hạn host loopback, tức địa chỉ chính máy đang chạy. Phần cấu hình `protected` yêu cầu HTTPS và token, nhưng chưa được kiểm thử đầu cuối trong các lượt này.

Trong `update_and_verify()`:

```python
path = f"/submodels/{encoded_submodel_id(motor)}/submodel-elements/{name}"
response = request("PATCH", path + "/$value", json=value, timeout=3)
response.raise_for_status()
codes.append(response.status_code)
response = request("GET", path, timeout=3)
response.raise_for_status()
observed = response.json()["value"]
```

PATCH cập nhật giá trị. GET đọc Property vừa ghi. HTTP 204 trong bằng chứng là ghi thành công không có nội dung phản hồi; GET 200 trả tài nguyên thành công. Các lỗi HTTP được kiểm tra bằng `raise_for_status()`.

Điều kiện khớp trong mã:

```python
if isinstance(value, bool):
    matches = str(observed).lower() == str(value).lower()
else:
    matches = math.isclose(float(observed), value, rel_tol=0, abs_tol=0.005)
if not matches:
    raise ValueError(f"Readback mismatch: {motor}/{name}")
```

Boolean so dưới dạng chuỗi chữ thường. Số dùng sai số tuyệt đối tối đa `0.005` theo đơn vị của Property, không dùng sai số tương đối. Ví dụ gửi `67.8`, đọc lại `60.0` sẽ báo `Readback mismatch`.

Một chu kỳ thành công của một motor có bốn PATCH và bốn GET. `verified` chỉ được in sau khi hoàn thành toàn bộ. Nếu lỗi ở giữa vòng, các Property đã ghi trước đó có thể đã thay đổi. Mã không có rollback đưa cả bốn về trạng thái cũ.

### 5.1. Vì sao đối soát khớp chưa đủ chứng minh đúng với nguồn?

`verified` chứng minh giá trị đọc lại khớp mẫu **adapter đã gửi** trong các điều kiện so sánh trên. Để kiểm tra đúng nghĩa, còn cần đối chiếu dữ liệu thô, register map, đơn vị, kiểu dữ liệu và đúng định danh nguồn/đích.

**Minh họa sai chuẩn hóa:** nguồn thực tế 67,8 °C và 1449 rpm, nhưng adapter hiểu nhầm thành 144,9 °C và 678 rpm. BaSyx lưu đúng hai số sai đó, GET trả lại khớp thì vẫn có thể `verified`.

**Phân tích bổ sung — ghi nhầm Submodel:** giả sử lỗi định tuyến khiến mẫu của A được PATCH vào Submodel B. Nếu GET cũng dùng chính đường dẫn B vừa ghi, và metadata/Property tương thích, giá trị đọc lại vẫn khớp. Đối soát giá trị không tự biết dữ liệu phải thuộc A. Muốn phát hiện cần kiểm tra riêng quan hệ nguồn A → ID Submodel A và danh sách đường dẫn cho phép. Bộ bọc kiểm thử đã giới hạn đường API theo motor và kiểm tra kiểu/giá trị. Chưa thực hiện phép thử cố tình ghi nhầm Submodel, và nội dung này chưa được kiểm tra lại qua hỏi–đáp với người học.

### 5.2. Chu kỳ mục tiêu và thời gian thực tế

Môi trường đặt `POLL_PERIOD_S=1.0`. Worker chờ `max(0.05, PERIOD-elapsed)` sau mỗi vòng. Nếu đọc/ghi đã mất hơn một giây, chu kỳ thực tế dài hơn một giây. Log đã có thời gian ghi/đối soát khoảng 3,5–3,8 giây ở nhiều chu kỳ. Không dùng cấu hình 1 giây để khẳng định hệ thống đạt 1 Hz hoặc đạt chuẩn thời gian thực. Chưa có benchmark hiệu năng dài hạn.

## 6. Các tình huống và mức độ xác minh

| Tình huống | Hành vi / giải thích | Trạng thái |
|---|---|---|
| A bị dừng, B và sync chạy | Đọc A báo lỗi; B vẫn hoàn thành các chu kỳ. Giá trị A ổn định sau lỗi đọc đầu tiên. | **Đã thử** trong các lượt recovery. |
| B bị dừng, A và sync chạy | Tương tự theo chiều ngược lại. | **Đã thử**. |
| Khởi động lại nguồn | Worker tiếp tục thử, đọc được nguồn và có lại chu kỳ thành công; sync duy trì hoạt động. | **Đã thử**, có PID và kiểm tra tiến trình còn sống. PID là mã định danh tiến trình. |
| Dữ liệu cũ còn `true` | Mẫu cuối ghi `true` vẫn được giữ khi không có ghi mới. Nó chưa xác nhận nguồn đang kết nối. | **Đã kiểm tra bằng API** trong recovery; chưa có xác minh UI recovery riêng. |
| Bốn Property ghi lần lượt | Có thể nhìn thấy tổ hợp một số giá trị mới và một số cũ. Snapshot ngay sau dừng A đã có hiện tượng này. | **Có mã và snapshot làm căn cứ**; chưa đo độ lệch đồng bộ hay thử giao dịch nguyên tử riêng. |
| Một mẫu đang xử lý khi dừng nguồn | Dữ liệu đã đọc trước đó có thể tiếp tục ghi sau lúc tiến trình nguồn dừng. | **Đã quan sát** trong recovery; không kết luận “dừng là ngừng mọi PATCH tức thì”. |
| Tắt riêng adapter, để nguồn và BaSyx chạy | Theo mã, dừng polling và ghi mới; BaSyx còn giá trị đã lưu. | **Phân tích**, chưa có phép thử cô lập tình huống này. Task 08 dừng cả demo không thay thế phép thử đó. |
| Tắt BaSyx khi sync còn chạy | Theo mã, PATCH/GET lỗi sẽ bị worker bắt và log `error`; vòng sau tiếp tục thử. UI có thể báo lỗi hoặc còn nội dung đã hiển thị. | **Phân tích**, chưa thử phục hồi BaSyx giữa lúc sync đang chạy. Lần task 01 lỗi trước khi start container chỉ chứng minh API chưa sẵn sàng. |
| Ghi nhầm Submodel nhưng đọc lại cùng đích | Có thể đối soát khớp giá trị dù sai tài sản. | **Minh họa từ mã**, chưa tiêm lỗi thử nghiệm. |
| Đảo thứ tự thanh ghi hoặc trạng thái `2` | Ví dụ kiểm tra ý nghĩa dữ liệu và điều kiện từ chối. | **Bài tập từ mã**, chưa chạy nguồn cố tình trả dữ liệu lỗi. |

## 7. Kết quả và bằng chứng — từng lượt riêng

Các đường dẫn dưới đây tính từ thư mục `docs` của workspace. Không cộng chu kỳ của các lượt để mô tả một phép thử duy nhất.

| Lượt | Kịch bản và kết quả | Bằng chứng |
|---|---|---|
| Runtime 17/11 | Ghi nhận Docker, container, image ID/digest thực tế và mount. Docker Engine 29.9.2; BaSyx Environment/Configuration 1.1.2; UI v2-261013. | [Runtime JSON](../../basyx-runtime-2026-11-17.json). |
| Bootstrap 17/11 | Bốn ID đích chưa có trước chạy, bốn POST 201; GET xác nhận 2 AAS, 2 Submodel và 8 Property cùng metadata/liên kết. UI HTTP 200, chưa kiểm tra hình ảnh ở riêng bước bootstrap. | [Kết quả](../../evidence/bootstrap-duong-2026-11-17/verification.json), [preflight](../../evidence/bootstrap-duong-2026-11-17/preflight.json), [HTTP](../../evidence/bootstrap-duong-2026-11-17/bootstrap-http.json). |
| Sync giới hạn 60s, 17/11 | A 17, B 17 chu kỳ PATCH/GET hoàn tất, 0 chu kỳ lỗi; 136 PATCH 204 + 136 GET 200. Mỗi motor có 16 dòng `verified` của adapter. | [Kết quả](../../evidence/sync-duong-2026-11-17/verification.json), [chu kỳ](../../evidence/sync-duong-2026-11-17/cycles.jsonl), [HTTP](../../evidence/sync-duong-2026-11-17/http.jsonl), [đối soát độc lập](../../evidence/sync-duong-2026-11-17/independent-validation.json). |
| UI mẫu cuối, 17/11 | Ảnh hai motor khớp mẫu cuối chu kỳ 17 và GET lúc kiểm tra. A: 69,6 °C, 1442 rpm, 3,35 A, true. B: 69,41 °C, 1509,99 rpm, 3,28 A, true. | [UI verification](../../evidence/sync-duong-2026-11-17/ui-verification.json), [ảnh A](../../evidence/sync-duong-2026-11-17/ui-motor-a.png), [ảnh B](../../evidence/sync-duong-2026-11-17/ui-motor-b.png). |
| Recovery 17/11 | A 18, B 17 chu kỳ đạt; 140 PATCH + 140 GET; 15 lỗi nguồn dự kiến, 0 lỗi ngoài dự kiến và 0 lỗi HTTP; nguồn còn lại và nguồn phục hồi đạt tiêu chí ≥3 chu kỳ. | [Kết quả](../../evidence/recovery-duong-2026-11-17/verification.json), [outages](../../evidence/recovery-duong-2026-11-17/outages.json), [đối soát độc lập](../../evidence/recovery-duong-2026-11-17/independent-validation.json). |
| Demo thủ công qua VS Code, 18/11 | Task 02 start BaSyx, task 01 sau đó đọc được mô hình. Người dùng chạy A/B/sync và có log `verified` cả hai motor. Ảnh UI A hiện 67,8 °C, 1449 rpm, 3,28 A; B hiện 60,12 °C, 1418,66 rpm, 3,08 A; đều true. Người dùng báo đã dừng demo. | Ảnh terminal/UI trong cuộc trò chuyện. Chưa có bộ đếm chu kỳ và đối soát snapshot đồng thời cho riêng lượt thủ công, nên không gán số liệu của lượt 17/11 vào đây. |
| Recovery 18/11 lúc 15:36 — `153625-8a656c` | A 18, B 17 chu kỳ; 35 chu kỳ đối soát độc lập; 140 PATCH + 140 GET; 16 lỗi nguồn dự kiến, 0 lỗi ngoài dự kiến và 0 lỗi HTTP. Kết quả PASS, cleanup thành công. Đây là lượt riêng được tìm thấy khi tổng hợp. | [Kết quả](../runs/recovery-20261118-153625-8a656c/verification.json), [đối soát độc lập](../runs/recovery-20261118-153625-8a656c/independent-validation.json). |
| Recovery 18/11 lúc 15:39 — `153928-499f87` | Lượt người dùng gửi log và dùng trong phần học. A 18, B 18 chu kỳ; 36 chu kỳ đối soát độc lập; 144 PATCH 204 + 144 GET 200; 15 lỗi dự kiến, 0 lỗi ngoài dự kiến và 0 lỗi HTTP. Nguồn phục hồi đạt ≥3 chu kỳ, sync giữ nguyên tiến trình. | [Kết quả](../runs/recovery-20261118-153928-499f87/verification.json), [đối soát độc lập](../runs/recovery-20261118-153928-499f87/independent-validation.json), [log adapter](../runs/recovery-20261118-153928-499f87/adapter.jsonl), [HTTP](../runs/recovery-20261118-153928-499f87/http.jsonl). |

Ở lượt sync 60s, một chu kỳ cuối mỗi motor hoàn tất công việc HTTP trong luồng nền khi vòng lặp đang bị hủy theo thời hạn, nên không in dòng `verified` thứ 17. Bằng chứng chu kỳ/HTTP và phân tích độc lập xác nhận số chu kỳ hoàn tất. Không đánh đồng số dòng log và số chu kỳ PATCH/GET.

Các báo cáo recovery xác nhận dữ liệu cũ tiền tố `urn:iiot-demo:...`, mã nguồn và container/image/mount được giữ nguyên theo kiểm tra trước/sau. Các tiến trình do lượt thử tạo đã dừng, cổng simulator đóng. UI ghi rõ chưa kiểm tra trong recovery.

Ảnh 18/11 đã đọc trong cuộc trò chuyện có tên `codex-clipboard-5b60607e-f501-4393-8d53-f57ddfb52179.png` (terminal sync), `codex-clipboard-b0f56bca-67a6-4643-9c21-3f0932953948.png` (A), `codex-clipboard-f6bd0fb8-6248-439a-8e70-d23c6048747f.png` (B). Chúng được gửi từ thư mục Temp, chưa được lưu thành bộ ảnh bằng chứng bền vững trong workspace. Các ảnh được nhúng bên dưới là **lượt 17/11**, có file hiện hữu trong bằng chứng.

![UI motor A — mẫu cuối ngày 17/11](../../evidence/sync-duong-2026-11-17/ui-motor-a.png)

![UI motor B — mẫu cuối ngày 17/11](../../evidence/sync-duong-2026-11-17/ui-motor-b.png)

### 7.1. Những mốc dùng để giải thích recovery 15:39 ngày 18/11

Giờ dưới đây là giờ Việt Nam, UTC+7. Log gốc lưu UTC, được giữ nguyên.

| Mốc | Ý nghĩa |
|---|---|
| 15:39:47,703 | Bộ kiểm thử xác nhận tiến trình simulator A đã dừng. |
| 15:39:52,534 | Adapter ghi lỗi đọc A `ConnectionError: Motor A unavailable`. |
| 15:39:53,990 và 15:39:57,199 | B vẫn ghi các dòng `verified` trong khoảng A dừng. |
| 15:40:05,640 | Bộ kiểm thử đọc giao thức thành công, xác nhận A sẵn sàng trở lại. |
| 15:40:09,340 | Chu kỳ A đầu tiên sau khởi động lại hoàn tất đối soát. |
| PID sync 23820 | Tiến trình được duy trì trong phép thử và cleanup ở cuối. |

Tham chiếu [outages.json](../runs/recovery-20261118-153928-499f87/outages.json) và [timeline.jsonl](../runs/recovery-20261118-153928-499f87/timeline.jsonl). Mốc sẵn sàng là lúc bộ kiểm thử xác nhận được nguồn, không xác định chính xác thời điểm server bắt đầu phục vụ. Không lấy bảng này làm benchmark kết nối lại thuần túy.

### 7.2. Chênh lệch thời gian ở recovery 17/11

Khoảng thời gian chính trong báo cáo dùng đồng hồ monotonic, loại đồng hồ đo khoảng thời gian. Timestamp UTC dùng để xác định sự kiện.

| Motor | Hiệu monotonic | Hiệu UTC gốc | Trừ các mốc UTC đã làm tròn ở bảng cũ |
|---|---|---|---|
| A | 3,625 s | 3,632199 s | 3,633 s |
| B | 3,344 s | 3,338503 s | 3,338 s |

Hai đồng hồ được lấy riêng, cộng thêm cách làm tròn từng mốc khiến số khác nhau. Chưa có bằng chứng xác định nguyên nhân hệ điều hành cụ thể của sai lệch vài mili giây. Không chỉnh timestamp gốc. Chi tiết trong [bản đối chiếu thời gian](../../Ban_giao_Duong_Kiem_thu_tich_hop_2026-11-17/03_Bang_chung/timing-reconciliation.json).

## 8. Những chỗ từng hiểu sai hoặc cần gợi ý

| Câu trả lời / cách hiểu ban đầu | Cách hiểu đúng | Ví dụ để nhớ |
|---|---|---|
| Đọc `[678,1449,1,328]` thành tốc độ 449 rpm | Thanh ghi tốc độ giữ nguyên 1449 rpm. | Chỉ nhiệt độ chia 10 và dòng chia 100. |
| PATCH/GET khớp là đủ chứng minh đúng với nguồn | Chứng minh đúng giá trị adapter gửi. Cần kiểm tra thêm cách diễn giải nguồn và ánh xạ. | Gửi nhầm 144,9 °C rồi đọc lại cùng số đó vẫn có thể `verified`. |
| `verified` nghĩa là “có thể lưu dữ liệu” | Cụ thể hơn, bốn Property đã ghi và đọc lại khớp trong chu kỳ đó. | Gồm 4 PATCH và 4 GET thành công. |
| Chưa biết trạng thái `2` được xử lý ra sao | A chỉ chấp nhận 0/1 theo điều kiện mã, giá trị 2 gây lỗi chuẩn hóa. | `0` hợp lệ và thành `False`. |
| Có lỗi kết nối thì xác nhận A đã dừng | Chỉ xác nhận adapter không đọc được A. Trong phép thử, biết A dừng nhờ sự kiện chủ động dừng tiến trình. | Mạng lỗi hoặc server lỗi cũng có thể làm đọc thất bại. |
| BaSyx đang cố gắng đọc tất cả nguồn | Adapter thực hiện đọc Modbus/OPC UA rồi gửi lên BaSyx. | B `verified` trong lúc A lỗi chứng minh vòng xử lý B tiếp tục. |
| Có lại A `verified` là tự phục hồi | Cần thêm sync vẫn chạy xuyên suốt, không khởi động lại. | PID 23820 và kiểm tra tiến trình còn sống trong lượt 15:39. |
| Chưa biết ý nghĩa `true` lúc mất nguồn | Là trạng thái ở lần cập nhật thành công gần nhất, thiếu cảnh báo dữ liệu cũ. | A tắt nhưng `true` cũ còn hiển thị. |
| “A gửi data cho adapter” | Trong mã này, A cập nhật vùng nhớ; adapter chủ động đọc. | `read_holding_registers()` do adapter gọi. |
| Chưa rõ UI lấy từ đâu | UI lấy mô hình và giá trị từ BaSyx. | UI vẫn có thể hiển thị giá trị cuối sau khi sync dừng. |
| Đóng góp “test vận hành và bảo mật” | Đã kiểm thử tích hợp, mất kết nối và phục hồi. Bảo mật đầu cuối chưa kiểm thử. | Chế độ đã chạy là `local`. |
| “Log/lịch sử” là tính năng hệ thống | Đã thu hồ sơ kiểm thử. Chưa xây chức năng lịch sử vận hành cho người dùng. | File `http.jsonl` phục vụ đối soát, chưa phải dashboard lịch sử. |

Người học đã sửa được nhiều câu trả lời qua các vòng hỏi lại. Những nội dung mới trong tài liệu như ghi nhầm Submodel, tắt riêng adapter/BaSyx và chi tiết đồng thời vẫn cần tự giải thích hoặc kiểm thử thêm.

## 9. Ôn thuyết trình

### 9.1. Lời giải thích khoảng một phút

> Bài của nhóm mô phỏng hai nguồn dữ liệu motor dùng giao thức khác nhau. Motor A cung cấp bốn thanh ghi Modbus TCP, còn motor B cung cấp các biến OPC UA. Adapter Python chủ động đọc hai nguồn, chuẩn hóa nhiệt độ, tốc độ, trạng thái và dòng điện về cùng cấu trúc, rồi ghi vào Submodel tương ứng trên BaSyx. Sau mỗi lần ghi, adapter đọc lại để đối soát; Web UI lấy dữ liệu từ BaSyx để hiển thị. Em phụ trách tổ chức workspace chạy demo và kiểm thử tích hợp, kiểm tra dữ liệu thô, dữ liệu chuẩn hóa và kết quả lưu. Em còn dừng rồi khởi động lại từng simulator để kiểm tra nguồn còn lại tiếp tục cập nhật và adapter tự phục hồi. Hiện nguồn vẫn là simulator; hệ thống giữ giá trị cuối khi mất kết nối và chưa có cảnh báo dữ liệu cũ.

Thời lượng phụ thuộc tốc độ nói. Đây là lời ôn tập, chưa có kiểm tra người học tự trình bày trọn đoạn.

### 9.2. Các câu hỏi có thể gặp

| Câu hỏi | Câu trả lời ngắn |
|---|---|
| Bài giải quyết việc gì? | Đưa hai nguồn khác giao thức về cùng mô hình dữ liệu AAS và kiểm chứng luồng cập nhật trên BaSyx. |
| Ai đọc dữ liệu nguồn? | Adapter đọc Modbus của A và OPC UA của B. |
| Vì sao A nhân 10 và 100? | Để biểu diễn phần thập phân bằng số nguyên trong thanh ghi theo register map của demo. |
| B đổi nhiệt độ thế nào? | Lấy Kelvin trừ 273,15 để ra °C. |
| Cùng tên OperationalData thì phân biệt thế nào? | Dùng ID Submodel riêng có phần motor-a hoặc motor-b. |
| AAS khác Submodel thế nào? | AAS mang định danh, thông tin tài sản và các tham chiếu; Submodel nhóm thông tin như dữ liệu vận hành. |
| Property là gì? | Phần tử giá trị có tên, kiểu, mô tả và định danh ngữ nghĩa. |
| `verified` chứng minh gì? | Ghi bốn Property và đọc lại khớp với mẫu adapter gửi trong chu kỳ đó. |
| Vì sao vẫn có thể sai motor dù đối soát khớp? | PATCH và GET có thể cùng trỏ nhầm một Submodel. Phải kiểm tra định tuyến riêng. |
| A dừng có làm B dừng không? | Trong các phép thử đã chạy, B vẫn có các chu kỳ ghi/đối soát thành công. |
| Em tạo mất kết nối bằng cách nào? | Chủ động dừng riêng tiến trình simulator, giữ nguồn còn lại và sync chạy. |
| Lỗi kết nối có đồng nghĩa motor vật lý tắt không? | Chỉ cho biết không đọc được nguồn. Bài hiện dùng simulator và có log thao tác dừng. |
| Tự phục hồi được chứng minh ra sao? | Nguồn khởi động lại có ≥3 chu kỳ thành công và sync vẫn chạy xuyên suốt. |
| UI còn true nghĩa là gì? | Có thể là trạng thái cuối đã lưu, vì chưa có cờ dữ liệu cũ. |
| Tại sao bốn giá trị có thể lệch thời điểm? | Mã PATCH và GET lần lượt từng Property, chưa có cập nhật nguyên tử toàn bộ mẫu. |
| Đã bảo mật chưa? | Có cấu hình client local/protected trong mã, chưa kiểm thử bảo mật đầu cuối và phân quyền server. |
| Đã có phần cứng thật chưa? | A/B hiện là simulator. ESP32-C3 mới có bối cảnh thử Serial thành công, chưa nằm trong luồng này. |
| Đóng góp của em là gì? | Workspace chạy demo, kiểm thử tích hợp, đối soát, thử mất nguồn/phục hồi và hồ sơ bằng chứng. Mã chức năng gốc do Dương cung cấp. |

## 10. Điểm dừng hiện tại và bước tiếp theo

### Đã hoàn thành trong phạm vi hiện tại

- Tổ chức workspace VS Code tham chiếu mã Dương, cấu hình BaSyx và bằng chứng.
- Thực hành start BaSyx, chạy hai simulator, sync và xem UI A/B.
- Sửa bộ điều phối workspace để chuyển stdout/stderr của tiến trình con về terminal, sau khi phát hiện thiếu log. stdout/stderr là luồng thông báo thường và thông báo lỗi. Mã adapter gốc giữ nguyên.
- Hoàn thành các lượt bootstrap, sync, UI mẫu cuối và recovery theo bảng bằng chứng.
- Học qua hỏi–đáp về đọc nguồn, chuẩn hóa, định danh, ghi/đối soát, dữ liệu cũ, xử lý độc lập và tự phục hồi.
- Chọn bằng chứng và viết chú thích riêng để người học gửi Dương. Tài liệu chưa được gửi thay người học.

### Cần học hoặc kiểm chứng thêm

| Nội dung | Điểm còn thiếu |
|---|---|
| Ghi nhầm Submodel | Mới bổ sung phân tích; chưa kiểm tra người học tự giải thích và chưa chạy tiêm lỗi. |
| Tắt adapter / BaSyx độc lập | Chưa có phép thử cô lập có trước/sau và phục hồi. |
| HTTP client protected | Chưa học sâu TLS, chứng chỉ CA, token, xác thực/phân quyền phía server và hết hạn token. |
| Đồng thời và dừng tiến trình | Chưa học sâu asyncio, thread, hủy tác vụ, Windows Job và khóa chống chạy trùng. |
| AAS và metadata | Đã học vai trò cơ bản; chưa học đầy đủ đặc tả AAS, semantic dictionary hoặc kiểm chứng tuân thủ tiêu chuẩn. |
| UI cập nhật liên tục | Có quan sát và ảnh mẫu, chưa có kiểm tra liên tục có mốc thời gian đồng bộ. |
| Chất lượng dữ liệu | Thiếu timestamp lấy mẫu, cờ stale/quality, kiểm tra miền giá trị đầy đủ. Timestamp trong log chưa phải timestamp Property trên BaSyx. |
| Hiệu năng | Chưa kiểm tra tải lớn, nhiều motor, thời gian dài hoặc độ trễ đủ để đưa ra cam kết. |

### Các hướng phát triển chưa triển khai

- **Motor C và phần cứng:** trước khi tích hợp, xác định nguồn dữ liệu, giao thức, đơn vị, kiểu và ID riêng. ESP32-C3 SuperMini đã có thông tin thử Serial COM3 thành công trước đây, nhưng chưa xác minh tương thích với adapter hiện tại. Gói AAS/BaSyx + MQTT từng bàn giao chưa được đưa vào lượt học này. Một mục MotorC cũ trên UI thuộc `urn:iiot-demo:...` không chứng minh đã tích hợp Motor C mới của bản Dương.
- **Dashboard:** thiết kế màn hình giám sát hoặc biểu đồ lịch sử sau khi chốt nhu cầu dữ liệu, nơi lưu lịch sử và cách đánh dấu dữ liệu cũ. Chưa xây dashboard riêng.
- **Tương tác/điều khiển:** làm rõ ai được gửi lệnh, lệnh đi đâu, xác nhận trạng thái thực tế thế nào và điều kiện an toàn. Luồng hiện tại tập trung giám sát, chưa có điều khiển motor vật lý.
- **Bảo mật:** xây phép thử HTTPS, token hợp lệ/không hợp lệ, quyền đọc/ghi, quản lý bí mật và cấu hình server; xem xét cả các đoạn nguồn–adapter. Có mã client chưa đủ để gọi là bảo mật đầu cuối đã đạt.

Trình tự ôn tiếp được đề xuất là tự diễn giải lại luồng A/B bằng một mẫu số, giải thích giới hạn `verified` và định tuyến, rồi chọn một phạm vi mở rộng cụ thể cùng tiêu chí kiểm thử. Các mục trên là kế hoạch, chưa phải kết quả triển khai.

### Thao tác workspace để ôn lại

Thứ tự tác vụ thông thường là 01 kiểm tra môi trường, 02 start container hiện có, 03 A, 04 B, 05 sync, 06 Viewer và 08 dừng tiến trình demo. Task 07 recovery được chạy riêng sau khi đã dừng demo thủ công; nó tạo thư mục bằng chứng mới và tự cleanup ở cuối. BaSyx được giữ chạy. Hướng dẫn đầy đủ ở [HUONG_DAN_DEMO.md](../HUONG_DAN_DEMO.md).

Python đã dùng là `C:\Users\Admin\IIoT_AAS_Demo\.venv312\Scripts\python.exe`, phiên bản 3.12.10. Thư viện trực tiếp gồm pymodbus 3.11.0, asyncua 1.1.8 và requests 2.32.3. Đường dẫn cụ thể nằm trong [project.json](../project.json). Python mặc định của máy từng là 3.14, nên cần dùng đúng interpreter trong task.

`KIEM_TRA_WORKSPACE.md` ghi trạng thái lúc mới tạo workspace, trước khi Docker sẵn sàng và trước lượt thực hành thành công. Khi đọc hồ sơ cần dùng mốc thời gian phù hợp, không lấy trạng thái cũ để phủ nhận kết quả chạy sau đó.

## Ngữ cảnh để tiếp tục ở phiên chat mới

Tôi đang làm bài cuối kỳ IIoT nhóm, mã chức năng A/B do Dương cung cấp. Workspace ở `C:\Users\Admin\Documents\ChatGPT\IoT\AAS_Demo_Workspace`, cấu hình đường dẫn trong `project.json`. Ghi chú học này được lập ngày 19/11/2026. Tôi đã học luồng simulator A Modbus TCP và simulator B OPC UA → adapter Python chuẩn hóa → HTTP PATCH/GET trên BaSyx thật → AAS Web UI. Tôi đã thực hành chạy demo qua task và kiểm thử recovery; lượt dùng trong học là `runs/recovery-20261118-153928-499f87`, đạt A/B mỗi motor 18 chu kỳ, 144 PATCH và 144 GET, 15 lỗi nguồn dự kiến, không có lỗi ngoài dự kiến. Các lượt khác có số liệu riêng trong mục 7.

Tôi đã được hỏi lại về hệ số đổi đơn vị, ID Submodel, giới hạn verified, lỗi kết nối, dữ liệu cũ và tự phục hồi. Có câu tôi trả lời được sau gợi ý; hãy tiếp tục dạy từng phần, hỏi một câu rồi chờ tôi trả lời. Chưa mặc định tôi hiểu sâu asyncio, bảo mật, toàn bộ đặc tả AAS hoặc cách tự sửa chương trình. Ghi nhầm Submodel và tắt riêng adapter/BaSyx mới được phân tích, chưa có phép thử riêng và chưa kiểm tra lại mức hiểu của tôi.

Đóng góp của tôi gồm tổ chức workspace, kiểm thử tích hợp và thu bằng chứng. Bản chú thích gửi nhóm nằm riêng ở `CHU_THICH_SLIDE_GUI_DUONG.md`. Khi làm tiếp, phân biệt mã Dương với phần tôi bổ sung. Giữ nguyên bằng chứng gốc, tạo thư mục mới cho lượt thử mới và không trộn số liệu giữa các lượt. Motor C, dashboard, điều khiển tương tác, cảnh báo dữ liệu cũ và bảo mật đầu cuối chưa triển khai trong phạm vi này. Trước khi mở rộng hãy thống nhất mục tiêu, kiểm tra tương thích và chọn tiêu chí hoàn thành cụ thể. Không tự sửa mã hoặc chạy thử chỉ vì đọc ghi chú này.
