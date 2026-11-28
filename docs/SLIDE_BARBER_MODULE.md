# NỘI DUNG SLIDE THUYẾT TRÌNH BÁO CÁO SPRINT 4
## PHÂN HỆ THỢ CẮT TÓC (BARBER MODULE) & DỊCH VỤ (SERVICES)
**HỆ THỐNG QUẢN LÝ TIỆM CẮT TÓC BARBERHUB**

- **Người trình bày:** **Vũ Quốc Khánh** (Mã sinh viên: **B25DTCN326**)
- **Vai trò:** Barber Module & Services API Owner
- **Khóa học / Dự án:** OJT – Dự án nhóm BarberHub (Nhóm 6)
- **Thời lượng trình bày dự kiến:** 7 – 10 phút

---

## 📑 MỤC LỤC TRÌNH BÀY (SLIDE OUTLINE)

1. **Slide 1:** Trang tiêu đề & Thông tin sinh viên
2. **Slide 2:** Vai trò & Phạm vi của Barber Module trong tổng thể BarberHub
3. **Slide 3:** Kiến trúc phân hệ & Danh mục API hoàn thiện
4. **Slide 4:** Trực quan hóa 5 màn hình nghiệp vụ Barber Portal
5. **Slide 5:** Cơ chế Phân quyền RBAC & Bảo mật dữ liệu (Data Isolation)
6. **Slide 6:** Kết quả Kiểm thử tự động (61/61 Test Cases Passed)
7. **Slide 7:** Báo cáo khắc phục Bug Log & Cải tiến hệ thống
8. **Slide 8:** Kết luận, Đóng góp & Phiên hỏi đáp (Q&A)

---

## 📽️ CHI TIẾT NỘI DUNG TỪNG SLIDE & LỜI THOẠI (SPEAKER NOTES)

### 📌 SLIDE 1: TRANG TIÊU ĐỀ
- **Tiêu đề lớn:** BÁO CÁO NGHIỆM THU SPRINT 4: PHÂN HỆ BARBER MODULE & DỊCH VỤ
- **Phụ đề:** Hệ thống quản lý tiệm cắt tóc BarberHub
- **Người thực hiện:** Vũ Quốc Khánh – B25DTCN326
- **Nhóm trưởng:** Trần Việt Anh
- **Thời gian:** 28/11/2026

> 🎙️ **Speaker Notes (Lời thoại gợi ý):**  
> *"Kính chào thầy cô và các bạn! Em là Vũ Quốc Khánh, thành viên nhóm 6 đảm nhiệm phân hệ Barber Module và API Dịch vụ trong dự án BarberHub. Hôm nay em xin đại diện báo cáo kết quả tích hợp hệ thống thực tế, cơ chế bảo mật phân quyền RBAC và bộ kiểm thử tự động của phân hệ trong Sprint 4."*

---

### 📌 SLIDE 2: VAI TRÒ & PHẠM VI TRỌNG TÂM CỦA MODULE
- **Nội dung trình bày:**
  - **Khám phá dịch vụ (Customer):** Cung cấp API bảng giá công khai, tìm kiếm, lọc theo giá và thời lượng cắt tóc.
  - **Giới thiệu đội ngũ thợ:** Cung cấp danh sách thợ cắt tóc kèm tay nghề, phong cách, dịch vụ đảm nhiệm và đánh giá.
  - **Bàn làm việc thợ (Barber Portal):** Cổng tác nghiệp chuyên biệt giúp thợ theo dõi lịch hẹn, quản lý trạng thái ca cắt, cập nhật hồ sơ cá nhân và theo dõi thu nhập hoa hồng.
- **Biểu đồ luồng tương tác:**  
  `Khách hàng chọn Dịch vụ/Thợ -> Hệ thống phân công lịch -> Thợ tiếp nhận & Đổi trạng thái -> Hoàn thành & Ghi nhận hoa hồng`.

> 🎙️ **Speaker Notes:**  
> *"Phân hệ Barber đóng vai trò là cầu nối cốt lõi: vừa cung cấp dữ liệu dịch vụ và thợ cho khách hàng khám phá ở Frontend, vừa là cổng nghiệp vụ hàng ngày để thợ cắt tóc tiếp nhận, xử lý lịch hẹn và xem thu nhập cá nhân."*

---

### 📌 SLIDE 3: KIẾN TRÚC KỸ THUẬT & DANH MỤC API
- **Công nghệ sử dụng:** FastAPI (Python), SQLAlchemy, Pydantic, ReactJS Vite, JWT Authentication.
- **Danh mục 12 API Endpoints hoàn thiện:**
  - **Public Services API:** `GET /services`, `GET /services/{id}` (Lọc, tìm kiếm, sắp xếp).
  - **Admin Services API:** `POST /services`, `PUT /services/{id}`, `PATCH /services/{id}/status`.
  - **Public Barber API:** `GET /barber/public`, `GET /barber/{id}/public`.
  - **Barber Portal Protected API:**
    - `GET /barber/dashboard`: KPI ca hôm nay, khách tuần này, rating.
    - `GET /barber/appointments`: Lọc lịch theo ngày, trạng thái.
    - `PATCH /barber/appointments/{id}/status`: Chuyển trạng thái (`confirmed` -> `in_progress` -> `completed` -> `no_show`).
    - `GET & PUT /barber/profile`: Xem & sửa thông tin cá nhân/kỹ năng.
    - `GET /barber/reviews`: Phân bổ sao đánh giá (1★ đến 5★).
    - `GET /barber/earnings`: Thống kê doanh thu, hoa hồng 50% theo ngày/tuần/tháng.

> 🎙️ **Speaker Notes:**  
> *"Về mặt Backend, em đã triển khai hoàn chỉnh 12 endpoints theo đúng tài liệu quy ước API Conventions. Toàn bộ API đều chuẩn hóa mã phản hồi HTTP, schema Pydantic chặt chẽ và xử lý ngoại lệ đồng nhất."*

---

### 📌 SLIDE 4: TRỰC QUAN HÓA 5 MÀN HÌNH BARBER PORTAL
- **Hình ảnh minh họa / Demo:**
  1. **Dashboard (`/barber`):** 3 thẻ KPI thời gian thực, bảng lịch hẹn hôm nay.
  2. **Lịch hẹn của tôi (`/barber/appointments`):** Bộ lọc đa năng theo ngày và trạng thái, 4 nút bấm thao tác chuyển trạng thái tức thì.
  3. **Hồ sơ thợ (`/barber/profile`):** Tích hợp xem & form sửa tiểu sử, số năm kinh nghiệm, dịch vụ phụ trách.
  4. **Đánh giá khách hàng (`/barber/reviews`):** Biểu đồ tỷ lệ sao, bộ lọc đánh giá 5 sao.
  5. **Lịch sử thu nhập (`/barber/earnings`):** 4 thẻ doanh thu (hôm nay, tuần này, tháng này, tỷ lệ hoa hồng 50%) kèm bảng chi tiết từng cuốc cắt đã xong.
- **Đặc điểm nổi bật:** 100% các màn hình đều gọi API thật qua `client.js`, có hiệu ứng loading, thông báo toast và đồng bộ giao diện Gold/Navy.

> 🎙️ **Speaker Notes:**  
> *"Trên giao diện Frontend, Barber Portal bao gồm 5 màn hình nghiệp vụ hoàn chỉnh. Tất cả dữ liệu không còn dùng dữ liệu tĩnh mà đã kết nối 100% với Backend thông qua API client chung."*

---

### 📌 SLIDE 5: BẢO MẬT & PHÂN QUYỀN RBAC (SECURITY & ACCESS CONTROL)
- **Vấn đề đặt ra:** Ngăn chặn việc khách hàng hoặc người dùng trái phép xem dữ liệu nội bộ của Barber.
- **Giải pháp bảo vệ 2 tầng:**
  - **Tầng Backend (Dependency `require_barber`):**
    - Kiểm tra Token JWT và vai trò người gọi.
    - **Test sai quyền:** Nếu tài khoản có role `customer` (hoặc truyền token khách hàng) cố tình gọi API Barber -> **Lập tức trả về HTTP 403 Forbidden**.
    - Token giả mạo hoặc hết hạn -> **Trả về HTTP 401 Unauthorized**.
  - **Tầng Frontend (`BarberLayout`):**
    - Bắt chặn tự động: nếu `user.role === 'customer'`, chặn render toàn bộ Portal và hiển thị thẻ cảnh báo 403 cùng nút quay lại trang chủ.
  - **Độc quyền dữ liệu (Data Isolation):**
    - Thợ A tuyệt đối không xem được và không thể sửa lịch của Thợ B (`Appointment.barber_id == current_barber.id`).

> 🎙️ **Speaker Notes:**  
> *"Điểm nhấn kỹ thuật quan trọng của Sprint 4 là cơ chế phân quyền RBAC. Em đã kiểm thử nghiêm ngặt: khi tài khoản Customer cố ý can thiệp vào bất kỳ API nào của Barber, hệ thống sẽ chặn đứng với mã HTTP 403 Forbidden và ngăn không cho truy cập giao diện."*

---

### 📌 SLIDE 6: KẾT QUẢ KIỂM THỬ TỰ ĐỘNG (AUTOMATED TESTING METRICS)
- **Tổng số Unit Tests Backend đã viết:** **61 Tests** (Tất cả **PASSED 100%**).
  - `test_services.py`: 17 tests (CRUD dịch vụ, lọc giá, ẩn dịch vụ).
  - `test_barber.py`: 9 tests (Thông tin thợ, alias, profile).
  - `test_barber_appointments.py`: 10 tests (Xem lịch của mình, cập nhật trạng thái).
  - `test_barber_dashboard_and_reviews.py`: 4 tests (KPI & review distribution).
  - `test_booking_flow_integration.py`: 9 tests (Kiểm thử tích hợp luồng đặt lịch).
  - `test_barber_rbac.py`: **12 tests** (Kiểm thử chặn Customer gọi API Barber 403 Forbidden).
- **Frontend Build:** Vite build sạch sẽ 100%, không phát sinh lỗi cú pháp hay cảnh báo bundle nghiêm trọng.

> 🎙️ **Speaker Notes:**  
> *"Chất lượng mã nguồn được bảo đảm bởi 61 ca kiểm thử tự động chạy qua Pytest, đạt tỷ lệ vượt qua 100%. Đặc biệt file `test_barber_rbac.py` kiểm tra toàn bộ các kịch bản sai quyền và bảo mật."*

---

### 📌 SLIDE 7: BÁO CÁO KHẮC PHỤC BUG LOG (SPRINT 4)
- **Khắc phục các lỗi thuộc phân hệ Barber:**
  - Bổ sung hoàn thiện API `GET /barber/earnings` và giao diện `BarberEarnings.jsx` (đã xong).
  - Siết chặt xử lý JWT decode và loại bỏ fallback khi truyền token sai.
  - Cập nhật tài liệu Bug Log tổng thể tại `docs/TEST_CASES_BOOKING_FLOW.md`.
- **Phối hợp liên module:**
  - Đã thông báo lỗi Critical cho module Đặt lịch (Vũ Anh Đức) để sớm hoàn thiện API `POST /appointments`.
  - Phân hệ Barber đã sẵn sàng tiếp nhận dữ liệu đặt lịch thực tế ngay khi API booking hoàn thành.

> 🎙️ **Speaker Notes:**  
> *"Toàn bộ các thiếu sót trong phân hệ Barber phát hiện qua đợt kiểm thử tích hợp đều đã được xử lý triệt để. Em cũng đã lập nhật ký lỗi chi tiết để phối hợp cùng các bạn trong nhóm sửa chữa các phần liên quan."*

---

### 📌 SLIDE 8: TỔNG KẾT & PHIÊN HỎI ĐÁP (Q&A)
- **Tóm tắt kết quả cá nhân (Vũ Quốc Khánh - B25DTCN326):**
  - Hoàn thành 100% khối lượng công việc Sprint 1 đến Sprint 4 theo phân công.
  - Xây dựng hệ thống API chuẩn RESTful, có tài liệu Swagger đầy đủ.
  - Đạt điểm kiểm thử chất lượng cao (61 test cases passed).
  - Đóng góp tích cực vào việc kiểm thử tích hợp liên phân hệ.
- **Link minh chứng GitHub & Tài liệu:**
  - Branch: `feature/t06af72-barber-fix-rbac-docs`
  - README Module: `docs/BARBER_MODULE_README.md`
  - Bug Log: `docs/TEST_CASES_BOOKING_FLOW.md`
- **Lời cảm ơn & Lắng nghe câu hỏi phản biện từ thầy cô.**

> 🎙️ **Speaker Notes:**  
> *"Trên đây là toàn bộ báo cáo kết quả thực hiện của em cho phân hệ Barber Module và Dịch vụ trong dự án BarberHub. Em xin chân thành cảm ơn thầy cô và các bạn đã chú ý lắng nghe, và em rất mong nhận được những câu hỏi góp ý để hoàn thiện hệ thống tốt hơn nữa!"*
