# BÁO CÁO KẾT QUẢ KIỂM THỬ TÍCH HỢP & NHẬT KÝ LỖI (BUG LOG)
## LUỒNG ĐẶT LỊCH (BOOKING FLOW) – HỆ THỐNG BARBERHUB

- **Mã Task:** `T06AF4E`
- **Người thực hiện:** Vũ Quốc Khánh (B25DTCN326) – Phụ trách Barber Module
- **Thời gian thực hiện:** Ngày 28/11/2026 (Sprint 4: 26/11 – 02/12/2026)
- **Môi trường kiểm thử:** Local Development (FastAPI Backend + SQLite/MySQL Dev + ReactJS Vite Frontend)
- **Minh chứng đính kèm:** Bộ kiểm thử tự động tại [backend/tests/test_booking_flow_integration.py](file:///c:/Projects/OJT-Barber-Shop-Nh-m-6/backend/tests/test_booking_flow_integration.py)

---

## 1. TỔNG QUAN KẾT QUẢ KIỂM THỬ (SUMMARY METRICS)

| Chỉ số | Số lượng | Tỷ lệ (%) | Ghi chú |
|---|:---:|:---:|---|
| **Tổng số Test Cases** | **18** | **100%** | Bao quát toàn bộ luồng từ Chọn DV -> Chọn Thợ -> Chọn Giờ -> Xác nhận -> Xử lý Barber -> Lịch sử khách |
| **Đạt (PASS)** | **8** | **44.4%** | Phân hệ Dịch vụ, Thợ Barber, Quản lý lịch hẹn Barber & Dashboard hoạt động tốt |
| **Không đạt (FAIL)** | **7** | **38.9%** | Thiếu API tạo lịch/tra cứu slot trống và giao diện 5 bước đặt lịch chưa hoàn thiện |
| **Bị chặn (BLOCKED)** | **3** | **16.7%** | Lịch sử đặt lịch khách hàng và gửi review bị chặn do luồng tạo lịch phía trước chưa thông |
| **Tổng số lỗi ghi nhận (Bugs)** | **6** | — | 3 Critical, 2 High, 1 Medium |

```mermaid
pie title Kết quả kiểm thử luồng đặt lịch Sprint 4
    "PASS (8 cases)" : 44.4
    "FAIL (7 cases)" : 38.9
    "BLOCKED (3 cases)" : 16.7
```

---

## 2. QUY TRÌNH KIỂM THỬ LUỒNG ĐẶT LỊCH (END-TO-END WORKFLOW)

Luồng đặt lịch cắt tóc là tính năng cốt lõi xuyên suốt 6 phân hệ của dự án:
```mermaid
flowchart TD
    Step1["1. Khám phá Dịch vụ & Barber<br/>(Services & Barbers)"] --> Step2["2. Tra cứu Khung giờ trống<br/>(Schedules & Available Slots)"]
    Step2 --> Step3["3. Nhập thông tin & Đặt lịch<br/>(Booking Confirmation)"]
    Step3 --> Step4["4. Barber tiếp nhận & Cập nhật trạng thái<br/>(Barber Appointments)"]
    Step4 --> Step5["5. Khách hàng theo dõi lịch sử<br/>(Customer Booking History)"]
    Step5 --> Step6["6. Hoàn thành dịch vụ & Đánh giá<br/>(Reviews & Invoices)"]

    classDef pass fill:#dcfce7,stroke:#16a34a,stroke-width:2px;
    classDef fail fill:#fee2e2,stroke:#dc2626,stroke-width:2px;
    classDef blocked fill:#fef3c7,stroke:#d97706,stroke-width:2px;

    class Step1,Step4 pass;
    class Step2,Step3 fail;
    class Step5,Step6 blocked;
```

---

## 3. DANH SÁCH CHI TIẾT BỘ TEST CASE (18 CASES)

### Nhóm 1: Khám phá dịch vụ & Thợ cắt tóc (Khánh & Thắng)
| Mã TC | Tên Test Case | Tiền điều kiện | Các bước thực hiện | Kết quả mong đợi | Kết quả thực tế | Trạng thái |
|---|---|---|---|---|---|:---:|
| **TC_BOOK_01** | Khách xem danh sách dịch vụ mở bán | Có dịch vụ active và inactive trong DB | Gọi `GET /api/v1/services` | Trả về 200 OK, danh sách chỉ gồm các dịch vụ `is_active=True` | Trả về đúng danh sách dịch vụ đang mở bán, loại bỏ dịch vụ ẩn | **PASS** |
| **TC_BOOK_02** | Khách xem chi tiết dịch vụ | `service_id=1` tồn tại | Gọi `GET /api/v1/services/1` | Trả về 200 OK kèm tên gói, giá, thời lượng cắt | Trả về đúng dữ liệu chi tiết | **PASS** |
| **TC_BOOK_03** | Khách xem danh sách Barber khả dụng | Có Barber trong DB | Gọi `GET /api/v1/barber/public` | Trả về 200 OK kèm ảnh, thâm niên, danh sách dịch vụ và điểm đánh giá | Trả về đầy đủ thông tin đội ngũ Barber | **PASS** |
| **TC_BOOK_04** | Khách xem chi tiết Barber được chọn | `barber_id=1` tồn tại | Gọi `GET /api/v1/barber/1/public` | Trả về 200 OK kèm tiểu sử, chuyên môn và số năm kinh nghiệm | Trả về chi tiết Barber hợp lệ | **PASS** |

---

### Nhóm 2: Giao diện Đặt lịch 5 bước (Đức)
| Mã TC | Tên Test Case | Tiền điều kiện | Các bước thực hiện | Kết quả mong đợi | Kết quả thực tế | Trạng thái |
|---|---|---|---|---|---|:---:|
| **TC_BOOK_05** | Giao diện Bước 1: Chọn dịch vụ | Truy cập `/booking/service` | Mở trang `/booking/service` trên trình duyệt | Hiển thị danh sách dịch vụ dạng thẻ, chọn được 1 hoặc nhiều dịch vụ, nút "Tiếp tục" | Chỉ có thẻ `<h1>Chọn dịch vụ</h1>` placeholder, không có dữ liệu | **FAIL** <br/>*(BUG_BOOK_02)* |
| **TC_BOOK_06** | Giao diện Bước 2: Chọn thợ Barber | Đã chọn dịch vụ ở Bước 1 | Chuyển sang `/booking/barber` | Hiển thị danh sách thợ làm được dịch vụ đã chọn hoặc tùy chọn "Thợ bất kỳ" | Chỉ có thẻ `<h1>SelectBarberPage</h1>` placeholder | **FAIL** <br/>*(BUG_BOOK_02)* |
| **TC_BOOK_07** | Tra cứu khung giờ trống của thợ | Đã chọn thợ và ngày hẹn | Gọi `GET /api/v1/appointments/available-slots?barber_id=1&date=2026-11-28` | Trả về 200 OK kèm mảng khung giờ còn trống (vd: 09:00, 09:30, 10:00) | Trả về **404 Not Found** (Router chưa có endpoint) | **FAIL** <br/>*(BUG_BOOK_01)* |
| **TC_BOOK_08** | Giao diện Bước 3: Chọn ngày & giờ | Đã chọn thợ ở Bước 2 | Mở trang `/booking/slot` | Hiển thị lịch ngày (datepicker) và các khung giờ slot sáng/chiều | Chỉ có thẻ `<h1>SelectSlotPage</h1>` placeholder | **FAIL** <br/>*(BUG_BOOK_02)* |
| **TC_BOOK_09** | Khách hàng gửi yêu cầu tạo lịch hẹn | Đã chọn DV, Thợ, Giờ | Gửi `POST /api/v1/appointments` với payload `{customer_id, barber_id, service_id, appointment_date, total_price}` | Trả về 201 Created kèm `appointment_id` và trạng thái ban đầu `pending` | Trả về **404 Not Found** (Router chưa có endpoint) | **FAIL** <br/>*(BUG_BOOK_01)* |
| **TC_BOOK_10** | Giao diện Bước 4: Xác nhận thông tin | Đã chọn giờ ở Bước 3 | Mở trang `/booking/confirm` | Hiển thị tóm tắt đơn đặt lịch, ô nhập họ tên/SĐT khách, ô ghi chú, nút "Đặt lịch ngay" | Chỉ có thẻ `<h1>ConfirmBookingPage</h1>` placeholder | **FAIL** <br/>*(BUG_BOOK_02)* |
| **TC_BOOK_11** | Giao diện Bước 5: Kết quả đặt lịch | Sau khi bấm xác nhận | Mở trang `/booking/result` | Hiển thị thông báo thành công, mã vé hẹn, nút "Xem lịch sử đặt" và "Về trang chủ" | Chỉ có thẻ `<h1>BookingResultPage</h1>` placeholder | **FAIL** <br/>*(BUG_BOOK_02)* |

---

### Nhóm 3: Barber tiếp nhận & Quản lý lịch hẹn (Khánh)
| Mã TC | Tên Test Case | Tiền điều kiện | Các bước thực hiện | Kết quả mong đợi | Kết quả thực tế | Trạng thái |
|---|---|---|---|---|---|:---:|
| **TC_BOOK_12** | Barber xem lịch hẹn được phân công | Đã có lịch hẹn trong DB | Barber đăng nhập, gọi `GET /api/v1/barber/appointments` | Trả về 200 OK kèm danh sách các cuộc hẹn của chính Barber đó | Trả về danh sách chuẩn xác, phân quyền đúng Barber | **PASS** |
| **TC_BOOK_13** | Barber lọc lịch hẹn theo ngày & trạng thái | Lịch hẹn có các ngày và trạng thái khác nhau | Truyền query param `?date=2026-11-28&status=pending` | Trả về danh sách đã lọc chính xác theo tiêu chí | Lọc chuẩn xác theo ngày và trạng thái | **PASS** |
| **TC_BOOK_14** | Barber chuyển trạng thái lịch hẹn | Lịch hẹn đang ở trạng thái `pending` | Gửi `PATCH /api/v1/barber/appointments/{id}/status` lần lượt đổi sang `confirmed` -> `in_progress` -> `completed` | Trạng thái cập nhật thành công, lưu vào DB và trả về thông tin mới | Cập nhật mượt mà qua cả 3 trạng thái | **PASS** |
| **TC_BOOK_15** | Dashboard Barber hiển thị số liệu ca hôm nay | Có lịch hẹn hôm nay trong DB | Gọi `GET /api/v1/barber/dashboard` | Hiển thị tổng số lịch hôm nay, khách tuần này và danh sách ca sắp tới | Số liệu KPI hiển thị chính xác theo dữ liệu DB | **PASS** |

---

### Nhóm 4: Khách hàng theo dõi, Hủy lịch & Đánh giá (Đạt & Dũng)
| Mã TC | Tên Test Case | Tiền điều kiện | Các bước thực hiện | Kết quả mong đợi | Kết quả thực tế | Trạng thái |
|---|---|---|---|---|---|:---:|
| **TC_BOOK_16** | Khách xem lịch sử đặt hẹn của mình | Khách đã đăng nhập | Gọi `GET /api/v1/customer/bookings` hoặc mở `/my-bookings` | Hiển thị danh sách lịch hẹn của khách, trạng thái thực tế từ backend | Bị chặn do `customer.py` chưa có endpoint `bookings`, trang web đang dùng mock tĩnh | **BLOCKED** <br/>*(BUG_BOOK_03)* |
| **TC_BOOK_17** | Khách hủy lịch hẹn sắp tới | Lịch ở trạng thái `pending` hoặc `confirmed` | Bấm nút "Hủy lịch hẹn" tại trang `/my-bookings` | Gửi API cập nhật trạng thái lịch thành `cancelled` | Bị chặn do chưa có API hủy lịch thật phía Customer | **BLOCKED** <br/>*(BUG_BOOK_03)* |
| **TC_BOOK_18** | Khách gửi đánh giá sau khi hoàn thành | Buổi cắt tóc đã `completed` | Mở trang `/reviews` và gửi đánh giá số sao + nhận xét | Gửi `POST /api/v1/customer/reviews`, Barber nhận được review | Bị chặn do chưa có API review kết nối giữa Customer và Barber | **BLOCKED** <br/>*(BUG_BOOK_03)* |

---

## 4. NHẬT KÝ LỖI CHI TIẾT (DEFECT / BUG LOG)

### 📌 BUG_BOOK_01: Thiếu API Tra cứu khung giờ trống và Tạo lịch hẹn
- **Phân hệ:** `Appointment & Schedule Module`
- **Người phụ trách:** **Vũ Anh Đức** (`backend/app/routers/appointments.py`, `backend/app/routers/schedules.py`)
- **Mức độ nghiêm trọng (Severity):** 🔴 **Critical**
- **Độ ưu tiên (Priority):** **P0 (Cần khắc phục ngay)**
- **Hiện trạng:**
  - File `backend/app/routers/appointments.py` chỉ có chú thích `# TODO: thêm endpoint`.
  - Thiếu 2 endpoint trọng yếu:
    1. `GET /api/v1/appointments/available-slots?barber_id={id}&date={date}`
    2. `POST /api/v1/appointments`
- **Ảnh hưởng:** Toàn bộ luồng đặt lịch bị đứt gãy hoàn toàn ở tầng Backend; Frontend không thể gửi dữ liệu đơn đặt lịch vào Database.
- **Đề xuất khắc phục:**
  1. Triển khai logic tính toán khung giờ trống dựa trên ca làm việc trong model `Schedule` và các cuộc hẹn đã tồn tại trong model `Appointment`.
  2. Viết endpoint `POST /api/v1/appointments` nhận request body, kiểm tra trùng giờ, lưu vào bảng `appointments` với trạng thái mặc định `pending`.

---

### 📌 BUG_BOOK_02: Các màn hình đặt lịch 5 bước trên Frontend chưa có giao diện thực tế
- **Phân hệ:** `Booking Module (Frontend)`
- **Người phụ trách:** **Vũ Anh Đức** (`frontend/src/pages/booking/*`)
- **Mức độ nghiêm trọng (Severity):** 🔴 **Critical**
- **Độ ưu tiên (Priority):** **P0 (Cần khắc phục ngay)**
- **Hiện trạng:**
  - 5 file trang trong `frontend/src/pages/booking/`:
    - `SelectServicePage.jsx`: Chỉ chứa `<h1>Chọn dịch vụ</h1>`
    - `SelectBarberPage.jsx`: Chỉ chứa `<h1>SelectBarberPage</h1>`
    - `SelectSlotPage.jsx`: Chỉ chứa `<h1>SelectSlotPage</h1>`
    - `ConfirmBookingPage.jsx`: Chỉ chứa `<h1>ConfirmBookingPage</h1>`
    - `BookingResultPage.jsx`: Chỉ chứa `<h1>BookingResultPage</h1>`
- **Ảnh hưởng:** Người dùng không thể thực hiện thao tác chọn dịch vụ, chọn thợ, chọn giờ hay xác nhận trên giao diện website.
- **Đề xuất khắc phục:**
  1. Xây dựng giao diện chọn dịch vụ kết nối API `client.get("/services")`.
  2. Xây dựng giao diện chọn thợ kết nối API `client.get("/barber/public")`.
  3. Xây dựng lịch ngày và lưới giờ (slot grid).
  4. Xây dựng form nhập thông tin khách hàng và nút "Xác nhận đặt lịch" gọi `client.post("/appointments", payload)`.

---

### 📌 BUG_BOOK_03: Màn hình Lịch sử đặt lịch phía Khách hàng chưa tích hợp API thật
- **Phân hệ:** `Customer Module`
- **Người phụ trách:** **Lương Trọng Đạt** (`frontend/src/pages/customer/BookingHistoryPage.jsx`, `backend/app/routers/customer.py`)
- **Mức độ nghiêm trọng (Severity):** 🟠 **High**
- **Độ ưu tiên (Priority):** **P1**
- **Hiện trạng:**
  - `backend/app/routers/customer.py` hiện đang rỗng `# TODO: thêm endpoint`.
  - `BookingHistoryPage.jsx` đang lưu trữ một mảng dữ liệu mẫu `mock` cứng trong `useState()`, chưa gọi `client.get("/customer/bookings")`.
  - Nút "Hủy lịch hẹn" mới chỉ đổi state cục bộ, chưa gửi request `PUT /appointments/{id}/cancel` xuống database.
- **Ảnh hưởng:** Khách hàng sau khi đặt lịch xong không thể nhìn thấy lịch hẹn thật của mình, và Barber cập nhật trạng thái thì khách hàng không thấy thay đổi.
- **Đề xuất khắc phục:**
  1. Tạo endpoint `GET /api/v1/customer/bookings` truy vấn lịch hẹn của `current_user.customer_id`.
  2. Cập nhật `BookingHistoryPage.jsx` dùng `useEffect` gọi API thật qua `client.js`.

---

### 📌 BUG_BOOK_04: Model Appointment thiếu trường ghi chú yêu cầu của khách hàng
- **Phân hệ:** `Database & Backend Foundation`
- **Người phụ trách:** **Đỗ Ngọc Dân** (`backend/app/models/appointment.py`)
- **Mức độ nghiêm trọng (Severity):** 🟡 **Medium**
- **Độ ưu tiên (Priority):** **P1**
- **Hiện trạng:**
  - Bảng `appointments` hiện tại chỉ có các cột: `appointment_id`, `customer_id`, `barber_id`, `service_id`, `appointment_date`, `status`, `total_price`.
  - Chưa có cột `note` (hoặc `customer_notes`) để lưu lời dặn của khách (ví dụ: *"Cắt fade sát mang tai", "Gội đầu kỹ giúp em"*).
- **Ảnh hưởng:** Khách hàng điền ghi chú ở màn hình xác nhận nhưng không lưu được vào database, Barber không nhận được thông tin ghi chú.
- **Đề xuất khắc phục:**
  1. Thêm cột `note = Column(String(255), nullable=True)` vào model `Appointment`.
  2. Tạo migration Alembic cập nhật cơ sở dữ liệu.

---

### 📌 BUG_BOOK_05: Chưa có cơ chế đặt lịch cho Khách vãng lai (Guest Booking)
- **Phân hệ:** `Authentication Module`
- **Người phụ trách:** **Thiều Tiến Dũng** (`backend/app/routers/auth.py`, `backend/app/core/deps.py`)
- **Mức độ nghiêm trọng (Severity):** 🟡 **Medium**
- **Độ ưu tiên (Priority):** **P2**
- **Hiện trạng:**
  - Khách vãng lai vào website muốn đặt lịch ngay mà chưa đăng ký tài khoản. Khi tạo lịch hẹn, hệ thống yêu cầu `customer_id` (khóa ngoại trỏ về `users.user_id`).
- **Ảnh hưởng:** Khách vãng lai không thể hoàn tất đặt lịch nếu không có tài khoản đăng nhập trước.
- **Đề xuất khắc phục:**
  - Cách 1: Bắt buộc chuyển hướng sang `/login?redirect=/booking/confirm` nếu chưa có token đăng nhập.
  - Cách 2: Tự động tạo user tạm hoặc gắn số điện thoại khách hàng vào đơn đặt nếu cho phép đặt lịch không cần đăng nhập trước.

---

### 📌 BUG_BOOK_06: Thiếu cơ chế lưu trạng thái luồng đặt lịch (Booking State Persistence)
- **Phân hệ:** `Layout, Router & State Management`
- **Người phụ trách:** **Trần Việt Anh** (`frontend/src/routes/index.jsx`, context/store)
- **Mức độ nghiêm trọng (Severity):** 🟡 **Medium**
- **Độ ưu tiên (Priority):** **P2**
- **Hiện trạng:**
  - 5 bước đặt lịch nằm ở 5 route URL độc lập (`/booking/service` -> `/booking/barber` -> `/booking/slot` -> `/booking/confirm` -> `/booking/result`).
  - Chưa có `BookingContext` hoặc lưu vào `sessionStorage` để lưu giữ thông tin dịch vụ, thợ và giờ đã chọn qua từng bước.
- **Ảnh hưởng:** Khi người dùng chuyển bước hoặc tải lại trang (F5), toàn bộ dữ liệu đã chọn ở các bước trước bị mất sạch.
- **Đề xuất khắc phục:** Tạo `BookingContext.jsx` cung cấp `selectedService`, `selectedBarber`, `selectedSlot`, `bookingData` bọc quanh các route `/booking/*`.

---

## 5. BẢNG PHÂN CÔNG & THÔNG BÁO TỚI TỪNG MODULE SỬA LỖI

Dựa trên kết quả kiểm thử, xin gửi bảng hành động cụ thể cho từng thành viên chịu trách nhiệm:

| Thành viên | Phân hệ phụ trách | Mã Bug cần xử lý | Mức độ | Hạn hoàn thành đề xuất |
|---|---|:---:|:---:|:---:|
| **Vũ Anh Đức** | Appointment & Schedule | **BUG_BOOK_01, BUG_BOOK_02** | 🔴 Critical | 29/11/2026 |
| **Lương Trọng Đạt** | Customer Module | **BUG_BOOK_03** | 🟠 High | 30/11/2026 |
| **Đỗ Ngọc Dân** | Database Foundation | **BUG_BOOK_04** | 🟡 Medium | 29/11/2026 |
| **Thiều Tiến Dũng** | Authentication | **BUG_BOOK_05** | 🟡 Medium | 30/11/2026 |
| **Trần Việt Anh** | Layout & Router | **BUG_BOOK_06** | 🟡 Medium | 30/11/2026 |

---

## 6. KẾT LUẬN & ĐỀ XUẤT TIẾP THEO

1. **Phần việc của Barber Module (Vũ Quốc Khánh):**
   - Đã hoàn thành 100% các API và giao diện tiếp nhận lịch hẹn, lọc lịch, cập nhật trạng thái phục vụ và hiển thị Dashboard. Tất cả các case liên quan đến Barber Module đều đạt **PASS** 100%.
2. **Kế hoạch phối hợp:**
   - Đề nghị đồng chí **Vũ Anh Đức** ưu tiên cao nhất cho việc hoàn thiện API `POST /appointments` và giao diện chọn dịch vụ/thợ/giờ đặt lịch để thông suốt luồng dữ liệu toàn hệ thống trước khi nghiệm thu Sprint 4.

---

## 7. CẬP NHẬT TIẾN ĐỘ KHẮC PHỤC LỖI BARBER MODULE (TASK T06AF72)
> **Cập nhật ngày:** 28/11/2026 | **Người thực hiện:** Vũ Quốc Khánh (B25DTCN326)

### 7.1. Các lỗi đã được xử lý triệt để thuộc Barber Portal & API Barber
| STT | Hạng mục đã xử lý | Chi tiết giải pháp kỹ thuật | Trạng thái |
|:---:|---|---|:---:|
| 1 | **Bổ sung API Thu nhập cá nhân** | Triển khai endpoint `GET /api/v1/barber/earnings` tính toán doanh thu hôm nay, tuần này, tháng này, số ca hoàn thành và hoa hồng 50% | ✅ **ĐÃ KHẮC PHỤC** |
| 2 | **Hoàn thiện UI Trang Thu nhập (`BarberEarnings.jsx`)** | Xây dựng giao diện chuẩn Barber Theme, hiển thị 4 card thống kê doanh thu và bảng chi tiết lịch sử cuốc cắt kết nối API thật | ✅ **ĐÃ KHẮC PHỤC** |
| 3 | **Siết chặt phân quyền RBAC Backend (`require_barber`)** | Chặn toàn bộ trường hợp Customer cố gọi API Barber (`X-Role: customer`, `customer-token`, JWT `role='customer'`) trả về HTTP 403 Forbidden | ✅ **ĐÃ KHẮC PHỤC** |
| 4 | **Phân quyền RBAC Frontend (`BarberLayout.jsx`)** | Kiểm tra quyền `user.role === 'customer'` tại layout, hiển thị màn hình từ chối 403 Forbidden và chuyển hướng an toàn | ✅ **ĐÃ KHẮC PHỤC** |
| 5 | **Bộ kiểm thử phân quyền tự động (`test_barber_rbac.py`)** | Viết 12 test case chuyên biệt kiểm thử mọi API Barber khi bị truy cập trái phép bởi Customer -> 12/12 PASS 100% | ✅ **ĐÃ KHẮC PHỤC** |

### 7.2. Kết quả kiểm thử sai quyền (Customer gọi API Barber)
- `GET /api/v1/barber/appointments` với quyền Customer -> **HTTP 403 Forbidden** (Đạt yêu cầu)
- `PATCH /api/v1/barber/appointments/{id}/status` với quyền Customer -> **HTTP 403 Forbidden** (Đạt yêu cầu)
- `GET /api/v1/barber/dashboard` với quyền Customer -> **HTTP 403 Forbidden** (Đạt yêu cầu)
- `GET /api/v1/barber/profile` với quyền Customer -> **HTTP 403 Forbidden** (Đạt yêu cầu)
- `PUT /api/v1/barber/profile` với quyền Customer -> **HTTP 403 Forbidden** (Đạt yêu cầu)
- `GET /api/v1/barber/reviews` với quyền Customer -> **HTTP 403 Forbidden** (Đạt yêu cầu)
- `GET /api/v1/barber/earnings` với quyền Customer -> **HTTP 403 Forbidden** (Đạt yêu cầu)
- Token không hợp lệ / giả mạo -> **HTTP 401 Unauthorized** (Đạt yêu cầu)

